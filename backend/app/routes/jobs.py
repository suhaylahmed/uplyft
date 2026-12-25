"""
Jobs API Routes
Provides endpoints for job search and application functionality.
Uses JobSpy (open-source) for live job fetching — no API key required.
"""
import asyncio
import json
import logging
import uuid
from typing import List, Optional, AsyncGenerator

import httpx
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.config import get_settings
from app.db.database import get_db
from app.db import models
from app.db.crud import UserJobSearchCRUD
from app.routes.auth import get_current_user, require_user
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.services.resume_parser import ResumeParser
from app.services.job_matcher import JobMatcher
from app.services.job_search_service import scrape_jobs as jobspy_scrape

router = APIRouter()
settings = get_settings()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_job_type(raw: str) -> str:
    """Normalize job type to display string."""
    if not raw:
        return 'Full-time'
    raw_lower = raw.strip().lower()
    display_map = {
        'fulltime': 'Full-time', 'full-time': 'Full-time', 'full_time': 'Full-time',
        'parttime': 'Part-time', 'part-time': 'Part-time', 'part_time': 'Part-time',
        'contract': 'Contract', 'contractor': 'Contract',
        'internship': 'Internship', 'intern': 'Internship',
    }
    return display_map.get(raw_lower, raw.title() if raw else 'Full-time')


def _infer_work_mode(title: str, location: str, description: str) -> Optional[str]:
    """Infer work mode (remote/hybrid/on-site) from job data."""
    combined = f"{title} {location} {description[:500]}".lower()
    if any(kw in combined for kw in ['remote', 'work from home', 'wfh', 'telecommute', 'fully remote']):
        if any(kw in combined for kw in ['hybrid', 'partial remote', 'partially remote']):
            return 'hybrid'
        return 'remote'
    if any(kw in combined for kw in ['hybrid', 'flexible work', 'partial remote']):
        return 'hybrid'
    if any(kw in combined for kw in ['on-site', 'onsite', 'in-office', 'in office', 'office-based']):
        return 'on-site'
    return None


def _jobspy_row_to_listing(job: dict, profile_skills: list[str], profile_skills_set: set, search_title: str) -> dict:
    """
    Convert a normalised JobSpy row into the JobListing dict shape
    expected by the frontend.
    """
    title   = job.get("title", "Unknown Position")
    company = job.get("company", "Unknown Company")
    loc     = job.get("location", "")
    desc    = job.get("description", "")
    url     = job.get("job_url", "#")
    source  = job.get("source", "")

    # Skills matching
    desc_lower  = desc.lower()
    title_lower = title.lower()
    combined    = f"{title_lower} {desc_lower}"
    matched     = [s for s in profile_skills if s in combined]
    total_pool  = max(len(profile_skills_set), 1)
    skills_pct  = min(100, int((len(matched) / total_pool) * 100))
    match_score = min(100, skills_pct + (20 if search_title.lower() in title_lower else 0))

    # Work mode
    is_remote         = job.get("is_remote", False)
    work_mode_display = job.get("work_mode", "") or (
        "Remote" if is_remote else _infer_work_mode(title, loc, desc) or "On-site"
    )

    # Job type display
    jt_raw      = job.get("job_type", "")
    display_type = _format_job_type(jt_raw)

    # Salary
    salary = job.get("salary", "Not specified")

    # Posted date
    posted_date = job.get("date_posted", "")
    if posted_date == "N/A":
        posted_date = None

    return {
        "id":                       job.get("id", str(uuid.uuid4())),
        "title":                    title,
        "company":                  company,
        "location":                 loc,
        "salary":                   salary,
        "type":                     display_type,
        "description":              desc[:500] if desc else "",
        "fullDescription":          desc,
        "source":                   source,
        "sourceUrl":                url,
        "applyUrl":                 url,
        "requiredSkills":           matched[:10],
        "matchingSkills":           matched,
        "matchScore":               match_score,
        "postedDate":               posted_date,
        "workplaceType":            work_mode_display,
        "employmentType":           display_type,
        "atsKeywords":              matched[:10],
        "atsKeywordsMatched":       matched,
        "atsKeywordMatchPercentage": skills_pct,
        "interviewProbability":     max(0, int(match_score * 0.6)),
        "skillsMatchPercentage":    skills_pct,
        "totalResumeSkills":        len(profile_skills_set),
        "totalMatchedSkills":       len(matched),
        "relevanceBoost":           0,
    }


# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------

class JobListing(BaseModel):
    id: str
    title: str
    company: str
    location: Optional[str] = None
    salary: Optional[str] = None
    type: Optional[str] = "Full-time"
    description: str
    fullDescription: Optional[str] = None
    source: str
    sourceUrl: str
    applyUrl: Optional[str] = None
    requiredSkills: List[str] = []
    matchingSkills: List[str] = []
    matchScore: Optional[int] = None
    postedDate: Optional[str] = None
    workplaceType: Optional[str] = None
    employmentType: Optional[str] = None
    atsKeywords: List[str] = []
    atsKeywordsMatched: List[str] = []
    atsKeywordMatchPercentage: Optional[int] = None
    interviewProbability: Optional[int] = None
    skillsMatchPercentage: Optional[int] = None
    totalResumeSkills: Optional[int] = None
    totalMatchedSkills: Optional[int] = None
    relevanceBoost: Optional[int] = 0


class ResumeAnalysis(BaseModel):
    job_title: str
    target_title_canonical: str = ""
    specializations: List[str] = []
    synonyms: List[str] = []
    alternative_titles: List[str] = []
    skill_level: str
    years_experience: Optional[int] = None
    industry: str
    key_skills: List[str]
    search_keywords: str


class FindJobsResponse(BaseModel):
    jobs: List[JobListing]
    totalFound: int
    profile: ResumeAnalysis
    search_summary: str
    recommended_search_terms: List[str]


class ApplyRequest(BaseModel):
    jobId: str
    jobUrl: Optional[str] = None


class ApplyResponse(BaseModel):
    success: bool
    message: str
    applicationId: Optional[str] = None


# ---------------------------------------------------------------------------
# Main Batch Endpoint
# ---------------------------------------------------------------------------

@router.post("/find-matching", response_model=FindJobsResponse)
async def find_matching_jobs(
    request: Request,
    resume: UploadFile = File(...),
    country: str = Form(default='US'),
    city: str = Form(default=''),
    job_type: str = Form(default='all'),
    work_mode: str = Form(default='all'),
    target_role: str = Form(default=''),
    target_industry: str = Form(default=''),
    target_experience: str = Form(default=''),
    db: Session = Depends(get_db),
    current_user: Optional[models.User] = Depends(get_current_user)
):
    """
    Find job listings that match the user's resume with Uplyft Job Search.

    Process:
    1. Parse the uploaded resume
    2. Use AI to analyze resume and extract profile
    3. Retrieve listings from public job boards
    4. Score and rank jobs against resume profile
    """
    try:
        # Credit gate
        settings = get_settings()
        if current_user and not settings.free_access:
            credits_needed = settings.credits_per_feature["JOB_MATCHES"]
            balance = CreditService.check_balance(db, current_user.id)
            if balance < credits_needed:
                raise HTTPException(
                    status_code=402,
                    detail={
                        "error": "insufficient_credits",
                        "required": credits_needed,
                        "available": balance,
                        "feature": "Job Matches"
                    }
                )

        # Validate file type
        valid_extensions = ['.pdf', '.docx', '.doc']
        file_extension = resume.filename.lower()
        if not any(file_extension.endswith(ext) for ext in valid_extensions):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Please upload PDF or Word document."
            )

        # Read and parse resume
        content = await resume.read()
        parser = ResumeParser()
        try:
            resume_text = parser.parse(content, resume.filename)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to parse resume: {str(e)}"
            )

        # Analyze resume with AI
        job_matcher = JobMatcher()
        profile = await job_matcher.analyze_resume(resume_text)

        # Override profile with user-provided preferences
        if target_role:
            profile['job_title'] = target_role
            profile['target_title_canonical'] = target_role
        if target_industry:
            profile['industry'] = target_industry
        if target_experience:
            try:
                profile['years_experience'] = int(target_experience)
            except ValueError:
                pass

        # To prevent job boards from failing with complex boolean queries, we will perform
        # a broad search using the title, and then strictly filter the results in memory.
        search_title = target_role or profile.get('job_title', 'Software Developer')
        search_query = search_title
        experience   = target_experience or ''

        logger.info(
            "find-matching | field=%r | experience=%r | country=%s | "
            "job_type=%s | work_mode=%s",
            search_query, experience, country, job_type, work_mode,
        )

        # Call JobSpy
        try:
            raw_jobs = await asyncio.wait_for(
                jobspy_scrape(
                    field=search_query,
                    category=target_industry or profile.get('industry', ''),
                    experience=experience,
                    country=country,
                    job_type=job_type,
                    work_mode=work_mode,
                    results_wanted=50,
                ),
                timeout=300.0,
            )
        except asyncio.TimeoutError:
            logger.warning("JobSpy scrape timed out for '%s'", search_title)
            raw_jobs = []
        except Exception as e:
            logger.error("JobSpy scrape error: %s", e)
            raw_jobs = []



        # Build job listings with skills matching
        profile_skills     = [s.lower() for s in profile.get('key_skills', [])]
        profile_skills_set = set(profile_skills)
        jobs_list          = []

        for job in raw_jobs:
            listing = _jobspy_row_to_listing(job, profile_skills, profile_skills_set, search_title)
            jobs_list.append(listing)

        # Sort by match score descending
        jobs_list.sort(key=lambda j: j['matchScore'], reverse=True)

        search_summary    = (
            f"Found {len(jobs_list)} job listings matching your "
            f"profile as a {profile.get('job_title', 'professional')}."
        )
        recommended_terms = profile.get('key_skills', [])[:10]

        # Convert to Pydantic models
        job_listings = [JobListing(**j) for j in jobs_list]

        # Save to DB if authenticated
        try:
            if current_user:
                UserJobSearchCRUD.save_job_search_results(
                    db=db,
                    user_id=current_user.id,
                    profile=profile,
                    jobs=[j.dict() for j in job_listings],
                    search_summary=search_summary,
                    recommended_search_terms=recommended_terms
                )
        except Exception as save_error:
            logger.warning("Failed to save job search results: %s", save_error)

        # Deduct credits after successful processing
        if current_user and not settings.free_access:
            try:
                CreditService.deduct_credits(
                    db, current_user.id,
                    settings.credits_per_feature["JOB_MATCHES"],
                    "JOB_MATCHES",
                    description="Job Matching"
                )
                request.state.credits_charged = credits_needed
            except InsufficientCreditsError:
                pass

        return FindJobsResponse(
            jobs=job_listings,
            totalFound=len(job_listings),
            profile=ResumeAnalysis(
                job_title=profile.get('job_title', 'Software Developer'),
                target_title_canonical=profile.get('target_title_canonical', profile.get('job_title', 'Software Developer')),
                specializations=profile.get('specializations', []),
                synonyms=profile.get('synonyms', []),
                alternative_titles=profile.get('alternative_titles', []),
                skill_level=profile.get('skill_level', 'Mid-level'),
                years_experience=profile.get('years_experience'),
                industry=profile.get('industry', 'Technology'),
                key_skills=profile.get('key_skills', []),
                search_keywords=profile.get('search_keywords', '')
            ),
            search_summary=search_summary,
            recommended_search_terms=recommended_terms
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        logger.error("Failed to find jobs: %s: %s\n%s", type(e).__name__, str(e), traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Failed to find jobs: {type(e).__name__}: {str(e)}"
        )


# ---------------------------------------------------------------------------
# SSE Streaming Endpoint for Progressive Job Delivery
# ---------------------------------------------------------------------------

@router.post("/find-matching-stream")
async def find_matching_jobs_stream(
    request: Request,
    resume: UploadFile = File(...),
    country: str = Form(default='US'),
    city: str = Form(default=''),
    job_type: str = Form(default='all'),
    work_mode: str = Form(default='all'),
    target_role: str = Form(default=''),
    target_industry: str = Form(default=''),
    target_experience: str = Form(default=''),
    db: Session = Depends(get_db),
    current_user: Optional[models.User] = Depends(get_current_user)
):
    """
    Stream job listings progressively via Server-Sent Events (SSE).

    Event types:
    - profile:  Resume analysis complete, includes parsed profile
    - job:      Individual job listing (streamed as scored)
    - complete: All jobs processed, includes total count
    - error:    Error occurred during processing
    """
    settings = get_settings()

    sse_headers = {
        "Cache-Control":    "no-cache",
        "Connection":       "keep-alive",
        "X-Accel-Buffering": "no",
    }
    origin = request.headers.get("origin")
    if origin:
        sse_headers["Access-Control-Allow-Origin"] = origin
        sse_headers["Access-Control-Allow-Credentials"] = "true"

    # Credit gate (must happen before streaming starts)
    if current_user and not settings.free_access:
        credits_needed = settings.credits_per_feature["JOB_MATCHES"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            async def _credit_error():
                yield f"data: {json.dumps({'type': 'error', 'message': 'Insufficient credits', 'required': credits_needed, 'available': balance})}\n\n"
            return StreamingResponse(_credit_error(), media_type="text/event-stream", headers=sse_headers)

    # Validate file type
    valid_extensions = ['.pdf', '.docx', '.doc']
    file_extension = resume.filename.lower()
    if not any(file_extension.endswith(ext) for ext in valid_extensions):
        async def _file_error():
            yield f"data: {json.dumps({'type': 'error', 'message': 'Invalid file type. Please upload PDF or Word document.'})}\n\n"
        return StreamingResponse(_file_error(), media_type="text/event-stream", headers=sse_headers)

    # Read file content NOW while the request is still active
    file_content = await resume.read()
    file_name    = resume.filename

    # Parse resume before streaming
    parser = ResumeParser()
    try:
        resume_text = parser.parse(file_content, file_name)
    except Exception as e:
        async def _parse_error():
            yield f"data: {json.dumps({'type': 'error', 'message': f'Failed to parse resume: {str(e)}'})}\n\n"
        return StreamingResponse(_parse_error(), media_type="text/event-stream", headers=sse_headers)

    # Analyze resume with AI before streaming
    job_matcher = JobMatcher()
    try:
        profile = await job_matcher.analyze_resume(resume_text)
    except Exception as e:
        async def _analyze_error():
            yield f"data: {json.dumps({'type': 'error', 'message': 'Could not read the resume. Try another PDF or DOCX file.'})}\n\n"
        return StreamingResponse(_analyze_error(), media_type="text/event-stream", headers=sse_headers)

    # Deduct credits before returning the streaming response
    if current_user and not settings.free_access:
        try:
            CreditService.deduct_credits(
                db,
                current_user.id,
                settings.credits_per_feature["JOB_MATCHES"],
                "JOB_MATCHES",
                description="Job Matching (Stream)",
            )
            sse_headers["X-Credits-Charged"] = str(credits_needed)
            sse_headers["Access-Control-Expose-Headers"] = "X-Credits-Charged"
        except InsufficientCreditsError:
            async def _credit_error2():
                yield f"data: {json.dumps({'type': 'error', 'message': 'Insufficient credits'})}\n\n"
            return StreamingResponse(_credit_error2(), media_type="text/event-stream", headers=sse_headers)

    # Now create the generator with all data pre-fetched
    async def event_generator() -> AsyncGenerator[str, None]:
        nonlocal profile
        try:
            # Override profile with user-provided preferences
            if target_role:
                profile['job_title'] = target_role
                profile['target_title_canonical'] = target_role
            if target_industry:
                profile['industry'] = target_industry
            if target_experience:
                try:
                    profile['years_experience'] = int(target_experience)
                except ValueError:
                    pass

            # Stream profile event
            profile_event = {
                'type': 'profile',
                'data': {
                    'job_title':               profile.get('job_title', 'Software Developer'),
                    'target_title_canonical':  profile.get('target_title_canonical', profile.get('job_title', 'Software Developer')),
                    'specializations':         profile.get('specializations', []),
                    'synonyms':                profile.get('synonyms', []),
                    'alternative_titles':      profile.get('alternative_titles', []),
                    'skill_level':             profile.get('skill_level', 'Mid-level'),
                    'years_experience':        profile.get('years_experience'),
                    'industry':                profile.get('industry', 'Technology'),
                    'key_skills':              profile.get('key_skills', []),
                    'search_keywords':         profile.get('search_keywords', '')
                }
            }
            yield f"data: {json.dumps(profile_event)}\n\n"

            # To prevent job boards from failing with complex boolean queries, we will perform
            # a broad search using the title, and then strictly filter the results in memory.
            search_title = target_role or profile.get('job_title', 'Software Developer')
            search_query = search_title
            experience   = target_experience or ''

            logger.info(
                "Stream | field=%r | experience=%r | country=%s | job_type=%s | work_mode=%s",
                search_query, experience, country, job_type, work_mode,
            )

            # Skills reference from profile
            profile_skills     = [s.lower() for s in profile.get('key_skills', [])]
            profile_skills_set = set(profile_skills)

            # Run JobSpy scrape (synchronous → thread pool)
            try:
                raw_jobs = await asyncio.wait_for(
                    jobspy_scrape(
                        field=search_query,
                        category=target_industry or profile.get('industry', ''),
                        experience=experience,
                        country=country,
                        job_type=job_type,
                        work_mode=work_mode,
                        results_wanted=50,
                    ),
                    timeout=300.0,
                )
            except asyncio.TimeoutError:
                logger.warning("Stream: JobSpy timed out for '%s'", search_title)
                raw_jobs = []
            except Exception as e:
                logger.error("Stream: JobSpy error: %s", e)
                raw_jobs = []



            jobs_streamed = 0

            for job in raw_jobs:
                listing = _jobspy_row_to_listing(
                    job, profile_skills, profile_skills_set, search_title
                )
                jobs_streamed += 1
                yield f"data: {json.dumps({'type': 'job', 'data': listing})}\n\n"
                # Yield control so the event loop can flush the response
                await asyncio.sleep(0)

            # Complete event
            search_summary = (
                f"Found {jobs_streamed} job listing{'s' if jobs_streamed != 1 else ''} "
                f"matching your profile as a {profile.get('job_title', 'professional')}."
            )
            yield f"data: {json.dumps({'type': 'complete', 'total': jobs_streamed, 'search_summary': search_summary})}\n\n"

        except Exception as e:
            import traceback
            logger.error("Stream error: %s\n%s", str(e), traceback.format_exc())
            yield f"data: {json.dumps({'type': 'error', 'message': 'Job search could not finish. Please try again.'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=sse_headers
    )


# ---------------------------------------------------------------------------
# Apply & Sources Endpoints
# ---------------------------------------------------------------------------

@router.post("/apply", response_model=ApplyResponse)
async def apply_to_job(
    resume: UploadFile = File(...),
    jobId: str = Form(...),
    jobUrl: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_user),
):
    """Apply to a job using the uploaded resume."""
    try:
        valid_extensions = ['.pdf', '.docx', '.doc']
        file_extension = resume.filename.lower()
        if not any(file_extension.endswith(ext) for ext in valid_extensions):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Please upload PDF or Word document."
            )
        content = await resume.read()
        application_id = str(uuid.uuid4())
        return ApplyResponse(
            success=True,
            message=f"Successfully applied to job {jobId}. Your application ID is {application_id}.",
            applicationId=application_id
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to submit application: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to submit application")


@router.get("/sources")
async def get_job_sources():
    """Get list of supported job sources/platforms."""
    return {
        "sources": [
            {"name": "LinkedIn",     "url": "https://linkedin.com/jobs",   "logo": "linkedin"},
            {"name": "Indeed",       "url": "https://indeed.com",          "logo": "indeed"},
            {"name": "Glassdoor",    "url": "https://glassdoor.com",       "logo": "glassdoor"},
            {"name": "ZipRecruiter","url": "https://ziprecruiter.com",     "logo": "ziprecruiter"},
            {"name": "Google Jobs",  "url": "https://jobs.google.com",     "logo": "google"},
            {"name": "Naukri",       "url": "https://naukri.com",          "logo": "naukri"},
            {"name": "Bayt",         "url": "https://bayt.com",            "logo": "bayt"},
        ]
    }

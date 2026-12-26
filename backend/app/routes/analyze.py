"""
Analysis endpoint for resume-job matching and resume rating

Security improvements:
- Error responses do not leak internal details or stack traces
- Internal errors are logged server-side only
"""

import asyncio
import hashlib
import json
import logging
import re
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, File, Form, UploadFile, HTTPException, Depends, Header, Request
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.schemas.models import (
    AnalyzeResponse,
    ErrorResponse,
    MatchResult,
    GapAnalysis,
    ResumeRatingResponse,
    ResumeRatingResult,
    TailorWithKeywordsResponse,
    TailorWithKeywordsResult,
    KeywordAddedDetail,
    AutoSelectKeywordsResponse,
)
from app.services.skill_validator import categorize_keywords
from app.services.resume_evidence import (
    apply_edits, canonical_skill, find_skill_evidence, job_requirements, keyword_edits,
    reflow_wrapped_lines, requirement_score, tailor_edits,
)
from app.services.resume_parser import ResumeParser
from app.services.job_scraper import JobScraper
from app.services.matcher import MatcherService
from app.services.rating_service import RatingService
from app.db.database import get_db
from app.db import models
from app.db.crud import (
    ResumeCRUD,
    ResumeVersionCRUD,
    ActivityLogCRUD,
    DashboardMetricCRUD,
    KeywordCRUD,
    SkillCRUD,
    UserStreakCRUD,
)
from app.routes.auth import get_current_user, require_user
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.services.entitlement_service import EntitlementService
from app.config import get_settings
from app.security.rate_limiter import limiter

router = APIRouter()


def _ensure_tailor_paid_access(user: models.User) -> None:
    if get_settings().free_access or EntitlementService.has_paid_access(user):
        return

    if user.plan_expires_at:
        raise HTTPException(
            status_code=403,
            detail="Your plan has expired. Upgrade to access Tailor.",
        )

    raise HTTPException(status_code=403, detail="Upgrade to access Tailor.")


@router.post(
    "",
    response_model=AnalyzeResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
@limiter.limit("10/minute")  # Per-user/per-IP rate limit for expensive AI endpoint
async def analyze_resume_job(
    request: Request,  # Required for rate limiting
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    job_url: Optional[str] = Form(None, description="Job posting URL"),
    job_text: Optional[str] = Form(None, description="Job description text"),
    save_resume: Optional[bool] = Form(
        False, description="Save resume to user account"
    ),
    resume_name: Optional[str] = Form(None, description="Name for saved resume"),
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Store user_id in request state for rate limit key function
    if current_user:
        request.state.user_id = current_user.id

    # Credit gate (this endpoint is step 1 of Tailor to JD)
    settings = get_settings()
    if current_user and not settings.free_access:
        credits_needed = settings.credits_per_feature["AI_REVIEW"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "AI Review"
                }
            )

    """
    Analyze resume against job posting

    Accepts resume file (PDF/DOCX) and either a job URL or pasted job description.
    Returns detailed matching analysis with recommendations.
    """

    # Validate input - check for None or empty/whitespace-only strings
    job_url_stripped = job_url.strip() if job_url else None
    job_text_stripped = job_text.strip() if job_text else None

    if not job_url_stripped and not job_text_stripped:
        raise HTTPException(
            status_code=400, detail="Either job_url or job_text must be provided"
        )

    # Use stripped values for further processing
    job_url = job_url_stripped
    job_text = job_text_stripped

    # Validate file type
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]

    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    try:
        # Parse resume
        resume_parser = ResumeParser()
        file_content = await resume_file.read()
        resume_text = reflow_wrapped_lines(resume_parser.parse(file_content, resume_file.filename))

        # Get job description
        job_title = None
        company = None

        if job_url:
            # Scrape job posting
            scraper = JobScraper()
            job_data = await scraper.scrape(job_url)
            job_description = job_data["clean_text"]
            job_title = job_data.get("job_title")
            company = job_data.get("company")
        else:
            # Use provided text
            job_description = job_text

        # Perform matching analysis
        matcher = MatcherService()
        try:
            result = await asyncio.wait_for(matcher.analyze(resume_text, job_description), timeout=40)
        except Exception as error:
            logger.warning("Optional job analysis unavailable: %s", type(error).__name__)
            result = MatchResult(
                match_score=0, gap_analysis=GapAnalysis(), resume_rewrite="", cover_letter="",
            )
        if not result.cover_letter or not result.gap_analysis.skills:
            result.notice = "Some AI suggestions are temporarily unavailable. You can still tailor your resume."
        requirements = job_requirements(job_description, resume_text)
        # One or two known terms say little about a posting, so prefer the model's reading of it there.
        few_terms = len(requirements) < 3 and bool(result.matched_skills or result.missing_skills)
        if few_terms:
            requirements = job_requirements(job_description, resume_text, result.missing_skills)
        result.requirements = requirements
        result.original_resume = resume_text
        if not few_terms:
            result.match_score = requirement_score(requirements)
            result.matched_skills = [term.keyword for term in requirements if term.evidence]
            result.missing_skills = [term.keyword for term in requirements if not term.evidence]
            result.ats_keywords = [term.keyword for term in requirements]
            missing_ids = {term.id for term in requirements if not term.evidence}
            result.gap_analysis.skills = [
                skill for skill in result.gap_analysis.skills if canonical_skill(skill.skill) in missing_ids
            ]
        result.resume_rewrite = ""

        # If user is authenticated, save analysis and log activity
        saved_resume_id = None
        if current_user and save_resume:
            # Save resume
            resume_data = {
                "user_id": current_user.id,
                "name": resume_name
                or f"Resume - {datetime.now().strftime('%Y-%m-%d')}",
                "raw_content": resume_text,
                "file_type": "pdf" if resume_file.filename.endswith(".pdf") else "docx",
            }
            resume = ResumeCRUD.create(db, resume_data)
            saved_resume_id = resume.id

            # Extract and save keywords from ats_keywords
            if result and result.ats_keywords:
                for kw in result.ats_keywords:
                    keyword = KeywordCRUD.get_or_create(db, kw, "ats")
                    # Associate with resume
                    if keyword not in resume.keywords:
                        resume.keywords.append(keyword)

            # Log activity
            ActivityLogCRUD.create(
                db,
                {
                    "user_id": current_user.id,
                    "activity_type": models.ActivityType.REVIEW_COMPLETED,
                    "title": f"Analyzed resume for {job_title or 'job posting'}",
                    "resume_id": resume.id,
                    "meta_data": {
                        "job_title": job_title,
                        "company": company,
                        "match_score": result.match_score if result else None,
                    },
                },
            )

            # Update streak
            UserStreakCRUD.update_streak(db, current_user.id)

            # Update dashboard metrics
            DashboardMetricCRUD.recalculate_stats(db, current_user.id)

        # Create PDF download URLs for frontend to use
        pdf_downloads = {
            "resume_pdf_endpoint": "/download/resume-pdf",
            "cover_letter_pdf_endpoint": "/download/cover-letter-pdf",
            "instructions": "POST the resume_text or cover_letter_text to these endpoints to download PDFs",
        }

        # Categorize missing skills for frontend skill selection popup
        keyword_cats = None
        missing_terms = [term.keyword for term in requirements if not term.evidence]
        if missing_terms:
            category_display_names = {
                "technical_skills": "Technical Skills",
                "frameworks_libraries": "Frameworks & Libraries",
                "tools_platforms": "Tools & Platforms",
                "databases": "Databases",
                "methodologies": "Methodologies",
                "other": "Other",
            }
            raw_categories = categorize_keywords(missing_terms)
            keyword_cats = [
                {
                    "category": cat_key,
                    "display_name": category_display_names.get(cat_key, cat_key.replace("_", " ").title()),
                    "keywords": cat_keywords,
                }
                for cat_key, cat_keywords in raw_categories.items()
                if cat_keywords
            ]

        response_data = {
            "success": True,
            "job_title": job_title,
            "company": company,
            "result": result,
            "pdf_downloads": pdf_downloads,
            "keyword_categories": keyword_cats,
        }

        if saved_resume_id:
            response_data["saved_resume_id"] = saved_resume_id

        # Deduct credits after successful processing
        if current_user and not settings.free_access:
            try:
                CreditService.deduct_credits(db, current_user.id, settings.credits_per_feature["AI_REVIEW"], "AI_REVIEW", description="AI Resume Analysis")
                request.state.credits_charged = credits_needed
            except InsufficientCreditsError:
                pass

        return AnalyzeResponse(**response_data)

    except ValueError as e:
        logger.warning("Validation error in analyze: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Analysis error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Analysis failed")


@router.post("/save-tailored")
async def save_tailored_resume(
    resume_id: str = Form(..., description="Original resume ID"),
    tailored_content: str = Form(..., description="Tailored resume content"),
    job_title: Optional[str] = Form(None, description="Job title"),
    company: Optional[str] = Form(None, description="Company name"),
    match_score: Optional[int] = Form(None, description="Match score"),
    changes_made: Optional[str] = Form(None, description="JSON string of changes made"),
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """
    Save a tailored version of a resume
    """
    try:
        # Verify resume belongs to user
        resume = ResumeCRUD.get_by_id(db, resume_id)
        if not resume or resume.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Create resume version
        import json

        version_data = {
            "resume_id": resume_id,
            "name": f"Tailored - {job_title or 'Job'} at {company or 'Company'}",
            "job_target": job_title,
            "company_target": company,
            "tailored_content": tailored_content,
            "match_score": match_score,
            "changes_made": json.loads(changes_made) if changes_made else None,
            "tag": models.ResumeTag.CURRENT,
        }
        version = ResumeVersionCRUD.create(db, version_data)

        # Log activity
        ActivityLogCRUD.create(
            db,
            {
                "user_id": current_user.id,
                "activity_type": models.ActivityType.RESUME_TAILORED,
                "title": f"Tailored resume for {job_title or 'job'} at {company or 'company'}",
                "resume_id": resume_id,
                "meta_data": {
                    "version_id": version.id,
                    "match_score": match_score,
                },
            },
        )

        # Update streak
        UserStreakCRUD.update_streak(db, current_user.id)

        # Update dashboard metrics
        DashboardMetricCRUD.recalculate_stats(db, current_user.id)

        return {
            "success": True,
            "version_id": version.id,
            "message": "Tailored resume saved successfully",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to save tailored resume: %s", type(e).__name__)
        raise HTTPException(
            status_code=500, detail="Failed to save tailored resume"
        )


@router.get("/history")
async def get_analysis_history(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
    limit: int = 10,
):
    """
    Get user's resume analysis history
    """
    try:
        # Get recent analysis activities
        activities = ActivityLogCRUD.get_by_user(db, current_user.id, limit=limit)

        # Filter for analysis-related activities
        analysis_activities = [
            a
            for a in activities
            if a.activity_type
            in [
                models.ActivityType.REVIEW_COMPLETED,
                models.ActivityType.RESUME_TAILORED,
            ]
        ]

        return {
            "history": [
                {
                    "id": a.id,
                    "type": a.activity_type.value,
                    "title": a.title,
                    "timestamp": a.created_at.isoformat() if a.created_at else None,
                    "metadata": a.meta_data,
                }
                for a in analysis_activities
            ]
        }
    except Exception as e:
        logger.error("Failed to get history: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to get history")


@router.post(
    "/rate-resume",
    response_model=ResumeRatingResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
@limiter.limit("10/minute")  # Per-user/per-IP rate limit for expensive AI endpoint
async def rate_resume(
    request: Request,  # Required for rate limiting
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    role_hint: Optional[str] = Form(
        None, description="Optional role hint extracted from client-side resume parsing"
    ),
    target_role: Optional[str] = Form(None, max_length=120),
    target_industry: Optional[str] = Form(
        None, description="User-specified target industry for more accurate rating"
    ),
    target_experience: Optional[str] = Form(
        None, description="User-specified experience level (0, 1, 2, 5, 7, 10)"
    ),
    save_resume: Optional[bool] = Form(
        False, description="Save resume to user account"
    ),
    resume_name: Optional[str] = Form(None, description="Name for saved resume"),
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Analyze and rate resume against current job market standards

    Accepts resume file (PDF/DOCX) and returns comprehensive rating including:
    - Overall score out of 100
    - ATS compatibility score
    - Content quality score
    - Skills presentation score
    - Strengths and weaknesses
    - Improvement suggestions
    - Current market trends
    - Keywords analysis

    Does NOT require a job description - evaluates resume on its own merits.
    """
    # Store user_id in request state for rate limit key function
    if current_user:
        request.state.user_id = current_user.id

    # Credit gate
    settings = get_settings()
    if current_user and not settings.free_access:
        credits_needed = settings.credits_per_feature["AI_REVIEW"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "Resume Rating"
                }
            )

    logger.info(f"[RATE-RESUME] Request received from user: {current_user.id if current_user else 'anonymous'}")

    # Validate file type
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]

    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    try:
        # Parse resume
        logger.info("[RATE-RESUME] Parsing resume file...")
        resume_parser = ResumeParser()
        file_content = await resume_file.read()
        resume_text = resume_parser.parse(file_content, resume_file.filename)
        logger.info(f"[RATE-RESUME] Resume parsed successfully, length: {len(resume_text)} chars")

        # Explicitly check for AI API keys before proceeding
        settings = get_settings()
        if not settings.openai_api_key:
            logger.error("[RATE-RESUME] Missing OPENAI_API_KEY environment variable")
            raise HTTPException(
                status_code=500,
                detail="Server configuration error: Missing AI API keys. Please contact support."
            )

        # Pass role_hint directly — industry & experience are separate parameters
        effective_role_hint = role_hint or ""

        # Perform rating analysis with global timeout
        rating_service = RatingService()
        try:
            # Bound the combined writing and scoring requests.
            result = await asyncio.wait_for(
                rating_service.analyze(
                    resume_text,
                    role_hint=effective_role_hint,
                    target_industry=target_industry or "",
                    target_experience=target_experience or "",
                    target_role=target_role or "",
                ),
                timeout=80.0,
            )
        except asyncio.TimeoutError:
            print("\n⏱️  GLOBAL TIMEOUT: Resume rating took too long (80s limit)")
            raise HTTPException(
                status_code=504,
                detail="Resume rating is taking too long. The AI service may be experiencing high load. Please try again in a moment.",
            )

        # Compute growth recommendations (deterministic, no LLM needed)
        from app.services.growth_service import get_growth_recommendations
        growth_data = get_growth_recommendations(
            target_role=target_role or role_hint or "",
            target_experience=target_experience or "",
        )
        result.growth_recommendations = growth_data

        # If user is authenticated, save resume and log activity
        saved_resume_id = None
        if current_user and save_resume:
            # Save resume
            resume_data = {
                "user_id": current_user.id,
                "name": resume_name
                or f"Resume - {datetime.now().strftime('%Y-%m-%d')}",
                "raw_content": resume_text,
                "file_type": "pdf" if resume_file.filename.endswith(".pdf") else "docx",
            }
            resume = ResumeCRUD.create(db, resume_data)
            saved_resume_id = resume.id

            # Log activity
            ActivityLogCRUD.create(
                db,
                {
                    "user_id": current_user.id,
                    "activity_type": models.ActivityType.REVIEW_COMPLETED,
                    "title": f"Resume rated: {result.overall_score}/100",
                    "resume_id": resume.id,
                    "meta_data": {
                        "overall_score": result.overall_score,
                        "ats_score": result.ats_score,
                        "content_score": result.content_score,
                        "skills_score": result.skills_score,
                    },
                },
            )

            # Update streak
            UserStreakCRUD.update_streak(db, current_user.id)

            # Update dashboard metrics
            DashboardMetricCRUD.recalculate_stats(db, current_user.id)

        # Always persist the rating scores to dashboard_metrics (even without save_resume)
        if current_user:
            try:
                rating_payload = {
                    "overallScore": result.overall_score,
                    "atsScore": result.ats_score,
                    "contentScore": result.content_score,
                    "skillsScore": result.skills_score,
                    "categoryRatings": {
                        "impact": getattr(result, "impact_score", None) or int(((result.overall_score or 0) + (result.ats_score or 0)) / 2),
                        "formatting": getattr(result, "formatting_score", None) or (result.content_score or 0),
                    },
                }
                DashboardMetricCRUD.save_rating(db, current_user.id, rating_payload)
            except Exception as rating_save_err:
                logger.warning("[RATE-RESUME] Failed to persist rating (non-fatal): %s", rating_save_err)

        response_data = {
            "success": True,
            "result": result,
            "resume_fingerprint": hashlib.sha256(file_content).hexdigest(),
        }

        if saved_resume_id:
            response_data["saved_resume_id"] = saved_resume_id

        # Deduct credits after successful processing
        if current_user and not settings.free_access:
            try:
                CreditService.deduct_credits(db, current_user.id, settings.credits_per_feature["AI_REVIEW"], "AI_REVIEW", description="Resume Rating")
                request.state.credits_charged = credits_needed
            except InsufficientCreditsError:
                pass

        return ResumeRatingResponse(**response_data)

    except ValueError as e:
        error_msg = str(e)
        if "configured" in error_msg.lower() or "credentials" in error_msg.lower():
            logger.error("[RATE-RESUME] Configuration error: %s", error_msg)
            raise HTTPException(status_code=500, detail="Server configuration error. Please contact support.")
            
        logger.warning("[RATE-RESUME] Validation error: %s", error_msg)
        raise HTTPException(status_code=400, detail=error_msg)
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        import traceback
        logger.error("[RATE-RESUME] Rating error: %s", type(e).__name__)
        logger.error("[RATE-RESUME] Traceback: %s", traceback.format_exc())

        # Check if this is a rate limit error
        error_str = str(e).lower()
        if (
            "quota" in error_str
            or "rate limit" in error_str
            or "429" in error_str
            or "resource_exhausted" in error_str
        ):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Please try again later.",
            )

        raise HTTPException(status_code=500, detail=f"Rating analysis failed: {type(e).__name__}")


@router.post("/ai-insights")
@limiter.limit("5/minute")
async def get_ai_insights(
    request: Request,
    resume_text: str = Form(..., description="Parsed resume text content"),
    inferred_role: str = Form("", description="Inferred job role from resume"),
    experience_level: str = Form("", description="User's experience level label"),
    current_user: Optional[models.User] = Depends(get_current_user),
):
    """
    Generate AI-powered insights for the resume rating tabs.

    Returns missing keywords, career insights, certifications,
    and adaptation strategy — all via parallel OpenAI calls.
    """
    if current_user:
        request.state.user_id = current_user.id

    if not resume_text or len(resume_text.strip()) < 50:
        raise HTTPException(status_code=400, detail="Resume text is too short for analysis.")

    try:
        from app.services.ai_insights_service import AIInsightsService
        from app.services.market_data_service import market_data_service

        # Fetch KB-curated certifications and career pivots to ground the GPT-4o prompts.
        # Only inject KB pivots when the KB match is confident enough to be relevant;
        # otherwise let GPT-4o generate purely from the resume.
        kb_certifications = []
        kb_pivots = []
        try:
            local_data = market_data_service._get_from_local_documents(inferred_role)
            if local_data:
                role_confidence = local_data.get("role_confidence", 0)
                kb_certifications = local_data.get("certifications", [])
                if role_confidence >= 65:
                    kb_pivots = local_data.get("pivot_recommendations", [])
                else:
                    logger.info(
                        "[AI-INSIGHTS] KB role_confidence=%s < 65 for '%s'; "
                        "skipping KB pivots to avoid contamination",
                        role_confidence, inferred_role,
                    )
        except Exception as kb_err:
            logger.warning("[AI-INSIGHTS] KB fetch failed (non-fatal): %s", kb_err)

        service = AIInsightsService()
        result = await asyncio.wait_for(
            service.fetch_all(
                resume_text,
                inferred_role,
                kb_certifications=kb_certifications,
                kb_pivots=kb_pivots,
                experience_level=experience_level,
            ),
            timeout=45.0,
        )
        return {"success": True, "insights": result}

    except asyncio.TimeoutError:
        logger.error("[AI-INSIGHTS] Timed out after 45s")
        raise HTTPException(
            status_code=504,
            detail="AI insights generation timed out. Please try again.",
        )
    except ValueError as e:
        logger.error("[AI-INSIGHTS] Config error: %s", e)
        raise HTTPException(status_code=500, detail="Server configuration error.")
    except Exception as e:
        logger.error("[AI-INSIGHTS] Error: %s", type(e).__name__)
        raise HTTPException(
            status_code=500,
            detail=f"AI insights generation failed: {type(e).__name__}",
        )


def _get_grade_from_score(score: int) -> str:
    """Convert numeric score to letter grade"""
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


@router.post(
    "/tailor-with-keywords",
    response_model=TailorWithKeywordsResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Propose evidence-backed resume edits",
)
@limiter.limit("10/minute")
async def tailor_with_keywords(
    request: Request,
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    job_description: str = Form(..., description="Full job description text"),
    selected_keywords: str = Form(..., description="JSON array of selected keywords"),
    keyword_evidence: str = Form("{}", description="Candidate-confirmed examples by requirement ID"),
    enhancement_mode: str = Form("keywords_grammar"),
    matched_skills: str = Form("[]", description="JSON array of matched skills from Phase 1"),
    match_score: int = Form(0, description="Match score from Phase 1"),
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Propose edits from the posting and the candidate's own evidence."""
    request.state.user_id = current_user.id
    settings = get_settings()
    _ensure_tailor_paid_access(current_user)
    credits_needed = 0 if settings.free_access else settings.credits_per_feature["TAILOR_TO_JD"]
    if credits_needed and (balance := CreditService.check_balance(db, current_user.id)) < credits_needed:
        raise HTTPException(status_code=402, detail={
            "error": "insufficient_credits", "required": credits_needed,
            "available": balance, "feature": "Tailor to JD",
        })

    if resume_file.content_type not in {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")
    try:
        selected = json.loads(selected_keywords)
        confirmed = json.loads(keyword_evidence)
        if not isinstance(selected, list) or not all(isinstance(value, str) for value in selected):
            raise ValueError("Select keywords from the job posting.")
        if not isinstance(confirmed, dict) or not all(isinstance(value, str) for value in confirmed.values()):
            raise ValueError("Provide a short example for each confirmed skill.")
        if not selected and enhancement_mode != "full":
            raise ValueError("Select at least one keyword, or choose Full Enhancement.")
        resume_text = reflow_wrapped_lines(
            ResumeParser().parse(await resume_file.read(), resume_file.filename)
        )
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    selected = selected[:60]
    requirements = job_requirements(job_description, resume_text, selected)
    selected_ids = {canonical_skill(term) for term in selected}
    # A full rewrite also uses the posting's name for every skill the resume already shows.
    supported_ids = {row.id for row in requirements if row.evidence} if enhancement_mode == "full" else set()
    edits = keyword_edits(resume_text, requirements, list(selected_ids | supported_ids), confirmed)
    notice = ""
    if enhancement_mode == "full":
        try:
            edits = await tailor_edits(resume_text, job_description, requirements, edits)
        except Exception as error:
            logger.warning("Optional Tailor wording review unavailable: %s", type(error).__name__)
            notice = "AI rewrites are temporarily unavailable. Please try again in a moment."
    tailored_resume = apply_edits(resume_text, edits)
    final_requirements = job_requirements(job_description, tailored_resume, selected)
    new_ids = {row.id for row in requirements if not row.evidence}
    added = [
        KeywordAddedDetail(keyword=row.keyword, location="Additional experience", context=row.evidence or "")
        for row in final_requirements if row.id in new_ids and row.evidence
    ]
    skipped = [
        {"keyword": row.keyword, "reason": "A supporting example is needed."}
        for row in final_requirements if row.id in selected_ids and not row.evidence
    ]
    if credits_needed:
        try:
            CreditService.deduct_credits(
                db, current_user.id, credits_needed, "TAILOR_TO_JD", description="Tailor to JD",
            )
            request.state.credits_charged = credits_needed
        except InsufficientCreditsError:
            pass
    return TailorWithKeywordsResponse(result=TailorWithKeywordsResult(
        original_resume=resume_text, notice=notice, edits=edits, requirements=requirements,
        tailored_resume=tailored_resume, keywords_added=added, keywords_skipped=skipped,
        estimated_new_match_score=requirement_score(final_requirements),
        improvements_summary=f"{len(edits)} proposed resume edits.",
    ))


@router.post(
    "/auto-select-keywords",
    response_model=AutoSelectKeywordsResponse,
    summary="Find keywords supported by the resume",
)
@limiter.limit("15/minute")
async def auto_select_keywords(
    request: Request,
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    missing_keywords: str = Form(..., description="JSON array of missing keywords"),
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Return only candidates with a supporting resume excerpt."""
    request.state.user_id = current_user.id
    _ensure_tailor_paid_access(current_user)
    try:
        candidates = json.loads(missing_keywords)
        if not isinstance(candidates, list) or not all(isinstance(term, str) for term in candidates):
            raise ValueError("Send a list of keywords.")
        resume_text = ResumeParser().parse(await resume_file.read(), resume_file.filename)
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    evidence = {
        term: excerpt for term in candidates[:60]
        if (excerpt := find_skill_evidence(resume_text, term))
    }
    return AutoSelectKeywordsResponse(selected_keywords=list(evidence), reasoning=evidence)

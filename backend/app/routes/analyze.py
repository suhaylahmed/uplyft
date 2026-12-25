"""
Analysis endpoint for resume-job matching and resume rating

Security improvements:
- Error responses do not leak internal details or stack traces
- Internal errors are logged server-side only
"""

import asyncio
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
    ProjectEnhancement,
    AutoSelectKeywordsResponse,
)
from app.services.skill_validator import categorize_keywords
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
    if get_settings().tailor_is_free or EntitlementService.has_paid_access(user):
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
    if current_user and not settings.tailor_is_free:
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
        resume_text = resume_parser.parse(file_content, resume_file.filename)

        print(f"\n{'=' * 60}")
        print("PARSED RESUME CONTENT")
        print(f"{'=' * 60}")
        print(resume_text[:1500] + "..." if len(resume_text) > 1500 else resume_text)
        print(f"{'=' * 60}\n")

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
        result = await matcher.analyze(resume_text, job_description)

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
        if result.missing_skills:
            category_display_names = {
                "technical_skills": "Technical Skills",
                "frameworks_libraries": "Frameworks & Libraries",
                "tools_platforms": "Tools & Platforms",
                "databases": "Databases",
                "methodologies": "Methodologies",
                "other": "Other",
            }
            raw_categories = categorize_keywords(result.missing_skills)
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
        if current_user and not settings.tailor_is_free:
            try:
                CreditService.deduct_credits(db, current_user.id, settings.credits_per_feature["AI_REVIEW"], "AI_REVIEW", description="AI Resume Analysis")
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
    if current_user:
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

        print(f"\n{'=' * 60}")
        print("RESUME RATING - PARSED CONTENT")
        print(f"{'=' * 60}")
        print(resume_text[:1500] + "..." if len(resume_text) > 1500 else resume_text)
        print(f"{'=' * 60}\n")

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
            # Wrap the analysis in an 80-second timeout (web-search market calls can be slow)
            result = await asyncio.wait_for(
                rating_service.analyze(
                    resume_text,
                    role_hint=effective_role_hint,
                    target_industry=target_industry or "",
                    target_experience=target_experience or "",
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
            target_role=role_hint or "",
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
        }

        if saved_resume_id:
            response_data["saved_resume_id"] = saved_resume_id

        # Deduct credits after successful processing
        if current_user:
            try:
                CreditService.deduct_credits(db, current_user.id, settings.credits_per_feature["AI_REVIEW"], "AI_REVIEW", description="Resume Rating")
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
    and adaptation strategy — all via parallel gpt-4o calls.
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
    summary="Phase 2: Inject selected keywords into resume",
)
@limiter.limit("10/minute")
async def tailor_with_keywords(
    request: Request,
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    job_description: str = Form(..., description="Full job description text"),
    selected_keywords: str = Form(..., description="JSON array of selected keywords"),
    enhancement_mode: str = Form("keywords_grammar", description="'keywords_grammar' or 'full'"),
    matched_skills: str = Form("[]", description="JSON array of matched skills from Phase 1"),
    match_score: int = Form(0, description="Match score from Phase 1"),
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Inject user-selected keywords into resume strategically."""
    import json as json_module

    request.state.user_id = current_user.id

    # Credit gate
    settings = get_settings()
    _ensure_tailor_paid_access(current_user)
    credits_needed = 0 if settings.tailor_is_free else settings.credits_per_feature.get("TAILOR_TO_JD", 4)
    balance = CreditService.check_balance(db, current_user.id)
    if balance < credits_needed:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "insufficient_credits",
                "required": credits_needed,
                "available": balance,
                "feature": "Tailor to JD"
            }
        )

    # Validate file type
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    # Parse form data
    try:
        keywords_list = json_module.loads(selected_keywords)
        matched_list = json_module.loads(matched_skills)
    except (json_module.JSONDecodeError, TypeError) as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON in form fields: {e}")

    if not keywords_list:
        raise HTTPException(status_code=400, detail="selected_keywords must contain at least one keyword")

    if enhancement_mode not in ("keywords_grammar", "full"):
        raise HTTPException(status_code=400, detail="enhancement_mode must be 'keywords_grammar' or 'full'")

    try:
        # Parse resume
        resume_parser = ResumeParser()
        file_content = await resume_file.read()
        resume_text = resume_parser.parse(file_content, resume_file.filename)

        # Extract real contact info BEFORE it gets redacted in the prompt builder
        _tw_email_m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", resume_text)
        _tw_phone_m = re.search(r"(?<!\d)(?:\+?1[\s.\-]?)?\(?[0-9]{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4}(?!\d)", resume_text)
        _tw_real_email = _tw_email_m.group(0) if _tw_email_m else ""
        _tw_real_phone = _tw_phone_m.group(0).strip() if _tw_phone_m else ""

        # Build prompt
        from app.services.prompt_builder import PromptBuilder
        from app.services.openai_client import OpenAIClient

        prompt = PromptBuilder.build_jd_keyword_injection_prompt(
            resume_text=resume_text,
            job_description=job_description,
            selected_keywords=keywords_list,
            matched_skills=matched_list,
            enhancement_mode=enhancement_mode,
        )

        # Call LLM
        llm_client = OpenAIClient()
        result_data = await llm_client.generate(
            prompt,
            temperature=0.0,
            max_output_tokens=16384,
        )

        # Parse response
        if not isinstance(result_data, dict):
            try:
                result_data = json_module.loads(result_data) if isinstance(result_data, str) else result_data
            except (json_module.JSONDecodeError, TypeError):
                raise HTTPException(status_code=502, detail="AI returned invalid response. Please try again.")

        # Handle {"response": "..."} wrapping
        if "tailored_resume" not in result_data and "response" in result_data:
            try:
                inner = json_module.loads(result_data["response"]) if isinstance(result_data["response"], str) else result_data["response"]
                if isinstance(inner, dict) and "tailored_resume" in inner:
                    result_data = inner
            except (json_module.JSONDecodeError, TypeError):
                pass

        tailored_resume = result_data.get("tailored_resume", "")
        if not tailored_resume.strip():
            raise HTTPException(status_code=502, detail="AI returned empty resume. Please try again.")

        # Restore real contact info that was redacted before the LLM saw the prompt
        if _tw_real_email:
            tailored_resume = tailored_resume.replace("[EMAIL_REDACTED]", _tw_real_email)
        if _tw_real_phone:
            tailored_resume = tailored_resume.replace("[PHONE_REDACTED]", _tw_real_phone)

        # Build result
        keywords_added = []
        for item in result_data.get("keywords_added", []):
            if isinstance(item, dict):
                keywords_added.append(KeywordAddedDetail(
                    keyword=item.get("keyword", ""),
                    location=item.get("location", ""),
                    context=item.get("context", ""),
                ))

        project_enhancements = []
        for item in result_data.get("project_enhancements", []):
            if isinstance(item, dict):
                project_enhancements.append(ProjectEnhancement(
                    project_name=item.get("project_name", ""),
                    keywords_added=item.get("keywords_added", []),
                    original_snippet=item.get("original_snippet", ""),
                    enhanced_snippet=item.get("enhanced_snippet", ""),
                ))

        result = TailorWithKeywordsResult(
            tailored_resume=tailored_resume,
            keywords_added=keywords_added,
            keywords_skipped=result_data.get("keywords_skipped", []),
            project_enhancements=project_enhancements,
            estimated_new_match_score=result_data.get("estimated_new_match_score", 0),
            improvements_summary=result_data.get("improvements_summary", ""),
            cover_letter=result_data.get("cover_letter", ""),
        )

        # Deduct credits
        try:
            if credits_needed:
                CreditService.deduct_credits(
                    db, current_user.id,
                    credits_needed,
                    "TAILOR_TO_JD",
                    description="Tailor to JD (keyword injection)"
                )
        except InsufficientCreditsError:
            pass

        # Save tailored resume PDF to Supabase Storage for the My Resumes section
        try:
            import re as re_mod
            import time as time_mod
            from app.services.storage_service import upload_resume as upload_resume_fn
            from app.services.pdf_service import text_to_pdf
            from app.db.crud import GeneratedResumeCRUD as GenResumeCRUD

            ts = int(time_mod.time())
            safe_name = re_mod.sub(r'[^\w.-]', '_', resume_file.filename or 'resume')
            tailored_pdf = text_to_pdf(tailored_resume)
            tailored_path = f"{current_user.id}/tailored_{ts}_{safe_name}.pdf"
            upload_resume_fn(tailored_path, tailored_pdf, "application/pdf")
            GenResumeCRUD.create(db, {
                "user_id": current_user.id,
                "resume_type": "enhanced",
                "display_name": f"Tailored — {resume_file.filename or 'Resume'}",
                "storage_path": tailored_path,
                "original_filename": resume_file.filename,
            })
        except Exception as store_err:
            logger.warning("[TAILOR-KEYWORDS] Storage save failed (non-fatal): %s", store_err)

        return TailorWithKeywordsResponse(success=True, result=result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[TAILOR-KEYWORDS] Error: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail="Failed to tailor resume. Please try again.")


@router.post(
    "/auto-select-keywords",
    response_model=AutoSelectKeywordsResponse,
    summary="AI auto-selects keywords user likely possesses",
)
@limiter.limit("15/minute")
async def auto_select_keywords(
    request: Request,
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    missing_keywords: str = Form(..., description="JSON array of missing keywords"),
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Let AI decide which missing keywords the user likely possesses."""
    import json as json_module

    request.state.user_id = current_user.id
    _ensure_tailor_paid_access(current_user)

    # Validate file type
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    try:
        keywords_list = json_module.loads(missing_keywords)
    except (json_module.JSONDecodeError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid JSON in missing_keywords")

    if not keywords_list:
        return AutoSelectKeywordsResponse(selected_keywords=[], reasoning={})

    try:
        # Parse resume
        resume_parser = ResumeParser()
        file_content = await resume_file.read()
        resume_text = resume_parser.parse(file_content, resume_file.filename)

        # Build prompt
        from app.services.prompt_builder import PromptBuilder
        from app.services.openai_client import OpenAIClient

        prompt = PromptBuilder.build_auto_select_prompt(
            resume_text=resume_text,
            missing_keywords=keywords_list,
        )

        # Call LLM
        llm_client = OpenAIClient()
        result_data = await llm_client.generate(prompt, temperature=0.0)

        # Parse response
        if not isinstance(result_data, dict):
            try:
                result_data = json_module.loads(result_data) if isinstance(result_data, str) else result_data
            except (json_module.JSONDecodeError, TypeError):
                return AutoSelectKeywordsResponse(selected_keywords=[], reasoning={})

        # Handle {"response": "..."} wrapping
        if "selected_keywords" not in result_data and "response" in result_data:
            try:
                inner = json_module.loads(result_data["response"]) if isinstance(result_data["response"], str) else result_data["response"]
                if isinstance(inner, dict):
                    result_data = inner
            except (json_module.JSONDecodeError, TypeError):
                pass

        selected = result_data.get("selected_keywords", [])
        reasoning = result_data.get("reasoning", {})

        # Validate: only return keywords that were in the original list
        valid_keywords = [kw for kw in selected if kw in keywords_list]

        return AutoSelectKeywordsResponse(
            selected_keywords=valid_keywords,
            reasoning={k: v for k, v in reasoning.items() if k in valid_keywords},
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[AUTO-SELECT] Error: {type(e).__name__}: {e}")
        return AutoSelectKeywordsResponse(selected_keywords=[], reasoning={})

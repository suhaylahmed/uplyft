"""
Resume enhancement endpoint for standalone resume improvement

Security improvements:
- Error responses do not leak internal details
"""

import json
import logging
import re
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, File, Form, UploadFile, HTTPException, Depends, Request
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.schemas.models import (
    ResumeEnhancementResponse,
    ErrorResponse,
    ResumeEnhancementResult,
)
from app.services.resume_parser import ResumeParser
from app.services.openai_client import OpenAIClient
from app.services.prompt_builder import PromptBuilder
from app.db.database import get_db
from app.db import models
import time
from app.db.crud import ResumeCRUD, ActivityLogCRUD, GeneratedResumeCRUD
from app.services.storage_service import upload_resume, get_signed_url
from app.services.pdf_service import text_to_pdf
from app.routes.auth import get_current_user
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.config import get_settings
from app.security.rate_limiter import limiter


router = APIRouter()


@router.post(
    "",
    response_model=ResumeEnhancementResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
@limiter.limit("10/minute")
async def enhance_resume(
    request: Request,  # Per-user/per-IP rate limit for expensive AI endpoint
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    enhancement_mode: Optional[str] = Form(
        "full", description="Enhancement mode: 'full' for complete overhaul, 'keywords_grammar' for targeted keyword injection and grammar fixes only"
    ),
    missing_keywords: Optional[str] = Form(
        None, description="JSON array of missing keywords from resume rating"
    ),
    inferred_role: Optional[str] = Form(
        None, description="Inferred target role from resume rating"
    ),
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

    # Credit gate
    settings = get_settings()
    if current_user:
        credits_needed = settings.credits_per_feature["ENHANCE_RESUME"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "Enhance Resume"
                }
            )

    logger.info(f"[ENHANCE] Request received from user: {current_user.id if current_user else 'anonymous'}")

    """
    Enhance a resume with AI-powered improvements

    Accepts resume file (PDF/DOCX) and returns enhanced version with:
    - Improved content and wording
    - ATS keywords added naturally
    - Optimized action verbs

    Maintains user's original experience and skills.
    """

    # Validate file type
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]

    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    try:
        # Parse resume
        logger.info("[ENHANCE] Parsing resume file...")
        resume_parser = ResumeParser()
        file_content = await resume_file.read()
        resume_text = resume_parser.parse(file_content, resume_file.filename)
        logger.info(f"[ENHANCE] Resume parsed successfully, length: {len(resume_text)} chars")

        
        # Explicitly check for AI API keys before proceeding
        settings = get_settings()
        if not settings.openai_api_key:
            logger.error("[ENHANCE] Missing OPENAI_API_KEY environment variable")
            raise HTTPException(
                status_code=500,
                detail="Server configuration error: Missing AI API keys. Please contact support."
            )

        # Build enhancement prompt with keyword context from rating
        prompt_builder = PromptBuilder()

        # ------------------------------------------------------------------
        # Always compute present + missing keywords server-side so the
        # enhancement prompt has full context regardless of whether the user
        # came from the /resume-rating page or uploaded directly.
        # ------------------------------------------------------------------
        role_hint = (inferred_role or "").strip()
        present_keywords: list[str] = []
        computed_missing_keywords: list[str] = []
        detected_role = role_hint

        try:
            from app.services.ats_scorer import INDUSTRY_KEYWORDS, infer_industry_bucket
            from app.services.rating_service import RatingService

            rating_svc = RatingService()

            # 1. Detect role → bucket
            bucket = infer_industry_bucket(role_hint, resume_text)
            if not detected_role:
                detected_role = rating_svc._extract_job_role(
                    resume_text, rating_svc.scorer.score_resume(resume_text)
                )

            # 2. Extract what keywords ARE in the resume
            extracted = []
            try:
                extracted = rating_svc.scorer._extract_skills_from_resume(resume_text)
            except Exception:
                pass
            extracted += rating_svc._extract_resume_keywords_from_text(resume_text)
            present_set = {kw.lower().strip() for kw in extracted if kw and len(kw.strip()) >= 2}
            present_keywords = sorted(present_set)

            # 3. Get benchmark keywords (KB-first, static fallback — same source as rating page)
            benchmark_tuples = rating_svc._deterministic_role_keyword_benchmark(
                inferred_role=detected_role or role_hint,
                resume_text=resume_text,
            )
            benchmark_all = [kw for kw, _, _ in benchmark_tuples]

            # 4. Compute which benchmark keywords are missing (not found in resume)
            resume_lower = resume_text.lower()
            for kw in benchmark_all:
                kw_lower = kw.lower().strip()
                if kw_lower in present_set:
                    continue
                if rating_svc._keyword_in_text(kw_lower, resume_lower):
                    continue
                computed_missing_keywords.append(kw)

            logger.info(
                "[ENHANCE] Bucket=%s, Present=%d, Missing=%d",
                bucket, len(present_keywords), len(computed_missing_keywords),
            )
        except Exception as kw_err:
            logger.warning("[ENHANCE] Could not compute keywords: %s", kw_err)

        # If frontend passed missing_keywords from rating, merge them in
        # (they may include keywords from a previous rating session)
        if missing_keywords:
            try:
                raw = json.loads(missing_keywords)
                if isinstance(raw, list):
                    frontend_kws = [
                        str(kw.get("keyword", kw) if isinstance(kw, dict) else kw).strip()
                        for kw in raw if kw
                    ]
                    existing_lower = {kw.lower() for kw in computed_missing_keywords}
                    for kw in frontend_kws:
                        if kw.lower() not in existing_lower:
                            computed_missing_keywords.append(kw)
            except (ValueError, TypeError):
                logger.warning("[ENHANCE] Could not parse missing_keywords JSON")

        # Keywords already come from role-specific INDUSTRY_KEYWORDS — no extra filtering needed

        # Extract real contact info BEFORE it gets redacted in the prompt builder,
        # so we can restore it in the LLM output (which will contain placeholders).
        _email_match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", resume_text)
        _phone_match = re.search(r"(?<!\d)(?:\+?1[\s.\-]?)?\(?[0-9]{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4}(?!\d)", resume_text)
        _real_email = _email_match.group(0) if _email_match else ""
        _real_phone = _phone_match.group(0).strip() if _phone_match else ""

        effective_mode = (enhancement_mode or "full").strip().lower()
        if effective_mode == "keywords_grammar":
            prompt = prompt_builder.build_keywords_grammar_prompt(
                resume_text,
                missing_keywords=computed_missing_keywords[:100],
                present_keywords=present_keywords,
                inferred_role=detected_role,
            )
        else:
            prompt = prompt_builder.build_resume_enhancement_prompt(
                resume_text,
                missing_keywords=computed_missing_keywords[:100],
                present_keywords=present_keywords,
                inferred_role=detected_role,
            )

        # Call OpenAI for enhancement — temperature=0 for deterministic output
        # 16384 tokens needed: full enhanced resume (~3k tokens) + improvements,
        # keywords, grammar fixes, action verbs, and scores in JSON
        llm_client = OpenAIClient()
        enhancement_result = await llm_client.generate(
            prompt,
            temperature=0.0,
            max_output_tokens=16384,
        )

        # Parse the result
        if isinstance(enhancement_result, dict):
            result_data = enhancement_result
        else:
            try:
                result_data = (
                    json.loads(enhancement_result)
                    if isinstance(enhancement_result, str)
                    else enhancement_result
                )
            except (json.JSONDecodeError, TypeError) as parse_err:
                logger.error("[ENHANCE] Failed to parse AI response: %s", parse_err)
                raise HTTPException(status_code=502, detail="AI returned an invalid response. Please try again.")

        # Handle fallback {"response": "..."} wrapping from OpenAI client
        if "enhanced_resume" not in result_data and "response" in result_data:
            try:
                inner = json.loads(result_data["response"]) if isinstance(result_data["response"], str) else result_data["response"]
                if isinstance(inner, dict) and "enhanced_resume" in inner:
                    result_data = inner
            except (json.JSONDecodeError, TypeError):
                pass

        # Build the result object
        raw_keywords_added = result_data.get("ats_keywords_added", [])
        enhanced_text = result_data.get("enhanced_resume", "")

        # Restore real contact info that was redacted before the LLM saw the prompt
        if enhanced_text:
            if _real_email:
                enhanced_text = enhanced_text.replace("[EMAIL_REDACTED]", _real_email)
            if _real_phone:
                enhanced_text = enhanced_text.replace("[PHONE_REDACTED]", _real_phone)

        if not enhanced_text or not enhanced_text.strip():
            logger.error("[ENHANCE] AI returned empty enhanced resume")
            raise HTTPException(status_code=502, detail="AI returned an empty result. Please try again.")

        logger.info("[ENHANCE] GPT-4o returned %d keywords: %s", len(raw_keywords_added), raw_keywords_added)

        # Verify keywords: only keep ones that actually appear in the enhanced resume
        enhanced_lower = enhanced_text.lower()
        verified_keywords = []
        for item in raw_keywords_added:
            kw = item if isinstance(item, str) else (item.get("keyword", "") if isinstance(item, dict) else "")
            if not kw:
                continue
            pattern = re.escape(kw.lower())
            if re.search(pattern, enhanced_lower):
                verified_keywords.append(kw)

        logger.info("[ENHANCE] Verified %d/%d keywords in enhanced text", len(verified_keywords), len(raw_keywords_added))

        result = ResumeEnhancementResult(
            enhanced_resume=enhanced_text,
            improvements=result_data.get("improvements", []),
            ats_keywords_added=raw_keywords_added,
            verified_keywords_added=verified_keywords,
            grammar_fixes=result_data.get("grammar_fixes", []),
            action_verbs=result_data.get("action_verbs", []),
            overall_score=result_data.get("overall_score", 0),
        )

        # Save resume if user is authenticated and save_resume is True
        saved_resume_id = None
        if current_user and save_resume:
            try:
                # Create resume record
                resume_data = {
                    "user_id": current_user.id,
                    "name": resume_name or resume_file.filename,
                    "content": resume_text,
                    "file_type": resume_file.content_type,
                    "is_base": False,
                }
                saved_resume = ResumeCRUD.create(db, resume_data)
                saved_resume_id = saved_resume.id

                # Log activity
                ActivityLogCRUD.create(
                    db,
                    {
                        "user_id": current_user.id,
                        "activity_type": models.ActivityType.RESUME_UPDATED,
                        "description": f"Enhanced resume: {resume_file.filename}",
                        "metadata": {
                            "resume_id": saved_resume_id,
                            "enhancement_score": result.overall_score,
                            "keywords_added": len(result.ats_keywords_added),
                        },
                    },
                )

                print(f"Resume saved with ID: {saved_resume_id}")
            except Exception as save_error:
                print(f"Warning: Failed to save resume: {save_error}")
                # Don't fail the request if saving fails

        # Auto-save original + enhanced resume to Supabase Storage
        if current_user:
            try:
                ts = int(time.time())
                safe_name = re.sub(r'[^\w.-]', '_', resume_file.filename or 'resume')

                # Store original uploaded file
                orig_path = f"{current_user.id}/original_{ts}_{safe_name}"
                upload_resume(orig_path, file_content, resume_file.content_type or "application/pdf")
                GeneratedResumeCRUD.create(db, {
                    "user_id": current_user.id,
                    "resume_type": "original",
                    "display_name": resume_file.filename or "Uploaded Resume",
                    "storage_path": orig_path,
                    "original_filename": resume_file.filename,
                })

                # Generate PDF from enhanced text and store
                enhanced_pdf = text_to_pdf(result.enhanced_resume)
                enh_path = f"{current_user.id}/enhanced_{ts}_{safe_name}.pdf"
                upload_resume(enh_path, enhanced_pdf, "application/pdf")
                GeneratedResumeCRUD.create(db, {
                    "user_id": current_user.id,
                    "resume_type": "enhanced",
                    "display_name": f"Enhanced — {resume_file.filename or 'Resume'}",
                    "storage_path": enh_path,
                    "original_filename": resume_file.filename,
                })
            except Exception as store_err:
                logger.warning("[ENHANCE] Supabase storage failed (non-fatal): %s", store_err)

        # Deduct credits after successful processing
        if current_user:
            try:
                CreditService.deduct_credits(db, current_user.id, settings.credits_per_feature["ENHANCE_RESUME"], "ENHANCE_RESUME", description="Resume Enhancement")
            except InsufficientCreditsError:
                pass

        return ResumeEnhancementResponse(
            success=True,
            result=result,
            saved_resume_id=saved_resume_id,
            detected_role=detected_role or None,
            keywords_targeted=computed_missing_keywords[:50] if computed_missing_keywords else None,
        )

    except ValueError as e:
        error_msg = str(e)
        if "configured" in error_msg.lower() or "credentials" in error_msg.lower():
            logger.error("[ENHANCE] Configuration error: %s", error_msg)
            raise HTTPException(status_code=500, detail="Server configuration error. Please contact support.")
            
        logger.warning("[ENHANCE] Validation error: %s", error_msg)
        raise HTTPException(status_code=400, detail=error_msg)
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        logger.error("[ENHANCE] Enhancement error: %s", type(e).__name__)
        logger.error("[ENHANCE] Traceback: %s", traceback.format_exc())
        
        error_str = str(e).lower()
        if "timeout" in error_str:
            raise HTTPException(status_code=504, detail="Enhancement taking too long. AI service may be under load.")
        if "quota" in error_str or "rate limit" in error_str or "429" in error_str:
            raise HTTPException(status_code=429, detail="AI service rate limit exceeded. Please try again later.")
        if "api key" in error_str or "authentication" in error_str or "401" in error_str:
            raise HTTPException(status_code=503, detail="AI service configuration error. Please contact support.")
            
        raise HTTPException(
            status_code=500, detail="Resume enhancement failed. Please try again."
        )


# ─── Field-Level AI Enhancement ───────────────────────────────────────────────

from pydantic import BaseModel, Field as PydanticField
from typing import List


class FieldEnhanceRequest(BaseModel):
    """Request body for field-level AI enhancement."""
    field_text: str = PydanticField(..., min_length=1, max_length=5000, description="Current text of the field to enhance")
    section: str = PydanticField(..., min_length=1, max_length=100, description="Section name (e.g., summary, experience, project)")
    field_label: str = PydanticField(default="", max_length=100, description="Field label (e.g., description, bullet)")
    context: dict = PydanticField(default_factory=dict, description="Optional context like role, company, project name")
    inferred_role: str = PydanticField(default="", max_length=200, description="Detected job role for role-aware suggestions")


class FieldEnhanceResponse(BaseModel):
    """Response body for field-level AI enhancement."""
    success: bool
    suggestions: List[str]
    error: Optional[str] = None


@router.post(
    "/field",
    response_model=FieldEnhanceResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
@limiter.limit("30/minute")
async def enhance_field(
    request: Request,
    body: FieldEnhanceRequest,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Enhance a single resume field with AI-powered improvements.

    Returns 2-4 improved suggestions for the specific field text.
    Does NOT rewrite the whole resume — only the targeted field.
    """
    if current_user:
        request.state.user_id = current_user.id

    # Credit gate
    settings = get_settings()
    if current_user:
        credits_needed = settings.credits_per_feature["ENHANCE_FIELD"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "Enhance Field"
                }
            )

    field_text = body.field_text.strip()
    if not field_text:
        raise HTTPException(status_code=400, detail="Field text cannot be empty.")

    section = body.section.strip()
    field_label = body.field_label.strip() or section
    context = body.context or {}

    # Build context string for the prompt
    context_parts = []
    if context.get("role"):
        context_parts.append(f"Role: {context['role']}")
    if context.get("company"):
        context_parts.append(f"Company: {context['company']}")
    if context.get("project"):
        context_parts.append(f"Project: {context['project']}")
    if context.get("institution"):
        context_parts.append(f"Institution: {context['institution']}")
    if context.get("degree"):
        context_parts.append(f"Degree: {context['degree']}")
    context_str = "; ".join(context_parts) if context_parts else "No additional context"

    # Determine the type of enhancement based on section
    if section == "summary":
        instruction = (
            "Rewrite this professional summary to be more compelling, concise, and ATS-friendly. "
            "Highlight key strengths and career value. Keep it to 2-4 sentences."
        )
    elif section == "experience" and field_label == "bullet":
        instruction = (
            "Rewrite this resume bullet point to be more impactful. "
            "Use a strong action verb, include quantifiable results where possible, "
            "and follow the STAR format (Situation, Task, Action, Result). "
            "Keep it to one concise sentence."
        )
    elif section == "experience":
        instruction = (
            "Improve this experience description to be more professional and ATS-friendly. "
            "Use strong action verbs and highlight achievements."
        )
    elif section == "project" and field_label == "description":
        instruction = (
            "Rewrite this project description to be more compelling and professional. "
            "Highlight the purpose, technologies used, and impact. Keep it concise."
        )
    elif section == "project" and field_label == "bullet":
        instruction = (
            "Rewrite this project bullet point to highlight technical contributions and impact. "
            "Use action verbs and be specific about what was built or achieved."
        )
    elif section == "education" and field_label == "detail":
        instruction = (
            "Improve this education detail to be more professional. "
            "Highlight relevant coursework, honors, or activities concisely."
        )
    elif section == "skills":
        instruction = (
            "Improve this skills description to be more professional and ATS-optimized. "
            "Use industry-standard terminology."
        )
    else:
        instruction = (
            "Rewrite this resume text to be more professional, concise, and ATS-friendly. "
            "Use strong action verbs and highlight achievements."
        )

    # Include role context if available
    role_context = body.inferred_role.strip() if body.inferred_role else ""
    role_instruction = ""
    if role_context:
        role_instruction = f"\n- Target job role: {role_context} — tailor language, terminology, and keywords to this role."

    prompt = f"""You are a professional resume writer and ATS optimization expert.

{instruction}

CONTEXT:
- Resume section: {section}
- Field type: {field_label}
- Additional context: {context_str}{role_instruction}

ORIGINAL TEXT:
"{field_text}"

RULES:
1. Return EXACTLY 3 improved versions of the text.
2. Each suggestion must be a direct replacement for the original text.
3. Do NOT invent fake numbers, fake achievements, fake tools, or fake experience.
4. Only enhance what is already implied or stated in the original.
5. Keep the same general meaning but improve clarity, impact, and professionalism.
6. Use industry-standard terminology and strong action verbs.
7. Each suggestion should be slightly different in style or emphasis.

Return ONLY valid JSON in this exact format:
{{"suggestions": ["improved version 1", "improved version 2", "improved version 3"]}}
"""

    try:
        settings = get_settings()
        if not settings.openai_api_key:
            raise HTTPException(
                status_code=500,
                detail="Server configuration error: Missing AI API keys."
            )

        llm_client = OpenAIClient()
        result = await llm_client.generate(prompt, temperature=0.7, max_output_tokens=1024)

        suggestions = []
        if isinstance(result, dict):
            raw_suggestions = result.get("suggestions", [])
            if isinstance(raw_suggestions, list):
                suggestions = [s.strip() for s in raw_suggestions if isinstance(s, str) and s.strip()]

        # Fallback: if no suggestions parsed, try to extract from response
        if not suggestions and isinstance(result, dict):
            # Try other common keys
            for key in ["improved", "versions", "options", "results"]:
                if key in result and isinstance(result[key], list):
                    suggestions = [s.strip() for s in result[key] if isinstance(s, str) and s.strip()]
                    break

        if not suggestions:
            logger.warning("[ENHANCE/FIELD] No suggestions parsed from AI response: %s", str(result)[:200])
            return FieldEnhanceResponse(
                success=False,
                suggestions=[],
                error="AI did not return valid suggestions. Please try again."
            )

        # Limit to 4 suggestions max
        suggestions = suggestions[:4]

        # Deduct credits after successful processing
        if current_user:
            try:
                CreditService.deduct_credits(db, current_user.id, settings.credits_per_feature["ENHANCE_FIELD"], "ENHANCE_FIELD", description="Field Enhancement")
            except InsufficientCreditsError:
                pass

        return FieldEnhanceResponse(success=True, suggestions=suggestions)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("[ENHANCE/FIELD] Error: %s", str(e))
        error_str = str(e).lower()
        if "timeout" in error_str:
            raise HTTPException(status_code=504, detail="AI service timeout. Please try again.")
        if "quota" in error_str or "rate limit" in error_str or "429" in error_str:
            raise HTTPException(status_code=429, detail="AI rate limit exceeded. Please try again later.")
        raise HTTPException(status_code=500, detail="Failed to enhance field. Please try again.")

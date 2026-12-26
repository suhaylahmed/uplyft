"""
Resume Builder API routes
Handles template listing, resume preview rendering, PDF generation, and resume CRUD

Security improvements:
- Authentication required on render/preview and render/pdf endpoints
- Template ID validated with strict regex + path confinement (os.path.realpath)
- Jinja2 autoescape enabled via select_autoescape
- Error responses do not leak internal details
"""

import json
import logging
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.db.database import get_db
from app.db import models
from app.routes.auth import get_current_user, require_user
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.config import get_settings
from app.utils.logging_config import sanitize_error_for_response

# Import the resume extractor service
from app.services.resume_extractor import ADDITIONAL_TEXT_SECTIONS, ResumeExtractor
# Import the hybrid text parser (deterministic + optional LLM fallback)
from app.services.text_resume_parser import TextResumeParser

logger = logging.getLogger(__name__)

# Singleton parser instances — stateless, safe to reuse across requests
_text_parser = TextResumeParser()
_extractor = ResumeExtractor()

router = APIRouter()

# Path to templates directory
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

# Jinja2 environment for rendering templates — autoescape enabled for HTML/XML
_jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)

# Strict template ID validation: only alphanumerics, underscores, hyphens
TEMPLATE_ID_RE = re.compile(r'^[a-zA-Z0-9_-]+$')


# ---- Pydantic Schemas ----

class ContactInfo(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    location: str = ""
    linkedin: str = ""


class ExperienceEntry(BaseModel):
    company: str = ""
    role: str = ""
    dates: str = ""
    location: str = ""
    bullets: list[str] = Field(default_factory=list)


class EducationEntry(BaseModel):
    institution: str = ""
    degree: str = ""
    dates: str = ""
    gpa: str = ""
    details: list[str] = Field(default_factory=list)


class ProjectEntry(BaseModel):
    name: str = ""
    description: str = ""
    technologies: str = ""
    bullets: list[str] = Field(default_factory=list)


class SkillEntry(BaseModel):
    category: str = ""
    items: list[str] = Field(default_factory=list)


class CertificationEntry(BaseModel):
    name: str = ""
    issuer: str = ""
    date: str = ""
    credential_id: str = ""


class ResumeData(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    skills: list[SkillEntry] = Field(default_factory=list)
    certifications: list[CertificationEntry] = Field(default_factory=list)
    awards: str = ""
    publications: str = ""
    volunteer: str = ""


class RenderRequest(BaseModel):
    resume: ResumeData
    template_id: str


class SaveResumeRequest(BaseModel):
    resume_json: ResumeData
    selected_template_id: str = "ats_classic"


class ParseTextRequest(BaseModel):
    """Request body for the hybrid parse-text endpoint."""
    raw_text: str
    source: str = "pdf"  # "pdf", "docx", or "enhanced"
    meta: Optional[Dict[str, Any]] = None


class ParseTextResponse(BaseModel):
    """Response body for the hybrid parse-text endpoint."""
    resume: Dict[str, Any]
    confidence: float
    warnings: list[str] = Field(default_factory=list)


# ---- Helper Functions ----

def _validate_template_id(template_id: str) -> Path:
    """
    Validate a template_id and return the resolved template directory path.

    Security checks:
    1. Strict regex: only [a-zA-Z0-9_-]
    2. Resolved path must be inside TEMPLATES_DIR (prevents path traversal)
    3. Directory must actually exist

    Raises HTTP 400 for invalid IDs, HTTP 404 if template not found.
    """
    if not TEMPLATE_ID_RE.match(template_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid template ID. Only alphanumeric characters, underscores, and hyphens are allowed."
        )

    # Resolve the candidate path and verify it stays within TEMPLATES_DIR
    candidate = (TEMPLATES_DIR / template_id).resolve()
    templates_root = TEMPLATES_DIR.resolve()

    try:
        candidate.relative_to(templates_root)
    except ValueError:
        # Path escapes the templates directory — path traversal attempt
        logger.warning("Path traversal attempt detected for template_id: %s", template_id)
        raise HTTPException(status_code=400, detail="Invalid template ID")

    if not candidate.is_dir():
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")

    return candidate


def get_template_list():
    """Load all template metadata from the templates directory"""
    templates = []
    if not TEMPLATES_DIR.exists():
        return templates

    for template_dir in sorted(TEMPLATES_DIR.iterdir()):
        if not template_dir.is_dir():
            continue
        # Only include directories with valid names
        if not TEMPLATE_ID_RE.match(template_dir.name):
            continue
        meta_path = template_dir / "meta.json"
        if meta_path.exists():
            try:
                with open(meta_path, "r") as f:
                    meta = json.load(f)
                # Ensure template_id matches folder name
                meta["id"] = template_dir.name
                meta["template_id"] = template_dir.name
                templates.append(meta)
            except Exception as e:
                logger.warning("Error loading template meta %s: %s", meta_path, type(e).__name__)
    return templates


def render_resume_html(resume_data: ResumeData, template_id: str) -> str:
    """Render resume data into HTML using the specified template"""
    # Validate template ID and get safe path
    template_dir = _validate_template_id(template_id)

    template_path = template_dir / "template.html"
    styles_path = template_dir / "styles.css"

    if not template_path.exists():
        raise HTTPException(status_code=404, detail=f"Template HTML not found for '{template_id}'")

    # Read template and styles
    with open(template_path, "r") as f:
        template_html = f.read()

    styles_css = ""
    if styles_path.exists():
        with open(styles_path, "r") as f:
            styles_css = f.read()

    # Convert resume data to dict for Jinja2
    resume_dict = resume_data.model_dump()
    resume_dict["certifications"] = [
        entry for entry in resume_dict["certifications"] if any(value.strip() for value in entry.values())
    ]

    # Render with Jinja2 Environment (autoescape enabled — supports filters like join)
    template = _jinja_env.from_string(template_html)
    rendered = template.render(
        styles=styles_css,
        **resume_dict,
    )

    return rendered


# ---- Routes ----

@router.get("/templates")
async def list_templates():
    """Return list of available resume templates"""
    templates = get_template_list()
    return {"templates": templates}


@router.post("/render/preview")
async def render_preview(
    http_request: Request,
    request: RenderRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Render resume as HTML for live preview (authentication required)"""
    # Credit gate
    settings = get_settings()
    credits_needed = 0 if settings.free_access else settings.credits_per_feature["RESUME_BUILDER"]
    if credits_needed and (balance := CreditService.check_balance(db, current_user.id)) < credits_needed:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "insufficient_credits",
                "required": credits_needed,
                "available": balance,
                "feature": "Resume Builder"
            }
        )

    try:
        html = render_resume_html(request.resume, request.template_id)

        # Deduct credits after successful render
        try:
            if credits_needed:
                CreditService.deduct_credits(db, current_user.id, credits_needed, "RESUME_BUILDER", description="Resume Preview Render")
                http_request.state.credits_charged = credits_needed
        except InsufficientCreditsError:
            pass

        return {"html": html}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Preview render error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to render preview")


@router.post("/render/pdf")
async def render_pdf(
    http_request: Request,
    request: RenderRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """
    Render resume HTML → PDF (authentication required).
    Returns PDF bytes as StreamingResponse for direct download.
    Falls back to returning HTML if Playwright is unavailable.
    """
    # Credit gate
    settings = get_settings()
    credits_needed = 0 if settings.free_access else settings.credits_per_feature["RESUME_BUILDER"]
    if credits_needed and (balance := CreditService.check_balance(db, current_user.id)) < credits_needed:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "insufficient_credits",
                "required": credits_needed,
                "available": balance,
                "feature": "Resume Builder"
            }
        )

    try:
        html = render_resume_html(request.resume, request.template_id)

        # Deduct credits after successful render
        try:
            if credits_needed:
                CreditService.deduct_credits(db, current_user.id, credits_needed, "RESUME_BUILDER", description="Resume PDF Render")
                http_request.state.credits_charged = credits_needed
        except InsufficientCreditsError:
            pass

        # Try Playwright PDF generation
        try:
            from playwright.sync_api import sync_playwright
            import io

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.set_content(html, wait_until="networkidle")
                pdf_bytes = page.pdf(
                    format="Letter",
                    margin={
                        "top": "0.2in",
                        "bottom": "0.2in",
                        "left": "0.2in",
                        "right": "0.2in",
                    },
                    print_background=True,
                )
                browser.close()

            filename = f"resume_{request.template_id}.pdf"
            return StreamingResponse(
                io.BytesIO(pdf_bytes),
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"',
                },
            )

        except ImportError:
            # Playwright not installed — try weasyprint as fallback
            try:
                from weasyprint import HTML as WeasyprintHTML
                import io

                pdf_bytes = WeasyprintHTML(string=html).write_pdf()
                filename = f"resume_{request.template_id}.pdf"
                return StreamingResponse(
                    io.BytesIO(pdf_bytes),
                    media_type="application/pdf",
                    headers={
                        "Content-Disposition": f'attachment; filename="{filename}"',
                    },
                )
            except ImportError:
                # Neither Playwright nor WeasyPrint available
                # Return HTML so frontend can use browser print
                return JSONResponse(
                    content={
                        "html": html,
                        "message": "PDF libraries not installed. Use browser Print → Save as PDF.",
                    }
                )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("PDF generation error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="PDF generation failed")


@router.get("/resume")
async def get_resume(
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get saved resume JSON for the logged-in user"""
    if not current_user:
        # Return empty default resume for unauthenticated users
        return {
            "resume_json": ResumeData().model_dump(),
            "selected_template_id": "ats_classic",
        }

    builder_resume = (
        db.query(models.ResumeBuilder)
        .filter(models.ResumeBuilder.user_id == current_user.id)
        .first()
    )

    if not builder_resume:
        # Return empty default resume
        return {
            "resume_json": ResumeData().model_dump(),
            "selected_template_id": "ats_classic",
        }

    return {
        "resume_json": builder_resume.resume_json,
        "selected_template_id": builder_resume.selected_template_id or "ats_classic",
    }


@router.put("/resume")
async def save_resume(
    request: SaveResumeRequest,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save/update resume JSON (autosave endpoint)"""
    if not current_user:
        # Silently succeed for unauthenticated users (data not persisted)
        return {"success": True, "message": "Resume data received (not persisted — sign in to save)"}

    try:
        builder_resume = (
            db.query(models.ResumeBuilder)
            .filter(models.ResumeBuilder.user_id == current_user.id)
            .first()
        )

        resume_dict = request.resume_json.model_dump()

        if builder_resume:
            builder_resume.resume_json = resume_dict
            builder_resume.selected_template_id = request.selected_template_id
            builder_resume.updated_at = datetime.utcnow()
        else:
            builder_resume = models.ResumeBuilder(
                id=str(uuid.uuid4()),
                user_id=current_user.id,
                resume_json=resume_dict,
                selected_template_id=request.selected_template_id,
            )
            db.add(builder_resume)

        db.commit()

        return {"success": True, "message": "Resume saved"}

    except Exception as e:
        db.rollback()
        logger.error("Save resume error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to save resume")


# ---- Aliases for /api/resume-builder/state endpoints ----
# These match the task spec for GET/PUT /api/resume-builder/state

@router.get("/state")
async def get_resume_state(
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Alias for get_resume — matches /api/resume-builder/state spec"""
    if not current_user:
        return {
            "resume_json": ResumeData().model_dump(),
            "selected_template_id": "ats_classic",
        }

    builder_resume = (
        db.query(models.ResumeBuilder)
        .filter(models.ResumeBuilder.user_id == current_user.id)
        .first()
    )

    if not builder_resume:
        return {
            "resume_json": ResumeData().model_dump(),
            "selected_template_id": "ats_classic",
        }

    return {
        "resume_json": builder_resume.resume_json,
        "selected_template_id": builder_resume.selected_template_id or "ats_classic",
    }


@router.put("/state")
async def save_resume_state(
    request: SaveResumeRequest,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Alias for save_resume — matches /api/resume-builder/state spec"""
    if not current_user:
        return {"success": True, "message": "Resume data received (not persisted — sign in to save)"}

    try:
        builder_resume = (
            db.query(models.ResumeBuilder)
            .filter(models.ResumeBuilder.user_id == current_user.id)
            .first()
        )

        resume_dict = request.resume_json.model_dump()

        if builder_resume:
            builder_resume.resume_json = resume_dict
            builder_resume.selected_template_id = request.selected_template_id
            builder_resume.updated_at = datetime.utcnow()
        else:
            builder_resume = models.ResumeBuilder(
                id=str(uuid.uuid4()),
                user_id=current_user.id,
                resume_json=resume_dict,
                selected_template_id=request.selected_template_id,
            )
            db.add(builder_resume)

        db.commit()
        return {"success": True, "message": "Resume saved"}

    except Exception as e:
        db.rollback()
        logger.error("Save resume state error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to save resume")


# ---- Helper: Normalize parsed resume to builder schema ----
def _normalize_resume_data(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize the LLM-extracted resume data to match exactly the Resume Builder schema.
    Ensures all keys exist with proper defaults.
    """
    # Default structure matching frontend's DEFAULT_RESUME
    default_contact = {
        "name": "",
        "email": "",
        "phone": "",
        "website": "",
        "location": "",
        "linkedin": ""
    }

    default_experience = {
        "company": "",
        "role": "",
        "dates": "",
        "location": "",
        "bullets": []
    }

    default_education = {
        "institution": "",
        "degree": "",
        "dates": "",
        "gpa": "",
        "details": []
    }

    default_project = {
        "name": "",
        "description": "",
        "technologies": "",
        "bullets": []
    }

    # Extract contact
    contact = parsed_data.get("contact", {})
    if isinstance(contact, dict):
        normalized_contact = {**default_contact, **{k: str(v) if v else "" for k, v in contact.items()}}
    else:
        normalized_contact = default_contact

    # Extract summary
    summary = parsed_data.get("summary", "")
    if summary is None:
        summary = ""

    # Extract experience - ensure list of dicts with bullets as list
    experience = parsed_data.get("experience", [])
    normalized_experience = []
    if isinstance(experience, list):
        for exp in experience:
            if isinstance(exp, dict):
                normalized_exp = {
                    "company": str(exp.get("company", "") or ""),
                    "role": str(exp.get("role", "") or ""),
                    "dates": str(exp.get("dates", "") or ""),
                    "location": str(exp.get("location", "") or ""),
                    "bullets": exp.get("bullets", []) if isinstance(exp.get("bullets"), list) else []
                }
                # Ensure bullets are strings
                normalized_exp["bullets"] = [str(b) if b else "" for b in normalized_exp["bullets"]]
                normalized_experience.append(normalized_exp)
            else:
                normalized_experience.append({**default_experience})

    # Extract education
    education = parsed_data.get("education", [])
    normalized_education = []
    if isinstance(education, list):
        for edu in education:
            if isinstance(edu, dict):
                normalized_edu = {
                    "institution": str(edu.get("institution", "") or ""),
                    "degree": str(edu.get("degree", "") or ""),
                    "dates": str(edu.get("dates", "") or ""),
                    "gpa": str(edu.get("gpa", "") or ""),
                    "details": edu.get("details", []) if isinstance(edu.get("details"), list) else []
                }
                normalized_edu["details"] = [str(d) if d else "" for d in normalized_edu["details"]]
                normalized_education.append(normalized_edu)
            else:
                normalized_education.append({**default_education})

    # Extract projects
    projects = parsed_data.get("projects", [])
    normalized_projects = []
    if isinstance(projects, list):
        for proj in projects:
            if isinstance(proj, dict):
                normalized_proj = {
                    "name": str(proj.get("name", "") or ""),
                    "description": str(proj.get("description", "") or ""),
                    "technologies": str(proj.get("technologies", "") or ""),
                    "bullets": proj.get("bullets", []) if isinstance(proj.get("bullets"), list) else []
                }
                normalized_proj["bullets"] = [str(b) if b else "" for b in normalized_proj["bullets"]]
                normalized_projects.append(normalized_proj)
            else:
                normalized_projects.append({**default_project})

    # Extract skills - note: the LLM uses "items" key, frontend expects "items"
    skills = parsed_data.get("skills", [])
    normalized_skills = []
    if isinstance(skills, list):
        plain_skills = [skill.strip() for skill in skills if isinstance(skill, str) and skill.strip()]
        if plain_skills:
            normalized_skills.append({"category": "Skills", "items": plain_skills})
        for skill in skills:
            if isinstance(skill, dict):
                normalized_skill = {
                    "category": str(skill.get("category", "") or ""),
                    "items": skill.get("items", []) if isinstance(skill.get("items"), list) else []
                }
                normalized_skill["items"] = [str(i) if i else "" for i in normalized_skill["items"]]
                normalized_skills.append(normalized_skill)

    # Extract certifications
    certifications = parsed_data.get("certifications", [])
    normalized_certifications = []
    if isinstance(certifications, list):
        for cert in certifications:
            if isinstance(cert, dict):
                normalized_cert = {
                    "name": str(cert.get("name", "") or ""),
                    "issuer": str(cert.get("issuer", "") or ""),
                    "date": str(cert.get("date", "") or ""),
                    "credential_id": str(cert.get("credential_id", "") or ""),
                }
                normalized_certifications.append(normalized_cert)
            elif isinstance(cert, str) and cert.strip():
                normalized_certifications.append({
                    "name": cert.strip(),
                    "issuer": "",
                    "date": "",
                    "credential_id": "",
                })

    normalized = {
        "contact": normalized_contact,
        "summary": str(summary) if summary else "",
        "experience": normalized_experience,
        "education": normalized_education,
        "projects": normalized_projects,
        "skills": normalized_skills,
        "certifications": normalized_certifications,
    }
    for key in ADDITIONAL_TEXT_SECTIONS:
        content = parsed_data.get(key)
        if isinstance(content, list):
            content = "\n".join(item for item in content if isinstance(item, str))
        normalized[key] = content if isinstance(content, str) else ""

    return normalized


@router.post("/parse-text")
async def parse_text_resume(
    request: ParseTextRequest,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Parse raw resume text (extracted client-side) into the strict resume JSON schema.

    This is the HYBRID pipeline endpoint:
    - Text extraction happens in the browser (free, fast).
    - This endpoint converts raw text → structured JSON using deterministic logic.
    - NO OpenAI/LLM calls by default.
    - Optional LLM fallback only when RESUME_PARSE_LLM_FALLBACK=true and confidence < threshold.

    Request JSON:
        { raw_text: string, source: "pdf"|"docx", meta?: object }

    Response JSON:
        { resume: <schema>, confidence: number (0..1), warnings: string[] }
    """
    # Validate input
    if not request.raw_text or len(request.raw_text.strip()) < 30:
        raise HTTPException(
            status_code=400,
            detail="Resume text is too short. Please upload a valid resume file."
        )

    if len(request.raw_text) > 200_000:
        raise HTTPException(
            status_code=400,
            detail="Resume text is too long (>200KB). Please upload a smaller file."
        )

    if request.source not in ("pdf", "docx", "enhanced"):
        raise HTTPException(
            status_code=400,
            detail="Invalid source type. Must be 'pdf', 'docx', or 'enhanced'."
        )

    try:
        result = _text_parser.parse(
            raw_text=request.raw_text,
            source=request.source,
            meta=request.meta,
        )
    except Exception as e:
        logger.error("Text resume parsing error: %s", type(e).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to parse resume text"
        )

    # Normalize the resume to the exact builder schema
    normalized_resume = _normalize_resume_data(result["resume"])

    # If user is logged in, persist as their draft
    persisted = False
    if current_user:
        try:
            builder_resume = (
                db.query(models.ResumeBuilder)
                .filter(models.ResumeBuilder.user_id == current_user.id)
                .first()
            )

            if builder_resume:
                builder_resume.resume_json = normalized_resume
                builder_resume.selected_template_id = "ats_classic"
                builder_resume.updated_at = datetime.utcnow()
            else:
                builder_resume = models.ResumeBuilder(
                    id=str(uuid.uuid4()),
                    user_id=current_user.id,
                    resume_json=normalized_resume,
                    selected_template_id="ats_classic",
                )
                db.add(builder_resume)

            db.commit()
            persisted = True
        except Exception as e:
            db.rollback()
            logger.error("Failed to persist parsed resume: %s", type(e).__name__)

    return {
        "resume": normalized_resume,
        "confidence": result["confidence"],
        "warnings": result["warnings"],
        "persisted": persisted,
    }


@router.post("/parse-upload")
async def parse_upload_resume(
    file: UploadFile = File(...),
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Parse an uploaded resume file (PDF/DOCX) and auto-fill the builder.
    Uses DETERMINISTIC local parsing (no LLM/OpenAI calls).
    Also persists the result as the user's draft.
    """
    # Validate file type
    allowed_types = {
        "application/pdf": "pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    }

    content_type = file.content_type or ""
    file_ext = allowed_types.get(content_type)

    if not file_ext:
        # Try to infer from filename extension
        filename_lower = file.filename.lower() if file.filename else ""
        if filename_lower.endswith(".pdf"):
            file_ext = "pdf"
        elif filename_lower.endswith(".docx"):
            file_ext = "docx"
        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Please upload a PDF or DOCX file."
            )

    # Read file content
    try:
        file_content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Failed to read file")

    # Check file size (max 10MB)
    if len(file_content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 10MB.")

    if len(file_content) < 100:
        raise HTTPException(status_code=400, detail="File appears to be empty or corrupted.")

    # Vision path: GPT-4o sees the actual PDF layout (multi-column, sidebar, image-based)
    normalized_resume = None
    if file_ext == "pdf":
        try:
            from app.services.vision_resume_parser import VisionResumeParser
            vision_result = await VisionResumeParser().parse_pdf(file_content)
            if vision_result:
                normalized_resume = _normalize_resume_data(vision_result)
                logger.info("Vision resume parsing succeeded")
        except Exception as e:
            logger.warning("Vision resume parsing failed, falling back to deterministic: %s", e)

    # Deterministic fallback (always runs for DOCX; runs for PDF only if vision failed)
    if normalized_resume is None:
        try:
            extracted_data = await _extractor.extract(file_content, file.filename or "resume.pdf")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error("Resume extraction error: %s", type(e).__name__)
            raise HTTPException(status_code=500, detail="Failed to parse resume")
        normalized_resume = _normalize_resume_data(extracted_data)

    # Determine template to use (default to ats_classic)
    template_id = "ats_classic"

    # If user is logged in, persist as their draft
    if current_user:
        try:
            builder_resume = (
                db.query(models.ResumeBuilder)
                .filter(models.ResumeBuilder.user_id == current_user.id)
                .first()
            )

            if builder_resume:
                builder_resume.resume_json = normalized_resume
                builder_resume.selected_template_id = template_id
                builder_resume.updated_at = datetime.utcnow()
            else:
                builder_resume = models.ResumeBuilder(
                    id=str(uuid.uuid4()),
                    user_id=current_user.id,
                    resume_json=normalized_resume,
                    selected_template_id=template_id,
                )
                db.add(builder_resume)

            db.commit()
            persisted = True
        except Exception as e:
            db.rollback()
            logger.error("Failed to persist parsed resume: %s", type(e).__name__)
            persisted = False
    else:
        persisted = False

    return {
        "resume": normalized_resume,
        "detected": {
            "file_type": file_ext,
            "confidence_notes": [
                f"Extracted contact: {normalized_resume['contact'].get('name', 'N/A')}",
                f"Experience entries: {len(normalized_resume['experience'])}",
                f"Education entries: {len(normalized_resume['education'])}",
                f"Skills categories: {len(normalized_resume['skills'])}",
            ]
        },
        "persisted": persisted
    }

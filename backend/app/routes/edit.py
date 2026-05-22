"""
Edit Resume API endpoints
Handles parsing, template conversion, custom mimicry, and export

Security improvements:
- Error responses do not leak internal details
"""

import logging
from typing import Optional
from datetime import datetime
import json

from fastapi import APIRouter, File, Form, UploadFile, HTTPException, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.schemas.models import (
    ParseResumeResponse,
    ParsedResume,
    ResumeSection,
    ConvertTemplateResponse,
    ConvertedResume,
    MimicTemplateResponse,
    ExportFormat,
    ExportResumeResponse,
    UserResumesResponse,
    SavedResumeInfo,
    ErrorResponse,
)
from app.services.resume_parser import ResumeParser
from app.services.template_converter import TemplateConverter
from app.services.layout_analyzer import LayoutAnalyzer
from app.services.resume_exporter import ResumeExporter
from app.services.openai_client import OpenAIClient
from app.services.prompt_builder import PromptBuilder
from app.db.database import get_db
from app.db import models
from app.db.crud import ResumeCRUD, ActivityLogCRUD
from app.routes.auth import get_current_user

router = APIRouter()


@router.get("/templates")
async def get_templates():
    """Get list of available standard templates"""
    converter = TemplateConverter()
    templates = converter.get_available_templates()
    return {"success": True, "templates": templates}


@router.post(
    "/parse",
    response_model=ParseResumeResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def parse_resume(
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
):
    """
    Parse a resume into structured sections

    Extracts semantic sections like personal info, experience, education, skills, etc.
    """
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]

    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    try:
        # Parse resume
        parser = ResumeParser()
        file_content = await resume_file.read()
        raw_text = parser.parse(file_content, resume_file.filename)

        # Extract sections using AI
        llm = OpenAIClient()
        prompt = _build_section_extraction_prompt(raw_text)

        try:
            result = await llm.generate(prompt)
            sections_data = result if isinstance(result, dict) else json.loads(result)
        except Exception as e:
            print(f"AI extraction failed, using basic extraction: {e}")
            sections_data = {"sections": _basic_section_extraction(raw_text)}

        # Build ResumeSection objects
        sections = []
        for section in sections_data.get("sections", []):
            sections.append(
                ResumeSection(
                    section_type=section.get("type", "other"),
                    content=section.get("content", ""),
                    parsed_data=section.get("parsed_data"),
                )
            )

        parsed_resume = ParsedResume(
            sections=sections,
            raw_text=raw_text,
            detected_format=resume_file.content_type,
        )

        return ParseResumeResponse(success=True, parsed_resume=parsed_resume)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Parse error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to parse resume")


@router.post(
    "/convert",
    response_model=ConvertTemplateResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def convert_to_template(
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    template_id: str = Form(
        ..., description="Target template: harvard, mit, stanford, altacv"
    ),
    save_to_account: bool = Form(False, description="Save to user account"),
    resume_name: Optional[str] = Form(None, description="Name for saved resume"),
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Convert resume to a standard template format

    Parses the resume and reformats it according to the selected template style.
    """
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]

    if resume_file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    try:
        # Parse resume
        parser = ResumeParser()
        file_content = await resume_file.read()
        raw_text = parser.parse(file_content, resume_file.filename)

        # Extract sections
        llm = OpenAIClient()
        prompt = _build_section_extraction_prompt(raw_text)

        try:
            result = await llm.generate(prompt)
            sections_data = result if isinstance(result, dict) else json.loads(result)
        except Exception:
            sections_data = {"sections": _basic_section_extraction(raw_text)}

        sections = [
            ResumeSection(
                section_type=s.get("type", "other"),
                content=s.get("content", ""),
                parsed_data=s.get("parsed_data"),
            )
            for s in sections_data.get("sections", [])
        ]

        # Convert to template
        converter = TemplateConverter()
        converted = converter.convert_to_template(sections, template_id, raw_text)

        # Save if requested
        saved_id = None
        if current_user and save_to_account:
            saved_id = _save_resume_to_db(
                db,
                current_user,
                converted,
                resume_name or resume_file.filename,
                template_id,
            )

        return ConvertTemplateResponse(
            success=True, result=converted, saved_resume_id=saved_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Conversion error: %s", type(e).__name__)
        raise HTTPException(
            status_code=500, detail="Template conversion failed"
        )


@router.post(
    "/mimic",
    response_model=MimicTemplateResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def mimic_template(
    resume_file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    template_file: UploadFile = File(
        ..., description="Template to mimic (JPG, PNG, PDF, DOCX)"
    ),
    save_to_account: bool = Form(False),
    resume_name: Optional[str] = Form(None),
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Mimic a custom template layout

    Analyzes the uploaded template image/document and applies its layout to the resume.
    """
    # Validate resume file
    allowed_resume_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    if resume_file.content_type not in allowed_resume_types:
        raise HTTPException(status_code=400, detail="Resume must be a PDF or DOCX file")

    # Validate template file
    allowed_template_types = [
        "image/jpeg",
        "image/png",
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    if template_file.content_type not in allowed_template_types:
        raise HTTPException(
            status_code=400, detail="Template must be JPG, PNG, PDF, or DOCX"
        )

    try:
        # Parse resume
        parser = ResumeParser()
        resume_content = await resume_file.read()
        raw_text = parser.parse(resume_content, resume_file.filename)

        # Extract sections
        llm = OpenAIClient()
        prompt = _build_section_extraction_prompt(raw_text)

        try:
            result = await llm.generate(prompt)
            sections_data = result if isinstance(result, dict) else json.loads(result)
        except Exception:
            sections_data = {"sections": _basic_section_extraction(raw_text)}

        sections = [
            ResumeSection(
                section_type=s.get("type", "other"),
                content=s.get("content", ""),
                parsed_data=s.get("parsed_data"),
            )
            for s in sections_data.get("sections", [])
        ]

        # Analyze template layout
        analyzer = LayoutAnalyzer()
        template_content = await template_file.read()
        layout = await analyzer.analyze_template(
            template_content, template_file.filename
        )

        # Apply layout to resume
        converted = analyzer.apply_layout_to_resume(sections, layout, raw_text)

        # Save if requested
        saved_id = None
        if current_user and save_to_account:
            saved_id = _save_resume_to_db(
                db,
                current_user,
                converted,
                resume_name or resume_file.filename,
                "custom",
            )

        return MimicTemplateResponse(
            success=True,
            layout_analysis=layout,
            result=converted,
            saved_resume_id=saved_id,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Mimic error: %s", type(e).__name__)
        raise HTTPException(
            status_code=500, detail="Template mimicry failed"
        )


@router.post("/export")
async def export_resume(
    content: str = Form(..., description="Resume content to export"),
    format: str = Form(..., description="Export format: pdf, docx, jpg, png, latex"),
    template_id: Optional[str] = Form(None, description="Template style to use"),
):
    """
    Export resume to specified format

    Generates downloadable file in PDF, DOCX, JPG, PNG, or LaTeX format.
    """
    try:
        export_format = ExportFormat(format.lower())
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format. Supported: pdf, docx, jpg, png, latex",
        )

    try:
        exporter = ResumeExporter()
        file_bytes, filename = exporter.export(content, export_format, template_id)

        # Determine content type
        content_types = {
            ExportFormat.PDF: "application/pdf",
            ExportFormat.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ExportFormat.JPG: "image/jpeg",
            ExportFormat.PNG: "image/png",
            ExportFormat.LATEX: "application/x-tex",
        }

        return Response(
            content=file_bytes,
            media_type=content_types[export_format],
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as e:
        logger.error("Export error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Export failed")


@router.get(
    "/resumes",
    response_model=UserResumesResponse,
    responses={401: {"model": ErrorResponse}},
)
async def get_user_resumes(
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get list of user's saved resumes

    Returns all resumes saved to the user's account for dashboard display.
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")

    try:
        resumes = ResumeCRUD.get_by_user(db, current_user.id)

        resume_list = [
            SavedResumeInfo(
                id=str(r.id),
                name=r.name,
                template_id=r.parsed_content.get("template_id")
                if r.parsed_content
                else None,
                created_at=r.created_at.isoformat(),
                updated_at=r.updated_at.isoformat(),
                formats_available=["pdf", "docx", "jpg", "png", "latex"],
            )
            for r in resumes
        ]

        return UserResumesResponse(
            success=True, resumes=resume_list, total_count=len(resume_list)
        )

    except Exception as e:
        logger.error("Get resumes error: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to get resumes")


@router.get("/resumes/{resume_id}/download")
async def download_saved_resume(
    resume_id: str,
    format: str = "pdf",
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download a saved resume in specified format"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")

    resume = ResumeCRUD.get_by_id(db, resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Resume not found")

    try:
        export_format = ExportFormat(format.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid format")

    try:
        exporter = ResumeExporter()
        content = resume.raw_content or ""
        file_bytes, filename = exporter.export(content, export_format)

        content_types = {
            ExportFormat.PDF: "application/pdf",
            ExportFormat.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ExportFormat.JPG: "image/jpeg",
            ExportFormat.PNG: "image/png",
            ExportFormat.LATEX: "application/x-tex",
        }

        return Response(
            content=file_bytes,
            media_type=content_types[export_format],
            headers={
                "Content-Disposition": f"attachment; filename={resume.name}_{format}"
            },
        )

    except Exception as e:
        logger.error("Download failed: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Download failed")


@router.delete("/resumes/{resume_id}")
async def delete_resume(
    resume_id: str,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a saved resume"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")

    resume = ResumeCRUD.get_by_id(db, resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Resume not found")

    try:
        ResumeCRUD.delete(db, resume_id)
        return {"success": True, "message": "Resume deleted"}
    except Exception as e:
        logger.error("Delete failed: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Delete failed")


# ==================== Helper Functions ====================


def _build_section_extraction_prompt(resume_text: str) -> str:
    """Build prompt for AI section extraction"""
    return f"""You are a resume parsing expert. Extract and categorize all sections from this resume.

CRITICAL: Return ONLY valid JSON. No markdown, no code blocks, no explanation.

RESUME:
---
{resume_text}
---

Identify these section types:
- personal_info: Name, email, phone, address, LinkedIn, GitHub
- summary: Professional summary or objective statement
- experience: Work history, employment
- education: Degrees, schools, academic achievements
- skills: Technical skills, soft skills, tools
- projects: Personal or professional projects
- certifications: Certifications, licenses
- publications: Papers, articles, books
- languages: Spoken languages
- other: Anything that doesn't fit above

Return this exact JSON structure:

{{
  "sections": [
    {{
      "type": "personal_info",
      "content": "Full text of this section",
      "parsed_data": {{"name": "...", "email": "...", "phone": "..."}}
    }},
    {{
      "type": "experience",
      "content": "Full text of experience section",
      "parsed_data": null
    }}
  ]
}}

Extract ALL sections found. Preserve original formatting in content.
Return ONLY the JSON object."""


def _basic_section_extraction(text: str) -> list:
    """Basic section extraction without AI"""
    sections = []

    # Common section headers
    section_patterns = {
        "personal_info": ["contact", "personal"],
        "summary": ["summary", "objective", "profile", "about"],
        "experience": ["experience", "work", "employment", "career"],
        "education": ["education", "academic", "degree"],
        "skills": ["skills", "technical", "competencies"],
        "projects": ["projects", "portfolio"],
        "certifications": ["certifications", "certificates", "licenses"],
        "publications": ["publications", "papers"],
    }

    lines = text.split("\n")
    current_section = "personal_info"
    current_content = []

    for line in lines:
        line_lower = line.lower().strip()

        # Check if this is a section header
        found_section = None
        for section_type, keywords in section_patterns.items():
            if any(kw in line_lower for kw in keywords) and len(line_lower) < 30:
                found_section = section_type
                break

        if found_section:
            # Save previous section
            if current_content:
                sections.append(
                    {
                        "type": current_section,
                        "content": "\n".join(current_content),
                        "parsed_data": None,
                    }
                )
            current_section = found_section
            current_content = []
        else:
            current_content.append(line)

    # Save last section
    if current_content:
        sections.append(
            {
                "type": current_section,
                "content": "\n".join(current_content),
                "parsed_data": None,
            }
        )

    return sections


def _save_resume_to_db(
    db: Session,
    user: models.User,
    converted: ConvertedResume,
    name: str,
    template_id: str,
) -> str:
    """Save converted resume to database"""
    resume_data = {
        "user_id": user.id,
        "name": name,
        "raw_content": converted.formatted_content,
        "parsed_content": {
            "template_id": template_id,
            "sections": [
                {"type": s.section_type, "content": s.content}
                for s in converted.sections
            ],
        },
        "file_type": "generated",
        "is_base_resume": False,
    }

    saved = ResumeCRUD.create(db, resume_data)

    # Log activity
    ActivityLogCRUD.create(
        db,
        {
            "user_id": user.id,
            "activity_type": models.ActivityType.RESUME_CREATED,
            "title": f"Created resume: {name}",
            "description": f"Generated with {template_id} template",
            "resume_id": saved.id,
        },
    )

    return str(saved.id)

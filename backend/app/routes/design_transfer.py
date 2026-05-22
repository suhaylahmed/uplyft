"""
Design Transfer API routes
"""
import logging
import secrets
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import require_user
from app.services.design_transfer import DesignTransferService
from app.schemas.design_transfer import (
    DesignTransferStartResponse,
    DesignTransferStatusResponse,
    ResumeJSONResponse,
    ResumeJSON,
    ExportRequest,
)
from app.utils.file_security import (
    read_and_validate_upload,
    ALLOWED_MIME_TYPES,
    MAX_FILE_SIZE,
)
from app.utils.logging_config import sanitize_error_for_response
from app.security.rate_limiter import limiter

logger = logging.getLogger(__name__)

router = APIRouter()
service = DesignTransferService()

# Allowed MIME types for design transfer uploads
SOURCE_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
DESIGN_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
}


@router.post("/start", response_model=DesignTransferStartResponse)
@limiter.limit("5/minute")  # Per-user rate limit for file uploads
async def start_design_transfer(
    request: Request,  # Required for rate limiting
    source: UploadFile = File(..., description="Source resume (PDF or DOCX)"),
    design: UploadFile = File(..., description="Target design (PDF, JPG, or PNG)"),
    current_user: models.User = Depends(require_user),
):
    # Store user_id in request state for rate limit key function
    request.state.user_id = current_user.id
    """Upload source resume + target design and start the design transfer pipeline."""

    # Validate and read source file (PDF or DOCX only)
    source_bytes, source_mime, source_safe_name = await read_and_validate_upload(
        source,
        allowed_mime_types=SOURCE_MIME_TYPES,
        max_size=MAX_FILE_SIZE,
    )

    # Validate and read design file (PDF, PNG, JPEG)
    design_bytes, design_mime, design_safe_name = await read_and_validate_upload(
        design,
        allowed_mime_types=DESIGN_MIME_TYPES,
        max_size=MAX_FILE_SIZE,
    )

    if len(source_bytes) == 0:
        raise HTTPException(status_code=400, detail="Source file is empty.")
    if len(design_bytes) == 0:
        raise HTTPException(status_code=400, detail="Design file is empty.")

    # Start the pipeline — pass user_id for ownership tracking
    try:
        job_id = await service.start_job(
            source_bytes=source_bytes,
            source_filename=source_safe_name,
            design_bytes=design_bytes,
            design_filename=design_safe_name,
            user_id=current_user.id,
        )
    except Exception as exc:
        logger.error("Failed to start design transfer job: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Failed to start design transfer job")

    return DesignTransferStartResponse(job_id=job_id, status="processing")


@router.get("/status/{job_id}", response_model=DesignTransferStatusResponse)
async def get_status(
    job_id: str,
    current_user: models.User = Depends(require_user),
):
    """Poll the processing status of a design transfer job."""
    status = service.get_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")

    # Ownership check
    if not service.verify_ownership(job_id, current_user.id):
        raise HTTPException(status_code=404, detail="Job not found")

    return DesignTransferStatusResponse(**status)


@router.get("/resume-json/{job_id}")
async def get_resume_json(
    job_id: str,
    current_user: models.User = Depends(require_user),
):
    """Get the extracted/current resume JSON data."""
    if not service.verify_ownership(job_id, current_user.id):
        raise HTTPException(status_code=404, detail="Job not found or resume not yet extracted")

    data = service.get_resume_json(job_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Job not found or resume not yet extracted")

    return {"job_id": job_id, "resume_json": data}


@router.put("/resume-json/{job_id}")
async def update_resume_json(
    job_id: str,
    payload: dict,
    current_user: models.User = Depends(require_user),
):
    """Update the resume JSON data (from editor). Triggers preview re-render."""
    if not service.verify_ownership(job_id, current_user.id):
        raise HTTPException(status_code=404, detail="Job not found")

    # Extract resume_json from payload
    resume_data = payload.get("resume_json", payload)

    success = service.update_resume_json(job_id, resume_data)
    if not success:
        raise HTTPException(status_code=404, detail="Job not found")

    return {"job_id": job_id, "success": True, "message": "Resume updated and preview re-rendered"}


@router.get("/preview/{job_id}", response_class=HTMLResponse)
async def get_preview(
    job_id: str,
    current_user: models.User = Depends(require_user),
):
    """Get the rendered HTML preview of the resume."""
    if not service.verify_ownership(job_id, current_user.id):
        raise HTTPException(status_code=404, detail="Job not found or preview not yet generated")

    html = service.get_preview_html(job_id)
    if html is None:
        raise HTTPException(status_code=404, detail="Job not found or preview not yet generated")

    return HTMLResponse(content=html)


@router.post("/export/{job_id}")
async def export_pdf(
    job_id: str,
    request: ExportRequest = None,
    current_user: models.User = Depends(require_user),
):
    """Export the resume as PDF (design or ATS format)."""
    if not service.verify_ownership(job_id, current_user.id):
        raise HTTPException(status_code=404, detail="Job not found or preview not ready")

    format_type = "design"
    if request and request.format:
        format_type = request.format

    try:
        pdf_bytes = await service.export_pdf(job_id, format_type)
    except Exception as exc:
        logger.error("PDF export failed for job %s: %s", job_id[:8], type(exc).__name__)
        raise HTTPException(status_code=500, detail="PDF export failed")

    if pdf_bytes is None:
        raise HTTPException(status_code=404, detail="Job not found or preview not ready")

    filename = f"resume_{format_type}_{job_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        }
    )


@router.post("/reset/{job_id}")
async def reset_resume(
    job_id: str,
    current_user: models.User = Depends(require_user),
):
    """Reset resume JSON back to original extracted content."""
    if not service.verify_ownership(job_id, current_user.id):
        raise HTTPException(status_code=404, detail="Job not found")

    success = service.reset_resume_json(job_id)
    if not success:
        raise HTTPException(status_code=404, detail="Job not found")

    return {"job_id": job_id, "success": True, "message": "Resume reset to original"}

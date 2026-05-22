"""Pipeline management routes."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import get_current_user
from app.schemas.pipeline import (
    PipelineItemCreate,
    BulkPipelineCreate,
    PipelineItemResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def require_user(
    user: Optional[models.User] = Depends(get_current_user),
) -> models.User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


@router.get("/", response_model=list[PipelineItemResponse])
def list_pipeline_items(
    status: Optional[str] = None,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """List user's pipeline items, optionally filtered by status."""
    query = db.query(models.PipelineItem).filter(
        models.PipelineItem.user_id == user.id
    )
    if status:
        query = query.filter(models.PipelineItem.status == status)
    items = query.order_by(models.PipelineItem.created_at.desc()).all()
    return [_to_response(item) for item in items]


@router.post("/", response_model=PipelineItemResponse, status_code=201)
def add_pipeline_item(
    body: PipelineItemCreate,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Add a single pipeline item."""
    item = models.PipelineItem(
        user_id=user.id,
        url=body.url,
        jd_text=body.jd_text,
        company_name=body.company_name,
        role_title=body.role_title,
        source="manual",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _to_response(item)


@router.post("/bulk", response_model=list[PipelineItemResponse], status_code=201)
def add_bulk_pipeline_items(
    body: BulkPipelineCreate,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Add multiple pipeline items at once."""
    created = []
    for entry in body.items:
        item = models.PipelineItem(
            user_id=user.id,
            url=entry.url,
            jd_text=entry.jd_text,
            company_name=entry.company_name,
            role_title=entry.role_title,
            source="manual",
        )
        db.add(item)
        created.append(item)
    db.commit()
    for item in created:
        db.refresh(item)
    return [_to_response(item) for item in created]


@router.patch("/{item_id}", response_model=PipelineItemResponse)
def update_pipeline_item(
    item_id: str,
    body: dict,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Update a pipeline item's status."""
    item = (
        db.query(models.PipelineItem)
        .filter(
            models.PipelineItem.id == item_id,
            models.PipelineItem.user_id == user.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Pipeline item not found")
    if "status" in body:
        item.status = body["status"]
    db.commit()
    db.refresh(item)
    return _to_response(item)


@router.delete("/{item_id}", status_code=204)
def delete_pipeline_item(
    item_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Delete a pipeline item."""
    item = (
        db.query(models.PipelineItem)
        .filter(
            models.PipelineItem.id == item_id,
            models.PipelineItem.user_id == user.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Pipeline item not found")
    db.delete(item)
    db.commit()


@router.post("/{item_id}/evaluate")
async def evaluate_pipeline_item(
    item_id: str,
    resume_file: Optional[UploadFile] = File(None),
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Trigger evaluation for a pipeline item. Optionally accepts a resume file upload."""
    item = (
        db.query(models.PipelineItem)
        .filter(
            models.PipelineItem.id == item_id,
            models.PipelineItem.user_id == user.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Pipeline item not found")

    jd_text = item.jd_text
    if not jd_text and item.url:
        jd_text = f"Job posting at: {item.url}"
    if not jd_text:
        raise HTTPException(status_code=400, detail="Pipeline item has no JD text or URL")

    # Get resume text — prefer uploaded file, fall back to latest DB resume
    resume_text = None
    if resume_file and resume_file.filename:
        try:
            from app.services.resume_parser import ResumeParser
            parser = ResumeParser()
            resume_data = await parser.parse_file(resume_file)
            resume_text = resume_data.get("raw_text", "")
        except Exception as e:
            logger.warning("Failed to parse uploaded resume: %s", e)

    if not resume_text:
        resume = (
            db.query(models.Resume)
            .filter(models.Resume.user_id == user.id)
            .order_by(models.Resume.created_at.desc())
            .first()
        )
        if not resume or not resume.raw_content:
            raise HTTPException(status_code=400, detail="No resume found. Upload a resume file or add one to your profile first.")
        resume_text = resume.raw_content

    # Mark as evaluating
    item.status = models.PipelineStatus.EVALUATING
    db.commit()

    try:
        from app.services.evaluation_service import EvaluationService
        import uuid

        svc = EvaluationService()
        result = await svc.run_full_evaluation(
            jd_text=jd_text,
            resume_text=resume_text,
            job_url=item.url,
            company=item.company_name,
        )

        job_title = (result.get("block_a", {}) or {}).get("one_liner", "Untitled Role")
        evaluation = models.JobEvaluation(
            id=str(uuid.uuid4()),
            user_id=user.id,
            job_url=item.url,
            job_title=job_title,
            company=item.company_name or "Unknown",
            jd_text=jd_text,
            overall_score=result.get("overall_score", 0.0),
            ats_score=result.get("ats_score", 0),
            archetype=result.get("archetype"),
            block_a=result.get("block_a"),
            block_b=result.get("block_b"),
            block_c=result.get("block_c"),
            block_d=result.get("block_d"),
            block_e=result.get("block_e"),
            block_f=result.get("block_f"),
            block_g=result.get("block_g"),
        )
        db.add(evaluation)

        item.status = models.PipelineStatus.EVALUATED
        item.evaluation_id = evaluation.id
        db.commit()

        return {"evaluation_id": evaluation.id, "overall_score": result.get("overall_score", 0)}
    except Exception as e:
        logger.error("Pipeline evaluation failed for %s: %s", item_id, e)
        item.status = models.PipelineStatus.PENDING
        db.commit()
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")


def _to_response(item: models.PipelineItem) -> PipelineItemResponse:
    """Convert a PipelineItem model to a response schema."""
    return PipelineItemResponse(
        id=item.id,
        url=item.url,
        jd_text=item.jd_text,
        company_name=item.company_name,
        role_title=item.role_title,
        source=item.source if isinstance(item.source, str) else item.source,
        status=item.status.value if hasattr(item.status, "value") else str(item.status),
        evaluation_id=item.evaluation_id,
        created_at=item.created_at.isoformat() if item.created_at else "",
    )

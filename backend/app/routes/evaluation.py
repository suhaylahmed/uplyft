"""
Evaluation API routes — 7-block job evaluation system.
"""

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.db.models import PipelineStatus
from app.routes.auth import require_user
from app.services.evaluation_service import EvaluationService
from app.services.resume_parser import ResumeParser
from app.schemas.evaluation import EvaluationResponse, EvaluationListItem

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/", response_model=EvaluationResponse)
async def run_evaluation(
    job_url: Optional[str] = Form(None),
    jd_text: Optional[str] = Form(None),
    company: Optional[str] = Form(None),
    resume_file: Optional[UploadFile] = File(None),
    resume_id: Optional[str] = Form(None),
    resume_text: Optional[str] = Form(None),
    pipeline_item_id: Optional[str] = Form(None),
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Run full 7-block evaluation against a job description."""

    # --- Validate JD input ---
    if not jd_text and not job_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either jd_text or job_url is required.",
        )

    # --- Resolve resume text ---
    resolved_resume_text: Optional[str] = None

    if resume_file and resume_file.filename:
        content = await resume_file.read()
        parser = ResumeParser()
        resolved_resume_text = parser.parse(content, resume_file.filename)
    elif resume_id:
        resume = db.query(models.Resume).filter(
            models.Resume.id == resume_id,
            models.Resume.user_id == user.id,
        ).first()
        if not resume or not resume.raw_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found or has no content.",
            )
        resolved_resume_text = resume.raw_content
    elif resume_text:
        resolved_resume_text = resume_text

    if not resolved_resume_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume content is required (upload file, provide resume_id, or paste resume_text).",
        )

    # --- Run evaluation ---
    service = EvaluationService()
    result = await service.run_full_evaluation(
        jd_text=jd_text or "",
        resume_text=resolved_resume_text,
        job_url=job_url,
        company=company,
    )

    # Derive job_title from block_a
    job_title = result.get("block_a", {}).get("one_liner", "Untitled Role") if result.get("block_a") else "Untitled Role"
    detected_company = company or "Unknown Company"

    # --- Persist JobEvaluation ---
    evaluation = models.JobEvaluation(
        id=str(uuid.uuid4()),
        user_id=user.id,
        job_url=job_url,
        job_title=job_title,
        company=detected_company,
        jd_text=jd_text or "",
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

    # --- Auto-save STAR+R stories from block_f ---
    block_f = result.get("block_f") or {}
    stories = block_f.get("stories", [])
    for story in stories:
        if not isinstance(story, dict):
            continue
        user_story = models.UserStory(
            id=str(uuid.uuid4()),
            user_id=user.id,
            source_evaluation_id=evaluation.id,
            situation=story.get("situation", ""),
            task=story.get("task", ""),
            action=story.get("action", ""),
            result=story.get("result", ""),
            reflection=story.get("reflection", ""),
            tags=story.get("tags"),
        )
        db.add(user_story)

    # --- Update pipeline item if linked ---
    if pipeline_item_id:
        pipeline_item = db.query(models.PipelineItem).filter(
            models.PipelineItem.id == pipeline_item_id,
            models.PipelineItem.user_id == user.id,
        ).first()
        if pipeline_item:
            pipeline_item.status = PipelineStatus.EVALUATED
            pipeline_item.evaluation_id = evaluation.id

    db.commit()
    db.refresh(evaluation)

    return EvaluationResponse(
        id=evaluation.id,
        job_title=evaluation.job_title,
        company=evaluation.company,
        overall_score=evaluation.overall_score,
        ats_score=evaluation.ats_score,
        archetype=evaluation.archetype,
        block_a=evaluation.block_a,
        block_b=evaluation.block_b,
        block_c=evaluation.block_c,
        block_d=evaluation.block_d,
        block_e=evaluation.block_e,
        block_f=evaluation.block_f,
        block_g=evaluation.block_g,
        created_at=str(evaluation.created_at),
    )


@router.get("/user/list", response_model=list[EvaluationListItem])
async def list_user_evaluations(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """List all evaluations for the current user."""
    evaluations = (
        db.query(models.JobEvaluation)
        .filter(models.JobEvaluation.user_id == user.id)
        .order_by(models.JobEvaluation.created_at.desc())
        .all()
    )
    return [
        EvaluationListItem(
            id=e.id,
            job_title=e.job_title,
            company=e.company,
            overall_score=e.overall_score,
            ats_score=e.ats_score,
            archetype=e.archetype,
            legitimacy_tier=(e.block_g or {}).get("tier") if e.block_g else None,
            created_at=str(e.created_at),
        )
        for e in evaluations
    ]


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(
    evaluation_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Get a single evaluation by ID (must belong to current user)."""
    evaluation = db.query(models.JobEvaluation).filter(
        models.JobEvaluation.id == evaluation_id,
        models.JobEvaluation.user_id == user.id,
    ).first()

    if not evaluation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation not found.",
        )

    return EvaluationResponse(
        id=evaluation.id,
        job_title=evaluation.job_title,
        company=evaluation.company,
        overall_score=evaluation.overall_score,
        ats_score=evaluation.ats_score,
        archetype=evaluation.archetype,
        block_a=evaluation.block_a,
        block_b=evaluation.block_b,
        block_c=evaluation.block_c,
        block_d=evaluation.block_d,
        block_e=evaluation.block_e,
        block_f=evaluation.block_f,
        block_g=evaluation.block_g,
        created_at=str(evaluation.created_at),
    )

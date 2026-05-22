"""Interview preparation routes."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import get_current_user
from app.schemas.starr import StarRGenerateRequest, StarRGenerateResponse
from app.schemas.interview_prep import (
    StoryCreate,
    StoryUpdate,
    StoryResponse,
    CompanyIntelResponse,
    InterviewPrepRequest,
    InterviewPrepResponse,
)
from app.services.interview_prep_service import InterviewPrepService

logger = logging.getLogger(__name__)
router = APIRouter()
service = InterviewPrepService()


def require_user(
    user: Optional[models.User] = Depends(get_current_user),
) -> models.User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def _story_to_response(story: models.UserStory) -> StoryResponse:
    return StoryResponse(
        id=story.id,
        situation=story.situation,
        task=story.task,
        action=story.action,
        result=story.result,
        reflection=story.reflection or "",
        tags=story.tags,
        is_favorite=story.is_favorite,
        source_evaluation_id=story.source_evaluation_id,
        created_at=str(story.created_at),
    )


def _intel_to_response(intel: models.CompanyIntel) -> CompanyIntelResponse:
    return CompanyIntelResponse(
        id=intel.id,
        company_name=intel.company_name,
        process_overview=intel.process_overview,
        common_questions=intel.common_questions,
        culture_signals=intel.culture_signals,
        known_quirks=intel.known_quirks,
        sources=intel.sources,
        last_updated=str(intel.last_updated),
    )


# ── Story CRUD ─────────────────────────────────────────────────────────


@router.get("/stories", response_model=list[StoryResponse])
def list_stories(
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter by"),
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """List user's stories, optionally filtered by tags."""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    stories = service.get_stories(user.id, db, tags=tag_list)
    return [_story_to_response(s) for s in stories]


@router.post("/stories", response_model=StoryResponse, status_code=201)
def create_story(
    data: StoryCreate,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Create a new STAR story."""
    story = service.create_story(user.id, data, db)
    return _story_to_response(story)


@router.put("/stories/{story_id}", response_model=StoryResponse)
def update_story(
    story_id: str,
    data: StoryUpdate,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Update an existing story."""
    story = service.update_story(story_id, user.id, data, db)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    return _story_to_response(story)


@router.delete("/stories/{story_id}", status_code=204)
def delete_story(
    story_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Delete a story."""
    if not service.delete_story(story_id, user.id, db):
        raise HTTPException(status_code=404, detail="Story not found")


@router.get("/stories/{story_id}/toggle-favorite", response_model=StoryResponse)
def toggle_favorite(
    story_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Toggle a story's favorite status."""
    story = service.toggle_favorite(story_id, user.id, db)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    return _story_to_response(story)


# ── Company intel ──────────────────────────────────────────────────────


@router.post("/company/{company}", response_model=CompanyIntelResponse)
async def get_company_intel(
    company: str,
    force_refresh: bool = Query(False),
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Get or refresh company interview intel (cached 30 days)."""
    intel = await service.get_or_refresh_company_intel(company, db, force_refresh)
    return _intel_to_response(intel)


# ── Full interview prep ───────────────────────────────────────────────


@router.post("/prepare", response_model=InterviewPrepResponse)
async def prepare_for_interview(
    data: InterviewPrepRequest,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Full interview preparation: company intel + matched stories + suggested questions."""
    result = await service.match_stories_to_role(
        user.id, data.company, data.role, data.jd_text, db
    )
    return InterviewPrepResponse(
        company_intel=_intel_to_response(result["company_intel"]),
        matched_stories=[_story_to_response(s) for s in result["matched_stories"]],
        suggested_questions=result["suggested_questions"],
    )


# ── STAR+R strategy generation ────────────────────────────────────────


@router.post("/generate-starr", response_model=StarRGenerateResponse)
async def generate_starr(
    data: StarRGenerateRequest,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Generate STAR+R answer templates for interview questions. Free — included in Tailor's 4 credits."""
    questions = [{"question": q.question, "category": q.category} for q in data.questions]

    result = await service.generate_starr_templates(
        questions=questions,
        job_title=data.job_title,
        company=data.company,
        job_description_summary=data.job_description_summary,
    )

    return StarRGenerateResponse(strategies=result.get("strategies", []))

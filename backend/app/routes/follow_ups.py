"""Follow-up management routes."""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


def require_user(
    user: Optional[models.User] = Depends(get_current_user),
) -> models.User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


@router.get("/")
def list_follow_ups(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """List user's pending follow-ups (not dismissed, not completed), ordered by due_date."""
    items = (
        db.query(models.FollowUp)
        .filter(
            models.FollowUp.user_id == user.id,
            models.FollowUp.dismissed == False,  # noqa: E712
            models.FollowUp.completed_at.is_(None),
        )
        .order_by(models.FollowUp.due_date.asc())
        .all()
    )
    return [_to_dict(f) for f in items]


@router.post("/{follow_up_id}/complete")
def complete_follow_up(
    follow_up_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Mark a follow-up as completed."""
    fu = (
        db.query(models.FollowUp)
        .filter(
            models.FollowUp.id == follow_up_id,
            models.FollowUp.user_id == user.id,
        )
        .first()
    )
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    fu.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(fu)
    return _to_dict(fu)


@router.post("/{follow_up_id}/dismiss")
def dismiss_follow_up(
    follow_up_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Dismiss a follow-up."""
    fu = (
        db.query(models.FollowUp)
        .filter(
            models.FollowUp.id == follow_up_id,
            models.FollowUp.user_id == user.id,
        )
        .first()
    )
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    fu.dismissed = True
    db.commit()
    db.refresh(fu)
    return _to_dict(fu)


def _to_dict(fu: models.FollowUp) -> dict:
    return {
        "id": fu.id,
        "job_application_id": fu.job_application_id,
        "follow_up_type": fu.follow_up_type.value if hasattr(fu.follow_up_type, "value") else str(fu.follow_up_type),
        "due_date": fu.due_date.isoformat() if fu.due_date else None,
        "completed_at": fu.completed_at.isoformat() if fu.completed_at else None,
        "dismissed": fu.dismissed,
        "notes": fu.notes,
        "created_at": fu.created_at.isoformat() if fu.created_at else None,
    }

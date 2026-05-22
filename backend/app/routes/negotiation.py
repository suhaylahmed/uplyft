"""Negotiation strategy routes."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import require_user
from app.services.negotiation_service import NegotiationService

logger = logging.getLogger(__name__)
router = APIRouter()
service = NegotiationService()


@router.post("/prepare")
async def prepare_negotiation(
    company: str = Form(...),
    role: str = Form(...),
    current_offer: Optional[str] = Form(None),
    target_comp: Optional[str] = Form(None),
    evaluation_id: Optional[str] = Form(None),
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Generate a negotiation strategy for a given role and offer."""
    evaluation_data = None

    if evaluation_id:
        evaluation = (
            db.query(models.JobEvaluation)
            .filter(
                models.JobEvaluation.id == evaluation_id,
                models.JobEvaluation.user_id == current_user.id,
            )
            .first()
        )
        if not evaluation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluation not found.",
            )
        evaluation_data = {
            "block_c": evaluation.block_c,
            "block_d": evaluation.block_d,
        }

    result = await service.prepare_negotiation(
        company=company,
        role=role,
        current_offer=current_offer,
        target_comp=target_comp,
        evaluation_data=evaluation_data,
    )

    return result

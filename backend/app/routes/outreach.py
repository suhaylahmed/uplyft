"""Outreach drafting routes."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Form
from app.db import models
from app.routes.auth import require_user
from app.services.outreach_service import OutreachService

logger = logging.getLogger(__name__)
router = APIRouter()
service = OutreachService()


@router.post("/draft")
async def draft_outreach(
    company: str = Form(...),
    role: str = Form(...),
    contact_type: str = Form("recruiter"),
    resume_summary: Optional[str] = Form(None),
    additional_context: Optional[str] = Form(None),
    current_user: models.User = Depends(require_user),
):
    """Draft LinkedIn/email outreach messages for a target company and role."""
    result = await service.draft_outreach(
        company=company,
        role=role,
        contact_type=contact_type,
        resume_summary=resume_summary,
        additional_context=additional_context,
    )

    return result

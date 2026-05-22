"""
Authorization utilities for ownership verification.

This module provides helper functions to verify that users can only access
resources they own (preventing IDOR vulnerabilities).
"""

import logging
from typing import Optional

from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.db.crud import ResumeCRUD, ResumeVersionCRUD, JobApplicationCRUD
from app.routes.auth import require_user

logger = logging.getLogger(__name__)


class OwnershipError(Exception):
    """Raised when a user tries to access a resource they don't own."""
    pass


def verify_resume_ownership(
    resume_id: str,
    user_id: str,
    db: Session,
    raise_on_fail: bool = True
) -> bool:
    """
    Verify that a resume belongs to the specified user.
    
    Args:
        resume_id: The resume ID to check
        user_id: The expected owner user ID
        db: Database session
        raise_on_fail: If True, raises HTTPException instead of returning False
    
    Returns:
        True if user owns the resume
    
    Raises:
        HTTPException: 404 if resume not found or doesn't belong to user (when raise_on_fail=True)
    """
    resume = ResumeCRUD.get_by_id(db, resume_id)
    
    if not resume:
        if raise_on_fail:
            raise HTTPException(status_code=404, detail="Resume not found")
        return False
    
    if resume.user_id != user_id:
        logger.warning(
            "Ownership violation: user %s attempted to access resume %s owned by %s",
            user_id, resume_id, resume.user_id
        )
        if raise_on_fail:
            raise HTTPException(status_code=404, detail="Resume not found")
        return False
    
    return True


def verify_resume_version_ownership(
    version_id: str,
    user_id: str,
    db: Session,
    raise_on_fail: bool = True
) -> bool:
    """
    Verify that a resume version belongs to the specified user.
    
    Args:
        version_id: The resume version ID to check
        user_id: The expected owner user ID
        db: Database session
        raise_on_fail: If True, raises HTTPException instead of returning False
    
    Returns:
        True if user owns the resume version
    
    Raises:
        HTTPException: 404 if version not found or doesn't belong to user
    """
    version = ResumeVersionCRUD.get_by_id(db, version_id)
    
    if not version:
        if raise_on_fail:
            raise HTTPException(status_code=404, detail="Resume version not found")
        return False
    
    # Get the parent resume to check ownership
    resume = ResumeCRUD.get_by_id(db, version.resume_id)
    if not resume or resume.user_id != user_id:
        logger.warning(
            "Ownership violation: user %s attempted to access resume version %s",
            user_id, version_id
        )
        if raise_on_fail:
            raise HTTPException(status_code=404, detail="Resume version not found")
        return False
    
    return True


def verify_job_application_ownership(
    application_id: str,
    user_id: str,
    db: Session,
    raise_on_fail: bool = True
) -> bool:
    """
    Verify that a job application belongs to the specified user.
    
    Args:
        application_id: The job application ID to check
        user_id: The expected owner user ID
        db: Database session
        raise_on_fail: If True, raises HTTPException instead of returning False
    
    Returns:
        True if user owns the job application
    
    Raises:
        HTTPException: 404 if application not found or doesn't belong to user
    """
    application = JobApplicationCRUD.get_by_id(db, application_id)
    
    if not application:
        if raise_on_fail:
            raise HTTPException(status_code=404, detail="Job application not found")
        return False
    
    if application.user_id != user_id:
        logger.warning(
            "Ownership violation: user %s attempted to access job application %s owned by %s",
            user_id, application_id, application.user_id
        )
        if raise_on_fail:
            raise HTTPException(status_code=404, detail="Job application not found")
        return False
    
    return True


def require_ownership(resume_id: str, current_user: models.User = Depends(require_user), db: Session = Depends(get_db)):
    """
    Dependency that verifies the current user owns the specified resume.
    Use this in route definitions to enforce ownership.
    
    Example:
        @router.get("/resumes/{resume_id}")
        async def get_resume(
            resume_id: str,
            ownership: bool = Depends(require_ownership)
        ):
            # If we get here, user owns the resume
            pass
    """
    verify_resume_ownership(resume_id, current_user.id, db)
    return True

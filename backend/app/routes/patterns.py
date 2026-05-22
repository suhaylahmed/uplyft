"""Pattern analysis routes."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import get_current_user
from app.schemas.patterns import PatternAnalysisResponse, RecommendationsResponse
from app.services.pattern_analyzer import PatternAnalyzer

logger = logging.getLogger(__name__)
router = APIRouter()
analyzer = PatternAnalyzer()


def require_user(
    user: Optional[models.User] = Depends(get_current_user),
) -> models.User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


@router.get("/analysis", response_model=PatternAnalysisResponse)
def get_pattern_analysis(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Full pattern analysis of the authenticated user's application history."""
    result = analyzer.analyze(user.id, db)
    return result


@router.get("/recommendations", response_model=RecommendationsResponse)
def get_recommendations(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Return only actionable recommendations from the pattern analysis."""
    result = analyzer.analyze(user.id, db)
    return {"recommendations": result["insights"]}

"""
Tailor Resume API Routes

Provides endpoints for getting learning recommendations (certifications, resources, projects)
based on user's target role and skills.

All recommendations are served from cached DB data - no live scraping during requests.
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import require_user
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.config import get_settings
from app.services.entitlement_service import EntitlementService
from app.services.tailor_recommender import TailorRecommenderService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tailor-resume", tags=["tailor-resume"])


def _ensure_tailor_paid_access(user: models.User) -> None:
    if get_settings().free_access or EntitlementService.has_paid_access(user):
        return

    if user.plan_expires_at:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your plan has expired. Upgrade to access Tailor.",
        )

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Upgrade to access Tailor.",
    )


# Request/Response Models

class RecommendationsRequest(BaseModel):
    """Request model for getting recommendations"""
    target_role: str = Field(
        ...,
        description="Target job role (e.g., 'Software Engineer', 'Data Scientist')",
        min_length=2,
        max_length=200,
    )
    skills: List[str] = Field(
        ...,
        description="List of user's current skills",
        min_length=1,
    )
    experience_level: str = Field(
        ...,
        description="Experience level: beginner, intermediate, or advanced",
        pattern="^(beginner|intermediate|advanced|entry|mid|senior|junior|intern|trainee|associate|specialist)$",
    )
    country: Optional[str] = Field(
        default=None,
        description="User's country (for cost considerations)",
    )
    max_each: int = Field(
        default=10,
        description="Maximum recommendations per category",
        ge=1,
        le=50,
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "target_role": "Full Stack Developer",
                "skills": ["JavaScript", "React", "Node.js", "HTML", "CSS"],
                "experience_level": "intermediate",
                "country": "US",
                "max_each": 10,
            }
        }


class LearningItemResponse(BaseModel):
    """Individual learning item in response"""
    id: str
    title: str
    provider: str
    url: str
    summary: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    level: Optional[str] = None
    cost: Optional[str] = None
    duration: Optional[str] = None
    popularity_signals: dict = Field(default_factory=dict)
    source_domain: str
    score: float
    why_relevant: Optional[str] = None


class RecommendationsResponse(BaseModel):
    """Response model for recommendations"""
    certifications: List[LearningItemResponse]
    resources: List[LearningItemResponse]
    projects: List[LearningItemResponse]
    
    class Config:
        json_schema_extra = {
            "example": {
                "certifications": [
                    {
                        "id": "abc-123",
                        "title": "AWS Certified Solutions Architect - Associate",
                        "provider": "Amazon Web Services (AWS)",
                        "url": "https://aws.amazon.com/certification/certified-solutions-architect-associate/",
                        "summary": "Associate-level certification for experienced professionals",
                        "tags": ["aws", "cloud", "certification", "architecture"],
                        "level": "intermediate",
                        "cost": "$150 USD",
                        "duration": "130 minutes",
                        "source_domain": "aws.amazon.com",
                        "score": 0.92,
                        "why_relevant": "This certification validates cloud architecture skills needed for full-stack roles",
                    }
                ],
                "resources": [],
                "projects": [],
            }
        }


class StatsResponse(BaseModel):
    """Response model for learning items stats"""
    total_items: int
    by_type: dict
    by_source: dict
    last_updated: Optional[str] = None


# Routes

@router.post(
    "/recommendations",
    response_model=RecommendationsResponse,
    summary="Get learning recommendations",
    description="""
    Get personalized recommendations for certifications, learning resources, and project ideas
    based on your target role and current skills.
    
    All recommendations are pre-scraped and cached in the database for fast response times.
    No live scraping occurs during the request.
    
    Recommendations are ranked by:
    - Skill overlap with your provided skills
    - Source trustworthiness (official docs > community content)
    - Content freshness
    - Popularity signals (stars, enrollments)
    - Level appropriateness
    """,
    responses={
        200: {"description": "Recommendations retrieved successfully"},
        422: {"description": "Invalid request parameters"},
        500: {"description": "Internal server error"},
    },
)
async def get_recommendations(
    http_request: Request,
    request: RecommendationsRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_user),
) -> RecommendationsResponse:
    """
    Get personalized learning recommendations.
    
    Returns certifications, resources, and projects relevant to your target role and skills.
    """
    # Credit gate
    settings = get_settings()
    _ensure_tailor_paid_access(current_user)
    credits_needed = 0 if settings.free_access else settings.credits_per_feature["TAILOR_TO_JD"]
    if credits_needed and (balance := CreditService.check_balance(db, current_user.id)) < credits_needed:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "insufficient_credits",
                "required": credits_needed,
                "available": balance,
                "feature": "Tailor to JD"
            }
        )

    try:
        # Create recommender service
        recommender = TailorRecommenderService.create_recommender(db)
        
        # Get recommendations
        results = recommender.get_recommendations(
            target_role=request.target_role,
            skills=request.skills,
            experience_level=request.experience_level,
            country=request.country,
            max_each=request.max_each,
        )
        
        logger.info(
            f"Generated recommendations for role={request.target_role}: "
            f"{len(results['certifications'])} certs, "
            f"{len(results['resources'])} resources, "
            f"{len(results['projects'])} projects"
        )
        
        # Deduct credits after successful processing
        try:
            if credits_needed:
                CreditService.deduct_credits(db, current_user.id, credits_needed, "TAILOR_TO_JD", description="Tailor to JD")
                http_request.state.credits_charged = credits_needed
        except InsufficientCreditsError:
            pass

        return RecommendationsResponse(**results)
        
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate recommendations: {str(e)}",
        )


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Get learning items statistics",
    description="Get statistics about cached learning items in the database",
)
async def get_stats(db: Session = Depends(get_db)) -> StatsResponse:
    """Get statistics about available learning items."""
    from app.db.crud import LearningItemCRUD
    from sqlalchemy import func
    from app.db.models import LearningItem
    
    try:
        # Get counts by type
        by_type = LearningItemCRUD.count_by_type(db)
        
        # Get counts by source domain
        source_results = db.query(
            LearningItem.source_domain,
            func.count(LearningItem.id)
        ).group_by(LearningItem.source_domain).all()
        by_source = {domain: count for domain, count in source_results}
        
        # Get total
        total = sum(by_type.values())
        
        # Get last updated
        last_item = db.query(LearningItem).order_by(
            LearningItem.last_verified_at.desc()
        ).first()
        
        last_updated = None
        if last_item and last_item.last_verified_at:
            last_updated = last_item.last_verified_at.isoformat()
        
        return StatsResponse(
            total_items=total,
            by_type=by_type,
            by_source=by_source,
            last_updated=last_updated,
        )
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get stats: {str(e)}",
        )


@router.get(
    "/health",
    summary="Check recommendation service health",
    description="Check if the recommendation service is healthy and has cached data",
)
async def health_check(db: Session = Depends(get_db)) -> dict:
    """Health check endpoint for the recommendation service."""
    from app.db.crud import LearningItemCRUD
    
    try:
        counts = LearningItemCRUD.count_by_type(db)
        total = sum(counts.values())
        
        if total == 0:
            return {
                "status": "warning",
                "message": "No learning items in database. Run scrapers to populate.",
                "total_items": 0,
            }
        
        return {
            "status": "healthy",
            "total_items": total,
            "by_type": counts,
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }

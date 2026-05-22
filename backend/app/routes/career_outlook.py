"""
Career Outlook Router - API endpoints for market trends and career guidance

Security improvements:
- Authentication required on POST /career-outlook
- Error responses do not leak internal details
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import require_user
from app.services.career_outlook import career_outlook_service
from app.security.rate_limiter import limiter

logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response Models
class ExperienceItem(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    title: str = Field(..., max_length=200)
    company: str = Field(..., max_length=200)
    start_date: Optional[str] = Field(None, max_length=50)
    end_date: Optional[str] = Field(None, max_length=50)
    responsibilities: List[str] = Field(default_factory=list, max_length=50)


class EducationItem(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    degree: str = Field(..., max_length=200)
    institution: str = Field(..., max_length=200)


class ProjectItem(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    name: str = Field(..., max_length=200)
    description: str = Field(..., max_length=2000)
    technologies: List[str] = Field(default_factory=list, max_length=20)


class ResumeData(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    name: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=255)
    skills: List[str] = Field(default_factory=list, max_length=100)
    experience: List[ExperienceItem] = Field(default_factory=list, max_length=20)
    education: List[EducationItem] = Field(default_factory=list, max_length=10)
    projects: List[ProjectItem] = Field(default_factory=list, max_length=20)
    certifications: List[str] = Field(default_factory=list, max_length=20)
    raw_text: Optional[str] = Field(None, max_length=15000)


class InferredRole(BaseModel):
    primary_role: str
    secondary_roles: List[str]
    confidence: int


class MarketSnapshot(BaseModel):
    india_demand_score: int
    global_demand_score: int
    hiring_outlook: str
    summary: str


class Trends(BaseModel):
    hot_skills: List[str]
    hot_tools: List[str]
    declining_skills: List[str]
    emerging_skills: List[str]
    trend_notes: str


class AIImpact(BaseModel):
    ai_takeover_probability: int
    risk_level: str
    explanation: str
    time_horizon: str


class RecommendedPivot(BaseModel):
    target_role: str
    why_this_role: str
    bridge_skills_to_learn: List[str]
    first_project_to_build: str


class PivotGuidance(BaseModel):
    pivot_needed: bool
    reason: str
    recommended_pivots: List[RecommendedPivot]


class PortfolioProject(BaseModel):
    name: str
    description: str
    skills_proven: List[str]
    difficulty: str
    why_recruiters_like_it: str


class StayRelevantPlan(BaseModel):
    skills_to_learn_next: List[str]
    certifications_to_consider: List[str]
    portfolio_projects: List[PortfolioProject]
    next_30_days: List[str]
    next_90_days: List[str]


class CareerOutlookResponse(BaseModel):
    inferred_role: InferredRole
    market_snapshot: MarketSnapshot
    trends: Trends
    ai_impact: AIImpact
    pivot_guidance: PivotGuidance
    stay_relevant_plan: StayRelevantPlan


@router.post("/career-outlook", response_model=CareerOutlookResponse)
@limiter.limit("10/minute")  # Per-user rate limit for expensive AI endpoint
async def generate_career_outlook(
    request: Request,  # Required for rate limiting
    resume_data: ResumeData,
    current_user: models.User = Depends(require_user),
):
    # Store user_id in request state for rate limit key function
    request.state.user_id = current_user.id
    """
    Generate comprehensive career outlook based on resume data.
    Authentication required.

    This endpoint analyzes the resume and provides:
    - Inferred role(s) based on skills/experience
    - Market demand (India + Global)
    - AI impact analysis and automation risk
    - Pivot recommendations if needed
    - Skills to learn and portfolio projects
    - 30/90 day action plans
    """
    try:
        # Convert Pydantic model to dict
        data = resume_data.dict()

        # Generate career outlook
        result = await career_outlook_service.generate_career_outlook(data)

        return result

    except Exception as e:
        logger.error("Failed to generate career outlook: %s", type(e).__name__)
        raise HTTPException(
            status_code=500, detail="Failed to generate career outlook"
        )


@router.get("/career-outlook/health")
async def career_outlook_health():
    """Health check for career outlook service"""
    return {"status": "healthy", "service": "career_outlook", "version": "1.0.0"}

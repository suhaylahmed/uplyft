"""Schemas for application pattern analysis."""

from pydantic import BaseModel
from typing import List, Dict


class ArchetypeStats(BaseModel):
    archetype: str
    total: int
    applied: int
    interviews: int
    offers: int
    success_rate: float  # offers / applied as percentage


class RejectionAnalysis(BaseModel):
    stage: str
    count: int
    percentage: float


class PatternInsight(BaseModel):
    category: str  # "archetype", "timing", "score", "general"
    insight: str
    recommendation: str
    confidence: str  # "high", "medium", "low"


class PatternAnalysisResponse(BaseModel):
    total_applications: int
    total_evaluations: int
    archetype_stats: List[ArchetypeStats]
    rejection_analysis: List[RejectionAnalysis]
    avg_score_by_outcome: Dict[str, float]
    insights: List[PatternInsight]


class RecommendationsResponse(BaseModel):
    recommendations: List[PatternInsight]

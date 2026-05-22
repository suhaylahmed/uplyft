"""Pydantic schemas for the 7-block evaluation system."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class RoleSummary(BaseModel):
    """Block A: Role Summary"""
    archetype: str = Field(..., description="Detected role archetype")
    domain: str = Field(..., description="Industry domain")
    function: str = Field(..., description="Job function")
    seniority: str = Field(..., description="Seniority level")
    remote_policy: Optional[str] = None
    team_size: Optional[str] = None
    one_liner: str = Field(..., description="One-line summary of the role")


class RequirementMatch(BaseModel):
    """Single JD requirement mapped to resume evidence."""
    requirement: str
    resume_evidence: Optional[str] = None
    match_strength: str = Field(..., description="strong, partial, gap")
    mitigation: Optional[str] = Field(None, description="How to address if gap")


class ResumeMatch(BaseModel):
    """Block B: Resume Match"""
    matches: List[RequirementMatch]
    hard_blockers: List[str] = []
    nice_to_haves: List[str] = []
    overall_fit: str = Field(..., description="strong, moderate, weak")


class LevelStrategy(BaseModel):
    """Block C: Level & Strategy"""
    detected_seniority: str
    user_seniority: str
    mismatch: Optional[str] = Field(None, description="overqualified, underqualified, aligned")
    positioning_strategy: str
    proof_points: List[str] = []
    downlevel_plan: Optional[str] = None


class CompensationIntel(BaseModel):
    """Block D: Compensation Intel"""
    salary_range: Optional[Any] = None  # AI may return str, dict, or int
    market_median: Optional[Any] = None  # AI may return str or int
    company_comp_reputation: Optional[str] = None
    negotiation_leverage: Optional[str] = None
    sources: List[str] = []


class PersonalizationPlan(BaseModel):
    """Block E: Resume Personalization Plan"""
    top_resume_changes: List[str] = Field(..., max_length=5)
    top_linkedin_updates: List[str] = Field(default=[], max_length=5)
    keyword_injection: List[str] = Field(default=[], description="Keywords to inject")
    keyword_placement: Dict[str, List[str]] = Field(default={}, description="section -> keywords")


class STARStory(BaseModel):
    """Single STAR+R story."""
    situation: str
    task: str
    action: str
    result: str
    reflection: str = ""
    relevant_requirement: Optional[str] = None
    tags: List[str] = []


class InterviewPrep(BaseModel):
    """Block F: Interview Prep"""
    stories: List[STARStory] = Field(..., min_length=1, max_length=10)


class PostingLegitimacy(BaseModel):
    """Block G: Posting Legitimacy"""
    tier: str = Field(..., description="HIGH_CONFIDENCE, PROCEED_WITH_CAUTION, SUSPICIOUS")
    signals: List[Dict[str, str]] = Field(default=[], description="List of {signal, assessment}")
    confidence_score: float = Field(ge=0.0, le=1.0)
    recommendation: str


class EvaluationRequest(BaseModel):
    """Request to evaluate a job against user's resume."""
    job_url: Optional[str] = None
    jd_text: Optional[str] = None
    resume_text: Optional[str] = None
    resume_id: Optional[str] = None
    pipeline_item_id: Optional[str] = None


class BatchEvaluationRequest(BaseModel):
    """Request to evaluate multiple jobs."""
    items: List[EvaluationRequest] = Field(..., min_length=1, max_length=20)


class EvaluationResponse(BaseModel):
    """Full 7-block evaluation response."""
    id: str
    job_title: str
    company: str
    overall_score: float
    ats_score: int
    archetype: Optional[str] = None
    block_a: Optional[RoleSummary] = None
    block_b: Optional[ResumeMatch] = None
    block_c: Optional[LevelStrategy] = None
    block_d: Optional[CompensationIntel] = None
    block_e: Optional[PersonalizationPlan] = None
    block_f: Optional[InterviewPrep] = None
    block_g: Optional[PostingLegitimacy] = None
    created_at: str

    class Config:
        from_attributes = True


class EvaluationListItem(BaseModel):
    """Compact evaluation for list views."""
    id: str
    job_title: str
    company: str
    overall_score: float
    ats_score: int
    archetype: Optional[str] = None
    legitimacy_tier: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True

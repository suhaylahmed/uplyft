"""
Pydantic models for request/response validation
"""

import enum
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field, HttpUrl, field_validator


class InterviewQuestion(BaseModel):
    """Structured interview question"""

    question: str = Field(description="The interview question text")
    category: str = Field(
        description="Category (e.g., Technical, Behavioral, Soft Skills)"
    )
    skill: str = Field(description="The specific skill this question assesses")


class Resource(BaseModel):
    """Learning resource"""

    name: str = Field(description="Name or title of the resource")
    url: str = Field(default="", description="URL to the resource")
    type: str = Field(
        default="course",
        description="Type of resource (e.g., course, documentation, video, article)",
    )


# ── Rich gap-analysis sub-models ─────────────────────────────────────────────

class GapSkill(BaseModel):
    """A missing skill with context."""
    skill: str = Field(description="Name of the missing skill or tool")
    tier: str = Field(default="core", description="core | role_specific | bonus")
    why: str = Field(default="", description="Why this skill matters for the target role")
    priority: str = Field(default="High", description="Critical | High | Medium")

class GapCertification(BaseModel):
    """A recommended certification."""
    name: str = Field(description="Certification name")
    provider: str = Field(default="", description="Issuing body")
    url: str = Field(default="", description="Official URL")
    time_to_complete: str = Field(default="", description="Estimated duration")
    cost: str = Field(default="paid", description="free | paid | freemium")
    why: str = Field(default="", description="Why this cert matters in 2026")

class GapProject(BaseModel):
    """A suggested portfolio project."""
    name: str = Field(description="Project title")
    description: str = Field(default="", description="What to build and how")
    skills_demonstrated: List[str] = Field(default_factory=list, description="Skills this project proves")
    tools: List[str] = Field(default_factory=list, description="Specific tools/datasets to use")
    time_estimate: str = Field(default="", description="Time to complete")
    why: str = Field(default="", description="Why this project matters for the resume")

class GapResource(BaseModel):
    """A curated learning resource."""
    name: str = Field(description="Resource title")
    url: str = Field(default="", description="URL")
    resource_type: str = Field(default="course", description="official_docs | course | tutorial | hands_on_lab")
    provider: str = Field(default="", description="Platform or publisher")
    cost: str = Field(default="free", description="free | paid | freemium")
    why: str = Field(default="", description="Why this resource is recommended")


class GapAnalysis(BaseModel):
    """Structured gap analysis between resume and job requirements"""

    skills: List[GapSkill] = Field(
        default_factory=list, description="Missing technical skills with tier and rationale"
    )
    certifications: List[GapCertification] = Field(
        default_factory=list, description="Recommended certifications with provider info"
    )
    projects: List[GapProject] = Field(
        default_factory=list,
        description="Portfolio project ideas with tools and outcomes",
    )
    resources: List[GapResource] = Field(
        default_factory=list, description="Curated learning resources"
    )

    # ── Backward-compat validators: accept old flat-string lists ──────────

    @field_validator("skills", mode="before")
    @classmethod
    def _normalise_skills(cls, v):
        if not isinstance(v, list):
            return v
        out = []
        for item in v:
            if isinstance(item, str):
                out.append({"skill": item})
            elif isinstance(item, dict):
                # Ensure 'skill' key exists
                if "skill" not in item and "name" in item:
                    item["skill"] = item.pop("name")
                out.append(item)
            else:
                out.append(item)
        return out

    @field_validator("certifications", mode="before")
    @classmethod
    def _normalise_certs(cls, v):
        if not isinstance(v, list):
            return v
        out = []
        for item in v:
            if isinstance(item, str):
                out.append({"name": item})
            elif isinstance(item, dict):
                out.append(item)
            else:
                out.append(item)
        return out

    @field_validator("projects", mode="before")
    @classmethod
    def _normalise_projects(cls, v):
        if not isinstance(v, list):
            return v
        out = []
        for item in v:
            if isinstance(item, str):
                out.append({"name": item})
            elif isinstance(item, dict):
                out.append(item)
            else:
                out.append(item)
        return out

    @field_validator("resources", mode="before")
    @classmethod
    def _normalise_resources(cls, v):
        if not isinstance(v, list):
            return v
        out = []
        for item in v:
            if isinstance(item, str):
                out.append({"name": item})
            elif isinstance(item, dict):
                # Map old 'title' key and 'type' key
                if "name" not in item and "title" in item:
                    item["name"] = item.pop("title")
                if "resource_type" not in item and "type" in item:
                    item["resource_type"] = item.pop("type")
                out.append(item)
            else:
                out.append(item)
        return out


class KeywordEvidence(BaseModel):
    id: str
    keyword: str
    source: str
    priority: str
    evidence: Optional[str] = None


class ResumeEdit(BaseModel):
    id: str
    line_index: Optional[int] = None
    before: str = ""
    after: str
    evidence: str
    source: str
    keyword_ids: List[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    """Complete match analysis result"""

    match_score: int = Field(
        ge=0, le=100, description="Overall match percentage (0-100)"
    )
    requirements: List[KeywordEvidence] = Field(default_factory=list)
    original_resume: str = ""
    notice: str = ""
    matched_skills: List[str] = Field(
        default_factory=list,
        description="Skills from resume that match job requirements",
    )
    missing_skills: List[str] = Field(
        default_factory=list, description="Required skills missing from resume"
    )
    gap_analysis: GapAnalysis = Field(
        description="Detailed gap analysis with actionable recommendations"
    )
    ats_keywords: List[str] = Field(
        default_factory=list, description="ATS-optimized keywords to include in resume"
    )

    @field_validator("ats_keywords", mode="before")
    @classmethod
    def normalise_ats_keywords(cls, v):
        """Accept both List[str] and List[dict] from LLM output."""
        if not isinstance(v, list):
            return v
        out = []
        for item in v:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict):
                # LLM sometimes returns {'keyword': '...', 'context': '...'}
                out.append(item.get("keyword", item.get("name", str(item))))
            else:
                out.append(str(item))
        return out
    resume_rewrite: str = Field(
        description="Optimized resume content tailored to job posting"
    )
    cover_letter: str = Field(
        description="Personalized cover letter addressing key requirements"
    )
    interview_questions: List[InterviewQuestion] = Field(
        default_factory=list,
        description="Predicted interview questions based on job requirements",
    )


class PenaltyItem(BaseModel):
    """Individual penalty with evidence"""

    type: str = Field(description="Category of penalty")
    points: int = Field(ge=0, description="Penalty points deducted")
    evidence: str = Field(
        description="Exact text snippet from resume showing the issue"
    )
    explanation: str = Field(description="Why this penalizes the score")


class CategoryRating(BaseModel):
    """Detailed rating for a specific category with penalties"""

    score: int = Field(ge=0, le=100, description="Final score after penalties and caps")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in this rating")
    penalties: List[PenaltyItem] = Field(
        default_factory=list, description="List of penalties applied"
    )
    total_penalty: int = Field(default=0, description="Sum of all penalty points")
    computed_score: int = Field(ge=0, le=100, description="Score before caps applied")
    final_score: int = Field(ge=0, le=100, description="Score after caps applied")
    cap_applied: bool = Field(
        default=False, description="Whether a hard cap was enforced"
    )
    top_fixes: List[str] = Field(
        default_factory=list, description="Top 3 fixes for this category"
    )


class DetectedIssues(BaseModel):
    """Issues detected during analysis"""

    truncation_count: int = Field(
        default=0, description="Number of truncated text instances"
    )
    truncation_examples: List[str] = Field(
        default_factory=list, description="Examples of truncated text"
    )
    missing_sections: List[str] = Field(
        default_factory=list,
        description="Missing key sections (experience, education, skills)",
    )
    date_format_issues: List[str] = Field(
        default_factory=list, description="Date format inconsistencies found"
    )
    bullet_issues: List[str] = Field(
        default_factory=list, description="Bullet structure problems"
    )
    dense_blocks: List[str] = Field(
        default_factory=list, description="Dense text blocks without breaks"
    )
    generic_bullets: List[str] = Field(
        default_factory=list, description="Generic bullets without metrics"
    )
    skills_not_demonstrated: List[str] = Field(
        default_factory=list, description="Skills listed but not shown in experience"
    )


class KeywordDetail(BaseModel):
    """Detailed keyword with context"""

    keyword: str = Field(description="The keyword/phrase")
    category: str = Field(
        default="",
        description="Category: Technical, Soft Skill, Industry, Tool, Methodology",
    )
    strength: str = Field(default="", description="How well it's used: Strong, Weak")


class MissingKeywordDetail(BaseModel):
    """Missing keyword with priority"""

    keyword: str = Field(description="The missing keyword")
    priority: str = Field(default="", description="Priority: High, Medium, Emerging")
    frequency: str = Field(
        default="", description="Frequency in job postings (e.g., '85%')"
    )


class ProjectDetail(BaseModel):
    """Individual project evaluation"""

    name: str = Field(description="Project name/title")
    level: str = Field(
        default="beginner", description="beginner, intermediate, or advanced"
    )
    difficulty: int = Field(
        default=1, ge=1, le=10, description="Difficulty score 1-10"
    )
    required_skills: List[str] = Field(
        default_factory=list, description="Skills needed for this project"
    )
    missing_skills: List[str] = Field(
        default_factory=list, description="Required skills not found in resume"
    )
    summary: str = Field(default="", description="Brief evaluation summary")


class ProjectsEvaluation(BaseModel):
    """Projects section evaluation"""

    has_projects: bool = Field(
        default=False, description="Whether resume has a projects section"
    )
    projects: List[ProjectDetail] = Field(
        default_factory=list, description="Individual project evaluations"
    )
    projects_score: int = Field(
        default=0, ge=0, le=100, description="Projects quality score 0-100"
    )
    score_explanation: str = Field(
        default="", description="Why this projects score was given"
    )


class KeywordsAnalysis(BaseModel):
    """Keywords analysis for resume rating"""

    evidence: List[KeywordEvidence] = Field(default_factory=list)
    benchmark_version: str = ""
    present: List[KeywordDetail] = Field(
        default_factory=list, description="Keywords present in resume with details"
    )
    missing: List[MissingKeywordDetail] = Field(
        default_factory=list, description="Important missing keywords with priority"
    )
    keyword_pool: str = Field(
        default="",
        description="The INDUSTRY_KEYWORDS key used for this analysis (e.g. 'data_analyst')",
    )


class SectionScores(BaseModel):
    """Individual section scores for resume rating"""

    contact_info: int = Field(ge=0, le=100, description="Contact information quality")
    summary: int = Field(ge=0, le=100, description="Professional summary quality")
    experience: int = Field(ge=0, le=100, description="Work experience quality")
    education: int = Field(ge=0, le=100, description="Education section quality")
    skills: int = Field(ge=0, le=100, description="Skills section quality")


class StrengthDetail(BaseModel):
    """Detailed strength with evidence"""

    point: str = Field(description="Description of the strength")
    evidence: str = Field(default="", description="Exact text from resume")
    impact: str = Field(default="", description="Why it matters to employers")


class WeaknessDetail(BaseModel):
    """Detailed weakness with severity"""

    point: str = Field(description="Description of the weakness")
    evidence: str = Field(default="", description="Exact text showing the problem")
    severity: str = Field(default="", description="Critical, Major, or Minor")
    impact: str = Field(
        default="", description="Specific negative effect on job search"
    )


class SuggestionDetail(BaseModel):
    """Detailed improvement suggestion"""

    priority: str = Field(default="", description="Critical, High, Medium, Low")
    action: str = Field(description="What to do")
    location: str = Field(default="", description="Where in resume")
    implementation_brief: str = Field(
        default="", description="Brief on what the user could implement"
    )
    expected_impact: str = Field(default="", description="Expected points gain")


class GrammarErrorDetail(BaseModel):
    """Detected grammar/writing issue in resume text."""

    issue_type: str = Field(
        default="", description="Type of issue: spacing, punctuation, capitalization, etc."
    )
    snippet: str = Field(default="", description="Original snippet showing the issue")
    suggestion: str = Field(default="", description="Suggested correction")
    severity: str = Field(default="", description="Critical, Major, or Minor")


class CertificationRecommendation(BaseModel):
    """Certification recommendation with ROI data"""

    name: str = Field(description="Certification name")
    credibility_score: int = Field(ge=1, le=10, description="Credibility score 1-10")
    roi: str = Field(description="Time to see career impact")
    impact: str = Field(description="How this certification helps")


class SkillToDevelop(BaseModel):
    """Skill needed for career pivot"""

    skill: str = Field(description="Skill name")
    priority: str = Field(default="", description="Priority level")
    time_to_learn: str = Field(default="", description="Estimated learning time")
    resources: str = Field(default="", description="Learning resources")


class PivotStep(BaseModel):
    """Step in career pivot plan"""

    step: int = Field(description="Step number")
    action: str = Field(description="Action to take")
    timeline: str = Field(default="", description="Timeline for this step")
    deliverable: str = Field(default="", description="Expected deliverable")


class ProjectIdea(BaseModel):
    """Portfolio project idea for pivot"""

    name: str = Field(description="Project name")
    description: str = Field(description="Project description")
    technologies: List[str] = Field(
        default_factory=list, description="Technologies to use"
    )
    time_estimate: str = Field(default="", description="Estimated time to complete")


class PivotRecommendation(BaseModel):
    """Detailed career pivot recommendation"""

    role: str = Field(description="Target job title")
    skills_match: str = Field(
        default="", description="Percentage of transferable skills"
    )
    growth_potential: str = Field(default="", description="Growth potential level")
    salary_range: str = Field(default="", description="Expected salary range")
    why_pivot: str = Field(default="", description="Why this is a good pivot")
    timeline: str = Field(default="", description="Timeline to complete pivot")
    transferable_skills: List[str] = Field(
        default_factory=list, description="Skills that transfer"
    )
    skills_to_develop: List[dict] = Field(
        default_factory=list, description="Skills to learn"
    )
    pivot_steps: List[dict] = Field(
        default_factory=list, description="Detailed pivot steps"
    )
    project_ideas: List[dict] = Field(
        default_factory=list, description="Portfolio project ideas"
    )
    networking_strategy: str = Field(default="", description="Networking approach")
    common_pitfalls: List[str] = Field(
        default_factory=list, description="Mistakes to avoid"
    )
    success_metrics: str = Field(default="", description="How to know you're ready")


class AIToolImpact(BaseModel):
    """AI tool affecting a specific role"""

    tool: str = Field(description="AI tool name")
    impact: str = Field(description="How this tool affects the role")


class AutomationBreakdown(BaseModel):
    """Breakdown of which tasks AI can automate"""

    highly_automatable_tasks: List[str] = Field(
        default_factory=list, description="Tasks AI can do now"
    )
    partially_automatable_tasks: List[str] = Field(
        default_factory=list, description="Tasks AI assists with"
    )
    human_only_tasks: List[str] = Field(
        default_factory=list, description="Tasks AI cannot do"
    )


class AIImpactAnalysis(BaseModel):
    """Detailed AI impact analysis for a role"""

    ai_job_takeover_risk: str = Field(
        default="", description="Risk level: Very High, High, Medium, Low"
    )
    ai_impact_percentage: str = Field(
        default="", description="Percentage of tasks AI can handle"
    )
    ai_tools_affecting_role: List[dict] = Field(
        default_factory=list, description="AI tools impacting this role"
    )
    ai_resistant_skills: List[str] = Field(
        default_factory=list, description="Skills AI cannot replicate"
    )
    timeline_to_ai_impact: str = Field(
        default="", description="When AI will significantly impact hiring"
    )
    ai_adaptation_strategy: Any = Field(
        default_factory=list, description="Strategy to adapt to AI changes (List of dicts or string)"
    )
    automation_breakdown: dict = Field(
        default_factory=dict, description="Which tasks AI can automate"
    )
    ai_augmented_skills: List[str] = Field(
        default_factory=list, description="Skills needed to work WITH AI"
    )
    obsolete_skills: List[str] = Field(
        default_factory=list, description="Skills becoming obsolete due to AI"
    )
    emerging_skills: List[str] = Field(
        default_factory=list, description="New skills emerging due to AI"
    )


class MarketTrends(BaseModel):
    """Comprehensive market trends analysis"""

    inferred_role: str = Field(
        default="", description="Detected role from resume used for market analysis"
    )
    role_confidence: int = Field(
        default=0, ge=0, le=100, description="Confidence in inferred role (0-100)"
    )
    experience_level: str = Field(
        default="", description="Detected experience level: Intern/Trainee, Junior/Associate, Mid-Level/Specialist, or Senior"
    )
    current_state: dict = Field(
        default_factory=dict, description="Current job market state"
    )
    future_outlook: dict = Field(
        default_factory=dict, description="Future outlook 3-5 years"
    )
    ai_impact: AIImpactAnalysis = Field(
        default_factory=AIImpactAnalysis, description="Detailed AI impact analysis"
    )
    pivot_recommendations: List[dict] = Field(
        default_factory=list, description="Career pivot options"
    )
    certifications: List[dict] = Field(
        default_factory=list, description="Recommended certifications with ROI"
    )
    demand_projection: dict = Field(
        default_factory=dict,
        description="Demand comparison before AI and after AI adoption",
    )
    sources: List[dict] = Field(
        default_factory=list, description="Structured market data sources"
    )
    data_freshness: str = Field(
        default="", description="Timestamp or freshness metadata for market data"
    )


class ResumeRatingResult(BaseModel):
    """Complete resume rating analysis result"""

    overall_score: int = Field(
        ge=0, le=100, description="Overall resume rating score (0-100)"
    )
    confidence: float = Field(
        ge=0.0, le=1.0, default=1.0, description="Confidence in the rating (0-1)"
    )
    grade: str = Field(default="", description="Letter grade: A+, A, A-, B+, B, etc.")
    verdict: str = Field(
        default="", description="Overall verdict: Market Ready, Needs Work, Unusable"
    )
    ats_score: int = Field(ge=0, le=100, description="ATS compatibility score (0-100)")
    content_score: int = Field(
        ge=0, le=100, description="Content quality score (0-100)"
    )
    skills_score: int = Field(
        ge=0, le=100, description="Skills presentation score (0-100)"
    )
    strengths: List[StrengthDetail] = Field(
        default_factory=list, description="Detailed strengths with evidence"
    )
    weaknesses: List[WeaknessDetail] = Field(
        default_factory=list, description="Detailed weaknesses with severity"
    )
    suggestions: List[SuggestionDetail] = Field(
        default_factory=list, description="Detailed improvement suggestions"
    )
    grammar_errors: List[GrammarErrorDetail] = Field(
        default_factory=list, description="Detected grammar and writing errors"
    )
    market_trends: MarketTrends = Field(
        default_factory=MarketTrends,
        description="Comprehensive market trends and career outlook",
    )
    keywords_analysis: KeywordsAnalysis = Field(
        description="Analysis of keywords present and missing"
    )
    section_scores: Optional[SectionScores] = Field(
        default=None, description="[DEPRECATED] Scores for individual resume sections"
    )
    # Detailed penalty-based analysis (new fields)
    ats_penalties: Optional[List[PenaltyItem]] = Field(
        default=None, description="Detailed penalties for ATS category"
    )
    content_penalties: Optional[List[PenaltyItem]] = Field(
        default=None, description="Detailed penalties for Content category"
    )
    skills_penalties: Optional[List[PenaltyItem]] = Field(
        default=None, description="Detailed penalties for Skills category"
    )
    projects_evaluation: Optional[ProjectsEvaluation] = Field(
        default=None,
        description="Projects section evaluation with per-project analysis",
    )
    detected_issues: Optional[DetectedIssues] = Field(
        default=None, description="All detected issues with evidence"
    )
    why_not_higher: Optional[str] = Field(
        default=None, description="Explanation of why score isn't higher"
    )
    growth_recommendations: Optional[Dict[str, Any]] = Field(
        default=None, description="AI tools, project ideas, and productivity tips for the role"
    )
    # Industry-aware content scoring fields (from GPT-4o rubric)
    interview_readiness: Optional[str] = Field(
        default=None,
        description="Interview readiness level: not_ready, needs_work, almost_there, ready, standout",
    )
    interview_readiness_reason: Optional[str] = Field(
        default=None, description="1-sentence explanation of interview readiness verdict"
    )
    content_criteria: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Detailed criteria breakdown from LLM content scoring (7 criteria)",
    )
    content_overall_feedback: Optional[str] = Field(
        default=None, description="Executive summary from content quality evaluation"
    )
    content_top_priorities: Optional[List[str]] = Field(
        default=None, description="Top 3 improvement priorities"
    )
    evaluation_context: Optional[Dict[str, str]] = Field(
        default=None,
        description="Role, industry, experience the resume was evaluated against",
    )


class AnalyzeRequest(BaseModel):
    """Request model for job analysis endpoint"""

    job_url: str = Field(description="URL of the job posting to analyze")

    @field_validator("job_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format"""
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class AnalyzeResponse(BaseModel):
    """Response model for successful analysis"""

    success: bool = Field(default=True, description="Indicates successful processing")
    job_title: Optional[str] = Field(
        default=None, description="Extracted job title from posting"
    )
    company: Optional[str] = Field(
        default=None, description="Company name if extracted"
    )
    result: MatchResult = Field(
        description="Complete match analysis and recommendations"
    )
    pdf_downloads: Optional[dict] = Field(
        default=None, description="URLs for downloading generated PDFs"
    )
    keyword_categories: Optional[List[Any]] = Field(
        default=None, description="Categorized missing keywords for skill selection popup"
    )


class ResumeRatingResponse(BaseModel):
    resume_fingerprint: str = ""
    """Response model for successful resume rating"""

    success: bool = Field(default=True, description="Indicates successful processing")
    result: ResumeRatingResult = Field(description="Complete resume rating analysis")
    saved_resume_id: Optional[str] = Field(
        default=None, description="ID of saved resume if user is authenticated"
    )


class ResumeEnhancementResult(BaseModel):
    """Complete resume enhancement result"""

    original_resume: str = ""
    edits: List[ResumeEdit] = Field(default_factory=list)
    review_notice: str = ""
    enhanced_resume: str = Field(description="The enhanced resume content")
    improvements: List[Any] = Field(
        default_factory=list,
        description="List of content improvements made (can be string or dict with details)",
    )
    ats_keywords_added: List[Any] = Field(
        default_factory=list,
        description="ATS keywords that were added (can be string or dict with details)",
    )
    verified_keywords_added: List[str] = Field(
        default_factory=list,
        description="Keywords verified to actually appear in the enhanced resume text",
    )
    grammar_fixes: List[Any] = Field(
        default_factory=list,
        description="Grammar and spelling fixes applied (can be string or dict with details)",
    )
    action_verbs: List[Any] = Field(
        default_factory=list,
        description="Action verbs that were enhanced (can be string or dict with details)",
    )
    overall_score: Optional[int] = Field(
        default=0, ge=0, le=100, description="Overall enhancement quality score"
    )
    before_score: Optional[int] = Field(
        default=None, ge=0, le=100, description="Estimated score before enhancement"
    )
    after_score: Optional[int] = Field(
        default=None, ge=0, le=100, description="Estimated score after enhancement"
    )
    enhancement_summary: Optional[Dict[str, Any]] = Field(
        default=None, description="Summary of all improvements"
    )
    top_3_changes: Optional[List[str]] = Field(
        default_factory=list, description="Top 3 most impactful changes"
    )


class ResumeEnhancementResponse(BaseModel):
    """Response model for successful resume enhancement"""

    success: bool = Field(default=True, description="Indicates successful processing")
    result: ResumeEnhancementResult = Field(
        description="Complete resume enhancement results"
    )
    saved_resume_id: Optional[str] = Field(
        default=None, description="ID of saved resume if user is authenticated"
    )
    detected_role: Optional[str] = Field(
        default=None, description="Job role detected from the resume"
    )
    keywords_targeted: Optional[List[str]] = Field(
        default=None, description="Missing keywords that were targeted for injection"
    )


class ErrorResponse(BaseModel):
    """Response model for errors"""

    success: bool = Field(default=False, description="Indicates failed processing")
    error: str = Field(description="Error message")
    details: Optional[str] = Field(default=None, description="Additional error details")


# ================== Edit Resume Schemas ==================


class ResumeSection(BaseModel):
    """A single section of a parsed resume"""

    section_type: str = Field(
        description="Type: personal_info, summary, education, experience, projects, skills, publications, certifications"
    )
    content: str = Field(description="Raw content of the section")
    parsed_data: Optional[dict] = Field(
        default=None, description="Structured data if applicable"
    )


class ParsedResume(BaseModel):
    """Complete parsed resume with structured sections"""

    sections: List[ResumeSection] = Field(default_factory=list)
    raw_text: str = Field(description="Original raw text")
    detected_format: Optional[str] = Field(
        default=None, description="Detected original format"
    )


class ParseResumeResponse(BaseModel):
    """Response for resume parsing endpoint"""

    success: bool = True
    parsed_resume: ParsedResume


class TemplateInfo(BaseModel):
    """Information about a resume template"""

    id: str = Field(description="Template identifier: harvard, mit, stanford, altacv")
    name: str = Field(description="Display name")
    description: str = Field(description="Template description")
    preview_url: Optional[str] = Field(default=None, description="Preview image URL")


class ConvertTemplateRequest(BaseModel):
    """Request for template conversion - form data handled separately"""

    template_id: str = Field(
        description="Target template: harvard, mit, stanford, altacv"
    )
    save_to_account: bool = Field(
        default=False, description="Whether to save to user's account"
    )
    resume_name: Optional[str] = Field(
        default=None, description="Name for saved resume"
    )


class ConvertedResume(BaseModel):
    """Result of template conversion"""

    formatted_content: str = Field(description="Resume content formatted for template")
    template_id: str = Field(description="Template used")
    sections: List[ResumeSection] = Field(default_factory=list)
    preview_html: Optional[str] = Field(
        default=None, description="HTML preview if available"
    )


class ConvertTemplateResponse(BaseModel):
    """Response for template conversion"""

    success: bool = True
    result: ConvertedResume
    saved_resume_id: Optional[str] = Field(
        default=None, description="ID if saved to account"
    )


class LayoutAnalysis(BaseModel):
    """Analyzed layout from custom template"""

    section_order: List[str] = Field(
        default_factory=list, description="Order of sections detected"
    )
    typography: dict = Field(default_factory=dict, description="Font styles detected")
    spacing: dict = Field(default_factory=dict, description="Spacing patterns")
    alignment: str = Field(default="left", description="Primary text alignment")
    columns: int = Field(default=1, description="Number of columns detected")
    style_notes: List[str] = Field(
        default_factory=list, description="Additional style observations"
    )


class MimicTemplateResponse(BaseModel):
    """Response for custom template mimicry"""

    success: bool = True
    layout_analysis: LayoutAnalysis
    result: ConvertedResume
    saved_resume_id: Optional[str] = Field(default=None)


class ExportFormat(str, enum.Enum):
    PDF = "pdf"
    DOCX = "docx"
    JPG = "jpg"
    PNG = "png"
    LATEX = "latex"


class ExportResumeRequest(BaseModel):
    """Request for resume export"""

    format: ExportFormat = Field(description="Export format")
    content: str = Field(description="Resume content to export")
    template_id: Optional[str] = Field(
        default=None, description="Template style to use"
    )


class ExportResumeResponse(BaseModel):
    """Response for resume export"""

    success: bool = True
    download_url: Optional[str] = Field(
        default=None, description="URL to download file"
    )
    file_bytes: Optional[bytes] = Field(
        default=None, description="File content as bytes"
    )
    filename: str = Field(description="Suggested filename")


class SavedResumeInfo(BaseModel):
    """Information about a saved resume for dashboard display"""

    id: str
    name: str
    template_id: Optional[str] = None
    created_at: str
    updated_at: str
    formats_available: List[str] = Field(default_factory=list)


class UserResumesResponse(BaseModel):
    """Response listing user's saved resumes"""

    success: bool = True
    resumes: List[SavedResumeInfo] = Field(default_factory=list)
    total_count: int = 0


# ================== High-Fidelity Style Guide Schema ==================


class TypographyStyle(BaseModel):
    """Precise typography specifications"""

    font_family: str = Field(default="Arial", description="Primary font family name")
    fallback_fonts: List[str] = Field(default_factory=lambda: ["sans-serif"])
    name_size_pt: float = Field(default=24, description="Name font size in points")
    name_weight: str = Field(default="bold", description="Name font weight")
    name_case: str = Field(default="normal", description="uppercase/normal/capitalize")
    heading_size_pt: float = Field(
        default=12, description="Section heading size in points"
    )
    heading_weight: str = Field(default="bold")
    heading_case: str = Field(default="uppercase")
    heading_letter_spacing: str = Field(
        default="normal", description="normal/0.5px/1px/2px"
    )
    subheading_size_pt: float = Field(default=11, description="Company/role title size")
    subheading_weight: str = Field(default="bold")
    body_size_pt: float = Field(default=10, description="Body text size in points")
    body_weight: str = Field(default="normal")
    body_line_height: float = Field(default=1.4, description="Line height multiplier")
    date_size_pt: float = Field(default=10)
    date_style: str = Field(default="normal", description="italic/normal")


class LayoutMeasurements(BaseModel):
    """Precise layout measurements in points/inches"""

    page_width_in: float = Field(default=8.5, description="Page width in inches")
    page_height_in: float = Field(default=11, description="Page height in inches")
    margin_top_in: float = Field(default=0.5)
    margin_bottom_in: float = Field(default=0.5)
    margin_left_in: float = Field(default=0.5)
    margin_right_in: float = Field(default=0.5)
    columns: int = Field(default=1, description="Number of columns (1 or 2)")
    gutter_width_in: float = Field(default=0.25, description="Gap between columns")
    left_column_width_pct: float = Field(default=30, description="Left column width %")
    section_spacing_pt: float = Field(default=12, description="Space between sections")
    paragraph_spacing_pt: float = Field(
        default=6, description="Space between paragraphs"
    )
    bullet_indent_in: float = Field(default=0.25)
    bullet_style: str = Field(
        default="disc", description="disc/circle/square/dash/arrow/none"
    )


class ColorPalette(BaseModel):
    """Color definitions in hex"""

    primary_text: str = Field(default="#000000", description="Main body text color")
    secondary_text: str = Field(default="#666666", description="Muted/date text color")
    heading_text: str = Field(default="#000000", description="Section heading color")
    name_text: str = Field(default="#000000", description="Name color")
    accent: str = Field(default="#0066CC", description="Links/highlights color")
    divider: str = Field(default="#CCCCCC", description="Divider line color")
    background: str = Field(default="#FFFFFF", description="Page background")
    sidebar_bg: str = Field(
        default="#F5F5F5", description="Sidebar background if 2-col"
    )


class DividerStyle(BaseModel):
    """Section divider styling"""

    type: str = Field(default="line", description="line/double/dotted/none")
    thickness_pt: float = Field(default=1)
    color: str = Field(default="#CCCCCC")
    width_pct: float = Field(default=100, description="Width as percentage")
    spacing_above_pt: float = Field(default=6)
    spacing_below_pt: float = Field(default=6)


class ComponentStructure(BaseModel):
    """Structure patterns for resume components"""

    header_alignment: str = Field(default="left", description="left/center/right")
    contact_layout: str = Field(
        default="inline", description="inline/stacked/two-column"
    )
    contact_separator: str = Field(
        default="|", description="Separator between contact items"
    )
    experience_date_position: str = Field(
        default="right", description="right/left/inline"
    )
    experience_company_first: bool = Field(
        default=True, description="Company before role title"
    )
    skills_layout: str = Field(default="inline", description="inline/columns/bullets")
    skills_separator: str = Field(default=", ")


class StyleGuide(BaseModel):
    """Complete high-fidelity style guide for template replication"""

    typography: TypographyStyle = Field(default_factory=TypographyStyle)
    layout: LayoutMeasurements = Field(default_factory=LayoutMeasurements)
    colors: ColorPalette = Field(default_factory=ColorPalette)
    dividers: DividerStyle = Field(default_factory=DividerStyle)
    components: ComponentStructure = Field(default_factory=ComponentStructure)
    section_order: List[str] = Field(
        default_factory=lambda: [
            "personal_info",
            "summary",
            "experience",
            "education",
            "skills",
        ]
    )
    quality_notes: List[str] = Field(
        default_factory=list, description="Verified style matches"
    )
    approximations: List[str] = Field(
        default_factory=list, description="Unavoidable approximations made"
    )


class HighFidelityMimicResponse(BaseModel):
    """Response for high-fidelity template mimicry"""

    success: bool = True
    style_guide: StyleGuide
    result: ConvertedResume
    saved_resume_id: Optional[str] = None


# ── Tailor With Keywords schemas ──────────────────────────────────────────────


class KeywordCategory(BaseModel):
    """A category of keywords for the selection UI."""
    category: str = Field(description="Category name (e.g., 'technical_skills')")
    display_name: str = Field(description="Human-readable category name")
    keywords: List[str] = Field(description="Keywords in this category")


class AnalyzePhase1Response(BaseModel):
    """
    Extended analysis response that includes categorized missing keywords
    for the skill selection popup.
    """
    success: bool = Field(default=True)
    job_title: Optional[str] = None
    company: Optional[str] = None
    match_score: int = Field(ge=0, le=100)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    gap_analysis: GapAnalysis = Field(description="Gap analysis recommendations")
    ats_keywords: List[str] = Field(default_factory=list)
    interview_questions: List[Any] = Field(default_factory=list)
    keyword_categories: List[KeywordCategory] = Field(
        default_factory=list,
        description="Categorized missing keywords for the selection UI"
    )
    saved_resume_id: Optional[str] = None


class TailorWithKeywordsRequest(BaseModel):
    """Request body for Phase 2 keyword injection."""
    job_description: str = Field(description="Full job description text")
    selected_keywords: List[str] = Field(
        description="Keywords the user selected to inject",
        min_length=1,
    )
    enhancement_mode: str = Field(
        default="keywords_grammar",
        description="'keywords_grammar' for minimal changes or 'full' for full enhancement",
        pattern="^(keywords_grammar|full)$",
    )
    matched_skills: List[str] = Field(
        default_factory=list,
        description="Skills from Phase 1 that already match"
    )
    match_score: int = Field(
        default=0, ge=0, le=100,
        description="Match score from Phase 1"
    )


class KeywordAddedDetail(BaseModel):
    """Detail about a keyword that was added."""
    keyword: str = Field(description="The keyword added")
    location: str = Field(description="Where it was placed")
    context: str = Field(default="", description="Why/how it was placed there")


class ProjectEnhancement(BaseModel):
    """Detail about how a project was enhanced."""
    project_name: str = Field(description="Name of the project")
    keywords_added: List[str] = Field(default_factory=list)
    original_snippet: str = Field(default="", description="Original relevant text")
    enhanced_snippet: str = Field(default="", description="Enhanced text with keywords")


class TailorWithKeywordsResult(BaseModel):
    """Result of Phase 2 keyword injection."""
    original_resume: str = ""
    notice: str = ""
    edits: List[ResumeEdit] = Field(default_factory=list)
    requirements: List[KeywordEvidence] = Field(default_factory=list)
    tailored_resume: str = Field(description="Resume with the proposed edits applied")
    keywords_added: List[KeywordAddedDetail] = Field(default_factory=list)
    keywords_skipped: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Keywords that were skipped with reasons"
    )
    project_enhancements: List[ProjectEnhancement] = Field(default_factory=list)
    estimated_new_match_score: int = Field(
        default=0, ge=0, le=100,
        description="Estimated match score after keyword injection"
    )
    improvements_summary: str = Field(
        default="", description="Human-readable summary of changes"
    )
    cover_letter: str = Field(default="", description="Cover letter if generated")


class TailorWithKeywordsResponse(BaseModel):
    """Response for Phase 2 keyword injection."""
    success: bool = Field(default=True)
    result: TailorWithKeywordsResult
    saved_resume_id: Optional[str] = None


class AutoSelectKeywordsRequest(BaseModel):
    """Request for AI auto-selection of keywords."""
    resume_text: str = Field(description="Full resume text")
    missing_keywords: List[str] = Field(description="Keywords to evaluate")


class AutoSelectKeywordsResponse(BaseModel):
    """Response from AI auto-selection."""
    selected_keywords: List[str] = Field(
        description="Keywords AI believes user possesses"
    )
    reasoning: Dict[str, str] = Field(
        default_factory=dict,
        description="Keyword → reason why AI thinks user has it"
    )

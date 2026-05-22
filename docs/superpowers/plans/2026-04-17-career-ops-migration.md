# Career-Ops Feature Migration — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Adopt career-ops' best features (7-block evaluation, ATS PDF generation, STAR+R story bank, portal scanner, pattern analysis, negotiation/outreach) into resumex's React + FastAPI web SaaS architecture.

**Architecture:** FastAPI backend with SQLAlchemy ORM (SQLite dev / PostgreSQL prod), React 18 SPA frontend with Zustand state, Tailwind CSS styling. New services follow existing patterns: async service classes using `OpenAIClient` for LLM calls, `get_db()` dependency for database, Pydantic schemas for validation, Alembic for migrations.

**Tech Stack:** Python 3.10+ / FastAPI / SQLAlchemy 2.0 / Alembic / OpenAI / Playwright / React 18 / Vite / Zustand / Tailwind CSS / Recharts

**Spec:** `docs/superpowers/specs/2026-04-17-career-ops-migration-design.md`

---

## File Structure

### Backend — New Files

```
backend/app/
├── db/
│   └── models.py                           # MODIFY: Add 8 new models + enums
├── routes/
│   ├── evaluation.py                       # CREATE: /api/evaluate endpoints
│   ├── pipeline.py                         # CREATE: /api/pipeline endpoints
│   ├── scanner.py                          # CREATE: /api/scanner endpoints
│   ├── interview_prep.py                   # CREATE: /api/interview-prep endpoints
│   ├── follow_ups.py                       # CREATE: /api/follow-ups endpoints
│   ├── patterns.py                         # CREATE: /api/patterns endpoints
│   ├── negotiation.py                      # CREATE: /api/negotiation endpoints
│   └── outreach.py                         # CREATE: /api/outreach endpoints
├── services/
│   ├── evaluation_service.py               # CREATE: 7-block evaluation orchestrator
│   ├── archetype_service.py                # CREATE: Role archetype detection
│   ├── evaluation_prompts.py               # CREATE: LLM prompts for evaluation blocks
│   ├── portal_scanner/
│   │   ├── __init__.py                     # CREATE
│   │   ├── scanner.py                      # CREATE: Main scan orchestrator
│   │   ├── adapters/
│   │   │   ├── __init__.py                 # CREATE
│   │   │   ├── base.py                     # CREATE: Abstract adapter
│   │   │   ├── greenhouse.py               # CREATE: Greenhouse API
│   │   │   ├── ashby.py                    # CREATE: Ashby API
│   │   │   └── lever.py                    # CREATE: Lever API
│   │   ├── dedup.py                        # CREATE: URL deduplication
│   │   └── title_filter.py                 # CREATE: Title keyword filtering
│   ├── ats_pdf_generator.py                # CREATE: Playwright PDF pipeline
│   ├── keyword_distributor.py              # CREATE: JD keyword extraction + placement
│   ├── archetype_framer.py                 # CREATE: Archetype-aware content adjustment
│   ├── ats_normalizer.py                   # CREATE: Unicode + ATS compliance
│   ├── interview_prep_service.py           # CREATE: Story bank + company intel
│   ├── pattern_analyzer.py                 # CREATE: Application pattern analysis
│   ├── negotiation_service.py              # CREATE: Salary negotiation
│   ├── outreach_service.py                 # CREATE: LinkedIn outreach drafting
│   └── health_checker.py                   # CREATE: Data integrity validation
├── schemas/
│   ├── evaluation.py                       # CREATE: Evaluation request/response schemas
│   ├── pipeline.py                         # CREATE: Pipeline schemas
│   ├── scanner.py                          # CREATE: Scanner schemas
│   ├── interview_prep.py                   # CREATE: Interview prep schemas
│   └── patterns.py                         # CREATE: Pattern analysis schemas
├── static/
│   └── fonts/                              # CREATE: Self-hosted WOFF2 fonts
│       ├── space-grotesk-latin.woff2
│       ├── space-grotesk-latin-ext.woff2
│       ├── dm-sans-latin.woff2
│       └── dm-sans-latin-ext.woff2
├── main.py                                 # MODIFY: Register new routers
└── config.py                               # MODIFY: Add new settings (if needed)
```

### Backend — New Tests

```
backend/tests/
├── test_evaluation_service.py              # CREATE
├── test_archetype_service.py               # CREATE
├── test_portal_scanner.py                  # CREATE
├── test_pattern_analyzer.py                # CREATE
├── test_interview_prep.py                  # CREATE
├── test_ats_pdf_generator.py               # CREATE
├── test_health_checker.py                  # CREATE
└── conftest.py                             # MODIFY: Add fixtures for new models
```

### Frontend — New Files

```
frontend/src/
├── api/
│   ├── evaluation.js                       # CREATE
│   ├── pipeline.js                         # CREATE
│   ├── scanner.js                          # CREATE
│   ├── interviewPrep.js                    # CREATE
│   ├── followUps.js                        # CREATE
│   └── patterns.js                         # CREATE
├── pages/
│   ├── EvaluationDetailPage.jsx            # CREATE
│   ├── PipelinePage.jsx                    # CREATE
│   ├── StoryBankPage.jsx                   # CREATE
│   ├── InterviewPrepPage.jsx               # CREATE
│   ├── InsightsPage.jsx                    # CREATE
│   └── ScannerSettingsPage.jsx             # CREATE
├── components/
│   ├── evaluation/
│   │   ├── EvaluationCard.jsx              # CREATE
│   │   ├── BlockSection.jsx                # CREATE
│   │   └── LegitimacyBadge.jsx            # CREATE
│   ├── pipeline/
│   │   ├── PipelineList.jsx                # CREATE
│   │   └── PipelineActions.jsx             # CREATE
│   ├── stories/
│   │   ├── StoryCard.jsx                   # CREATE
│   │   └── StoryEditor.jsx                 # CREATE
│   ├── insights/
│   │   ├── ArchetypeChart.jsx              # CREATE
│   │   └── RecommendationCards.jsx         # CREATE
│   └── dashboard/
│       └── FollowUpWidget.jsx              # CREATE
├── store/
│   └── useAppStore.js                      # MODIFY: Add new state slices
└── App.jsx                                 # MODIFY: Add new routes
```

### CI/CD — New Files

```
.github/workflows/
├── codeql.yml                              # CREATE
├── dependency-review.yml                   # CREATE
└── labeler.yml                             # CREATE
```

### Docs

```
DATA_CONTRACT.md                            # CREATE
```

---

## Phase 1: Foundation

### Task 1: Add New Database Models & Enums

**Files:**
- Modify: `backend/app/db/models.py`
- Create: `backend/tests/conftest.py` (add fixtures)

**Context:** Existing models use `String(36)` for IDs, `Mapped[type]` annotations, `mapped_column()`, and `relationship()`. Association tables use `Table()`. Enums use `str, enum.Enum`. The database supports both SQLite and PostgreSQL via `backend/app/db/database.py`.

- [ ] **Step 1: Add new enums to models.py**

Add after the existing `ActivityType` enum (around line 50 of `backend/app/db/models.py`):

```python
class EvaluationArchetype(str, enum.Enum):
    PLATFORM_INFRA = "PLATFORM_INFRA"
    AGENTIC_ML = "AGENTIC_ML"
    PRODUCT_MANAGEMENT = "PRODUCT_MANAGEMENT"
    SOLUTIONS_ARCHITECT = "SOLUTIONS_ARCHITECT"
    FIELD_DEVELOPER_ENGINEER = "FIELD_DEVELOPER_ENGINEER"
    TRANSFORMATION = "TRANSFORMATION"

class PipelineStatus(str, enum.Enum):
    PENDING = "PENDING"
    EVALUATING = "EVALUATING"
    EVALUATED = "EVALUATED"
    SKIPPED = "SKIPPED"

class LegitimacyTier(str, enum.Enum):
    HIGH_CONFIDENCE = "HIGH_CONFIDENCE"
    PROCEED_WITH_CAUTION = "PROCEED_WITH_CAUTION"
    SUSPICIOUS = "SUSPICIOUS"

class FollowUpType(str, enum.Enum):
    POST_APPLY = "POST_APPLY"
    POST_INTERVIEW = "POST_INTERVIEW"
    POST_OFFER = "POST_OFFER"
    CUSTOM = "CUSTOM"

class ATSType(str, enum.Enum):
    GREENHOUSE = "GREENHOUSE"
    ASHBY = "ASHBY"
    LEVER = "LEVER"
    BAMBOOHR = "BAMBOOHR"
    WORKDAY = "WORKDAY"
    UNKNOWN = "UNKNOWN"
```

- [ ] **Step 2: Update ApplicationStatus enum**

Add new statuses to the existing `ApplicationStatus` enum:

```python
class ApplicationStatus(str, enum.Enum):
    DISCOVERED = "DISCOVERED"
    EVALUATED = "EVALUATED"
    APPLIED = "APPLIED"
    SCREENING = "SCREENING"
    RESPONDED = "RESPONDED"
    INTERVIEW = "INTERVIEW"
    OFFER = "OFFER"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    DISCARDED = "DISCARDED"
    SKIPPED = "SKIPPED"
```

- [ ] **Step 3: Add JobEvaluation model**

Add after the existing `JobApplication` model:

```python
class JobEvaluation(Base):
    __tablename__ = "job_evaluations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_application_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("job_applications.id", ondelete="SET NULL"), nullable=True)
    job_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    job_title: Mapped[str] = mapped_column(String(500))
    company: Mapped[str] = mapped_column(String(500))
    jd_text: Mapped[str] = mapped_column(Text)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    ats_score: Mapped[int] = mapped_column(Integer, default=0)
    archetype: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    block_a: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_b: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_c: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_d: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_e: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_f: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_g: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="evaluations")
    job_application: Mapped[Optional["JobApplication"]] = relationship("JobApplication", backref="evaluation")
    stories: Mapped[List["UserStory"]] = relationship("UserStory", back_populates="source_evaluation", cascade="all, delete-orphan")
```

- [ ] **Step 4: Add UserStory model**

```python
class UserStory(Base):
    __tablename__ = "user_stories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    source_evaluation_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("job_evaluations.id", ondelete="SET NULL"), nullable=True)
    situation: Mapped[str] = mapped_column(Text)
    task: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(Text)
    reflection: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)

    user: Mapped["User"] = relationship("User", backref="stories")
    source_evaluation: Mapped[Optional["JobEvaluation"]] = relationship("JobEvaluation", back_populates="stories")
```

- [ ] **Step 5: Add CompanyIntel model**

```python
class CompanyIntel(Base):
    __tablename__ = "company_intel"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_name: Mapped[str] = mapped_column(String(500), index=True)
    process_overview: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    common_questions: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    culture_signals: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    known_quirks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sources: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=func.now())
```

- [ ] **Step 6: Add PipelineItem model**

```python
class PipelineItem(Base):
    __tablename__ = "pipeline_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    jd_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    role_title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="manual")
    status: Mapped[str] = mapped_column(Enum(PipelineStatus), default=PipelineStatus.PENDING)
    evaluation_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("job_evaluations.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="pipeline_items")
    evaluation: Mapped[Optional["JobEvaluation"]] = relationship("JobEvaluation", backref="pipeline_item")
```

- [ ] **Step 7: Add FollowUp model**

```python
class FollowUp(Base):
    __tablename__ = "follow_ups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_application_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_applications.id", ondelete="CASCADE"))
    follow_up_type: Mapped[str] = mapped_column(Enum(FollowUpType), default=FollowUpType.POST_APPLY)
    due_date: Mapped[date] = mapped_column(Date)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="follow_ups")
    job_application: Mapped["JobApplication"] = relationship("JobApplication", backref="follow_ups")
```

- [ ] **Step 8: Add TrackedCompany model**

```python
class TrackedCompany(Base):
    __tablename__ = "tracked_companies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(500), unique=True)
    careers_url: Mapped[str] = mapped_column(String(2048))
    ats_type: Mapped[str] = mapped_column(Enum(ATSType), default=ATSType.UNKNOWN)
    api_endpoint: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
```

- [ ] **Step 9: Add UserCompanyWatch and ScanHistory models**

```python
user_company_watches = Table(
    "user_company_watches",
    Base.metadata,
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("company_id", String(36), ForeignKey("tracked_companies.id", ondelete="CASCADE"), primary_key=True),
    Column("created_at", DateTime, default=func.now()),
)

class ScanHistory(Base):
    __tablename__ = "scan_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("tracked_companies.id", ondelete="CASCADE"))
    url_hash: Mapped[str] = mapped_column(String(64), index=True)
    job_title: Mapped[str] = mapped_column(String(500))
    scanned_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="scan_history")
    company: Mapped["TrackedCompany"] = relationship("TrackedCompany", backref="scan_history")
```

- [ ] **Step 10: Add preferred_archetypes and title filters to UserSettings**

Find the existing `UserSettings` model and add these fields:

```python
# Add to UserSettings class
preferred_archetypes: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
title_filter_positive: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
title_filter_negative: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
```

- [ ] **Step 11: Add watched_companies relationship to User**

Add to the `User` model's relationships:

```python
watched_companies: Mapped[List["TrackedCompany"]] = relationship(
    "TrackedCompany", secondary=user_company_watches, backref="watchers"
)
```

- [ ] **Step 12: Run model validation**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.db.models import *; print('All models imported OK')"`
Expected: `All models imported OK`

- [ ] **Step 13: Generate Alembic migration**

Run: `cd /Users/suhaylahmed/Desktop/resumex/backend && alembic revision --autogenerate -m "add career-ops migration models"`
Expected: New migration file created in `backend/migrations/versions/`

- [ ] **Step 14: Apply migration**

Run: `cd /Users/suhaylahmed/Desktop/resumex/backend && alembic upgrade head`
Expected: Migration applied successfully

- [ ] **Step 15: Commit**

```bash
cd /Users/suhaylahmed/Desktop/resumex
git add backend/app/db/models.py backend/migrations/
git commit -m "feat: add database models for career-ops migration

Add 8 new models: JobEvaluation, UserStory, CompanyIntel,
PipelineItem, FollowUp, TrackedCompany, ScanHistory,
user_company_watches. Add new enums: EvaluationArchetype,
PipelineStatus, LegitimacyTier, FollowUpType, ATSType.
Extend ApplicationStatus and UserSettings.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 2: Create Pydantic Schemas for Evaluation

**Files:**
- Create: `backend/app/schemas/evaluation.py`

- [ ] **Step 1: Create evaluation schemas**

```python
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
    salary_range: Optional[str] = None
    market_median: Optional[str] = None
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
```

- [ ] **Step 2: Validate schema imports**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.schemas.evaluation import *; print('Schemas OK')"`
Expected: `Schemas OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/evaluation.py
git commit -m "feat: add Pydantic schemas for 7-block evaluation system

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 3: Create Archetype Service

**Files:**
- Create: `backend/app/services/archetype_service.py`
- Create: `backend/tests/test_archetype_service.py`

- [ ] **Step 1: Write test for archetype detection**

```python
"""Tests for archetype_service.py"""

import pytest
from backend.app.services.archetype_service import ArchetypeService


class TestArchetypeService:
    def setup_method(self):
        self.service = ArchetypeService()

    def test_detect_platform_infra(self):
        jd = "Senior Platform Engineer - Build and maintain Kubernetes clusters, CI/CD pipelines, and infrastructure automation. Experience with Terraform, Docker, and cloud platforms required."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "PLATFORM_INFRA"

    def test_detect_agentic_ml(self):
        jd = "ML Engineer - Design and implement LLM-powered agents, fine-tune models, build RAG pipelines. Experience with PyTorch, transformers, and vector databases."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "AGENTIC_ML"

    def test_detect_product_management(self):
        jd = "Senior Product Manager - Own product roadmap, define KPIs, work with engineering on feature prioritization. Experience with A/B testing and user research."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "PRODUCT_MANAGEMENT"

    def test_detect_solutions_architect(self):
        jd = "Solutions Architect - Pre-sales technical consulting, system integration design, customer-facing architecture reviews. AWS/Azure certification preferred."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "SOLUTIONS_ARCHITECT"

    def test_detect_field_developer_engineer(self):
        jd = "Developer Advocate - Build sample apps, write technical docs, present at conferences. Enable developers to adopt our API platform."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "FIELD_DEVELOPER_ENGINEER"

    def test_detect_transformation(self):
        jd = "VP of Engineering Transformation - Modernize legacy systems, scale engineering organization from 20 to 100, implement agile practices across teams."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "TRANSFORMATION"

    def test_get_archetype_config(self):
        config = self.service.get_archetype_config("PLATFORM_INFRA")
        assert "resume_emphasis" in config
        assert "interview_focus" in config
        assert "scoring_weights" in config

    def test_unknown_jd_defaults_to_platform(self):
        jd = "We need someone to do stuff with computers."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result in [
            "PLATFORM_INFRA", "AGENTIC_ML", "PRODUCT_MANAGEMENT",
            "SOLUTIONS_ARCHITECT", "FIELD_DEVELOPER_ENGINEER", "TRANSFORMATION"
        ]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_archetype_service.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'backend.app.services.archetype_service'`

- [ ] **Step 3: Implement archetype service**

```python
"""
Role archetype detection and configuration.
Classifies jobs into 6 archetypes that influence evaluation, resume framing,
and interview prep strategy.
"""

import re
from typing import Dict, Any, List


ARCHETYPE_KEYWORDS: Dict[str, List[str]] = {
    "PLATFORM_INFRA": [
        "platform", "infrastructure", "devops", "sre", "site reliability",
        "kubernetes", "k8s", "docker", "terraform", "ansible", "ci/cd",
        "pipeline", "cloud", "aws", "gcp", "azure", "monitoring",
        "observability", "uptime", "scalability", "reliability",
        "microservices", "deployment", "linux", "networking",
    ],
    "AGENTIC_ML": [
        "machine learning", "ml engineer", "ai engineer", "llm", "large language",
        "deep learning", "neural", "nlp", "computer vision", "pytorch",
        "tensorflow", "transformers", "fine-tune", "rag", "retrieval",
        "vector database", "embeddings", "agents", "agentic", "model training",
        "inference", "mlops", "data science", "research scientist",
    ],
    "PRODUCT_MANAGEMENT": [
        "product manager", "product management", "roadmap", "kpi", "okr",
        "user research", "a/b test", "prioritization", "stakeholder",
        "product strategy", "feature", "backlog", "sprint", "agile",
        "user story", "customer feedback", "metrics", "growth", "retention",
    ],
    "SOLUTIONS_ARCHITECT": [
        "solutions architect", "pre-sales", "technical consulting",
        "system integration", "customer-facing", "architecture review",
        "enterprise", "client engagement", "proof of concept", "poc",
        "rfp", "rfi", "technical account", "implementation partner",
    ],
    "FIELD_DEVELOPER_ENGINEER": [
        "developer advocate", "developer relations", "devrel", "developer experience",
        "dx", "technical writer", "documentation", "sample app", "sdk",
        "api", "community", "conference", "workshop", "tutorial",
        "enablement", "onboarding", "developer tools",
    ],
    "TRANSFORMATION": [
        "transformation", "modernization", "legacy", "replatform",
        "organizational change", "change management", "scale team",
        "digital transformation", "process improvement", "agile transformation",
        "engineering leadership", "vp of engineering", "cto",
        "team building", "culture", "restructuring",
    ],
}

ARCHETYPE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "PLATFORM_INFRA": {
        "resume_emphasis": "Uptime metrics, system design scale, infrastructure automation achievements",
        "interview_focus": "System design, on-call/incident response, capacity planning",
        "scoring_weights": {"technical_depth": 0.4, "scale_experience": 0.3, "reliability_track_record": 0.3},
        "summary_tone": "technical_depth",
    },
    "AGENTIC_ML": {
        "resume_emphasis": "Model metrics (accuracy, latency, throughput), agent architectures, research publications",
        "interview_focus": "ML system design, paper discussions, coding (Python/ML frameworks)",
        "scoring_weights": {"ml_expertise": 0.4, "system_design": 0.3, "research_contribution": 0.3},
        "summary_tone": "technical_depth",
    },
    "PRODUCT_MANAGEMENT": {
        "resume_emphasis": "Revenue impact, user growth, feature launches, cross-functional leadership",
        "interview_focus": "Product sense, prioritization frameworks, metrics definition",
        "scoring_weights": {"business_impact": 0.4, "user_empathy": 0.3, "analytical_skills": 0.3},
        "summary_tone": "business_impact",
    },
    "SOLUTIONS_ARCHITECT": {
        "resume_emphasis": "Customer-facing projects, architecture decisions, deal sizes influenced",
        "interview_focus": "Whiteboard design, customer scenario handling, technical communication",
        "scoring_weights": {"architecture_breadth": 0.4, "customer_skills": 0.3, "technical_depth": 0.3},
        "summary_tone": "business_impact",
    },
    "FIELD_DEVELOPER_ENGINEER": {
        "resume_emphasis": "Developer adoption metrics, docs/content produced, community growth",
        "interview_focus": "Live coding demos, content creation, community building strategy",
        "scoring_weights": {"communication": 0.4, "technical_skills": 0.3, "community_impact": 0.3},
        "summary_tone": "delivery_velocity",
    },
    "TRANSFORMATION": {
        "resume_emphasis": "Before/after metrics, team scaling, process improvements, org-level changes",
        "interview_focus": "Change management, stakeholder alignment, executive communication",
        "scoring_weights": {"leadership": 0.4, "execution": 0.3, "strategic_thinking": 0.3},
        "summary_tone": "business_impact",
    },
}


class ArchetypeService:
    """Detects and configures role archetypes for job evaluation."""

    def detect_archetype_from_keywords(self, jd_text: str) -> str:
        """Detect the most likely archetype from job description text using keyword matching."""
        jd_lower = jd_text.lower()
        scores: Dict[str, int] = {}

        for archetype, keywords in ARCHETYPE_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                pattern = re.compile(r'\b' + re.escape(keyword) + r'\b', re.IGNORECASE)
                matches = pattern.findall(jd_lower)
                score += len(matches)
            scores[archetype] = score

        if not scores or max(scores.values()) == 0:
            return "PLATFORM_INFRA"

        return max(scores, key=scores.get)

    def get_archetype_config(self, archetype: str) -> Dict[str, Any]:
        """Get the configuration for a given archetype."""
        return ARCHETYPE_CONFIGS.get(archetype, ARCHETYPE_CONFIGS["PLATFORM_INFRA"])

    def get_all_archetypes(self) -> List[Dict[str, Any]]:
        """Return all archetypes with their configs."""
        return [
            {"name": name, **config}
            for name, config in ARCHETYPE_CONFIGS.items()
        ]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_archetype_service.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/archetype_service.py backend/tests/test_archetype_service.py
git commit -m "feat: add role archetype detection service

6 archetypes: Platform/Infra, Agentic/ML, PM, Solutions Architect,
Field/Dev Engineer, Transformation. Keyword-based detection with
archetype-specific configs for resume emphasis, interview focus,
and scoring weights.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 4: Create Evaluation Service (7-Block System)

**Files:**
- Create: `backend/app/services/evaluation_prompts.py`
- Create: `backend/app/services/evaluation_service.py`
- Create: `backend/tests/test_evaluation_service.py`

**Context:** The evaluation service is the core of the career-ops migration. It orchestrates LLM calls to produce 7 evaluation blocks. It uses the existing `OpenAIClient` (from `backend/app/services/openai_client.py`) which has `generate()` for structured JSON output and `generate_with_web_search()` for market research. It also uses `ArchetypeService` from Task 3 and the existing `ats_scorer.py` for the deterministic ATS score.

- [ ] **Step 1: Write evaluation service tests**

```python
"""Tests for evaluation_service.py"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.app.services.evaluation_service import EvaluationService


SAMPLE_JD = """Senior Platform Engineer at Anthropic
Build and maintain Kubernetes clusters for LLM serving infrastructure.
Requirements:
- 5+ years Python/Go experience
- Kubernetes, Docker, Terraform
- CI/CD pipeline design
- Experience with GPU clusters is a plus
Salary: $180k-$250k. Remote-friendly."""

SAMPLE_RESUME = """John Doe - Software Engineer
Experience:
- Platform Engineer at Google (2019-2024): Managed Kubernetes clusters serving 10M requests/day.
  Built CI/CD pipelines reducing deploy time by 70%.
- Backend Developer at Startup (2017-2019): Python/Django REST APIs.
Skills: Python, Go, Kubernetes, Docker, Terraform, AWS, CI/CD, PostgreSQL
Education: BS Computer Science, MIT"""


class TestEvaluationService:
    def setup_method(self):
        self.service = EvaluationService()

    @pytest.mark.asyncio
    @patch("backend.app.services.evaluation_service.OpenAIClient")
    async def test_evaluate_returns_all_blocks(self, mock_openai_cls):
        mock_client = AsyncMock()
        mock_client.generate = AsyncMock(return_value={
            "archetype": "PLATFORM_INFRA",
            "domain": "AI Infrastructure",
            "function": "Platform Engineering",
            "seniority": "Senior",
            "remote_policy": "Remote-friendly",
            "team_size": "Unknown",
            "one_liner": "Senior platform role managing K8s for LLM infra"
        })
        mock_openai_cls.return_value = mock_client

        result = await self.service.evaluate_block_a(SAMPLE_JD)
        assert result is not None
        assert "archetype" in result
        assert result["archetype"] == "PLATFORM_INFRA"

    def test_compute_overall_score(self):
        blocks = {
            "block_b": {"overall_fit": "strong"},
            "block_c": {"mismatch": "aligned"},
            "block_g": {"tier": "HIGH_CONFIDENCE", "confidence_score": 0.9},
        }
        ats_score = 85
        score = self.service.compute_overall_score(blocks, ats_score)
        assert 1.0 <= score <= 5.0

    def test_compute_overall_score_weak_fit(self):
        blocks = {
            "block_b": {"overall_fit": "weak"},
            "block_c": {"mismatch": "underqualified"},
            "block_g": {"tier": "SUSPICIOUS", "confidence_score": 0.2},
        }
        ats_score = 30
        score = self.service.compute_overall_score(blocks, ats_score)
        assert score < 3.0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_evaluation_service.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Create evaluation prompts module**

```python
"""LLM prompts for the 7-block evaluation system.
Each function returns a (system_prompt, user_prompt) tuple."""

from typing import Optional


def block_a_prompt(jd_text: str) -> tuple[str, str]:
    """Block A: Role Summary — archetype detection, domain, seniority."""
    system = (
        "You are a career analyst. Analyze the job description and classify it. "
        "Return JSON with these exact fields: archetype (one of: PLATFORM_INFRA, "
        "AGENTIC_ML, PRODUCT_MANAGEMENT, SOLUTIONS_ARCHITECT, FIELD_DEVELOPER_ENGINEER, "
        "TRANSFORMATION), domain, function, seniority (entry/mid/senior/staff/principal/director/vp), "
        "remote_policy, team_size, one_liner (one sentence summary)."
    )
    user = f"Analyze this job description:\n\n{jd_text}"
    return system, user


def block_b_prompt(jd_text: str, resume_text: str, archetype: str) -> tuple[str, str]:
    """Block B: Resume Match — requirement-to-evidence mapping."""
    system = (
        "You are a resume-job fit analyst. Map each JD requirement to specific evidence "
        "in the candidate's resume. Return JSON with: matches (list of {requirement, "
        "resume_evidence, match_strength: strong/partial/gap, mitigation}), "
        "hard_blockers (list of string), nice_to_haves (list of string), "
        "overall_fit (strong/moderate/weak). "
        f"The role archetype is {archetype} — weight requirements accordingly."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_c_prompt(jd_text: str, resume_text: str, archetype: str) -> tuple[str, str]:
    """Block C: Level & Strategy — seniority mismatch analysis."""
    system = (
        "You are a career strategist. Analyze seniority alignment between the candidate "
        "and the role. Return JSON with: detected_seniority (of the role), "
        "user_seniority (from resume), mismatch (overqualified/underqualified/aligned), "
        "positioning_strategy (how to position in the application), "
        "proof_points (list of concrete evidence), downlevel_plan (if applicable, null otherwise)."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_d_prompt(jd_text: str, company: str) -> tuple[str, str]:
    """Block D: Compensation Intel — salary research."""
    system = (
        "You are a compensation analyst. Research market rates for this role. "
        "Return JSON with: salary_range, market_median, "
        "company_comp_reputation, negotiation_leverage, sources (list of strings)."
    )
    user = f"Research compensation for this role at {company}:\n\n{jd_text}"
    return system, user


def block_e_prompt(
    jd_text: str, resume_text: str, archetype: str, missing_keywords: list[str]
) -> tuple[str, str]:
    """Block E: Resume Personalization Plan."""
    system = (
        "You are a resume optimization expert. Suggest specific changes to tailor "
        "the resume for this role. Return JSON with: top_resume_changes (list of 5 strings), "
        "top_linkedin_updates (list of up to 5 strings), "
        "keyword_injection (list of keywords to add), "
        "keyword_placement (dict of section_name -> list of keywords to place there). "
        f"Archetype: {archetype}. Missing keywords: {', '.join(missing_keywords)}."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_f_prompt(jd_text: str, resume_text: str, archetype: str) -> tuple[str, str]:
    """Block F: Interview Prep — generate STAR+R stories."""
    system = (
        "You are an interview coach. Generate 6-10 STAR+R stories based on the "
        "candidate's resume, tailored to likely interview questions for this role. "
        "Return JSON with: stories (list of {situation, task, action, result, "
        "reflection, relevant_requirement, tags}). "
        "Each story should reference real experience from the resume. "
        "The reflection column should articulate what was learned — this signals seniority. "
        f"Archetype: {archetype}."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_g_prompt(jd_text: str, job_url: Optional[str] = None) -> tuple[str, str]:
    """Block G: Posting Legitimacy — assess if the posting is real."""
    system = (
        "You are a job market analyst. Assess the legitimacy of this job posting. "
        "Return JSON with: tier (HIGH_CONFIDENCE/PROCEED_WITH_CAUTION/SUSPICIOUS), "
        "signals (list of {signal, assessment}), "
        "confidence_score (0.0 to 1.0), recommendation (string). "
        "Check for: posting specificity, salary transparency, realistic requirements, "
        "whether it reads like a real opening vs a ghost posting."
    )
    url_note = f"\nPosting URL: {job_url}" if job_url else ""
    user = f"Assess this job posting:{url_note}\n\n{jd_text}"
    return system, user
```

- [ ] **Step 4: Create evaluation service**

```python
"""
7-block job evaluation service.
Orchestrates LLM calls to produce a comprehensive evaluation of
how well a user's resume matches a job description.
"""

import logging
from typing import Optional, Dict, Any, List

from backend.app.services.openai_client import OpenAIClient
from backend.app.services.archetype_service import ArchetypeService
from backend.app.services import evaluation_prompts as prompts

logger = logging.getLogger(__name__)


class EvaluationService:
    """Orchestrates the 7-block job evaluation."""

    def __init__(self):
        self.openai = OpenAIClient()
        self.archetype_service = ArchetypeService()

    async def evaluate_block_a(self, jd_text: str) -> Dict[str, Any]:
        """Block A: Role Summary with archetype detection."""
        system, user = prompts.block_a_prompt(jd_text)
        try:
            result = await self.openai.generate(
                prompt=f"{system}\n\n{user}",
                response_schema={
                    "type": "object",
                    "properties": {
                        "archetype": {"type": "string"},
                        "domain": {"type": "string"},
                        "function": {"type": "string"},
                        "seniority": {"type": "string"},
                        "remote_policy": {"type": "string"},
                        "team_size": {"type": "string"},
                        "one_liner": {"type": "string"},
                    },
                    "required": ["archetype", "domain", "function", "seniority", "one_liner"],
                },
                temperature=0.1,
            )
            # Validate archetype — fall back to keyword detection if LLM returns invalid
            valid_archetypes = {
                "PLATFORM_INFRA", "AGENTIC_ML", "PRODUCT_MANAGEMENT",
                "SOLUTIONS_ARCHITECT", "FIELD_DEVELOPER_ENGINEER", "TRANSFORMATION",
            }
            if result.get("archetype") not in valid_archetypes:
                result["archetype"] = self.archetype_service.detect_archetype_from_keywords(jd_text)
            return result
        except Exception as e:
            logger.warning(f"Block A LLM failed, using keyword detection: {e}")
            archetype = self.archetype_service.detect_archetype_from_keywords(jd_text)
            return {
                "archetype": archetype,
                "domain": "Unknown",
                "function": "Unknown",
                "seniority": "Unknown",
                "one_liner": "Could not analyze — using keyword-based archetype detection",
            }

    async def evaluate_block_b(self, jd_text: str, resume_text: str, archetype: str) -> Dict[str, Any]:
        """Block B: Resume Match — requirement-to-evidence mapping."""
        system, user = prompts.block_b_prompt(jd_text, resume_text, archetype)
        try:
            return await self.openai.generate(
                prompt=f"{system}\n\n{user}",
                response_schema={
                    "type": "object",
                    "properties": {
                        "matches": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "requirement": {"type": "string"},
                                    "resume_evidence": {"type": "string"},
                                    "match_strength": {"type": "string"},
                                    "mitigation": {"type": "string"},
                                },
                                "required": ["requirement", "match_strength"],
                            },
                        },
                        "hard_blockers": {"type": "array", "items": {"type": "string"}},
                        "nice_to_haves": {"type": "array", "items": {"type": "string"}},
                        "overall_fit": {"type": "string"},
                    },
                    "required": ["matches", "overall_fit"],
                },
                temperature=0.1,
            )
        except Exception as e:
            logger.error(f"Block B failed: {e}")
            return {"matches": [], "hard_blockers": [], "nice_to_haves": [], "overall_fit": "unknown"}

    async def evaluate_block_c(self, jd_text: str, resume_text: str, archetype: str) -> Dict[str, Any]:
        """Block C: Level & Strategy."""
        system, user = prompts.block_c_prompt(jd_text, resume_text, archetype)
        try:
            return await self.openai.generate(prompt=f"{system}\n\n{user}", temperature=0.2)
        except Exception as e:
            logger.error(f"Block C failed: {e}")
            return {"detected_seniority": "unknown", "user_seniority": "unknown",
                    "mismatch": None, "positioning_strategy": "Unable to analyze"}

    async def evaluate_block_d(self, jd_text: str, company: str) -> Dict[str, Any]:
        """Block D: Compensation Intel — uses web search for market data."""
        system, user = prompts.block_d_prompt(jd_text, company)
        try:
            return await self.openai.generate_with_web_search(prompt=f"{system}\n\n{user}")
        except Exception as e:
            logger.error(f"Block D failed: {e}")
            return {"salary_range": None, "sources": []}

    async def evaluate_block_e(
        self, jd_text: str, resume_text: str, archetype: str, missing_keywords: list
    ) -> Dict[str, Any]:
        """Block E: Resume Personalization Plan."""
        system, user = prompts.block_e_prompt(jd_text, resume_text, archetype, missing_keywords)
        try:
            return await self.openai.generate(prompt=f"{system}\n\n{user}", temperature=0.3)
        except Exception as e:
            logger.error(f"Block E failed: {e}")
            return {"top_resume_changes": [], "keyword_injection": []}

    async def evaluate_block_f(self, jd_text: str, resume_text: str, archetype: str) -> Dict[str, Any]:
        """Block F: Interview Prep — STAR+R stories."""
        system, user = prompts.block_f_prompt(jd_text, resume_text, archetype)
        try:
            return await self.openai.generate(prompt=f"{system}\n\n{user}", temperature=0.4)
        except Exception as e:
            logger.error(f"Block F failed: {e}")
            return {"stories": []}

    async def evaluate_block_g(self, jd_text: str, job_url: Optional[str] = None) -> Dict[str, Any]:
        """Block G: Posting Legitimacy."""
        system, user = prompts.block_g_prompt(jd_text, job_url)
        try:
            return await self.openai.generate(
                prompt=f"{system}\n\n{user}",
                response_schema={
                    "type": "object",
                    "properties": {
                        "tier": {"type": "string"},
                        "signals": {"type": "array", "items": {"type": "object"}},
                        "confidence_score": {"type": "number"},
                        "recommendation": {"type": "string"},
                    },
                    "required": ["tier", "confidence_score", "recommendation"],
                },
                temperature=0.1,
            )
        except Exception as e:
            logger.error(f"Block G failed: {e}")
            return {"tier": "PROCEED_WITH_CAUTION", "confidence_score": 0.5,
                    "signals": [], "recommendation": "Unable to assess — proceed with caution"}

    def compute_overall_score(self, blocks: Dict[str, Any], ats_score: int) -> float:
        """Compute 1-5 overall score from evaluation blocks and ATS score."""
        score = 2.5  # baseline

        # Block B fit contribution (±1.0)
        fit = blocks.get("block_b", {}).get("overall_fit", "moderate")
        if fit == "strong":
            score += 1.0
        elif fit == "weak":
            score -= 1.0

        # Block C mismatch penalty (±0.5)
        mismatch = blocks.get("block_c", {}).get("mismatch")
        if mismatch == "aligned":
            score += 0.5
        elif mismatch in ("overqualified", "underqualified"):
            score -= 0.3

        # Block G legitimacy (±0.5)
        tier = blocks.get("block_g", {}).get("tier", "PROCEED_WITH_CAUTION")
        if tier == "HIGH_CONFIDENCE":
            score += 0.3
        elif tier == "SUSPICIOUS":
            score -= 0.5

        # ATS score contribution (0 to +0.7)
        score += (ats_score / 100.0) * 0.7

        return max(1.0, min(5.0, round(score, 1)))

    async def run_full_evaluation(
        self,
        jd_text: str,
        resume_text: str,
        job_url: Optional[str] = None,
        company: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run all 7 evaluation blocks and return the complete result."""
        # Block A first — we need the archetype for subsequent blocks
        block_a = await self.evaluate_block_a(jd_text)
        archetype = block_a.get("archetype", "PLATFORM_INFRA")
        detected_company = company or "Unknown Company"

        # Run remaining blocks (B-G)
        block_b = await self.evaluate_block_b(jd_text, resume_text, archetype)
        block_c = await self.evaluate_block_c(jd_text, resume_text, archetype)
        block_d = await self.evaluate_block_d(jd_text, detected_company)

        # Block E needs missing keywords — extract from Block B gaps
        missing_keywords = [
            m.get("requirement", "")
            for m in block_b.get("matches", [])
            if m.get("match_strength") == "gap"
        ]
        block_e = await self.evaluate_block_e(jd_text, resume_text, archetype, missing_keywords)
        block_f = await self.evaluate_block_f(jd_text, resume_text, archetype)
        block_g = await self.evaluate_block_g(jd_text, job_url)

        # Compute ATS score using existing deterministic scorer
        ats_score = 0
        try:
            from backend.app.services.ats_scorer import score_resume_ats
            ats_result = score_resume_ats(resume_text, jd_text)
            ats_score = ats_result.get("ats_score", 0) if isinstance(ats_result, dict) else 0
        except Exception as e:
            logger.warning(f"ATS scorer failed, defaulting to 0: {e}")

        blocks = {
            "block_a": block_a, "block_b": block_b, "block_c": block_c,
            "block_d": block_d, "block_e": block_e, "block_f": block_f,
            "block_g": block_g,
        }
        overall_score = self.compute_overall_score(blocks, ats_score)

        return {
            "overall_score": overall_score,
            "ats_score": ats_score,
            "archetype": archetype,
            **blocks,
        }
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_evaluation_service.py -v`
Expected: All tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/evaluation_service.py backend/app/services/evaluation_prompts.py backend/tests/test_evaluation_service.py
git commit -m "feat: add 7-block evaluation service

Orchestrates LLM calls for role summary, resume match, level strategy,
compensation intel, personalization plan, interview prep (STAR+R),
and posting legitimacy. Integrates with existing ATS scorer for
deterministic scoring component.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 5: Create Evaluation API Routes

**Files:**
- Create: `backend/app/routes/evaluation.py`
- Modify: `backend/app/main.py` (register router)

- [ ] **Step 1: Create evaluation router**

```python
"""
API routes for the 7-block job evaluation system.
Endpoints:
  POST /api/evaluate          — Run full evaluation
  GET  /api/evaluate/{id}     — Get evaluation by ID
  GET  /api/evaluate/user/list — List user's evaluations
  POST /api/evaluate/batch    — Batch evaluate (queued)
"""

import uuid
import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Form, UploadFile, File
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db import models
from backend.app.routes.auth import get_current_user
from backend.app.services.evaluation_service import EvaluationService
from backend.app.services.resume_parser import ResumeParser
from backend.app.schemas.evaluation import (
    EvaluationResponse,
    EvaluationListItem,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/", response_model=EvaluationResponse)
async def evaluate_job(
    request: Request,
    job_url: Optional[str] = Form(None),
    jd_text: Optional[str] = Form(None),
    company: Optional[str] = Form(None),
    resume_file: Optional[UploadFile] = File(None),
    resume_id: Optional[str] = Form(None),
    pipeline_item_id: Optional[str] = Form(None),
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run a full 7-block evaluation of a job against the user's resume."""
    if not jd_text and not job_url:
        raise HTTPException(status_code=400, detail="Provide either jd_text or job_url")

    # Get resume text
    resume_text = None
    if resume_file:
        parser = ResumeParser()
        resume_data = await parser.parse_file(resume_file)
        resume_text = resume_data.get("raw_text", "")
    elif resume_id and current_user:
        resume = db.query(models.Resume).filter(
            models.Resume.id == resume_id,
            models.Resume.user_id == current_user.id,
        ).first()
        if resume:
            resume_text = resume.raw_text
    
    if not resume_text:
        raise HTTPException(status_code=400, detail="Provide a resume file or resume_id")

    # If only URL provided, we'd need to fetch JD text
    if not jd_text and job_url:
        jd_text = f"Job posting at: {job_url}"  # Placeholder — enhance with scraping later

    # Run evaluation
    service = EvaluationService()
    result = await service.run_full_evaluation(
        jd_text=jd_text,
        resume_text=resume_text,
        job_url=job_url,
        company=company,
    )

    # Save to database
    evaluation = models.JobEvaluation(
        id=str(uuid.uuid4()),
        user_id=current_user.id if current_user else "anonymous",
        job_url=job_url,
        job_title=result.get("block_a", {}).get("one_liner", "Unknown Role"),
        company=company or "Unknown",
        jd_text=jd_text,
        overall_score=result["overall_score"],
        ats_score=result["ats_score"],
        archetype=result["archetype"],
        block_a=result.get("block_a"),
        block_b=result.get("block_b"),
        block_c=result.get("block_c"),
        block_d=result.get("block_d"),
        block_e=result.get("block_e"),
        block_f=result.get("block_f"),
        block_g=result.get("block_g"),
    )
    db.add(evaluation)

    # Update pipeline item if provided
    if pipeline_item_id:
        pipeline_item = db.query(models.PipelineItem).filter(
            models.PipelineItem.id == pipeline_item_id,
        ).first()
        if pipeline_item:
            pipeline_item.status = models.PipelineStatus.EVALUATED
            pipeline_item.evaluation_id = evaluation.id

    # Auto-save STAR+R stories from Block F
    stories = result.get("block_f", {}).get("stories", [])
    for story_data in stories:
        story = models.UserStory(
            id=str(uuid.uuid4()),
            user_id=current_user.id if current_user else "anonymous",
            source_evaluation_id=evaluation.id,
            situation=story_data.get("situation", ""),
            task=story_data.get("task", ""),
            action=story_data.get("action", ""),
            result=story_data.get("result", ""),
            reflection=story_data.get("reflection", ""),
            tags=story_data.get("tags", []),
        )
        db.add(story)

    db.commit()
    db.refresh(evaluation)

    return EvaluationResponse(
        id=evaluation.id,
        job_title=evaluation.job_title,
        company=evaluation.company,
        overall_score=evaluation.overall_score,
        ats_score=evaluation.ats_score,
        archetype=evaluation.archetype,
        block_a=evaluation.block_a,
        block_b=evaluation.block_b,
        block_c=evaluation.block_c,
        block_d=evaluation.block_d,
        block_e=evaluation.block_e,
        block_f=evaluation.block_f,
        block_g=evaluation.block_g,
        created_at=evaluation.created_at.isoformat(),
    )


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(
    evaluation_id: str,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a single evaluation by ID."""
    evaluation = db.query(models.JobEvaluation).filter(
        models.JobEvaluation.id == evaluation_id,
    ).first()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    if current_user and evaluation.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    return EvaluationResponse(
        id=evaluation.id,
        job_title=evaluation.job_title,
        company=evaluation.company,
        overall_score=evaluation.overall_score,
        ats_score=evaluation.ats_score,
        archetype=evaluation.archetype,
        block_a=evaluation.block_a,
        block_b=evaluation.block_b,
        block_c=evaluation.block_c,
        block_d=evaluation.block_d,
        block_e=evaluation.block_e,
        block_f=evaluation.block_f,
        block_g=evaluation.block_g,
        created_at=evaluation.created_at.isoformat(),
    )


@router.get("/user/list", response_model=list[EvaluationListItem])
async def list_evaluations(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all evaluations for the current user."""
    evaluations = (
        db.query(models.JobEvaluation)
        .filter(models.JobEvaluation.user_id == current_user.id)
        .order_by(models.JobEvaluation.created_at.desc())
        .all()
    )
    return [
        EvaluationListItem(
            id=e.id,
            job_title=e.job_title,
            company=e.company,
            overall_score=e.overall_score,
            ats_score=e.ats_score,
            archetype=e.archetype,
            legitimacy_tier=e.block_g.get("tier") if e.block_g else None,
            created_at=e.created_at.isoformat(),
        )
        for e in evaluations
    ]
```

- [ ] **Step 2: Register the evaluation router in main.py**

Add to `backend/app/main.py` with the other `app.include_router()` calls:

```python
from backend.app.routes.evaluation import router as evaluation_router
# ...
app.include_router(evaluation_router, prefix="/api/evaluate", tags=["Evaluation"])
```

- [ ] **Step 3: Verify the app starts without errors**

Run: `cd /Users/suhaylahmed/Desktop/resumex/backend && python -c "from app.main import app; print('App OK, routes:', len(app.routes))"`
Expected: `App OK, routes: <number>` (no import errors)

- [ ] **Step 4: Commit**

```bash
git add backend/app/routes/evaluation.py backend/app/main.py
git commit -m "feat: add evaluation API routes

POST /api/evaluate — full 7-block evaluation
GET /api/evaluate/{id} — get by ID
GET /api/evaluate/user/list — list user evaluations
Auto-saves STAR+R stories from Block F to story bank.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Phase 2: Discovery & Tracking

### Task 6: Create Portal Scanner Service

**Files:**
- Create: `backend/app/services/portal_scanner/__init__.py`
- Create: `backend/app/services/portal_scanner/scanner.py`
- Create: `backend/app/services/portal_scanner/adapters/__init__.py`
- Create: `backend/app/services/portal_scanner/adapters/base.py`
- Create: `backend/app/services/portal_scanner/adapters/greenhouse.py`
- Create: `backend/app/services/portal_scanner/adapters/ashby.py`
- Create: `backend/app/services/portal_scanner/adapters/lever.py`
- Create: `backend/app/services/portal_scanner/dedup.py`
- Create: `backend/app/services/portal_scanner/title_filter.py`
- Create: `backend/tests/test_portal_scanner.py`

**Context:** Portal scanner calls free public ATS APIs (Greenhouse, Ashby, Lever) to discover job listings. Each adapter implements a common interface. Results are deduplicated by URL hash and filtered by title keywords. Falls back to Active Jobs DB (RapidAPI via existing `job_search_api.py`) if scanner returns < 5 results.

- [ ] **Step 1: Write portal scanner tests**

Test the adapter base class, greenhouse adapter (with mocked HTTP), dedup, and title filter. Test that the main scanner orchestrates adapters and falls back to Active Jobs DB.

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_portal_scanner.py -v`

- [ ] **Step 3: Implement base adapter**

Abstract base class with `async def fetch_jobs(company_name: str, api_endpoint: str) -> List[Dict]`.

- [ ] **Step 4: Implement Greenhouse adapter**

Greenhouse public API: `GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs`. Returns JSON with `jobs` array. Extract: id, title, location, absolute_url, updated_at.

- [ ] **Step 5: Implement Ashby adapter**

Ashby public API: `POST https://jobs.ashbyhq.com/api/non-user-graphql` with `operationName: "ApiJobBoardWithTeams"`. Extract job listings from response.

- [ ] **Step 6: Implement Lever adapter**

Lever public API: `GET https://api.lever.co/v0/postings/{company}`. Returns JSON array. Extract: id, text (title), categories.location, hostedUrl.

- [ ] **Step 7: Implement dedup module**

Hash URLs with SHA-256. Check against `ScanHistory` table. Return only new (unseen) listings.

- [ ] **Step 8: Implement title filter**

Match job titles against user's positive/negative keywords from `UserSettings.title_filter_positive/negative`. Boost seniority keywords (Senior, Staff, Lead, Principal).

- [ ] **Step 9: Implement main scanner orchestrator**

Loop through user's watched companies, call appropriate adapter based on `TrackedCompany.ats_type`, filter results, dedup, and if total results < 5, fallback to existing `JobSearchAPI` from `backend/app/services/job_search_api.py`.

- [ ] **Step 10: Run tests, verify pass**

- [ ] **Step 11: Commit**

---

### Task 7: Create Pipeline & Follow-Up Routes

**Files:**
- Create: `backend/app/schemas/pipeline.py`
- Create: `backend/app/routes/pipeline.py`
- Create: `backend/app/routes/follow_ups.py`
- Create: `backend/app/routes/scanner.py`
- Modify: `backend/app/main.py` (register 3 new routers)

- [ ] **Step 1: Create pipeline Pydantic schemas**

PipelineItemCreate (url, jd_text, company_name, role_title), PipelineItemResponse, BulkPipelineCreate (items list), PipelineListResponse.

- [ ] **Step 2: Create pipeline routes**

`GET /api/pipeline` (list user's items), `POST /api/pipeline` (add single or bulk), `PATCH /api/pipeline/{id}` (update status).

- [ ] **Step 3: Create follow-up routes**

`GET /api/follow-ups` (list pending), `POST /api/follow-ups/{id}/complete`, `POST /api/follow-ups/{id}/dismiss`.

- [ ] **Step 4: Create scanner routes**

`GET /api/scanner/companies` (list available), `POST /api/scanner/companies/watch` (add to watchlist), `DELETE /api/scanner/companies/watch/{id}` (remove), `POST /api/scanner/scan` (trigger scan), `GET /api/scanner/history`.

- [ ] **Step 5: Register all 3 new routers in main.py**

- [ ] **Step 6: Seed default companies**

Create a seed script or startup function that populates `tracked_companies` with ~45 default companies from career-ops (Anthropic, OpenAI, Mistral, etc.) with their ATS types and API endpoints.

- [ ] **Step 7: Commit**

---

## Phase 3: PDF & Resume

### Task 8: Create ATS PDF Generation Pipeline

**Files:**
- Create: `backend/app/services/keyword_distributor.py`
- Create: `backend/app/services/archetype_framer.py`
- Create: `backend/app/services/ats_normalizer.py`
- Create: `backend/app/services/ats_pdf_generator.py`
- Create: `backend/app/static/fonts/` (download WOFF2 font files)
- Create: `backend/tests/test_ats_pdf_generator.py`
- Modify: `backend/requirements.txt` (add `playwright`)

- [ ] **Step 1: Add playwright to requirements.txt**

Add `playwright>=1.40.0` to `backend/requirements.txt` and install.

- [ ] **Step 2: Write ATS PDF tests**

Test keyword extraction from JD, keyword distribution into resume sections, Unicode normalization, and that Playwright produces a valid PDF (use a simple HTML test fixture).

- [ ] **Step 3: Implement keyword_distributor.py**

Extract 15-20 keywords from JD text using TF-IDF-like scoring (no LLM needed for extraction). Place keywords: top 5 → summary, remaining → first bullet per role + skills section.

- [ ] **Step 4: Implement archetype_framer.py**

Given archetype config (from `ArchetypeService`), adjust resume content: select summary tone, pick top 3-4 relevant projects, reorder bullets by JD relevance.

- [ ] **Step 5: Implement ats_normalizer.py**

Unicode normalization: em-dashes → hyphens, curly quotes → straight, zero-width chars stripped, non-breaking spaces → regular. Validate single-column layout. Strip images with critical text.

- [ ] **Step 6: Implement ats_pdf_generator.py**

Main pipeline: take resume data + JD + template selection → apply keyword distribution → apply archetype framing → normalize → render HTML with self-hosted fonts → Playwright renders to PDF. Integrate with existing template system from `backend/app/services/template_renderer.py`.

- [ ] **Step 7: Download and store font files**

Download Space Grotesk and DM Sans WOFF2 files from Google Fonts CDN into `backend/app/static/fonts/`.

- [ ] **Step 8: Run tests, verify pass**

- [ ] **Step 9: Commit**

---

## Phase 4: Interview & Career

### Task 9: Create Interview Prep Service & Routes

**Files:**
- Create: `backend/app/services/interview_prep_service.py`
- Create: `backend/app/schemas/interview_prep.py`
- Create: `backend/app/routes/interview_prep.py`
- Create: `backend/tests/test_interview_prep.py`
- Modify: `backend/app/main.py` (register router)

- [ ] **Step 1: Write interview prep tests**

Test story CRUD, company intel caching (mock LLM), story-to-question matching.

- [ ] **Step 2: Create interview prep Pydantic schemas**

StoryCreate, StoryUpdate, StoryResponse, CompanyIntelResponse, InterviewPrepResponse (matched stories + company intel).

- [ ] **Step 3: Implement interview prep service**

Story bank CRUD, company intel generation (LLM + web search, cached 30 days in CompanyIntel table), story-to-question matching (given a company+role+story bank, match relevant stories to likely questions).

- [ ] **Step 4: Create interview prep routes**

`GET /api/interview-prep/stories` (list story bank), `POST /api/interview-prep/stories` (create/edit), `DELETE /api/interview-prep/stories/{id}`, `POST /api/interview-prep/company/{company}` (get/refresh intel), `POST /api/interview-prep/prepare` (full prep with matched stories).

- [ ] **Step 5: Register router, run tests, commit**

---

## Phase 5: Analytics & Outreach

### Task 10: Create Pattern Analysis Service & Routes

**Files:**
- Create: `backend/app/services/pattern_analyzer.py`
- Create: `backend/app/schemas/patterns.py`
- Create: `backend/app/routes/patterns.py`
- Create: `backend/tests/test_pattern_analyzer.py`
- Modify: `backend/app/main.py` (register router)

- [ ] **Step 1: Write pattern analysis tests**

Test with mock application data: success rates by archetype, rejection point detection, recommendation generation.

- [ ] **Step 2: Implement pattern_analyzer.py**

Query user's `JobApplication` + `JobEvaluation` records. Compute: success rate by archetype, rejection stage distribution, score-to-outcome correlation, time-in-pipeline averages. Generate actionable recommendations.

- [ ] **Step 3: Create schemas and routes**

`GET /api/patterns/analysis` (full analysis), `GET /api/patterns/recommendations` (just recommendations).

- [ ] **Step 4: Run tests, register router, commit**

---

### Task 11: Create Negotiation & Outreach Services

**Files:**
- Create: `backend/app/services/negotiation_service.py`
- Create: `backend/app/services/outreach_service.py`
- Create: `backend/app/routes/negotiation.py`
- Create: `backend/app/routes/outreach.py`
- Modify: `backend/app/main.py` (register 2 routers)

- [ ] **Step 1: Implement negotiation_service.py**

Takes evaluation data (Blocks C + D) and user's comp targets. Generates: counter-offer framework, geographic discount pushback, downlevel negotiation plan. Uses LLM for generation, market_data_service.py for data.

- [ ] **Step 2: Implement outreach_service.py**

Takes company + role + resume. Generates: suggested contact types, personalized 1st outreach message, follow-up template, post-interview thank you. Uses LLM.

- [ ] **Step 3: Create routes**

`POST /api/negotiation/prepare`, `POST /api/outreach/draft`.

- [ ] **Step 4: Register routers, commit**

---

## Phase 6: Frontend & Quality

### Task 12: Create Frontend API Modules

**Files:**
- Create: `frontend/src/api/evaluation.js`
- Create: `frontend/src/api/pipeline.js`
- Create: `frontend/src/api/scanner.js`
- Create: `frontend/src/api/interviewPrep.js`
- Create: `frontend/src/api/followUps.js`
- Create: `frontend/src/api/patterns.js`

**Context:** Existing API modules (e.g., `frontend/src/api/analyze.js`) use the axios client from `frontend/src/api/client.js`. Follow the same pattern: import client, export async functions that call endpoints.

- [ ] **Step 1: Create all 6 API modules**

Each module exports async functions matching the backend routes. Example for evaluation.js:
```javascript
import client from './client';
export const evaluateJob = (formData) => client.post('/api/evaluate', formData);
export const getEvaluation = (id) => client.get(`/api/evaluate/${id}`);
export const listEvaluations = () => client.get('/api/evaluate/user/list');
```

- [ ] **Step 2: Commit**

---

### Task 13: Create Frontend Pages

**Files:**
- Create: `frontend/src/pages/EvaluationDetailPage.jsx`
- Create: `frontend/src/pages/PipelinePage.jsx`
- Create: `frontend/src/pages/StoryBankPage.jsx`
- Create: `frontend/src/pages/InterviewPrepPage.jsx`
- Create: `frontend/src/pages/InsightsPage.jsx`
- Create: `frontend/src/pages/ScannerSettingsPage.jsx`
- Create: `frontend/src/components/evaluation/EvaluationCard.jsx`
- Create: `frontend/src/components/evaluation/BlockSection.jsx`
- Create: `frontend/src/components/evaluation/LegitimacyBadge.jsx`
- Create: `frontend/src/components/pipeline/PipelineList.jsx`
- Create: `frontend/src/components/pipeline/PipelineActions.jsx`
- Create: `frontend/src/components/stories/StoryCard.jsx`
- Create: `frontend/src/components/stories/StoryEditor.jsx`
- Create: `frontend/src/components/insights/ArchetypeChart.jsx`
- Create: `frontend/src/components/insights/RecommendationCards.jsx`
- Create: `frontend/src/components/dashboard/FollowUpWidget.jsx`
- Modify: `frontend/src/App.jsx` (add routes)

**Context:** Existing pages use Tailwind CSS for styling, Lucide React for icons, and Recharts for charts. Components are functional with hooks. Follow existing patterns from `frontend/src/pages/Dashboard.jsx` and `frontend/src/components/dashboard/`.

- [ ] **Step 1: Create EvaluationDetailPage**

Displays all 7 blocks in expandable accordion sections. Shows overall score (1-5) with color coding, ATS score bar, archetype badge, and legitimacy badge (green/yellow/red).

- [ ] **Step 2: Create PipelinePage**

List of pipeline items with status filters (pending/evaluating/evaluated/skipped). Bulk add form (textarea for URLs, one per line). "Evaluate" button triggers evaluation. Shows source badges (manual/scanner/api).

- [ ] **Step 3: Create StoryBankPage**

Grid of story cards. Each card shows situation preview, tags, favorite star. Click to expand full STAR+R. Edit/delete buttons. Tag filter sidebar. Search bar.

- [ ] **Step 4: Create InterviewPrepPage**

Two-column layout: left = company intel (process overview, common questions, quirks), right = matched stories from story bank. "Refresh Intel" button. Source citations.

- [ ] **Step 5: Create InsightsPage**

Archetype success rate bar chart (Recharts), rejection funnel visualization, recommendation cards, time trends line chart (applications per week).

- [ ] **Step 6: Create ScannerSettingsPage**

Company watchlist with add/remove. Title filter configuration (positive/negative keywords). Scan trigger button with results preview.

- [ ] **Step 7: Create shared components**

EvaluationCard, BlockSection, LegitimacyBadge, PipelineList, PipelineActions, StoryCard, StoryEditor, ArchetypeChart, RecommendationCards, FollowUpWidget.

- [ ] **Step 8: Add routes to App.jsx**

Add under the `ProtectedRoute` section:
```jsx
<Route path="/evaluate/:id" element={<EvaluationDetailPage />} />
<Route path="/pipeline" element={<PipelinePage />} />
<Route path="/stories" element={<StoryBankPage />} />
<Route path="/interview-prep/:company" element={<InterviewPrepPage />} />
<Route path="/insights" element={<InsightsPage />} />
<Route path="/scanner-settings" element={<ScannerSettingsPage />} />
```

- [ ] **Step 9: Add navigation links to Navbar**

Add links for Pipeline, Stories, Insights to the existing Navbar component.

- [ ] **Step 10: Verify frontend builds**

Run: `cd /Users/suhaylahmed/Desktop/resumex/frontend && npm run build`
Expected: Build succeeds with no errors.

- [ ] **Step 11: Commit**

---

### Task 14: CI/CD & Code Quality

**Files:**
- Create: `.github/workflows/codeql.yml`
- Create: `.github/workflows/dependency-review.yml`
- Create: `.github/workflows/labeler.yml`
- Create: `DATA_CONTRACT.md`
- Create: `backend/app/services/health_checker.py`
- Create: `backend/tests/test_health_checker.py`

- [ ] **Step 1: Create CodeQL workflow**

```yaml
name: "CodeQL"
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 6 * * 1'
jobs:
  analyze:
    runs-on: ubuntu-latest
    permissions:
      security-events: write
    strategy:
      matrix:
        language: ['python', 'javascript']
    steps:
      - uses: actions/checkout@v4
      - uses: github/codeql-action/init@v3
        with:
          languages: ${{ matrix.language }}
      - uses: github/codeql-action/autobuild@v3
      - uses: github/codeql-action/analyze@v3
```

- [ ] **Step 2: Create dependency review workflow**

Runs on PRs, flags risky transitive dependencies.

- [ ] **Step 3: Create auto-labeler workflow**

Labels PRs by changed files: `core-architecture` (models, main.py), `api-change` (routes/), `frontend` (frontend/), `docs` (docs/, *.md).

- [ ] **Step 4: Write health checker tests**

Test validation of canonical statuses, orphaned evaluation detection, duplicate application detection.

- [ ] **Step 5: Implement health_checker.py**

Validates: all application statuses canonical, no orphaned evaluations, no duplicate applications (company+role per user), story bank references valid evaluations, pipeline items have URL or JD text.

- [ ] **Step 6: Create DATA_CONTRACT.md**

Document all database models, API schemas, user-owned vs system-generated data, migration strategy.

- [ ] **Step 7: Commit**

---

## Execution Checklist

| Phase | Tasks | Key Deliverables |
|-------|-------|-----------------|
| **1: Foundation** | Tasks 1-5 | DB models, schemas, archetype service, evaluation service, evaluation API |
| **2: Discovery** | Tasks 6-7 | Portal scanner, pipeline routes, follow-up routes, scanner routes |
| **3: PDF** | Task 8 | ATS PDF generator with keyword distribution and Playwright rendering |
| **4: Interview** | Task 9 | Story bank, company intel, interview prep service and routes |
| **5: Analytics** | Tasks 10-11 | Pattern analyzer, negotiation service, outreach service |
| **6: Frontend & Quality** | Tasks 12-14 | 6 API modules, 6 pages, 11 components, CI/CD, health checks |

**Total: 14 tasks across 6 phases. Each phase produces independently testable, working software.**

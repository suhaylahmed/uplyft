# ResumeX × Career-Ops Feature Migration — Design Spec

**Date:** 2026-04-17
**Status:** Approved
**Scope:** Adopt best features from career-ops-main into resumex (web SaaS)

---

## 1. Context & Goals

ResumeX is a full-stack web SaaS (React + FastAPI + PostgreSQL) for resume analysis, enhancement, and job search. Career-Ops is a CLI/AI-agent tool (Node.js + Claude Code) for job search automation with sophisticated evaluation, ATS PDF generation, interview prep, and pipeline tracking.

**Goal:** Aggressively adopt career-ops' superior features into resumex's web architecture while keeping resumex's strengths (web UI, auth, payments, database, templates, deterministic ATS scoring, multi-LLM support, security).

**Constraints:**
- Web app only — no CLI mode
- Commercial SaaS — auth and payments remain
- Active Jobs DB (RapidAPI) becomes fallback only; portal scanner is primary
- Existing resume templates are preserved; ATS optimization layers on top

---

## 2. Feature Comparison Summary

### Replace (career-ops is better)

| Area | ResumeX Current | Career-Ops Approach | Action |
|------|----------------|---------------------|--------|
| Job Evaluation | Simple skills-match score (0-100) via `job_matcher.py` | 7-block A-G evaluation system | Replace with 7-block system |
| PDF Generation | Jinja2 templates → basic PDF via `pdf_generator` | Playwright-rendered ATS-optimized PDFs with keyword injection | Upgrade to Playwright + ATS rules, keep templates |
| Interview Prep | Basic LLM question generation | STAR+R story bank + company-specific intel | Replace entirely |

### Keep (resumex is better)

| Area | Why Keep |
|------|----------|
| Web UI (React SPA) | Accessible to all users, not just CLI |
| Authentication (Google OAuth + JWT) | Required for SaaS |
| Database (PostgreSQL + SQLAlchemy + Alembic) | Proper multi-tenant data |
| Payments (Stripe + Razorpay) | Monetization |
| Resume Builder (template UI + live preview) | No equivalent in career-ops |
| Design Transfer | Unique feature, no equivalent |
| Deterministic ATS Scoring (`ats_scorer.py`, 3.7k lines) | Fast, free, no LLM cost |
| Market Data Service (2.6k lines) | Structured salary/trend data |
| Multi-LLM Support (OpenAI + Groq + Anthropic) | Flexibility and fallbacks |
| Security (rate limiting, PII redaction, CORS, audit logging) | Production-grade |

### Add (new from career-ops)

| Area | Priority |
|------|----------|
| Portal Scanner (ATS API adapters) | High |
| Batch Evaluation (parallel via Celery) | High |
| Posting Legitimacy Check | High |
| Role Archetypes | High |
| Follow-Up Cadence Tracking | Medium |
| LinkedIn Outreach Drafting | Medium |
| Salary Negotiation Scripts | Medium |
| Pattern Analysis Dashboard | Medium |

---

## 3. Detailed Design

### 3.1 Job Evaluation System Overhaul

**Replaces:** `backend/app/services/job_matcher.py` (1.6k lines). The old `job_matcher.py` is deprecated — its simple skills-matching logic is superseded by Block B's deeper requirement-to-evidence mapping. Existing routes that call `job_matcher` will be updated to call the new evaluation service instead. The old file is kept temporarily for reference but removed once migration is verified.

**New service:** `backend/app/services/evaluation_service.py`

Produces a structured 7-block evaluation for each job:

**Block A — Role Summary:**
- Archetype detection from 6 types: Platform/Infra, Agentic/ML, Product Management, Solutions Architect, Field/Developer Engineer, Transformation
- Extracts: domain, function, seniority level, remote policy, team size
- One-liner summary
- Uses LLM classification with structured output

**Block B — Resume Match:**
- Maps each JD requirement to specific evidence in user's resume
- Gap analysis: hard blockers vs nice-to-haves
- Mitigation strategies for each gap
- Archetype-specific emphasis (e.g., FDE prioritizes delivery velocity)
- Replaces the old cosine-similarity scoring approach

**Block C — Level & Strategy:**
- Detects seniority mismatch (overqualified/underqualified)
- Generates positioning strategies
- "Sell senior experience without lying" concrete proof points
- "If downleveled" negotiation plan

**Block D — Compensation Intel:**
- Pulls from existing `market_data_service.py` (2.6k lines — kept as-is)
- Supplements with LLM web search for company-specific comp data
- Company comp reputation assessment

**Block E — Resume Personalization Plan:**
- Top 5 resume changes for this specific job
- Top 5 LinkedIn profile updates
- Keyword injection strategy (which keywords, where to place them)
- Feeds into the existing enhance flow

**Block F — Interview Prep:**
- 6-10 STAR+R stories tailored to this JD's requirements
- Stories auto-saved to user's story bank (see §3.3)
- Reflection column: what was learned (signals seniority)

**Block G — Posting Legitimacy:**
- Three tiers: ✅ High Confidence, ⚠️ Proceed with Caution, 🚩 Suspicious
- Signals checked: posting age, Apply button status, tech specificity, layoff news, reposting patterns, salary transparency
- Stored in evaluation, displayed on job cards

**Scoring:**
- New 1-5 scale (more nuanced than current A-F grade)
- 4.5+: Strong match, apply immediately
- 4.0-4.4: Good match, worth applying
- 3.5-3.9: Decent, apply only if specific reason
- Below 3.5: Not recommended
- Existing deterministic ATS score (0-100) from `ats_scorer.py` retained as a sub-component — fast and free

**New database models:**

```python
class JobEvaluation(Base):
    __tablename__ = "job_evaluations"
    id = Column(UUID, primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"))
    job_application_id = Column(UUID, ForeignKey("job_applications.id"), nullable=True)
    job_url = Column(String, nullable=True)
    job_title = Column(String)
    company = Column(String)
    jd_text = Column(Text)
    overall_score = Column(Float)  # 1-5 scale
    ats_score = Column(Integer)    # 0-100, from deterministic scorer
    block_a = Column(JSON)  # Role Summary
    block_b = Column(JSON)  # Resume Match
    block_c = Column(JSON)  # Level & Strategy
    block_d = Column(JSON)  # Compensation Intel
    block_e = Column(JSON)  # Personalization Plan
    block_f = Column(JSON)  # Interview Prep
    block_g = Column(JSON)  # Posting Legitimacy
    archetype = Column(String)  # Detected role archetype
    created_at = Column(DateTime, default=func.now())
```

**New routes:** `backend/app/routes/evaluation.py`
- `POST /api/evaluate` — Run full 7-block evaluation
- `GET /api/evaluate/{id}` — Get evaluation by ID
- `GET /api/evaluate/user/list` — List user's evaluations
- `POST /api/evaluate/batch` — Batch evaluate multiple jobs (queues to Celery)

---

### 3.2 ATS-Optimized PDF Generation

**Upgrades:** `backend/app/services/pdf_generator.py` and related template services

**Combined approach:** User-selected templates + ATS optimization layer.

**New service:** `backend/app/services/ats_pdf_generator.py`

**Pipeline:**
1. User selects a resume template (existing template system preserved)
2. `keyword_distributor.py` extracts 15-20 keywords from target JD
3. Keywords distributed into template sections:
   - Top 5 keywords → Professional Summary
   - Remaining keywords → first bullet per role + Skills section
   - Never invents experience — only reframes existing content
4. `archetype_framer.py` adjusts content based on detected archetype:
   - Summary tone (technical depth vs business impact vs delivery velocity)
   - Project selection (most relevant 3-4)
   - Bullet reordering by JD relevance
5. `ats_normalizer.py` applies ATS compliance:
   - Unicode normalization (em-dashes → hyphens, smart quotes → straight, zero-width chars stripped)
   - Single-column layout enforcement
   - UTF-8 selectable text only (no rasterized text)
   - No images/SVGs containing critical information
6. Playwright renders HTML → PDF
7. Auto-detect paper format (Letter vs A4) based on company location

**Font system:**
- Self-hosted WOFF2 fonts: Space Grotesk (headings, 600-700 weight) + DM Sans (body, 400-500 weight)
- Stored in `backend/app/static/fonts/`
- Professional, distinctive, ATS-parseable

**Tech change:** Add `playwright` Python package for server-side PDF rendering. Replaces Jinja2-only PDF generation but Jinja2 still used for HTML templating before Playwright renders.

**New files:**
- `backend/app/services/ats_pdf_generator.py` — Main PDF pipeline
- `backend/app/services/keyword_distributor.py` — JD keyword extraction and placement
- `backend/app/services/archetype_framer.py` — Archetype-aware content adjustment
- `backend/app/services/ats_normalizer.py` — Unicode and ATS compliance normalization
- `backend/app/static/fonts/` — Self-hosted font files

---

### 3.3 Interview Prep & Story Bank

**Replaces:** Current basic interview question generation

**A. STAR+R Story Bank**

New database model:

```python
class UserStory(Base):
    __tablename__ = "user_stories"
    id = Column(UUID, primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"))
    source_evaluation_id = Column(UUID, ForeignKey("job_evaluations.id"), nullable=True)
    situation = Column(Text)
    task = Column(Text)
    action = Column(Text)
    result = Column(Text)
    reflection = Column(Text)  # What was learned — signals seniority
    tags = Column(JSON)  # ["leadership", "cross-team", "python", "ml"]
    is_favorite = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
```

Behavior:
- After every job evaluation (Block F), STAR+R stories are auto-generated and stored
- Stories accumulate over time — more evaluations = richer story bank
- Users can edit, tag, favorite, and delete stories
- Stories are reused across interview preps

**B. Company-Specific Interview Intel**

New database model:

```python
class CompanyIntel(Base):
    __tablename__ = "company_intel"
    id = Column(UUID, primary_key=True)
    company_name = Column(String, index=True)
    process_overview = Column(JSON)  # Rounds, format, timeline
    common_questions = Column(JSON)  # From Glassdoor-style data
    culture_signals = Column(JSON)   # From engineering blogs
    known_quirks = Column(Text)
    sources = Column(JSON)  # Always cite, never fabricate
    last_updated = Column(DateTime, default=func.now())
```

Behavior:
- When user prepares for an interview, LLM + web search gathers company-specific intel
- Cached per company — reusable across users and evaluations
- Refreshed if data is older than 30 days

**C. Story-to-Question Matching**

New service: `backend/app/services/interview_prep_service.py`
- Takes a company + role + user's story bank
- Matches stored stories to likely interview questions
- Output: "For the behavioral round, use Story #3 (cross-team alignment) and Story #7 (technical mentoring)"

**New routes:** `backend/app/routes/interview_prep.py`
- `GET /api/interview-prep/stories` — List user's story bank
- `POST /api/interview-prep/stories` — Create/edit a story
- `DELETE /api/interview-prep/stories/{id}` — Delete a story
- `POST /api/interview-prep/company/{company}` — Get/refresh company intel
- `POST /api/interview-prep/prepare` — Generate matched prep for specific company+role

**Frontend:**
- New "Story Bank" page under dashboard
- Story cards with situation/task/action/result/reflection
- Tag filtering, favorites, search
- "Prepare for Interview" flow that shows matched stories + company intel

---

### 3.4 Application Tracking Overhaul

**Upgrades:** `backend/app/db/models.py` (JobApplication) and `backend/app/routes/jobs.py`

**A. Pipeline Inbox**

New database model:

```python
class PipelineItem(Base):
    __tablename__ = "pipeline_items"
    id = Column(UUID, primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"))
    url = Column(String, nullable=True)
    jd_text = Column(Text, nullable=True)
    company_name = Column(String, nullable=True)
    role_title = Column(String, nullable=True)
    source = Column(String)  # "manual", "portal_scanner", "active_jobs_db"
    status = Column(String, default="pending")  # pending, evaluating, evaluated, skipped
    evaluation_id = Column(UUID, ForeignKey("job_evaluations.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
```

Behavior:
- Users can bulk-add job URLs/JDs to their pipeline inbox
- Portal scanner results auto-feed into pipeline
- Users review inbox, select items to evaluate or skip
- Evaluated items link to their JobEvaluation

**B. Enhanced Application Status Workflow**

Updated status enum:
```
Discovered → Evaluated → Applied → Responded → Interview → Offer
                                       ↓
                                 Rejected / Discarded / Skipped
```

New statuses added: `DISCOVERED`, `EVALUATED`, `RESPONDED`, `DISCARDED`, `SKIPPED`

**C. Follow-Up Cadence**

New database model:

```python
class FollowUp(Base):
    __tablename__ = "follow_ups"
    id = Column(UUID, primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"))
    job_application_id = Column(UUID, ForeignKey("job_applications.id"))
    follow_up_type = Column(String)  # "post_apply", "post_interview", "post_offer"
    due_date = Column(Date)
    completed_at = Column(DateTime, nullable=True)
    dismissed = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
```

Cadence rules:
- 1 week after APPLIED → suggest follow-up
- 2 weeks after INTERVIEW → suggest check-in
- Customizable per user via settings

Dashboard widget: "3 applications need follow-up this week"

**D. Posting Legitimacy (Block G integration)**

Legitimacy data stored in `JobEvaluation.block_g` (see §3.1). Displayed as a badge on job cards:
- ✅ High Confidence (green badge)
- ⚠️ Proceed with Caution (yellow badge)
- 🚩 Suspicious (red badge)

**New routes:**
- `GET /api/pipeline` — List pipeline items
- `POST /api/pipeline` — Add items to pipeline (single or bulk)
- `PATCH /api/pipeline/{id}` — Update pipeline item status
- `GET /api/follow-ups` — List pending follow-ups
- `POST /api/follow-ups/{id}/complete` — Mark follow-up done
- `POST /api/follow-ups/{id}/dismiss` — Dismiss follow-up

---

### 3.5 Portal Scanner & Job Discovery

**New primary job discovery source.** Active Jobs DB (RapidAPI) becomes automatic fallback.

**New service:** `backend/app/services/portal_scanner/`

```
portal_scanner/
├── __init__.py
├── scanner.py           # Main orchestrator
├── adapters/
│   ├── __init__.py
│   ├── base.py          # Abstract adapter interface
│   ├── greenhouse.py    # Greenhouse API adapter
│   ├── ashby.py         # Ashby API adapter
│   ├── lever.py         # Lever API adapter
│   ├── bamboohr.py      # BambooHR API adapter
│   └── workday.py       # Workday GraphQL adapter
├── dedup.py             # URL hash + company+role deduplication
└── title_filter.py      # Positive/negative keyword + seniority filtering
```

**New database models:**

```python
class TrackedCompany(Base):
    __tablename__ = "tracked_companies"
    id = Column(UUID, primary_key=True)
    name = Column(String, unique=True)
    careers_url = Column(String)
    ats_type = Column(String)  # "greenhouse", "ashby", "lever", "bamboohr", "workday"
    api_endpoint = Column(String, nullable=True)
    is_default = Column(Boolean, default=False)  # Pre-loaded company
    created_at = Column(DateTime, default=func.now())

class UserCompanyWatch(Base):
    __tablename__ = "user_company_watches"
    user_id = Column(UUID, ForeignKey("users.id"), primary_key=True)
    company_id = Column(UUID, ForeignKey("tracked_companies.id"), primary_key=True)
    created_at = Column(DateTime, default=func.now())

class ScanHistory(Base):
    __tablename__ = "scan_history"
    id = Column(UUID, primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"))
    company_id = Column(UUID, ForeignKey("tracked_companies.id"))
    url_hash = Column(String, index=True)
    job_title = Column(String)
    scanned_at = Column(DateTime, default=func.now())
```

**Pre-loaded companies (~45+):**
Seeded from career-ops' portals.yml: Anthropic, OpenAI, Mistral, Cohere, Pinecone, LangChain, ElevenLabs, Deepgram, Retool, Airtable, Vercel, Temporal, Glean, Salesforce, Twilio, etc.

**Title Filtering:**
- Configurable per user: positive keywords, negative keywords, seniority boost
- Stored in `UserSettings` (extend existing model)

**Fallback logic:**
1. Portal Scanner runs against user's watched companies
2. If scanner returns < 5 results OR scanner fails → automatically query Active Jobs DB
3. Results merged, deduplicated, fed into Pipeline Inbox

**New routes:**
- `GET /api/scanner/companies` — List available companies
- `POST /api/scanner/companies/watch` — Add company to user's watchlist
- `DELETE /api/scanner/companies/watch/{id}` — Remove from watchlist
- `POST /api/scanner/scan` — Trigger scan for user's watched companies
- `GET /api/scanner/history` — Scan history

---

### 3.6 Pattern Analysis Dashboard

**New service:** `backend/app/services/pattern_analyzer.py`

Analyzes a user's application history to surface actionable insights:

**Metrics computed:**
- Success rate by role archetype ("You get 80% callbacks on Platform roles, only 20% on PM roles")
- Common rejection points ("Most rejections at phone screen for roles scoring 3.5-4.0")
- Archetype affinity ranking
- Score-to-outcome correlation
- Time-in-pipeline averages by status
- Company response rate

**Output structure:**
```python
{
    "total_applications": 45,
    "outcomes": {
        "interview": 12, "offer": 3, "rejected": 18, "pending": 12
    },
    "archetype_success": {
        "Platform/Infra": {"applied": 10, "interview": 6, "rate": 0.6},
        "Agentic/ML": {"applied": 8, "interview": 5, "rate": 0.625},
        ...
    },
    "rejection_patterns": [
        "70% of rejections happen at phone screen for roles scoring 3.5-4.0",
        "SA roles have 30% success vs 80% for FDE roles"
    ],
    "recommendations": [
        "Focus on Agentic/ML roles — 3x higher success rate",
        "Avoid PM roles — 0% callback rate across 5 applications"
    ]
}
```

**Frontend:** New "Insights" tab on dashboard with:
- Archetype success rate bar chart (Recharts)
- Rejection funnel visualization
- Recommendation cards
- Time trends (applications per week, success rate over time)

**New routes:**
- `GET /api/patterns/analysis` — Full pattern analysis
- `GET /api/patterns/recommendations` — Just the recommendations

---

### 3.7 Negotiation & Outreach

**A. Salary Negotiation Module**

New service: `backend/app/services/negotiation_service.py`

Inputs: evaluation (Block C + Block D data), user's compensation targets (from profile)

Outputs:
- Counter-offer framework with specific numbers based on market data
- Company-specific comp research (leverages `market_data_service.py`)
- Geographic discount pushback templates
- "If downleveled" negotiation plan (from Block C)
- Talking points for each negotiation scenario

Triggered when application status = INTERVIEW or OFFER.

**B. LinkedIn Outreach Service**

New service: `backend/app/services/outreach_service.py`

Inputs: company, role, user's resume/profile

Outputs:
- Suggested contact types to reach out to (hiring manager, team lead, recruiter)
- Personalized outreach message (1st touch)
- Follow-up message template
- Thank you / post-interview message

**New routes:**
- `POST /api/negotiation/prepare` — Generate negotiation prep for a specific application
- `POST /api/outreach/draft` — Generate outreach messages for a specific application

**Frontend:**
- "Negotiation Prep" section on job detail page (visible when status = Interview/Offer)
- "Draft Outreach" button on application cards → modal with generated messages

---

### 3.8 Role Archetypes

**New service:** `backend/app/services/archetype_service.py`

**6 archetypes** (from career-ops):

| Archetype | Focus | Resume Emphasis | Interview Focus |
|-----------|-------|-----------------|-----------------|
| Platform/Infra | Systems, scale, reliability | Uptime metrics, system design, scale numbers | System design, on-call, incident response |
| Agentic/ML | AI agents, LLM applications | Model metrics, agent architectures, research | ML system design, paper discussions |
| Product Management | Product strategy, roadmaps | Revenue impact, user growth, feature launches | Product sense, prioritization, metrics |
| Solutions Architect | Technical pre-sales, integration | Customer-facing projects, architecture decisions | Whiteboard design, customer scenarios |
| Field/Developer Engineer | Developer tools, enablement | Developer adoption metrics, docs, community | Live coding, tool demos, community building |
| Transformation | Org change, modernization | Before/after metrics, team scaling, process improvement | Change management, stakeholder alignment |

**Usage:**
- Block A of evaluation detects archetype
- Archetype influences all subsequent blocks (resume framing, interview prep, scoring emphasis)
- User profile stores preferred archetypes for better job matching
- Pattern analysis tracks success rates per archetype

**Database addition:**
- Add `preferred_archetypes` (JSON) to `UserSettings` model

---

### 3.9 Code Quality & CI/CD Upgrades

**A. Pipeline Health Checks**

New service: `backend/app/services/health_checker.py`

Validations:
- All application statuses are canonical
- No orphaned evaluations (evaluation exists but application deleted)
- Story bank entries reference valid evaluations
- No duplicate applications (same company+role per user)
- All tracked companies have valid API endpoints
- Follow-up dates are in the future or completed
- Pipeline items have either URL or JD text

Runs:
- Periodic Celery beat task (daily)
- On-demand via admin endpoint: `GET /api/admin/health-check`

**B. CI/CD Workflows** (new GitHub Actions)

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `codeql.yml` | Push + weekly schedule | Security scanning |
| `dependency-review.yml` | PRs | Flag risky transitive deps |
| `sbom.yml` | Release | Software Bill of Materials |
| `labeler.yml` | PRs | Risk-based auto-labeling |
| `stale.yml` | Schedule | Auto-close inactive issues |

**C. Test Coverage**

New test files for each new service:
- `tests/test_evaluation_service.py`
- `tests/test_portal_scanner.py`
- `tests/test_pattern_analyzer.py`
- `tests/test_story_bank.py`
- `tests/test_interview_prep.py`
- `tests/test_health_checker.py`
- `tests/test_ats_pdf_generator.py`

Integration tests with mocked LLM responses for the evaluation pipeline.

**D. Data Contract**

New file: `DATA_CONTRACT.md` documenting:
- All database models and relationships
- API request/response schemas (Pydantic models)
- User-owned vs system-generated data
- Migration strategy for schema changes
- Backward compatibility guarantees

---

## 4. New Database Models Summary

| Model | Purpose | Key Fields |
|-------|---------|------------|
| `JobEvaluation` | 7-block evaluation results | blocks A-G as JSON, overall_score, ats_score, archetype |
| `UserStory` | STAR+R story bank | situation, task, action, result, reflection, tags |
| `CompanyIntel` | Cached company interview intel | process_overview, common_questions, culture_signals |
| `PipelineItem` | Job discovery inbox | url, jd_text, source, status |
| `FollowUp` | Follow-up reminders | job_application_id, due_date, follow_up_type |
| `TrackedCompany` | Companies for portal scanning | name, ats_type, api_endpoint |
| `UserCompanyWatch` | User ↔ company watchlist (M2M) | user_id, company_id |
| `ScanHistory` | Dedup for portal scanning | url_hash, company_id |

**Modified models:**
- `JobApplication` — add statuses: DISCOVERED, EVALUATED, RESPONDED, DISCARDED, SKIPPED
- `UserSettings` — add `preferred_archetypes` (JSON), `title_filter_positive` (JSON), `title_filter_negative` (JSON)

---

## 5. New API Routes Summary

| Route Group | Endpoints | Count |
|-------------|-----------|-------|
| `/api/evaluate` | Full evaluation, batch, list, get by ID | 4 |
| `/api/pipeline` | List, add (bulk), update status | 3 |
| `/api/scanner` | Companies, watchlist CRUD, trigger scan, history | 5 |
| `/api/interview-prep` | Stories CRUD, company intel, prepare | 5 |
| `/api/follow-ups` | List, complete, dismiss | 3 |
| `/api/patterns` | Full analysis, recommendations | 2 |
| `/api/negotiation` | Prepare negotiation | 1 |
| `/api/outreach` | Draft outreach messages | 1 |
| `/api/admin` | Health check | 1 |
| **Total new endpoints** | | **25** |

---

## 6. New Frontend Pages/Components Summary

| Page/Component | Location | Description |
|----------------|----------|-------------|
| Evaluation Detail Page | `/evaluation/:id` | Shows all 7 blocks with expandable sections |
| Pipeline Inbox Page | `/pipeline` | List of discovered jobs, bulk actions |
| Story Bank Page | `/stories` | STAR+R stories with tag filtering |
| Interview Prep Page | `/interview-prep/:company` | Company intel + matched stories |
| Pattern Analysis Page | `/insights` | Charts + recommendations |
| Portal Scanner Settings | `/settings/scanner` | Company watchlist, title filters |
| Negotiation Prep Modal | On job detail page | Counter-offer framework |
| Outreach Draft Modal | On application cards | LinkedIn message drafts |
| Follow-Up Widget | Dashboard sidebar | "N apps need follow-up" |
| Legitimacy Badge | Job cards everywhere | Green/yellow/red indicator |

---

## 7. New Dependencies

**Backend (Python):**
- `playwright` — Server-side PDF rendering
- No other new deps — Celery, Redis already in requirements.txt

**Frontend (npm):**
- No new deps expected — Recharts, Lucide, Tailwind already available

**Fonts:**
- `space-grotesk-latin.woff2`, `space-grotesk-latin-ext.woff2`
- `dm-sans-latin.woff2`, `dm-sans-latin-ext.woff2`

---

## 8. Implementation Phases

### Phase 1: Foundation (Core infrastructure)
- Database migrations for all new models
- Role archetype service
- Evaluation service (7-block system)
- Update existing job matcher to use new evaluation

### Phase 2: Discovery & Tracking
- Portal scanner with ATS API adapters
- Pipeline inbox (backend + frontend)
- Enhanced application status workflow
- Follow-up cadence tracking

### Phase 3: PDF & Resume
- ATS PDF generator (Playwright-based)
- Keyword distributor
- Archetype framer
- ATS normalizer
- Integrate with existing template system

### Phase 4: Interview & Career
- STAR+R story bank (backend + frontend)
- Company intel service
- Story-to-question matching
- Interview prep page

### Phase 5: Analytics & Outreach
- Pattern analysis service + dashboard
- Negotiation service
- Outreach service
- Insights frontend page

### Phase 6: Quality & Polish
- Health checker service
- CI/CD workflows (CodeQL, SBOM, labeler, etc.)
- Data contract documentation
- Expanded test coverage
- Frontend polish and integration testing

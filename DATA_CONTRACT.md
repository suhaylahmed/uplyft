# Data Contract — ResumeX Career Ops Migration

This document defines the data models, API endpoints, and ownership rules introduced by the Career Ops migration.

---

## New Database Models

| Model | Table | Owner | Description |
|-------|-------|-------|-------------|
| `JobEvaluation` | `job_evaluations` | User | AI-scored job evaluation with archetype blocks A–G. Optionally linked to a `JobApplication`. |
| `UserStory` | `user_stories` | User | STAR-format interview stories. Optionally sourced from an evaluation. |
| `CompanyIntel` | `company_intel` | System | Cached company interview intelligence (process, culture, common questions). |
| `PipelineItem` | `pipeline_items` | User | Pre-application pipeline — URLs or JD text awaiting evaluation. |
| `FollowUp` | `follow_ups` | User | Scheduled follow-up reminders tied to a `JobApplication`. |
| `TrackedCompany` | `tracked_companies` | System | Company career page registry for the portal scanner. |
| `ScanHistory` | `scan_history` | User | Per-user log of previously scanned job postings (deduplication). |

### New Enums

| Enum | Values |
|------|--------|
| `EvaluationArchetype` | PLATFORM_INFRA, AGENTIC_ML, PRODUCT_MANAGEMENT, SOLUTIONS_ARCHITECT, FIELD_DEVELOPER_ENGINEER, TRANSFORMATION |
| `PipelineStatus` | PENDING, EVALUATING, EVALUATED, SKIPPED |
| `LegitimacyTier` | HIGH_CONFIDENCE, PROCEED_WITH_CAUTION, SUSPICIOUS |
| `FollowUpType` | POST_APPLY, POST_INTERVIEW, POST_OFFER, CUSTOM |
| `ATSType` | GREENHOUSE, ASHBY, LEVER, BAMBOOHR, WORKDAY, UNKNOWN |

### Key Relationships

- `JobEvaluation` → `JobApplication` (optional, many-to-one)
- `UserStory` → `JobEvaluation` (optional, many-to-one via `source_evaluation_id`)
- `PipelineItem` → `JobEvaluation` (optional, one-to-one via `evaluation_id`)
- `FollowUp` → `JobApplication` (required, many-to-one)
- `ScanHistory` → `TrackedCompany` (required, many-to-one)
- `User` ↔ `TrackedCompany` (many-to-many via `user_company_watches`)

---

## New API Endpoints

### Evaluation (`/api/evaluation`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/` | Run a new job evaluation |
| GET | `/user/list` | List user's evaluations |
| GET | `/{evaluation_id}` | Get evaluation detail |

### Pipeline (`/api/pipeline`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List pipeline items |
| POST | `/` | Add single pipeline item |
| POST | `/bulk` | Bulk-add pipeline items |
| PATCH | `/{item_id}` | Update pipeline item |
| DELETE | `/{item_id}` | Remove pipeline item |

### Follow-Ups (`/api/follow-ups`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List pending follow-ups |
| POST | `/{follow_up_id}/complete` | Mark follow-up completed |
| POST | `/{follow_up_id}/dismiss` | Dismiss follow-up |

### Portal Scanner (`/api/scanner`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/companies` | List tracked companies |
| POST | `/companies` | Add tracked company |
| POST | `/companies/{company_id}/watch` | Watch a company |
| DELETE | `/companies/{company_id}/watch` | Unwatch a company |
| POST | `/scan` | Run a scan for a company |
| GET | `/history` | Get scan history |
| POST | `/seed` | Seed default companies |

### Interview Prep (`/api/interview-prep`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/stories` | List user stories |
| POST | `/stories` | Create story |
| PUT | `/stories/{story_id}` | Update story |
| DELETE | `/stories/{story_id}` | Delete story |
| GET | `/stories/{story_id}/toggle-favorite` | Toggle favorite |
| POST | `/company/{company}` | Get company intel |
| POST | `/prepare` | Generate interview prep |

### Patterns (`/api/patterns`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/analysis` | Get pattern analysis |
| GET | `/recommendations` | Get recommendations |

### Negotiation (`/api/negotiation`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/prepare` | Generate negotiation strategy |

### Outreach (`/api/outreach`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/draft` | Draft outreach message |

---

## Data Ownership

- **User-owned data**: JobEvaluation, UserStory, PipelineItem, FollowUp, ScanHistory — always scoped by `user_id`, deleted on cascade.
- **System-generated data**: CompanyIntel (shared cache, no user FK), TrackedCompany (shared registry).

---

## Migration Strategy

1. All new tables are additive — zero changes to existing tables.
2. Alembic migrations run via `alembic upgrade head`.
3. New `ApplicationStatus` enum values (DISCOVERED, EVALUATED, SCREENING, DISCARDED, SKIPPED) extend the existing enum without breaking current data.
4. Foreign keys use `SET NULL` on delete for optional links, `CASCADE` for required links.
5. Indexes on `user_id` columns for all user-owned tables ensure query performance.

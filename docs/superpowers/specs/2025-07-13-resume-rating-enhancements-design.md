# Resume Rating Enhancements — Design Specification

## Overview

Three enhancements to the ResumeX `/resume-rating` feature:
1. **Projects Scoring** — Add a Projects sub-factor to Content Quality
2. **ATS Keyword Modernization** — Update all 47 role keyword lists + 42 KB reports to 2024-2025 standards
3. **Industry-Specific Missing Keywords** — Ensure missing keywords are 100% role-filtered with a visible role label

## Architecture

**Backend:** Python/FastAPI. Scoring pipeline: `analyze.py` endpoint → `RatingService.analyze()` → parallel market data + AI feedback → `_build_result()` → response.

**Frontend:** React with Tailwind CSS. Rating results displayed in tabbed interface (Overview, Keywords, Career Insights, etc.)

**LLM Client:** `OpenAIClient` wrapping OpenAI SDK. **Model policy:** `gpt-4o` for all scoring/evaluation calls. `gpt-4o-mini` ONLY for resume parsing fallback.

---

## Change 1: Projects as Content Quality Sub-Factor

### Problem
Content Quality scoring evaluates 5 criteria (Writing Quality, Bullet Strength, Metrics, Structure, Grammar) but ignores whether the resume includes a Projects section — a critical signal for many technical and creative roles.

### Design

#### 1.1 Projects Detection
- Reuse `SECTION_HEADERS["projects"]` from `ats_scorer.py` (7 variants: "projects", "personal projects", "project experience", "key projects", "notable projects", "project work", "portfolio")
- Extract project entries from the detected section using regex (title + description blocks)
- Store extracted projects as `List[Dict]` with keys: `title`, `description`

#### 1.2 LLM Project Evaluation
- For each extracted project (max 6 to avoid excessive API calls), send to LLM via existing `OpenAIClient(model="gpt-4o")`:
  - Input: project title + description
  - Output JSON: `{ "level": "beginner|intermediate|advanced", "difficulty": 1-10, "required_skills": ["skill1", "skill2", ...] }`
- Batch all projects into a single LLM prompt (cheaper and faster than individual calls)
- Add 15-second timeout; if LLM fails, fall back to deterministic scoring

#### 1.3 Content Quality Integration
- Add 6th criterion to `build_content_quality_scoring_prompt()`: **Projects Quality (0-15)**
  - 12-15: Multiple projects with clear descriptions, relevant tech stack, measurable outcomes
  - 8-11: Projects present with decent descriptions
  - 4-7: Projects section exists but thin/vague
  - 0-3: No projects section at all
- Reduce **Structure & Completeness** from 0-20 to 0-15 (total stays at 100)
- Deterministic fallback in `_compute_content_quality_score()`:
  - No projects section detected: 0/15
  - 1-2 projects with short descriptions: 5/15
  - 3+ projects or projects with detailed descriptions: 10/15
  - Projects with metrics/outcomes: 12-15/15

#### 1.4 Cross-Reference Missing Keywords
- After LLM returns `required_skills` for each project, compare against resume text
- Skills NOT found in resume → append to Missing ATS Keywords with:
  - `priority: "Medium"`
  - `frequency: "Project-based: {project_title}"`
- Deduplicate against existing missing keywords list

#### 1.5 API Response
- Add `projects_evaluation` field to response (or embed in existing `content_penalties`):
  ```json
  {
    "projects_score": 12,
    "projects_max": 15,
    "projects_found": 3,
    "projects": [
      {
        "title": "E-commerce Platform",
        "level": "intermediate",
        "difficulty": 6,
        "required_skills": ["React", "Node.js", "PostgreSQL"]
      }
    ]
  }
  ```

#### 1.6 Frontend Display
- In the Score Overview tab, show Projects as a labeled sub-factor under Content Quality
- Small badge: "Projects: 12/15" with color coding (green/yellow/red)
- If no projects: show amber warning "No projects section detected (-15 pts)"

---

## Change 2: ATS Keyword Modernization (2024-2025)

### Problem
Current `INDUSTRY_KEYWORDS` may contain outdated or generic keywords that don't reflect the current job market.

### Design

#### 2.1 Research Phase
- Use `web_search` to research current 2024-2025 skills for each of the 47 specific role buckets
- For each role, identify:
  - **Critical** (20 keywords): Must-have skills that appear in 70%+ of job postings
  - **High** (20 keywords): Commonly requested skills appearing in 40-70% of postings
  - **Emerging** (10 keywords): Trending skills that are growing in demand

#### 2.2 ats_scorer.py Updates
- Replace all keyword lists in `INDUSTRY_KEYWORDS` with verified 2024-2025 data
- Keep the same structure: `{ "critical": [...], "high": [...], "emerging": [...] }`
- Also update legacy broad buckets (14) to reflect aggregated modern keywords

#### 2.3 Knowledge Base Updates
- Update the "Required Skills 2026" section in all 42 `backend/knowledge_base/documents/job_market/*.md` files
- Align "Must Have" with critical + high keywords, "Emerging" with emerging keywords
- After updates, rebuild the knowledge base index

#### 2.4 Validation
- Verify no duplicate keywords within a single role bucket
- Verify each bucket still has exactly 20/20/10 keywords (critical/high/emerging)
- Run existing ATS scorer tests to ensure nothing breaks

---

## Change 3: Industry-Specific Missing Keywords with Role Label

### Problem
Missing keywords must be exclusively drawn from the user's selected role/industry — zero cross-contamination.

### Design

#### 3.1 Verify Existing Pipeline
The previous commit (7ae9db5a) added:
- `USER_INDUSTRY_TO_BUCKET` mapping
- `target_industry` threading through `_build_result()` → `_build_keywords_analysis()` → `_deterministic_role_keyword_benchmark()`

Verify this works end-to-end: when user selects "Technology" industry, missing keywords come ONLY from the "software" bucket + the role's specific bucket.

#### 3.2 Add Role Label to UI
- In `renderKeywordsTab()` (ResumeRating.jsx), add a header above missing keywords:
  ```
  "Missing Keywords — Based on: {inferred_role}"
  ```
- Source the role from `results.marketTrends.inferred_role` (already available in response)
- Style as a small badge/label with briefcase icon

#### 3.3 Strict Filtering
- In `_deterministic_role_keyword_benchmark()`, ensure:
  - Only the matched role bucket's keywords are included
  - Only the user's selected industry bucket's keywords are overlaid
  - NO "default" bucket keywords leak in when a specific role is detected
  - Deduplication happens AFTER both sources are merged

---

## Model Policy Change

### Current (broken)
- `OpenAIClient.__init__()` defaults to `resume_parse_model` (gpt-4o-mini) when no model is passed
- This means ALL services (scoring, enhancing, tailoring, matching) accidentally use gpt-4o-mini
- `rating_service.py` also explicitly passes `model="gpt-4o-mini"` at lines 223, 2042, 2108

### Root Fix
**Change `OpenAIClient.__init__()`** to default to `openai_model` (gpt-4o) instead of `resume_parse_model`:
```python
if model:
    self.model = model
else:
    self.model = getattr(self.settings, "openai_model", "gpt-4o")
```

### New Policy
- **gpt-4o** for ALL non-parsing LLM calls (default when no model is passed):
  - Content quality scoring, Skills scoring, Qualitative feedback
  - Project evaluation (new), Resume enhancing, Resume tailoring
  - Job matching, Career outlook, Market data
- **gpt-4o-mini** ONLY for:
  - Resume text parsing (`text_resume_parser.py` — already explicitly passes `parse_model`)
  - Any explicit fallback parsing

### Files to Change
- `backend/app/services/openai_client.py`: Fix default model priority in `__init__()`
- `backend/app/services/rating_service.py`: Lines 223, 2042, 2108 — remove explicit `model="gpt-4o-mini"` (default is now gpt-4o)

---

## Files Modified

| File | Changes |
|------|---------|
| `backend/app/services/openai_client.py` | Fix default model to gpt-4o; gpt-4o-mini only for explicit parse calls |
| `backend/app/services/ats_scorer.py` | Replace all INDUSTRY_KEYWORDS with 2024-2025 verified keywords |
| `backend/app/services/rating_service.py` | Add projects detection/evaluation, update model to gpt-4o, add projects_evaluation to response |
| `backend/app/services/prompt_builder.py` | Add Projects Quality criterion to content scoring prompt, add project evaluation prompt |
| `backend/app/schemas/models.py` | Add ProjectEvaluation model, add projects_evaluation field to ResumeRatingResult |
| `frontend/src/components/ResumeRating.jsx` | Show role label in Keywords tab, show Projects sub-factor in Content Quality |
| `backend/knowledge_base/documents/job_market/*.md` (42 files) | Update Required Skills sections |

## Edge Cases

- **No projects section**: Score 0/15 in Content Quality, no project-based missing keywords
- **Projects with no descriptions**: Score 2-4/15, skip LLM evaluation for those
- **LLM timeout for project eval**: Fall back to deterministic scoring (count + description length)
- **Ambiguous role detection**: Already handled by `_infer_industry_bucket()` weighted scoring — falls back to "default" bucket, which now also gets updated keywords
- **User selects industry but role maps to different bucket**: Both buckets' keywords are merged (existing overlay logic)

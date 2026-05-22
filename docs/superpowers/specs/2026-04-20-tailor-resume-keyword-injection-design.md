# Tailor Resume: Keyword Injection & Skill Selection Design

**Date**: 2026-04-20  
**Status**: Draft  
**Problem**: Resume tailoring produces only 0-2% match score improvement because:
1. Single LLM call does analysis + rewrite together without strategic keyword placement
2. False positives in missing skills (skills already present in resume flagged as missing)
3. No user validation of which skills they actually possess
4. Keywords are not strategically distributed across Skills section and project descriptions

---

## Solution: Two-Phase Tailoring Pipeline

### Architecture Overview

```
User uploads resume + JD
        │
        ▼
┌─────────────────────────┐
│  Phase 1: Analysis      │  GPT-4o
│  (existing flow, fixed) │
│  - Match score          │
│  - Matched skills       │
│  - Missing skills       │
│  - Gap analysis         │
│  - ATS keywords         │
│  NO resume_rewrite yet  │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│  Post-Processing        │  Server-side (no LLM)
│  - Validate missing     │
│    skills against actual │
│    resume text           │
│  - Remove false positives│
│  - Categorize keywords  │
│  - Identify project     │
│    relevance hints      │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│  Skill Selection Modal  │  Frontend (inline popup)
│  - Shows verified       │
│    missing keywords     │
│  - Grouped by category  │
│  - User selects skills  │
│    they actually have   │
│  - "Let AI Decide" btn  │
│  - Enhancement mode     │
│    selector             │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│  Phase 2: Tailoring     │  GPT-4o
│  - Inject selected      │
│    keywords into Skills  │
│  - Enhance project      │
│    descriptions         │
│  - Mode: keywords_only  │
│    OR full_enhancement   │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│  Results Page           │
│  - Tailored resume      │
│  - Match score          │
│  - Improvements list    │
│  - Cover letter         │
└─────────────────────────┘
```

---

## Phase 1: Analysis (Modified Existing Flow)

### Changes to Current Flow

The existing `/api/analyze` endpoint stays mostly the same but:

1. **Remove `resume_rewrite` from initial response** — it will no longer be generated in Phase 1. The prompt will be modified to skip the rewrite (saves tokens + faster response).
2. **Add `keyword_categories` to response** — categorized missing keywords for the popup.
3. **Fix false-positive detection** — add server-side post-processing that cross-references `missing_skills` against actual resume text using substring/fuzzy matching.

### False-Positive Fix

The LLM sometimes flags "JavaScript" as missing even when it's clearly in the resume. Fix:

```python
def validate_missing_skills(missing_skills: list, resume_text: str) -> list:
    """Remove skills from missing list that are actually present in resume."""
    resume_lower = resume_text.lower()
    validated = []
    for skill in missing_skills:
        skill_lower = skill.lower().strip()
        # Direct match
        if skill_lower in resume_lower:
            continue
        # Common variations (e.g., "Node.js" vs "NodeJS" vs "Node")
        variations = generate_skill_variations(skill_lower)
        if any(v in resume_lower for v in variations):
            continue
        validated.append(skill)
    return validated
```

### Keyword Categorization

After validation, categorize missing skills for the popup:

```python
def categorize_keywords(keywords: list, jd_text: str) -> dict:
    """Group keywords into categories for the selection UI."""
    # Use the existing JDTermClassifier + simple heuristics
    return {
        "technical_skills": [...],      # Languages, frameworks
        "tools_platforms": [...],       # Docker, AWS, etc.
        "methodologies": [...],         # Agile, CI/CD, etc.
        "domain_knowledge": [...],      # Industry-specific
        "soft_skills": [...],           # Leadership, etc (if in JD)
    }
```

---

## Skill Selection Modal (Frontend)

### Component: `SkillSelectionModal`

Appears as an inline modal overlay immediately after Phase 1 analysis completes.

### UI Structure

```
┌──────────────────────────────────────────────────┐
│  🎯 Boost Your Match Score                       │
│                                                  │
│  We found X keywords from the job description    │
│  missing from your resume. Select the skills     │
│  you actually have — we'll add them to your      │
│  resume intelligently.                           │
│                                                  │
│  ┌────────────────────────────────────────────┐  │
│  │ Technical Skills               [Select All]│  │
│  │ ☐ TypeScript     ☐ GraphQL                 │  │
│  │ ☐ Redis          ☐ PostgreSQL              │  │
│  └────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────┐  │
│  │ Tools & Platforms              [Select All]│  │
│  │ ☐ Docker         ☐ Kubernetes              │  │
│  │ ☐ AWS Lambda     ☐ Terraform               │  │
│  └────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────┐  │
│  │ Methodologies                  [Select All]│  │
│  │ ☐ CI/CD          ☐ Microservices           │  │
│  │ ☐ Test-Driven Development                  │  │
│  └────────────────────────────────────────────┘  │
│                                                  │
│  ── Enhancement Mode ──────────────────────────  │
│  ○ Keywords & Grammar Only (preserves voice)     │
│  ○ Full Enhancement (STAR method + metrics)      │
│                                                  │
│  [🤖 Let AI Decide]  [✨ Tailor My Resume]      │
│                                                  │
│  ── or ──                                        │
│  [Skip — show results without tailoring]         │
└──────────────────────────────────────────────────┘
```

### "Let AI Decide" Behavior

When user clicks "Let AI Decide":
- Sends the full resume text + all missing keywords to GPT-4o
- GPT-4o returns which keywords the user likely possesses based on:
  - Skills explicitly listed
  - Technologies used in projects
  - Tools implied by work experience
  - Related skills (has React → likely has JavaScript)
- Auto-checks those keywords in the UI
- User can still modify the selection before proceeding

### Skip Option

If user clicks "Skip", show results as-is (match score, gap analysis, etc.) but without a tailored resume. They can always come back and trigger the keyword injection later via a "Boost Score" button in the results.

---

## Phase 2: Keyword Injection Endpoint

### New Endpoint: `POST /api/analyze/tailor-with-keywords`

```python
class TailorWithKeywordsRequest(BaseModel):
    resume_file: UploadFile         # Original resume
    job_description: str            # Full JD text
    selected_keywords: List[str]    # User-selected keywords to inject
    enhancement_mode: str           # "keywords_grammar" or "full"
    # Context from Phase 1 (avoids re-analysis)
    matched_skills: List[str]       # From Phase 1
    match_score: int                # From Phase 1
```

### Prompt Design: `build_jd_keyword_injection_prompt`

A new prompt template that:

1. **Receives** the resume + selected keywords + JD context
2. **Analyzes projects** in the resume to identify where keywords naturally fit
3. **Injects keywords** into:
   - Skills section (categorized, comma-separated)
   - Project descriptions (only where genuinely relevant)
   - Experience bullets (where technology was implicitly used)
4. **Mode-dependent behavior**:
   - `keywords_grammar`: Minimal changes — only inject keywords + fix grammar
   - `full`: Full STAR-method enhancement + keyword injection (reuses existing `build_resume_enhancement_prompt` logic)

### Project Analysis in Prompt

The prompt will include explicit instructions to:

```
PHASE 1: PROJECT ANALYSIS
For each project in the resume, identify:
- What technologies/tools are clearly being used
- Which of the SELECTED KEYWORDS relate to this project
- Where keywords can be naturally woven in

Example:
Project: "E-commerce Platform"
- Uses React, Node.js, MongoDB
- Selected keyword "RESTful APIs" → add to description: "Built RESTful APIs with Node.js..."
- Selected keyword "State Management" → add: "...implemented state management with Redux..."

ONLY add a keyword to a project if it's genuinely relevant to what the project does.
```

### Response Schema

```json
{
  "tailored_resume": "<complete resume with keywords injected>",
  "keywords_added": [
    {
      "keyword": "Docker",
      "location": "Skills > Tools & Platforms",
      "context": "Added to skills section under Tools"
    },
    {
      "keyword": "Microservices",
      "location": "Experience > Company X > Bullet 3",
      "context": "Woven into existing architecture description"
    },
    {
      "keyword": "CI/CD",
      "location": "Projects > E-commerce Platform",
      "context": "Added deployment pipeline mention to project description"
    }
  ],
  "keywords_skipped": [
    {
      "keyword": "Rust",
      "reason": "No evidence of Rust usage in resume"
    }
  ],
  "project_enhancements": [
    {
      "project_name": "E-commerce Platform",
      "keywords_added": ["RESTful APIs", "State Management"],
      "original_description": "...",
      "enhanced_description": "..."
    }
  ],
  "estimated_new_match_score": 75,
  "improvements_summary": "Added 8 keywords across Skills, 3 project descriptions, and 2 experience bullets"
}
```

---

## False-Positive Prevention: Skill Variation Matching

```python
SKILL_ALIASES = {
    "javascript": ["js", "ecmascript", "es6", "es2015+"],
    "typescript": ["ts"],
    "node.js": ["nodejs", "node"],
    "react": ["reactjs", "react.js"],
    "python": ["python3", "py"],
    "postgresql": ["postgres", "psql"],
    "kubernetes": ["k8s"],
    "continuous integration": ["ci", "ci/cd"],
    "amazon web services": ["aws"],
    "google cloud platform": ["gcp"],
    "machine learning": ["ml"],
    "artificial intelligence": ["ai"],
    # ... extend as needed
}

def generate_skill_variations(skill: str) -> list:
    """Generate common variations of a skill name for matching."""
    variations = [skill]
    # Check alias map
    for canonical, aliases in SKILL_ALIASES.items():
        if skill == canonical or skill in aliases:
            variations.extend([canonical] + aliases)
    # Handle dots, hyphens, spaces
    variations.append(skill.replace(".", ""))
    variations.append(skill.replace("-", " "))
    variations.append(skill.replace(" ", "-"))
    return list(set(variations))
```

---

## "Let AI Decide" Endpoint

### New Endpoint: `POST /api/analyze/auto-select-keywords`

Small, fast call to GPT-4o that takes resume text + missing keywords and returns which ones the user likely has.

```python
class AutoSelectRequest(BaseModel):
    resume_text: str
    missing_keywords: List[str]

class AutoSelectResponse(BaseModel):
    selected_keywords: List[str]
    reasoning: Dict[str, str]  # keyword → why AI thinks user has it
```

Prompt:
```
Given this resume and these keywords that are missing from it,
identify which keywords the candidate LIKELY possesses based on:
1. Related skills (has React → likely has JavaScript, JSX, Virtual DOM)
2. Technologies used in projects
3. Implied skills from work experience
4. Industry standard skills for their role

ONLY select keywords the candidate genuinely appears to have.
Do NOT select keywords with no connection to their background.
```

---

## Frontend Data Flow

```
DemoSection.jsx
├── handleAnalyze() → Phase 1 API call
│   └── On success:
│       ├── Store analysis results (match_score, skills, gap_analysis)
│       ├── Show SkillSelectionModal (automatically)
│       └── Do NOT show resumeRewrite yet
│
├── SkillSelectionModal
│   ├── Displays categorized missing keywords
│   ├── "Let AI Decide" → calls /api/analyze/auto-select-keywords
│   ├── Enhancement mode radio buttons
│   ├── "Tailor My Resume" → calls Phase 2
│   └── "Skip" → shows results without tailored resume
│
├── handleTailorWithKeywords() → Phase 2 API call
│   └── On success:
│       ├── Close modal
│       ├── Update results with tailored resume
│       └── Show full results dashboard
│
└── Results Dashboard (existing)
    ├── MatchScore
    ├── SkillChips (matched/missing)
    ├── ResumePreview (now shows the keyword-injected version)
    ├── CoverLetterPreview
    └── InterviewQuestions
```

---

## Credit Usage

- Phase 1 (Analysis): Uses existing `AI_REVIEW` credits (unchanged)
- Phase 2 (Tailoring): Uses existing `TAILOR_TO_JD` credits
- Auto-select keywords: Free (lightweight call, no separate credit charge)

---

## Files to Create/Modify

### Backend
| File | Action | Description |
|------|--------|-------------|
| `app/routes/analyze.py` | Modify | Add `tailor-with-keywords` endpoint, modify Phase 1 to skip resume_rewrite, add `auto-select-keywords` endpoint |
| `app/services/prompt_builder.py` | Modify | Add `build_jd_keyword_injection_prompt()`, add `build_auto_select_prompt()` |
| `app/services/skill_validator.py` | Create | False-positive validation + skill variations + keyword categorization |
| `app/services/matcher.py` | Modify | Use `skill_validator` in `_parse_response()` to filter false positives |
| `app/schemas/models.py` | Modify | Add request/response schemas for new endpoints |

### Frontend
| File | Action | Description |
|------|--------|-------------|
| `src/components/SkillSelectionModal.jsx` | Create | Keyword selection popup with categories, checkboxes, mode selector |
| `src/components/DemoSection.jsx` | Modify | Add modal state, intercept after analysis, handle Phase 2 flow |
| `src/api/analyze.js` | Modify | Add `tailorWithKeywords()` and `autoSelectKeywords()` API functions |

---

## Edge Cases

1. **No missing keywords found** → Skip the modal, show results directly with a message "Your resume already covers the key requirements!"
2. **User selects 0 keywords** → Disable "Tailor My Resume" button, show hint "Select at least one skill"
3. **All keywords are false positives** → Same as #1
4. **Phase 2 fails** → Show error toast, keep Phase 1 results visible, allow retry
5. **"Let AI Decide" returns 0 selections** → Show message "AI couldn't find strong matches. Select manually or skip."

---

## Success Metrics

- Match score improvement after tailoring should be **15-40%** (vs current 0-2%)
- False positive rate in missing skills should drop from ~15% to <2%
- User satisfaction: resume contains only skills they actually have (zero hallucination)

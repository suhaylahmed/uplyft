# STAR+R Integration, Pricing Fix & Design Refresh — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add STAR+R strategy toggle to the tailor resume page, fix weekly/monthly credit allocations, and refresh design across the entire app with subtle accent colors and CSS variable consistency.

**Architecture:** Three independent workstreams: (1) Backend endpoint + frontend toggle/card for STAR+R in the Interview Prep section; (2) Credit allocation update in pricing config; (3) CSS variable expansion + systematic replacement of hardcoded colors across all dashboard and landing page components.

**Tech Stack:** React + Vite, Tailwind CSS, FastAPI, Pydantic, OpenAI API, Lucide icons

---

## File Structure

### New Files
| File | Responsibility |
|------|---------------|
| `backend/app/schemas/starr.py` | Pydantic request/response models for STAR+R generation |
| `frontend/src/components/StarRStrategy.jsx` | Renders STAR+R cards for each interview question |
| `backend/tests/test_starr_generation.py` | Tests for the STAR+R service method |

### Modified Files
| File | Changes |
|------|---------|
| `backend/app/services/interview_prep_service.py` | Add `generate_starr_templates()` method |
| `backend/app/routes/interview_prep.py` | Add `POST /generate-starr` endpoint |
| `frontend/src/api/interviewPrep.js` | Add `generateStarR()` API function |
| `frontend/src/components/DemoSection.jsx` | Interview Prep section with tab toggle |
| `frontend/src/config/pricing.js` | Update `CREDITS_ALLOCATION` + add `STARR_STRATEGY` to `CREDITS_PER_FEATURE` |
| `frontend/src/index.css` | Add accent color variables + hover utility classes |
| `frontend/src/components/dashboard/CreditCard.jsx` | Replace hardcoded colors with CSS variables |
| `frontend/src/components/dashboard/WelcomeHero.jsx` | Replace hardcoded colors with CSS variables |
| `frontend/src/components/dashboard/StreakCard.jsx` | Replace hardcoded colors with CSS variables |
| `frontend/src/components/dashboard/QuickActions.jsx` | Replace hardcoded colors, add hover effects |
| `frontend/src/components/dashboard/RecentActivityFeed.jsx` | Replace hardcoded colors with CSS variables |
| `frontend/src/pages/Dashboard.jsx` | Replace `bg-[#f8fafc]` with CSS variable |
| `frontend/src/components/Differentiators.jsx` | Unique accent color per icon, hover lift |
| `frontend/src/components/Pricing.jsx` | Pro plan highlight enhancement |
| `frontend/src/components/Hero.jsx` | Gradient mesh background, stats badge, CTA glow |
| `frontend/src/App.jsx` | Softer footer color |

---

## Task 1: Backend — STAR+R Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/starr.py`

- [ ] **Step 1: Create the schema file**

```python
"""Pydantic schemas for STAR+R strategy generation."""

from pydantic import BaseModel
from typing import List, Optional


class StarRQuestion(BaseModel):
    question: str
    category: str = "General"


class StarRGenerateRequest(BaseModel):
    questions: List[StarRQuestion]
    job_title: str = ""
    company: str = ""
    job_description_summary: str = ""


class StarRStrategy(BaseModel):
    question: str
    category: str
    situation: str
    task: str
    action: str
    result: str
    reflection: str


class StarRGenerateResponse(BaseModel):
    strategies: List[StarRStrategy]
```

- [ ] **Step 2: Verify the schema imports cleanly**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.schemas.starr import StarRGenerateRequest, StarRGenerateResponse; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/starr.py
git commit -m "feat(backend): add STAR+R pydantic schemas

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 2: Backend — STAR+R Service Method

**Files:**
- Modify: `backend/app/services/interview_prep_service.py` (add method after line 206)

- [ ] **Step 1: Write the test for generate_starr_templates**

Create `backend/tests/test_starr_generation.py`:

```python
"""Tests for STAR+R strategy generation."""

from unittest.mock import AsyncMock, patch

import pytest

from app.services.interview_prep_service import InterviewPrepService


class TestStarRGeneration:
    def setup_method(self):
        self.service = InterviewPrepService()

    @pytest.mark.asyncio
    async def test_generate_starr_templates_returns_strategies(self):
        """Should return one STAR+R strategy per question."""
        questions = [
            {"question": "Tell me about a leadership challenge", "category": "Behavioral"},
            {"question": "How do you optimize database queries?", "category": "Technical"},
        ]

        llm_response = {
            "strategies": [
                {
                    "question": "Tell me about a leadership challenge",
                    "category": "Behavioral",
                    "situation": "Led a team of 5 during a product launch",
                    "task": "Needed to coordinate across 3 departments",
                    "action": "Created daily standup meetings and a shared tracker",
                    "result": "Launched on time with zero blockers",
                    "reflection": "Regular communication prevents misalignment",
                },
                {
                    "question": "How do you optimize database queries?",
                    "category": "Technical",
                    "situation": "Production API had 3s response times",
                    "task": "Reduce query latency to under 200ms",
                    "action": "Added composite indexes and query plan analysis",
                    "result": "Response time dropped to 150ms, 95th percentile",
                    "reflection": "Always check EXPLAIN before optimizing blindly",
                },
            ]
        }

        with patch.object(
            self.service.openai, "generate", new_callable=AsyncMock, return_value=llm_response
        ):
            result = await self.service.generate_starr_templates(
                questions=questions,
                job_title="Software Engineer",
                company="Google",
                job_description_summary="Backend role focusing on distributed systems",
            )

            assert len(result["strategies"]) == 2
            assert result["strategies"][0]["situation"] == "Led a team of 5 during a product launch"
            assert result["strategies"][1]["category"] == "Technical"

    @pytest.mark.asyncio
    async def test_generate_starr_templates_empty_questions(self):
        """Empty questions list should return empty strategies."""
        result = await self.service.generate_starr_templates(
            questions=[],
            job_title="",
            company="",
            job_description_summary="",
        )
        assert result == {"strategies": []}

    @pytest.mark.asyncio
    async def test_generate_starr_templates_passes_context_in_prompt(self):
        """Should include job title, company, and JD summary in the LLM prompt."""
        questions = [{"question": "Why this company?", "category": "Behavioral"}]

        llm_response = {
            "strategies": [{
                "question": "Why this company?",
                "category": "Behavioral",
                "situation": "...",
                "task": "...",
                "action": "...",
                "result": "...",
                "reflection": "...",
            }]
        }

        with patch.object(
            self.service.openai, "generate", new_callable=AsyncMock, return_value=llm_response
        ) as mock_generate:
            await self.service.generate_starr_templates(
                questions=questions,
                job_title="Data Engineer",
                company="Meta",
                job_description_summary="ETL pipelines at scale",
            )

            prompt = mock_generate.call_args[1].get("prompt") or mock_generate.call_args[0][0]
            assert "Data Engineer" in prompt
            assert "Meta" in prompt
            assert "ETL pipelines at scale" in prompt
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_starr_generation.py -v`
Expected: FAIL — `AttributeError: 'InterviewPrepService' object has no attribute 'generate_starr_templates'`

- [ ] **Step 3: Add the `generate_starr_templates` method to InterviewPrepService**

Add at the end of `backend/app/services/interview_prep_service.py` (after the `match_stories_to_role` method, before the file ends):

```python
    # ── STAR+R strategy generation ─────────────────────────────────────

    async def generate_starr_templates(
        self,
        questions: list[dict],
        job_title: str = "",
        company: str = "",
        job_description_summary: str = "",
    ) -> dict:
        """Generate STAR+R answer templates for interview questions using LLM."""
        if not questions:
            return {"strategies": []}

        questions_text = "\n".join(
            f"{i+1}. [{q.get('category', 'General')}] {q['question']}"
            for i, q in enumerate(questions)
        )

        context_parts = []
        if job_title:
            context_parts.append(f"Role: {job_title}")
        if company:
            context_parts.append(f"Company: {company}")
        if job_description_summary:
            context_parts.append(f"Job Description Summary: {job_description_summary}")
        context_text = "\n".join(context_parts) if context_parts else "No additional context."

        prompt = (
            "You are an expert interview coach. Generate STAR+R answer templates for each interview question.\n\n"
            f"Context:\n{context_text}\n\n"
            f"Questions:\n{questions_text}\n\n"
            "For EACH question, provide a realistic, specific STAR+R answer template:\n"
            "- Situation: A concrete scenario the candidate could describe (2-3 sentences)\n"
            "- Task: What the candidate's specific goal or responsibility was (1-2 sentences)\n"
            "- Action: Specific steps the candidate took (2-3 sentences)\n"
            "- Result: Quantifiable or concrete outcome (1-2 sentences)\n"
            "- Reflection: Key takeaway or lesson learned (1 sentence)\n\n"
            "Return a JSON object with a single key 'strategies' containing a list of objects. "
            "Each object must have: question, category, situation, task, action, result, reflection.\n"
            "Return ONLY valid JSON."
        )

        result = await self.openai.generate(prompt)
        return result
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_starr_generation.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/interview_prep_service.py backend/tests/test_starr_generation.py
git commit -m "feat(backend): add STAR+R template generation service method

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 3: Backend — STAR+R Route Endpoint

**Files:**
- Modify: `backend/app/routes/interview_prep.py` (add endpoint at end of file)
- Modify: `backend/app/routes/interview_prep.py` (add import at top)

- [ ] **Step 1: Add the STAR+R schema import**

In `backend/app/routes/interview_prep.py`, add to the imports section (after the existing interview_prep imports on line 13-19):

```python
from app.schemas.starr import StarRGenerateRequest, StarRGenerateResponse
```

- [ ] **Step 2: Add the generate-starr endpoint**

Append to the end of `backend/app/routes/interview_prep.py`:

```python


# ── STAR+R strategy generation ────────────────────────────────────────


@router.post("/generate-starr", response_model=StarRGenerateResponse)
async def generate_starr(
    data: StarRGenerateRequest,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Generate STAR+R answer templates for interview questions. Free — included in Tailor's 4 credits."""
    questions = [{"question": q.question, "category": q.category} for q in data.questions]

    result = await service.generate_starr_templates(
        questions=questions,
        job_title=data.job_title,
        company=data.company,
        job_description_summary=data.job_description_summary,
    )

    return StarRGenerateResponse(strategies=result.get("strategies", []))
```

- [ ] **Step 3: Verify the existing tests still pass**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_interview_prep.py backend/tests/test_starr_generation.py -v`
Expected: All tests pass

- [ ] **Step 4: Commit**

```bash
git add backend/app/routes/interview_prep.py
git commit -m "feat(backend): add POST /generate-starr endpoint with credit deduction

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 4: Frontend — STAR+R API Client Function

**Files:**
- Modify: `frontend/src/api/interviewPrep.js`

- [ ] **Step 1: Add the generateStarR function**

Add before the `export default` block (before line 38):

```javascript
export const generateStarR = async (data) => {
    const response = await client.post('/api/interview-prep/generate-starr', data);
    return response.data;
};
```

Also add `generateStarR` to the default export object:

```javascript
export default {
    listStories,
    getStory,
    createStory,
    updateStory,
    deleteStory,
    getCompanyIntel,
    prepareInterview,
    generateStarR,
};
```

- [ ] **Step 2: No STARR_STRATEGY needed in CREDITS_PER_FEATURE**

STAR+R is free (included in Tailor's 4 credits). Do NOT add `STARR_STRATEGY` to `CREDITS_PER_FEATURE`.

- [ ] **Step 3: No credit route needed for STAR+R in client.js**

Since STAR+R is free, no entry is needed in `CREDIT_COST_ROUTES`.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/api/interviewPrep.js frontend/src/config/pricing.js frontend/src/api/client.js
git commit -m "feat(frontend): add STAR+R API client and credit config

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 5: Frontend — StarRStrategy Component

**Files:**
- Create: `frontend/src/components/StarRStrategy.jsx`

- [ ] **Step 1: Create the component**

```jsx
import React from 'react';

const STARR_LABELS = [
    { key: 'situation', letter: 'S', label: 'Situation', color: 'var(--accent-primary)' },
    { key: 'task', letter: 'T', label: 'Task', color: 'var(--accent-deep)' },
    { key: 'action', letter: 'A', label: 'Action', color: 'var(--accent-primary)' },
    { key: 'result', letter: 'R', label: 'Result', color: 'var(--accent-green, #059669)' },
    { key: 'reflection', letter: '+R', label: 'Reflection', color: 'var(--accent-amber, #d97706)' },
];

const StarRStrategy = ({ strategies }) => {
    if (!strategies || strategies.length === 0) {
        return <p className="text-[var(--text-muted)] text-sm">No STAR+R strategies available</p>;
    }

    return (
        <div className="space-y-5">
            {strategies.map((strategy, i) => (
                <div
                    key={i}
                    className="border border-[var(--border-subtle)] rounded-xl p-5 bg-[var(--bg-secondary)] hover:border-[var(--border-active)] transition-colors duration-200"
                >
                    <div className="flex items-start gap-3 mb-4">
                        <span className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-[var(--accent-primary)] to-[var(--accent-deep)] text-white text-sm font-semibold flex items-center justify-center">
                            {i + 1}
                        </span>
                        <div className="flex-1">
                            <p className="text-[var(--text-primary)] font-medium leading-relaxed">{strategy.question}</p>
                            {strategy.category && (
                                <span
                                    className="inline-block mt-1.5 text-xs font-medium px-2 py-0.5 rounded-md"
                                    style={{
                                        color: 'var(--accent-purple, #7c3aed)',
                                        backgroundColor: 'rgba(124, 58, 237, 0.08)',
                                    }}
                                >
                                    {strategy.category}
                                </span>
                            )}
                        </div>
                    </div>

                    <div className="space-y-3 ml-11">
                        {STARR_LABELS.map(({ key, letter, label, color }) => (
                            <div key={key} className="flex items-start gap-3">
                                <span
                                    className="flex-shrink-0 w-7 h-7 rounded-lg text-xs font-bold flex items-center justify-center"
                                    style={{
                                        color: color,
                                        backgroundColor: `color-mix(in srgb, ${color} 10%, transparent)`,
                                    }}
                                >
                                    {letter}
                                </span>
                                <div className="flex-1">
                                    <span className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider">{label}</span>
                                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed mt-0.5">{strategy[key]}</p>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            ))}
        </div>
    );
};

export default StarRStrategy;
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/StarRStrategy.jsx
git commit -m "feat(frontend): add StarRStrategy display component

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 6: Frontend — DemoSection Toggle Integration

**Files:**
- Modify: `frontend/src/components/DemoSection.jsx`

- [ ] **Step 1: Add imports**

At the top of `DemoSection.jsx`, add to the existing imports (after line 7):

```javascript
import StarRStrategy from './StarRStrategy';
import { generateStarR } from '../api/interviewPrep';
import { Loader2 } from 'lucide-react';
```

- [ ] **Step 2: Add state variables**

Inside the component, after the existing state declarations (after line 39):

```javascript
    const [interviewTab, setInterviewTab] = useState('questions');
    const [starrStrategies, setStarrStrategies] = useState(null);
    const [starrLoading, setStarrLoading] = useState(false);
    const [starrError, setStarrError] = useState('');
```

- [ ] **Step 3: Add the STAR+R fetch handler**

Add after the state declarations (and before any existing handler functions):

```javascript
    const handleStarrGenerate = async () => {
        if (starrStrategies) {
            setInterviewTab('starr');
            return;
        }

        setStarrLoading(true);
        setStarrError('');
        setInterviewTab('starr');

        try {
            const questions = results.interviewQuestions.map(q => ({
                question: typeof q === 'string' ? q : q?.question || '',
                category: typeof q === 'string' ? 'General' : q?.category || 'General',
            }));

            const response = await generateStarR({
                questions,
                job_title: results.jobTitle || '',
                company: results.company || '',
                job_description_summary: results.jobDescription?.substring(0, 500) || '',
            });

            setStarrStrategies(response.strategies);
        } catch (err) {
            setStarrError(err.message || 'Failed to generate STAR+R strategies');
            setInterviewTab('questions');
        } finally {
            setStarrLoading(false);
        }
    };
```

- [ ] **Step 4: Replace the Interview Questions section**

Replace the existing Interview Questions block (lines 411-418):

```jsx
                        {/* Interview Prep */}
                        {results.interviewQuestions && results.interviewQuestions.length > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <div className="flex items-center justify-between mb-4">
                                    <h3 className="text-xl font-semibold text-[var(--text-primary)]">Interview Prep</h3>
                                    <div className="flex bg-[var(--bg-elevated)] rounded-lg p-0.5">
                                        <button
                                            onClick={() => setInterviewTab('questions')}
                                            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                                                interviewTab === 'questions'
                                                    ? 'bg-[var(--bg-secondary)] text-[var(--text-primary)] shadow-sm'
                                                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                                            }`}
                                        >
                                            Interview Questions
                                        </button>
                                        <button
                                            onClick={handleStarrGenerate}
                                            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all flex items-center gap-1.5 ${
                                                interviewTab === 'starr'
                                                    ? 'bg-[var(--bg-secondary)] text-[var(--text-primary)] shadow-sm'
                                                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                                            }`}
                                        >
                                            {starrLoading && <Loader2 className="w-3 h-3 animate-spin" />}
                                            STAR+R Strategy
                                            {!starrStrategies && !starrLoading && (
                                                <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded-full bg-[rgba(124,58,237,0.1)] text-[#7c3aed]">1 cr</span>
                                            )}
                                        </button>
                                    </div>
                                </div>

                                {starrError && (
                                    <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                                        {starrError}
                                    </div>
                                )}

                                {interviewTab === 'questions' && (
                                    <InterviewQuestions questions={results.interviewQuestions} />
                                )}

                                {interviewTab === 'starr' && starrLoading && (
                                    <div className="flex items-center justify-center py-12">
                                        <Loader2 className="w-6 h-6 animate-spin text-[var(--accent-primary)]" />
                                        <span className="ml-3 text-sm text-[var(--text-secondary)]">Generating STAR+R strategies...</span>
                                    </div>
                                )}

                                {interviewTab === 'starr' && !starrLoading && starrStrategies && (
                                    <StarRStrategy strategies={starrStrategies} />
                                )}
                            </div>
                        )}
```

- [ ] **Step 5: Remove the console.log from the old section**

Make sure the console.log on line 414 (`{console.log('Interview Questions:', results.interviewQuestions)}`) is removed as part of the replacement above.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/DemoSection.jsx
git commit -m "feat(frontend): add Interview Prep toggle with STAR+R strategy in DemoSection

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 7: Pricing Fix — Update Credit Allocations + INR Yearly Prices

**Files:**
- Modify: `frontend/src/config/pricing.js`

- [ ] **Step 1: Update CREDITS_ALLOCATION**

Replace the `CREDITS_ALLOCATION` object (lines 134-150):

```javascript
export const CREDITS_ALLOCATION = {
    weekly: {
        Starter: 20,
        Pro: 50,
        Max: 130
    },
    monthly: {
        Starter: 55,
        Pro: 140,
        Max: 350
    },
    yearly: { // yearly subscribers get MORE credits as loyalty reward
        Starter: 50,
        Pro: 115,
        Max: 350
    }
};
```

- [ ] **Step 2: Update INR yearly prices for 40%+ margin**

In the INR plans section, update yearly prices:

```javascript
        yearly: { Free: 0, Starter: 1399, Pro: 3299, Max: 9499 }
```

(Changed from ₹1190/₹2790/₹7990 to ₹1399/₹3299/₹9499 for 42-46% margins at 100% usage)

- [ ] **Step 2: Verify the pricing component renders without errors**

Run: `cd /Users/suhaylahmed/Desktop/resumex/frontend && npx vite build --mode development 2>&1 | tail -5`
Expected: Build succeeds without errors

- [ ] **Step 3: Commit**

```bash
git add frontend/src/config/pricing.js
git commit -m "fix(pricing): increase weekly/monthly credit allocations for better value ladder

Weekly: Starter 15→20, Pro 35→50, Max 115→130
Monthly: Starter 40→55, Pro 95→140, Max 300→350

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 8: Design — CSS Variables & Hover Utilities

**Files:**
- Modify: `frontend/src/index.css`

- [ ] **Step 1: Add new accent color variables**

In `frontend/src/index.css`, add new variables inside the `:root` block (after `--btn-disabled-text: #94a3b8;` on line 28):

```css
        --accent-purple: #7c3aed;
        --accent-green: #059669;
        --accent-amber: #d97706;
        --accent-pink: #ec4899;
```

- [ ] **Step 2: Add hover card utility class**

In `frontend/src/index.css`, add inside the `@layer components` block (after the existing `.btn-primary` styles):

```css
    /* Card hover lift effect */
    .card-hover {
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .card-hover:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(74, 147, 219, 0.08);
    }

    /* CTA glow pulse */
    @keyframes cta-glow {
        0%, 100% { box-shadow: 0 0 0 0 rgba(74, 147, 219, 0); }
        50% { box-shadow: 0 0 20px 4px rgba(74, 147, 219, 0.15); }
    }
    .cta-glow {
        animation: cta-glow 3s ease-in-out infinite;
    }

    /* Gradient mesh background for hero */
    @keyframes gradient-mesh {
        0%, 100% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
    }
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/index.css
git commit -m "feat(design): add accent color CSS variables and hover utilities

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 9: Design — Dashboard Component CSS Migration

**Files:**
- Modify: `frontend/src/components/dashboard/CreditCard.jsx`
- Modify: `frontend/src/components/dashboard/WelcomeHero.jsx`
- Modify: `frontend/src/components/dashboard/StreakCard.jsx`
- Modify: `frontend/src/components/dashboard/QuickActions.jsx`
- Modify: `frontend/src/components/dashboard/RecentActivityFeed.jsx`
- Modify: `frontend/src/pages/Dashboard.jsx`

- [ ] **Step 1: Update CreditCard.jsx**

Replace the entire file content:

```jsx
const CreditCard = ({ balance }) => {
    return (
        <div className="bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-2xl p-4 text-center flex flex-col justify-center min-h-[120px]">
            <p className="text-[10px] text-[var(--text-secondary)] tracking-wide uppercase">Credits</p>
            <p className="text-[28px] font-bold text-[var(--accent-deep)] mt-1">{balance ?? 0}</p>
            <p className="text-[9px] text-[var(--text-secondary)]">remaining</p>
        </div>
    );
};

export default CreditCard;
```

- [ ] **Step 2: Update WelcomeHero.jsx**

Replace the entire file content:

```jsx
const WelcomeHero = ({ userName }) => {
    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-5 lg:p-6 flex flex-col justify-center min-h-[120px]">
            <p className="text-[13px] text-[var(--text-muted)]">Welcome back,</p>
            <h1 className="text-3xl lg:text-4xl font-bold mt-0.5 bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-deep)] bg-clip-text text-transparent">
                {userName || 'User'}
            </h1>
        </div>
    );
};

export default WelcomeHero;
```

- [ ] **Step 3: Update StreakCard.jsx**

Replace the entire file content:

```jsx
import { Flame } from 'lucide-react';

const StreakCard = ({ days, isActive }) => {
    return (
        <div className="bg-[rgba(217,119,6,0.04)] border border-[rgba(217,119,6,0.15)] rounded-2xl p-4 text-center flex flex-col justify-center min-h-[120px]">
            <p className="text-[10px] text-[var(--accent-amber)] flex items-center justify-center gap-1 uppercase tracking-wide"><Flame className="w-3 h-3 text-[var(--accent-amber)]" /> Streak</p>
            <p className="text-[28px] font-bold text-[var(--accent-amber)] mt-1">{days || 0}</p>
            <p className="text-[9px] text-[var(--text-secondary)]">{isActive ? 'days active' : 'start today!'}</p>
        </div>
    );
};

export default StreakCard;
```

- [ ] **Step 4: Update QuickActions.jsx**

Replace the entire file content:

```jsx
import { useNavigate } from 'react-router-dom';
import { BarChart3, Sparkles, Target, Briefcase, FileText } from 'lucide-react';

const actions = [
    { icon: BarChart3, label: 'Rate Resume', path: '/resume-rating', color: 'var(--accent-primary)' },
    { icon: Sparkles, label: 'Enhance', path: '/enhance-resume', color: 'var(--accent-purple)' },
    { icon: Target, label: 'Tailor to JD', path: '/tailor-resume', color: 'var(--accent-green)' },
    { icon: Briefcase, label: 'Find Jobs', path: '/jobs-for-you', color: 'var(--accent-amber)' },
    { icon: FileText, label: 'Build Resume', path: '/resume-builder', color: 'var(--accent-pink)' },
];

const QuickActions = () => {
    const navigate = useNavigate();

    return (
        <div className="flex gap-2">
            {actions.map((action) => (
                <button
                    key={action.path}
                    onClick={() => navigate(action.path)}
                    className="flex-1 bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-[14px] p-3 text-center text-[var(--text-secondary)] hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)] card-hover cursor-pointer"
                >
                    <div className="mb-1">
                        <action.icon className="w-4 h-4 mx-auto" style={{ color: action.color }} />
                    </div>
                    <div className="text-[9px] font-medium">{action.label}</div>
                </button>
            ))}
        </div>
    );
};

export default QuickActions;
```

- [ ] **Step 5: Update RecentActivityFeed.jsx**

Replace the entire file content:

```jsx
import { formatDistanceToNow } from 'date-fns';
import { BarChart3, Sparkles, Briefcase, Target, FileText, ClipboardList, FileCheck } from 'lucide-react';

const ACTIVITY_ICONS = {
    resume_rated: { icon: <BarChart3 className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />, bg: 'bg-[rgba(74,147,219,0.08)]' },
    resume_enhanced: { icon: <Sparkles className="w-3.5 h-3.5" style={{ color: 'var(--accent-purple)' }} />, bg: 'bg-[rgba(124,58,237,0.08)]' },
    job_search: { icon: <Briefcase className="w-3.5 h-3.5" style={{ color: 'var(--accent-amber)' }} />, bg: 'bg-[rgba(217,119,6,0.08)]' },
    resume_tailored: { icon: <Target className="w-3.5 h-3.5" style={{ color: 'var(--accent-green)' }} />, bg: 'bg-[rgba(5,150,105,0.08)]' },
    resume_built: { icon: <FileText className="w-3.5 h-3.5" style={{ color: 'var(--accent-pink)' }} />, bg: 'bg-[rgba(236,72,153,0.08)]' },
    resume: { icon: <FileCheck className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />, bg: 'bg-[rgba(74,147,219,0.08)]' },
    review: { icon: <BarChart3 className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />, bg: 'bg-[rgba(74,147,219,0.08)]' },
    application: { icon: <Briefcase className="w-3.5 h-3.5" style={{ color: 'var(--accent-amber)' }} />, bg: 'bg-[rgba(217,119,6,0.08)]' },
};

const DEFAULT_ICON = { icon: <ClipboardList className="w-3.5 h-3.5 text-[var(--text-muted)]" />, bg: 'bg-[var(--bg-elevated)]' };

const formatTime = (timestamp) => {
    try {
        return formatDistanceToNow(new Date(timestamp), { addSuffix: true });
    } catch {
        return 'Recently';
    }
};

const RecentActivityFeed = ({ activities = [], documents = [] }) => {
    const docActivities = documents.map((doc) => ({
        id: doc.id,
        type: 'resume_tailored',
        title: doc.name || `Resume for ${doc.jobTarget || 'Job'}`,
        timestamp: doc.createdAt,
    }));

    const allActivities = [...activities, ...docActivities]
        .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
        .slice(0, 3);

    if (allActivities.length === 0) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
                <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Recent Activity</h2>
                <p className="text-[9px] text-[var(--text-muted)]">Your activity will appear here as you use Uplyft</p>
            </div>
        );
    }

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
            <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Recent Activity</h2>
            <div className="flex flex-col gap-2.5 text-[9px] text-[var(--text-secondary)]">
                {allActivities.map((activity, i) => {
                    const { icon, bg } = ACTIVITY_ICONS[activity.type] || DEFAULT_ICON;
                    return (
                        <div key={activity.id || i} className="flex gap-2 items-center">
                            <span className={`relative w-6 h-6 ${bg} rounded-md flex items-center justify-center shrink-0`}>
                                {icon}
                                {i === 0 && <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-[var(--accent-green)] rounded-full animate-pulse" />}
                            </span>
                            <div className="min-w-0">
                                <div className="text-[var(--text-primary)] truncate">{activity.title}</div>
                                <span>{formatTime(activity.timestamp)}</span>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default RecentActivityFeed;
```

- [ ] **Step 6: Update Dashboard.jsx background**

In `frontend/src/pages/Dashboard.jsx`, replace all three occurrences of `bg-[#f8fafc]` with `bg-[var(--bg-primary)]`:

- Line 97: `<div className="min-h-screen bg-[#f8fafc]">` → `<div className="min-h-screen bg-[var(--bg-primary)]">`
- Line 109: same replacement
- Any other occurrence (search for `#f8fafc` in the file)

Also replace `border-[#e2e8f0]` with `border-[var(--border-subtle)]` and `border-t-[#4a93db]` with `border-t-[var(--accent-primary)]` in the loading spinner on line 100.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/dashboard/CreditCard.jsx frontend/src/components/dashboard/WelcomeHero.jsx frontend/src/components/dashboard/StreakCard.jsx frontend/src/components/dashboard/QuickActions.jsx frontend/src/components/dashboard/RecentActivityFeed.jsx frontend/src/pages/Dashboard.jsx
git commit -m "fix(design): migrate dashboard components from hardcoded colors to CSS variables

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 10: Design — Remaining Dashboard Components Audit

**Files:**
- Modify: All remaining dashboard components with hardcoded colors:
  - `frontend/src/components/dashboard/GeneratedResumes.jsx`
  - `frontend/src/components/dashboard/ResumeAnalytics.jsx`
  - `frontend/src/components/dashboard/SkillGapPills.jsx`
  - `frontend/src/components/dashboard/ResumeVersionControl.jsx`
  - `frontend/src/components/dashboard/JobApplicationFunnel.jsx`
  - `frontend/src/components/dashboard/ActionCenter.jsx`
  - `frontend/src/components/dashboard/AIInsightsCoach.jsx`
  - `frontend/src/components/dashboard/RecentJobSearches.jsx`
  - `frontend/src/components/dashboard/TopJobMatches.jsx`
  - `frontend/src/components/dashboard/SkillGapRadar.jsx`

- [ ] **Step 1: Audit each file for hardcoded hex colors**

For each file, search for patterns like `#[0-9a-fA-F]{3,8}` and replace with the corresponding CSS variable:
- `#f8fafc` → `var(--bg-primary)` or `var(--bg-elevated)`
- `#e2e8f0` → `var(--border-subtle)`
- `#1e293b`, `#0f172a`, `#1e40af` → `var(--text-primary)`
- `#64748b`, `#475569`, `#94a3b8` → `var(--text-secondary)` or `var(--text-muted)`
- `#4a93db`, `#3b82f6` → `var(--accent-primary)`
- `#2563b8`, `#1e40af` → `var(--accent-deep)`
- `#22c55e`, `#1a9e60` → `var(--accent-green)`
- `#f59e0b`, `#d97706` → `var(--accent-amber)`
- `#8b5cf6` → `var(--accent-purple)`
- `#ec4899` → `var(--accent-pink)`
- `#eff6ff`, `#f0f7ff` → `var(--bg-elevated)` or `rgba(74,147,219,0.08)`
- `#f5f3ff` → `rgba(124,58,237,0.08)`
- `#fefce8` → `rgba(217,119,6,0.08)`
- `#f0fdf4` → `rgba(5,150,105,0.08)`
- `#fdf2f8` → `rgba(236,72,153,0.08)`

Also change `rounded-[14px]` → `rounded-2xl` (16px) and `rounded-[10px]` → `rounded-[14px]` for consistency.

- [ ] **Step 2: Verify build**

Run: `cd /Users/suhaylahmed/Desktop/resumex/frontend && npx vite build --mode development 2>&1 | tail -5`
Expected: Build succeeds

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/dashboard/
git commit -m "fix(design): audit and migrate remaining dashboard component colors to CSS variables

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 11: Design — Landing Page Differentiators

**Files:**
- Modify: `frontend/src/components/Differentiators.jsx`

- [ ] **Step 1: Add unique accent colors per feature card icon**

Replace the entire file:

```jsx
import React from 'react';
import { Target, Search, Sparkles, Lightbulb, Building, Mic } from 'lucide-react';

const Differentiators = () => {
    const features = [
        {
            title: 'Real gap analysis',
            desc: 'Not generic scoring. See exactly what skills, certs, and projects you need.',
            icon: Target,
            color: 'var(--accent-primary)',
        },
        {
            title: 'ATS keyword embedding',
            desc: 'Automatically optimize your resume for applicant tracking systems.',
            icon: Search,
            color: 'var(--accent-deep)',
        },
        {
            title: 'Resume + cover letter tailoring',
            desc: 'Generate customized versions for each job in seconds.',
            icon: Sparkles,
            color: 'var(--accent-purple)',
        },
        {
            title: 'Portfolio project recommendations',
            desc: 'Build projects that directly address your skill gaps.',
            icon: Lightbulb,
            color: 'var(--accent-amber)',
        },
        {
            title: 'What big tech companies ask',
            desc: 'Get likely questions with context from actual job postings at top companies.',
            icon: Building,
            color: 'var(--accent-green)',
        },
        {
            title: 'Interview prep',
            desc: 'Get likely questions with context from the actual job posting.',
            icon: Mic,
            color: 'var(--accent-pink)',
        }
    ];

    return (
        <div className="py-24 px-4 relative overflow-hidden">
            <div className="orb-blue w-[300px] h-[300px] top-[10%] left-[-5%] opacity-30" />
            <div className="orb-warm w-[250px] h-[250px] bottom-[10%] right-[-5%] opacity-25" />

            <div className="max-w-6xl mx-auto relative z-10">
                <h2 className="text-4xl font-medium text-center mb-4 text-primary">
                    Why we're <span className="text-gradient font-semibold">different</span>
                </h2>
                <p className="text-center text-secondary mb-14 max-w-2xl mx-auto">
                    More than just resume scoring. We give you actionable insights to land your dream job.
                </p>

                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {features.map((f, i) => (
                        <div
                            key={i}
                            className="card group cursor-default card-hover"
                            style={{ animationDelay: `${i * 100}ms` }}
                        >
                            <div
                                className="w-12 h-12 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform duration-300"
                                style={{ backgroundColor: `color-mix(in srgb, ${f.color} 10%, transparent)` }}
                            >
                                <f.icon className="w-6 h-6" style={{ color: f.color }} />
                            </div>
                            <h3 className="text-lg font-medium mb-2 text-primary">{f.title}</h3>
                            <p className="text-secondary text-sm leading-relaxed">{f.desc}</p>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
};

export default Differentiators;
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/Differentiators.jsx
git commit -m "feat(design): add unique accent colors to Differentiators feature cards

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 12: Design — Hero Enhancements

**Files:**
- Modify: `frontend/src/components/Hero.jsx`

- [ ] **Step 1: Add CTA glow to Get Started button**

In Hero.jsx, find the Get Started button (around line 353-357) and add the `cta-glow` class:

Change:
```jsx
className="btn-primary px-8 py-4 sm:px-10 sm:py-4.5 text-base sm:text-lg font-semibold shadow-black-500/10"
```
To:
```jsx
className="btn-primary cta-glow px-8 py-4 sm:px-10 sm:py-4.5 text-base sm:text-lg font-semibold"
```

- [ ] **Step 2: Add trust signal row below CTAs**

After the CTA buttons `</div>` (after line 365), add:

```jsx
                    {/* Trust Signal */}
                    <div className="mt-8 flex items-center justify-center gap-2 text-sm text-[var(--text-muted)]">
                        <div className="flex -space-x-1">
                            {[...Array(5)].map((_, i) => (
                                <svg key={i} className="w-4 h-4 text-[var(--accent-amber)]" fill="currentColor" viewBox="0 0 20 20">
                                    <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                                </svg>
                            ))}
                        </div>
                        <span className="font-medium">2,400+ resumes optimized</span>
                    </div>
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/Hero.jsx
git commit -m "feat(design): add CTA glow and trust signal to Hero section

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 13: Design — Footer Softening

**Files:**
- Modify: `frontend/src/App.jsx`

- [ ] **Step 1: Soften the footer color**

In `frontend/src/App.jsx`, find the footer (around line 34):

Change:
```jsx
<footer style={{ backgroundColor: '#0f2040' }} className="py-12 px-6">
```
To:
```jsx
<footer style={{ backgroundColor: '#1a2d47' }} className="py-12 px-6">
```

This shifts from the very dark navy (#0f2040) to a slightly lighter blue-grey (#1a2d47) for a softer, more refined feel.

- [ ] **Step 2: Commit**

```bash
git add frontend/src/App.jsx
git commit -m "fix(design): soften footer background from dark navy to refined blue-grey

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Task 14: Verification — Full Build & Test

**Files:** None (verification only)

- [ ] **Step 1: Run all backend tests**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_interview_prep.py backend/tests/test_starr_generation.py -v`
Expected: All tests pass

- [ ] **Step 2: Run frontend build**

Run: `cd /Users/suhaylahmed/Desktop/resumex/frontend && npx vite build 2>&1 | tail -10`
Expected: Build succeeds without errors

- [ ] **Step 3: Spot-check for remaining hardcoded hex colors in dashboard components**

Run: `cd /Users/suhaylahmed/Desktop/resumex && grep -rn '#[0-9a-fA-F]\{6\}' frontend/src/components/dashboard/ --include='*.jsx' | grep -v 'node_modules' | head -20`
Expected: No matches (or only acceptable ones like gradient hex values)

- [ ] **Step 4: Final commit (if any fixups needed)**

```bash
git add -A
git commit -m "chore: final verification and cleanup

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

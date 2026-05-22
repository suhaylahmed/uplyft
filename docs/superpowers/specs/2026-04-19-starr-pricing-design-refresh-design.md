# Design Spec: STAR+R Integration, Pricing Fix & Design Refresh

## Problem Statement

Three issues to address:
1. The tailor resume page generates interview questions but offers no STAR+R strategy support — users must navigate to a separate interview prep page.
2. Weekly subscription plans cost more per credit than one-time credit top-ups, undermining the value proposition of subscribing.
3. Design inconsistencies between the landing page and app pages make the product feel disconnected. The dashboard and app pages look dull with hardcoded grey colors, missing hover effects, and inconsistent styling.

## Scope

### In Scope
- STAR+R toggle in tailor resume "Interview Prep" section
- New backend endpoint for on-demand STAR+R generation
- Weekly and monthly credit allocation adjustments (all 8 currencies)
- Landing page design enhancements (hero, differentiators, pricing, footer)
- App-wide design consistency fixes (all pages)
- Replace all hardcoded colors with CSS variables
- Add purposeful accent colors on small elements only (icons, badges, tags)

### Out of Scope
- Story Bank integration/matching in tailor resume (future feature)
- New pages or navigation changes
- Backend pricing/Stripe configuration changes (only frontend credit allocations)
- Dark mode changes

---

## Workstream 1: STAR+R Integration in Tailor Resume

### Current State
- `DemoSection.jsx` renders a "Probable Interview Questions" section (lines 411-418)
- Uses `InterviewQuestions` component to display a numbered list
- Interview questions come from the initial `/api/analyze/` response
- Separate `/interview-prep/:company` page exists with STAR+R story matching

### Design

**Section Rename:** "Probable Interview Questions" → "Interview Prep"

**Toggle UI:** A pill-shaped tab switcher inside the section:
- Tab 1: "Interview Questions" (default, existing behavior)
- Tab 2: "STAR+R Strategy" (new, on-demand generation)

**STAR+R Tab Behavior:**
1. User clicks "STAR+R Strategy" tab → loading spinner appears
2. Frontend calls `POST /api/interview-prep/generate-starr`
3. Backend takes the interview questions + job context, generates STAR+R answer templates via LLM
4. Response is cached in component state — re-toggling does NOT re-fetch
5. Costs 1 credit per generation

**STAR+R Card Design:**
Each interview question gets a card with:
- Question header (with category badge: Technical, Behavioral, etc.)
- Five labeled rows: **S** (Situation), **T** (Task), **A** (Action), **R** (Result), **+R** (Reflection)
- Each STAR+R letter gets a subtle unique color accent (blue → deeper blue → green → amber)
- Clean card with border, no heavy backgrounds

**New Backend Endpoint:**

```
POST /api/interview-prep/generate-starr
```

Request body:
```json
{
  "questions": [
    { "question": "...", "category": "Technical" }
  ],
  "job_title": "Software Engineer",
  "company": "Google",
  "job_description_summary": "..."
}
```

Response:
```json
{
  "strategies": [
    {
      "question": "...",
      "category": "Technical",
      "situation": "Describe...",
      "task": "Your goal was...",
      "action": "Steps: ...",
      "result": "Achieved...",
      "reflection": "Looking back..."
    }
  ]
}
```

**New Components:**
- `StarRStrategy.jsx` — Renders STAR+R cards for each question
- Updated `DemoSection.jsx` — Tab toggle logic, on-demand fetch

**API Client Addition:**
- New function in `frontend/src/api/interviewPrep.js`: `generateStarR(data)`

---

## Workstream 2: Pricing Fix

### Problem
Weekly and monthly subscription plans are worse value per credit than one-time top-ups:

| Plan | Current Credits | $/credit | Top-up comparison |
|------|----------------|----------|-------------------|
| Weekly Starter ($2.49) | 15 | $0.166 | 11% MORE expensive than 20-pack |
| Weekly Pro ($5.99) | 35 | $0.171 | 21% MORE expensive than 60-pack |
| Monthly Starter ($5.99) | 40 | $0.150 | Same as cheapest top-up |
| Monthly Pro ($14.99) | 95 | $0.158 | Worse than most top-ups |

### Fix: Increase Credit Allocations

**Prices stay the same.** Only credit amounts change.

**Weekly:**
- Starter: 15 → **20** credits ($0.125/credit — 17% cheaper than top-ups ✓)
- Pro: 35 → **50** credits ($0.120/credit — 20% cheaper ✓)
- Max: 115 → **130** credits ($0.115/credit — 23% cheaper ✓)

**Monthly:**
- Starter: 40 → **55** credits ($0.109/credit ✓)
- Pro: 95 → **140** credits ($0.107/credit ✓)
- Max: 300 → **350** credits ($0.100/credit ✓)

**Yearly:** Unchanged (already best value with loyalty bonus)

**Value Ladder:** Top-ups ($0.12-0.15/cr) → Weekly ($0.115-0.125/cr) → Monthly ($0.100-0.109/cr) → Yearly (best value)

### Files to Change
- `frontend/src/config/pricing.js` — Update `CREDITS_ALLOCATION` object (weekly and monthly)

---

## Workstream 3: Design Refresh

### Design Principles
1. **Clean first, color second** — pages stay white/neutral; color only on small accent elements
2. **CSS variables everywhere** — no more hardcoded hex colors in components
3. **Consistent foundations** — unified border-radius (16px cards, 14px buttons), blue-tinted borders, hover effects
4. **Lucide icons only** — no emojis; flat, clean 2D stroke icons throughout
5. **Purposeful color palette** — each accent color has semantic meaning

### Expanded Color Palette (CSS Variables to Add)

```css
--accent-primary: #4a93db;     /* existing — actions, links, nav */
--accent-deep: #2563b8;        /* existing — gradients, emphasis */
--accent-purple: #7c3aed;      /* NEW — AI/enhance features */
--accent-green: #059669;       /* NEW — success, scores, matches */
--accent-amber: #d97706;       /* NEW — jobs, alerts, credits */
```

### Where Color Goes (Small Elements Only)
- **Icon backgrounds** in feature cards and QuickActions (soft tinted: `rgba(color, 0.08)`)
- **Badge fills** (Popular, Best Value, category tags)
- **Status text** (match scores green, warnings amber)
- **STAR+R letter labels** (S=blue, T=deep blue, A=primary, R=green, +R=amber)
- **Hover border glow** on interactive cards (border color matches icon accent)

### Where Color Does NOT Go
- Card backgrounds (stay white)
- Section backgrounds (stay white/light neutral)
- Body text (stays dark navy / muted blue-grey)
- Primary buttons (stay blue gradient)
- Borders at rest (stay blue-tinted subtle)

### Landing Page Changes

**Hero Section:**
- Add subtle animated gradient mesh background (CSS-only `@keyframes` animation — no external library; replaces static sky gradient)
- Add floating glassmorphic stats badge (e.g., "2,400+ resumes optimized") — initially hardcoded, can be made dynamic later
- Improve CTA button with gentle glow pulse animation (`@keyframes` on box-shadow) on primary
- Add trust signal row below CTAs (star rating + user count)

**Differentiators Section:**
- Each feature card icon gets a unique subtle color from the expanded palette
- Add hover lift effect (`translateY(-2px)`) with colored shadow matching icon's accent
- Icon background color shifts slightly on hover

**Pricing Section:**
- Pro plan card gets highlighted border + "Most Popular" badge with accent
- Add subtle gradient background to recommended plan only
- Credit top-up badges use green/amber for value indicators

**Footer:**
- Soften dark navy (#0f2040) to a slightly lighter refined blue-grey
- Add gradient top edge to smooth transition from white content

### App-Wide Consistency Fixes

**Dashboard Components (highest priority):**
- `CreditCard.jsx`: Replace `#f0f7ff`, `#d4e8f9`, `#5a7ea0`, `#1e40af` with CSS variables; border-radius 14px→16px
- `WelcomeHero.jsx`: Replace `#e2e8f0`, `#94a3b8` with CSS variables; border-radius 14px→16px
- `QuickActions.jsx`: Replace grey borders/text with CSS variables; use purposeful icon colors from palette; border-radius 10px→14px; add hover lift
- `RecentActivityFeed.jsx`, `ResumeAnalytics.jsx`, `TopJobMatches.jsx`, `GeneratedResumes.jsx`, `StreakCard.jsx`: Audit and replace hardcoded colors
- `ActionCenter.jsx`, `SkillGapPills.jsx`, `SkillGapRadar.jsx`, `AIInsightsCoach.jsx`, `JobApplicationFunnel.jsx`: Audit and replace hardcoded colors

**All Page Components:**
- `Dashboard.jsx`: Background `bg-[#f8fafc]` → `bg-[var(--bg-primary)]`
- All page components: audit for hardcoded color values and replace with design system variables
- Ensure all interactive cards have hover effects (translateY + border color change)
- Ensure all border-radius values are consistent (16px cards, 14px buttons, 10px small elements)

**Global CSS (`index.css`):**
- Add new accent color variables
- Add utility classes for the card hover effect pattern
- Add card shadow for hover state

---

## Architecture Notes

### Data Flow for STAR+R
```
DemoSection (existing interview questions from analysis)
  → User clicks "STAR+R Strategy" tab
  → Frontend calls generateStarR() API
  → Backend InterviewPrepService.generate_starr_templates()
  → OpenAI generates structured STAR+R for each question
  → Response rendered by StarRStrategy component
  → Cached in React state (no re-fetch on re-toggle)
```

### Credit Cost
- STAR+R generation: 1 credit per generation (covers all questions at once)
- Added to `CREDITS_PER_FEATURE` config as `STARR_STRATEGY: 1`

### No Story Bank Dependency
- STAR+R generation is standalone — uses LLM to create answer templates
- Does NOT require user to have stories in their Story Bank
- Future iteration could optionally match stories if available

---

## Files Changed Summary

### New Files
- `frontend/src/components/StarRStrategy.jsx` — STAR+R card display component
- `backend/app/schemas/starr.py` — Pydantic models for STAR+R request/response

### Modified Files
- `frontend/src/components/DemoSection.jsx` — Interview Prep section with toggle
- `frontend/src/api/interviewPrep.js` — New `generateStarR` function
- `frontend/src/config/pricing.js` — Updated credit allocations
- `frontend/src/index.css` — New accent color variables, hover utilities
- `frontend/src/components/Hero.jsx` — Hero enhancements
- `frontend/src/components/Differentiators.jsx` — Icon color accents
- `frontend/src/components/Pricing.jsx` — Pro plan highlight, badge colors
- `frontend/src/App.jsx` — Footer styling
- `frontend/src/components/dashboard/CreditCard.jsx` — CSS variable migration
- `frontend/src/components/dashboard/WelcomeHero.jsx` — CSS variable migration
- `frontend/src/components/dashboard/QuickActions.jsx` — Icon colors, hover effects
- `frontend/src/components/dashboard/*.jsx` — All dashboard components audited
- `frontend/src/pages/Dashboard.jsx` — Background color fix
- `backend/app/services/interview_prep_service.py` — New `generate_starr_templates` method
- `backend/app/routes/interview_prep.py` — New `/generate-starr` endpoint

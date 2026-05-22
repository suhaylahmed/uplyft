# Dashboard Revamp — Career Command Center

**Date:** 2026-04-18  
**Status:** Approved  
**Branch:** `feat/career-ops-migration`

## Problem

The current dashboard is a flat layout of stat cards, job matches, AI coach, skill radar, and activity feed. It doesn't feel cohesive — sections are disconnected, the information density is low, and key data (credits, streak, resume scores, generated resumes) is either missing or hard to find at a glance.

## Proposed Approach

Replace the entire `Dashboard.jsx` with a **Bento Box layout** — a dense, card-based grid inspired by Notion/Linear dashboards. Each card is a focused data unit with clear boundaries and consistent styling.

**Design principles:** Clean, minimalistic, data at a glance, personal.

## Layout (Approved v3)

```
┌──────────────────────────────┬──────────┬──────────┐
│   Welcome back, {name} 👋    │ CREDITS  │  🔥STREAK │
│   Motivational subtitle       │   47     │    5      │
│                               │remaining │days active│
├──────────────────────────────┴──────────┴──────────┤
│  📊 Rate   ✨ Enhance   🎯 Tailor   💼 Jobs   📝 Build │
├──────────────────────────────────────────────────────┤
│  Resume Analytics                [Scores] [History]  │
│  ┌─────────────────────────────────────────────┐     │
│  │ 78  Overall Score · B+ Grade    ███████░░░  │     │
│  ├─────────────────────────────────────────────┤     │
│  │ ATS Compatibility    ████████░░  82         │     │
│  │ Content Quality      ███████░░░  75         │     │
│  │ Skills Presentation  ███████░░░  71         │     │
│  │ Impact & Metrics     ████████░░  84         │     │
│  │ Formatting           ████████░░  78         │     │
│  └─────────────────────────────────────────────┘     │
├────────────────────────────────┬─────────────────────┤
│  Skill Gap Analysis            │  Top Job Matches    │
│  ✓Python ✓React ✓SQL ⚡TS     │  Google — SWE  92%  │
│  ✗Docker ✗AWS ✗CI/CD          │  Meta — FE     88%  │
│  4 matched · 1 partial · 3 gaps│  Stripe — FS   79%  │
├───────────────┬────────────────┴─────────────────────┤
│Recent Activity│  Generated Resumes           View All│
│📊 Rated  2h  │  📄 SWE_Resume_Google.pdf  View  ⬇  │
│✨ Enhanced 1d│  📄 Resume_Enhanced_v3.pdf  View  ⬇  │
│💼 12 jobs  2d│                                       │
└───────────────┴──────────────────────────────────────┘
```

## Sections

### Row 1: Welcome Hero + Metric Cards

**Grid:** `2.5fr 1fr 1fr`

**Welcome Hero (left):**
- Blue gradient background (`#4a93db` → `#2563b8`)
- "Welcome back," (subtitle, 13px, 70% opacity)
- `{userName} 👋` (24px, bold, white)
- Motivational line below (11px, 60% opacity). Logic:
  - Has rating ≥80: "Your resume is looking strong. Keep it up!"
  - Has rating 50-79: "Good progress — a few tweaks could make a big difference."
  - Has rating <50: "Let's get your resume in shape. Start with a review!"
  - No rating: "Here's an overview of your resume progress."
- Data source: `localStorage.getItem('userName')`, `localStorage.getItem('resumeRating_results')` for score

**Credits Card (center):**
- White card, centered text
- Label: "CREDITS" (10px, slate)
- Value: user's `ai_credits` (26px, bold, blue)
- Sublabel: "remaining"
- Data source: `useAppStore().credits`

**Streak Card (right):**
- White card, centered text, fire emoji
- Label: "🔥 STREAK" (10px, slate)
- Value: streak days (26px, bold, amber)
- Sublabel: "days active"
- Data source: `dashboardData.streak.days`

### Row 2: Quick Actions Strip

**Layout:** Horizontal flex, 5 equal-width buttons

| Button | Icon | Label | Navigation |
|--------|------|-------|------------|
| Rate | 📊 | Rate Resume | `/resume-rating` |
| Enhance | ✨ | Enhance | `/enhance-resume` |
| Tailor | 🎯 | Tailor to JD | `/tailor-resume` |
| Jobs | 💼 | Find Jobs | `/job-matches` |
| Build | 📝 | Build Resume | `/resume-builder` |

White card with border, subtle hover effect. Each button navigates to the corresponding feature page using `react-router-dom`'s `useNavigate`.

### Row 3: Resume Analytics (Full Width, Toggle)

**Card:** Full width, white, rounded-14px

**Header:** Title "Resume Analytics" + toggle pill (`Scores | History`)

**Toggle state managed by:** `useState('scores')`

**View A — Score Breakdown (default):**
- **Overall Score Pill:** Shows numeric score (28px bold), grade label ("B+ Grade"), and mini progress bar. Background: `#f8fafc` with rounded corners.
- **Category Bars:** 5 horizontal bars, each with:
  - Label (10px, fixed 110px width)
  - Bar (flex-1, 8px height, single color per category, rounded)
  - Numeric value (10px, bold, 28px width, right-aligned)
- Categories and colors:
  - ATS Compatibility → `#4a93db`
  - Content Quality → `#6366f1`
  - Skills Presentation → `#f59e0b`
  - Impact & Metrics → `#1a9e60`
  - Formatting → `#8b5cf6`

**View B — Rating History (trend line):**
- Recharts `AreaChart` showing score over time
- Data source: `localStorage.getItem('uplyft-rating-history')` (array of `{score, date, timestamp}`)
- Single line, blue fill with gradient opacity
- Y-axis: 0–100, X-axis: dates
- If no history: show "Rate your resume to start tracking progress" CTA

**Data sources:**
- Score Breakdown: `localStorage.getItem('resumeRating_results')` → `overallScore`, `atsScore`, `contentScore`, `skillsScore` + derive `grade` from `overallScore`
- Two additional category scores (`Impact & Metrics`, `Formatting`) are derived from the existing scores:
  - `Impact & Metrics` = average of `overallScore` and `atsScore` (reflects measurable impact)
  - `Formatting` = `contentScore` (content quality encompasses formatting/structure)
  - If `categoryRatings` exists in rating results, use those directly instead
- Rating History: `localStorage.getItem('uplyft-rating-history')`

**Empty state:** If no rating results exist, show a centered message: "Rate your resume to see detailed analytics" with a CTA button linking to `/resume-rating`.

### Row 4: Skill Gap + Job Matches

**Grid:** `3fr 2fr`

**Skill Gap Analysis (left):**
- Title: "Skill Gap Analysis"
- Skill pills in a flex-wrap layout:
  - ✓ Matched → green pill (`#dcfce7` bg, `#166534` text)
  - ⚡ Partial → amber pill (`#fef3c7` bg, `#92400e` text)
  - ✗ Missing → red pill (`#fee2e2` bg, `#991b1b` text)
- Summary line below: "✓ N matched · ⚡ N partial · ✗ N gaps · X% coverage"
- Data source: `localStorage.getItem('resumeRating_results')` → `keywordsAnalysis.present` (matched), `keywordsAnalysis.missing` (gaps). Partial = keywords partially matching (optional heuristic).
- If no rating data: "Rate your resume to analyze skill gaps" CTA

**Top Job Matches (right):**
- Title: "Top Job Matches"
- 3 rows, each with: company emoji + **Company** — Role title, match percentage (right-aligned)
- Color coding: ≥85% green, 70-84% amber, <70% slate
- Data source: `getSuitableJobs(3)` API endpoint (already exists)
- If no job data: "Search for jobs to see matches" CTA

### Row 5: Activity + Generated Resumes

**Grid:** `1fr 2fr`

**Recent Activity (left):**
- Title: "Recent Activity"
- 3 most recent activities, each with:
  - Icon in colored background square (24×24px, rounded-6px)
  - Activity title (dark text)
  - Relative timestamp (slate text, e.g., "2 hrs ago")
- Activity types and icons:
  - `resume_rated` → 📊 on `#eff6ff`
  - `resume_enhanced` → ✨ on `#f5f3ff`
  - `job_search` → 💼 on `#fefce8`
  - `resume_tailored` → 🎯 on `#f0fdf4`
  - `resume_built` → 📝 on `#fdf2f8`
- Data source: `dashboardData.activities` from `/dashboard/summary` API + `getUserDocuments()`
- If no activities: "Your activity will appear here as you use Uplyft"

**Generated Resumes (right):**
- Header: "Generated Resumes" + "View All →" link
- Resume rows in `#f8fafc` rounded containers:
  - 📄 icon (14px)
  - File name (bold, dark) + metadata subtitle (8px, slate): "Tailored • Apr 18"
  - View button (blue pill) + Download button (green pill)
- Data source: existing `GeneratedResumes` component logic → `getUserResumes()` API from `api/edit.js`
- View action: opens resume in new tab / modal preview
- Download action: triggers file download (PDF/DOCX)
- If no resumes: "Resumes you create will appear here"

## Components

### New Components
- `frontend/src/components/dashboard/WelcomeHero.jsx` — Welcome greeting card
- `frontend/src/components/dashboard/CreditCard.jsx` — Credit balance mini card
- `frontend/src/components/dashboard/StreakCard.jsx` — Streak counter mini card
- `frontend/src/components/dashboard/QuickActions.jsx` — 5-button action strip
- `frontend/src/components/dashboard/ResumeAnalytics.jsx` — Toggle: Score bars ↔ History trend chart
- `frontend/src/components/dashboard/SkillGapPills.jsx` — Keyword pills with coverage summary
- `frontend/src/components/dashboard/TopJobMatches.jsx` — Top 3 job match rows

### Existing Components (kept, modified)
- `RecentActivityFeed.jsx` — Simplified to show only 3 recent activities, remove streak/goal widgets
- `GeneratedResumes.jsx` — Add View + Download pill buttons, limit to 2-3 recent items

### Removed Components (from dashboard)
- `AIInsightsCoach.jsx` — Removed from dashboard (component file kept for potential future use)
- `SkillGapRadar.jsx` — Replaced by `SkillGapPills.jsx` (pill-based layout, no chart)
- `RecentJobSearches.jsx` — Replaced by `TopJobMatches.jsx` (compact 3-row format)

### Modified Files
- `frontend/src/pages/Dashboard.jsx` — Complete rewrite with bento grid layout
- `frontend/src/components/dashboard/index.js` — Updated exports

## Data Flow

All dashboard data comes from two sources:

1. **API:** `getDashboardSummary()` → streak, activities, stats
2. **API:** `getSuitableJobs(3)` → top job matches
3. **LocalStorage:** `resumeRating_results` → score breakdown, skill gap keywords
4. **LocalStorage:** `uplyft-rating-history` → rating trend data
5. **Zustand:** `useAppStore().credits` → credit balance
6. **LocalStorage:** `userName` → welcome greeting

No new backend endpoints needed. All data sources already exist.

## Styling

- **Framework:** Tailwind CSS (existing)
- **Border radius:** 14px for cards (`rounded-[14px]`)
- **Border:** `border border-[#e2e8f0]` for white cards
- **Spacing:** `gap-3` between grid items, `space-y-3` between rows
- **Text colors:** `#1e293b` (headings), `#475569` (body), `#94a3b8` (labels)
- **Accent:** `#4a93db` (primary blue), `#f59e0b` (amber/streak), `#1a9e60` (green/success)
- **Chart library:** Recharts (already installed, v3.7.0)

## Responsive Behavior

- **Desktop (≥1024px):** Full bento grid as designed
- **Tablet (768-1023px):** Row 1 stacks to `1fr 1fr` + hero full width above. Rows 4-5 stack to single column
- **Mobile (<768px):** All single column, cards stack vertically. Quick actions wrap to 3+2 grid

## Error/Empty States

Each section handles missing data independently:
- No rating results → "Rate your resume to see analytics" with CTA
- No job matches → "Search for jobs to see top matches"
- No activities → "Your activity will appear here"
- No resumes → "Resumes you create will appear here"
- API failure → Retry button on loading error (existing pattern)

## Testing

- Frontend builds cleanly (`npm run build`)
- All sections render with empty data (new user)
- All sections render with populated data
- Toggle switches between Scores and History views
- Quick action buttons navigate correctly
- Responsive at all breakpoints
- CreditBadge in navbar continues to work alongside CreditCard in dashboard

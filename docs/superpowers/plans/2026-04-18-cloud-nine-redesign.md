# Cloud Nine Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign the entire Uplyft website from "Morning Mist" (teal/blue) to "Cloud Nine" (light sky blue/royal blue) theme with realistic blurred clouds, gradient buttons, frosted glass navbar, dark navy footer, and brand rename.

**Architecture:** Hybrid approach — CSS variable swap in `:root` for global cascade (~60% of site), then targeted component rewrites for hardcoded colors (~440 references across 48 files). Hero section gets new SVG clouds and headline. Buttons get gradient + glow treatment.

**Tech Stack:** React 18, Vite 5, Tailwind CSS 3.4, CSS custom properties

**Spec:** `docs/superpowers/specs/2026-04-18-cloud-nine-redesign-design.md`

---

## Color Replacement Map

All tasks reference this mapping. Keep it handy.

| Old Value | New Value | Context |
|-----------|-----------|---------|
| `#1E8C78` / `#1e8c78` | `#4a93db` | Primary accent (was teal) |
| `#2E86C1` / `#2e86c1` | `#2563b8` | Deep accent (was blue) |
| `rgba(30, 140, 120, X)` | `rgba(74, 147, 219, X)` | Teal RGBA → blue RGBA (keep same alpha) |
| `rgba(46, 134, 193, X)` | `rgba(37, 99, 184, X)` | Blue RGBA → deeper blue RGBA (keep same alpha) |
| `var(--accent-purple)` | `var(--accent-primary)` | CSS variable rename |
| `var(--accent-pink)` | `var(--accent-deep)` | CSS variable rename |
| `accent-purple` (Tailwind) | `accent-blue` (Tailwind) | Tailwind class rename |
| `bg-teal-100` | `bg-[rgba(74,147,219,0.1)]` | Tailwind hardcoded teal |
| `bg-teal-50` | `bg-[rgba(74,147,219,0.06)]` | Tailwind hardcoded teal light |
| `text-teal-*` / `border-teal-*` | Equivalent blue values | Tailwind teal classes |
| `#176b5d` | `#3577b5` | Darker hover state |
| `#f4faf7` | `#f5fbff` | Background primary |
| `#f1f4fc` | `#f5fbff` | Background sections |
| `#f8fafb` | `rgba(245,251,255,0.8)` | Pill container bg |

---

## File Structure

### Files Modified (no new files created)

**Global / Foundation:**
1. `frontend/src/index.css` — CSS variables (:root), `.text-gradient`, `.cooked-text`, `.btn-primary`, `.btn-secondary`, `.card`, `.hero-cloud-*`, `.blob-*`, `.orb-*`, `.gradient-border-animated`, `.nav-link-active`, focus/selection styles
2. `frontend/tailwind.config.js` — Color config: rename accent keys, update static values

**Landing Page:**
3. `frontend/src/components/Hero.jsx` — New headline, SVG clouds (replace CSS clouds), badge, emphasis text, animation colors
4. `frontend/src/components/Logo.jsx` — Solid `#2563b8`, weight 900, letter-spacing -2px, remove `.text-gradient`
5. `frontend/src/App.jsx` — HomePage gradient background, footer dark navy redesign, `AuthenticatedLayout` bg
6. `frontend/src/components/Differentiators.jsx` — Icon bg `bg-teal-100` → blue, icon color
7. `frontend/src/components/TechCompaniesScroll.jsx` — Center text gradient, heading gradient
8. `frontend/src/components/Pricing.jsx` — Gradient buttons, badge colors, check icon colors, Razorpay theme, Resumex rename

**Auth/Nav:**
9. `frontend/src/components/Navbar.jsx` — Frosted glass bg, all hardcoded `rgba(30,140,120,...)` borders/colors
10. `frontend/src/pages/LoginPage.jsx` — Spinner color, link colors (`var(--accent-purple)`)

**Dashboard Components:**
11. `frontend/src/components/dashboard/ActionCenter.jsx` — All `#1E8C78`/`#2E86C1` hardcoded refs
12. `frontend/src/components/dashboard/AIInsightsCoach.jsx` — All `#1E8C78`/`#2E86C1` hardcoded refs
13. `frontend/src/components/dashboard/JobApplicationFunnel.jsx` — All `#1E8C78`/`#2E86C1` refs
14. `frontend/src/components/dashboard/RecentActivityFeed.jsx` — All `#1E8C78`/`#2E86C1` refs
15. `frontend/src/components/dashboard/RecentJobSearches.jsx` — All `#1E8C78`/`rgba(30,140,120,...)` refs
16. `frontend/src/components/dashboard/ResumeVersionControl.jsx` — All `#1E8C78`/`#2E86C1` refs
17. `frontend/src/components/dashboard/SkillGapRadar.jsx` — Hardcoded color refs

**Inner Page Components:**
18. `frontend/src/components/CareerOutlookSection.jsx` — Heavy `#1E8C78`/`#2E86C1` usage (~30 refs)
19. `frontend/src/components/MatchScore.jsx` — SVG gradient `#059669 → #2E86C1`
20. `frontend/src/components/CoverLetterPreview.jsx` — Gradient refs
21. `frontend/src/components/EnhanceResume.jsx` — accent-purple refs
22. `frontend/src/components/ResumeRating.jsx` — accent-purple refs
23. `frontend/src/components/ResumeBuilder.jsx` — accent-purple refs
24. `frontend/src/components/ParsingPanel.jsx` — accent-purple/teal refs
25. `frontend/src/components/JobsForYou.jsx` — accent refs
26. `frontend/src/components/InterviewQuestions.jsx` — accent refs
27. `frontend/src/components/GapSuggestions.jsx` — accent refs
28. `frontend/src/components/SkillChips.jsx` — accent refs
29. `frontend/src/components/SkillsToLearn.jsx` — accent refs
30. `frontend/src/components/AtsKeywords.jsx` — accent-purple refs
31. `frontend/src/components/AIEnhanceButton.jsx` — teal refs
32. `frontend/src/components/DemoSection.jsx` — accent refs
33. `frontend/src/components/SampleResumes.jsx` — accent refs
34. `frontend/src/components/MarkdownRenderer.jsx` — accent refs
35. `frontend/src/components/Toast.jsx` — accent refs
36. `frontend/src/components/TypingText.jsx` — accent refs
37. `frontend/src/components/TemplateSelectionModal.jsx` — accent refs
38. `frontend/src/components/ResumePreview.jsx` — accent refs
39. `frontend/src/components/design-transfer/ProcessingStep.jsx` — accent refs
40. `frontend/src/components/design-transfer/ResumeForm.jsx` — accent refs
41. `frontend/src/components/design-transfer/UploadStep.jsx` — accent refs

**Pages:**
42. `frontend/src/pages/Dashboard.jsx` — accent refs
43. `frontend/src/pages/DemoPage.jsx` — accent refs
44. `frontend/src/pages/EvaluationDetailPage.jsx` — accent refs
45. `frontend/src/pages/InsightsPage.jsx` — accent refs
46. `frontend/src/pages/InterviewPrepPage.jsx` — accent refs
47. `frontend/src/pages/PipelinePage.jsx` — hardcoded `#1e8c78`
48. `frontend/src/pages/ScannerSettingsPage.jsx` — accent refs
49. `frontend/src/pages/StoryBankPage.jsx` — accent refs

**Config:**
50. `frontend/src/components/ThemeToggle.jsx` — accent refs
51. `frontend/src/store/useAppStore.js` — `resumex-storage` key (internal, don't rename)
52. `frontend/src/lib/resumeTransfer.js` — `resumex_optimized_resume` key (internal, don't rename)

---

### Task 1: CSS Variables & Tailwind Config (Global Foundation)

**Files:**
- Modify: `frontend/src/index.css:8-30` (`:root` block)
- Modify: `frontend/tailwind.config.js:9-41` (colors block)

This is the highest-leverage change. Updating CSS variables cascades to every component that uses `var(--*)` references automatically.

- [ ] **Step 1: Update CSS variables in `:root`**

Replace the entire `:root` block in `frontend/src/index.css` (lines 8-30):

```css
:root {
    --bg-primary: #f5fbff;
    --bg-secondary: #FFFFFF;
    --bg-elevated: #eef7fd;
    --text-primary: #0f2040;
    --text-secondary: #5a7ea0;
    --text-muted: #7a9ab8;
    --border-subtle: rgba(104, 176, 234, 0.2);
    --border-active: #4a93db;
    --accent-primary: #4a93db;
    --accent-deep: #2563b8;
    --color-success: #1a9e60;
    --color-error: #e84040;
    --color-warning: #d4900a;
    --shadow-card: none;
    --shadow-elevated: none;
    --shadow-glow: none;
    --shadow-soft: none;
    --nav-bg: rgba(255, 255, 255, 0.65);
    --btn-disabled-bg: #e2e8f0;
    --btn-disabled-text: #94a3b8;
}
```

Note: We keep old variable NAMES (`--accent-purple`, `--accent-pink`) as aliases temporarily so components using them don't break before we rename. Add these AFTER the new vars:

```css
/* Legacy aliases — remove after component migration */
--accent-purple: var(--accent-primary);
--accent-pink: var(--accent-deep);
--accent-gold: var(--accent-deep);
```

- [ ] **Step 2: Update focus/selection styles in index.css**

In lines 49-61, update the focus-visible outline and `::selection` background:

```css
*:focus-visible {
    outline: 2px solid var(--accent-primary);
    outline-offset: 2px;
}

::selection {
    background: rgba(74, 147, 219, 0.2);
}
```

- [ ] **Step 3: Update Tailwind config colors**

Replace the colors block in `frontend/tailwind.config.js` (lines 9-41):

```js
colors: {
    'theme-primary': 'var(--bg-primary)',
    'theme-secondary': 'var(--bg-secondary)',
    'theme-elevated': 'var(--bg-elevated)',
    'theme-text': 'var(--text-primary)',
    'theme-text-secondary': 'var(--text-secondary)',
    'theme-text-muted': 'var(--text-muted)',
    'theme-border': 'var(--border-subtle)',
    'theme-border-active': 'var(--border-active)',

    background: 'var(--bg-primary)',
    surface: 'var(--bg-elevated)',
    primary: 'var(--text-primary)',
    secondary: 'var(--text-secondary)',
    muted: 'var(--text-muted)',
    card: 'var(--bg-secondary)',
    border: 'var(--border-subtle)',
    borderLight: 'var(--border-subtle)',

    accent: {
        blue: '#4a93db',
        deep: '#2563b8',
        purple: '#4a93db',
        pink: '#2563b8',
        gold: '#2563b8',
    },

    success: 'var(--color-success)',
    error: 'var(--color-error)',
    warning: 'var(--color-warning)',
},
```

Note: Keep `purple`, `pink`, `gold` keys pointing to new blue values so existing Tailwind classes like `text-accent-purple` still work during migration.

- [ ] **Step 4: Verify build compiles**

Run: `cd frontend && npm run build 2>&1 | tail -20`
Expected: Build succeeds with no errors.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/index.css frontend/tailwind.config.js
git commit -m "feat: update CSS variables and Tailwind config for Cloud Nine theme

Replace Morning Mist teal/blue values with Cloud Nine sky blue palette.
Add legacy aliases for --accent-purple/pink/gold to prevent breakage.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 2: index.css Component Classes (Buttons, Cards, Clouds, Blobs, Gradients)

**Files:**
- Modify: `frontend/src/index.css:71-622` (all `@layer components` and `@layer utilities` classes)

- [ ] **Step 1: Update `.text-gradient` class (line 74-80)**

```css
.text-gradient {
    background: linear-gradient(to right, #4a93db, #2563b8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 700;
}
```

- [ ] **Step 2: Update `.cooked-text` → keep name for now, update colors (lines 83-110)**

```css
.cooked-text {
    font-weight: 700;
    position: relative;
    display: inline-block;
    color: #2563b8;
    -webkit-text-fill-color: #2563b8;
}

.cooked-text::after {
    content: '';
    position: absolute;
    bottom: 0px;
    left: 10%;
    right: 10%;
    height: 8px;
    background: radial-gradient(ellipse at center, rgba(37, 99, 184, 0.4), rgba(74, 147, 219, 0.2), transparent);
    border-radius: 50%;
    filter: blur(5px);
    opacity: 0.5;
    animation: ember-glow 3s ease-in-out infinite;
}
```

Note: We change from gradient text to solid `#2563b8` for the emphasis words per spec. The glow underneath stays as radial-gradient in blue.

- [ ] **Step 3: Update `.btn-primary` (lines 113-128)**

```css
.btn-primary {
    @apply px-6 py-3 font-semibold text-white relative overflow-hidden;
    background: linear-gradient(to top, #78bcf2, #4a93db);
    border: none;
    border-radius: 14px;
    box-shadow: none;
    transition: background 0.3s ease, transform 0.15s ease, box-shadow 0.3s ease;
}

.btn-primary::after {
    content: '';
    position: absolute;
    bottom: -8px;
    left: 50%;
    transform: translateX(-50%);
    width: 65%;
    height: 28px;
    background: radial-gradient(ellipse at center, rgba(136,196,240,0.7), transparent 70%);
    filter: blur(9px);
    border-radius: 50%;
    pointer-events: none;
}

.btn-primary:hover {
    background: linear-gradient(to top, #68b0ea, #3d86ce);
    transform: scale(1.02);
}

.btn-primary:active {
    transform: scale(0.97);
}
```

- [ ] **Step 4: Update `.btn-secondary` (lines 131-152)**

```css
.btn-secondary {
    @apply px-6 py-3 font-medium transition-all duration-300 relative;
    background: transparent;
    color: #4a93db;
    border: 1.5px solid rgba(74, 147, 219, 0.4);
    border-radius: 12px;
}

.btn-secondary span {
    position: relative;
    z-index: 2;
}

.btn-secondary:hover {
    background: rgba(74, 147, 219, 0.06);
}

.btn-secondary:active {
    transform: scale(0.97);
    background: rgba(74, 147, 219, 0.12);
}
```

- [ ] **Step 5: Update `.card` styles (lines 155-171)**

```css
.card {
    @apply p-6 transition-all duration-500 relative overflow-hidden;
    background-color: #ffffff;
    border: 0.5px solid rgba(104, 176, 234, 0.25);
    border-radius: 16px;
    box-shadow: none;
}

.card>* {
    position: relative;
    z-index: 1;
}

.card:hover {
    border-color: rgba(74, 147, 219, 0.35);
    transform: translateY(-2px);
}
```

- [ ] **Step 6: Update hero cloud CSS classes (lines 188-217)**

Replace the entire `.hero-cloud`, `.hero-cloud-1/2/3` block and `@keyframes cloud-drift`. These CSS clouds will be replaced by SVG clouds in the Hero component, but keep the animation for the SVGs:

```css
@keyframes cloud-drift {
    0%, 100% { transform: translateX(0px); }
    50% { transform: translateX(40px); }
}

@keyframes cloud-drift-reverse {
    0%, 100% { transform: translateX(0px); }
    50% { transform: translateX(-30px); }
}
```

Remove the `.hero-cloud`, `.hero-cloud-1`, `.hero-cloud-2`, `.hero-cloud-3` classes entirely — clouds will be inline SVGs in Hero.jsx.

- [ ] **Step 7: Update `.orb-warm` and `.orb-pink` (lines 236-250)**

```css
.orb-warm {
    position: absolute;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, rgba(74, 147, 219, 0.12), rgba(74, 147, 219, 0.06) 50%, transparent 70%);
    filter: blur(80px);
    animation: float 8s ease-in-out infinite;
}

.orb-blue {
    position: absolute;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, rgba(37, 99, 184, 0.10), rgba(37, 99, 184, 0.05) 50%, transparent 70%);
    filter: blur(80px);
    animation: float 10s ease-in-out infinite reverse;
}
```

Note: Rename `.orb-pink` → `.orb-blue`. Need to update references in Differentiators.jsx (Task 6).

- [ ] **Step 8: Update `.blob-1`, `.blob-2`, `.blob-3` (lines 356-387)**

```css
.blob-1 {
    width: 50vw; height: 50vw;
    max-width: 600px; max-height: 600px;
    background: linear-gradient(135deg, #4a93db, #2563b8);
    top: -10%; left: -10%;
    animation-delay: 0s;
}

.blob-2 {
    width: 45vw; height: 45vw;
    max-width: 500px; max-height: 500px;
    background: linear-gradient(135deg, #68b0ea, #eef7fd);
    top: 20%; right: -10%;
    animation-delay: -5s;
}

.blob-3 {
    width: 40vw; height: 40vw;
    max-width: 450px; max-height: 450px;
    background: linear-gradient(135deg, #4a93db, #0f2040);
    bottom: -10%; left: 20%;
    animation-delay: -10s;
}
```

- [ ] **Step 9: Update `.gradient-border-animated` (lines 284-304)**

```css
.gradient-border-animated::before {
    content: '';
    position: absolute;
    inset: 0;
    padding: 2px;
    border-radius: 16px;
    background: linear-gradient(var(--border-angle, 0deg),
            rgba(74,147,219,0.3) 0%,
            #4a93db 33%,
            #2563b8 66%,
            rgba(37,99,184,0.3) 100%);
    -webkit-mask:
        linear-gradient(#fff 0 0) content-box,
        linear-gradient(#fff 0 0);
    mask:
        linear-gradient(#fff 0 0) content-box,
        linear-gradient(#fff 0 0);
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    transition: --border-angle 0.5s ease;
}
```

- [ ] **Step 10: Update `.nav-link-active::after` (lines 495-507)**

```css
.nav-link-active::after {
    content: '';
    position: absolute;
    bottom: 0px;
    left: 50%;
    transform: translateX(-50%);
    width: 10px;
    height: 3px;
    background: linear-gradient(to right, #4a93db, #2563b8);
    border-radius: 3px 3px 0 0;
    box-shadow: none;
    animation: linkExpand 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
}
```

- [ ] **Step 11: Update `.floating-logo-box:hover .logo-box` border color (line 591)**

```css
.floating-logo-box:hover .logo-box {
    transform: translateY(-6px) scale(1.08);
    box-shadow: none;
    border-color: rgba(74, 147, 219, 0.3);
}
```

- [ ] **Step 12: Verify build compiles**

Run: `cd frontend && npm run build 2>&1 | tail -20`
Expected: Build succeeds.

- [ ] **Step 13: Commit**

```bash
git add frontend/src/index.css
git commit -m "feat: update index.css component classes for Cloud Nine theme

Restyle buttons (gradient + glow), cards, clouds, blobs, orbs,
gradient text, nav link active, and animated border to Cloud Nine palette.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 3: Hero Section (SVG Clouds, New Headline, Badge, CTAs)

**Files:**
- Modify: `frontend/src/components/Hero.jsx` (entire file)

- [ ] **Step 1: Update `missingSkillsVariations` color classes (lines 86-89)**

Replace all teal references in the skill variation objects. For each variation's `skill2`:
- `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`
- `bg-teal-50/80` → `bg-[rgba(74,147,219,0.06)]`
- `border-teal-200` → `border-[rgba(74,147,219,0.2)]`
- `bg-teal-100/80` → `bg-[rgba(74,147,219,0.1)]`
- `bg-[var(--accent-purple)]` → `bg-[var(--accent-primary)]`

Apply to all 4 variation objects (lines 86-89).

- [ ] **Step 2: Update `AnimatedMissingSkillsBackground` icon and scanner colors (lines 129-165)**

- Line 131: `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`
- Line 144: Both `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`
- Line 144: `bg-[var(--accent-purple)]` → `bg-[var(--accent-primary)]`

- [ ] **Step 3: Replace CSS cloud divs with SVG clouds in the Hero component (lines 197-200)**

Remove:
```jsx
<div className="hero-cloud hero-cloud-1" />
<div className="hero-cloud hero-cloud-2" />
<div className="hero-cloud hero-cloud-3" />
```

Replace with 5 realistic SVG cloud shapes — all blurred (light 18px or medium 25px):

```jsx
{/* Cloud 1: Large, left edge, peeking in — medium blur */}
<div className="absolute pointer-events-none z-0" style={{
    top: '35%', left: '-8%', width: '450px', height: '180px',
    filter: 'blur(25px)', opacity: 0.50,
    animation: 'cloud-drift 28s ease-in-out infinite'
}}>
    <svg viewBox="0 0 450 180" fill="white" xmlns="http://www.w3.org/2000/svg">
        <path d="M60,160 C20,160 0,140 0,115 C0,90 15,75 35,70 C30,50 45,25 75,18 C95,13 115,20 130,35 C145,15 170,5 200,5 C230,5 250,18 260,40 C275,25 300,18 325,22 C355,28 375,50 375,75 C390,68 415,72 430,85 C445,98 450,115 440,130 C450,145 445,160 430,160 Z" />
    </svg>
</div>

{/* Cloud 2: Wide, right side, upper — light blur */}
<div className="absolute pointer-events-none z-0" style={{
    top: '12%', right: '-5%', width: '380px', height: '150px',
    filter: 'blur(18px)', opacity: 0.55,
    animation: 'cloud-drift-reverse 25s ease-in-out infinite'
}}>
    <svg viewBox="0 0 380 150" fill="white" xmlns="http://www.w3.org/2000/svg">
        <path d="M50,130 C15,130 0,110 0,90 C0,70 12,55 30,50 C25,35 40,15 65,10 C85,5 105,12 120,28 C135,10 155,0 185,0 C210,0 230,12 240,30 C255,18 275,12 295,15 C320,20 340,40 340,60 C355,55 370,62 378,78 C380,95 375,115 360,125 C370,130 365,130 350,130 Z" />
    </svg>
</div>

{/* Cloud 3: Small, upper left — medium blur */}
<div className="absolute pointer-events-none z-0" style={{
    top: '8%', left: '15%', width: '220px', height: '90px',
    filter: 'blur(25px)', opacity: 0.40,
}}>
    <svg viewBox="0 0 220 90" fill="white" xmlns="http://www.w3.org/2000/svg">
        <path d="M30,75 C10,75 0,60 0,48 C0,35 10,25 22,22 C20,12 30,2 50,0 C65,-2 78,5 88,15 C98,5 112,0 130,0 C150,0 165,10 172,25 C182,18 195,15 208,20 C218,25 220,40 218,52 C220,65 215,75 200,75 Z" />
    </svg>
</div>

{/* Cloud 4: Wide atmospheric, bottom — medium blur */}
<div className="absolute pointer-events-none z-0" style={{
    bottom: '5%', left: '20%', width: '500px', height: '140px',
    filter: 'blur(25px)', opacity: 0.35,
    animation: 'cloud-drift 30s ease-in-out infinite 3s'
}}>
    <svg viewBox="0 0 500 140" fill="white" xmlns="http://www.w3.org/2000/svg">
        <path d="M70,120 C25,120 0,100 0,80 C0,58 18,42 42,38 C38,20 55,2 85,0 C110,-2 130,8 148,22 C165,5 190,-5 220,3 C245,10 260,28 265,48 C280,35 305,28 330,32 C360,38 380,58 380,78 C400,70 425,72 445,85 C465,98 475,112 470,120 Z" />
    </svg>
</div>

{/* Cloud 5: Accent wisp, right middle — light blur */}
<div className="absolute pointer-events-none z-0" style={{
    top: '50%', right: '8%', width: '200px', height: '80px',
    filter: 'blur(18px)', opacity: 0.45,
    animation: 'cloud-drift-reverse 22s ease-in-out infinite 2s'
}}>
    <svg viewBox="0 0 200 80" fill="white" xmlns="http://www.w3.org/2000/svg">
        <path d="M25,65 C8,65 0,52 0,40 C0,28 8,18 20,15 C18,8 25,0 42,0 C55,0 65,6 72,15 C80,5 95,0 112,2 C130,5 142,18 145,32 C155,28 168,30 178,40 C188,50 190,62 182,65 Z" />
    </svg>
</div>
```

- [ ] **Step 4: Update floating shape icon colors (lines 228-247)**

Replace all instances of:
- `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`
- `text-[var(--accent-pink)]` → `text-[var(--accent-deep)]`

4 SVG shape elements total.

- [ ] **Step 5: Update badge/pill (lines 252-268)**

Replace the badge `className` and `style` to use Cloud Nine colors:
- `bg-[var(--bg-elevated)]` → keep or use `bg-white/70`
- `border-[var(--border-subtle)]` → keep
- `hover:border-[var(--accent-purple)]` → `hover:border-[var(--accent-primary)]`

- [ ] **Step 6: Update headline text (lines 271-273)**

Replace:
```jsx
<h1 className="text-5xl md:text-7xl lg:text-[5rem] font-semibold mb-6 text-primary leading-tight tracking-tight">
    Built To Land You <br></br>interviews in this <br></br><span className="cooked-text">cooked</span> Job market.
</h1>
```

With:
```jsx
<h1 className="text-5xl md:text-7xl lg:text-[5rem] font-black mb-6 text-primary leading-tight tracking-tight">
    The market is <span className="cooked-text">brutal</span>.<br/>
    Your resume should be <span className="cooked-text">bulletproof</span>.
</h1>
```

- [ ] **Step 7: Verify build compiles**

Run: `cd frontend && npm run build 2>&1 | tail -20`
Expected: Build succeeds.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/components/Hero.jsx
git commit -m "feat: redesign Hero with SVG clouds and new headline

Replace CSS ellipse clouds with realistic blurred SVG cloud shapes.
New headline: 'The market is brutal. Your resume should be bulletproof.'
Update all accent colors to Cloud Nine palette.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 4: Logo + App.jsx (HomePage Gradient, Footer, Layout Background)

**Files:**
- Modify: `frontend/src/components/Logo.jsx`
- Modify: `frontend/src/App.jsx`

- [ ] **Step 1: Update Logo.jsx**

Replace entire component:

```jsx
import React from 'react';
import { NavLink } from 'react-router-dom';

const Logo = ({ className = '', white = false }) => {
    return (
        <NavLink to="/" className="flex items-center gap-2 z-50">
            <span
                className={`text-3xl font-black tracking-tight ${className}`}
                style={{
                    fontFamily: '"Inter", "Helvetica Neue", Helvetica, Arial, sans-serif',
                    letterSpacing: '-2px',
                    color: white ? '#ffffff' : '#2563b8',
                }}
            >
                Uplyft
            </span>
        </NavLink>
    );
};

export default Logo;
```

Note: Added `white` prop for footer use. Removed `.text-gradient` class, uses solid `#2563b8`.

- [ ] **Step 2: Update App.jsx — HomePage gradient background (line 23-25)**

Replace:
```jsx
background: 'linear-gradient(180deg, #f4faf7 0%, #eef7fb 40%, #f1f4fc 100%)'
```

With:
```jsx
background: 'linear-gradient(180deg, #c8e8f8 0%, #dff0fb 30%, #eef7fd 65%, #f5fbff 100%)'
```

- [ ] **Step 3: Update App.jsx — Footer (line 29)**

Replace the simple footer:
```jsx
<footer className="text-center py-10 text-[var(--text-muted)] border-t" style={{ borderColor: 'var(--border-subtle)' }}>
    <p className="text-sm">© 2026 Uplyft. Built to win interviews.</p>
</footer>
```

With a proper dark navy footer:
```jsx
<footer style={{ backgroundColor: '#0f2040' }} className="py-12 px-6">
    <div className="max-w-6xl mx-auto">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
            <Logo white />
            <div className="flex items-center gap-6">
                <a href="#" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>About</a>
                <a href="#" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>Privacy</a>
                <a href="#" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>Terms</a>
            </div>
        </div>
        <div className="mt-8 pt-6" style={{ borderTop: '1px solid rgba(255,255,255,0.1)' }}>
            <p className="text-center text-sm" style={{ color: 'rgba(255,255,255,0.4)' }}>
                © 2026 Uplyft. Built to win interviews.
            </p>
        </div>
    </div>
</footer>
```

- [ ] **Step 4: Update AuthenticatedLayout background (line 49)**

Replace:
```jsx
<div className="min-h-screen bg-white">
```

With:
```jsx
<div className="min-h-screen" style={{ backgroundColor: 'var(--bg-primary)' }}>
```

- [ ] **Step 5: Verify build compiles**

Run: `cd frontend && npm run build 2>&1 | tail -20`
Expected: Build succeeds.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/Logo.jsx frontend/src/App.jsx
git commit -m "feat: redesign Logo, HomePage gradient, footer for Cloud Nine

Logo: solid #2563b8, weight 900, letter-spacing -2px, white prop for footer.
HomePage: sky gradient #c8e8f8 → #f5fbff.
Footer: dark navy #0f2040 background.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 5: Navbar — Frosted Glass + Color Updates

**Files:**
- Modify: `frontend/src/components/Navbar.jsx`

- [ ] **Step 1: Update navbar `<nav>` element (line 95)**

Replace:
```jsx
<nav className="border-b sticky top-0 z-50" style={{ backgroundColor: '#ffffff', borderColor: 'rgba(30, 140, 120, 0.15)' }}>
```

With:
```jsx
<nav className="border-b sticky top-0 z-50" style={{ backgroundColor: 'rgba(255,255,255,0.65)', backdropFilter: 'blur(16px)', WebkitBackdropFilter: 'blur(16px)', borderColor: 'rgba(104,176,234,0.2)' }}>
```

- [ ] **Step 2: Update pill container backgrounds (lines 106, 133)**

Replace both instances of:
```jsx
style={{ backgroundColor: '#f8fafb', borderColor: 'rgba(30, 140, 120, 0.15)' }}
```

With:
```jsx
style={{ backgroundColor: 'rgba(245,251,255,0.8)', borderColor: 'rgba(104,176,234,0.2)' }}
```

- [ ] **Step 3: Update active nav link border colors (lines 121, 149)**

Replace both instances of:
```jsx
borderColor: isActive ? 'rgba(30, 140, 120, 0.2)' : 'transparent',
```

With:
```jsx
borderColor: isActive ? 'rgba(74,147,219,0.2)' : 'transparent',
```

- [ ] **Step 4: Update sign-out button border (line 179)**

Replace:
```jsx
style={{ borderColor: 'rgba(30, 140, 120, 0.15)', color: 'var(--text-muted)', backgroundColor: 'transparent' }}
```

With:
```jsx
style={{ borderColor: 'rgba(104,176,234,0.2)', color: 'var(--text-muted)', backgroundColor: 'transparent' }}
```

- [ ] **Step 5: Update mobile nav active styles (lines 201-204)**

Replace:
```jsx
color: isActive ? 'var(--accent-purple)' : 'var(--text-muted)',
backgroundColor: isActive ? 'rgba(30, 140, 120, 0.08)' : 'transparent',
borderColor: isActive ? 'rgba(30, 140, 120, 0.2)' : 'transparent',
```

With:
```jsx
color: isActive ? 'var(--accent-primary)' : 'var(--text-muted)',
backgroundColor: isActive ? 'rgba(74,147,219,0.08)' : 'transparent',
borderColor: isActive ? 'rgba(74,147,219,0.2)' : 'transparent',
```

- [ ] **Step 6: Verify build and commit**

```bash
cd frontend && npm run build 2>&1 | tail -20
git add frontend/src/components/Navbar.jsx
git commit -m "feat: frosted glass navbar for Cloud Nine theme

Frosted glass: rgba(255,255,255,0.65) + backdrop-filter blur(16px).
Replace all teal RGBA borders with Cloud Nine blue palette.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 6: Landing Page Components (Differentiators, TechCompaniesScroll, Pricing)

**Files:**
- Modify: `frontend/src/components/Differentiators.jsx`
- Modify: `frontend/src/components/TechCompaniesScroll.jsx`
- Modify: `frontend/src/components/Pricing.jsx`

- [ ] **Step 1: Update Differentiators.jsx**

Line 41: `orb-pink` → `orb-blue` (class was renamed in Task 2)

Line 60: `bg-teal-100` → `bg-[rgba(74,147,219,0.1)]`

Line 61: `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`

- [ ] **Step 2: Update TechCompaniesScroll.jsx — center text gradient (lines 188-193)**

Replace:
```jsx
background: 'linear-gradient(135deg, rgba(30,140,120,0.10), rgba(46,134,193,0.10))',
```

With:
```jsx
background: 'linear-gradient(135deg, rgba(74,147,219,0.10), rgba(37,99,184,0.10))',
```

- [ ] **Step 3: Update Pricing.jsx — all hardcoded color references**

Use sed-style replacements:

1. Line 113: `"theme": { "color": "#1E8C78" }` → `"theme": { "color": "#4a93db" }`
2. Line 148: `'Try Resumex free'` → `'Try Uplyft free'`
3. Line 204: `from-[#1E8C78] via-[#2E86C1] to-[#2E86C1]` → `from-[#4a93db] via-[#2563b8] to-[#2563b8]`
4. Line 218: `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`
5. Line 222, 266, 280, 368, 370 (multiple): `text-[#1E8C78]` → `text-[#4a93db]`
6. Line 296: `bg-teal-100/30` → `bg-[rgba(74,147,219,0.12)]`
7. Line 321: `from-[#1E8C78] via-[#2E86C1] to-[#2E86C1]` → `from-[#4a93db] via-[#2563b8] to-[#2563b8]`
8. Line 356: `bg-[#f1f4fc]` → `bg-[#f5fbff]`

- [ ] **Step 4: Verify build and commit**

```bash
cd frontend && npm run build 2>&1 | tail -20
git add frontend/src/components/Differentiators.jsx frontend/src/components/TechCompaniesScroll.jsx frontend/src/components/Pricing.jsx
git commit -m "feat: update landing page components for Cloud Nine theme

Differentiators: blue icon backgrounds, renamed orb-blue.
TechCompaniesScroll: blue center text gradient.
Pricing: blue gradients, Razorpay theme, brand rename.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 7: LoginPage + MatchScore

**Files:**
- Modify: `frontend/src/pages/LoginPage.jsx`
- Modify: `frontend/src/components/MatchScore.jsx`

- [ ] **Step 1: Update LoginPage.jsx**

Line 119: `border-[#1E8C78]` → `border-[#4a93db]`

Lines 139, 142, 150: `text-[var(--accent-purple)]` → `text-[var(--accent-primary)]`

- [ ] **Step 2: Update MatchScore.jsx SVG gradient (lines 40-43)**

Replace:
```jsx
<stop offset="0%" stopColor="#059669" />
<stop offset="100%" stopColor="#2E86C1" />
```

With:
```jsx
<stop offset="0%" stopColor="#68b0ea" />
<stop offset="100%" stopColor="#4a93db" />
```

- [ ] **Step 3: Verify build and commit**

```bash
cd frontend && npm run build 2>&1 | tail -20
git add frontend/src/pages/LoginPage.jsx frontend/src/components/MatchScore.jsx
git commit -m "feat: update LoginPage and MatchScore for Cloud Nine

Spinner, link colors, and score gradient updated to blue palette.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 8: Dashboard Components — Bulk Color Migration

**Files:**
- Modify: All 7 dashboard component files

This task uses batch `sed` to replace all hardcoded teal/blue references in dashboard components. All replacements follow the Color Replacement Map at the top.

- [ ] **Step 1: Run sed replacements on all dashboard components**

```bash
cd frontend/src/components/dashboard

# Replace all hardcoded hex colors
for f in ActionCenter.jsx AIInsightsCoach.jsx JobApplicationFunnel.jsx RecentActivityFeed.jsx RecentJobSearches.jsx ResumeVersionControl.jsx SkillGapRadar.jsx; do
    sed -i '' \
        -e "s/#1E8C78/#4a93db/g" \
        -e "s/#1e8c78/#4a93db/g" \
        -e "s/#2E86C1/#2563b8/g" \
        -e "s/#2e86c1/#2563b8/g" \
        -e "s/#176b5d/#3577b5/g" \
        -e "s/rgba(30, 140, 120/rgba(74, 147, 219/g" \
        -e "s/rgba(30,140,120/rgba(74,147,219/g" \
        -e "s/rgba(46, 134, 193/rgba(37, 99, 184/g" \
        -e "s/rgba(46,134,193/rgba(37,99,184/g" \
        "$f"
done
```

- [ ] **Step 2: Verify no old references remain**

```bash
grep -n '#1E8C78\|#1e8c78\|#2E86C1\|#2e86c1\|rgba(30, 140, 120\|rgba(30,140,120\|rgba(46, 134, 193\|rgba(46,134,193' *.jsx
```

Expected: No output (all replaced).

- [ ] **Step 3: Verify build and commit**

```bash
cd /path/to/frontend && npm run build 2>&1 | tail -20
git add frontend/src/components/dashboard/
git commit -m "feat: migrate dashboard components to Cloud Nine palette

Bulk replace all #1E8C78, #2E86C1, and teal RGBA values with
Cloud Nine blue equivalents across 7 dashboard components.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 9: Inner Page Components — Bulk Color Migration

**Files:**
- Modify: ~25 component files and ~8 page files

Same batch approach as Task 8, applied to remaining components and pages.

- [ ] **Step 1: Run sed replacements on all remaining components**

```bash
cd frontend/src/components

for f in CareerOutlookSection.jsx CoverLetterPreview.jsx EnhanceResume.jsx ResumeRating.jsx ResumeBuilder.jsx ParsingPanel.jsx JobsForYou.jsx InterviewQuestions.jsx GapSuggestions.jsx SkillChips.jsx SkillsToLearn.jsx AtsKeywords.jsx AIEnhanceButton.jsx DemoSection.jsx SampleResumes.jsx MarkdownRenderer.jsx Toast.jsx TypingText.jsx TemplateSelectionModal.jsx ResumePreview.jsx ThemeToggle.jsx; do
    [ -f "$f" ] && sed -i '' \
        -e "s/#1E8C78/#4a93db/g" \
        -e "s/#1e8c78/#4a93db/g" \
        -e "s/#2E86C1/#2563b8/g" \
        -e "s/#2e86c1/#2563b8/g" \
        -e "s/#176b5d/#3577b5/g" \
        -e "s/rgba(30, 140, 120/rgba(74, 147, 219/g" \
        -e "s/rgba(30,140,120/rgba(74,147,219/g" \
        -e "s/rgba(46, 134, 193/rgba(37, 99, 184/g" \
        -e "s/rgba(46,134,193/rgba(37,99,184/g" \
        -e "s/accent-purple/accent-primary/g" \
        -e "s/bg-teal-100/bg-[rgba(74,147,219,0.1)]/g" \
        -e "s/bg-teal-50/bg-[rgba(74,147,219,0.06)]/g" \
        "$f"
done

# Also update design-transfer subcomponents
cd design-transfer
for f in ProcessingStep.jsx ResumeForm.jsx UploadStep.jsx; do
    [ -f "$f" ] && sed -i '' \
        -e "s/#1E8C78/#4a93db/g" \
        -e "s/#1e8c78/#4a93db/g" \
        -e "s/#2E86C1/#2563b8/g" \
        -e "s/#2e86c1/#2563b8/g" \
        -e "s/rgba(30, 140, 120/rgba(74, 147, 219/g" \
        -e "s/rgba(30,140,120/rgba(74,147,219/g" \
        -e "s/rgba(46, 134, 193/rgba(37, 99, 184/g" \
        -e "s/rgba(46,134,193/rgba(37,99,184/g" \
        -e "s/accent-purple/accent-primary/g" \
        "$f"
done
```

- [ ] **Step 2: Run sed replacements on all page files**

```bash
cd frontend/src/pages

for f in Dashboard.jsx DemoPage.jsx EvaluationDetailPage.jsx InsightsPage.jsx InterviewPrepPage.jsx PipelinePage.jsx ScannerSettingsPage.jsx StoryBankPage.jsx; do
    [ -f "$f" ] && sed -i '' \
        -e "s/#1E8C78/#4a93db/g" \
        -e "s/#1e8c78/#4a93db/g" \
        -e "s/#2E86C1/#2563b8/g" \
        -e "s/#2e86c1/#2563b8/g" \
        -e "s/#176b5d/#3577b5/g" \
        -e "s/rgba(30, 140, 120/rgba(74, 147, 219/g" \
        -e "s/rgba(30,140,120/rgba(74,147,219/g" \
        -e "s/rgba(46, 134, 193/rgba(37, 99, 184/g" \
        -e "s/rgba(46,134,193/rgba(37,99,184/g" \
        -e "s/accent-purple/accent-primary/g" \
        -e "s/bg-teal-100/bg-[rgba(74,147,219,0.1)]/g" \
        -e "s/bg-teal-50/bg-[rgba(74,147,219,0.06)]/g" \
        "$f"
done
```

- [ ] **Step 3: Verify ALL old references are gone across entire frontend**

```bash
cd frontend/src
grep -rn '#1E8C78\|#1e8c78\|#2E86C1\|#2e86c1\|rgba(30, 140, 120\|rgba(30,140,120\|rgba(46, 134, 193\|rgba(46,134,193\|accent-purple\|bg-teal-100\|bg-teal-50' --include='*.jsx' --include='*.js' --include='*.css' | grep -v node_modules | grep -v 'accent-primary'
```

Expected: No output (or only internal storage key references like `resumex-storage`).

If any refs remain, fix them manually.

- [ ] **Step 4: Verify build and commit**

```bash
cd frontend && npm run build 2>&1 | tail -20
git add frontend/src/components/ frontend/src/pages/
git commit -m "feat: migrate all inner components and pages to Cloud Nine

Bulk replace hardcoded teal/blue colors, accent-purple references,
and teal Tailwind classes across ~30 component and page files.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 10: Brand Rename (Resumex → Uplyft) + Final Cleanup

**Files:**
- Modify: `frontend/src/components/Pricing.jsx` (already done in Task 6, verify)
- Verify: `frontend/src/store/useAppStore.js` (internal key — do NOT rename)
- Verify: `frontend/src/lib/resumeTransfer.js` (internal key — do NOT rename)

- [ ] **Step 1: Verify "Resumex" user-facing text is gone**

```bash
cd frontend/src
grep -rn 'Resumex' --include='*.jsx' --include='*.js' | grep -v 'resumex_' | grep -v 'resumex-storage'
```

Expected: No output. If any remain, replace with "Uplyft".

Note: `resumex_country`, `resumex_country_ts`, `resumex_country_name`, `resumex_optimized_resume`, `resumex-storage` are internal localStorage keys — do NOT rename these to avoid breaking existing users' cached data.

- [ ] **Step 2: Remove legacy CSS variable aliases (cleanup)**

In `frontend/src/index.css`, remove the legacy aliases added in Task 1:
```css
--accent-purple: var(--accent-primary);
--accent-pink: var(--accent-deep);
--accent-gold: var(--accent-deep);
```

Only do this AFTER confirming no remaining `var(--accent-purple)` references exist:
```bash
grep -rn 'accent-purple\|accent-pink\|accent-gold' frontend/src --include='*.jsx' --include='*.js' | grep -v node_modules
```

- [ ] **Step 3: Remove old Tailwind accent keys (cleanup)**

In `frontend/tailwind.config.js`, remove the legacy accent keys:
```js
accent: {
    blue: '#4a93db',
    deep: '#2563b8',
    // Remove these:
    // purple: '#4a93db',
    // pink: '#2563b8',
    // gold: '#2563b8',
},
```

Only if no `accent-purple` / `accent-pink` / `accent-gold` Tailwind classes remain.

- [ ] **Step 4: Rename `.orb-pink` → `.orb-blue` references**

Verify all `.orb-pink` usages have been updated to `.orb-blue`:
```bash
grep -rn 'orb-pink' frontend/src --include='*.jsx' --include='*.css'
```

Fix any remaining references.

- [ ] **Step 5: Final build verification**

```bash
cd frontend && npm run build 2>&1 | tail -20
```

Expected: Build succeeds with zero errors.

- [ ] **Step 6: Commit**

```bash
git add -A frontend/src/
git commit -m "feat: final cleanup — remove legacy aliases, verify brand rename

Remove --accent-purple/pink/gold CSS aliases and Tailwind accent keys.
Verify all Resumex user-facing text replaced with Uplyft.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 11: Final Verification & Summary

- [ ] **Step 1: Full grep audit for any remaining old theme values**

```bash
cd frontend/src
echo "=== Hex colors ==="
grep -rn '#1E8C78\|#1e8c78\|#2E86C1\|#2e86c1\|#059669' --include='*.jsx' --include='*.js' --include='*.css' | grep -v node_modules | grep -v '.md'

echo "=== RGBA colors ==="
grep -rn 'rgba(30, 140, 120\|rgba(30,140,120\|rgba(46, 134, 193\|rgba(46,134,193' --include='*.jsx' --include='*.js' --include='*.css' | grep -v node_modules

echo "=== Old variable names ==="
grep -rn 'accent-purple\|accent-pink\|accent-gold' --include='*.jsx' --include='*.js' --include='*.css' | grep -v node_modules

echo "=== Teal Tailwind ==="
grep -rn 'bg-teal\|text-teal\|border-teal' --include='*.jsx' --include='*.js' | grep -v node_modules

echo "=== Brand ==="
grep -rn 'Resumex' --include='*.jsx' --include='*.js' | grep -v 'resumex_\|resumex-' | grep -v node_modules
```

Expected: All empty (no output).

- [ ] **Step 2: Production build succeeds**

```bash
cd frontend && npm run build
```

Expected: Build succeeds, `dist/` directory created.

- [ ] **Step 3: Dev server starts without errors**

```bash
cd frontend && npm run dev
```

Expected: Vite dev server starts on localhost. Open in browser to visually verify.

---

# Cosmic Dusk Theme Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the light-only blue theme with a full dark/light mode "Cosmic Dusk" system using CSS variables, a purple→pink→gold gradient identity, and a persistent theme toggle.

**Architecture:** CSS custom properties on `:root` (light) and `.dark` (dark) class. Tailwind config references these variables. A `useTheme` hook manages localStorage persistence + system preference detection. A ThemeToggle component in the Navbar switches modes. All components use semantic Tailwind classes that resolve to CSS variables.

**Tech Stack:** React 18, Vite 5, Tailwind CSS 3, Zustand (existing), lucide-react (existing), localStorage

---

## File Structure

**New files:**
- `frontend/src/hooks/useTheme.js` — Theme hook (localStorage + system preference + class toggle)
- `frontend/src/components/ThemeToggle.jsx` — Animated sun/moon toggle component

**Core modifications (theme foundation):**
- `frontend/src/index.css` — CSS variables, all gradient/color/shadow updates
- `frontend/tailwind.config.js` — CSS variable color palette, darkMode: 'class'
- `frontend/src/App.jsx` — Theme initialization, landing page gradient update
- `frontend/src/components/Navbar.jsx` — Add ThemeToggle, update colors

**Component color updates (systematic):**
- `frontend/src/components/Hero.jsx`
- `frontend/src/components/Differentiators.jsx`
- `frontend/src/components/Pricing.jsx`
- `frontend/src/components/TechCompaniesScroll.jsx`
- `frontend/src/components/Logo.jsx`
- `frontend/src/pages/Dashboard.jsx`
- `frontend/src/pages/LoginPage.jsx`
- `frontend/src/components/ResumeRating.jsx`
- `frontend/src/components/EnhanceResume.jsx`
- `frontend/src/components/ResumeBuilder.jsx`
- `frontend/src/components/JobsForYou.jsx`
- `frontend/src/components/Toast.jsx`
- `frontend/src/components/MatchScore.jsx`
- `frontend/src/components/AtsKeywords.jsx`
- `frontend/src/components/SkillChips.jsx`
- `frontend/src/components/GapSuggestions.jsx`
- `frontend/src/components/InterviewQuestions.jsx`
- `frontend/src/components/CoverLetterPreview.jsx`
- `frontend/src/components/CareerOutlookSection.jsx`
- `frontend/src/components/SkillsToLearn.jsx`
- `frontend/src/components/SampleResumes.jsx`
- `frontend/src/components/ParsingPanel.jsx`
- `frontend/src/components/MarkdownRenderer.jsx`
- `frontend/src/components/TypingText.jsx`
- `frontend/src/components/AIEnhanceButton.jsx`
- `frontend/src/components/TemplateSelectionModal.jsx`
- `frontend/src/components/design-transfer/UploadStep.jsx`
- `frontend/src/components/design-transfer/EditorStep.jsx`
- `frontend/src/components/design-transfer/ProcessingStep.jsx`
- `frontend/src/components/design-transfer/DesignTransferFlow.jsx`
- `frontend/src/components/dashboard/ActionCenter.jsx`
- `frontend/src/components/dashboard/AIInsightsCoach.jsx`
- `frontend/src/components/dashboard/GeneratedResumes.jsx`
- `frontend/src/components/dashboard/JobApplicationFunnel.jsx`
- `frontend/src/components/dashboard/RecentActivityFeed.jsx`
- `frontend/src/components/dashboard/ResumeVersionControl.jsx`
- `frontend/src/components/dashboard/SkillGapRadar.jsx`
- `frontend/src/pages/TailorResumePage.jsx`
- `frontend/src/pages/ResumeRatingPage.jsx`
- `frontend/src/pages/EnhanceResumePage.jsx`
- `frontend/src/pages/ResumeBuilderPage.jsx`
- `frontend/src/pages/JobsForYouPage.jsx`
- `frontend/src/pages/DemoPage.jsx`
- `frontend/src/pages/DesignTransferPage.jsx`

---

## Color Reference (use throughout all tasks)

### CSS Variables

```
LIGHT MODE (:root)                    DARK MODE (.dark)
--bg-primary:     #FAF9FF             #0B0613
--bg-secondary:   #FFFFFF             #120A1F
--bg-elevated:    #F1ECFF             #1A102B
--text-primary:   #1A102B             #EAEAF0
--text-secondary: #5C5470             #A89BBF
--text-muted:     #8A82A3             #6E6485
--border-subtle:  rgba(26,16,43,0.08) rgba(255,255,255,0.06)
--border-active:  #7B3FE4             #7B3FE4
--accent-purple:  #7B3FE4             #7B3FE4
--accent-pink:    #D96BD8             #D96BD8
--accent-gold:    #F4A949             #F4A949
--color-success:  #059669             #34D399
--color-error:    #DC2626             #F87171
--color-warning:  #D97706             #FBBF24
--shadow-card:    (light shadows)     (dark shadows)
--shadow-elevated:(light shadows)     (dark shadows)
--nav-bg:         rgba(250,249,255,0.8)  rgba(26,16,43,0.8)
--btn-disabled-bg:#E8E5F0             #2A1F3D
--btn-disabled-text:#8A82A3           #6E6485
```

### Brand Gradient (same both modes)
`linear-gradient(135deg, #7B3FE4, #D96BD8, #F4A949)`

### Tailwind Class Mapping
```
Old                          → New
bg-white                     → bg-theme-primary
bg-surface, bg-sky-50,       → bg-theme-secondary
  bg-[#f0f7ff], bg-gray-50
bg-white/80 (nav glass)      → bg-theme-nav
text-gray-900, text-primary, → text-theme-primary
  text-[#262626]
text-gray-600, text-gray-500,→ text-theme-secondary
  text-secondary
text-gray-400, text-gray-300,→ text-theme-muted
  text-muted
border-gray-200,             → border-theme
  border-slate-200,
  border-borderLight,
  border-sky-100
```

---

### Task 1: CSS Variables and Core Styles

**Files:**
- Modify: `frontend/src/index.css` (complete rewrite of color values)

This is the foundation. Every other task depends on these variables existing.

- [ ] **Step 1: Add CSS variables to `:root` and `.dark` in the `@layer base` section**

Replace the entire `@layer base` block (lines 7-41) with:

```css
@layer base {
    :root {
        /* Backgrounds */
        --bg-primary: #FAF9FF;
        --bg-secondary: #FFFFFF;
        --bg-elevated: #F1ECFF;

        /* Text */
        --text-primary: #1A102B;
        --text-secondary: #5C5470;
        --text-muted: #8A82A3;

        /* Borders */
        --border-subtle: rgba(26, 16, 43, 0.08);
        --border-active: #7B3FE4;

        /* Accent */
        --accent-purple: #7B3FE4;
        --accent-pink: #D96BD8;
        --accent-gold: #F4A949;

        /* Semantic */
        --color-success: #059669;
        --color-error: #DC2626;
        --color-warning: #D97706;

        /* Shadows */
        --shadow-card: 0 1px 3px rgba(26, 16, 43, 0.04), 0 4px 12px rgba(26, 16, 43, 0.03);
        --shadow-elevated: 0 4px 24px -4px rgba(26, 16, 43, 0.08), 0 8px 32px -8px rgba(26, 16, 43, 0.06);
        --shadow-glow: 0 10px 30px rgba(123, 63, 228, 0.15);
        --shadow-soft: 0 2px 8px -2px rgba(26, 16, 43, 0.05), 0 4px 16px -4px rgba(26, 16, 43, 0.05);

        /* Nav */
        --nav-bg: rgba(250, 249, 255, 0.8);

        /* Button disabled */
        --btn-disabled-bg: #E8E5F0;
        --btn-disabled-text: #8A82A3;
    }

    .dark {
        --bg-primary: #0B0613;
        --bg-secondary: #120A1F;
        --bg-elevated: #1A102B;

        --text-primary: #EAEAF0;
        --text-secondary: #A89BBF;
        --text-muted: #6E6485;

        --border-subtle: rgba(255, 255, 255, 0.06);
        --border-active: #7B3FE4;

        --color-success: #34D399;
        --color-error: #F87171;
        --color-warning: #FBBF24;

        --shadow-card: 0 1px 3px rgba(0, 0, 0, 0.3), 0 4px 12px rgba(0, 0, 0, 0.2);
        --shadow-elevated: 0 4px 24px rgba(0, 0, 0, 0.4), 0 8px 32px rgba(0, 0, 0, 0.3);
        --shadow-glow: 0 10px 30px rgba(123, 63, 228, 0.25);
        --shadow-soft: 0 2px 8px rgba(0, 0, 0, 0.2), 0 4px 16px rgba(0, 0, 0, 0.15);

        --nav-bg: rgba(26, 16, 43, 0.8);

        --btn-disabled-bg: #2A1F3D;
        --btn-disabled-text: #6E6485;
    }

    /* Smooth theme transitions */
    html {
        transition: background-color 0.3s ease, color 0.3s ease;
    }

    body {
        margin: 0;
        font-family: 'DM Sans', system-ui, -apple-system, sans-serif;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
        background-color: var(--bg-primary);
        color: var(--text-primary);
    }

    * {
        box-sizing: border-box;
    }

    *:focus {
        outline: none;
    }

    *:focus-visible {
        outline: 2px solid var(--accent-purple);
        outline-offset: 2px;
    }

    ::selection {
        background: rgba(123, 63, 228, 0.25);
    }

    button {
        transition: transform 0.15s ease, box-shadow 0.2s ease, filter 0.2s ease, background-color 0.2s ease;
    }
    button:active:not(:disabled) {
        transform: scale(0.97);
    }
}
```

- [ ] **Step 2: Update all `@layer components` classes to use Cosmic Dusk colors**

Replace the entire `@layer components` block with updated gradient and color values. Key changes:

`.text-gradient` and `.cooked-text`: gradient becomes `#7B3FE4, #D96BD8, #F4A949`

`.btn-primary`: gradient becomes `linear-gradient(135deg, #7B3FE4, #D96BD8, #F4A949)`, hover gets the specified inner glow: `inset 0 0 12px rgba(217,107,216,0.6), inset 0 0 18px rgba(244,169,73,0.5)`, scale(1.02), brightness(1.05)

`.btn-secondary`: border gradient becomes `#7B3FE4 → #D96BD8 → #F4A949`, fill gradient same, hover background `rgba(123,63,228,0.1)` with inner glow `inset 0 0 8px rgba(123,63,228,0.2)`

`.card`: `bg-white` → `background-color: var(--bg-secondary)`, border → `var(--border-subtle)`, shine effect → `rgba(123, 63, 228, 0.06)`, hover shadow → `var(--shadow-glow)`, hover border → `var(--border-active)`

`.glass`: `bg-white/80` → `background: var(--nav-bg)`, border → `var(--border-subtle)`

`.hero-cloud` in dark mode: use purple-tinted clouds `rgba(123,63,228,0.15)` instead of white

`.orb-warm`: color → `rgba(123, 63, 228, 0.2)` (purple)
`.orb-pink`: color → `rgba(217, 107, 216, 0.15)` (pink)

`.gradient-border-animated`: background → `var(--bg-secondary)`, border gradient → `#7B3FE4, #D96BD8, #F4A949`

`.blob-1`: `linear-gradient(135deg, #7B3FE4, #D96BD8)` (purple to pink)
`.blob-2`: `linear-gradient(135deg, #D96BD8, #F4A949)` (pink to gold)
`.blob-3`: `linear-gradient(135deg, #7B3FE4, #0B0613)` (purple to dark)

`.logo-box`: `background: var(--bg-secondary)`, hover shadow → `rgba(123, 63, 228, 0.25)`, hover border → `rgba(123, 63, 228, 0.3)`

`.center-text-box`: gradient → `var(--bg-elevated)` with subtle purple tint, border → `var(--border-subtle)`

- [ ] **Step 3: Update `@layer utilities` for Cosmic Dusk**

`.nav-link-active::after`: gradient → `#7B3FE4, #D96BD8, #F4A949`, glow → `rgba(123, 63, 228, 0.6)` / `rgba(123, 63, 228, 0.8)`

- [ ] **Step 4: Add dark mode overrides for clouds and effects**

Add at the end of `@layer components`:

```css
/* Dark mode cloud adjustments */
.dark .hero-cloud {
    background: radial-gradient(ellipse at center, rgba(123,63,228,0.2), rgba(217,107,216,0.08) 50%, transparent 70%);
}

/* Dark mode card shine */
.dark .card::before {
    background: linear-gradient(120deg, transparent, rgba(123, 63, 228, 0.08), transparent);
}
```

- [ ] **Step 5: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds with 0 errors.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/index.css
git commit -m "feat: add Cosmic Dusk CSS variables and update all component styles

- Add CSS custom properties in :root (light) and .dark (dark)
- Update all gradients to purple→pink→gold (#7B3FE4→#D96BD8→#F4A949)
- Update button styles with new inner glow hover effect
- Update card, glass, blob, cloud, orb styles
- Add dark mode overrides for clouds and card effects
- Add smooth html transition for theme switching"
```

---

### Task 2: Tailwind Config Update

**Files:**
- Modify: `frontend/tailwind.config.js`

- [ ] **Step 1: Replace entire tailwind.config.js with CSS-variable-based palette**

```js
/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    darkMode: 'class',
    theme: {
        extend: {
            colors: {
                // Theme-aware colors (resolve to CSS variables)
                'theme-primary': 'var(--bg-primary)',
                'theme-secondary': 'var(--bg-secondary)',
                'theme-elevated': 'var(--bg-elevated)',

                // Theme-aware text (used as text-theme-primary, etc.)
                'theme-text': 'var(--text-primary)',
                'theme-text-secondary': 'var(--text-secondary)',
                'theme-text-muted': 'var(--text-muted)',

                // Border
                'theme-border': 'var(--border-subtle)',
                'theme-border-active': 'var(--border-active)',

                // Accent colors (static — same both modes)
                accent: {
                    purple: '#7B3FE4',
                    pink: '#D96BD8',
                    gold: '#F4A949',
                },

                // Semantic
                success: 'var(--color-success)',
                error: 'var(--color-error)',
                warning: 'var(--color-warning)',

                // Legacy aliases (keep for gradual migration)
                background: 'var(--bg-primary)',
                surface: 'var(--bg-elevated)',
                primary: 'var(--text-primary)',
                secondary: 'var(--text-secondary)',
                muted: 'var(--text-muted)',
                card: 'var(--bg-secondary)',
                border: 'var(--border-subtle)',
                borderLight: 'var(--border-subtle)',

                // Keep sky/navy for any semantic uses in components
                sky: {
                    50: 'var(--bg-elevated)',
                    100: 'var(--bg-elevated)',
                    200: 'rgba(123, 63, 228, 0.15)',
                    300: '#7B3FE4',
                    400: '#9B6AE8',
                    500: '#5E2BBF',
                },
                navy: {
                    50: 'var(--bg-elevated)',
                    100: 'rgba(123, 63, 228, 0.15)',
                    200: '#7B3FE4',
                    300: '#9B6AE8',
                    400: '#5E2BBF',
                    500: '#3A1B7A',
                },
            },
            fontFamily: {
                sans: ['DM Sans', 'system-ui', 'sans-serif'],
            },
            boxShadow: {
                'soft': 'var(--shadow-soft)',
                'card': 'var(--shadow-card)',
                'elevated': 'var(--shadow-elevated)',
                'glow': 'var(--shadow-glow)',
            },
            borderRadius: {
                'xl': '1rem',
                '2xl': '1.25rem',
                '3xl': '1.5rem',
            },
        },
    },
    plugins: [
        require('@tailwindcss/typography'),
    ],
}
```

- [ ] **Step 2: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds. Some classes may show warnings if unused, but no errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/tailwind.config.js
git commit -m "feat: update Tailwind config with CSS variable color palette

- Add darkMode: 'class' for .dark class support
- Replace hardcoded hex colors with var() references
- Add theme-primary, theme-secondary, theme-elevated color tokens
- Map sky/navy palettes to purple accent equivalents
- Update shadows to use CSS variable values"
```

---

### Task 3: Theme Hook and Toggle Component

**Files:**
- Create: `frontend/src/hooks/useTheme.js`
- Create: `frontend/src/components/ThemeToggle.jsx`

- [ ] **Step 1: Create the useTheme hook**

Create `frontend/src/hooks/useTheme.js`:

```js
import { useState, useEffect } from 'react';

const STORAGE_KEY = 'uplyft-theme';

export function useTheme() {
    const [isDark, setIsDark] = useState(() => {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored) return stored === 'dark';
        return window.matchMedia('(prefers-color-scheme: dark)').matches;
    });

    useEffect(() => {
        const root = document.documentElement;
        if (isDark) {
            root.classList.add('dark');
        } else {
            root.classList.remove('dark');
        }
        localStorage.setItem(STORAGE_KEY, isDark ? 'dark' : 'light');
    }, [isDark]);

    // Listen for system preference changes (only when no stored preference)
    useEffect(() => {
        const mq = window.matchMedia('(prefers-color-scheme: dark)');
        const handler = (e) => {
            if (!localStorage.getItem(STORAGE_KEY)) {
                setIsDark(e.matches);
            }
        };
        mq.addEventListener('change', handler);
        return () => mq.removeEventListener('change', handler);
    }, []);

    const toggle = () => setIsDark(prev => !prev);

    return { isDark, toggle };
}
```

- [ ] **Step 2: Create the ThemeToggle component**

Create `frontend/src/components/ThemeToggle.jsx`:

```jsx
import React from 'react';
import { Sun, Moon } from 'lucide-react';
import { useTheme } from '../hooks/useTheme';

const ThemeToggle = () => {
    const { isDark, toggle } = useTheme();

    return (
        <button
            onClick={toggle}
            className="relative w-14 h-7 rounded-full transition-colors duration-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent-purple"
            style={{
                background: isDark
                    ? 'linear-gradient(135deg, #1A102B, #2A1F3D)'
                    : 'linear-gradient(135deg, #F1ECFF, #E8E5F0)',
                border: `1px solid ${isDark ? 'rgba(255,255,255,0.06)' : 'rgba(26,16,43,0.08)'}`,
            }}
            aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
        >
            {/* Sliding indicator */}
            <span
                className="absolute top-0.5 w-6 h-6 rounded-full flex items-center justify-center transition-all duration-300 shadow-sm"
                style={{
                    left: isDark ? 'calc(100% - 1.625rem)' : '0.125rem',
                    background: isDark
                        ? 'linear-gradient(135deg, #7B3FE4, #D96BD8)'
                        : 'linear-gradient(135deg, #F4A949, #D96BD8)',
                }}
            >
                {isDark ? (
                    <Moon size={12} className="text-white" />
                ) : (
                    <Sun size={12} className="text-white" />
                )}
            </span>
        </button>
    );
};

export default ThemeToggle;
```

- [ ] **Step 3: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds (components not yet used, just compiled).

- [ ] **Step 4: Commit**

```bash
git add frontend/src/hooks/useTheme.js frontend/src/components/ThemeToggle.jsx
git commit -m "feat: add useTheme hook and ThemeToggle component

- useTheme reads localStorage, falls back to system preference
- Adds/removes .dark class on html element
- ThemeToggle shows animated sun/moon pill switch
- Persists preference to localStorage"
```

---

### Task 4: App.jsx, Navbar, and Theme Integration

**Files:**
- Modify: `frontend/src/App.jsx`
- Modify: `frontend/src/components/Navbar.jsx`

- [ ] **Step 1: Update App.jsx**

In `App.jsx`:
1. Import `useTheme` at the top: `import { useTheme } from './hooks/useTheme';`
2. Initialize theme in the `App` component (add `useTheme()` call before the Router return)
3. Replace the `HomePage` landing gradient. The inline `style` on line 19-21 should become:
   - Light: `linear-gradient(180deg, #FAF9FF 0%, #F1ECFF 15%, #E8E0FF 35%, #F1ECFF 55%, #FAF9FF 75%, #F1ECFF 90%, #FAF9FF 100%)`
   - Dark: `linear-gradient(180deg, #0B0613 0%, #120A1F 15%, #1A102B 35%, #120A1F 55%, #0B0613 75%, #120A1F 90%, #0B0613 100%)`
   - Use a CSS variable approach: set `--landing-gradient` in `:root` and `.dark`, then reference it.

   Alternative simpler approach: just use `background: var(--bg-primary)` for the HomePage div and let section backgrounds handle variety. OR keep the inline style but read `isDark` from the hook.

   Recommended: Pass isDark down or use the hook inside HomePage:

```jsx
const HomePage = () => {
    const isDark = document.documentElement.classList.contains('dark');
    return (
        <div className="min-h-screen page-transition" style={{
            background: isDark
                ? 'linear-gradient(180deg, #0B0613 0%, #120A1F 15%, #1A102B 35%, #120A1F 55%, #0B0613 75%, #120A1F 90%, #0B0613 100%)'
                : 'linear-gradient(180deg, #FAF9FF 0%, #F1ECFF 15%, #E8E0FF 35%, #F1ECFF 55%, #FAF9FF 75%, #F1ECFF 90%, #FAF9FF 100%)'
        }}>
```

4. Update `AuthenticatedLayout`: `bg-surface` → no change needed (surface is already mapped to `var(--bg-elevated)` in Tailwind config)
5. Footer: `text-muted` → already mapped, `border-sky-100/50` → `border-theme-border`

- [ ] **Step 2: Update Navbar.jsx**

In `Navbar.jsx`:
1. Import ThemeToggle: `import ThemeToggle from './ThemeToggle';`
2. Replace `bg-white/80 backdrop-blur-md border-b border-slate-200/50` on the `<nav>` with:
   `backdrop-blur-md border-b` and `style={{ backgroundColor: 'var(--nav-bg)', borderColor: 'var(--border-subtle)' }}`
3. Add `<ThemeToggle />` in the nav — place it after the nav links, before the user profile section
4. Replace any `text-gray-*` classes with theme text classes
5. Replace any `bg-white`, `bg-gray-*` with theme equivalents
6. Nav pill container: update hover states to use purple accents

- [ ] **Step 3: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds. Opening the app should show the theme toggle in the navbar.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/App.jsx frontend/src/components/Navbar.jsx
git commit -m "feat: integrate theme toggle into App and Navbar

- Initialize useTheme in App component
- Update landing page gradient for light/dark modes
- Add ThemeToggle to Navbar
- Update Navbar colors to use theme variables"
```

---

### Task 5: Hero and Landing Section Components

**Files:**
- Modify: `frontend/src/components/Hero.jsx`
- Modify: `frontend/src/components/Differentiators.jsx`
- Modify: `frontend/src/components/TechCompaniesScroll.jsx`
- Modify: `frontend/src/components/Pricing.jsx`
- Modify: `frontend/src/components/Logo.jsx`

- [ ] **Step 1: Update Hero.jsx**

Replace all hardcoded blue color classes and hex values:
- `text-[#4facfe]` → `text-accent-purple`
- `bg-sky-50/80` → `bg-theme-elevated`
- `border-sky-100` → `border-theme-border`
- `text-navy-500` → `text-accent-purple`
- `bg-red-50/80` badges → keep red semantic (these are skill-level indicators)
- `text-gray-900` → `text-theme-primary` (via `var(--text-primary)`)
- `text-gray-600` → `text-theme-secondary`
- `text-gray-400` → `text-theme-muted`
- `bg-white` → `bg-theme-secondary`
- Any inline hex references to `#4facfe`, `#228be6` → use `#7B3FE4`, `#D96BD8`

The "PRODUCT OF" badge: update background and border to theme variables.
The CTA buttons already use `.btn-primary` and `.btn-secondary` (updated in Task 1).

- [ ] **Step 2: Update Logo.jsx**

The logo text gradient should use the Cosmic Dusk gradient. If it uses `.text-gradient`, it's already handled by Task 1. If it has inline gradient styles, update to `#7B3FE4, #D96BD8, #F4A949`.

- [ ] **Step 3: Update Differentiators.jsx**

- Replace `bg-white` → `bg-theme-secondary`
- Replace `text-gray-*` → `text-theme-*` equivalents
- Replace any `sky-*` / `blue-*` accent colors → `accent-purple`
- Replace `border-*` color classes → `border-theme-border`

- [ ] **Step 4: Update TechCompaniesScroll.jsx**

- Replace `bg-white` on containers → `bg-theme-secondary`
- `.logo-box` is already updated in CSS (Task 1)
- `.center-text-box` is already updated in CSS (Task 1)
- Replace any `text-gray-*` → theme text classes
- SVG fill colors for company logos: leave as-is (they are real brand colors)

- [ ] **Step 5: Update Pricing.jsx**

- `bg-gradient-to-r from-[#4facfe] to-[#228be6]` → `bg-gradient-to-r from-accent-purple to-accent-pink`
- `text-[#4facfe]` → `text-accent-purple`
- `border-[#228be6]` → `border-accent-purple`
- `bg-gray-100` (non-pro buttons) → `bg-theme-elevated`
- `text-gray-800` → `text-theme-primary`
- `hover:bg-gray-200` → `hover:bg-[rgba(123,63,228,0.1)]`
- `bg-white` → `bg-theme-secondary`
- `text-gray-*` → theme text equivalents
- `text-green-500` check icons → keep or use `text-success`
- `.gradient-border-animated` already updated in CSS (Task 1)
- Razorpay theme color: `"#4facfe"` → `"#7B3FE4"` (accent purple)
- Toggle active: `from-[#4facfe] to-[#228be6]` → `from-accent-purple to-accent-pink`
- Background blurs: `bg-sky-100`, `bg-blue-50` → `bg-theme-elevated`

- [ ] **Step 6: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/Hero.jsx frontend/src/components/Logo.jsx frontend/src/components/Differentiators.jsx frontend/src/components/TechCompaniesScroll.jsx frontend/src/components/Pricing.jsx
git commit -m "feat: apply Cosmic Dusk theme to landing page components

- Update Hero, Differentiators, TechCompaniesScroll, Pricing, Logo
- Replace all blue hex colors with purple/pink/gold accents
- Replace bg-white/text-gray with theme variable classes
- Keep semantic colors (red badges, green checks) intact"
```

---

### Task 6: Dashboard and Chart Components

**Files:**
- Modify: `frontend/src/pages/Dashboard.jsx`
- Modify: `frontend/src/components/dashboard/ActionCenter.jsx`
- Modify: `frontend/src/components/dashboard/AIInsightsCoach.jsx`
- Modify: `frontend/src/components/dashboard/GeneratedResumes.jsx`
- Modify: `frontend/src/components/dashboard/JobApplicationFunnel.jsx`
- Modify: `frontend/src/components/dashboard/RecentActivityFeed.jsx`
- Modify: `frontend/src/components/dashboard/ResumeVersionControl.jsx`
- Modify: `frontend/src/components/dashboard/SkillGapRadar.jsx`

- [ ] **Step 1: Update Dashboard.jsx**

- Replace `bg-white` → `bg-theme-secondary`
- Replace `text-gray-*` → theme text classes
- Replace `border-*` with gray/blue → `border-theme-border`
- Stat card icons: `text-[#4facfe]` or `text-sky-*` → `text-accent-purple`
- Stat card backgrounds: `bg-sky-50` → `bg-theme-elevated`
- Recharts `LineChart` colors: stroke `#4facfe` → `#7B3FE4`, fill → `rgba(123,63,228,0.1)`
- Grid/tick colors: `#e5e7eb` → `var(--border-subtle)`, `#6b7280` → `var(--text-muted)`

- [ ] **Step 2: Update all dashboard/ subcomponents**

For each file in `frontend/src/components/dashboard/`:
- Replace `bg-white` → `bg-theme-secondary`
- Replace `text-gray-*` → theme text classes
- Replace `border-gray-*` → `border-theme-border`
- Replace any `#4facfe` / `#228be6` hex refs → `#7B3FE4` / `#D96BD8`
- Chart strokes: `#4facfe` → `#7B3FE4`, `#8b5cf6` → `#D96BD8`
- `JobApplicationFunnel.jsx`: gradient `#4facfe, #1a6fc4` → `#7B3FE4, #D96BD8`
- `SkillGapRadar.jsx`: grid stroke → `var(--border-subtle)`, line stroke → `#7B3FE4`

- [ ] **Step 3: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/Dashboard.jsx frontend/src/components/dashboard/
git commit -m "feat: apply Cosmic Dusk theme to dashboard and chart components

- Update Dashboard page and all dashboard subcomponents
- Replace chart colors with purple/pink gradient
- Update stat cards, borders, backgrounds to theme variables"
```

---

### Task 7: Resume Feature Components

**Files:**
- Modify: `frontend/src/components/ResumeRating.jsx`
- Modify: `frontend/src/components/EnhanceResume.jsx`
- Modify: `frontend/src/components/ResumeBuilder.jsx`
- Modify: `frontend/src/components/MatchScore.jsx`
- Modify: `frontend/src/components/AtsKeywords.jsx`
- Modify: `frontend/src/components/SkillChips.jsx`
- Modify: `frontend/src/components/GapSuggestions.jsx`
- Modify: `frontend/src/components/InterviewQuestions.jsx`
- Modify: `frontend/src/components/CoverLetterPreview.jsx`
- Modify: `frontend/src/components/CareerOutlookSection.jsx`
- Modify: `frontend/src/components/SkillsToLearn.jsx`
- Modify: `frontend/src/components/SampleResumes.jsx`
- Modify: `frontend/src/components/ParsingPanel.jsx`
- Modify: `frontend/src/components/MarkdownRenderer.jsx`
- Modify: `frontend/src/components/AIEnhanceButton.jsx`

- [ ] **Step 1: Update ResumeRating.jsx (largest component)**

This is ~1930 lines. Systematic replacements:
- All `bg-white` → `bg-theme-secondary`
- All `text-gray-900` → `text-theme-primary` (use `style={{ color: 'var(--text-primary)' }}` for elements that need it)
- All `text-gray-600/500` → `text-theme-secondary`
- All `text-gray-400/300` → `text-theme-muted`
- All `border-borderLight` → `border-theme-border`
- All `bg-sky-50` / `bg-blue-50` → `bg-theme-elevated`
- Score circle SVG: `#F0F0F0` → `var(--border-subtle)`, gradient `#4facfe → #228be6` → `#7B3FE4 → #D96BD8`
- ScoreCard progress bars: `from-[#4facfe] to-[#228be6]` → `from-accent-purple to-accent-pink`
- `text-[#4facfe]` → `text-accent-purple`
- Keep semantic severity colors (red, yellow, green) but use CSS variable versions
- Priority badges: `bg-sky-100` → `bg-theme-elevated`

- [ ] **Step 2: Update EnhanceResume.jsx**

- `bg-white` → `bg-theme-secondary`
- `text-gray-*` → theme text classes
- `border-*` → `border-theme-border`
- `bg-sky-50` → `bg-theme-elevated`
- `text-[#4facfe]` → `text-accent-purple`
- Progress bar: use gradient `#7B3FE4 → #D96BD8`

- [ ] **Step 3: Update ResumeBuilder.jsx**

- `bg-white` → `bg-theme-secondary`
- `text-gray-*` → theme text classes
- `border-*` → `border-theme-border`
- Input fields: already handled by `.card` and generic styles, but check for inline bg-white

- [ ] **Step 4: Update all smaller resume components**

For MatchScore, AtsKeywords, SkillChips, GapSuggestions, InterviewQuestions, CoverLetterPreview, CareerOutlookSection, SkillsToLearn, SampleResumes, ParsingPanel, MarkdownRenderer, AIEnhanceButton:

Apply the same pattern:
- `bg-white` → `bg-theme-secondary`
- `text-gray-*` → theme text equivalents
- `border-gray-*` / `border-blue-*` → `border-theme-border`
- Blue accent colors → purple accent colors
- Keep semantic reds/greens/yellows

- [ ] **Step 5: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/ResumeRating.jsx frontend/src/components/EnhanceResume.jsx frontend/src/components/ResumeBuilder.jsx frontend/src/components/MatchScore.jsx frontend/src/components/AtsKeywords.jsx frontend/src/components/SkillChips.jsx frontend/src/components/GapSuggestions.jsx frontend/src/components/InterviewQuestions.jsx frontend/src/components/CoverLetterPreview.jsx frontend/src/components/CareerOutlookSection.jsx frontend/src/components/SkillsToLearn.jsx frontend/src/components/SampleResumes.jsx frontend/src/components/ParsingPanel.jsx frontend/src/components/MarkdownRenderer.jsx frontend/src/components/AIEnhanceButton.jsx
git commit -m "feat: apply Cosmic Dusk theme to resume feature components

- Update ResumeRating, EnhanceResume, ResumeBuilder and 12 smaller components
- Replace all blue accents with purple/pink
- Replace all bg-white/text-gray with theme variable classes
- Update score circles, progress bars, badges to new gradient"
```

---

### Task 8: Jobs, Tailor, and Remaining Components

**Files:**
- Modify: `frontend/src/components/JobsForYou.jsx`
- Modify: `frontend/src/pages/JobsForYouPage.jsx`
- Modify: `frontend/src/pages/TailorResumePage.jsx`
- Modify: `frontend/src/pages/LoginPage.jsx`
- Modify: `frontend/src/pages/ResumeRatingPage.jsx`
- Modify: `frontend/src/pages/EnhanceResumePage.jsx`
- Modify: `frontend/src/pages/ResumeBuilderPage.jsx`
- Modify: `frontend/src/pages/DemoPage.jsx`
- Modify: `frontend/src/pages/DesignTransferPage.jsx`
- Modify: `frontend/src/components/Toast.jsx`
- Modify: `frontend/src/components/TypingText.jsx`
- Modify: `frontend/src/components/TemplateSelectionModal.jsx`
- Modify: `frontend/src/components/design-transfer/UploadStep.jsx`
- Modify: `frontend/src/components/design-transfer/EditorStep.jsx`
- Modify: `frontend/src/components/design-transfer/ProcessingStep.jsx`
- Modify: `frontend/src/components/design-transfer/DesignTransferFlow.jsx`
- Modify: `frontend/src/components/design-transfer/ResumeForm.jsx`
- Modify: `frontend/src/components/design-transfer/ResumePreview.jsx`

- [ ] **Step 1: Update JobsForYou.jsx (large component)**

- `bg-white` → `bg-theme-secondary`
- `text-gray-*` → theme text classes
- `border-gray-*` / `border-sky-*` → `border-theme-border`
- Input focus: `focus:ring-sky-200 focus:border-sky-500` → `focus:ring-accent-purple/25 focus:border-accent-purple`
- Active tab gradient: `from-sky-400 to-sky-500` → `from-accent-purple to-accent-pink`
- Preference cards: `border-sky-400 bg-sky-50` → `border-accent-purple bg-theme-elevated`
- Source badges (LinkedIn blue, Monster red): keep as-is — these are external brand colors
- `text-navy-400` → `text-accent-purple`

- [ ] **Step 2: Update JobsForYouPage.jsx wrapper**

- `bg-surface` → already mapped
- Any `text-gray-*` → theme text

- [ ] **Step 3: Update LoginPage.jsx**

- `bg-white` → `bg-theme-secondary`
- Form inputs: use theme elevated bg, theme borders
- `text-gray-*` → theme text classes
- Any blue accent links → `text-accent-purple`

- [ ] **Step 4: Update all remaining page wrappers**

For TailorResumePage, ResumeRatingPage, EnhanceResumePage, ResumeBuilderPage, DemoPage, DesignTransferPage:
- `bg-white` / `bg-surface` → theme classes (mostly already handled via Tailwind config legacy aliases)
- `text-gray-*` → theme text classes

- [ ] **Step 5: Update Toast.jsx**

- Success toast: use `var(--color-success)` 
- Error toast: use `var(--color-error)`
- Background: `bg-theme-secondary`

- [ ] **Step 6: Update TemplateSelectionModal.jsx**

- Modal overlay: use semi-transparent dark
- `bg-white` → `bg-theme-secondary`
- `text-gray-*` → theme text classes
- `border-*` → theme border

- [ ] **Step 7: Update design-transfer/ components**

For UploadStep, EditorStep, ProcessingStep, DesignTransferFlow, ResumeForm, ResumePreview:
- Same pattern: `bg-white` → `bg-theme-secondary`, gray text → theme text, borders → theme borders
- Note: ResumePreview renders the actual resume document — do NOT theme the preview content, only the surrounding UI

- [ ] **Step 8: Update TypingText.jsx**

- If it has hardcoded colors, replace with theme classes
- Cursor color: use `var(--accent-purple)` if applicable

- [ ] **Step 9: Build and verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds.

- [ ] **Step 10: Commit**

```bash
git add frontend/src/components/JobsForYou.jsx frontend/src/pages/ frontend/src/components/Toast.jsx frontend/src/components/TypingText.jsx frontend/src/components/TemplateSelectionModal.jsx frontend/src/components/design-transfer/
git commit -m "feat: apply Cosmic Dusk theme to jobs, tailor, login, and remaining components

- Update JobsForYou, LoginPage, and all page wrappers
- Update Toast, TypingText, TemplateSelectionModal
- Update all design-transfer components
- Complete theme coverage across all 42 components and 9 pages"
```

---

### Task 9: Polish, Verification, and Final Build

**Files:**
- Possibly modify: any file with remaining hardcoded colors

- [ ] **Step 1: Search for remaining hardcoded blue colors**

Run these searches across `frontend/src/`:
```bash
grep -rn '#4facfe\|#228be6\|#1a6fc4\|#0a3d8f\|#bde0ff\|#e8f4ff\|#f0f7ff' frontend/src/ --include='*.jsx' --include='*.css' --include='*.js'
```

Fix any remaining references (except in template files that render resume documents).

- [ ] **Step 2: Search for remaining bg-white that should be themed**

```bash
grep -rn 'bg-white' frontend/src/ --include='*.jsx' | grep -v 'node_modules' | grep -v 'template'
```

Replace any found with `bg-theme-secondary` (except inside resume templates).

- [ ] **Step 3: Test theme toggle**

1. Open app in browser
2. Click theme toggle — should smoothly switch between light and dark
3. Refresh page — preference should persist
4. Check all pages: landing, dashboard, resume-rating, enhance-resume, resume-builder, tailor-resume, jobs-for-you, login
5. Verify: no white flashes, no unreadable text, no broken layouts

- [ ] **Step 4: Final build**

Run: `cd frontend && npm run build`
Expected: Build succeeds with 0 errors.

- [ ] **Step 5: Commit and tag**

```bash
git add -A
git commit -m "feat: complete Cosmic Dusk theme implementation

- Fix any remaining hardcoded colors
- Verify all pages render correctly in both modes
- Full dark/light mode support with persistent toggle"
```

---

## Verification Checklist

After all tasks are complete, verify each item:

- [ ] Theme toggle appears in navbar and works
- [ ] Preference persists across page reloads
- [ ] System preference is respected when no stored preference
- [ ] Landing page renders correctly in both modes
- [ ] Dashboard charts use purple gradient colors
- [ ] All buttons use the purple→pink→gold gradient
- [ ] Button hover shows the correct inner glow effect
- [ ] Cards have proper backgrounds and hover effects in both modes
- [ ] Inputs have correct focus ring (purple glow)
- [ ] No pure black (#000000) anywhere
- [ ] No old blue colors (#4facfe, #228be6, etc.) remaining in UI
- [ ] Text is readable in both modes (contrast check)
- [ ] Resume templates are NOT affected by theme
- [ ] Build succeeds with 0 errors

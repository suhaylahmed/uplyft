# Cloud Nine Redesign — Design Spec

## Overview

Full visual redesign of the Uplyft website from "Morning Mist" (teal/blue) to "Cloud Nine" (light sky blue/royal blue). The theme is a bright, airy, premium daytime sky — light throughout with realistic blurred clouds. The only dark element is the footer.

**Approach:** Hybrid — CSS variable swap for global theme cascade, plus targeted rewrites of key visual components (Hero, Navbar, Logo, Footer, clouds).

**Scope:** Full site — landing page (Hero, Differentiators, TechCompaniesScroll, Pricing, Footer) AND all authenticated inner pages (Dashboard, all feature pages).

**Brand rename:** All "Resumex" references → "Uplyft".

---

## Hero Headline

**New headline:**
> The market is **brutal**.
> Your resume should be **bulletproof**.

- "brutal" and "bulletproof" are emphasized in royal blue `#2563b8` with a subtle radial glow underneath (like the current "cooked" word effect, but blue)
- Keep the `.cooked-text` pattern but rename to something like `.emphasis-text` and restyle in blue

---

## CSS Variables (:root in index.css)

```css
:root {
    /* Backgrounds */
    --bg-primary: #f5fbff;           /* barely-blue white */
    --bg-secondary: #ffffff;
    --bg-elevated: #eef7fd;          /* one shade deeper */

    /* Text */
    --text-primary: #0f2040;         /* deep navy — H1 headlines only heavy use */
    --text-secondary: #5a7ea0;       /* soft blue-grey body text */
    --text-muted: #7a9ab8;

    /* Borders */
    --border-subtle: rgba(120, 180, 230, 0.2);
    --border-active: #4a93db;

    /* Accent */
    --accent-primary: #4a93db;       /* medium blue — replaces teal */
    --accent-deep: #2563b8;          /* royal blue — emphasis words, score numbers */

    /* Navigation */
    --nav-bg: rgba(255, 255, 255, 0.65);

    /* Semantic */
    --color-success: #1a9e60;
    --color-error: #e84040;
    --color-warning: #d4900a;

    /* Button disabled */
    --btn-disabled-bg: #e2e8f0;
    --btn-disabled-text: #94a3b8;

    /* Shadows — none */
    --shadow-card: none;
    --shadow-elevated: none;
    --shadow-glow: none;
    --shadow-soft: none;
}
```

---

## Tailwind Config Colors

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
    },

    success: 'var(--color-success)',
    error: 'var(--color-error)',
    warning: 'var(--color-warning)',
}
```

---

## Hero Section

### Sky Gradient Background
```css
background: linear-gradient(180deg, #c8e8f8 0%, #dff0fb 30%, #eef7fd 65%, #f5fbff 100%);
```
Bright, airy daytime sky — powder blue fading to near-white.

### Clouds — Realistic, All Blurred

3-5 cloud shapes using layered SVG paths. Complex organic shapes with multiple bumps on top and flat base. **No sharp clouds** — all blurred at two levels:

- **Light blur (18px):** Closest to viewer, 50-60% opacity, recognizable shape
- **Medium blur (25px):** Mid-ground, 35-50% opacity, soft atmospheric presence

Cloud placement:
1. Large cloud, left edge, peeking in at ~35% from top — medium blur, 50% opacity
2. Wide cloud, right side, upper area — light blur, 55% opacity
3. Small cloud, upper left — medium blur, 40% opacity
4. Wide atmospheric cloud, bottom area — medium blur, 35% opacity
5. Accent wisp, right side, middle — light blur, 45% opacity

Some clouds animate (gentle drift, 20-30s cycle), some static for layered depth.

SVG clouds use complex paths like:
```svg
<path d="M40,140 C20,140 5,125 5,105 C5,85 15,72 30,68 C28,50 40,30 65,25 C80,22 95,28 105,38 C115,22 135,12 160,12 C185,12 200,25 208,42 C220,30 240,24 260,26 C285,28 300,45 300,62 ..." />
```

### Hero Content
- **Badge/pill:** `rgba(255,255,255,0.7)` bg, `#1a4a8a` text, `0.5px solid rgba(100,160,220,0.35)` border, `backdrop-filter: blur(8px)`
- **Headline:** `#0f2040` weight 900, emphasized words in `#2563b8` with blue radial glow underneath
- **Subheadline:** `rgba(42,74,112,0.75)` weight 400
- **Primary CTA:** Gradient button (see Buttons section), 14px radius
- **Secondary CTA:** transparent, `1.5px solid rgba(74,147,219,0.4)`, text `#4a93db`

### Keep existing animations
- Typewriter resume text (right side)
- Missing skills scanner (left side)
- Floating geometric shapes
- Restyle all with Cloud Nine blue palette (`#4a93db` / `#2563b8` replacing `#1E8C78` / `#2E86C1`)

---

## Logo

- Solid `#2563b8` (no gradient)
- Weight 900
- Letter-spacing: -2px
- Font: Inter, system-ui, sans-serif
- Remove `.text-gradient` class from logo, use solid color

---

## Navbar (Authenticated Pages)

- Background: `rgba(255,255,255,0.65)` with `backdrop-filter: blur(16px)` — frosted glass
- Border-bottom: `0.5px solid rgba(104,176,234,0.2)`
- Nav links: `#1a3a6e` at 80% opacity, hover: `#4a93db` full opacity
- Active link: `#4a93db` text, lighter blue indicator
- Pill container bg: `rgba(245,251,255,0.8)` with subtle border
- Mobile nav: same light blue active states

---

## Card Surfaces

- Background: `#ffffff`
- Border: `0.5px solid rgba(104,176,234,0.25)`
- Border radius: 16px
- Shadow: none
- Heading: `#1a3a6e` weight 500
- Body text: `#5a7ea0` weight 400
- Icon backgrounds: `rgba(74,147,219,0.1)`
- Icon color: `#4a93db`
- Hover: border-color `rgba(74,147,219,0.35)`, translateY(-2px)

---

## ATS Score Chip / Floating Card

- Background: `rgba(255,255,255,0.8)` frosted glass, `backdrop-filter: blur(12px)`
- Border: `0.5px solid rgba(104,176,234,0.3)`
- Score number: `#2563b8` weight 900
- Label text: `#4a93db`
- Green status dot: `#1a9e60`
- Border radius: 16px
- Score bar track: `rgba(74,147,219,0.15)`
- Score bar fill: `linear-gradient(90deg, #68b0ea, #4a93db)`

---

## Buttons

### Primary (Gradient with bottom glow)
```css
.btn-primary {
    background: linear-gradient(to top, #78bcf2, #4a93db);
    color: #ffffff;
    border: none;
    border-radius: 14px;
    position: relative;
    overflow: hidden;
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
}
```
Hover: shift to `#68b0ea → #3d86ce` (slightly deeper)

### Secondary (Ghost)
```css
background: transparent;
color: #4a93db;
border: 1.5px solid rgba(74,147,219,0.4);
border-radius: 12px;
```
Hover: `background: rgba(74,147,219,0.06)`

### Destructive
```css
background: #e84040;
color: #ffffff;
```

---

## Typography Colors

| Element | Color | Weight |
|---------|-------|--------|
| H1 | `#0f2040` | 900 |
| H2 | `#0f2040` | 700 |
| H3 | `#1a3a6e` | 500 |
| Body | `#5a7ea0` | 400, line-height 1.7 |
| Muted | `#7a9ab8` | — |
| Eyebrow / Section label | `#4a93db` | 500, uppercase, 2px spacing, 11px |
| Links | `#4a93db` | no underline, hover underline |

---

## Section Backgrounds

| Section | Background |
|---------|-----------|
| Hero | Sky gradient `#c8e8f8 → #f5fbff` |
| Features (Differentiators) | `#f5fbff` |
| How it Works (TechCompaniesScroll) | `#eef7fd` |
| Testimonials | `#ffffff` |
| Pricing | `#f5fbff` |
| Footer | `#0f2040` deep navy |

---

## Footer

- Background: `#0f2040`
- Logo: `#ffffff`
- Nav links: `rgba(255,255,255,0.6)`, hover: `#ffffff`
- Divider: `rgba(255,255,255,0.1)`
- Copyright: `rgba(255,255,255,0.4)`

---

## Form Inputs

- Background: `#ffffff`
- Border: `1px solid rgba(104,176,234,0.3)`
- Focus border: `#4a93db`, ring `rgba(74,147,219,0.2)`
- Placeholder: `#7a9ab8`
- Input text: `#0f2040`
- Border radius: 10px

---

## Badges / Tags / Pills

- Background: `rgba(74,147,219,0.1)`
- Text: `#3d86ce`
- Border: `0.5px solid rgba(74,147,219,0.2)`
- Border radius: 20px
- Font size: 11px, weight 500

---

## Success / Score States

- High (85-100): `#1a9e60` green
- Mid (60-84): `#d4900a` amber
- Low (0-59): `#e84040` red

---

## Gradient Text (`.text-gradient` / `.cooked-text` replacement)

Replace teal→blue gradient with blue emphasis:
```css
.text-gradient {
    background: linear-gradient(to right, #4a93db, #2563b8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.emphasis-text {
    color: #2563b8;
    font-weight: 700;
    position: relative;
}
.emphasis-text::after {
    /* blue radial glow underneath */
    background: radial-gradient(ellipse at center, rgba(37,99,184,0.3), transparent);
    filter: blur(4px);
}
```

---

## Animated Gradient Border (Pricing Pro card)

Replace teal gradients with blue:
```css
background: linear-gradient(var(--border-angle, 0deg),
    rgba(74,147,219,0.3) 0%,
    #4a93db 33%,
    #2563b8 66%,
    rgba(37,99,184,0.3) 100%);
```

---

## Blobs / Orbs (Background decorations)

Replace teal with blue tones:
- blob-1: `linear-gradient(135deg, #4a93db, #2563b8)`
- blob-2: `linear-gradient(135deg, #68b0ea, #eef7fd)`
- blob-3: `linear-gradient(135deg, #4a93db, #0f2040)`
- orb-warm: `rgba(74,147,219,0.12)` based
- orb-pink → orb-blue: `rgba(37,99,184,0.10)` based

---

## CSS Variable Renames

- `--accent-purple` → `--accent-primary` (was teal `#1E8C78`, now `#4a93db`)
- `--accent-pink` → removed (was `#2E86C1`, now covered by `--accent-deep: #2563b8`)
- `--accent-gold` → removed (was `#2E86C1`, duplicate)
- All `var(--accent-purple)` references in components → `var(--accent-primary)`

## Razorpay Theme Color

Change from `#1E8C78` to `#4a93db`

---

## Brand Rename: Resumex → Uplyft

All instances of "Resumex" in user-facing text change to "Uplyft":
- Pricing tagline: "Try Uplyft free"
- Any other references in config, components, or copy

---

## Files Affected

### Global / Foundation
1. `frontend/src/index.css` — CSS variables, button classes, card classes, cloud classes, blob/orb colors, gradient text, animations
2. `frontend/tailwind.config.js` — color config, accent colors

### Landing Page Components
3. `frontend/src/components/Hero.jsx` — headline text, badge, CTAs, cloud SVGs, animation colors
4. `frontend/src/components/Logo.jsx` — solid blue, weight 900, remove gradient
5. `frontend/src/components/Differentiators.jsx` — icon colors, heading text
6. `frontend/src/components/TechCompaniesScroll.jsx` — center text gradient, heading
7. `frontend/src/components/Pricing.jsx` — plan cards, Razorpay theme, rename Resumex
8. `frontend/src/App.jsx` — HomePage background gradient, footer styling

### Authenticated Page Components
9. `frontend/src/components/Navbar.jsx` — frosted glass bg, nav link colors, active states
10. `frontend/src/pages/LoginPage.jsx` — spinner color, link colors

### Inner Pages & Dashboard
11. `frontend/src/pages/Dashboard.jsx` — accent colors if hardcoded
12. `frontend/src/components/dashboard/*` — any hardcoded teal/green accent references
13. `frontend/src/components/MatchScore.jsx` — gradient colors in SVG
14. Various other components with hardcoded `#1E8C78` or `var(--accent-purple)` references

### Config
15. `frontend/src/config/pricing.js` — rename Resumex references

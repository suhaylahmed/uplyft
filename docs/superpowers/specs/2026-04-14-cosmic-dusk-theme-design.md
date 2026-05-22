# Cosmic Dusk Theme — Design Spec

## Problem Statement

Replace the current light-only blue gradient theme with a full dark/light mode system using a luxury "Cosmic Dusk" purple→pink→gold identity. The current codebase has zero CSS variables, no dark mode support, and hardcoded colors across 42 components, 9 pages, 1 CSS file, and 1 Tailwind config.

## Approach

**CSS-variable-first architecture** with a `.dark` class on `<html>`. All colors defined as CSS custom properties in `:root` (light) and `.dark` (dark). Tailwind config references these variables. Components use Tailwind classes that resolve to variables — meaning a single class change on `<html>` switches the entire theme.

**Why not Tailwind `dark:` prefix?** That would require adding `dark:` variants to every color class in every component (42 files × hundreds of classes). CSS variables mean we change colors in ONE place and every component inherits automatically.

---

## Color System

### Dark Mode (Primary)

| Token | Variable | Value | Usage |
|-------|----------|-------|-------|
| bg-primary | `--bg-primary` | `#0B0613` | Main page background |
| bg-secondary | `--bg-secondary` | `#120A1F` | Cards, sections |
| bg-elevated | `--bg-elevated` | `#1A102B` | Modals, nav, dropdowns |
| text-primary | `--text-primary` | `#EAEAF0` | Body text |
| text-secondary | `--text-secondary` | `#A89BBF` | Subtitles, descriptions |
| text-muted | `--text-muted` | `#6E6485` | Placeholders, hints |
| border-subtle | `--border-subtle` | `rgba(255,255,255,0.06)` | Default borders |
| border-active | `--border-active` | `#7B3FE4` | Focus/hover borders |

### Light Mode

| Token | Variable | Value | Usage |
|-------|----------|-------|-------|
| bg-primary | `--bg-primary` | `#FAF9FF` | Main page background |
| bg-secondary | `--bg-secondary` | `#FFFFFF` | Cards |
| bg-elevated | `--bg-elevated` | `#F1ECFF` | Sections, elevated |
| text-primary | `--text-primary` | `#1A102B` | Body text |
| text-secondary | `--text-secondary` | `#5C5470` | Subtitles |
| text-muted | `--text-muted` | `#8A82A3` | Placeholders |
| border-subtle | `--border-subtle` | `rgba(26,16,43,0.08)` | Default borders |
| border-active | `--border-active` | `#7B3FE4` | Focus/hover borders |

### Brand Gradient (Both Modes)

**`#7B3FE4 → #D96BD8 → #F4A949`** — used for:
- `.text-gradient` (logo, headings)
- `.btn-primary` background
- Progress bars, focus rings, active states
- Nav link active indicator

### Semantic Colors (Both Modes)

| Semantic | Dark | Light |
|----------|------|-------|
| Success | `#34D399` | `#059669` |
| Error | `#F87171` | `#DC2626` |
| Warning | `#FBBF24` | `#D97706` |
| Info | `#7B3FE4` | `#7B3FE4` |

---

## Component Styles

### Buttons

**Primary:**
- Background: `linear-gradient(135deg, #7B3FE4, #D96BD8, #F4A949)`
- Text: `#FFFFFF`
- Hover: `box-shadow: inset 0 0 12px rgba(217,107,216,0.6), inset 0 0 18px rgba(244,169,73,0.5); transform: scale(1.02); filter: brightness(1.05)`
- Active: `transform: scale(0.97)`
- Disabled: bg `#2A1F3D` (dark) / `#E8E5F0` (light), text `#6E6485` / `#8A82A3`

**Secondary:**
- Background: transparent
- Border: `1px solid #7B3FE4`
- Text: `var(--text-primary)`
- Hover: `background: rgba(123,63,228,0.1); box-shadow: inset 0 0 8px rgba(123,63,228,0.2)`
- Active: `transform: scale(0.97)`

### Cards

- Background: `var(--bg-secondary)`
- Border: `1px solid var(--border-subtle)`
- Hover: `transform: translateY(-1px); box-shadow: 0 10px 30px rgba(123,63,228,0.15)`
- Transition: `all 0.25s ease`

### Inputs

- Background: `var(--bg-elevated)`
- Border: `1px solid var(--border-subtle)`
- Text: `var(--text-primary)`
- Placeholder: `var(--text-muted)`
- Focus: `border-color: #7B3FE4; box-shadow: 0 0 0 2px rgba(123,63,228,0.25)`

### Navbar

- Background: `var(--bg-elevated)` with `backdrop-blur`
- Border-bottom: `var(--border-subtle)`
- Active link: gradient underline `#7B3FE4 → #D96BD8 → #F4A949`

---

## Theme Toggle

**Location:** Navbar, right side, before user profile / sign-out button.

**Behavior:**
1. On mount: read `localStorage.getItem('uplyft-theme')` → if null, check `window.matchMedia('(prefers-color-scheme: dark)')` → default accordingly
2. Toggle adds/removes `.dark` class on `document.documentElement`
3. Saves choice to `localStorage`
4. Smooth transition: `html { transition: background-color 0.3s ease, color 0.3s ease; }`

**UI:** Pill toggle with sun/moon icons (from lucide-react). Animated sliding indicator.

---

## Architecture

### New Files
- None needed as standalone — all changes go into existing files

### Modified Files

**Core (must update):**
1. `index.css` — Add CSS variables in `:root` and `.dark`, update ALL gradient/color values
2. `tailwind.config.js` — Replace color palette with CSS variable references
3. `App.jsx` — Add theme initialization, update landing page gradient
4. `Navbar.jsx` — Add theme toggle component
5. `useAppStore.js` — Add theme state (optional, since localStorage + class toggle is simpler)

**Components (replace Tailwind color classes):**
- All 42 components + 9 pages need `bg-white` → `bg-primary`, `text-gray-900` → `text-primary`, etc.
- Hardcoded hex values in JSX need conversion to CSS variable classes

### Migration Strategy

Replace Tailwind color classes systematically. All custom theme classes use `theme-` prefix to avoid conflicts with existing Tailwind utilities:

| Old Class | New Class | CSS Variable |
|-----------|-----------|--------------|
| `bg-white` | `bg-theme-primary` | `var(--bg-primary)` |
| `bg-gray-50`, `bg-sky-50`, `bg-[#f0f7ff]` | `bg-theme-secondary` | `var(--bg-secondary)` |
| `bg-white/80` (nav) | `bg-theme-elevated` | `var(--bg-elevated)` |
| `text-gray-900`, `text-[#262626]` | `text-theme-primary` | `var(--text-primary)` |
| `text-gray-600`, `text-gray-500` | `text-theme-secondary` | `var(--text-secondary)` |
| `text-gray-400`, `text-gray-300` | `text-theme-muted` | `var(--text-muted)` |
| `border-gray-200`, `border-slate-200` | `border-theme` | `var(--border-subtle)` |
| `bg-sky-50`, `bg-blue-50` (highlights) | `bg-theme-elevated` | `var(--bg-elevated)` |

### Edge Cases

1. **Resume templates** (ElegantTemplate, ModernSidebar) — NOT themed. These are document output and should stay as-is.
2. **"Cooked" text** — Keep orange glow effect. It fits the gold end of the gradient.
3. **Hero blobs/clouds** — Update colors to purple/pink tones for dark mode.
4. **Tech company logos** — SVG fills stay unchanged (they represent real brand colors).
5. **Charts (recharts)** — Update stroke/fill colors to use gradient purples.
6. **Razorpay checkout** — External widget, not themed.

---

## Design Decisions

1. **CSS variables over Tailwind `dark:` prefix** — single point of control, fewer file changes
2. **`.dark` class on `<html>`** — matches Tailwind's darkMode: 'class' convention
3. **localStorage + system preference** — user choice wins, system preference as fallback
4. **No separate ThemeContext** — overkill for a class toggle. A simple hook `useTheme()` with localStorage is sufficient
5. **Transition on `html` element** — smooth theme switching without per-element transitions
6. **Keep semantic colors** (red/green/yellow) — adjusted for dark backgrounds but functionally the same

# Pricing Overhaul & Credits Rebranding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix broken pricing economics, enforce **≥50% profit margin at 100% utilization** on all plans/packs, rebrand credits to "Lyft credits" with Sparkles icon.

**Architecture:** Frontend changes to `pricing.js` (config) and `Pricing.jsx` (display). One backend DB default fix (`models.py`). Prices stay affordable for Indian students. Different credit allocations per billing cycle to maintain margin across weekly/monthly/yearly.

**Tech Stack:** React + lucide-react (Sparkles icon), Python/SQLAlchemy (DB default)

---

## Profit Margin Analysis

### API Cost Per Feature

| Feature | Model(s) | External API | **Total Cost** |
|---------|----------|-------------|---------------|
| **AI Review** (4 cr) | gpt-4o × 7 blocks + web search | OpenAI web search ($0.03) | **$0.11** |
| **Enhance Resume** (3 cr) | gpt-4o (max_out=16384) | — | **$0.07** |
| **Job Matches** (2 cr) | gpt-4o + JSearch (5 pages) | RapidAPI ($0.04) | **$0.05** |
| **Tailor to JD** (4 cr) | gpt-4o + optional web | Optional ($0.03) | **$0.04** |
| **Resume Builder** (2 cr) | gpt-4o-mini | — | **$0.002** |

**Blended avg cost/credit:** ~$0.020 | **Worst case:** $0.028 (all AI Review)
**Target:** For ≥50% margin → revenue per credit must be ≥ **$0.040** (₹3.36)

---

## Current Plans — MARGIN PROBLEMS

| Plan | Cycle | Price | Credits | Cost @100% | **Margin** |
|------|-------|-------|---------|-----------|-----------|
| Starter | Monthly | ₹149 | 60 | $1.20 | 32% ⚠️ |
| Pro | Monthly | ₹349 | 200 | $4.00 | **4%** ❌ |
| Max | Monthly | ₹999 | 500 | $10.00 | **16%** ❌ |
| Starter | Weekly | ₹59 | 50 | $1.00 | **−43%** ❌ |
| Pro | Weekly | ₹129 | 180 | $3.60 | **−134%** ❌ |
| Max | Weekly | ₹399 | 400 | $8.00 | **−68%** ❌ |

---

## Proposed Changes — ALL Plans ≥50% Margin

### New Credit Allocations

| Plan | Weekly (was) | Monthly (was) | Yearly/mo (was) |
|------|-------------|---------------|-----------------|
| Free | 15 one-time | — | — |
| Starter | **12** (was 50) | **40** (was 60) | **25** (was 60) |
| Pro | **30** (was 180) | **100** (was 200) | **65** (was 200) |
| Max | **100** (was 400) | **250** (was 500) | **190** (was 500) |

### New Margins — ALL ≥50% ✅

**Weekly (INR):**

| Plan | Price | Credits | Cost @100% | **Margin** |
|------|-------|---------|-----------|-----------|
| Starter | ₹59 | 12 | $0.24 | **65.7%** ✅ |
| Pro | ₹129 | 30 | $0.60 | **61.0%** ✅ |
| Max | ₹399 | 100 | $2.00 | **57.9%** ✅ |

**Monthly (INR):**

| Plan | Price | Credits | Cost @100% | **Margin** |
|------|-------|---------|-----------|-----------|
| Starter | ₹149 | 40 | $0.80 | **54.8%** ✅ |
| Pro | ₹349 | 100 | $2.00 | **51.8%** ✅ |
| Max | ₹999 | 250 | $5.00 | **57.9%** ✅ |

**Yearly (INR, per month):**

| Plan | Price/yr | Credits/mo | Cost/mo | **Margin** |
|------|---------|------------|--------|-----------|
| Starter | ₹1,190 | 25 | $0.50 | **57.6%** ✅ |
| Pro | ₹2,790 | 65 | $1.30 | **53.1%** ✅ |
| Max | ₹7,990 | 190 | $3.80 | **52.1%** ✅ |

**USD Monthly (for reference):**

| Plan | Price | Credits | Cost @100% | **Margin** |
|------|-------|---------|-----------|-----------|
| Starter | $2.99 | 40 | $0.80 | **73.2%** ✅ |
| Pro | $6.99 | 100 | $2.00 | **71.4%** ✅ |
| Max | $19.99 | 250 | $5.00 | **75.0%** ✅ |

### New Pack Prices (INR) — All ≥50% Margin

| Pack | **New Price** | ₹/credit | Badge | **Margin** |
|------|-------------|----------|-------|-----------|
| 20 cr | **₹69** | ₹3.45 | — | **51.2%** ✅ |
| 60 cr | **₹209** | ₹3.48 | Popular | **51.5%** ✅ |
| 120 cr | **₹399** | ₹3.33 | Best Value | **50.0%** ✅ |
| 250 cr | **₹849** | ₹3.40 | Mega Pack | **50.6%** ✅ |

### International Pack Prices (PPP-adjusted)

| Pack | USD | GBP | EUR | AUD | CAD | SGD | AED |
|------|-----|-----|-----|-----|-----|-----|-----|
| 20 cr | $1.39 | £1.19 | €1.29 | A$2.29 | C$1.89 | S$1.89 | 4.99 |
| 60 cr | $4.19 | £3.49 | €3.99 | A$6.99 | C$5.59 | S$5.49 | 15.49 |
| 120 cr | $7.99 | £6.69 | €7.49 | A$13.49 | C$10.69 | S$10.49 | 29.49 |
| 250 cr | $16.99 | £13.99 | €15.99 | A$28.49 | C$22.99 | S$22.99 | 62.49 |

### Branding: "Lyft Credits" + Sparkles Icon

- Replace `Gem` icon with `Sparkles` from lucide-react
- Rename credit references to "Lyft" / "Lyft credits"
- Keep teal color scheme (#1E8C78)

---

## Tasks

### Task 1: Update Credit Allocations
**File:** `frontend/src/config/pricing.js:134-150`

### Task 2: Fix Pack Prices (All 8 Currencies)
**File:** `frontend/src/config/pricing.js:20-131`

### Task 3: Rebrand Credits — Gem → Sparkles + "Lyft"
**File:** `frontend/src/components/Pricing.jsx`

### Task 4: Fix Backend Default Credits (50→15)
**File:** `backend/app/db/models.py:170`

### Task 5: Build & Commit

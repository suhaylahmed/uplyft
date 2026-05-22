# Credit System Design Spec

**Date:** 2026-04-18  
**Status:** Design approved, pending implementation

## Problem

Users have no visibility into their credit balance after login. The database has no credit transaction tracking. Payment checkout doesn't actually credit user accounts. Yearly pricing plans give fewer credits than monthly plans despite being billed annually — a poor value proposition.

## Approach

Build a centralized credit system with:
1. A `credit_transactions` table for full audit trail
2. A backend `CreditService` for all credit operations (atomic balance + transaction logging)
3. Stripe and Razorpay webhook endpoints to credit users after verified payment
4. A clean minimalist credit badge in the Navbar with slot-machine deduction animation
5. Fix yearly pricing to give MORE credits than monthly (loyalty reward)

---

## Database Changes

### New Table: `credit_transactions`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID, PK | Primary key |
| `user_id` | FK → users.id | Owner of this transaction |
| `amount` | Integer | Positive = added, negative = spent |
| `balance_after` | Integer | User's balance snapshot after this event |
| `transaction_type` | Enum | PURCHASE, SUBSCRIPTION_GRANT, FEATURE_USE, REFUND, ADMIN_ADJUSTMENT |
| `description` | String | Human-readable: "AI Review", "Pro Plan monthly grant", "120 credit pack" |
| `reference_id` | String, nullable | Stripe session ID, Razorpay order ID, etc. |
| `feature_name` | String, nullable | Which feature consumed credits (for analytics) |
| `created_at` | DateTime | Timestamp |

Indexes: `user_id`, `created_at`, `transaction_type`.

### Existing `users` Table (No Schema Change)

- `ai_credits` (Integer, default=10) — kept as denormalized balance for fast reads
- `subscription_tier` (String, default="free") — already exists

Every credit change goes through `CreditService`, which updates `ai_credits` AND inserts a `credit_transactions` row in a single database transaction.

---

## Backend: CreditService

New file: `backend/app/services/credit_service.py`

### Methods

- **`check_balance(user_id: str) -> int`** — returns current credit count from `users.ai_credits`
- **`deduct_credits(user_id: str, amount: int, feature_name: str) -> CreditTransaction`** — atomically deducts balance + logs transaction. Raises `InsufficientCreditsError` if balance < amount.
- **`add_credits(user_id: str, amount: int, transaction_type: TransactionType, reference_id: str = None, description: str = None) -> CreditTransaction`** — atomically adds to balance + logs transaction.
- **`get_transaction_history(user_id: str, limit: int = 50) -> list[CreditTransaction]`** — returns recent transactions for a user.

All operations use a single DB transaction to prevent race conditions.

---

## Backend: Webhook Endpoints

### Stripe Webhook: `POST /api/webhooks/stripe`

- Verify signature using `stripe.Webhook.construct_event()` with endpoint secret
- Handle `checkout.session.completed` event
- Extract user email/ID and credits amount from session metadata
- Call `CreditService.add_credits()` with `transaction_type=PURCHASE`, `reference_id=session.id`

### Razorpay Webhook: `POST /api/webhooks/razorpay`

- Verify signature using HMAC-SHA256 with webhook secret
- Handle `payment.captured` event
- Extract user and credits from payment notes
- Call `CreditService.add_credits()` with `transaction_type=PURCHASE`, `reference_id=order_id`

### Checkout Flow Update

The existing checkout route (`/api/checkout/create-session`) needs to include the user's email and credit amount in the payment session metadata so webhooks can identify who to credit.

---

## Backend: Credit Gate

Each AI-powered route checks credits before processing:

1. Call `CreditService.check_balance(user_id)`
2. If `balance < required_credits`: return HTTP 402 with `{ "error": "insufficient_credits", "required": N, "available": M, "buy_url": "/pricing" }`
3. If `balance >= required_credits`: proceed with the action, then call `CreditService.deduct_credits()` after successful completion
4. If `balance == 0` after deduction (last action): include `warning: "credits_depleted"` in the response

### Soft Block Behavior

When credits reach 0, the user's **current** action completes normally but the response includes a warning. The **next** action attempt will be blocked with the 402 response.

### Routes to Gate

| Route | Feature | Credit Cost |
|-------|---------|-------------|
| `/api/analyze` | AI Review | 4 |
| `/api/enhance` | Enhance Resume | 3 |
| `/api/jobs` | Job Matches | 2 |
| `/api/tailor-resume` | Tailor to JD | 4 |
| `/api/resume-builder` | Resume Builder | 2 |

Credit costs sourced from `CREDITS_PER_FEATURE` config (already defined in frontend `pricing.js`, will add backend equivalent).

---

## Backend: Auth Endpoint Update

`GET /auth/me` response updated to include:

```json
{
  "email": "user@example.com",
  "name": "User Name",
  "picture": "https://...",
  "credits": 47,
  "subscription_tier": "pro"
}
```

---

## Frontend: Credit Balance in Navbar

### Design: Clean Minimalist Credit Chip

The credit balance displays as a small chip in the Navbar, positioned to the left of the user avatar.

**Visual specs:**
- Light gray background (`#f7f8fa`), subtle border (`#e8ecf1`), rounded corners (`10px`)
- Small gold coin icon (18px circle, gradient `#fbbf24 → #f59e0b`)
- Credit number in `font-weight: 600`, `14px`, `color: #1a1a2e`
- "cr" label in `11px`, `color: #94a3b8`
- No glow effects in resting state — clean and quiet

### Slot-Machine Deduction Animation

When credits are deducted:

1. **Chip background** transitions to warm amber (`#fff8eb`, border `#f0d68a`) — 300ms
2. **Each digit** has a vertical strip (0-9) that physically scrolls to the new number
3. **Staggered timing**: left digit rolls first, then right — 80ms delay per digit
4. **Duration**: 500ms per digit, cubic-bezier(0.3, 0.9, 0.3, 1)
5. **Floating cost badge** (`-4`) rises from the chip and fades out — 1s ease-out
6. **Chip returns** to neutral gray — 300ms transition
7. **Low balance** (≤5 credits): subtle red text below or near the chip

### State Management

- Credits stored in Zustand store (`useAppStore`) as `user.credits`
- Fetched on login from `/auth/me` response
- Updated locally on feature use (optimistic) and confirmed by backend response
- Webhook-triggered credit additions: polled or via WebSocket (v2 enhancement)

---

## Frontend: Insufficient Credits UX

When a feature returns HTTP 402:

1. Show a clean modal: "Not enough credits — You need {N} credits for {feature}. You have {available}."
2. CTA buttons: "Buy Credits" (links to pricing page) and "Dismiss"
3. The credit chip in the navbar flashes red briefly

---

## Pricing Fix: Updated Credit Allocation

### Problem

Current yearly allocations give fewer credits/month than monthly:
- Monthly Max: 300/mo → Yearly Max: 200/mo (33% fewer!)

### Solution

Yearly subscribers get **more** credits than monthly as a loyalty reward.

```javascript
CREDITS_ALLOCATION = {
  weekly: {
    Starter: 15,
    Pro: 35,
    Max: 115
  },
  monthly: {
    Starter: 40,
    Pro: 95,
    Max: 300
  },
  yearly: {
    Starter: 50,   // was 26, now +25% vs monthly
    Pro: 115,       // was 65, now +21% vs monthly
    Max: 350        // was 200, now +17% vs monthly
  }
};
```

### Cost-per-Credit Comparison (USD)

| Cycle | Starter | Pro | Max |
|-------|---------|-----|-----|
| Weekly | $0.17/cr | $0.17/cr | $0.13/cr |
| Monthly | $0.15/cr | $0.16/cr | $0.12/cr |
| Yearly | $0.08/cr | $0.09/cr | $0.07/cr |
| Top-up (best) | $0.12/cr | $0.12/cr | $0.12/cr |

Yearly is now the best deal — better even than top-up packs.

### Top-Up Packs (No Changes)

| Pack | Price (USD) | Per Credit |
|------|-------------|------------|
| 20 credits | $2.99 | $0.15 |
| 60 credits | $8.49 | $0.14 |
| 120 credits | $15.99 | $0.13 |
| 250 credits | $29.99 | $0.12 |

---

## Files to Create/Modify

### New Files
- `backend/app/services/credit_service.py` — CreditService class
- `backend/app/routes/webhooks.py` — Stripe + Razorpay webhook endpoints
- `backend/alembic/versions/XXX_add_credit_transactions.py` — Migration
- `frontend/src/components/CreditBadge.jsx` — Navbar credit chip component

### Modified Files
- `backend/app/db/models.py` — Add `CreditTransaction` model + `TransactionType` enum
- `backend/app/routes/auth.py` — Add `credits` and `subscription_tier` to `/me` response
- `backend/app/routes/checkout.py` — Include user/credit metadata in payment sessions
- `backend/app/routes/analyze.py` — Add credit gate
- `backend/app/routes/enhance.py` — Add credit gate
- `backend/app/routes/jobs.py` — Add credit gate
- `backend/app/routes/tailor_resume.py` — Add credit gate
- `backend/app/routes/resume_builder.py` — Add credit gate
- `backend/app/main.py` — Register webhook routes
- `frontend/src/config/pricing.js` — Update yearly CREDITS_ALLOCATION
- `frontend/src/components/Navbar.jsx` — Add CreditBadge component
- `frontend/src/store/useAppStore.js` — Add credits slice
- `frontend/src/api/client.js` — Handle 402 responses globally

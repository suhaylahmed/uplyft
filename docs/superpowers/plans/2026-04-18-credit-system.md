# Credit System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a centralized credit system with database tracking, payment webhook verification, navbar credit display with slot-machine animation, and fixed yearly pricing.

**Architecture:** A new `CreditTransaction` model and `CreditService` handle all credit operations atomically. Stripe/Razorpay webhooks verify payments before crediting users. The frontend shows a minimalist credit chip in the Navbar with slot-machine digit-roll animation on deduction. Credit gates on AI routes enforce balance checks with soft-block behavior.

**Tech Stack:** Python/FastAPI, SQLAlchemy, Alembic, Stripe SDK, Razorpay SDK, React, Zustand, Tailwind CSS, CSS transitions.

**Spec:** `docs/superpowers/specs/2026-04-18-credit-system-design.md`

---

## File Structure

### New Files

| File | Responsibility |
|------|---------------|
| `backend/app/db/models.py` (modify) | Add `TransactionType` enum + `CreditTransaction` model |
| `backend/app/services/credit_service.py` | All credit operations: check, deduct, add, history |
| `backend/app/routes/webhooks.py` | Stripe + Razorpay payment webhook endpoints |
| `backend/alembic/versions/004_add_credit_transactions.py` | Migration for new table |
| `backend/app/config.py` (modify) | Add `stripe_webhook_secret`, `razorpay_webhook_secret`, `CREDITS_PER_FEATURE` |
| `backend/tests/test_credit_service.py` | Tests for CreditService |
| `backend/tests/test_webhooks.py` | Tests for webhook endpoints |
| `backend/tests/test_credit_gate.py` | Tests for credit gating on routes |
| `frontend/src/components/CreditBadge.jsx` | Navbar credit chip + slot-machine animation |
| `frontend/src/config/pricing.js` (modify) | Fix yearly CREDITS_ALLOCATION |
| `frontend/src/components/Navbar.jsx` (modify) | Add CreditBadge component |
| `frontend/src/store/useAppStore.js` (modify) | Add credits slice |
| `frontend/src/api/client.js` (modify) | Add 402 insufficient_credits handling |
| `frontend/src/components/InsufficientCreditsModal.jsx` | Modal shown when credits run out |

### Existing Files Modified

| File | Change |
|------|--------|
| `backend/app/main.py` | Register webhook routes |
| `backend/app/routes/auth.py` | Return credits + tier in `/me` |
| `backend/app/routes/analyze.py` | Add credit gate to `analyze_resume_job` and `rate_resume` |
| `backend/app/routes/enhance.py` | Add credit gate to `enhance_resume` and `enhance_field` |
| `backend/app/routes/jobs.py` | Add credit gate to `find_matching_jobs` |
| `backend/app/routes/resume_builder.py` | Add credit gate to `render_preview` and `render_pdf` |
| `backend/app/routes/checkout.py` | Include user email + credits in payment metadata |

---

## Task 1: Add TransactionType Enum and CreditTransaction Model

**Files:**
- Modify: `backend/app/db/models.py` (add after line 78, the `FollowUpType` enum)
- Test: `backend/tests/test_credit_service.py` (create)

- [ ] **Step 1: Add TransactionType enum to models.py**

Add after the `FollowUpType` enum (after line 78):

```python
class TransactionType(str, enum.Enum):
    PURCHASE = "PURCHASE"
    SUBSCRIPTION_GRANT = "SUBSCRIPTION_GRANT"
    FEATURE_USE = "FEATURE_USE"
    REFUND = "REFUND"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT"
```

- [ ] **Step 2: Add CreditTransaction model to models.py**

Add after the `UserSession` class (after line 247):

```python
class CreditTransaction(Base):
    """Tracks all credit changes for audit trail"""
    __tablename__ = "credit_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    amount: Mapped[int] = mapped_column(Integer, nullable=False)  # positive = added, negative = spent
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)

    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    reference_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Stripe/Razorpay ID
    feature_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relationships
    user: Mapped["User"] = relationship("User", backref="credit_transactions")

    # Indexes
    __table_args__ = (
        Index("ix_credit_transactions_user_created", "user_id", "created_at"),
        Index("ix_credit_transactions_type", "transaction_type"),
        Index("ix_credit_transactions_reference", "reference_id"),
    )

    def __repr__(self):
        return f"<CreditTransaction(id={self.id}, user_id={self.user_id}, amount={self.amount}, type={self.transaction_type})>"
```

- [ ] **Step 3: Verify model loads without errors**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.db.models import CreditTransaction, TransactionType; print('OK')"`
Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add backend/app/db/models.py
git commit -m "feat(credits): add TransactionType enum and CreditTransaction model"
```

---

## Task 2: Create Alembic Migration for credit_transactions Table

**Files:**
- Create: `backend/alembic/versions/004_add_credit_transactions.py`

- [ ] **Step 1: Create migration file**

Create `backend/alembic/versions/004_add_credit_transactions.py`:

```python
"""Add credit_transactions table

Revision ID: 004_add_credit_transactions
Revises: 003_add_career_ops_models
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa


revision = '004_add_credit_transactions'
down_revision = '003_add_career_ops_models'
branch_labels = None
depends_on = None


def upgrade():
    # Create TransactionType enum
    transaction_type_enum = sa.Enum(
        'PURCHASE', 'SUBSCRIPTION_GRANT', 'FEATURE_USE', 'REFUND', 'ADMIN_ADJUSTMENT',
        name='transactiontype'
    )
    transaction_type_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'credit_transactions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('balance_after', sa.Integer(), nullable=False),
        sa.Column('transaction_type', transaction_type_enum, nullable=False),
        sa.Column('description', sa.String(500), nullable=False),
        sa.Column('reference_id', sa.String(255), nullable=True),
        sa.Column('feature_name', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_index('ix_credit_transactions_user_id', 'credit_transactions', ['user_id'])
    op.create_index('ix_credit_transactions_user_created', 'credit_transactions', ['user_id', 'created_at'])
    op.create_index('ix_credit_transactions_type', 'credit_transactions', ['transaction_type'])
    op.create_index('ix_credit_transactions_reference', 'credit_transactions', ['reference_id'])


def downgrade():
    op.drop_table('credit_transactions')
    sa.Enum(name='transactiontype').drop(op.get_bind(), checkfirst=True)
```

- [ ] **Step 2: Verify migration file is valid Python**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "import importlib.util; spec = importlib.util.spec_from_file_location('m', 'backend/alembic/versions/004_add_credit_transactions.py'); mod = importlib.util.module_from_spec(spec); print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/alembic/versions/004_add_credit_transactions.py
git commit -m "feat(credits): add migration for credit_transactions table"
```

---

## Task 3: Add Credit Config to Backend

**Files:**
- Modify: `backend/app/config.py`

- [ ] **Step 1: Add webhook secrets and credit costs to Settings class**

In `backend/app/config.py`, add these fields to the `Settings` class (after the existing `razorpay_key_secret` field):

```python
    # Webhook secrets
    stripe_webhook_secret: str = ""
    razorpay_webhook_secret: str = ""

    # Credit costs per feature
    credits_per_feature: dict = {
        "AI_REVIEW": 4,
        "ENHANCE_RESUME": 3,
        "ENHANCE_FIELD": 3,
        "JOB_MATCHES": 2,
        "TAILOR_TO_JD": 4,
        "RESUME_BUILDER": 2,
    }
```

- [ ] **Step 2: Verify config loads**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.config import get_settings; s = get_settings(); print(s.credits_per_feature)"`
Expected: prints the dict

- [ ] **Step 3: Commit**

```bash
git add backend/app/config.py
git commit -m "feat(credits): add webhook secrets and credit cost config"
```

---

## Task 4: Build CreditService

**Files:**
- Create: `backend/app/services/credit_service.py`
- Create: `backend/tests/test_credit_service.py`

- [ ] **Step 1: Write failing tests for CreditService**

Create `backend/tests/test_credit_service.py`:

```python
"""Tests for CreditService"""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session

from app.services.credit_service import CreditService, InsufficientCreditsError
from app.db.models import User, CreditTransaction, TransactionType


@pytest.fixture
def mock_db():
    db = MagicMock(spec=Session)
    return db


@pytest.fixture
def mock_user():
    user = MagicMock(spec=User)
    user.id = "user-123"
    user.ai_credits = 47
    return user


class TestCheckBalance:
    def test_returns_user_credits(self, mock_db, mock_user):
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        balance = CreditService.check_balance(mock_db, "user-123")
        assert balance == 47

    def test_returns_zero_for_missing_user(self, mock_db):
        mock_db.query.return_value.filter.return_value.first.return_value = None
        balance = CreditService.check_balance(mock_db, "nonexistent")
        assert balance == 0


class TestDeductCredits:
    def test_deducts_and_logs_transaction(self, mock_db, mock_user):
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user
        txn = CreditService.deduct_credits(mock_db, "user-123", 4, "AI_REVIEW")
        assert mock_user.ai_credits == 43
        assert txn.amount == -4
        assert txn.balance_after == 43
        assert txn.transaction_type == TransactionType.FEATURE_USE
        assert txn.feature_name == "AI_REVIEW"
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_raises_on_insufficient_credits(self, mock_db, mock_user):
        mock_user.ai_credits = 2
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user
        with pytest.raises(InsufficientCreditsError) as exc_info:
            CreditService.deduct_credits(mock_db, "user-123", 4, "AI_REVIEW")
        assert exc_info.value.required == 4
        assert exc_info.value.available == 2


class TestAddCredits:
    def test_adds_and_logs_transaction(self, mock_db, mock_user):
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user
        txn = CreditService.add_credits(
            mock_db, "user-123", 120,
            TransactionType.PURCHASE,
            reference_id="cs_stripe_123",
            description="120 credit pack"
        )
        assert mock_user.ai_credits == 167  # 47 + 120
        assert txn.amount == 120
        assert txn.balance_after == 167
        assert txn.transaction_type == TransactionType.PURCHASE
        assert txn.reference_id == "cs_stripe_123"
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()


class TestGetTransactionHistory:
    def test_returns_recent_transactions(self, mock_db):
        mock_txns = [MagicMock(spec=CreditTransaction) for _ in range(3)]
        mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = mock_txns
        history = CreditService.get_transaction_history(mock_db, "user-123", limit=50)
        assert len(history) == 3
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_credit_service.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.services.credit_service'`

- [ ] **Step 3: Implement CreditService**

Create `backend/app/services/credit_service.py`:

```python
"""
Centralized credit management service.
All credit operations (add, deduct, check) go through this service
to maintain atomic consistency between user balance and transaction log.
"""
import uuid
from typing import Optional, List

from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.models import User, CreditTransaction, TransactionType


class InsufficientCreditsError(Exception):
    """Raised when a user doesn't have enough credits for an operation."""
    def __init__(self, required: int, available: int):
        self.required = required
        self.available = available
        super().__init__(f"Insufficient credits: need {required}, have {available}")


class CreditService:
    @staticmethod
    def check_balance(db: Session, user_id: str) -> int:
        """Returns current credit balance for a user."""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return 0
        return user.ai_credits

    @staticmethod
    def deduct_credits(
        db: Session,
        user_id: str,
        amount: int,
        feature_name: str,
        description: Optional[str] = None,
    ) -> CreditTransaction:
        """
        Atomically deduct credits and log the transaction.
        Uses SELECT FOR UPDATE to prevent race conditions.
        """
        user = db.query(User).filter(User.id == user_id).with_for_update().first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        if user.ai_credits < amount:
            raise InsufficientCreditsError(required=amount, available=user.ai_credits)

        user.ai_credits -= amount
        new_balance = user.ai_credits

        txn = CreditTransaction(
            id=str(uuid.uuid4()),
            user_id=user_id,
            amount=-amount,
            balance_after=new_balance,
            transaction_type=TransactionType.FEATURE_USE,
            description=description or feature_name,
            feature_name=feature_name,
        )
        db.add(txn)
        db.commit()
        return txn

    @staticmethod
    def add_credits(
        db: Session,
        user_id: str,
        amount: int,
        transaction_type: TransactionType,
        reference_id: Optional[str] = None,
        description: Optional[str] = None,
    ) -> CreditTransaction:
        """
        Atomically add credits and log the transaction.
        Used for purchases, subscription grants, refunds, etc.
        """
        user = db.query(User).filter(User.id == user_id).with_for_update().first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.ai_credits += amount
        new_balance = user.ai_credits

        txn = CreditTransaction(
            id=str(uuid.uuid4()),
            user_id=user_id,
            amount=amount,
            balance_after=new_balance,
            transaction_type=transaction_type,
            description=description or f"{amount} credits added",
            reference_id=reference_id,
        )
        db.add(txn)
        db.commit()
        return txn

    @staticmethod
    def get_transaction_history(
        db: Session, user_id: str, limit: int = 50
    ) -> List[CreditTransaction]:
        """Returns recent credit transactions for a user, newest first."""
        return (
            db.query(CreditTransaction)
            .filter(CreditTransaction.user_id == user_id)
            .order_by(desc(CreditTransaction.created_at))
            .limit(limit)
            .all()
        )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_credit_service.py -v`
Expected: All 5 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/credit_service.py backend/tests/test_credit_service.py
git commit -m "feat(credits): implement CreditService with tests"
```

---

## Task 5: Update /auth/me to Return Credits

**Files:**
- Modify: `backend/app/routes/auth.py` (lines 277-294)

- [ ] **Step 1: Update the /me endpoint to include credits and subscription_tier**

In `backend/app/routes/auth.py`, replace the `me_endpoint` function (lines 277-294):

```python
@router.get("/me")
async def me_endpoint(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    """Get current authenticated user"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    
    token = authorization.replace("Bearer ", "")
    session = SessionCRUD.get_by_token(db, token)
    
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    user = session.user
    return {
        "email": user.email,
        "name": user.name,
        "picture": user.picture,
        "credits": user.ai_credits,
        "subscription_tier": user.subscription_tier,
    }
```

- [ ] **Step 2: Verify the change**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.routes.auth import router; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/routes/auth.py
git commit -m "feat(credits): return credits and tier in /auth/me response"
```

---

## Task 6: Build Webhook Endpoints

**Files:**
- Create: `backend/app/routes/webhooks.py`
- Modify: `backend/app/main.py` (register routes)
- Create: `backend/tests/test_webhooks.py`

- [ ] **Step 1: Write failing tests for webhook endpoints**

Create `backend/tests/test_webhooks.py`:

```python
"""Tests for payment webhook endpoints"""
import json
import hmac
import hashlib
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestStripeWebhook:
    @patch("app.routes.webhooks.stripe.Webhook.construct_event")
    @patch("app.routes.webhooks.get_db")
    def test_successful_checkout_credits_user(self, mock_get_db, mock_construct, client):
        mock_db = MagicMock()
        mock_get_db.return_value = iter([mock_db])

        mock_user = MagicMock()
        mock_user.id = "user-123"
        mock_user.ai_credits = 47
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        mock_construct.return_value = {
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_123",
                    "metadata": {
                        "user_email": "test@example.com",
                        "credits_amount": "120",
                        "item_description": "120 credit pack"
                    }
                }
            }
        }

        response = client.post(
            "/api/webhooks/stripe",
            content=b"raw_body",
            headers={"stripe-signature": "test_sig"}
        )
        assert response.status_code == 200

    @patch("app.routes.webhooks.stripe.Webhook.construct_event")
    def test_ignores_non_checkout_events(self, mock_construct, client):
        mock_construct.return_value = {
            "type": "payment_intent.created",
            "data": {"object": {}}
        }

        response = client.post(
            "/api/webhooks/stripe",
            content=b"raw_body",
            headers={"stripe-signature": "test_sig"}
        )
        assert response.status_code == 200


class TestRazorpayWebhook:
    @patch("app.routes.webhooks.get_db")
    @patch("app.routes.webhooks.get_settings")
    def test_successful_payment_credits_user(self, mock_settings, mock_get_db, client):
        mock_db = MagicMock()
        mock_get_db.return_value = iter([mock_db])

        settings = MagicMock()
        settings.razorpay_webhook_secret = "test_secret"
        mock_settings.return_value = settings

        mock_user = MagicMock()
        mock_user.id = "user-123"
        mock_user.ai_credits = 47
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        payload = json.dumps({
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_test_123",
                        "order_id": "order_test_123",
                        "notes": {
                            "user_email": "test@example.com",
                            "credits_amount": "60",
                            "item_description": "60 credit pack"
                        }
                    }
                }
            }
        })

        signature = hmac.new(
            b"test_secret", payload.encode(), hashlib.sha256
        ).hexdigest()

        response = client.post(
            "/api/webhooks/razorpay",
            content=payload.encode(),
            headers={"x-razorpay-signature": signature}
        )
        assert response.status_code == 200
```

- [ ] **Step 2: Implement webhook endpoints**

Create `backend/app/routes/webhooks.py`:

```python
"""
Payment webhook endpoints for Stripe and Razorpay.
Verifies payment signatures and credits user accounts.
"""
import hmac
import hashlib
import json
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy.orm import Session
import stripe

from app.config import get_settings
from app.db.database import get_db
from app.db.models import User, TransactionType
from app.services.credit_service import CreditService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events. Verifies signature and credits user on checkout.session.completed."""
    settings = get_settings()
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
    except stripe.error.SignatureVerificationError:
        logger.warning("Stripe webhook signature verification failed")
        raise HTTPException(status_code=400, detail="Invalid signature")
    except Exception as e:
        logger.error(f"Stripe webhook error: {e}")
        raise HTTPException(status_code=400, detail="Webhook error")

    if event["type"] == "checkout.session.completed":
        session_obj = event["data"]["object"]
        metadata = session_obj.get("metadata", {})
        user_email = metadata.get("user_email")
        credits_amount = int(metadata.get("credits_amount", 0))
        description = metadata.get("item_description", "Credit purchase")
        session_id = session_obj.get("id", "")

        if not user_email or credits_amount <= 0:
            logger.warning(f"Stripe webhook missing metadata: email={user_email}, credits={credits_amount}")
            return {"status": "ignored", "reason": "missing metadata"}

        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.email == user_email).first()
            if not user:
                logger.warning(f"Stripe webhook: user not found for email={user_email}")
                return {"status": "ignored", "reason": "user not found"}

            CreditService.add_credits(
                db, user.id, credits_amount,
                TransactionType.PURCHASE,
                reference_id=session_id,
                description=description
            )
            logger.info(f"Stripe: credited {credits_amount} to user {user.email} (session={session_id})")
        except Exception as e:
            logger.error(f"Stripe webhook credit error: {e}")
            db.rollback()
            raise HTTPException(status_code=500, detail="Credit processing failed")
        finally:
            db.close()

    return {"status": "ok"}


@router.post("/razorpay")
async def razorpay_webhook(request: Request):
    """Handle Razorpay webhook events. Verifies HMAC signature and credits user on payment.captured."""
    settings = get_settings()
    payload = await request.body()
    signature = request.headers.get("x-razorpay-signature", "")

    if settings.razorpay_webhook_secret:
        expected_sig = hmac.new(
            settings.razorpay_webhook_secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, signature):
            logger.warning("Razorpay webhook signature verification failed")
            raise HTTPException(status_code=400, detail="Invalid signature")

    try:
        body = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    event_type = body.get("event")
    if event_type == "payment.captured":
        payment = body.get("payload", {}).get("payment", {}).get("entity", {})
        notes = payment.get("notes", {})
        user_email = notes.get("user_email")
        credits_amount = int(notes.get("credits_amount", 0))
        description = notes.get("item_description", "Credit purchase")
        order_id = payment.get("order_id", "")

        if not user_email or credits_amount <= 0:
            logger.warning(f"Razorpay webhook missing notes: email={user_email}, credits={credits_amount}")
            return {"status": "ignored", "reason": "missing metadata"}

        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.email == user_email).first()
            if not user:
                logger.warning(f"Razorpay webhook: user not found for email={user_email}")
                return {"status": "ignored", "reason": "user not found"}

            CreditService.add_credits(
                db, user.id, credits_amount,
                TransactionType.PURCHASE,
                reference_id=order_id,
                description=description
            )
            logger.info(f"Razorpay: credited {credits_amount} to user {user.email} (order={order_id})")
        except Exception as e:
            logger.error(f"Razorpay webhook credit error: {e}")
            db.rollback()
            raise HTTPException(status_code=500, detail="Credit processing failed")
        finally:
            db.close()

    return {"status": "ok"}
```

- [ ] **Step 3: Register webhook routes in main.py**

In `backend/app/main.py`, add the import and route registration. Find where other routes are registered and add:

```python
from app.routes import webhooks
```

And in the route registration section:

```python
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])
```

- [ ] **Step 4: Run webhook tests**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_webhooks.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/routes/webhooks.py backend/app/main.py backend/tests/test_webhooks.py
git commit -m "feat(credits): add Stripe and Razorpay webhook endpoints with tests"
```

---

## Task 7: Update Checkout to Include User Metadata

**Files:**
- Modify: `backend/app/routes/checkout.py`

- [ ] **Step 1: Add auth dependency and include metadata in payment sessions**

In `backend/app/routes/checkout.py`, add auth imports at the top (after existing imports):

```python
from app.routes.auth import get_current_user
from app.db.database import get_db
from app.db import models
from sqlalchemy.orm import Session
from typing import Optional
```

Update `CheckoutRequest` to include user email (or get from auth):

Update the `create_checkout_session` function signature to accept current user:

```python
@router.post("/create-session", response_model=CheckoutResponse)
async def create_checkout_session(
    request: CheckoutRequest,
    current_user: Optional[models.User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
```

In the **Stripe flow** (the `stripe.checkout.Session.create` call), add metadata to the session:

```python
user_email = current_user.email if current_user else "anonymous"
item_desc = f"{request.plan_name} Plan - {request.billing_cycle}" if request.item_type == "plan" else f"{request.credits_amount} credits"

session = stripe.checkout.Session.create(
    payment_method_types=['card'],
    line_items=[{
        'price_data': {
            'currency': request.currency.lower(),
            'product_data': {
                'name': item_desc,
                'description': f"{request.credits_amount} credits",
            },
            'unit_amount': amount_minor,
        },
        'quantity': 1,
    }],
    mode='payment' if request.billing_cycle == 'one_time' else 'subscription',
    success_url="http://localhost:5173/dashboard?payment_success=true",
    cancel_url="http://localhost:5173/pricing?payment_cancelled=true",
    metadata={
        "user_email": user_email,
        "credits_amount": str(request.credits_amount),
        "item_description": item_desc,
    },
)
```

In the **Razorpay flow**, add user email to the notes:

```python
user_email = current_user.email if current_user else "anonymous"
data = {
    "amount": amount_minor,
    "currency": "INR",
    "receipt": f"rcpt_{request.plan_name}_{request.billing_cycle}"[:40],
    "notes": {
        "item": item_desc,
        "credits": str(request.credits_amount),
        "user_email": user_email,
        "credits_amount": str(request.credits_amount),
        "item_description": item_desc,
    }
}
```

- [ ] **Step 2: Verify the route loads**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.routes.checkout import router; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/routes/checkout.py
git commit -m "feat(credits): include user metadata in Stripe/Razorpay payment sessions"
```

---

## Task 8: Add Credit Gate to AI Routes

**Files:**
- Modify: `backend/app/routes/analyze.py`
- Modify: `backend/app/routes/enhance.py`
- Modify: `backend/app/routes/jobs.py`
- Modify: `backend/app/routes/resume_builder.py`
- Create: `backend/tests/test_credit_gate.py`

- [ ] **Step 1: Write failing test for credit gate behavior**

Create `backend/tests/test_credit_gate.py`:

```python
"""Tests for credit gating on AI routes"""
import pytest
from unittest.mock import MagicMock, patch
from app.services.credit_service import CreditService, InsufficientCreditsError


class TestCreditGateLogic:
    """Test the credit gate helper function"""

    def test_deducts_when_sufficient(self):
        mock_db = MagicMock()
        mock_user = MagicMock()
        mock_user.id = "user-123"
        mock_user.ai_credits = 10

        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        txn = CreditService.deduct_credits(mock_db, "user-123", 4, "AI_REVIEW")
        assert mock_user.ai_credits == 6
        assert txn.amount == -4

    def test_raises_when_insufficient(self):
        mock_db = MagicMock()
        mock_user = MagicMock()
        mock_user.id = "user-123"
        mock_user.ai_credits = 2

        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        with pytest.raises(InsufficientCreditsError) as exc_info:
            CreditService.deduct_credits(mock_db, "user-123", 4, "AI_REVIEW")
        assert exc_info.value.required == 4
        assert exc_info.value.available == 2
```

- [ ] **Step 2: Run tests to verify they pass** (uses already-built CreditService)

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/test_credit_gate.py -v`
Expected: PASS

- [ ] **Step 3: Add credit gate to analyze.py**

In `backend/app/routes/analyze.py`, add imports at top:

```python
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.config import get_settings
```

In the `analyze_resume_job` function, add credit check near the start of the function body (after parameter validation, before AI processing). Find the section where the actual AI call begins and add before it:

```python
    # Credit gate
    settings = get_settings()
    if current_user:
        credits_needed = settings.credits_per_feature["AI_REVIEW"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "AI Review"
                }
            )
```

After the successful AI response is generated (near the `return` statement), add credit deduction:

```python
    # Deduct credits after successful processing
    if current_user:
        try:
            CreditService.deduct_credits(db, current_user.id, credits_needed, "AI_REVIEW", description="AI Review")
        except InsufficientCreditsError:
            pass  # Soft block: already checked above, race condition edge case
```

Apply the same pattern to `rate_resume` (uses `require_user` so `current_user` is always present — no `if current_user` guard needed).

- [ ] **Step 4: Add credit gate to enhance.py**

Same pattern in `backend/app/routes/enhance.py`. Add the same imports. In `enhance_resume`:

Credit check before AI processing:
```python
    settings = get_settings()
    if current_user:
        credits_needed = settings.credits_per_feature["ENHANCE_RESUME"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "Enhance Resume"
                }
            )
```

After successful processing:
```python
    if current_user:
        try:
            CreditService.deduct_credits(db, current_user.id, credits_needed, "ENHANCE_RESUME", description="Enhance Resume")
        except InsufficientCreditsError:
            pass
```

Apply same pattern to `enhance_field` with `ENHANCE_FIELD` cost.

- [ ] **Step 5: Add credit gate to jobs.py**

In `backend/app/routes/jobs.py`, add imports and credit gate in `find_matching_jobs` with `JOB_MATCHES` cost:

```python
    settings = get_settings()
    if current_user:
        credits_needed = settings.credits_per_feature["JOB_MATCHES"]
        balance = CreditService.check_balance(db, current_user.id)
        if balance < credits_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "insufficient_credits",
                    "required": credits_needed,
                    "available": balance,
                    "feature": "Job Matches"
                }
            )
```

- [ ] **Step 6: Add auth + credit gate to tailor_resume.py**

In `backend/app/routes/tailor_resume.py`, first add auth (this route has NO auth currently):

```python
from app.routes.auth import require_user
from app.services.credit_service import CreditService, InsufficientCreditsError
from app.config import get_settings
from app.db.database import get_db
from app.db import models
from sqlalchemy.orm import Session
```

In the `get_recommendations` function, add auth dependency and credit gate:

```python
async def get_recommendations(
    request: TailorResumeRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    credits_needed = settings.credits_per_feature["TAILOR_TO_JD"]
    balance = CreditService.check_balance(db, current_user.id)
    if balance < credits_needed:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "insufficient_credits",
                "required": credits_needed,
                "available": balance,
                "feature": "Tailor to JD"
            }
        )
```

After successful processing:
```python
    try:
        CreditService.deduct_credits(db, current_user.id, credits_needed, "TAILOR_TO_JD", description="Tailor to JD")
    except InsufficientCreditsError:
        pass
```

- [ ] **Step 7: Add credit gate to resume_builder.py**

In `backend/app/routes/resume_builder.py`, add credit gate to `render_preview` and `render_pdf` with `RESUME_BUILDER` cost. These use `require_user` so no `if current_user` guard needed.

- [ ] **Step 8: Run all tests**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/ -v`
Expected: All tests PASS

- [ ] **Step 8: Commit**

```bash
git add backend/app/routes/analyze.py backend/app/routes/enhance.py backend/app/routes/jobs.py backend/app/routes/tailor_resume.py backend/app/routes/resume_builder.py backend/tests/test_credit_gate.py
git commit -m "feat(credits): add credit gates to all AI-powered routes"
```

---

## Task 9: Fix Yearly Credit Allocation in Frontend

**Files:**
- Modify: `frontend/src/config/pricing.js`

- [ ] **Step 1: Update CREDITS_ALLOCATION yearly values**

In `frontend/src/config/pricing.js`, replace lines 145-149 (the `yearly` object inside `CREDITS_ALLOCATION`):

Old:
```javascript
    yearly: { // monthly allocation for yearly billing (lower to maintain margin with yearly discount)
        Starter: 26,
        Pro: 65,
        Max: 200
    }
```

New:
```javascript
    yearly: { // yearly subscribers get MORE credits as loyalty reward
        Starter: 50,
        Pro: 115,
        Max: 350
    }
```

- [ ] **Step 2: Verify the file is valid JS**

Run: `cd /Users/suhaylahmed/Desktop/resumex && node -e "const p = require('./frontend/src/config/pricing.js'); console.log('FAIL: CommonJS');" 2>/dev/null || node --input-type=module -e "import { CREDITS_ALLOCATION } from './frontend/src/config/pricing.js'; console.log(CREDITS_ALLOCATION.yearly);" 2>/dev/null || echo "ESM module - verify in browser"`
Note: Since this is ESM, it may not run in Node directly. Visual verification in browser is sufficient.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/config/pricing.js
git commit -m "fix(pricing): increase yearly credits to reward loyalty (50/115/350)"
```

---

## Task 10: Add Credits Slice to Zustand Store

**Files:**
- Modify: `frontend/src/store/useAppStore.js`

- [ ] **Step 1: Add credits slice to the Zustand store**

In `frontend/src/store/useAppStore.js`, add a credits slice after the existing slices (before the `clearAllData` function, which is around line 389). Add:

```javascript
        // ─── Credits Slice ─────────────────────────────
        credits: {
            balance: 0,
            isAnimating: false,
            pendingDeduction: null, // { amount, feature }
        },

        setCredits: (balance) => set((state) => ({
            credits: { ...state.credits, balance }
        })),

        startCreditDeduction: (amount, feature) => set((state) => ({
            credits: {
                ...state.credits,
                isAnimating: true,
                pendingDeduction: { amount, feature },
            }
        })),

        completeCreditDeduction: () => set((state) => ({
            credits: {
                ...state.credits,
                balance: state.credits.balance - (state.credits.pendingDeduction?.amount || 0),
                isAnimating: false,
                pendingDeduction: null,
            }
        })),
```

Also update the `clearAllData` function to reset credits:

Find the `clearAllData` function and add credits reset:
```javascript
            credits: { balance: 0, isAnimating: false, pendingDeduction: null },
```

- [ ] **Step 2: Verify store loads**

The store is ESM — verify in browser or by running the dev server.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/store/useAppStore.js
git commit -m "feat(credits): add credits slice to Zustand store"
```

---

## Task 11: Build CreditBadge Component

**Files:**
- Create: `frontend/src/components/CreditBadge.jsx`

- [ ] **Step 1: Create the CreditBadge component with slot-machine animation**

Create `frontend/src/components/CreditBadge.jsx`:

```jsx
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useAppStore } from '../store/useAppStore';

/**
 * Minimalist credit badge with slot-machine digit-roll animation.
 * Sits in the Navbar next to the user avatar.
 */
const CreditBadge = () => {
    const balance = useAppStore((s) => s.credits.balance);
    const isAnimating = useAppStore((s) => s.credits.isAnimating);
    const pendingDeduction = useAppStore((s) => s.credits.pendingDeduction);
    const completeCreditDeduction = useAppStore((s) => s.completeCreditDeduction);

    const [displayValue, setDisplayValue] = useState(balance);
    const [isDeducting, setIsDeducting] = useState(false);
    const [floatText, setFloatText] = useState(null);
    const animFrameRef = useRef(null);

    // Sync display when balance changes without animation
    useEffect(() => {
        if (!isAnimating) {
            setDisplayValue(balance);
        }
    }, [balance, isAnimating]);

    // Slot-machine animation
    useEffect(() => {
        if (!isAnimating || !pendingDeduction) return;

        const { amount, feature } = pendingDeduction;
        const startVal = displayValue;
        const endVal = startVal - amount;
        const duration = 800;
        const startTime = Date.now();

        setIsDeducting(true);
        setFloatText(`-${amount}`);

        const step = () => {
            const elapsed = Date.now() - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
            const current = Math.round(startVal - amount * eased);
            setDisplayValue(current);

            if (progress < 1) {
                animFrameRef.current = requestAnimationFrame(step);
            } else {
                setDisplayValue(endVal);
                setTimeout(() => {
                    setIsDeducting(false);
                    setFloatText(null);
                    completeCreditDeduction();
                }, 300);
            }
        };

        animFrameRef.current = requestAnimationFrame(step);
        return () => {
            if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
        };
    }, [isAnimating, pendingDeduction]);

    const digits = String(Math.max(0, displayValue)).split('');

    return (
        <div
            className="relative flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] transition-all duration-300 border"
            style={{
                background: isDeducting ? '#fff8eb' : '#f7f8fa',
                borderColor: isDeducting ? '#f0d68a' : '#e8ecf1',
            }}
        >
            {/* Coin icon */}
            <div
                className="w-[18px] h-[18px] rounded-full flex items-center justify-center text-[10px] text-white font-extrabold"
                style={{
                    background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                    boxShadow: '0 1px 3px rgba(245,158,11,0.3)',
                }}
            >
                ✦
            </div>

            {/* Digit slots */}
            <div className="flex items-center" style={{ fontVariantNumeric: 'tabular-nums' }}>
                {digits.map((d, i) => (
                    <div key={i} className="w-[9px] h-[20px] overflow-hidden relative">
                        <div
                            className="flex flex-col absolute top-0 left-0 w-full"
                            style={{
                                transform: `translateY(-${parseInt(d) * 20}px)`,
                                transition: isDeducting
                                    ? `transform 0.5s cubic-bezier(0.3, 0.9, 0.3, 1) ${i * 80}ms`
                                    : 'none',
                            }}
                        >
                            {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
                                <span
                                    key={n}
                                    className="h-[20px] leading-[20px] block text-center font-semibold text-sm"
                                    style={{ color: '#1a1a2e' }}
                                >
                                    {n}
                                </span>
                            ))}
                        </div>
                    </div>
                ))}
            </div>

            {/* Label */}
            <span className="text-[11px] font-medium ml-0.5" style={{ color: '#94a3b8' }}>
                cr
            </span>

            {/* Low balance warning */}
            {displayValue <= 5 && displayValue > 0 && (
                <span className="absolute -bottom-4 left-1/2 -translate-x-1/2 text-[9px] font-semibold text-red-400 whitespace-nowrap">
                    low balance
                </span>
            )}

            {/* Floating deduction text */}
            {floatText && (
                <span
                    className="absolute -top-2 -right-8 text-xs font-bold text-red-500 pointer-events-none"
                    style={{
                        animation: 'creditFloatUp 1s ease-out forwards',
                    }}
                >
                    {floatText}
                </span>
            )}

            {/* Keyframe animation (injected once) */}
            <style>{`
                @keyframes creditFloatUp {
                    0% { opacity: 1; transform: translateY(0); }
                    60% { opacity: 0.9; transform: translateY(-20px); }
                    100% { opacity: 0; transform: translateY(-32px); }
                }
            `}</style>
        </div>
    );
};

export default CreditBadge;
```

- [ ] **Step 2: Verify the component file is valid JSX**

Run: `cd /Users/suhaylahmed/Desktop/resumex/frontend && node -e "try { require('@babel/parser').parse(require('fs').readFileSync('src/components/CreditBadge.jsx','utf8'), {sourceType:'module',plugins:['jsx']}); console.log('Valid JSX'); } catch(e) { console.error('Invalid:', e.message); }"` 
If babel parser isn't available, just check file exists and has no obvious syntax issues.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/CreditBadge.jsx
git commit -m "feat(credits): add CreditBadge component with slot-machine animation"
```

---

## Task 12: Add CreditBadge to Navbar

**Files:**
- Modify: `frontend/src/components/Navbar.jsx`

- [ ] **Step 1: Import CreditBadge and add to Navbar**

At the top of `frontend/src/components/Navbar.jsx`, add import:

```javascript
import CreditBadge from './CreditBadge';
```

In the **User Profile & Sign Out** section (line 158), add `CreditBadge` before the avatar. Replace the section:

```jsx
                    {/* User Profile & Sign Out */}
                    <div className="flex items-center gap-2">
                        <CreditBadge />
                        <div className="flex items-center">
```

This places the credit chip to the left of the user avatar.

- [ ] **Step 2: Verify visually** (requires dev server)

The CreditBadge should appear as a clean chip with coin icon + digit display + "cr" label.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/Navbar.jsx
git commit -m "feat(credits): add credit badge to navbar"
```

---

## Task 13: Create InsufficientCreditsModal

**Files:**
- Create: `frontend/src/components/InsufficientCreditsModal.jsx`

- [ ] **Step 1: Create the modal component**

Create `frontend/src/components/InsufficientCreditsModal.jsx`:

```jsx
import React from 'react';

/**
 * Modal shown when a feature returns 402 insufficient_credits.
 * Displays required vs available credits and links to pricing page.
 */
const InsufficientCreditsModal = ({ isOpen, onClose, required, available, feature }) => {
    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-[100] flex items-center justify-center">
            {/* Backdrop */}
            <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />

            {/* Modal */}
            <div className="relative bg-white rounded-2xl p-8 max-w-md w-full mx-4 shadow-xl border border-[#e8ecf1]">
                <div className="text-center">
                    {/* Icon */}
                    <div className="w-14 h-14 mx-auto mb-4 rounded-full bg-red-50 flex items-center justify-center">
                        <span className="text-2xl">⚡</span>
                    </div>

                    <h3 className="text-xl font-bold text-[#1a1a2e] mb-2">Not enough credits</h3>

                    <p className="text-[#64748b] text-sm mb-6">
                        <strong>{feature}</strong> requires <strong>{required} credits</strong>, but you only have <strong>{available}</strong>.
                    </p>

                    {/* Credit comparison */}
                    <div className="flex items-center justify-center gap-6 mb-8">
                        <div className="text-center">
                            <div className="text-2xl font-bold text-red-500">{available}</div>
                            <div className="text-xs text-[#94a3b8] font-medium">Available</div>
                        </div>
                        <div className="text-[#e8ecf1] text-2xl">→</div>
                        <div className="text-center">
                            <div className="text-2xl font-bold text-[#4a93db]">{required}</div>
                            <div className="text-xs text-[#94a3b8] font-medium">Required</div>
                        </div>
                    </div>

                    {/* Actions */}
                    <div className="flex gap-3">
                        <button
                            onClick={onClose}
                            className="flex-1 py-2.5 rounded-xl text-sm font-medium border border-[#e8ecf1] text-[#64748b] hover:bg-[#f7f8fa] transition-colors"
                        >
                            Dismiss
                        </button>
                        <button
                            onClick={() => { window.location.href = '/#pricing-section'; }}
                            className="flex-1 py-2.5 rounded-xl text-sm font-semibold text-white transition-colors"
                            style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}
                        >
                            Buy Credits
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default InsufficientCreditsModal;
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/InsufficientCreditsModal.jsx
git commit -m "feat(credits): add InsufficientCreditsModal component"
```

---

## Task 14: Add 402 Handling to API Client

**Files:**
- Modify: `frontend/src/api/client.js`

- [ ] **Step 1: Add 402 response interceptor**

In `frontend/src/api/client.js`, find the response interceptor (around line 122). In the error handler section, add handling for 402 before the existing retry logic:

```javascript
    // Handle insufficient credits
    if (error.response?.status === 402 && error.response?.data?.error === 'insufficient_credits') {
        const detail = error.response.data;
        // Dispatch a custom event that components can listen to
        window.dispatchEvent(new CustomEvent('insufficient-credits', {
            detail: {
                required: detail.required,
                available: detail.available,
                feature: detail.feature,
            }
        }));
        return Promise.reject(error);
    }
```

- [ ] **Step 2: Add global listener in App.jsx**

In `frontend/src/App.jsx`, add the insufficient credits modal. Import the modal and add state:

```jsx
import InsufficientCreditsModal from './components/InsufficientCreditsModal';
import { useState, useEffect } from 'react';
```

Inside the App component, add:

```jsx
    const [creditModal, setCreditModal] = useState({ isOpen: false, required: 0, available: 0, feature: '' });

    useEffect(() => {
        const handler = (e) => {
            setCreditModal({
                isOpen: true,
                required: e.detail.required,
                available: e.detail.available,
                feature: e.detail.feature,
            });
        };
        window.addEventListener('insufficient-credits', handler);
        return () => window.removeEventListener('insufficient-credits', handler);
    }, []);
```

Add the modal to the JSX tree (before the closing fragment or router):

```jsx
    <InsufficientCreditsModal
        isOpen={creditModal.isOpen}
        onClose={() => setCreditModal(prev => ({ ...prev, isOpen: false }))}
        required={creditModal.required}
        available={creditModal.available}
        feature={creditModal.feature}
    />
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/api/client.js frontend/src/App.jsx
git commit -m "feat(credits): handle 402 insufficient_credits in API client"
```

---

## Task 15: Fetch Credits on Login and Page Load

**Files:**
- Modify: `frontend/src/pages/LoginPage.jsx`
- Modify: `frontend/src/components/Navbar.jsx`

- [ ] **Step 1: Store credits on login**

In `frontend/src/pages/LoginPage.jsx`, find where the auth response is processed (where `localStorage.setItem('authToken', ...)` is called). After setting the token, also store credits:

```javascript
// After successful login response:
if (response.data.credits !== undefined) {
    useAppStore.getState().setCredits(response.data.credits);
}
```

Add import at top:
```javascript
import { useAppStore } from '../store/useAppStore';
```

- [ ] **Step 2: Fetch credits on Navbar mount (for page refreshes)**

In `frontend/src/components/Navbar.jsx`, add a useEffect that fetches credits from `/auth/me` on mount:

```javascript
import { useEffect } from 'react';
import client from '../api/client';
```

Inside the Navbar component, add:

```javascript
    const setCredits = useAppStore((state) => state.setCredits);

    useEffect(() => {
        const fetchCredits = async () => {
            try {
                const token = localStorage.getItem('authToken');
                if (!token) return;
                const res = await client.get('/auth/me');
                if (res.data.credits !== undefined) {
                    setCredits(res.data.credits);
                }
            } catch (err) {
                // Silently fail — user may not be authenticated
            }
        };
        fetchCredits();
    }, [setCredits]);
```

- [ ] **Step 3: Trigger credit animation on feature use**

In each page that uses AI features (e.g., `ResumeRatingPage.jsx`, `EnhanceResumePage.jsx`), after a successful API call, trigger the animation:

```javascript
const startCreditDeduction = useAppStore((s) => s.startCreditDeduction);

// After successful API response:
startCreditDeduction(4, 'AI Review'); // amount and feature name
```

This triggers the slot-machine animation in the Navbar's CreditBadge.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/LoginPage.jsx frontend/src/components/Navbar.jsx
git commit -m "feat(credits): fetch and display credits on login and page load"
```

---

## Task 16: Integration Testing and Final Verification

**Files:** (no new files)

- [ ] **Step 1: Run all backend tests**

Run: `cd /Users/suhaylahmed/Desktop/resumex && PYTHONPATH=backend pytest backend/tests/ -v`
Expected: All tests PASS

- [ ] **Step 2: Verify frontend builds**

Run: `cd /Users/suhaylahmed/Desktop/resumex/frontend && npm run build`
Expected: Build succeeds with no errors

- [ ] **Step 3: Verify migration is valid**

Run: `cd /Users/suhaylahmed/Desktop/resumex && python -c "from backend.app.db.models import CreditTransaction, TransactionType, User; print('Models OK')" && python -c "from backend.app.services.credit_service import CreditService, InsufficientCreditsError; print('Service OK')" && python -c "from backend.app.routes.webhooks import router; print('Webhooks OK')"`
Expected: All print `OK`

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat(credits): complete credit system implementation

- credit_transactions table with full audit trail
- CreditService for atomic balance + transaction management
- Stripe/Razorpay webhook endpoints for payment verification
- Credit gates on all AI-powered routes (soft block behavior)
- Minimalist navbar CreditBadge with slot-machine animation
- InsufficientCreditsModal for 402 handling
- Fixed yearly pricing: 50/115/350 credits (loyalty reward)
- Updated /auth/me to return credits and subscription_tier"
```

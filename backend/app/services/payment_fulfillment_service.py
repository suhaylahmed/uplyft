from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.db.models import CreditTransaction, TransactionType, User
from app.payment_catalog import PLAN_DURATIONS, PurchaseQuote
from app.services.credit_service import CreditService
from app.services.entitlement_service import EntitlementService


class PaymentFulfillmentService:
    @staticmethod
    def fulfill_purchase(
        db: Session,
        *,
        user_id: str,
        quote: PurchaseQuote,
        reference_id: str,
    ) -> tuple[CreditTransaction, User, bool]:
        existing_txn = CreditService.get_transaction_by_reference(db, reference_id)
        if existing_txn:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user = EntitlementService.refresh_user_state(db, user)
            return existing_txn, user, False

        user = db.query(User).filter(User.id == user_id).with_for_update().first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        existing_txn = CreditService.get_transaction_by_reference(db, reference_id)
        if existing_txn:
            user = EntitlementService.refresh_user_state(db, user)
            return existing_txn, user, False

        now = EntitlementService.utcnow()
        user.ai_credits += quote.credits_amount

        if quote.item_type == "plan":
            base_time = user.plan_expires_at if EntitlementService.has_active_plan(user, now) else now
            if not base_time or base_time < now:
                base_time = now
            user.plan_expires_at = base_time + PLAN_DURATIONS[quote.billing_cycle]
            user.subscription_tier = quote.plan_name
            user.billing_cycle = quote.billing_cycle
            transaction_type = TransactionType.SUBSCRIPTION_GRANT
        else:
            user.pack_credits_balance = (user.pack_credits_balance or 0) + quote.credits_amount
            if not EntitlementService.has_active_plan(user, now):
                user.subscription_tier = "free"
            transaction_type = TransactionType.PURCHASE

        user.free_status_started_at = None

        txn = CreditTransaction(
            id=str(uuid.uuid4()),
            user_id=user.id,
            amount=quote.credits_amount,
            balance_after=user.ai_credits,
            transaction_type=transaction_type,
            description=quote.description,
            reference_id=reference_id,
        )
        db.add(txn)
        db.commit()
        db.refresh(txn)
        db.refresh(user)
        return txn, user, True

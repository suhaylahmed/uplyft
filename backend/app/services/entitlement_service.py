from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.payment_catalog import FREE_CREDIT_ALLOCATION


class EntitlementService:
    @staticmethod
    def utcnow() -> datetime:
        return datetime.utcnow()

    @staticmethod
    def has_active_plan(user, now: datetime | None = None) -> bool:
        reference_time = now or EntitlementService.utcnow()
        return bool(user.plan_expires_at and user.plan_expires_at > reference_time)

    @staticmethod
    def has_paid_access(user, now: datetime | None = None) -> bool:
        return EntitlementService.has_active_plan(user, now) or (user.pack_credits_balance or 0) > 0

    @staticmethod
    def apply_balance_side_effects(user, now: datetime | None = None) -> bool:
        reference_time = now or EntitlementService.utcnow()
        changed = False
        has_active_plan = EntitlementService.has_active_plan(user, reference_time)
        has_paid_access = has_active_plan or (user.pack_credits_balance or 0) > 0

        if not has_active_plan and user.subscription_tier != "free":
            user.subscription_tier = "free"
            changed = True

        if has_paid_access:
            if user.free_status_started_at is not None:
                user.free_status_started_at = None
                changed = True
            return changed

        if user.free_status_started_at is None:
            user.free_status_started_at = reference_time
            changed = True

        return changed

    @staticmethod
    def refresh_user_state(
        db: Session,
        user,
        *,
        now: datetime | None = None,
        commit: bool = True,
    ):
        reference_time = now or EntitlementService.utcnow()
        changed = EntitlementService.apply_balance_side_effects(user, reference_time)

        if changed and commit:
            db.add(user)
            db.commit()
            db.refresh(user)

        return user

    @staticmethod
    def build_user_state_payload(user, now: datetime | None = None) -> dict:
        reference_time = now or EntitlementService.utcnow()
        paid_access = EntitlementService.has_paid_access(user, reference_time)
        return {
            "email": user.email,
            "name": user.name,
            "picture": user.picture,
            "credits": user.ai_credits,
            "subscription_tier": user.subscription_tier,
            "paid_access": paid_access,
            "plan_expires_at": user.plan_expires_at.isoformat() if user.plan_expires_at else None,
            "pack_credits_balance": user.pack_credits_balance or 0,
        }

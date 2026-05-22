from datetime import datetime, timedelta
from unittest.mock import MagicMock

from sqlalchemy.orm import Session

from app.services.entitlement_service import EntitlementService


def _build_user(**overrides):
    user = MagicMock()
    user.email = "user@example.com"
    user.name = "Test User"
    user.picture = None
    user.ai_credits = 22
    user.subscription_tier = "free"
    user.plan_expires_at = None
    user.pack_credits_balance = 0
    user.free_status_started_at = None
    for key, value in overrides.items():
        setattr(user, key, value)
    return user


def test_legacy_user_initializes_timer_without_immediate_reset():
    db = MagicMock(spec=Session)
    now = datetime(2026, 4, 24, 8, 0, 0)
    user = _build_user(ai_credits=41, free_status_started_at=None)

    refreshed = EntitlementService.refresh_user_state(db, user, now=now)

    assert refreshed.ai_credits == 41
    assert refreshed.free_status_started_at == now
    db.commit.assert_called_once()


def test_free_user_resets_to_exactly_fifteen_credits_after_fourteen_days():
    db = MagicMock(spec=Session)
    anchor = datetime(2026, 4, 1, 8, 0, 0)
    now = anchor + timedelta(days=14, minutes=1)
    user = _build_user(ai_credits=3, free_status_started_at=anchor)

    refreshed = EntitlementService.refresh_user_state(db, user, now=now)

    assert refreshed.ai_credits == 15
    assert refreshed.free_status_started_at == now


def test_plan_expiry_does_not_start_free_timer_while_pack_credits_remain():
    db = MagicMock(spec=Session)
    now = datetime(2026, 4, 24, 8, 0, 0)
    user = _build_user(
        subscription_tier="starter",
        plan_expires_at=now - timedelta(minutes=1),
        pack_credits_balance=12,
        free_status_started_at=None,
    )

    refreshed = EntitlementService.refresh_user_state(db, user, now=now)

    assert refreshed.subscription_tier == "free"
    assert refreshed.free_status_started_at is None


def test_last_paid_access_loss_starts_free_timer():
    now = datetime(2026, 4, 24, 8, 0, 0)
    user = _build_user(
        subscription_tier="free",
        plan_expires_at=now - timedelta(days=1),
        pack_credits_balance=0,
        free_status_started_at=None,
    )

    changed = EntitlementService.apply_balance_side_effects(user, now=now)

    assert changed is True
    assert user.free_status_started_at == now

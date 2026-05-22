from unittest.mock import MagicMock, patch

from app.routes.webhooks import _resolve_razorpay_notes


def test_resolve_razorpay_notes_uses_payment_notes_when_complete():
    payment = {
        "order_id": "order_123",
        "notes": {
            "user_id": "user_123",
            "item_type": "plan",
            "plan_name": "pro",
        },
    }

    with patch("app.routes.webhooks._build_razorpay_client") as build_client:
        notes = _resolve_razorpay_notes(payment)

    assert notes["user_id"] == "user_123"
    assert notes["item_type"] == "plan"
    build_client.assert_not_called()


def test_resolve_razorpay_notes_merges_order_notes_when_payment_notes_incomplete():
    payment = {
        "order_id": "order_456",
        "notes": {
            "user_email": "user@example.com",
            "plan_name": "max",
        },
    }
    client = MagicMock()
    client.order.fetch.return_value = {
        "notes": {
            "user_id": "user_456",
            "item_type": "plan",
            "billing_cycle": "monthly",
            "plan_name": "starter",
        }
    }

    with patch("app.routes.webhooks._build_razorpay_client", return_value=client):
        notes = _resolve_razorpay_notes(payment)

    assert notes["user_id"] == "user_456"
    assert notes["item_type"] == "plan"
    assert notes["billing_cycle"] == "monthly"
    assert notes["user_email"] == "user@example.com"
    assert notes["plan_name"] == "max"

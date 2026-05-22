"""
Payment webhook endpoints for Razorpay.
Verifies signatures and fulfills purchases idempotently.
"""

import hashlib
import hmac
import json
import logging
from typing import Optional

import razorpay
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.database import get_db
from app.db.models import User
from app.payment_catalog import get_purchase_quote
from app.services.payment_fulfillment_service import PaymentFulfillmentService

logger = logging.getLogger(__name__)
router = APIRouter()


def _lookup_user(
    db: Session,
    *,
    user_id: Optional[str],
    user_email: Optional[str],
) -> Optional[User]:
    if user_id:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            return user
    if user_email:
        return db.query(User).filter(User.email == user_email).first()
    return None


def _resolve_quote(
    *,
    item_type: Optional[str],
    currency: Optional[str],
    plan_name: Optional[str],
    billing_cycle: Optional[str],
    pack_id: Optional[str],
):
    return get_purchase_quote(
        item_type=item_type or "",
        currency=(currency or "").upper(),
        plan_name=plan_name or None,
        billing_cycle=billing_cycle or None,
        pack_id=pack_id or None,
    )


def _build_razorpay_client():
    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        return None
    return razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))


def _resolve_razorpay_notes(payment: dict) -> dict:
    notes = payment.get("notes", {}) or {}
    if notes.get("user_id") and notes.get("item_type"):
        return notes

    order_id = payment.get("order_id")
    client = _build_razorpay_client()
    if not client or not order_id:
        return notes

    try:
        order = client.order.fetch(order_id)
    except Exception:
        logger.warning("Unable to fetch Razorpay order %s for webhook enrichment", order_id)
        return notes

    order_notes = order.get("notes", {}) or {}
    return {**order_notes, **notes}


@router.post("/razorpay")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    payload = await request.body()
    signature = request.headers.get("x-razorpay-signature", "")

    if settings.razorpay_webhook_secret:
        expected_sig = hmac.new(
            settings.razorpay_webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected_sig, signature):
            logger.warning("Razorpay webhook signature verification failed")
            raise HTTPException(status_code=400, detail="Invalid signature")

    try:
        body = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc

    if body.get("event") != "payment.captured":
        return {"status": "ignored", "reason": "unsupported event"}

    payment = body.get("payload", {}).get("payment", {}).get("entity", {}) or {}
    notes = _resolve_razorpay_notes(payment)
    user = _lookup_user(
        db,
        user_id=notes.get("user_id"),
        user_email=notes.get("user_email"),
    )
    if not user:
        logger.warning(
            "Razorpay webhook: user not found for user_id=%s email=%s",
            notes.get("user_id"),
            notes.get("user_email"),
        )
        return {"status": "ignored", "reason": "user not found"}

    try:
        quote = _resolve_quote(
            item_type=notes.get("item_type"),
            currency=payment.get("currency"),
            plan_name=notes.get("plan_name"),
            billing_cycle=notes.get("billing_cycle"),
            pack_id=notes.get("pack_id"),
        )
        _, _, created = PaymentFulfillmentService.fulfill_purchase(
            db,
            user_id=user.id,
            quote=quote,
            reference_id=payment.get("id", ""),
        )
    except ValueError as exc:
        logger.warning("Razorpay webhook ignored invalid notes: %s", exc)
        return {"status": "ignored", "reason": "invalid metadata"}
    except Exception as exc:
        logger.error("Razorpay webhook fulfillment error: %s", exc)
        db.rollback()
        raise HTTPException(status_code=500, detail="Payment fulfillment failed") from exc

    return {"status": "ok", "fulfilled": created}

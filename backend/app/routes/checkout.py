import logging
import re
import time
from typing import Optional

import razorpay
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from razorpay.errors import SignatureVerificationError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import models
from app.db.database import get_db
from app.payment_catalog import PurchaseQuote, get_purchase_quote
from app.routes.auth import require_user
from app.services.entitlement_service import EntitlementService
from app.services.payment_fulfillment_service import PaymentFulfillmentService

logger = logging.getLogger(__name__)

router = APIRouter()


class CheckoutRequest(BaseModel):
    item_type: str
    currency: str
    plan_name: Optional[str] = None
    billing_cycle: Optional[str] = None
    pack_id: Optional[str] = None


class CheckoutResponse(BaseModel):
    provider: str
    checkout_url: Optional[str] = None
    order_id: Optional[str] = None
    key_id: Optional[str] = None
    amount_in_cents_or_paise: int
    currency: str
    item_type: str
    plan_name: Optional[str] = None
    billing_cycle: str
    pack_id: Optional[str] = None
    credits_amount: int
    description: str


class RazorpayVerificationRequest(BaseModel):
    razorpay_payment_id: str
    razorpay_order_id: str
    razorpay_signature: str


class RazorpayVerificationResponse(BaseModel):
    ok: bool = True
    verified: bool = True
    credited: bool
    already_processed: bool = False
    payment_status: str
    credits_added: int
    balance: int
    paid_access: bool
    subscription_tier: str
    message: str


def _resolve_quote_from_metadata(
    *,
    item_type: Optional[str],
    currency: Optional[str],
    plan_name: Optional[str],
    billing_cycle: Optional[str],
    pack_id: Optional[str],
) -> PurchaseQuote:
    try:
        return get_purchase_quote(
            item_type=item_type or "",
            currency=(currency or "").upper(),
            plan_name=plan_name or None,
            billing_cycle=billing_cycle or None,
            pack_id=pack_id or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _build_receipt(user_id: str, quote: PurchaseQuote) -> str:
    raw_receipt = (
        f"{user_id[:8]}_{quote.plan_name or quote.pack_id or 'credits'}_"
        f"{quote.billing_cycle}_{int(time.time())}"
    )
    return re.sub(r"[^A-Za-z0-9_]", "", raw_receipt)[:40]


def _build_purchase_metadata(quote: PurchaseQuote, current_user: models.User) -> dict:
    return {
        "item_type": quote.item_type,
        "plan_name": quote.plan_name or "",
        "billing_cycle": quote.billing_cycle,
        "pack_id": quote.pack_id or "",
        "credits_amount": str(quote.credits_amount),
        "item_description": quote.description,
        "user_email": current_user.email,
        "user_id": current_user.id,
    }


def _resolve_purchase_quote(checkout_request: CheckoutRequest) -> PurchaseQuote:
    try:
        return get_purchase_quote(
            item_type=checkout_request.item_type,
            currency=checkout_request.currency,
            plan_name=checkout_request.plan_name,
            billing_cycle=checkout_request.billing_cycle,
            pack_id=checkout_request.pack_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _build_checkout_response(quote: PurchaseQuote, **kwargs) -> CheckoutResponse:
    return CheckoutResponse(
        provider=quote.provider,
        amount_in_cents_or_paise=quote.amount_minor,
        currency=quote.currency,
        item_type=quote.item_type,
        plan_name=quote.plan_name,
        billing_cycle=quote.billing_cycle,
        pack_id=quote.pack_id,
        credits_amount=quote.credits_amount,
        description=quote.description,
        **kwargs,
    )


def _build_verification_response(
    *,
    credited: bool,
    already_processed: bool,
    payment_status: str,
    credits_added: int,
    user: models.User,
    message: str,
) -> RazorpayVerificationResponse:
    refreshed_user = user
    return RazorpayVerificationResponse(
        credited=credited,
        already_processed=already_processed,
        payment_status=payment_status,
        credits_added=credits_added,
        balance=refreshed_user.ai_credits,
        paid_access=EntitlementService.has_paid_access(refreshed_user),
        subscription_tier=refreshed_user.subscription_tier,
        message=message,
    )


@router.post("/create-session", response_model=CheckoutResponse)
async def create_checkout_session(
    checkout_request: CheckoutRequest,
    current_user: models.User = Depends(require_user),
):
    settings = get_settings()
    if settings.free_access:
        raise HTTPException(status_code=409, detail="Uplyft is free. Checkout is unavailable.")
    quote = _resolve_purchase_quote(checkout_request)
    metadata = _build_purchase_metadata(quote, current_user)

    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay is not configured on this server.",
        )

    try:
        client = razorpay.Client(
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret)
        )
        order = client.order.create(
            data={
                "amount": quote.amount_minor,
                "currency": quote.currency,
                "receipt": _build_receipt(current_user.id, quote),
                "notes": metadata,
            }
        )
    except Exception as exc:
        logger.exception("Failed to create Razorpay order")
        raise HTTPException(
            status_code=500,
            detail=f"Payment initialization failed: {exc}",
        ) from exc

    return _build_checkout_response(
        quote,
        order_id=order["id"],
        key_id=settings.razorpay_key_id,
    )


@router.post(
    "/verify-razorpay-payment",
    response_model=RazorpayVerificationResponse,
)
async def verify_razorpay_payment(
    verification_request: RazorpayVerificationRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay is not configured on this server.",
        )

    client = razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))

    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": verification_request.razorpay_order_id,
                "razorpay_payment_id": verification_request.razorpay_payment_id,
                "razorpay_signature": verification_request.razorpay_signature,
            }
        )
    except SignatureVerificationError as exc:
        logger.warning(
            "Razorpay signature verification failed for payment %s",
            verification_request.razorpay_payment_id,
        )
        raise HTTPException(status_code=400, detail="Invalid Razorpay signature.") from exc
    except Exception as exc:
        logger.exception("Unexpected Razorpay verification error")
        raise HTTPException(
            status_code=502,
            detail="Unable to verify payment with Razorpay.",
        ) from exc

    try:
        payment = client.payment.fetch(verification_request.razorpay_payment_id)
        order = client.order.fetch(verification_request.razorpay_order_id)
    except Exception as exc:
        logger.exception("Failed to fetch Razorpay payment/order details")
        raise HTTPException(
            status_code=502,
            detail="Unable to fetch payment details from Razorpay.",
        ) from exc

    if str(payment.get("order_id", "")) != verification_request.razorpay_order_id:
        raise HTTPException(status_code=400, detail="Payment does not match the order.")

    notes = {
        **(order.get("notes") or {}),
        **(payment.get("notes") or {}),
    }
    expected_user_id = (notes.get("user_id") or "").strip()
    if not expected_user_id:
        raise HTTPException(status_code=400, detail="This order is missing the linked user information.")

    if expected_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="This payment was created for a different account.")

    quote = _resolve_quote_from_metadata(
        item_type=notes.get("item_type"),
        currency=order.get("currency") or payment.get("currency"),
        plan_name=notes.get("plan_name") or None,
        billing_cycle=notes.get("billing_cycle") or None,
        pack_id=notes.get("pack_id") or None,
    )

    payment_status = str(payment.get("status", "unknown")).lower()
    if payment_status != "captured":
        return _build_verification_response(
            credited=False,
            already_processed=False,
            payment_status=payment_status or "authorized",
            credits_added=0,
            user=current_user,
            message=(
                "Payment verified. Credits will be added after Razorpay marks "
                "the payment as captured."
            ),
        )

    try:
        _, fulfilled_user, created = PaymentFulfillmentService.fulfill_purchase(
            db,
            user_id=current_user.id,
            quote=quote,
            reference_id=verification_request.razorpay_payment_id,
        )
    except Exception as exc:
        logger.exception("Failed to fulfill Razorpay purchase")
        raise HTTPException(status_code=500, detail="Payment verification succeeded but fulfillment failed.") from exc

    return _build_verification_response(
        credited=created,
        already_processed=not created,
        payment_status=payment_status,
        credits_added=quote.credits_amount if created else 0,
        user=fulfilled_user,
        message=(
            "Payment verified and credits added successfully."
            if created
            else "Payment already processed for this account."
        ),
    )

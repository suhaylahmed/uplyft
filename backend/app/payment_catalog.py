from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional


SUPPORTED_BILLING_CYCLES = ("weekly", "monthly")
SUPPORTED_ITEM_TYPES = ("plan", "credits")
SUPPORTED_PLAN_NAMES = ("starter", "pro", "max")
SUPPORTED_PACK_IDS = ("pack_20", "pack_60", "pack_120", "pack_250")
DEFAULT_PAYMENT_PROVIDER = "razorpay"

FREE_CREDIT_ALLOCATION = 10

PLAN_DURATIONS = {
    "weekly": timedelta(days=7),
    "monthly": timedelta(days=30),
}

PRICING_CATALOG = {
    "INR": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "59", "pro": "139", "max": "339"},
            "monthly": {"starter": "149", "pro": "369", "max": "899"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "65"},
            "pack_60": {"credits": 60, "price": "179"},
            "pack_120": {"credits": 120, "price": "349"},
            "pack_250": {"credits": 250, "price": "719"},
        },
    },
    "USD": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "2.99", "pro": "6.99", "max": "15.99"},
            "monthly": {"starter": "6.99", "pro": "16.99", "max": "38.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "3.49"},
            "pack_60": {"credits": 60, "price": "9.99"},
            "pack_120": {"credits": 120, "price": "18.99"},
            "pack_250": {"credits": 250, "price": "35.99"},
        },
    },
    "GBP": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "2.29", "pro": "5.49", "max": "13.49"},
            "monthly": {"starter": "5.49", "pro": "13.29", "max": "31.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "2.79"},
            "pack_60": {"credits": 60, "price": "7.99"},
            "pack_120": {"credits": 120, "price": "14.99"},
            "pack_250": {"credits": 250, "price": "28.99"},
        },
    },
    "EUR": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "2.69", "pro": "6.49", "max": "15.99"},
            "monthly": {"starter": "6.49", "pro": "14.99", "max": "35.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "3.29"},
            "pack_60": {"credits": 60, "price": "9.29"},
            "pack_120": {"credits": 120, "price": "17.49"},
            "pack_250": {"credits": 250, "price": "33.99"},
        },
    },
    "AUD": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "3.79", "pro": "8.99", "max": "22.99"},
            "monthly": {"starter": "8.99", "pro": "21.99", "max": "52.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "4.49"},
            "pack_60": {"credits": 60, "price": "12.99"},
            "pack_120": {"credits": 120, "price": "24.49"},
            "pack_250": {"credits": 250, "price": "45.99"},
        },
    },
    "CAD": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "3.79", "pro": "8.99", "max": "21.99"},
            "monthly": {"starter": "8.99", "pro": "21.99", "max": "52.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "4.79"},
            "pack_60": {"credits": 60, "price": "13.49"},
            "pack_120": {"credits": 120, "price": "24.99"},
            "pack_250": {"credits": 250, "price": "49.99"},
        },
    },
    "SGD": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "3.29", "pro": "7.99", "max": "19.99"},
            "monthly": {"starter": "7.99", "pro": "19.99", "max": "46.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "3.99"},
            "pack_60": {"credits": 60, "price": "11.49"},
            "pack_120": {"credits": 120, "price": "21.49"},
            "pack_250": {"credits": 250, "price": "41.99"},
        },
    },
    "AED": {
        "provider": DEFAULT_PAYMENT_PROVIDER,
        "plans": {
            "weekly": {"starter": "8.99", "pro": "21.99", "max": "54.99"},
            "monthly": {"starter": "21.99", "pro": "54.99", "max": "129.99"},
        },
        "packs": {
            "pack_20": {"credits": 20, "price": "10.99"},
            "pack_60": {"credits": 60, "price": "30.99"},
            "pack_120": {"credits": 120, "price": "58.99"},
            "pack_250": {"credits": 250, "price": "114.99"},
        },
    },
}

PLAN_CREDITS = {
    "weekly": {"starter": 20, "pro": 50, "max": 130},
    "monthly": {"starter": 55, "pro": 140, "max": 350},
}

PLAN_LABELS = {
    "starter": "Starter",
    "pro": "Pro",
    "max": "Max",
}

PACK_LABELS = {
    "pack_20": "20 credits",
    "pack_60": "60 credits",
    "pack_120": "120 credits",
    "pack_250": "250 credits",
}


@dataclass(frozen=True)
class PurchaseQuote:
    item_type: str
    currency: str
    provider: str
    amount_minor: int
    credits_amount: int
    description: str
    billing_cycle: str
    plan_name: Optional[str] = None
    pack_id: Optional[str] = None


def _to_minor_units(amount: str, currency: str) -> int:
    quantized = Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if currency in {"JPY"}:
        return int(quantized)
    return int((quantized * 100).to_integral_value(rounding=ROUND_HALF_UP))


def get_catalog_for_currency(currency: str) -> dict:
    normalized = currency.upper()
    catalog = PRICING_CATALOG.get(normalized)
    if not catalog:
        raise ValueError(f"Unsupported currency: {currency}")
    return catalog


def get_purchase_quote(
    *,
    item_type: str,
    currency: str,
    plan_name: Optional[str] = None,
    billing_cycle: Optional[str] = None,
    pack_id: Optional[str] = None,
) -> PurchaseQuote:
    normalized_item_type = (item_type or "").lower()
    if normalized_item_type not in SUPPORTED_ITEM_TYPES:
        raise ValueError("Unsupported item_type")

    catalog = get_catalog_for_currency(currency)
    provider = catalog["provider"]

    if normalized_item_type == "plan":
        normalized_plan = (plan_name or "").lower()
        normalized_cycle = (billing_cycle or "").lower()
        if normalized_cycle == "yearly":
            raise ValueError("Yearly plans are no longer supported.")
        if normalized_cycle not in SUPPORTED_BILLING_CYCLES:
            raise ValueError("Unsupported billing_cycle")
        if normalized_plan not in SUPPORTED_PLAN_NAMES:
            raise ValueError("Unsupported plan_name")

        amount = catalog["plans"][normalized_cycle][normalized_plan]
        credits = PLAN_CREDITS[normalized_cycle][normalized_plan]
        return PurchaseQuote(
            item_type="plan",
            currency=currency.upper(),
            provider=provider,
            amount_minor=_to_minor_units(amount, currency.upper()),
            credits_amount=credits,
            description=f"{PLAN_LABELS[normalized_plan]} {normalized_cycle.title()} Plan",
            billing_cycle=normalized_cycle,
            plan_name=normalized_plan,
        )

    normalized_pack_id = (pack_id or "").lower()
    if normalized_pack_id not in SUPPORTED_PACK_IDS:
        raise ValueError("Unsupported pack_id")

    pack = catalog["packs"][normalized_pack_id]
    return PurchaseQuote(
        item_type="credits",
        currency=currency.upper(),
        provider=provider,
        amount_minor=_to_minor_units(pack["price"], currency.upper()),
        credits_amount=pack["credits"],
        description=PACK_LABELS[normalized_pack_id],
        billing_cycle="one_time",
        pack_id=normalized_pack_id,
    )

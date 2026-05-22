import pytest

from app.payment_catalog import get_purchase_quote


def test_rejects_yearly_plan_requests():
    with pytest.raises(ValueError, match="Yearly plans are no longer supported."):
        get_purchase_quote(
            item_type="plan",
            currency="USD",
            plan_name="starter",
            billing_cycle="yearly",
        )


def test_credit_pack_quote_is_derived_from_catalog():
    quote = get_purchase_quote(
        item_type="credits",
        currency="INR",
        pack_id="pack_60",
    )

    assert quote.provider == "razorpay"
    assert quote.amount_minor == 16900
    assert quote.credits_amount == 60
    assert quote.description == "60 credits"


def test_all_supported_currencies_use_razorpay():
    for currency in ("INR", "USD", "GBP", "EUR", "AUD", "CAD", "SGD", "AED"):
        quote = get_purchase_quote(
            item_type="plan",
            currency=currency,
            plan_name="starter",
            billing_cycle="monthly",
        )

        assert quote.provider == "razorpay"

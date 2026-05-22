"""Tests for CreditService"""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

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
    user.pack_credits_balance = 0
    user.subscription_tier = "free"
    user.plan_expires_at = None
    user.free_status_started_at = None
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

    def test_consumes_pack_credits_first(self, mock_db, mock_user):
        mock_user.ai_credits = 25
        mock_user.pack_credits_balance = 12
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        txn = CreditService.deduct_credits(mock_db, "user-123", 10, "TAILOR_TO_JD")

        assert mock_user.ai_credits == 15
        assert mock_user.pack_credits_balance == 2
        assert txn.balance_after == 15

    def test_dropping_pack_balance_to_zero_keeps_paid_access_with_active_plan(self, mock_db, mock_user):
        mock_user.ai_credits = 12
        mock_user.pack_credits_balance = 4
        mock_user.subscription_tier = "starter"
        mock_user.plan_expires_at = datetime.utcnow() + timedelta(days=5)
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        CreditService.deduct_credits(mock_db, "user-123", 4, "TAILOR_TO_JD")

        assert mock_user.pack_credits_balance == 0
        assert mock_user.subscription_tier == "starter"
        assert mock_user.free_status_started_at is None


class TestAddCredits:
    def test_adds_and_logs_transaction(self, mock_db, mock_user):
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user
        txn = CreditService.add_credits(
            mock_db, "user-123", 120,
            TransactionType.PURCHASE,
            reference_id="pay_razorpay_120",
            description="120 credit pack"
        )
        assert mock_user.ai_credits == 167  # 47 + 120
        assert txn.amount == 120
        assert txn.balance_after == 167
        assert txn.transaction_type == TransactionType.PURCHASE
        assert txn.reference_id == "pay_razorpay_120"
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_adds_credits_once_for_new_reference(self, mock_db, mock_user):
        mock_db.query.return_value.filter.return_value.order_by.return_value.first.return_value = None
        mock_db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = mock_user

        txn, created = CreditService.add_credits_if_reference_absent(
            mock_db,
            "user-123",
            60,
            TransactionType.PURCHASE,
            reference_id="pay_razorpay_123",
            description="60 credit pack",
        )

        assert created is True
        assert txn.reference_id == "pay_razorpay_123"
        assert mock_user.ai_credits == 107

    def test_skips_duplicate_reference(self, mock_db):
        existing_txn = MagicMock(spec=CreditTransaction)
        existing_txn.reference_id = "pay_razorpay_123"
        mock_db.query.return_value.filter.return_value.order_by.return_value.first.return_value = existing_txn

        txn, created = CreditService.add_credits_if_reference_absent(
            mock_db,
            "user-123",
            60,
            TransactionType.PURCHASE,
            reference_id="pay_razorpay_123",
            description="60 credit pack",
        )

        assert created is False
        assert txn is existing_txn
        mock_db.add.assert_not_called()
        mock_db.commit.assert_not_called()


class TestReferenceLookup:
    def test_returns_transaction_by_reference(self, mock_db):
        existing_txn = MagicMock(spec=CreditTransaction)
        mock_db.query.return_value.filter.return_value.order_by.return_value.first.return_value = existing_txn

        txn = CreditService.get_transaction_by_reference(mock_db, "pay_123")

        assert txn is existing_txn

    def test_returns_none_without_reference(self, mock_db):
        txn = CreditService.get_transaction_by_reference(mock_db, None)

        assert txn is None
        mock_db.query.assert_not_called()


class TestGetTransactionHistory:
    def test_returns_recent_transactions(self, mock_db):
        mock_txns = [MagicMock(spec=CreditTransaction) for _ in range(3)]
        mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = mock_txns
        history = CreditService.get_transaction_history(mock_db, "user-123", limit=50)
        assert len(history) == 3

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
from app.services.entitlement_service import EntitlementService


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

        pack_credits_used = min(user.pack_credits_balance or 0, amount)
        user.pack_credits_balance = max((user.pack_credits_balance or 0) - pack_credits_used, 0)
        user.ai_credits -= amount
        new_balance = user.ai_credits
        EntitlementService.apply_balance_side_effects(user)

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
    def get_transaction_by_reference(
        db: Session,
        reference_id: Optional[str],
    ) -> Optional[CreditTransaction]:
        """Return the newest transaction for an external payment reference."""
        if not reference_id:
            return None

        return (
            db.query(CreditTransaction)
            .filter(CreditTransaction.reference_id == reference_id)
            .order_by(desc(CreditTransaction.created_at))
            .first()
        )

    @staticmethod
    def add_credits_if_reference_absent(
        db: Session,
        user_id: str,
        amount: int,
        transaction_type: TransactionType,
        reference_id: Optional[str] = None,
        description: Optional[str] = None,
    ) -> tuple[CreditTransaction, bool]:
        """
        Idempotently add credits for an external payment reference.

        Returns the transaction and whether a new credit grant was created.
        """
        existing_txn = CreditService.get_transaction_by_reference(db, reference_id)
        if existing_txn:
            return existing_txn, False

        txn = CreditService.add_credits(
            db,
            user_id,
            amount,
            transaction_type,
            reference_id=reference_id,
            description=description,
        )
        return txn, True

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

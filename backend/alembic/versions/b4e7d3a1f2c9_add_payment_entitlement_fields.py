"""add_payment_entitlement_fields

Revision ID: b4e7d3a1f2c9
Revises: 082bd7e46c60
Create Date: 2026-04-24 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b4e7d3a1f2c9"
down_revision = "082bd7e46c60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("plan_expires_at", sa.DateTime(), nullable=True))
    op.add_column("users", sa.Column("pack_credits_balance", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("free_status_started_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "free_status_started_at")
    op.drop_column("users", "pack_credits_balance")
    op.drop_column("users", "plan_expires_at")

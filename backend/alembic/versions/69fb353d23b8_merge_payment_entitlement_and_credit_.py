"""merge payment entitlement and credit transactions branches

Revision ID: 69fb353d23b8
Revises: 004_add_credit_transactions, b4e7d3a1f2c9
Create Date: 2026-04-25 06:59:43.913276

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '69fb353d23b8'
down_revision = ('004_add_credit_transactions', 'b4e7d3a1f2c9')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
"""add billing_cycle to users

Revision ID: a1b2c3d4e5f6
Revises: f1c3d9b8a6e1
Create Date: 2026-04-26 12:35:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = 'a1b2c3d4e5f6'
down_revision = 'f1c3d9b8a6e1'
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    return any(c["name"] == column for c in sa.inspect(bind).get_columns(table))


def upgrade():
    if not _has_column('users', 'billing_cycle'):
        op.add_column('users', sa.Column('billing_cycle', sa.String(20), nullable=True))


def downgrade():
    if _has_column('users', 'billing_cycle'):
        op.drop_column('users', 'billing_cycle')

"""add latest_rating and rating_history to dashboard_metrics

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-04-27 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = 'c3d4e5f6a7b8'
down_revision = 'b2c3d4e5f6a7'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('dashboard_metrics', sa.Column('latest_rating', sa.JSON, nullable=True))
    op.add_column('dashboard_metrics', sa.Column('rating_history', sa.JSON, nullable=True))


def downgrade():
    op.drop_column('dashboard_metrics', 'rating_history')
    op.drop_column('dashboard_metrics', 'latest_rating')

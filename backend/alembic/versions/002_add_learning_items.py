"""Add learning_items table

Revision ID: 002
Revises: 001
Create Date: 2026-03-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create learning_items table
    op.create_table(
        'learning_items',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('item_type', sa.Enum('CERTIFICATION', 'RESOURCE', 'PROJECT', name='learningitemtype'), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('provider', sa.String(255), nullable=False),
        sa.Column('url', sa.String(1000), unique=True, nullable=False),
        sa.Column('summary', sa.Text, nullable=True),
        sa.Column('tags', sqlite.JSON, nullable=True),
        sa.Column('level', sa.String(50), nullable=True),
        sa.Column('cost', sa.String(100), nullable=True),
        sa.Column('duration', sa.String(100), nullable=True),
        sa.Column('popularity_signals', sqlite.JSON, nullable=True),
        sa.Column('source_domain', sa.String(255), nullable=False),
        sa.Column('last_verified_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    
    # Create indexes
    op.create_index('idx_learning_items_type', 'learning_items', ['item_type'])
    op.create_index('idx_learning_items_provider', 'learning_items', ['provider'])
    op.create_index('idx_learning_items_url', 'learning_items', ['url'])
    op.create_index('idx_learning_items_source_domain', 'learning_items', ['source_domain'])
    op.create_index('idx_learning_items_type_provider', 'learning_items', ['item_type', 'provider'])
    op.create_index('idx_learning_items_level', 'learning_items', ['level'])


def downgrade() -> None:
    op.drop_index('idx_learning_items_level', table_name='learning_items')
    op.drop_index('idx_learning_items_type_provider', table_name='learning_items')
    op.drop_index('idx_learning_items_source_domain', table_name='learning_items')
    op.drop_index('idx_learning_items_url', table_name='learning_items')
    op.drop_index('idx_learning_items_provider', table_name='learning_items')
    op.drop_index('idx_learning_items_type', table_name='learning_items')
    op.drop_table('learning_items')
    op.execute('DROP TYPE IF EXISTS learningitemtype')

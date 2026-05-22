"""add career-ops migration models

Revision ID: 003_career_ops
Revises: 082bd7e46c60
Create Date: 2026-04-17

"""
from alembic import op
import sqlalchemy as sa


revision = '003_career_ops'
down_revision = '082bd7e46c60'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # New tables
    op.create_table(
        'job_evaluations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False),
        sa.Column('job_application_id', sa.String(36), sa.ForeignKey('job_applications.id', ondelete='SET NULL'), nullable=True),
        sa.Column('job_url', sa.String(2048), nullable=True),
        sa.Column('job_title', sa.String(500), nullable=False),
        sa.Column('company', sa.String(500), nullable=False),
        sa.Column('jd_text', sa.Text, nullable=False),
        sa.Column('overall_score', sa.Float, server_default='0.0'),
        sa.Column('ats_score', sa.Integer, server_default='0'),
        sa.Column('archetype', sa.String(50), nullable=True),
        sa.Column('block_a', sa.JSON, nullable=True),
        sa.Column('block_b', sa.JSON, nullable=True),
        sa.Column('block_c', sa.JSON, nullable=True),
        sa.Column('block_d', sa.JSON, nullable=True),
        sa.Column('block_e', sa.JSON, nullable=True),
        sa.Column('block_f', sa.JSON, nullable=True),
        sa.Column('block_g', sa.JSON, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        'user_stories',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False),
        sa.Column('source_evaluation_id', sa.String(36), sa.ForeignKey('job_evaluations.id', ondelete='SET NULL'), nullable=True),
        sa.Column('situation', sa.Text, nullable=False),
        sa.Column('task', sa.Text, nullable=False),
        sa.Column('action', sa.Text, nullable=False),
        sa.Column('result', sa.Text, nullable=False),
        sa.Column('reflection', sa.Text, server_default=''),
        sa.Column('tags', sa.JSON, nullable=True),
        sa.Column('is_favorite', sa.Boolean, server_default='0'),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True),
    )

    op.create_table(
        'company_intel',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('company_name', sa.String(500), index=True, nullable=False),
        sa.Column('process_overview', sa.JSON, nullable=True),
        sa.Column('common_questions', sa.JSON, nullable=True),
        sa.Column('culture_signals', sa.JSON, nullable=True),
        sa.Column('known_quirks', sa.Text, nullable=True),
        sa.Column('sources', sa.JSON, nullable=True),
        sa.Column('last_updated', sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        'tracked_companies',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('name', sa.String(500), unique=True, nullable=False),
        sa.Column('careers_url', sa.String(2048), nullable=False),
        sa.Column('ats_type', sa.String(20), server_default='UNKNOWN'),
        sa.Column('api_endpoint', sa.String(2048), nullable=True),
        sa.Column('is_default', sa.Boolean, server_default='0'),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        'pipeline_items',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False),
        sa.Column('url', sa.String(2048), nullable=True),
        sa.Column('jd_text', sa.Text, nullable=True),
        sa.Column('company_name', sa.String(500), nullable=True),
        sa.Column('role_title', sa.String(500), nullable=True),
        sa.Column('source', sa.String(50), server_default='manual'),
        sa.Column('status', sa.String(20), server_default='PENDING'),
        sa.Column('evaluation_id', sa.String(36), sa.ForeignKey('job_evaluations.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        'follow_ups',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False),
        sa.Column('job_application_id', sa.String(36), sa.ForeignKey('job_applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('follow_up_type', sa.String(20), server_default='POST_APPLY'),
        sa.Column('due_date', sa.Date, nullable=False),
        sa.Column('completed_at', sa.DateTime, nullable=True),
        sa.Column('dismissed', sa.Boolean, server_default='0'),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        'user_company_watches',
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('company_id', sa.String(36), sa.ForeignKey('tracked_companies.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        'scan_history',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False),
        sa.Column('company_id', sa.String(36), sa.ForeignKey('tracked_companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('url_hash', sa.String(64), index=True, nullable=False),
        sa.Column('job_title', sa.String(500), nullable=False),
        sa.Column('scanned_at', sa.DateTime, server_default=sa.func.now()),
    )

    # New columns on existing table
    op.add_column('user_settings', sa.Column('preferred_archetypes', sa.JSON(), nullable=True))
    op.add_column('user_settings', sa.Column('title_filter_positive', sa.JSON(), nullable=True))
    op.add_column('user_settings', sa.Column('title_filter_negative', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_table('scan_history')
    op.drop_table('user_company_watches')
    op.drop_table('follow_ups')
    op.drop_table('pipeline_items')
    op.drop_table('tracked_companies')
    op.drop_table('company_intel')
    op.drop_table('user_stories')
    op.drop_table('job_evaluations')
    op.drop_column('user_settings', 'title_filter_negative')
    op.drop_column('user_settings', 'title_filter_positive')
    op.drop_column('user_settings', 'preferred_archetypes')

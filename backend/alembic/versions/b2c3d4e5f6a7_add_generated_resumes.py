"""add generated_resumes table

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-04-26 13:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = 'b2c3d4e5f6a7'
down_revision = 'a1b2c3d4e5f6'
branch_labels = None
depends_on = None


def _has_table(table: str) -> bool:
    bind = op.get_bind()
    return sa.inspect(bind).has_table(table)


def upgrade():
    if not _has_table('generated_resumes'):
        op.create_table(
            'generated_resumes',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('resume_type', sa.String(20), nullable=False),
            sa.Column('display_name', sa.String(255), nullable=False),
            sa.Column('storage_path', sa.Text, nullable=False),
            sa.Column('original_filename', sa.String(255), nullable=True),
            sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        )
        op.create_index('ix_generated_resumes_user_id', 'generated_resumes', ['user_id'])


def downgrade():
    if _has_table('generated_resumes'):
        op.drop_index('ix_generated_resumes_user_id', 'generated_resumes')
        op.drop_table('generated_resumes')

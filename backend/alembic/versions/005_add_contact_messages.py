"""add contact_messages table

Revision ID: 005_add_contact_messages
Revises: f1c3d9b8a6e1
Create Date: 2026-04-25 19:30:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "005_add_contact_messages"
down_revision = "c3d4e5f6a7b8"
branch_labels = None
depends_on = None


def _has_table(table: str) -> bool:
    bind = op.get_bind()
    return sa.inspect(bind).has_table(table)


def upgrade():
    if not _has_table("contact_messages"):
        op.create_table(
            "contact_messages",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("email", sa.String(255), nullable=False),
            sa.Column("subject", sa.String(500), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("is_read", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        )
        op.create_index("idx_contact_messages_email", "contact_messages", ["email"])


def downgrade():
    if _has_table("contact_messages"):
        op.drop_index("idx_contact_messages_email", "contact_messages")
        op.drop_table("contact_messages")

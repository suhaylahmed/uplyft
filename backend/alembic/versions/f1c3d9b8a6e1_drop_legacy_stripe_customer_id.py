"""drop legacy stripe customer id

Revision ID: f1c3d9b8a6e1
Revises: 69fb353d23b8
Create Date: 2026-04-25 12:10:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f1c3d9b8a6e1"
down_revision = "69fb353d23b8"
branch_labels = None
depends_on = None


def _has_column(table_name: str, column_name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return any(column["name"] == column_name for column in inspector.get_columns(table_name))


def upgrade() -> None:
    if _has_column("users", "stripe_customer_id"):
        with op.batch_alter_table("users") as batch_op:
            batch_op.drop_column("stripe_customer_id")


def downgrade() -> None:
    if not _has_column("users", "stripe_customer_id"):
        with op.batch_alter_table("users") as batch_op:
            batch_op.add_column(sa.Column("stripe_customer_id", sa.String(length=255), nullable=True))

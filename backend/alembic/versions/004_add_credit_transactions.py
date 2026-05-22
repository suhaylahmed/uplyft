"""Add credit_transactions table

Revision ID: 004_add_credit_transactions
Revises: 003_career_ops
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa


revision = '004_add_credit_transactions'
down_revision = '003_career_ops'
branch_labels = None
depends_on = None


def upgrade():
    transaction_type_enum = sa.Enum(
        'PURCHASE', 'SUBSCRIPTION_GRANT', 'FEATURE_USE', 'REFUND', 'ADMIN_ADJUSTMENT',
        name='transactiontype'
    )
    transaction_type_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'credit_transactions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('balance_after', sa.Integer(), nullable=False),
        sa.Column('transaction_type', transaction_type_enum, nullable=False),
        sa.Column('description', sa.String(500), nullable=False),
        sa.Column('reference_id', sa.String(255), nullable=True),
        sa.Column('feature_name', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_index('ix_credit_transactions_user_id', 'credit_transactions', ['user_id'])
    op.create_index('ix_credit_transactions_user_created', 'credit_transactions', ['user_id', 'created_at'])
    op.create_index('ix_credit_transactions_type', 'credit_transactions', ['transaction_type'])
    op.create_index('ix_credit_transactions_reference', 'credit_transactions', ['reference_id'])


def downgrade():
    op.drop_table('credit_transactions')
    sa.Enum(name='transactiontype').drop(op.get_bind(), checkfirst=True)

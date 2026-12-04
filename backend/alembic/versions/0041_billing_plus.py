"""Payments and subscriptions (Phase 15): Premium+, the lifetime plan, four currencies, refunds, and GST invoices and
credit notes with numbers in order per financial year.

Revision ID: 0041
Revises: 0040
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0041'
down_revision: Union[str, None] = '0040'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.add_column('subscriptions', sa.Column('currency', sa.String(3), nullable=True))
    op.add_column('subscriptions', sa.Column('lifetime', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('subscriptions', sa.Column('scheduled_plan_id', sa.String(50), nullable=True))
    op.add_column('subscriptions', sa.Column('refund_used_at', sa.DateTime(), nullable=True))
    op.add_column('payments', sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='SET NULL', name='fk_payments_user_id'), nullable=True))   # kept for accounting after erasure
    op.add_column('payments', sa.Column('plan_id', sa.String(50), nullable=True))
    op.add_column('payments', sa.Column('kind', sa.String(20), nullable=False, server_default='subscription'))
    op.add_column('payments', sa.Column('external_order_id', sa.String(64), nullable=True))
    op.add_column('payments', sa.Column('refunded_minor', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('payments', sa.Column('refunded_at', sa.DateTime(), nullable=True))
    op.add_column('payments', sa.Column('refund_id', sa.String(64), nullable=True))
    op.create_index('ix_payments_user_id', 'payments', ['user_id'])
    op.create_table('billing_orders',
        sa.Column('id', sa.String(64), primary_key=True),                       # Razorpay's order id
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('product', sa.String(50), nullable=False),
        sa.Column('amount_minor', sa.Integer(), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False),
        sa.Column('status', sa.String(12), nullable=False, server_default='created'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('paid_at', sa.DateTime(), nullable=True))
    op.create_table('billing_profiles',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('legal_name', sa.String(120), nullable=True),
        sa.Column('address', sa.String(300), nullable=True),
        sa.Column('state_code', sa.String(2), nullable=True),                   # GST state code, e.g. 29 Karnataka
        sa.Column('gstin', sa.String(15), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False))
    op.create_table('invoice_counters',
        sa.Column('series', sa.String(4), primary_key=True),                    # TC invoices, TCN credit notes
        sa.Column('fiscal', sa.String(4), primary_key=True),                    # 2627 = April 2026 to March 2027
        sa.Column('last', sa.Integer(), nullable=False))
    op.create_table('invoices',
        sa.Column('id', ID, primary_key=True),
        sa.Column('number', sa.String(16), nullable=False, unique=True),
        sa.Column('kind', sa.String(12), nullable=False),                       # invoice | credit_note
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True),   # tax law: kept 8 years
        sa.Column('payment_id', ID, sa.ForeignKey('payments.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('original_id', ID, sa.ForeignKey('invoices.id', ondelete='CASCADE'), nullable=True),
        sa.Column('issued_at', sa.DateTime(), nullable=False),
        sa.Column('description', sa.String(200), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False),
        sa.Column('total_minor', sa.Integer(), nullable=False),
        sa.Column('taxable_minor', sa.Integer(), nullable=False),
        sa.Column('cgst_minor', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('sgst_minor', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('igst_minor', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('tax_mode', sa.String(12), nullable=False),                   # intra | inter | export | unregistered
        sa.Column('seller', sa.JSON(), nullable=False),
        sa.Column('buyer', sa.JSON(), nullable=False),
        sa.UniqueConstraint('payment_id', 'kind', name='uq_invoices_payment_kind'))


def downgrade() -> None:
    op.drop_table('invoices')
    op.drop_table('invoice_counters')
    op.drop_table('billing_profiles')
    op.drop_table('billing_orders')
    op.drop_constraint('fk_payments_user_id', 'payments', type_='foreignkey')
    op.drop_index('ix_payments_user_id', table_name='payments')
    for column in ('refund_id', 'refunded_at', 'refunded_minor', 'external_order_id', 'kind', 'plan_id', 'user_id'):
        op.drop_column('payments', column)
    for column in ('refund_used_at', 'scheduled_plan_id', 'lifetime', 'currency'):
        op.drop_column('subscriptions', column)

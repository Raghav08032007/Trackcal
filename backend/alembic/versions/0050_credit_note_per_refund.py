"""credit notes: one per refund, not one per payment

A payment refunded in two parts (the operator can refund part, then more) got a credit note only for the first part, and
Razorpay's late "refund.processed" echo of the first refund was counted again. Each credit note now carries the refund it
documents in refund_key ('' on invoices), and a payment has at most one invoice and one credit note per refund.
Existing rows keep '' (they were one per payment already). Downgrade fails if a payment already has two credit notes.

Revision ID: 0050
Revises: 0049
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0050'
down_revision: Union[str, None] = '0049'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('invoices', sa.Column('refund_key', sa.String(64), nullable=False, server_default=''))
    op.create_unique_constraint('uq_invoices_payment_kind_refund', 'invoices', ['payment_id', 'kind', 'refund_key'])
    op.drop_constraint('uq_invoices_payment_kind', 'invoices', type_='unique')


def downgrade() -> None:
    op.create_unique_constraint('uq_invoices_payment_kind', 'invoices', ['payment_id', 'kind'])
    op.drop_constraint('uq_invoices_payment_kind_refund', 'invoices', type_='unique')
    op.drop_column('invoices', 'refund_key')

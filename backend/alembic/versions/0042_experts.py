"""Human coaches and dietitians (Phase 16): expert profiles checked by the operator, paid sessions with TrackCal's
commission, chat, reviews after a session, and payouts to experts.

Revision ID: 0042
Revises: 0041
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0042'
down_revision: Union[str, None] = '0041'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.create_table('expert_profiles',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('kind', sa.String(12), nullable=False),
        sa.Column('headline', sa.String(120), nullable=False),
        sa.Column('bio', sa.Text(), nullable=False),
        sa.Column('specialties', sa.JSON(), nullable=False),
        sa.Column('languages', sa.JSON(), nullable=False),
        sa.Column('years', sa.SmallInteger(), nullable=False, server_default='0'),
        sa.Column('credentials', sa.String(300), nullable=False),
        sa.Column('registration', sa.String(80), nullable=True),
        sa.Column('price_minor', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('session_minutes', sa.SmallInteger(), nullable=False, server_default='45'),
        sa.Column('meeting_link', sa.String(300), nullable=True),
        sa.Column('payout_upi', sa.String(80), nullable=True),
        sa.Column('status', sa.String(10), nullable=False, server_default='pending'),
        sa.Column('review_note', sa.String(300), nullable=True),
        sa.Column('applied_at', sa.DateTime(), nullable=False),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_by', ID, nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True))
    op.create_index('ix_expert_profiles_status', 'expert_profiles', ['status'])
    op.create_table('expert_payouts',
        sa.Column('id', ID, primary_key=True),
        sa.Column('coach_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('amount_minor', sa.Integer(), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False, server_default='INR'),
        sa.Column('reference', sa.String(80), nullable=False),
        sa.Column('sessions', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', ID, nullable=True))
    op.add_column('coach_bookings', sa.Column('price_minor', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('coach_bookings', sa.Column('currency', sa.String(3), nullable=True))
    op.add_column('coach_bookings', sa.Column('commission_minor', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('coach_bookings', sa.Column('order_id', sa.String(64), nullable=True))
    op.add_column('coach_bookings', sa.Column('payment_id', ID, sa.ForeignKey('payments.id', ondelete='SET NULL', name='fk_coach_bookings_payment'), nullable=True))
    op.add_column('coach_bookings', sa.Column('hold_until', sa.DateTime(), nullable=True))
    op.add_column('coach_bookings', sa.Column('cancelled_by', sa.String(10), nullable=True))
    op.add_column('coach_bookings', sa.Column('cancelled_at', sa.DateTime(), nullable=True))
    op.add_column('coach_bookings', sa.Column('share', sa.JSON(), nullable=True))
    op.add_column('coach_bookings', sa.Column('disputed_at', sa.DateTime(), nullable=True))
    op.add_column('coach_bookings', sa.Column('dispute_reason', sa.String(300), nullable=True))
    op.add_column('coach_bookings', sa.Column('dispute_outcome', sa.String(10), nullable=True))
    op.add_column('coach_bookings', sa.Column('payout_id', ID, sa.ForeignKey('expert_payouts.id', ondelete='SET NULL', name='fk_coach_bookings_payout'), nullable=True))
    op.create_index('ix_coach_bookings_order_id', 'coach_bookings', ['order_id'])
    op.create_index('ix_coach_bookings_payout_id', 'coach_bookings', ['payout_id'])
    op.create_table('expert_messages',
        sa.Column('id', ID, primary_key=True),
        sa.Column('coach_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('client_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('sender_id', ID, nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', mysql.DATETIME(fsp=6), nullable=False),          # to the microsecond: messages keep their order
        sa.Column('read_at', sa.DateTime(), nullable=True))
    op.create_index('ix_expert_messages_pair', 'expert_messages', ['coach_id', 'client_id', 'created_at'])
    op.create_table('expert_reviews',
        sa.Column('id', ID, primary_key=True),
        sa.Column('booking_id', ID, sa.ForeignKey('coach_bookings.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('coach_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('client_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('rating', sa.SmallInteger(), nullable=False),
        sa.Column('text', sa.String(600), nullable=True),
        sa.Column('hidden', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False))


def downgrade() -> None:
    op.drop_table('expert_reviews')
    op.drop_table('expert_messages')
    op.drop_constraint('fk_coach_bookings_payout', 'coach_bookings', type_='foreignkey')     # before their indexes: MySQL needs one for each key
    op.drop_constraint('fk_coach_bookings_payment', 'coach_bookings', type_='foreignkey')
    op.drop_index('ix_coach_bookings_payout_id', 'coach_bookings')
    op.drop_index('ix_coach_bookings_order_id', 'coach_bookings')
    for column in ('payout_id', 'dispute_outcome', 'dispute_reason', 'disputed_at', 'share', 'cancelled_at', 'cancelled_by', 'hold_until',
                   'payment_id', 'order_id', 'commission_minor', 'currency', 'price_minor'):
        op.drop_column('coach_bookings', column)
    op.drop_table('expert_payouts')
    op.drop_index('ix_expert_profiles_status', 'expert_profiles')
    op.drop_table('expert_profiles')

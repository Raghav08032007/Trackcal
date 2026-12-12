"""Cycle tracking (Phase 21): sealed settings and logged days, and sharing with a partner.

Revision ID: 0045
Revises: 0044
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0045'
down_revision: Union[str, None] = '0044'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.create_table(
        'cycle_profiles',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('sealed', sa.Text(), nullable=False),
        sa.Column('pin_hash', sa.String(200), nullable=True),
        sa.Column('pin_failures', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('hidden', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'cycle_days',
        sa.Column('id', ID, primary_key=True),
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('sealed', sa.Text(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('user_id', 'day', name='uq_cycle_day'),
    )
    op.create_index('ix_cycle_days_user_id', 'cycle_days', ['user_id'])
    op.create_table(
        'cycle_shares',
        sa.Column('id', ID, primary_key=True),
        sa.Column('owner_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('partner_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=True),
        sa.Column('code_hash', sa.String(64), nullable=True, unique=True),
        sa.Column('code_expires', sa.DateTime(), nullable=True),
        sa.Column('shows', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('accepted_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_cycle_shares_owner_id', 'cycle_shares', ['owner_id'])
    op.create_index('ix_cycle_shares_partner_id', 'cycle_shares', ['partner_id'])


def downgrade() -> None:
    op.drop_table('cycle_shares')
    op.drop_table('cycle_days')
    op.drop_table('cycle_profiles')

"""Calm mind (Phase 22): sealed mood check-ins and finished sessions.

Revision ID: 0046
Revises: 0045
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0046'
down_revision: Union[str, None] = '0045'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.create_table(
        'mood_checkins',
        sa.Column('id', ID, primary_key=True),
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('sealed', sa.Text(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('user_id', 'day', name='uq_mood_day'),
    )
    op.create_index('ix_mood_checkins_user_id', 'mood_checkins', ['user_id'])
    op.create_table(
        'mind_sessions',
        sa.Column('id', ID, primary_key=True),
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('kind', sa.String(12), nullable=False),
        sa.Column('item', sa.String(60), nullable=False),
        sa.Column('minutes', sa.Integer(), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_mind_sessions_user_id', 'mind_sessions', ['user_id'])


def downgrade() -> None:
    op.drop_table('mind_sessions')
    op.drop_table('mood_checkins')

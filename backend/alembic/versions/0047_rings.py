"""Rings, streaks and the club league (Phase 23): ring goals and league members.

Revision ID: 0047
Revises: 0046
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0047'
down_revision: Union[str, None] = '0046'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.create_table(
        'ring_settings',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('eat_goal', sa.SmallInteger(), nullable=False, server_default='3'),
        sa.Column('move_goal', sa.SmallInteger(), nullable=False, server_default='30'),
        sa.Column('mind_goal', sa.SmallInteger(), nullable=False, server_default='5'),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'league_members',
        sa.Column('community_id', ID, sa.ForeignKey('communities.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('joined_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_league_members_user_id', 'league_members', ['user_id'])


def downgrade() -> None:
    op.drop_table('league_members')
    op.drop_table('ring_settings')

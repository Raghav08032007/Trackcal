"""GPS outdoors (Phase 12): saved routes, running plans and live location links for a trusted contact.

Revision ID: 0038
Revises: 0037
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0038'
down_revision: Union[str, None] = '0037'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('saved_routes',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('name', sa.String(length=80), nullable=False),
                    sa.Column('sport', sa.String(length=12), nullable=False),
                    sa.Column('points', sa.JSON(), nullable=False),
                    sa.Column('distance_m', sa.Float(), nullable=False),
                    sa.Column('loop', sa.Boolean(), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_saved_routes_user_id', 'saved_routes', ['user_id'])
    op.create_table('run_plans',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('goal', sa.String(length=10), nullable=False),
                    sa.Column('level', sa.String(length=10), nullable=False),
                    sa.Column('days', sa.Integer(), nullable=False),
                    sa.Column('weeks', sa.Integer(), nullable=False),
                    sa.Column('start_date', sa.Date(), nullable=False),
                    sa.Column('state', sa.JSON(), nullable=False),
                    sa.Column('status', sa.String(length=10), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_run_plans_user_id', 'run_plans', ['user_id'])
    op.create_table('live_shares',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('token_hash', sa.String(length=64), nullable=False, unique=True),
                    sa.Column('name', sa.String(length=40), nullable=False),
                    sa.Column('sport', sa.String(length=12), nullable=False),
                    sa.Column('started_at', sa.DateTime(), nullable=False),
                    sa.Column('updated_at', sa.DateTime(), nullable=True),
                    sa.Column('ended_at', sa.DateTime(), nullable=True),
                    sa.Column('expires_at', sa.DateTime(), nullable=False),
                    sa.Column('trail', sa.JSON(), nullable=False),
                    sa.Column('progress', sa.JSON(), nullable=True))
    op.create_index('ix_live_shares_user_id', 'live_shares', ['user_id'])


def downgrade() -> None:
    op.drop_table('live_shares')
    op.drop_table('run_plans')
    op.drop_table('saved_routes')

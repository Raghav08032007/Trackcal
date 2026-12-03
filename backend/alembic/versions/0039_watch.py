"""Wear OS watch (Phase 13): linked watches, the short-code pairing, and what the watch measured in each workout.

Revision ID: 0039
Revises: 0038
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0039'
down_revision: Union[str, None] = '0038'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('watch_devices',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('key_hash', sa.String(length=64), nullable=False, unique=True),
                    sa.Column('label', sa.String(length=80), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('last_seen_at', sa.DateTime(), nullable=True),
                    sa.Column('revoked_at', sa.DateTime(), nullable=True))
    op.create_index('ix_watch_devices_user_id', 'watch_devices', ['user_id'])
    op.create_table('watch_pairings',
                    sa.Column('device_code_hash', sa.String(length=64), primary_key=True),
                    sa.Column('user_code', sa.String(length=8), nullable=False, unique=True),
                    sa.Column('label', sa.String(length=80), nullable=False),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('expires_at', sa.DateTime(), nullable=False),
                    sa.Column('approved_at', sa.DateTime(), nullable=True),
                    sa.Column('claimed_at', sa.DateTime(), nullable=True))
    op.create_index('ix_watch_pairings_user_id', 'watch_pairings', ['user_id'])
    op.create_table('watch_workouts',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('device_id', sa.CHAR(length=36), sa.ForeignKey('watch_devices.id', ondelete='SET NULL'), nullable=True),
                    sa.Column('kind', sa.String(length=12), nullable=False),
                    sa.Column('started_at', sa.DateTime(), nullable=False),
                    sa.Column('seconds', sa.Integer(), nullable=False),
                    sa.Column('reps', sa.Integer(), nullable=False),
                    sa.Column('avg_hr', sa.Integer(), nullable=True),
                    sa.Column('max_hr', sa.Integer(), nullable=True),
                    sa.Column('kcal', sa.Float(), nullable=False),
                    sa.Column('kcal_source', sa.String(length=12), nullable=False),
                    sa.Column('hr', sa.JSON(), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_watch_workouts_user_id', 'watch_workouts', ['user_id'])


def downgrade() -> None:
    op.drop_table('watch_workouts')
    op.drop_table('watch_pairings')
    op.drop_table('watch_devices')

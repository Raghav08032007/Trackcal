"""Health Connect sync (Phase 11): linked phones and their one-time link codes, glucose readings, and which day fields
came from the phone (a hand edit always wins).

Revision ID: 0037
Revises: 0036
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0037'
down_revision: Union[str, None] = '0036'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('daily_wellness', sa.Column('device_fields', sa.JSON(), nullable=True))
    op.create_table('sync_devices',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('key_hash', sa.String(length=64), nullable=False, unique=True),
                    sa.Column('label', sa.String(length=80), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('last_sync_at', sa.DateTime(), nullable=True),
                    sa.Column('last_counts', sa.JSON(), nullable=True),
                    sa.Column('revoked_at', sa.DateTime(), nullable=True))
    op.create_index('ix_sync_devices_user_id', 'sync_devices', ['user_id'])
    op.create_table('sync_link_codes',
                    sa.Column('code_hash', sa.String(length=64), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('expires_at', sa.DateTime(), nullable=False),
                    sa.Column('used_at', sa.DateTime(), nullable=True))
    op.create_index('ix_sync_link_codes_user_id', 'sync_link_codes', ['user_id'])
    op.create_table('glucose_readings',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('at', sa.DateTime(), nullable=False),
                    sa.Column('mg_dl', sa.Float(), nullable=False),
                    sa.Column('relation', sa.String(length=20), nullable=False),
                    sa.Column('source', sa.String(length=40), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_glucose_user_at', 'glucose_readings', ['user_id', 'at'])


def downgrade() -> None:
    op.drop_table('glucose_readings')
    op.drop_table('sync_link_codes')
    op.drop_table('sync_devices')
    op.drop_column('daily_wellness', 'device_fields')

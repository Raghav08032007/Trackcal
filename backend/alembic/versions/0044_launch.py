"""Launch (Phase 20): in-app ratings, beta tester applications and grouped error reports.

Revision ID: 0044
Revises: 0043
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0044'
down_revision: Union[str, None] = '0043'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.create_table('app_ratings',
        sa.Column('id', ID, primary_key=True), sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('stars', sa.Integer, nullable=True), sa.Column('comment', sa.String(1000), nullable=True),
        sa.Column('platform', sa.String(12), nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_index('ix_app_ratings_user_id', 'app_ratings', ['user_id'])
    op.create_index('ix_app_ratings_created_at', 'app_ratings', ['created_at'])
    op.create_table('beta_applications',
        sa.Column('id', ID, primary_key=True), sa.Column('email', sa.String(254), nullable=False, unique=True),
        sa.Column('name', sa.String(80), nullable=False), sa.Column('country', sa.String(2), nullable=False),
        sa.Column('phone', sa.String(12), nullable=False), sa.Column('interests', sa.JSON, nullable=False),
        sa.Column('language', sa.String(8), nullable=False), sa.Column('note', sa.String(500), nullable=True),
        sa.Column('status', sa.String(10), nullable=False), sa.Column('invite_hash', mysql.CHAR(64), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False), sa.Column('decided_at', sa.DateTime, nullable=True))
    op.create_index('ix_beta_applications_created_at', 'beta_applications', ['created_at'])
    op.create_table('error_reports',
        sa.Column('fingerprint', mysql.CHAR(64), primary_key=True), sa.Column('source', sa.String(8), nullable=False),
        sa.Column('kind', sa.String(80), nullable=False), sa.Column('message', sa.String(300), nullable=False),
        sa.Column('where', sa.String(200), nullable=False), sa.Column('stack', sa.Text, nullable=True),
        sa.Column('release', sa.String(40), nullable=True), sa.Column('count', sa.Integer, nullable=False),
        sa.Column('first_seen', sa.DateTime, nullable=False), sa.Column('last_seen', sa.DateTime, nullable=False),
        sa.Column('resolved', sa.Boolean, nullable=False))
    op.create_index('ix_error_reports_last_seen', 'error_reports', ['last_seen'])


def downgrade() -> None:
    op.drop_table('error_reports')
    op.drop_table('beta_applications')
    op.drop_table('app_ratings')

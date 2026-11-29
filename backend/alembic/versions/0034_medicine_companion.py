"""medicine companion: prescribed weight-loss medicine courses, doses and side effects (Phase 5, services/glp1.py)

Revision ID: 0034
Revises: 0033
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0034'
down_revision: Union[str, None] = '0033'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('medicine_courses',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
                    sa.Column('drug', sa.String(length=24), nullable=False),
                    sa.Column('dose', sa.Float(), nullable=False),
                    sa.Column('every_days', sa.Integer(), nullable=False),
                    sa.Column('time', sa.String(length=5), nullable=False),
                    sa.Column('start_date', sa.String(length=10), nullable=False),
                    sa.Column('ended_on', sa.String(length=10), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_table('medicine_doses',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
                    sa.Column('course_id', sa.CHAR(length=36), sa.ForeignKey('medicine_courses.id', ondelete='CASCADE'), nullable=False, index=True),
                    sa.Column('day', sa.String(length=10), nullable=False),
                    sa.Column('dose', sa.Float(), nullable=False),
                    sa.Column('status', sa.String(length=8), nullable=False),
                    sa.Column('site', sa.String(length=16), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.UniqueConstraint('course_id', 'day', name='uq_medicine_dose_day'))
    op.create_table('side_effect_logs',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
                    sa.Column('day', sa.String(length=10), nullable=False),
                    sa.Column('symptom', sa.String(length=24), nullable=False),
                    sa.Column('severity', sa.Integer(), nullable=False),
                    sa.Column('note', sa.String(length=200), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False))


def downgrade() -> None:
    op.drop_table('side_effect_logs')
    op.drop_table('medicine_doses')
    op.drop_table('medicine_courses')

"""class results: one row per finished follow-along class, for the weekly class leaderboard and each move's class average
(Phase 9, routers/classes.py)

Revision ID: 0036
Revises: 0035
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0036'
down_revision: Union[str, None] = '0035'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('class_results',
                    sa.Column('id', sa.CHAR(length=36), primary_key=True),
                    sa.Column('user_id', sa.CHAR(length=36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('class_id', sa.String(length=40), nullable=False),
                    sa.Column('day', sa.String(length=10), nullable=False),
                    sa.Column('reps', sa.Integer(), nullable=False),
                    sa.Column('seconds', sa.Integer(), nullable=False),
                    sa.Column('steps', sa.JSON(), nullable=False),
                    sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_class_results_class_created', 'class_results', ['class_id', 'created_at'])
    op.create_index('ix_class_results_user', 'class_results', ['user_id'])


def downgrade() -> None:
    op.drop_table('class_results')

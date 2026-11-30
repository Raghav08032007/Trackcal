"""sleep and readiness: bedtime, wake time, night awakenings and morning resting heart rate on each day, and XP for a good
night's sleep (Phase 8, services/sleep.py)

Revision ID: 0035
Revises: 0034
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0035'
down_revision: Union[str, None] = '0034'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('daily_wellness', sa.Column('bed_time', sa.String(length=5), nullable=True))
    op.add_column('daily_wellness', sa.Column('wake_time', sa.String(length=5), nullable=True))
    op.add_column('daily_wellness', sa.Column('awakenings', sa.SmallInteger(), nullable=True))
    op.add_column('daily_wellness', sa.Column('resting_hr', sa.SmallInteger(), nullable=True))
    rules = sa.table('gamification_rules', sa.column('key', sa.String), sa.column('version', sa.Integer), sa.column('enabled', sa.Boolean),
                     sa.column('xp', sa.Integer), sa.column('daily_cap', sa.Integer), sa.column('settings', sa.JSON))
    if not op.get_bind().execute(sa.text("SELECT 1 FROM gamification_rules WHERE `key` = 'sleep'")).first():
        op.bulk_insert(rules, [{'key': 'sleep', 'version': 1, 'enabled': True, 'xp': 10, 'daily_cap': 10, 'settings': {}}])


def downgrade() -> None:
    op.execute("DELETE FROM gamification_rules WHERE `key` = 'sleep'")
    for column in ('resting_hr', 'awakenings', 'wake_time', 'bed_time'):
        op.drop_column('daily_wellness', column)

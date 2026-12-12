"""Partners and work (Phase 24): rewards points, partner offers and codes, sponsored challenges, and companies with teams
and team challenges.

Revision ID: 0048
Revises: 0047
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0048'
down_revision: Union[str, None] = '0047'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)


def upgrade() -> None:
    op.create_table(
        'rewards_accounts',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('joined_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'points_entries',
        sa.Column('id', ID, primary_key=True),
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('key', sa.String(80), nullable=False),
        sa.Column('kind', sa.String(12), nullable=False),
        sa.Column('points', sa.Integer(), nullable=False),
        sa.Column('detail', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('user_id', 'key', name='uq_points_user_key'),
    )
    op.create_index('ix_points_entries_user_id', 'points_entries', ['user_id'])
    op.create_table(
        'partner_offers',
        sa.Column('id', ID, primary_key=True),
        sa.Column('partner', sa.String(60), nullable=False),
        sa.Column('title', sa.String(120), nullable=False),
        sa.Column('body', sa.String(500), nullable=False, server_default=''),
        sa.Column('category', sa.String(12), nullable=False, server_default='gear'),
        sa.Column('kind', sa.String(8), nullable=False, server_default='reward'),
        sa.Column('cost', sa.Integer(), nullable=True),
        sa.Column('url', sa.String(300), nullable=True),
        sa.Column('regions', sa.String(120), nullable=False, server_default=''),
        sa.Column('sample', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('ends_on', sa.String(10), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'offer_codes',
        sa.Column('id', ID, primary_key=True),
        sa.Column('offer_id', ID, sa.ForeignKey('partner_offers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.String(60), nullable=False),
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('points', sa.Integer(), nullable=True),
        sa.Column('redeemed_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('offer_id', 'code', name='uq_offer_code'),
    )
    op.create_index('ix_offer_codes_offer_id', 'offer_codes', ['offer_id'])
    op.create_index('ix_offer_codes_user_id', 'offer_codes', ['user_id'])
    op.add_column('challenges', sa.Column('sponsor_name', sa.String(60), nullable=True))
    op.add_column('challenges', sa.Column('sponsor_url', sa.String(300), nullable=True))
    op.add_column('challenges', sa.Column('sponsor_prize', sa.String(160), nullable=True))
    op.add_column('challenges', sa.Column('bonus_points', sa.Integer(), nullable=False, server_default='0'))
    op.create_table(
        'organisations',
        sa.Column('id', ID, primary_key=True),
        sa.Column('name', sa.String(80), nullable=False),
        sa.Column('code_hash', mysql.CHAR(64), nullable=True, unique=True),
        sa.Column('plan', sa.String(10), nullable=False, server_default='pilot'),
        sa.Column('seats', sa.Integer(), nullable=False, server_default='60'),
        sa.Column('pilot_ends_on', sa.String(10), nullable=True),
        sa.Column('timezone', sa.String(64), nullable=False, server_default='UTC'),
        sa.Column('created_by', ID, sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('archived', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'org_teams',
        sa.Column('id', ID, primary_key=True),
        sa.Column('org_id', ID, sa.ForeignKey('organisations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(40), nullable=False),
    )
    op.create_index('ix_org_teams_org_id', 'org_teams', ['org_id'])
    op.create_table(
        'org_members',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('org_id', ID, sa.ForeignKey('organisations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('team_id', ID, sa.ForeignKey('org_teams.id', ondelete='SET NULL'), nullable=True),
        sa.Column('role', sa.String(8), nullable=False, server_default='member'),
        sa.Column('consent_at', sa.DateTime(), nullable=False),
        sa.Column('joined_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_org_members_org_id', 'org_members', ['org_id'])
    op.create_index('ix_org_members_team_id', 'org_members', ['team_id'])
    op.create_table(
        'org_challenges',
        sa.Column('id', ID, primary_key=True),
        sa.Column('org_id', ID, sa.ForeignKey('organisations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('title', sa.String(120), nullable=False),
        sa.Column('metric', sa.String(16), nullable=False),
        sa.Column('starts_on', sa.String(10), nullable=False),
        sa.Column('ends_on', sa.String(10), nullable=False),
        sa.Column('status', sa.String(10), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_org_challenges_org_id', 'org_challenges', ['org_id'])


def downgrade() -> None:
    op.drop_table('org_challenges')
    op.drop_table('org_members')
    op.drop_table('org_teams')
    op.drop_table('organisations')
    for column in ('bonus_points', 'sponsor_prize', 'sponsor_url', 'sponsor_name'):
        op.drop_column('challenges', column)
    op.drop_table('offer_codes')
    op.drop_table('partner_offers')
    op.drop_table('points_entries')
    op.drop_table('rewards_accounts')

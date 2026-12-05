"""Families (Phase 17): up to five people with a shared shopping list and week of meals, child profiles made by a parent,
invites, what adults share with each other, and one-time sign-in codes for a child's own device.

Revision ID: 0043
Revises: 0042
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = '0043'
down_revision: Union[str, None] = '0042'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID = mysql.CHAR(36)
USER = lambda name, nullable=False, ondelete='CASCADE', **kw: sa.Column(name, ID, sa.ForeignKey('users.id', ondelete=ondelete), nullable=nullable, **kw)
FAMILY = lambda: sa.Column('family_id', ID, sa.ForeignKey('families.id', ondelete='CASCADE'), nullable=False)


def upgrade() -> None:
    op.create_table('families',
        sa.Column('id', ID, primary_key=True), sa.Column('name', sa.String(60), nullable=False), USER('owner_id'),
        sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_index('ix_families_owner_id', 'families', ['owner_id'])
    op.create_table('family_members',
        sa.Column('user_id', ID, sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True), FAMILY(),
        sa.Column('role', sa.String(8), nullable=False), USER('managed_by', True, 'SET NULL'), sa.Column('birth_year', sa.Integer, nullable=True),
        sa.Column('consent_at', sa.DateTime, nullable=True), sa.Column('joined_at', sa.DateTime, nullable=False))
    op.create_index('ix_family_members_family_id', 'family_members', ['family_id'])
    op.create_table('family_invites',
        sa.Column('id', ID, primary_key=True), FAMILY(), USER('created_by'), sa.Column('code_hash', sa.String(64), nullable=True, unique=True),
        sa.Column('expires_at', sa.DateTime, nullable=False), USER('used_by', True, 'SET NULL'), sa.Column('used_at', sa.DateTime, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_index('ix_family_invites_family_id', 'family_invites', ['family_id'])
    op.create_table('family_shares',
        sa.Column('id', ID, primary_key=True), FAMILY(), USER('from_id'), USER('to_id'), sa.Column('share', sa.JSON, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False), sa.UniqueConstraint('from_id', 'to_id', name='uq_family_shares_pair'))
    op.create_index('ix_family_shares_family_id', 'family_shares', ['family_id'])
    op.create_index('ix_family_shares_to_id', 'family_shares', ['to_id'])
    op.create_table('family_list_items',
        sa.Column('id', ID, primary_key=True), FAMILY(), sa.Column('name', sa.String(80), nullable=False), sa.Column('amount', sa.String(30), nullable=False),
        sa.Column('checked', sa.Boolean, nullable=False), USER('added_by', True, 'SET NULL'), USER('checked_by', True, 'SET NULL'),
        sa.Column('created_at', sa.DateTime, nullable=False), sa.Column('updated_at', sa.DateTime, nullable=False))
    op.create_index('ix_family_list_items_family_id', 'family_list_items', ['family_id'])
    op.create_index('ix_family_list_items_added_by', 'family_list_items', ['added_by'])
    op.create_table('family_meals',
        sa.Column('id', ID, primary_key=True), FAMILY(), sa.Column('day', sa.String(10), nullable=False), sa.Column('slot', sa.String(9), nullable=False),
        sa.Column('title', sa.String(80), nullable=False), sa.Column('ingredients', sa.JSON, nullable=False), USER('cook_id', True, 'SET NULL'),
        USER('created_by', True, 'SET NULL'), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_index('ix_family_meals_day', 'family_meals', ['family_id', 'day'])
    op.create_index('ix_family_meals_created_by', 'family_meals', ['created_by'])
    op.create_table('family_codes',
        sa.Column('code_hash', sa.String(64), primary_key=True), USER('child_id'), USER('created_by'),
        sa.Column('expires_at', sa.DateTime, nullable=False), sa.Column('used_at', sa.DateTime, nullable=True))
    op.create_index('ix_family_codes_child_id', 'family_codes', ['child_id'])


def downgrade() -> None:
    for table in ('family_codes', 'family_meals', 'family_list_items', 'family_shares', 'family_invites', 'family_members', 'families'):
        op.drop_table(table)

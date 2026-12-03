"""Sign in with Google (Phase 14): which Google address a linked sign-in belongs to, and when it was last used.

Revision ID: 0040
Revises: 0039
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0040'
down_revision: Union[str, None] = '0039'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('auth_identities', sa.Column('email', sa.String(length=254), nullable=True))
    op.add_column('auth_identities', sa.Column('last_used_at', sa.DateTime(), nullable=True))
    op.create_index('ix_auth_identities_user_id', 'auth_identities', ['user_id'])


def downgrade() -> None:
    op.drop_index('ix_auth_identities_user_id', table_name='auth_identities')
    op.drop_column('auth_identities', 'last_used_at')
    op.drop_column('auth_identities', 'email')

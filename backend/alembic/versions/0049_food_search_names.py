"""food search names: cornflakes typed as one word reaches the catalog's "corn flakes"

The search still looks for the typed word too. Existing rows are left alone; downgrade removes only the rows this revision added.
(Toned milk, double toned milk and makhana are standard foods: scripts/seed_standard_recipes.py adds them.)

Revision ID: 0049
Revises: 0048
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0049'
down_revision: Union[str, None] = '0048'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SYNONYMS = {'cornflakes': 'corn flakes', 'cornflake': 'corn flakes', 'cornflex': 'corn flakes'}


def upgrade() -> None:
    bind = op.get_bind()
    have = {row[0] for row in bind.execute(sa.text('SELECT term FROM search_synonyms'))}
    for term, canonical in SYNONYMS.items():
        if term not in have:
            bind.execute(sa.text('INSERT INTO search_synonyms (term, canonical) VALUES (:t, :c)'), {'t': term, 'c': canonical})


def downgrade() -> None:
    op.get_bind().execute(sa.text('DELETE FROM search_synonyms WHERE term IN :terms').bindparams(sa.bindparam('terms', expanding=True)),
                          {'terms': list(SYNONYMS)})

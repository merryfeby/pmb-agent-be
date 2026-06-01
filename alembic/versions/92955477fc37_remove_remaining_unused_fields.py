"""remove remaining unused fields

Revision ID: 92955477fc37
Revises: d27581b4bd6d
Create Date: 2026-06-01 01:23:39.430240

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '92955477fc37'
down_revision: Union[str, Sequence[str], None] = 'd27581b4bd6d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

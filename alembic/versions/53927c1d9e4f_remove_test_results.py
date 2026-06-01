"""remove test_results

Revision ID: 53927c1d9e4f
Revises: 5266e3cf1b33
Create Date: 2026-05-31 03:26:34.702145

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '53927c1d9e4f'
down_revision: Union[str, Sequence[str], None] = '5266e3cf1b33'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

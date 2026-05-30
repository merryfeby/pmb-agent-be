
"""final sync

Revision ID: a6e25ff5e991
Revises: 9e97d0e797c6
Create Date: 2026-05-30 23:59:06.074729

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a6e25ff5e991'
down_revision: Union[str, Sequence[str], None] = '9e97d0e797c6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass

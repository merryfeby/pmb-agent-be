"""remove system_logs

Revision ID: 5266e3cf1b33
Revises: f6cc6aa3bb93
Create Date: 2026-05-31 01:14:00.335995

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '5266e3cf1b33'
down_revision: Union[str, Sequence[str], None] = 'f6cc6aa3bb93'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

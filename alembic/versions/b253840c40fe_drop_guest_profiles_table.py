"""drop guest_profiles table

Revision ID: b253840c40fe
Revises: ebe6cab4be59
Create Date: 2026-07-06 14:58:18.624270

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b253840c40fe'
down_revision: Union[str, Sequence[str], None] = 'ebe6cab4be59'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.drop_table('guest_profiles')


def downgrade() -> None:
    op.create_table('guest_profiles',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('guest_id', sa.UUID(), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=True),
    sa.Column('name', sa.String(length=150), nullable=True),
    sa.Column('phone', sa.String(length=50), nullable=True),
    sa.Column('city', sa.String(), nullable=True),
    sa.Column('origin_institution', sa.String(), nullable=True),
    sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('guest_id')
    )
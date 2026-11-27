"""add optional location to devices

Revision ID: da0512085b20
Revises: 33f70dcdecb0
Create Date: 2026-11-27 04:11:20.049771

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'da0512085b20'
down_revision: Union[str, Sequence[str], None] = '33f70dcdecb0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("devices", sa.Column("location", sa.String(length=255), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("devices", "location")

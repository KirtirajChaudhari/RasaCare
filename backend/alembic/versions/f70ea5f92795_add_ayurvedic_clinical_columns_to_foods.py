"""Add ayurvedic clinical columns to foods

Revision ID: f70ea5f92795
Revises: dece47b31cc6
Create Date: 2026-02-28 09:30:06.560383

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f70ea5f92795'
down_revision: Union[str, Sequence[str], None] = 'dece47b31cc6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass

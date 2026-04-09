"""add_clinical_nutrients

Revision ID: a1b2c3d4e5f6
Revises: f70ea5f92795
Create Date: 2026-04-08 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'f70ea5f92795'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('foods', sa.Column('sodium_mg', sa.Float(), nullable=True))
    op.add_column('foods', sa.Column('potassium_mg', sa.Float(), nullable=True))
    op.add_column('foods', sa.Column('phosphorus_mg', sa.Float(), nullable=True))
    op.add_column('foods', sa.Column('calcium_mg', sa.Float(), nullable=True))
    op.add_column('foods', sa.Column('iron_mg', sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column('foods', 'iron_mg')
    op.drop_column('foods', 'calcium_mg')
    op.drop_column('foods', 'phosphorus_mg')
    op.drop_column('foods', 'potassium_mg')
    op.drop_column('foods', 'sodium_mg')

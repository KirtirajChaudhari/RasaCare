"""Add last_visit column to patients

Revision ID: 2ccf3a61d4f0
Revises: 9d2c6f0a8b11
Create Date: 2026-02-13 19:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision: str = "2ccf3a61d4f0"
down_revision: Union[str, Sequence[str], None] = "9d2c6f0a8b11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if "patients" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("patients")}
        if "last_visit" not in columns:
            op.add_column("patients", sa.Column("last_visit", sa.DateTime(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if "patients" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("patients")}
        if "last_visit" in columns:
            op.drop_column("patients", "last_visit")

"""Create herbs table

Revision ID: 7b2f9e3c1a4d
Revises: 1f0c0bb7f6f8
Create Date: 2026-02-13 14:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "7b2f9e3c1a4d"
down_revision: Union[str, Sequence[str], None] = "1f0c0bb7f6f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")

    op.create_table(
        "herbs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("link", sa.Text(), nullable=True),
        sa.Column("preview", sa.Text(), nullable=True),
        sa.Column("rasa", postgresql.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'::text[]")),
        sa.Column("guna", postgresql.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'::text[]")),
        sa.Column("virya", sa.Text(), nullable=True),
        sa.Column("vipaka", sa.Text(), nullable=True),
        sa.Column("pacify", postgresql.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'::text[]")),
        sa.Column("aggravate", postgresql.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'::text[]")),
        sa.Column("tridosha", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("prabhav", postgresql.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'::text[]")),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_herbs_name", "herbs", ["name"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_herbs_name", table_name="herbs")
    op.drop_table("herbs")
"""Add doctor_profiles table and patient profile timeline fields

Revision ID: 9d2c6f0a8b11
Revises: 7b2f9e3c1a4d
Create Date: 2026-02-13 18:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "9d2c6f0a8b11"
down_revision: Union[str, Sequence[str], None] = "7b2f9e3c1a4d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    table_names = inspector.get_table_names()

    if "doctor_profiles" not in table_names:
        op.create_table(
            "doctor_profiles",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("gender", sa.String(), nullable=True),
            sa.Column("contact_details", sa.String(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True, server_default=sa.text("now()")),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("user_id"),
        )

    if "patients" in table_names:
        patient_columns = {c["name"] for c in inspector.get_columns("patients")}
        if "dob" not in patient_columns:
            op.add_column("patients", sa.Column("dob", sa.Date(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    table_names = inspector.get_table_names()

    if "patients" in table_names:
        patient_columns = {c["name"] for c in inspector.get_columns("patients")}
        if "dob" in patient_columns:
            op.drop_column("patients", "dob")

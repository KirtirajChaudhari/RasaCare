"""Add patient linking columns and metadata

Revision ID: 1f0c0bb7f6f8
Revises: 0bb164236dc5
Create Date: 2026-02-12 12:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "1f0c0bb7f6f8"
down_revision: Union[str, Sequence[str], None] = "0bb164236dc5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with patient code + metadata columns."""
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")

    op.alter_column(
        "patients",
        "doctor_id",
        existing_type=postgresql.UUID(),
        nullable=True,
    )

    op.add_column("patients", sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("patients", sa.Column("phone", sa.String(), nullable=True))
    op.add_column("patients", sa.Column("patient_code", sa.String(), nullable=True))
    op.add_column(
        "patients",
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.add_column(
        "patients",
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )

    op.create_foreign_key(
        "patients_user_id_fkey",
        "patients",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.execute(
        """
        UPDATE patients
        SET user_id = gen_random_uuid()
        WHERE user_id IS NULL
        """
    )

    op.execute(
        """
        WITH ranked AS (
            SELECT id, ROW_NUMBER() OVER (ORDER BY id) AS rn
            FROM patients
        )
        UPDATE patients AS p
        SET phone = COALESCE(phone, CONCAT('+100', LPAD(rn::text, 8, '0'))),
            patient_code = COALESCE(patient_code, CONCAT('RC-', LPAD((100000 + rn)::text, 6, '0')))
        FROM ranked
        WHERE p.id = ranked.id;
        """
    )

    op.alter_column("patients", "user_id", existing_type=postgresql.UUID(), nullable=False)
    op.alter_column("patients", "phone", existing_type=sa.String(), nullable=False)
    op.alter_column("patients", "patient_code", existing_type=sa.String(), nullable=False)

    op.create_unique_constraint("uq_patients_user_id", "patients", ["user_id"])
    op.create_index("ix_patients_phone", "patients", ["phone"], unique=True)
    op.create_index("ix_patients_patient_code", "patients", ["patient_code"], unique=True)


def downgrade() -> None:
    """Revert patient linking columns."""
    op.drop_index("ix_patients_patient_code", table_name="patients")
    op.drop_index("ix_patients_phone", table_name="patients")
    op.drop_constraint("uq_patients_user_id", "patients", type_="unique")
    op.drop_constraint("patients_user_id_fkey", "patients", type_="foreignkey")
    op.drop_column("patients", "updated_at")
    op.drop_column("patients", "created_at")
    op.drop_column("patients", "patient_code")
    op.drop_column("patients", "phone")
    op.drop_column("patients", "user_id")

    op.alter_column(
        "patients",
        "doctor_id",
        existing_type=postgresql.UUID(),
        nullable=False,
    )

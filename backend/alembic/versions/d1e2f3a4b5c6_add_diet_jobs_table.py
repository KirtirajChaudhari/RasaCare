"""add_diet_jobs_table

Revision ID: d1e2f3a4b5c6
Revises: c3a7d9e1b2f4
Create Date: 2026-05-23
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "d1e2f3a4b5c6"
down_revision = "c3a7d9e1b2f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "diet_jobs",
        sa.Column("id",         UUID(as_uuid=True), primary_key=True),
        sa.Column("patient_id", UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("doctor_id",  UUID(as_uuid=True), sa.ForeignKey("users.id"),    nullable=False),
        sa.Column("status",
                  sa.Enum("pending", "running", "complete", "failed", name="dietjobstatus"),
                  nullable=False, server_default="pending"),
        sa.Column("result",     sa.JSON,   nullable=True),
        sa.Column("error",      sa.Text,   nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_diet_jobs_patient_id", "diet_jobs", ["patient_id"])


def downgrade() -> None:
    op.drop_index("ix_diet_jobs_patient_id", table_name="diet_jobs")
    op.drop_table("diet_jobs")
    op.execute("DROP TYPE IF EXISTS dietjobstatus")

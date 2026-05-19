"""add_medical_conditions

Revision ID: ff88b1a438a0
Revises: a1b2c3d4e5f6
Create Date: 2026-05-18 14:41:25.570272

Scope
-----
• patients.medical_conditions — already TEXT[] in DB; just adds IF NOT EXISTS guard.
• patients.food_restrictions  — JSON → TEXT[] via two-step temp-column approach
  (PostgreSQL forbids subqueries in ALTER TABLE USING; correlated UPDATE is fine).
• patients.dietary_preference — custom ENUM → Text (backward-compatible widening).
"""
from typing import Sequence, Union

from alembic import op

revision: str = 'ff88b1a438a0'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. medical_conditions: already TEXT[] in DB — idempotent guard only.
    op.execute("ALTER TABLE patients ADD COLUMN IF NOT EXISTS medical_conditions TEXT[]")

    # 2. food_restrictions JSON → TEXT[]
    #    ALTER TABLE ... USING disallows subqueries; correlated UPDATE does not.
    op.execute("ALTER TABLE patients ADD COLUMN IF NOT EXISTS _food_restr_tmp TEXT[]")
    op.execute("""
        UPDATE patients
        SET _food_restr_tmp = (
            SELECT array_agg(t.elem)
            FROM json_array_elements_text(food_restrictions) AS t(elem)
        )
        WHERE food_restrictions IS NOT NULL
          AND json_typeof(food_restrictions) = 'array'
    """)
    op.execute("ALTER TABLE patients DROP COLUMN food_restrictions")
    op.execute("ALTER TABLE patients RENAME COLUMN _food_restr_tmp TO food_restrictions")

    # 3. dietary_preference: ENUM → Text (simple widening cast).
    op.execute("""
        ALTER TABLE patients
        ALTER COLUMN dietary_preference TYPE TEXT
        USING dietary_preference::TEXT
    """)
    op.execute("DROP TYPE IF EXISTS dietarypreference")


def downgrade() -> None:
    # Reverse food_restrictions TEXT[] → JSON (lossy, values become a JSON array).
    op.execute("ALTER TABLE patients ADD COLUMN IF NOT EXISTS _food_restr_json JSON")
    op.execute("""
        UPDATE patients
        SET _food_restr_json = to_json(food_restrictions)
        WHERE food_restrictions IS NOT NULL
    """)
    op.execute("ALTER TABLE patients DROP COLUMN food_restrictions")
    op.execute("ALTER TABLE patients RENAME COLUMN _food_restr_json TO food_restrictions")

    # Drop medical_conditions on rollback.
    op.execute("ALTER TABLE patients DROP COLUMN IF EXISTS medical_conditions")

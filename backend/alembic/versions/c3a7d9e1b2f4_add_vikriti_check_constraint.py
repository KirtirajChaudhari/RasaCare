"""add_vikriti_check_constraint

Revision ID: c3a7d9e1b2f4
Revises: ff88b1a438a0
Create Date: 2026-05-22

Scope
-----
• Normalize any existing free-text patients.vikriti values to canonical
  hyphen-titlecase form (Vata, Pitta, Kapha, Vata-Pitta, Vata-Kapha,
  Pitta-Kapha, Tridosha, Sama). Unrecognized values → NULL.
• Add CHECK constraint enforcing the allowed value set.

Vikriti drives clinical diet scoring when set; Prakriti remains the
constitutional baseline used for KG aggravation/benefit lookups and
audit context. See app/services/diet/generator.py:_resolve_active_driver.
"""
from typing import Sequence, Union

from alembic import op


revision: str = 'c3a7d9e1b2f4'
down_revision: Union[str, Sequence[str], None] = 'ff88b1a438a0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_NORMALIZE_SQL = """
UPDATE patients SET vikriti =
  CASE LOWER(TRIM(vikriti))
    WHEN 'vata'          THEN 'Vata'
    WHEN 'pitta'         THEN 'Pitta'
    WHEN 'kapha'         THEN 'Kapha'
    WHEN 'vata-pitta'    THEN 'Vata-Pitta'
    WHEN 'pitta-vata'    THEN 'Vata-Pitta'
    WHEN 'vata pitta'    THEN 'Vata-Pitta'
    WHEN 'vata-kapha'    THEN 'Vata-Kapha'
    WHEN 'kapha-vata'    THEN 'Vata-Kapha'
    WHEN 'vata kapha'    THEN 'Vata-Kapha'
    WHEN 'pitta-kapha'   THEN 'Pitta-Kapha'
    WHEN 'kapha-pitta'   THEN 'Pitta-Kapha'
    WHEN 'pitta kapha'   THEN 'Pitta-Kapha'
    WHEN 'tridosha'      THEN 'Tridosha'
    WHEN 'tridoshic'     THEN 'Tridosha'
    WHEN 'sama'          THEN 'Sama'
    WHEN 'balanced'      THEN 'Sama'
    WHEN ''              THEN NULL
    WHEN 'not set'       THEN NULL
    WHEN 'none'          THEN NULL
    WHEN 'n/a'           THEN NULL
    ELSE NULL
  END
WHERE vikriti IS NOT NULL
"""

_ADD_CHECK_SQL = """
ALTER TABLE patients
ADD CONSTRAINT vikriti_valid_values
CHECK (vikriti IS NULL OR vikriti IN (
  'Vata', 'Pitta', 'Kapha',
  'Vata-Pitta', 'Vata-Kapha', 'Pitta-Kapha',
  'Tridosha', 'Sama'
))
"""


def upgrade() -> None:
    op.execute(_NORMALIZE_SQL)
    op.execute("ALTER TABLE patients DROP CONSTRAINT IF EXISTS vikriti_valid_values")
    op.execute(_ADD_CHECK_SQL)


def downgrade() -> None:
    op.execute("ALTER TABLE patients DROP CONSTRAINT IF EXISTS vikriti_valid_values")

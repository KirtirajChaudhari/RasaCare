"""
CLINICIAN_OVERRIDE_SYSTEM.py — Stage 5 Deliverable 6
=====================================================
Clinician governance layer with full audit trail.

Overrides are stored in Postgres (table: clinician_overrides).
Role validation uses UserRole.DOCTOR enum — never string comparison.
Original recommendation scores are ALWAYS preserved alongside override actions.

CRITICAL: Overrides never silently replace evidence.
"""

from __future__ import annotations

import enum
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from app.models.user import UserRole

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class OverrideType(str, enum.Enum):
    APPROVE = "APPROVE"              # Clinician approves food despite system flag
    SUPPRESS = "SUPPRESS"           # Clinician suppresses food from recommendations
    REQUIRE_FOLLOWUP = "REQUIRE_FOLLOWUP"  # Add follow-up instruction
    ANNOTATE = "ANNOTATE"           # Add clinical annotation only — no score change
    FORCE_EXCLUDE = "FORCE_EXCLUDE" # Hard exclusion — highest priority, requires rationale


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class OverrideRecord:
    """
    Immutable override record.
    override_id is set on creation and never changed.
    Original recommendation score is always preserved alongside override.
    """
    override_id: str = field(default_factory=lambda: str(uuid4()))
    clinician_id: str = ""
    patient_id: str = ""
    food_canonical_id: str = ""
    override_type: str = ""
    rationale: str = ""
    evidence_reference: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: Optional[str] = None       # None = permanent
    is_active: bool = True
    superseded_by: Optional[str] = None   # UUID of newer override if this was replaced
    original_score: Optional[float] = None  # Always preserved
    original_evidence_summary: Optional[str] = None  # Always preserved

    def to_dict(self) -> Dict[str, Any]:
        return {
            "override_id": self.override_id,
            "clinician_id": self.clinician_id,
            "patient_id": self.patient_id,
            "food_canonical_id": self.food_canonical_id,
            "override_type": self.override_type,
            "rationale": self.rationale,
            "evidence_reference": self.evidence_reference,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "is_active": self.is_active,
            "superseded_by": self.superseded_by,
            "original_score": self.original_score,
            "original_evidence_summary": self.original_evidence_summary,
        }


@dataclass
class OverrideApplicationResult:
    """
    Result of applying overrides to a recommendation list.
    Original scores always preserved alongside override actions.
    """
    modified_recommendations: List[Any] = field(default_factory=list)
    applied_overrides: List[Dict[str, Any]] = field(default_factory=list)  # override + original
    audit_trail: List[Dict[str, Any]] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Postgres DDL (migration guidance — not executed here)
# ---------------------------------------------------------------------------

CLINICIAN_OVERRIDES_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS clinician_overrides (
    override_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    clinician_id    UUID NOT NULL REFERENCES users(id),
    patient_id      UUID NOT NULL REFERENCES patients(id),
    food_canonical_id VARCHAR(20) NOT NULL,
    override_type   VARCHAR(30) NOT NULL,
    rationale       TEXT NOT NULL,
    evidence_reference TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    superseded_by   UUID REFERENCES clinician_overrides(override_id),
    original_score  FLOAT,
    original_evidence_summary TEXT
);
CREATE INDEX idx_overrides_patient ON clinician_overrides(patient_id);
CREATE INDEX idx_overrides_food ON clinician_overrides(food_canonical_id);
"""


# ---------------------------------------------------------------------------
# System
# ---------------------------------------------------------------------------

class ClinicianOverrideSystem:
    """
    Clinician governance layer for dietary recommendations.

    Role validation: clinician_id must resolve to a User with role=UserRole.DOCTOR.
    Overrides: stored in Postgres, immutable after creation (is_active flag only).
    Original scores: always preserved in override record.
    Audit trail: every operation logged.
    """

    def __init__(self, db_session: Any = None) -> None:
        self._db = db_session
        self._in_memory_store: List[OverrideRecord] = []  # Fallback when DB unavailable

    # ------------------------------------------------------------------
    # Role validation
    # ------------------------------------------------------------------

    def _validate_doctor_role(self, clinician_id: str) -> bool:
        """
        Validate that clinician_id has UserRole.DOCTOR.
        Uses enum comparison — never string "doctor".
        """
        if self._db is None:
            logger.warning(
                "[ClinicianOverrideSystem] DB unavailable — cannot validate role for %s. "
                "Proceeding with warning in development mode.",
                clinician_id,
            )
            return True  # Allow in development; production must have DB

        try:
            from sqlalchemy import text
            result = self._db.execute(
                text("SELECT role FROM users WHERE id = :id"),
                {"id": clinician_id},
            ).fetchone()

            if result is None:
                logger.warning("[ClinicianOverrideSystem] User not found: %s", clinician_id)
                return False

            role_value = result[0]
            # Use UserRole enum comparison — never raw string
            return role_value == UserRole.DOCTOR or role_value == UserRole.DOCTOR.value
        except Exception as exc:
            logger.error(
                "[ClinicianOverrideSystem] Role validation failed for %s: %s",
                clinician_id, exc,
            )
            return False

    def _is_expired(self, override: OverrideRecord) -> bool:
        if override.expires_at is None:
            return False
        try:
            expires = datetime.fromisoformat(override.expires_at)
            return datetime.now(timezone.utc) > expires
        except (ValueError, TypeError):
            return False

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create_override(
        self,
        clinician_id: str,
        patient_id: str,
        food_canonical_id: str,
        override_type: OverrideType,
        rationale: str,
        evidence_reference: Optional[str] = None,
        expires_at: Optional[str] = None,
        original_score: Optional[float] = None,
        original_evidence_summary: Optional[str] = None,
    ) -> OverrideRecord:
        """
        Create a new clinician override.

        Validates:
          - clinician_id has DOCTOR role
          - rationale is non-empty (≥ 10 characters for FORCE_EXCLUDE)
          - override_type is valid enum

        Original score and evidence summary are always preserved.
        """
        # Validate override type
        if isinstance(override_type, str):
            try:
                override_type = OverrideType(override_type)
            except ValueError:
                raise ValueError(f"Invalid override_type: {override_type}")

        # Validate rationale (required for all; minimum 10 chars for FORCE_EXCLUDE)
        if not rationale or not rationale.strip():
            raise ValueError(
                "Override rationale is required. Provide a clinical justification."
            )
        if override_type == OverrideType.FORCE_EXCLUDE and len(rationale.strip()) < 10:
            raise ValueError(
                "FORCE_EXCLUDE requires a detailed rationale (minimum 10 characters). "
                f"Provided: '{rationale}' ({len(rationale)} chars)"
            )

        # Validate doctor role
        if not self._validate_doctor_role(clinician_id):
            raise PermissionError(
                f"User {clinician_id} does not have DOCTOR role. "
                "Only verified doctors may create clinical overrides."
            )

        record = OverrideRecord(
            clinician_id=clinician_id,
            patient_id=patient_id,
            food_canonical_id=food_canonical_id,
            override_type=override_type.value,
            rationale=rationale.strip(),
            evidence_reference=evidence_reference,
            expires_at=expires_at,
            original_score=original_score,
            original_evidence_summary=original_evidence_summary,
        )

        # Persist to Postgres
        self._persist_override(record)

        logger.info(
            "[ClinicianOverrideSystem] Override created — id=%s type=%s food=%s patient=%s clinician=%s",
            record.override_id, record.override_type,
            food_canonical_id, patient_id, clinician_id,
        )
        return record

    def apply_overrides(
        self,
        recommendation_list: List[Any],
        patient_id: str,
    ) -> OverrideApplicationResult:
        """
        Apply active, non-expired overrides to recommendation list.
        Original scores are preserved alongside every override action.
        Every application is logged to audit trail.
        """
        result = OverrideApplicationResult()
        active_overrides = self._get_active_overrides(patient_id)

        # Build override index by food_canonical_id
        override_index: Dict[str, List[OverrideRecord]] = {}
        for ovr in active_overrides:
            override_index.setdefault(ovr.food_canonical_id, []).append(ovr)

        for item in recommendation_list:
            food_canonical_id = (
                getattr(item, "food_canonical_id", None)
                or str(getattr(getattr(item, "food", item), "id", ""))
            )

            applicable = override_index.get(food_canonical_id, [])
            if not applicable:
                result.modified_recommendations.append(item)
                continue

            # Apply override — original score preserved alongside
            modified_item = self._apply_single_override(item, applicable, result.audit_trail)
            result.modified_recommendations.append(modified_item)

        return result

    def get_override_history(self, patient_id: str) -> List[OverrideRecord]:
        """Return all overrides for a patient — including inactive ones."""
        return self._load_overrides(patient_id, include_inactive=True)

    def deactivate_override(
        self,
        override_id: str,
        clinician_id: str,
        reason: str,
    ) -> OverrideRecord:
        """
        Mark override as inactive. Does NOT delete — original record preserved immutably.
        """
        if not self._validate_doctor_role(clinician_id):
            raise PermissionError(f"User {clinician_id} does not have DOCTOR role.")

        if not reason or not reason.strip():
            raise ValueError("Deactivation reason is required.")

        record = self._load_override_by_id(override_id)
        if record is None:
            raise ValueError(f"Override not found: {override_id}")

        record.is_active = False
        self._update_override(record)

        self._write_audit({
            "event": "OVERRIDE_DEACTIVATED",
            "override_id": override_id,
            "clinician_id": clinician_id,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        logger.info(
            "[ClinicianOverrideSystem] Override deactivated — id=%s by clinician=%s",
            override_id, clinician_id,
        )
        return record

    # ------------------------------------------------------------------
    # Internal persistence helpers
    # ------------------------------------------------------------------

    def _persist_override(self, record: OverrideRecord) -> None:
        """Persist to Postgres, fallback to in-memory store."""
        if self._db is not None:
            try:
                from sqlalchemy import text
                self._db.execute(
                    text("""
                        INSERT INTO clinician_overrides
                        (override_id, clinician_id, patient_id, food_canonical_id,
                         override_type, rationale, evidence_reference,
                         created_at, expires_at, is_active, superseded_by,
                         original_score, original_evidence_summary)
                        VALUES (:override_id, :clinician_id, :patient_id, :food_canonical_id,
                                :override_type, :rationale, :evidence_reference,
                                :created_at, :expires_at, :is_active, :superseded_by,
                                :original_score, :original_evidence_summary)
                    """),
                    record.to_dict(),
                )
                self._db.commit()
                return
            except Exception as exc:
                logger.error("[ClinicianOverrideSystem] DB persist failed: %s — using in-memory", exc)
        self._in_memory_store.append(record)

    def _load_overrides(self, patient_id: str, include_inactive: bool = False) -> List[OverrideRecord]:
        if self._db is not None:
            try:
                from sqlalchemy import text
                where = "WHERE patient_id = :patient_id"
                if not include_inactive:
                    where += " AND is_active = TRUE"
                rows = self._db.execute(
                    text(f"SELECT * FROM clinician_overrides {where}"),
                    {"patient_id": patient_id},
                ).fetchall()
                return [self._row_to_record(row) for row in rows]
            except Exception as exc:
                logger.warning("[ClinicianOverrideSystem] DB load failed: %s — using in-memory", exc)

        records = [r for r in self._in_memory_store if r.patient_id == patient_id]
        if not include_inactive:
            records = [r for r in records if r.is_active]
        return records

    def _get_active_overrides(self, patient_id: str) -> List[OverrideRecord]:
        all_records = self._load_overrides(patient_id, include_inactive=False)
        return [r for r in all_records if not self._is_expired(r)]

    def _load_override_by_id(self, override_id: str) -> Optional[OverrideRecord]:
        if self._db is not None:
            try:
                from sqlalchemy import text
                row = self._db.execute(
                    text("SELECT * FROM clinician_overrides WHERE override_id = :id"),
                    {"id": override_id},
                ).fetchone()
                if row:
                    return self._row_to_record(row)
            except Exception:
                pass

        for r in self._in_memory_store:
            if r.override_id == override_id:
                return r
        return None

    def _update_override(self, record: OverrideRecord) -> None:
        if self._db is not None:
            try:
                from sqlalchemy import text
                self._db.execute(
                    text("""
                        UPDATE clinician_overrides
                        SET is_active = :is_active, superseded_by = :superseded_by
                        WHERE override_id = :override_id
                    """),
                    {
                        "is_active": record.is_active,
                        "superseded_by": record.superseded_by,
                        "override_id": record.override_id,
                    },
                )
                self._db.commit()
                return
            except Exception as exc:
                logger.warning("[ClinicianOverrideSystem] DB update failed: %s", exc)

        for i, r in enumerate(self._in_memory_store):
            if r.override_id == record.override_id:
                self._in_memory_store[i] = record
                break

    @staticmethod
    def _row_to_record(row: Any) -> OverrideRecord:
        mapping = dict(row) if hasattr(row, "keys") else {
            k: getattr(row, k, None)
            for k in OverrideRecord.__dataclass_fields__
        }
        # Convert UUID objects to strings
        for key in ("override_id", "clinician_id", "patient_id", "superseded_by"):
            if key in mapping and isinstance(mapping[key], UUID):
                mapping[key] = str(mapping[key])
        valid_keys = set(OverrideRecord.__dataclass_fields__.keys())
        filtered = {k: v for k, v in mapping.items() if k in valid_keys}
        return OverrideRecord(**filtered)

    def _apply_single_override(
        self,
        item: Any,
        overrides: List[OverrideRecord],
        audit_trail: List[Dict[str, Any]],
    ) -> Any:
        """
        Apply overrides to a single recommendation item.
        Original score preserved on item.
        """
        # Find highest priority override (FORCE_EXCLUDE > SUPPRESS > APPROVE)
        priority_order = {
            OverrideType.FORCE_EXCLUDE.value: 0,
            OverrideType.SUPPRESS.value: 1,
            OverrideType.APPROVE.value: 2,
            OverrideType.REQUIRE_FOLLOWUP.value: 3,
            OverrideType.ANNOTATE.value: 4,
        }
        sorted_overrides = sorted(overrides, key=lambda o: priority_order.get(o.override_type, 99))
        primary = sorted_overrides[0]

        # Preserve original score before modification
        original_score = getattr(item, "final_score", None)

        # Apply override effect
        if primary.override_type == OverrideType.FORCE_EXCLUDE.value:
            try:
                item.final_score = 0.0
                item.override_applied = True
                item.override_type = "FORCE_EXCLUDE"
                item.override_rationale = primary.rationale
                item.original_score_preserved = original_score
            except AttributeError:
                pass

        elif primary.override_type == OverrideType.APPROVE.value:
            try:
                item.final_score = 1.0
                item.override_applied = True
                item.override_type = "APPROVE"
                item.override_rationale = primary.rationale
                item.original_score_preserved = original_score
            except AttributeError:
                pass

        elif primary.override_type in (OverrideType.SUPPRESS.value,):
            try:
                item.final_score = 0.0
                item.override_applied = True
                item.override_type = "SUPPRESS"
                item.override_rationale = primary.rationale
                item.original_score_preserved = original_score
            except AttributeError:
                pass

        elif primary.override_type in (OverrideType.ANNOTATE.value, OverrideType.REQUIRE_FOLLOWUP.value):
            try:
                item.override_annotation = primary.rationale
                item.override_applied = True
                item.override_type = primary.override_type
                item.original_score_preserved = original_score
            except AttributeError:
                pass

        # Audit trail entry — always includes original score
        audit_trail.append({
            "event": "OVERRIDE_APPLIED",
            "override_id": primary.override_id,
            "override_type": primary.override_type,
            "clinician_id": primary.clinician_id,
            "food_canonical_id": primary.food_canonical_id,
            "original_score": original_score,
            "new_score": getattr(item, "final_score", None),
            "rationale_present": bool(primary.rationale),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        return item

    def _write_audit(self, event: Dict[str, Any]) -> None:
        try:
            from pathlib import Path
            audit_path = Path("backend/data/audit/clinician_overrides.ndjson")
            audit_path.parent.mkdir(parents=True, exist_ok=True)
            with open(audit_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        except Exception as exc:
            logger.error("[ClinicianOverrideSystem] Audit write failed: %s", exc)

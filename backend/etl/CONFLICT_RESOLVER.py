"""
Contradiction detection and resolution — Layer 2 of the ETL pipeline.

Detects conflicts between records that share the same canonical entity
(same canonical_id) but disagree on field values. Primary use case:
resolving the 833+ contradictory (food, dosha) pairs in dosha_food_rules.csv.

Resolution strategies (in priority order):
  1. DEFER_TO_HIGHER_TIER — higher source_tier wins (Tier 1 > 2 > 3)
  2. DEFER_TO_CLASSICAL — classical_text beats all non-classical sources
  3. DEFER_TO_MAJORITY — majority vote when same-tier conflict exists
  4. MARK_DISPUTED — no resolution possible; edge marked disputed=True

All conflicts and resolutions are written to an immutable NDJSON audit log.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from backend.etl.PROVENANCE_ENRICHER import ProvenanceRecord


# ---------------------------------------------------------------------------
# Conflict taxonomy
# ---------------------------------------------------------------------------

class ConflictType(str, Enum):
    MACRO   = "MACRO"    # Contradictory macro nutrient values
    RASA    = "RASA"     # Contradictory rasa (taste) classification
    VIRYA   = "VIRYA"    # Contradictory virya (potency)
    DOSHA   = "DOSHA"    # Contradictory dosha effect (Aggravates vs Pacifies)
    ENTITY  = "ENTITY"   # Same canonical_id mapped to different entity types
    UNIT    = "UNIT"     # kJ vs kcal confusion; g vs mg confusion
    PROP    = "PROP"     # Generic property conflict


class ResolutionStrategy(str, Enum):
    DEFER_TO_HIGHER_TIER  = "DEFER_TO_HIGHER_TIER"
    DEFER_TO_CLASSICAL    = "DEFER_TO_CLASSICAL"
    DEFER_TO_MAJORITY     = "DEFER_TO_MAJORITY"
    MARK_DISPUTED         = "MARK_DISPUTED"
    NO_CONFLICT           = "NO_CONFLICT"


class ResolutionStatus(str, Enum):
    RESOLVED  = "resolved"
    DISPUTED  = "disputed"
    DEFERRED  = "deferred"   # Resolution pending clinician review


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ConflictRecord:
    conflict_id: str
    conflict_type: ConflictType
    canonical_id: str
    field_name: str
    values: list[Any]               # All observed values for this field
    source_tiers: list[int]         # Corresponding source tiers
    source_names: list[str]
    source_types: list[str]
    confidence_scores: list[float]
    detected_at: str = field(default_factory=lambda: _utcnow())

    def is_dosha_flip(self) -> bool:
        """True if conflict is specifically Aggravates vs Pacifies."""
        if self.conflict_type != ConflictType.DOSHA:
            return False
        vals = {str(v).lower() for v in self.values}
        return bool(
            vals & {"aggravates", "increases", "vitiate"}
            and vals & {"pacifies", "reduces", "decreases", "balances"}
        )


@dataclass
class ResolutionResult:
    conflict: ConflictRecord
    strategy: ResolutionStrategy
    status: ResolutionStatus
    winning_value: Any
    winning_source_name: str
    winning_source_tier: int
    winning_confidence: float
    losing_records_count: int
    resolution_reasoning: str
    resolved_at: str = field(default_factory=lambda: _utcnow())
    requires_clinician_review: bool = False

    def to_audit_entry(self) -> dict[str, Any]:
        return {
            "conflict_id": self.conflict.conflict_id,
            "canonical_id": self.conflict.canonical_id,
            "field_name": self.conflict.field_name,
            "conflict_type": self.conflict.conflict_type.value,
            "strategy": self.strategy.value,
            "status": self.status.value,
            "winning_value": self.winning_value,
            "winning_source": self.winning_source_name,
            "winning_tier": self.winning_source_tier,
            "winning_confidence": self.winning_confidence,
            "all_values": self.conflict.values,
            "all_sources": self.conflict.source_names,
            "all_tiers": self.conflict.source_tiers,
            "reasoning": self.resolution_reasoning,
            "clinician_review": self.requires_clinician_review,
            "resolved_at": self.resolved_at,
        }


# ---------------------------------------------------------------------------
# Dosha-effect numeric encoding
# ---------------------------------------------------------------------------

def _dosha_effect_sign(value: str | float | None) -> float | None:
    """
    Normalize a dosha_effect value to -1.0 (pacifies) / 0.0 / +1.0 (aggravates).
    Returns None if unrecognized.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        v = float(value)
        if v < 0:
            return -1.0
        if v > 0:
            return 1.0
        return 0.0
    s = str(value).lower().strip()
    if s in {"pacifies", "reduces", "decreases", "balances", "balancing", "-1", "-1.0"}:
        return -1.0
    if s in {"aggravates", "increases", "vitiate", "imbalances", "+1", "1", "1.0"}:
        return 1.0
    if s in {"neutral", "none", "n/a", "no effect", "0", "0.0"}:
        return 0.0
    return None


# ---------------------------------------------------------------------------
# Conflict Resolver
# ---------------------------------------------------------------------------

class ConflictResolver:
    """
    Detects and resolves contradictions across enriched data records.

    Input: List of enriched rows (each row has '_provenance' and '_confidence')
    Output: ConflictReport with per-conflict ResolutionResults

    The resolver is stateless — same inputs always produce same outputs.
    """

    def __init__(
        self,
        audit_log_path: Path | None = None,
    ) -> None:
        _default = (
            Path(__file__).parent.parent / "data" / "audit" / "conflict_resolutions.ndjson"
        )
        self._audit_log = audit_log_path or _default
        self._conflict_counter = 0

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------

    def detect_conflicts(
        self,
        records: list[dict[str, Any]],
        group_field: str = "canonical_id",
        check_fields: list[str] | None = None,
    ) -> list[ConflictRecord]:
        """
        Detect conflicts among records sharing the same canonical_id.

        Args:
            records: Enriched rows (must have '_provenance' attached)
            group_field: Field to group by (default: canonical_id)
            check_fields: Which fields to check for contradictions
                          (default: rasa, virya, dosha_effect, energy_kcal)
        """
        if check_fields is None:
            check_fields = ["rasa", "virya", "dosha_effect", "energy_kcal",
                            "fat_g", "protein_g", "guna"]

        # Group records by canonical_id
        groups: dict[str, list[dict]] = {}
        for rec in records:
            key = rec.get(group_field, "")
            if key:
                groups.setdefault(key, []).append(rec)

        conflicts: list[ConflictRecord] = []
        for canonical_id, group_records in groups.items():
            if len(group_records) < 2:
                continue
            for field_name in check_fields:
                conflict = self._check_field_conflict(
                    canonical_id, field_name, group_records
                )
                if conflict:
                    conflicts.append(conflict)

        return conflicts

    def _check_field_conflict(
        self,
        canonical_id: str,
        field_name: str,
        records: list[dict[str, Any]],
    ) -> ConflictRecord | None:
        """Check if records disagree on the given field."""
        values, tiers, sources, source_types, confidences = [], [], [], [], []

        for rec in records:
            val = rec.get(field_name)
            if val is None or str(val).strip() == "":
                continue
            prov_dict = rec.get("_provenance", {})
            tier = prov_dict.get("source_tier", 3)
            source = prov_dict.get("source_name", "unknown")
            stype = prov_dict.get("source_type", "curated_dataset")
            conf = rec.get("_confidence", 0.5)

            values.append(val)
            tiers.append(tier)
            sources.append(source)
            source_types.append(stype)
            confidences.append(conf)

        if len(values) < 2:
            return None

        conflict_type = _classify_conflict_type(field_name)

        # For dosha_effect: check if signs contradict
        if conflict_type == ConflictType.DOSHA:
            signs = [_dosha_effect_sign(v) for v in values]
            unique_signs = {s for s in signs if s is not None}
            if len(unique_signs) <= 1:
                return None  # All agree (or all unknown)
            has_positive = any(s > 0 for s in unique_signs)
            has_negative = any(s < 0 for s in unique_signs)
            if not (has_positive and has_negative):
                return None  # Agreement (same direction)
        else:
            # Generic field: normalize values and check for disagreement
            normalized = [_normalize_value(v) for v in values]
            if len(set(normalized)) <= 1:
                return None  # All agree

        self._conflict_counter += 1
        return ConflictRecord(
            conflict_id=f"CONF-{self._conflict_counter:06d}",
            conflict_type=conflict_type,
            canonical_id=canonical_id,
            field_name=field_name,
            values=values,
            source_tiers=tiers,
            source_names=sources,
            source_types=source_types,
            confidence_scores=confidences,
        )

    # ------------------------------------------------------------------
    # Resolution
    # ------------------------------------------------------------------

    def resolve_conflict(self, conflict: ConflictRecord) -> ResolutionResult:
        """
        Apply resolution strategies in priority order:
         1. DEFER_TO_CLASSICAL if any source is classical_text
         2. DEFER_TO_HIGHER_TIER if tiers differ
         3. DEFER_TO_MAJORITY if same tier
         4. MARK_DISPUTED if no majority
        """
        # Strategy 1: Classical text wins
        classical_indices = [
            i for i, st in enumerate(conflict.source_types)
            if st == "classical_text"
        ]
        if classical_indices:
            # Use highest-confidence classical source
            best_idx = max(classical_indices, key=lambda i: conflict.confidence_scores[i])
            return ResolutionResult(
                conflict=conflict,
                strategy=ResolutionStrategy.DEFER_TO_CLASSICAL,
                status=ResolutionStatus.RESOLVED,
                winning_value=conflict.values[best_idx],
                winning_source_name=conflict.source_names[best_idx],
                winning_source_tier=conflict.source_tiers[best_idx],
                winning_confidence=conflict.confidence_scores[best_idx],
                losing_records_count=len(conflict.values) - 1,
                resolution_reasoning=(
                    f"Classical text '{conflict.source_names[best_idx]}' "
                    f"takes precedence over {len(conflict.values)-1} non-classical source(s)"
                ),
            )

        # Strategy 2: Higher tier wins
        min_tier = min(conflict.source_tiers)
        best_tier_indices = [
            i for i, t in enumerate(conflict.source_tiers) if t == min_tier
        ]
        if len(best_tier_indices) < len(conflict.source_tiers):
            # Some sources are higher tier — pick highest confidence among them
            best_idx = max(best_tier_indices, key=lambda i: conflict.confidence_scores[i])
            return ResolutionResult(
                conflict=conflict,
                strategy=ResolutionStrategy.DEFER_TO_HIGHER_TIER,
                status=ResolutionStatus.RESOLVED,
                winning_value=conflict.values[best_idx],
                winning_source_name=conflict.source_names[best_idx],
                winning_source_tier=conflict.source_tiers[best_idx],
                winning_confidence=conflict.confidence_scores[best_idx],
                losing_records_count=len(conflict.values) - len(best_tier_indices),
                resolution_reasoning=(
                    f"Tier-{min_tier} source '{conflict.source_names[best_idx]}' "
                    f"wins over lower-tier sources"
                ),
            )

        # Strategy 3: Majority vote (same-tier conflict)
        value_counts: dict[str, list[int]] = {}
        for i, v in enumerate(conflict.values):
            key = _normalize_value(v)
            value_counts.setdefault(key, []).append(i)

        majority_key = max(value_counts, key=lambda k: len(value_counts[k]))
        majority_indices = value_counts[majority_key]
        all_same_count = all(
            len(v) == len(majority_indices) for v in value_counts.values()
        )

        if not all_same_count:
            best_idx = max(majority_indices, key=lambda i: conflict.confidence_scores[i])
            return ResolutionResult(
                conflict=conflict,
                strategy=ResolutionStrategy.DEFER_TO_MAJORITY,
                status=ResolutionStatus.RESOLVED,
                winning_value=conflict.values[best_idx],
                winning_source_name=conflict.source_names[best_idx],
                winning_source_tier=conflict.source_tiers[best_idx],
                winning_confidence=conflict.confidence_scores[best_idx],
                losing_records_count=len(conflict.values) - len(majority_indices),
                resolution_reasoning=(
                    f"{len(majority_indices)}/{len(conflict.values)} sources agree "
                    f"on value '{conflict.values[best_idx]}'"
                ),
            )

        # Strategy 4: Mark disputed — no resolution possible
        return ResolutionResult(
            conflict=conflict,
            strategy=ResolutionStrategy.MARK_DISPUTED,
            status=ResolutionStatus.DISPUTED,
            winning_value=None,
            winning_source_name="",
            winning_source_tier=min_tier,
            winning_confidence=0.0,
            losing_records_count=len(conflict.values),
            resolution_reasoning=(
                f"Equal evidence for {len(value_counts)} contradictory values — "
                "edge will be marked disputed=True in KG"
            ),
            requires_clinician_review=True,
        )

    def resolve_all(
        self,
        conflicts: list[ConflictRecord],
        write_audit_log: bool = True,
    ) -> list[ResolutionResult]:
        """Resolve all detected conflicts and optionally write audit log."""
        results = [self.resolve_conflict(c) for c in conflicts]
        if write_audit_log and results:
            self._write_audit_log(results)
        return results

    def resolve_dosha_food_rules(
        self,
        records: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[ResolutionResult]]:
        """
        Specialized resolver for the 833+ dosha_food_rules.csv conflicts.

        Returns (clean_records, resolution_results) where clean_records
        has one authoritative record per (canonical_id, dosha) pair.
        """
        conflicts = self.detect_conflicts(
            records,
            group_field="canonical_id",
            check_fields=["dosha_effect"],
        )
        resolutions = self.resolve_all(conflicts)

        # Build a map of canonical_id → winning dosha_effect
        resolution_map: dict[str, Any] = {}
        disputed_ids: set[str] = set()
        for res in resolutions:
            key = f"{res.conflict.canonical_id}::{res.conflict.field_name}"
            if res.status == ResolutionStatus.DISPUTED:
                disputed_ids.add(res.conflict.canonical_id)
            else:
                resolution_map[key] = res.winning_value

        # Deduplicate records
        seen: set[str] = set()
        clean: list[dict[str, Any]] = []
        for rec in records:
            cid = rec.get("canonical_id", "")
            dosha = rec.get("dosha", "")
            dedup_key = f"{cid}::{dosha}"
            if dedup_key in seen:
                continue
            seen.add(dedup_key)
            clean_rec = dict(rec)
            resolution_key = f"{cid}::dosha_effect"
            if resolution_key in resolution_map:
                clean_rec["dosha_effect"] = resolution_map[resolution_key]
            if cid in disputed_ids:
                clean_rec["_disputed"] = True
                clean_rec["_confidence"] = 0.0
            clean.append(clean_rec)

        return clean, resolutions

    # ------------------------------------------------------------------
    # Audit log
    # ------------------------------------------------------------------

    def _write_audit_log(self, results: list[ResolutionResult]) -> None:
        self._audit_log.parent.mkdir(parents=True, exist_ok=True)
        with open(self._audit_log, "a", encoding="utf-8") as fh:
            for res in results:
                fh.write(json.dumps(res.to_audit_entry()) + "\n")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _classify_conflict_type(field_name: str) -> ConflictType:
    if field_name in ("rasa", "taste"):
        return ConflictType.RASA
    if field_name in ("virya", "potency"):
        return ConflictType.VIRYA
    if field_name in ("dosha_effect", "dosha", "effect"):
        return ConflictType.DOSHA
    if field_name in ("energy_kcal", "fat_g", "protein_g", "carbs_g"):
        return ConflictType.MACRO
    if field_name in ("entity_type",):
        return ConflictType.ENTITY
    if field_name in ("unit", "energy_unit"):
        return ConflictType.UNIT
    return ConflictType.PROP


def _normalize_value(value: Any) -> str:
    """Normalize a value to a lowercase stripped string for comparison."""
    if value is None:
        return ""
    s = str(value).lower().strip()
    # Normalize dosha-effect synonyms
    pacify_syns = {"pacifies", "reduces", "decreases", "balances", "balancing", "-1", "-1.0"}
    aggr_syns = {"aggravates", "increases", "vitiate", "imbalances", "+1", "1", "1.0"}
    if s in pacify_syns:
        return "pacifies"
    if s in aggr_syns:
        return "aggravates"
    return s


def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_resolver = ConflictResolver()


def detect_conflicts(
    records: list[dict[str, Any]],
    group_field: str = "canonical_id",
    check_fields: list[str] | None = None,
) -> list[ConflictRecord]:
    return _resolver.detect_conflicts(records, group_field=group_field, check_fields=check_fields)


def resolve_conflict(conflict: ConflictRecord) -> ResolutionResult:
    return _resolver.resolve_conflict(conflict)


def resolve_all_conflicts(
    conflicts: list[ConflictRecord],
    write_audit_log: bool = True,
) -> list[ResolutionResult]:
    return _resolver.resolve_all(conflicts, write_audit_log=write_audit_log)

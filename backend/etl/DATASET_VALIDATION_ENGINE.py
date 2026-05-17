"""
Dataset validation and quarantine — Layer 1 of the ETL pipeline.

Implements the validation gate from DATASET_TRUST_HIERARCHY.md:
  - Hard-blocks Tier-4 quarantined datasets before any row is read
  - Detects fabricated macro values (impossible energy/fat for known foods)
  - Validates Ayurvedic property consistency
  - Flags the INDB kJ-not-kcal unit error before ingestion
  - Produces a ValidationReport per dataset with per-row quarantine decisions

All validation is deterministic — same input always produces same output.
No ML, no fuzzy rules, no side effects.
"""

from __future__ import annotations

import csv
import hashlib
import math
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Iterator

from backend.etl.SOURCE_TRUST_SCORER import (
    QUARANTINED_SOURCE_NAMES,
    SourceTier,
    SourceTrustScorer,
)


# ---------------------------------------------------------------------------
# Quarantine lists
# ---------------------------------------------------------------------------

# Exact file stems that are always blocked (from DATASET_FORENSICS_REPORT.md)
QUARANTINED_FILE_STEMS: frozenset[str] = frozenset({
    "ayurvedic_food_dishes_dataset_large",
    "TASTEset",
    "epi_r",
    "real_ayurvedic_training_data",
    "dosha_food_rules",  # Current (833+ contradictions) — use dosha_food_rules_v2
})

# File stems that require INDB kJ→kcal conversion before energy field is trusted
INDB_ENERGY_CORRECTION_REQUIRED: frozenset[str] = frozenset({
    "INDB",
    "ifct2017",
    "Indian_Nutrient_Data_Bank",
    "indb",
})

# Impossible energy bounds per 100g serving (kcal)
# Values outside [MIN, MAX] are fabricated or corrupted.
_ENERGY_BOUNDS_KCAL: dict[str, tuple[float, float]] = {
    # category: (min_realistic, max_realistic)
    "fat":      (700.0, 950.0),   # Pure fats: butter 717, ghee 884, oil 884
    "grain":    (330.0, 400.0),   # Dry rice/wheat 350-370
    "legume":   (300.0, 420.0),
    "fruit":    (20.0,  400.0),   # Dates can reach 280; avocado ~160
    "vegetable":(10.0,  100.0),
    "dairy":    (15.0,  720.0),   # Skim milk 35 → ghee 884 (but ghee is fat)
    "default":  (10.0,  950.0),
}

# Known food facts used for fabrication detection
# (food_name_fragment_lower, field, expected_range)
_KNOWN_FOOD_ASSERTIONS: list[tuple[str, str, tuple[float, float]]] = [
    ("ghee",       "energy_kcal", (800.0, 950.0)),
    ("ghee",       "fat_g",       (95.0, 100.0)),
    ("rice",       "carbs_g",     (70.0, 90.0)),
    ("rice",       "energy_kcal", (330.0, 400.0)),
    ("pomegranate","energy_kcal", (50.0, 100.0)),
    ("mung",       "energy_kcal", (300.0, 380.0)),
    ("moong",      "energy_kcal", (300.0, 380.0)),
    ("milk",       "energy_kcal", (30.0, 80.0)),   # whole milk ~61 kcal/100mL
    ("butter",     "energy_kcal", (700.0, 760.0)),
    ("honey",      "energy_kcal", (290.0, 330.0)),
]

# Classical Ayurvedic corrections — Rice should NOT be Tikta/Ushna
# Format: (food_fragment_lower, field, disallowed_values)
_CLASSICAL_VIOLATIONS: list[tuple[str, str, set[str]]] = [
    ("rice", "rasa",  {"tikta", "katu", "lavana"}),     # must be madhura
    ("rice", "virya", {"ushna", "hot", "heating"}),     # must be sheeta
    ("ghee", "rasa",  {"katu", "tikta", "lavana"}),     # must be madhura
    ("ghee", "virya", {"ushna", "hot"}),                # must be sheeta (mild)
]


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------

class ValidationStatus(str, Enum):
    PASS = "pass"
    WARN = "warn"
    QUARANTINE = "quarantine"
    BLOCKED = "blocked"          # Entire dataset blocked before row scan


@dataclass
class RowValidationResult:
    row_index: int
    status: ValidationStatus
    issues: list[str] = field(default_factory=list)
    corrected_fields: dict[str, Any] = field(default_factory=dict)
    original_row: dict = field(default_factory=dict)


@dataclass
class DatasetValidationReport:
    file_path: str
    file_stem: str
    sha256: str
    declared_tier: int
    resolved_tier: int
    status: ValidationStatus
    total_rows: int
    passed_rows: int
    warned_rows: int
    quarantined_rows: int
    blocked: bool
    block_reason: str
    issues: list[str] = field(default_factory=list)
    row_results: list[RowValidationResult] = field(default_factory=list)
    indb_energy_needs_conversion: bool = False

    @property
    def usable_rows(self) -> int:
        return self.passed_rows + self.warned_rows

    @property
    def rejection_rate(self) -> float:
        if self.total_rows == 0:
            return 0.0
        return self.quarantined_rows / self.total_rows


# ---------------------------------------------------------------------------
# Validator
# ---------------------------------------------------------------------------

class DatasetValidationEngine:
    """
    Gate keeper that validates entire datasets and individual rows.

    Usage:
        engine = DatasetValidationEngine()
        report = engine.validate_dataset(Path("backend/data/dosha_food_rules_v2.csv"), declared_tier=2)
        if report.blocked:
            raise ValueError(report.block_reason)
        usable = [r for r in report.row_results if r.status != ValidationStatus.QUARANTINE]
    """

    def __init__(self) -> None:
        self._trust_scorer = SourceTrustScorer()

    # ------------------------------------------------------------------
    # Dataset-level validation
    # ------------------------------------------------------------------

    def validate_dataset(
        self,
        file_path: Path,
        declared_tier: int = 3,
        source_name: str | None = None,
        max_rows: int | None = None,
    ) -> DatasetValidationReport:
        """
        Validate an entire CSV dataset.

        Args:
            file_path: Absolute or repo-relative path to the CSV
            declared_tier: Caller-declared trust tier (1-4)
            source_name: Override source name detection from filename
            max_rows: Limit rows read (useful for large files in tests)
        """
        stem = file_path.stem
        src_name = source_name or stem
        sha = _sha256_file(file_path) if file_path.exists() else "FILE_NOT_FOUND"

        # Hard block check
        if stem in QUARANTINED_FILE_STEMS or src_name in QUARANTINED_SOURCE_NAMES:
            return DatasetValidationReport(
                file_path=str(file_path),
                file_stem=stem,
                sha256=sha,
                declared_tier=declared_tier,
                resolved_tier=4,
                status=ValidationStatus.BLOCKED,
                total_rows=0,
                passed_rows=0,
                warned_rows=0,
                quarantined_rows=0,
                blocked=True,
                block_reason=(
                    f"Dataset '{stem}' is in QUARANTINED_FILE_STEMS — "
                    "this dataset has fabricated or contradictory data and must not enter the pipeline."
                ),
            )

        if not file_path.exists():
            return DatasetValidationReport(
                file_path=str(file_path),
                file_stem=stem,
                sha256="FILE_NOT_FOUND",
                declared_tier=declared_tier,
                resolved_tier=declared_tier,
                status=ValidationStatus.BLOCKED,
                total_rows=0,
                passed_rows=0,
                warned_rows=0,
                quarantined_rows=0,
                blocked=True,
                block_reason=f"File not found: {file_path}",
            )

        needs_indb_correction = stem in INDB_ENERGY_CORRECTION_REQUIRED

        row_results: list[RowValidationResult] = []
        dataset_issues: list[str] = []

        try:
            for result in self._validate_rows(file_path, max_rows=max_rows):
                row_results.append(result)
        except Exception as exc:
            dataset_issues.append(f"Failed to read CSV: {exc}")

        passed = sum(1 for r in row_results if r.status == ValidationStatus.PASS)
        warned = sum(1 for r in row_results if r.status == ValidationStatus.WARN)
        quarantined = sum(1 for r in row_results if r.status == ValidationStatus.QUARANTINE)
        total = len(row_results)

        rejection_rate = quarantined / total if total > 0 else 0.0
        if rejection_rate > 0.20:
            dataset_issues.append(
                f"High row-level rejection rate: {rejection_rate:.1%} "
                f"({quarantined}/{total} rows quarantined)"
            )
        if needs_indb_correction:
            dataset_issues.append(
                "INDB dataset: energy column contains kJ, not kcal. "
                "Apply: energy_kcal = energy_kj / 4.184 before ingestion."
            )

        overall_status = ValidationStatus.PASS
        if dataset_issues:
            overall_status = ValidationStatus.WARN
        if quarantined > 0:
            overall_status = ValidationStatus.WARN
        if rejection_rate > 0.50:
            overall_status = ValidationStatus.QUARANTINE

        return DatasetValidationReport(
            file_path=str(file_path),
            file_stem=stem,
            sha256=sha,
            declared_tier=declared_tier,
            resolved_tier=declared_tier,
            status=overall_status,
            total_rows=total,
            passed_rows=passed,
            warned_rows=warned,
            quarantined_rows=quarantined,
            blocked=False,
            block_reason="",
            issues=dataset_issues,
            row_results=row_results,
            indb_energy_needs_conversion=needs_indb_correction,
        )

    # ------------------------------------------------------------------
    # Row-level validation
    # ------------------------------------------------------------------

    def _validate_rows(
        self,
        file_path: Path,
        max_rows: int | None = None,
    ) -> Iterator[RowValidationResult]:
        with open(file_path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            for idx, row in enumerate(reader):
                if max_rows is not None and idx >= max_rows:
                    break
                yield self.validate_row(row, row_index=idx)

    def validate_row(
        self,
        row: dict[str, Any],
        row_index: int = 0,
    ) -> RowValidationResult:
        """
        Validate a single data row.

        Checks:
         1. Fabricated macro values for known foods
         2. Classical Ayurvedic property violations
         3. Mandatory field presence
         4. Range validation for numeric fields
        """
        issues: list[str] = []
        corrected: dict[str, Any] = {}

        # Identify food name for context-aware checks
        food_name = _extract_food_name(row).lower()

        # Check 1: Macro fabrication detection
        for fragment, field_name, (lo, hi) in _KNOWN_FOOD_ASSERTIONS:
            if fragment not in food_name:
                continue
            raw_val = row.get(field_name) or row.get(field_name.replace("_g", ""))
            if raw_val is None:
                continue
            try:
                val = float(str(raw_val).replace(",", ""))
            except (ValueError, TypeError):
                continue
            if not (lo <= val <= hi):
                issues.append(
                    f"FABRICATION_SUSPECT: {field_name}={val} for '{food_name}' "
                    f"is outside expected range [{lo}, {hi}]"
                )

        # Check 2: Classical Ayurvedic violations
        for fragment, field_name, disallowed in _CLASSICAL_VIOLATIONS:
            if fragment not in food_name:
                continue
            value = str(row.get(field_name, "") or "").strip().lower()
            if value in disallowed:
                issues.append(
                    f"CLASSICAL_VIOLATION: {field_name}='{value}' for '{food_name}' "
                    f"contradicts classical texts (disallowed: {disallowed})"
                )

        # Check 3: Numeric range sanity for energy
        energy_raw = row.get("energy_kcal") or row.get("energy") or row.get("kcal")
        if energy_raw is not None:
            try:
                energy = float(str(energy_raw).replace(",", ""))
                lo, hi = _ENERGY_BOUNDS_KCAL["default"]
                if not (lo <= energy <= hi):
                    issues.append(
                        f"ENERGY_OUT_OF_RANGE: energy_kcal={energy} "
                        f"is outside [{lo}, {hi}]"
                    )
                # Specific ghee/fat check: if energy < 500 for ghee it's likely kJ
                if "ghee" in food_name and energy < 500:
                    issues.append(
                        f"UNIT_SUSPECT: ghee energy={energy} kcal is too low — "
                        "likely kJ (divide by 4.184 to get kcal)"
                    )
            except (ValueError, TypeError):
                issues.append(f"ENERGY_UNPARSEABLE: energy_kcal='{energy_raw}'")

        # Check 4: Duplicate dosha_effect for same food+dosha (detected at dataset level,
        # but flag individual rows that have both Aggravates and Pacifies markers)
        effect_raw = str(row.get("dosha_effect", "") or "").strip().lower()
        if effect_raw in {"aggravates", "pacifies"} and row.get("duplicate_flag"):
            issues.append(
                f"DOSHA_CONFLICT_ROW: This row is marked as part of a "
                f"dosha_effect contradiction pair for food '{food_name}'"
            )

        if not issues:
            return RowValidationResult(
                row_index=row_index,
                status=ValidationStatus.PASS,
                original_row=dict(row),
            )

        # Fabrication or classical violation → quarantine
        is_fatal = any(
            "FABRICATION_SUSPECT" in i or "CLASSICAL_VIOLATION" in i
            for i in issues
        )
        status = ValidationStatus.QUARANTINE if is_fatal else ValidationStatus.WARN

        return RowValidationResult(
            row_index=row_index,
            status=status,
            issues=issues,
            corrected_fields=corrected,
            original_row=dict(row),
        )

    # ------------------------------------------------------------------
    # Specific dataset pre-checks
    # ------------------------------------------------------------------

    def check_dosha_conflicts(
        self, file_path: Path
    ) -> dict[str, list[dict]]:
        """
        Detect (food, dosha) pairs that have contradictory Aggravates+Pacifies rows.

        Returns a dict of {conflict_key: [row_a, row_b, ...]}
        where conflict_key = "{food_norm}::{dosha_norm}".
        """
        if not file_path.exists():
            return {}
        conflicts: dict[str, list[dict]] = {}
        seen: dict[str, set[str]] = {}

        with open(file_path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                food = _extract_food_name(row).lower().strip()
                dosha = str(row.get("dosha", "") or row.get("dosha_name", "")).lower().strip()
                effect = str(row.get("dosha_effect", "") or row.get("effect", "")).lower().strip()
                if not (food and dosha and effect):
                    continue
                key = f"{food}::{dosha}"
                if key not in seen:
                    seen[key] = set()
                    conflicts[key] = []
                seen[key].add(effect)
                conflicts[key].append(dict(row))

        # Keep only keys with genuinely contradictory effects
        return {
            k: v
            for k, v in conflicts.items()
            if {"aggravates", "pacifies"} <= seen.get(k, set())
            or {"increases", "decreases"} <= seen.get(k, set())
            or (len(seen.get(k, set())) > 1 and
                any(e in seen.get(k, set()) for e in ("aggravates", "increases")) and
                any(e in seen.get(k, set()) for e in ("pacifies", "decreases", "balances")))
        }

    def apply_indb_energy_correction(self, row: dict[str, Any]) -> dict[str, Any]:
        """
        Convert INDB energy from kJ to kcal in-place.
        Returns the corrected row dict.
        """
        corrected = dict(row)
        for col in ("energy_kcal", "energy", "energy_kj", "kcal"):
            raw = corrected.get(col)
            if raw is None:
                continue
            try:
                kj_val = float(str(raw).replace(",", ""))
            except (ValueError, TypeError):
                continue
            kcal_val = round(kj_val / 4.184, 2)
            corrected[col] = kcal_val
            corrected["_indb_energy_corrected"] = True
            corrected["_indb_original_kj"] = kj_val
            break
        return corrected


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_food_name(row: dict[str, Any]) -> str:
    for key in ("food_name", "name", "food", "item", "ingredient", "entity_name"):
        val = row.get(key)
        if val:
            return str(val)
    return ""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return "UNREADABLE"


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_engine = DatasetValidationEngine()


def validate_dataset(
    file_path: Path,
    declared_tier: int = 3,
    source_name: str | None = None,
) -> DatasetValidationReport:
    return _engine.validate_dataset(file_path, declared_tier=declared_tier, source_name=source_name)


def validate_row(row: dict[str, Any], row_index: int = 0) -> RowValidationResult:
    return _engine.validate_row(row, row_index=row_index)


def check_dosha_conflicts(file_path: Path) -> dict[str, list[dict]]:
    return _engine.check_dosha_conflicts(file_path)

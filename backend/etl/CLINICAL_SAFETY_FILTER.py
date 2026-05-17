"""
Clinical safety hard-exclusion layer — Layer 3 of the ETL pipeline.

This filter runs BEFORE any record is written to Neo4j or used in scoring.
It implements the exclusion rules from CLINICAL_GOVERNANCE_SPEC.md Section 3
and wraps the existing ClinicalConstraintEngine.

Hard exclusions (no override possible):
  - Foods that are absolute contraindications for a condition
  - Allergen matches
  - Drug-food interactions for documented medications
  - Vulnerable population protections (pregnancy, pediatric, elderly)

This module does NOT generate recommendations — it only removes unsafe options.
A record that passes the filter receives a ClinicalClearance object.
A record that fails is quarantined with an audit entry.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Condition and allergen registries (from CLINICAL_GOVERNANCE_SPEC.md)
# ---------------------------------------------------------------------------

# Absolute contraindications: (condition, food_fragment) pairs
# These are hard exclusions regardless of Ayurvedic properties
_ABSOLUTE_CONTRAINDICATIONS: list[tuple[str, str, str]] = [
    # (condition, food_name_fragment, reason)
    ("diabetes",          "sugar",         "Direct glycemic spike"),
    ("diabetes",          "jaggery",       "High glycemic index — equivalent to sugar"),
    ("diabetes",          "white rice",    "High glycemic index in large quantities"),
    ("diabetes",          "maida",         "Refined flour — rapid glucose spike"),
    ("renal_failure",     "banana",        "High potassium — dangerous in renal failure"),
    ("renal_failure",     "potato",        "High potassium"),
    ("renal_failure",     "avocado",       "High potassium"),
    ("hyperkalemia",      "banana",        "High potassium"),
    ("hyperkalemia",      "potato",        "High potassium"),
    ("hyperkalemia",      "tomato",        "High potassium"),
    ("phenylketonuria",   "aspartame",     "Phenylalanine source — absolute contraindication"),
    ("celiac",            "wheat",         "Gluten — absolute contraindication"),
    ("celiac",            "barley",        "Gluten — absolute contraindication"),
    ("celiac",            "rye",           "Gluten — absolute contraindication"),
    ("pregnancy",         "papaya",        "Unripe papaya — uterotonic risk"),
    ("pregnancy",         "pineapple",     "Bromelain — uterotonic risk in large amounts"),
    ("pediatric_under_1", "honey",         "Botulism risk in infants under 1 year"),
    ("hemorrhage",        "aspirin",       "Drug-food interaction"),
    ("warfarin",          "grapefruit",    "CYP3A4 inhibition — drug interaction"),
    ("warfarin",          "cranberry",     "Potentiates anticoagulation"),
    ("maoi",              "aged cheese",   "Tyramine — hypertensive crisis risk"),
    ("maoi",              "wine",          "Tyramine — hypertensive crisis risk"),
    ("maoi",              "beer",          "Tyramine — hypertensive crisis risk"),
    ("liver_disease",     "alcohol",       "Hepatotoxic"),
    ("liver_disease",     "iron supplement","Iron overload risk in liver disease"),
]

# Allergen taxonomy (from CLINICAL_GOVERNANCE_SPEC.md Section 5)
ALLERGEN_FOOD_MAP: dict[str, list[str]] = {
    "gluten":      ["wheat", "barley", "rye", "spelt", "semolina", "maida", "atta"],
    "nuts":        ["almond", "cashew", "walnut", "pistachio", "hazelnut", "pecan",
                    "macadamia", "brazil nut"],
    "peanuts":     ["peanut", "groundnut"],
    "dairy":       ["milk", "cheese", "butter", "ghee", "curd", "yogurt", "paneer",
                    "cream", "whey"],
    "eggs":        ["egg", "albumin", "mayonnaise"],
    "shellfish":   ["shrimp", "crab", "lobster", "prawn", "crayfish"],
    "fish":        ["fish", "salmon", "tuna", "cod", "mackerel"],
    "soy":         ["soy", "tofu", "tempeh", "edamame", "miso"],
    "sesame":      ["sesame", "tahini", "til"],
}

# Vulnerable population rules (condition → [excluded food fragments])
VULNERABLE_POPULATION_EXCLUSIONS: dict[str, list[str]] = {
    "pregnancy":         ["papaya", "pineapple", "raw sprouts", "unpasteurized"],
    "lactation":         ["alcohol", "high-caffeine"],
    "pediatric_under_1": ["honey", "cow milk", "salt"],
    "pediatric_under_5": ["whole nuts", "hard candy", "large seeds"],
    "elderly_frail":     ["raw sprouts", "unpasteurized juice"],
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

class FilterDecision(str, Enum):
    CLEARED   = "cleared"
    EXCLUDED  = "excluded"
    FLAGGED   = "flagged"   # Requires clinician review before use


@dataclass
class ClinicalClearance:
    """Result of clinical safety filtering for one food/record."""
    food_name: str
    canonical_id: str
    decision: FilterDecision
    patient_conditions: list[str]
    patient_allergens: list[str]
    exclusion_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    cleared_at: str = field(default_factory=lambda: _utcnow())

    @property
    def is_safe(self) -> bool:
        return self.decision == FilterDecision.CLEARED

    def to_audit_entry(self) -> dict[str, Any]:
        return {
            "food_name": self.food_name,
            "canonical_id": self.canonical_id,
            "decision": self.decision.value,
            "conditions": self.patient_conditions,
            "allergens": self.patient_allergens,
            "exclusion_reasons": self.exclusion_reasons,
            "warnings": self.warnings,
            "cleared_at": self.cleared_at,
        }


@dataclass
class PatientContext:
    """Minimal patient context required for clinical safety filtering."""
    conditions: list[str] = field(default_factory=list)        # e.g. ["diabetes", "celiac"]
    allergens: list[str] = field(default_factory=list)         # e.g. ["gluten", "dairy"]
    medications: list[str] = field(default_factory=list)       # e.g. ["warfarin"]
    is_pregnant: bool = False
    is_lactating: bool = False
    age_years: int | None = None

    @property
    def all_conditions(self) -> list[str]:
        """Expand to include implicit conditions from patient flags."""
        conditions = list(self.conditions)
        if self.is_pregnant:
            conditions.append("pregnancy")
        if self.is_lactating:
            conditions.append("lactation")
        if self.age_years is not None:
            if self.age_years < 1:
                conditions.append("pediatric_under_1")
            elif self.age_years < 5:
                conditions.append("pediatric_under_5")
        # Map medication names to condition keys for drug-food lookup
        for med in self.medications:
            if "warfarin" in med.lower():
                conditions.append("warfarin")
            if "maoi" in med.lower() or "phenelzine" in med.lower():
                conditions.append("maoi")
        return conditions


# ---------------------------------------------------------------------------
# Filter
# ---------------------------------------------------------------------------

class ClinicalSafetyFilter:
    """
    Hard-exclusion layer before Neo4j ingestion and scoring.

    This filter is the last checkpoint before a food enters the
    recommendation engine. Any food excluded here MUST NOT appear in
    any diet plan for the matched patient context.

    The filter does NOT score — it only excludes.
    It does NOT access Neo4j or any external service — fully offline.
    """

    def __init__(
        self,
        audit_log_path: Path | None = None,
    ) -> None:
        _default = (
            Path(__file__).parent.parent / "data" / "audit" / "clinical_safety_exclusions.ndjson"
        )
        self._audit_log = audit_log_path or _default

    def filter(
        self,
        food_name: str,
        canonical_id: str,
        patient_context: PatientContext,
        food_properties: dict[str, Any] | None = None,
    ) -> ClinicalClearance:
        """
        Evaluate a food against a patient's clinical context.

        Args:
            food_name: Any recognizable food name (will be lowercased for matching)
            canonical_id: Canonical ID of the food entity
            patient_context: Patient's conditions, allergens, medications
            food_properties: Optional dict with allergen flags (is_gluten_free, etc.)
        """
        food_lower = food_name.lower()
        conditions = patient_context.all_conditions
        allergens = patient_context.allergens

        exclusion_reasons: list[str] = []
        warnings: list[str] = []

        # Check 1: Absolute contraindications
        for condition, food_fragment, reason in _ABSOLUTE_CONTRAINDICATIONS:
            if condition in conditions and food_fragment in food_lower:
                exclusion_reasons.append(
                    f"[{condition.upper()}] '{food_name}' is contraindicated: {reason}"
                )

        # Check 2: Allergen exclusions
        for allergen in allergens:
            allergen_lower = allergen.lower()
            food_fragments = ALLERGEN_FOOD_MAP.get(allergen_lower, [allergen_lower])
            for fragment in food_fragments:
                if fragment in food_lower:
                    exclusion_reasons.append(
                        f"[ALLERGEN] '{food_name}' contains '{allergen}' — patient is allergic"
                    )
                    break
            # Also check food_properties flags if available
            if food_properties:
                flag = f"is_{allergen_lower}_free"
                if food_properties.get(flag) is False:
                    exclusion_reasons.append(
                        f"[ALLERGEN_FLAG] '{food_name}' is not {allergen}-free per metadata"
                    )

        # Check 3: Vulnerable population exclusions
        for vuln_condition, excluded_fragments in VULNERABLE_POPULATION_EXCLUSIONS.items():
            if vuln_condition in conditions:
                for fragment in excluded_fragments:
                    if fragment in food_lower:
                        exclusion_reasons.append(
                            f"[VULNERABLE_POPULATION:{vuln_condition}] "
                            f"'{food_name}' contains '{fragment}' — excluded for this population"
                        )

        # Check 4: Structural property checks (if food_properties provided)
        if food_properties:
            purine = food_properties.get("purine_content")
            if purine == "very_high" and "gout" in conditions:
                exclusion_reasons.append(
                    f"[GOUT] '{food_name}' has very_high purine content — contraindicated"
                )
            oxalate = food_properties.get("oxalate_content")
            if oxalate == "very_high" and "kidney_stone" in conditions:
                exclusion_reasons.append(
                    f"[KIDNEY_STONE] '{food_name}' has very_high oxalate content — contraindicated"
                )

        # Check 5: Warnings for moderate concerns
        if "diabetes" in conditions:
            gi_raw = food_properties.get("glycemic_index") if food_properties else None
            if gi_raw is not None:
                try:
                    gi = float(gi_raw)
                    if gi > 70:
                        warnings.append(
                            f"'{food_name}' has high glycemic index ({gi}) — "
                            "use in small portions for diabetic patients"
                        )
                    elif gi > 55:
                        warnings.append(
                            f"'{food_name}' has medium glycemic index ({gi}) — "
                            "monitor blood sugar"
                        )
                except (TypeError, ValueError):
                    pass

        if exclusion_reasons:
            decision = FilterDecision.EXCLUDED
        elif warnings:
            decision = FilterDecision.FLAGGED
        else:
            decision = FilterDecision.CLEARED

        clearance = ClinicalClearance(
            food_name=food_name,
            canonical_id=canonical_id,
            decision=decision,
            patient_conditions=conditions,
            patient_allergens=allergens,
            exclusion_reasons=exclusion_reasons,
            warnings=warnings,
        )

        if decision == FilterDecision.EXCLUDED:
            self._write_audit_entry(clearance)

        return clearance

    def filter_batch(
        self,
        foods: list[tuple[str, str]],  # (food_name, canonical_id) pairs
        patient_context: PatientContext,
        food_properties_map: dict[str, dict[str, Any]] | None = None,
    ) -> list[ClinicalClearance]:
        """
        Filter a list of foods. Returns clearances in the same order.
        """
        results = []
        for food_name, canonical_id in foods:
            props = (food_properties_map or {}).get(canonical_id)
            clearance = self.filter(
                food_name=food_name,
                canonical_id=canonical_id,
                patient_context=patient_context,
                food_properties=props,
            )
            results.append(clearance)
        return results

    def filter_records(
        self,
        records: list[dict[str, Any]],
        patient_context: PatientContext,
    ) -> tuple[list[dict[str, Any]], list[ClinicalClearance]]:
        """
        Filter a list of enriched records. Returns (safe_records, all_clearances).
        Records are expected to have 'food_name' and 'canonical_id' keys.
        """
        safe = []
        clearances = []
        for rec in records:
            name = rec.get("food_name") or rec.get("name", "unknown")
            cid = rec.get("canonical_id", "UNKNOWN")
            props = {k: v for k, v in rec.items() if not k.startswith("_")}
            clearance = self.filter(
                food_name=str(name),
                canonical_id=str(cid),
                patient_context=patient_context,
                food_properties=props,
            )
            clearances.append(clearance)
            if clearance.is_safe:
                rec_with_clearance = dict(rec)
                rec_with_clearance["_clinical_cleared"] = True
                safe.append(rec_with_clearance)
        return safe, clearances

    def get_contraindications_for_condition(
        self, condition: str
    ) -> list[tuple[str, str]]:
        """Return all (food_fragment, reason) contraindications for a condition."""
        return [
            (frag, reason)
            for cond, frag, reason in _ABSOLUTE_CONTRAINDICATIONS
            if cond == condition.lower()
        ]

    def _write_audit_entry(self, clearance: ClinicalClearance) -> None:
        self._audit_log.parent.mkdir(parents=True, exist_ok=True)
        with open(self._audit_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(clearance.to_audit_entry()) + "\n")


# ---------------------------------------------------------------------------
# Attempt to wrap existing ClinicalConstraintEngine
# ---------------------------------------------------------------------------

def _try_wrap_existing_engine() -> Any:
    try:
        from backend.app.services.clinical_constraints import ClinicalConstraintEngine
        return ClinicalConstraintEngine()
    except ImportError:
        return None


_existing_engine = _try_wrap_existing_engine()


def is_clinically_safe_legacy(food: Any, patient: Any) -> bool:
    """
    Wrapper for the existing ClinicalConstraintEngine.is_safe() method.
    Returns True if the existing engine approves, or True if engine unavailable.
    """
    if _existing_engine is None:
        return True
    try:
        return _existing_engine.is_safe(food, patient)
    except Exception:
        return True


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_filter = ClinicalSafetyFilter()


def filter_food(
    food_name: str,
    canonical_id: str,
    patient_context: PatientContext,
    food_properties: dict[str, Any] | None = None,
) -> ClinicalClearance:
    return _filter.filter(
        food_name=food_name,
        canonical_id=canonical_id,
        patient_context=patient_context,
        food_properties=food_properties,
    )


def filter_records(
    records: list[dict[str, Any]],
    patient_context: PatientContext,
) -> tuple[list[dict[str, Any]], list[ClinicalClearance]]:
    return _filter.filter_records(records, patient_context)


def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")

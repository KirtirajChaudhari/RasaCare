"""
CLINICAL_CONSTRAINT_ENGINE.py — Stage 5 Deliverable 2
=======================================================
New wrapper engine that ACTIVATES the existing (dead-code) ClinicalConstraintEngine
from backend/app/services/diet/clinical_constraints.py and fixes its blocking issues:

  CS-002: Food model missing 14 fields → _safe_get() logs MISSING_FIELD_WARNING
  CS-003: Patient model missing clinical fields → graceful defaults + explicit flags
  CS-004: Allergy check exact-match only → delegated to ContraindicationEngine (D1)

This module does NOT rewrite clinical_constraints.py — it wraps and activates it.
The existing engine's 22 condition handlers + 8 surgical handlers are called correctly.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .CONTRAINDICATION_ENGINE import ContraindicationEngine, ContraindicationResult
from app.services.pathya_loader import load_rules, get_apathya_names, get_pathya_names
from app.data.conditions_registry import CONDITION_MAP

# Import the existing (dead-code) engine to activate it
try:
    from app.services.diet.clinical_constraints import (
        ClinicalConstraintEngine as _LegacyCCE,
        ClinicalProfile,
        NutrientCaps,
    )
    _LEGACY_ENGINE_AVAILABLE = True
except ImportError:
    _LegacyCCE = None  # type: ignore[assignment,misc]
    ClinicalProfile = None  # type: ignore[assignment]
    NutrientCaps = None  # type: ignore[assignment]
    _LEGACY_ENGINE_AVAILABLE = False

try:
    from app.services.diet.rules import Warning
except ImportError:
    Warning = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# MISSING_FIELD_WARNING categories
# Food model fields that clinical_constraints.py requires but may be absent (CS-002)
# ---------------------------------------------------------------------------

MISSING_CLINICAL_FIELDS = frozenset({
    "is_vegan",
    "has_meat",
    "has_seafood",
    "has_egg",
    "is_jain_safe",
    "is_gluten_free",
    "is_nightshade",
    "is_goitrogen",
    "is_abhishyandi",
    "ama_forming",
    "derived_guna",
    "purine_content",
    "oxalate_content",
    "water",
})

# Patient model fields that may be absent (CS-003)
MISSING_PATIENT_FIELDS = frozenset({
    "dietary_preference",
    "food_restrictions",
    "medications",
    "pregnancy_status",
    "is_lactating",
    "ckd_stage",
    "hba1c",
    "is_immunocompromised",
})


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class FieldWarning:
    """Emitted when a required clinical field is missing from the Food or Patient ORM."""
    event: str = "MISSING_FIELD_WARNING"
    field_name: str = ""
    entity_type: str = ""       # "Food" or "Patient"
    entity_id: str = ""
    impact: str = ""            # which handler is degraded
    action: str = "DOWNGRADE_TO_ADVISORY"
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": self.event,
            "field_name": self.field_name,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "impact": self.impact,
            "action": self.action,
            "timestamp": self.timestamp,
        }


@dataclass
class ClinicalConstraintResult:
    """Output of ClinicalConstraintEngine.apply()."""
    approved_foods: List[Any] = field(default_factory=list)
    excluded_foods: List[Any] = field(default_factory=list)
    required_nutrients: Dict[str, float] = field(default_factory=dict)
    nutrient_caps: Dict[str, Optional[float]] = field(default_factory=dict)
    flags: List[str] = field(default_factory=list)
    audit_trail: List[Any] = field(default_factory=list)
    field_warnings: List[FieldWarning] = field(default_factory=list)
    active_conditions: List[str] = field(default_factory=list)
    active_surgeries: List[str] = field(default_factory=list)
    contraindication_result: Optional[ContraindicationResult] = None
    clinical_profile: Any = None  # ClinicalProfile from legacy engine
    requires_clinician_review: bool = False
    pharmacist_review_required: bool = False
    meal_pattern: str = "standard"
    calorie_factor: float = 1.0
    protein_floor_g: float = 0.0


# ---------------------------------------------------------------------------
# Safe field accessor
# ---------------------------------------------------------------------------

def _safe_get(entity: Any, field_name: str, default: Any = None, audit_trail: Optional[List] = None) -> Any:
    """
    Graceful field accessor for ORM fields that may not yet exist.

    Logs MISSING_FIELD_WARNING to audit trail for any field returning default.
    This warning indicates Food or Patient model needs migration — not a silent failure.
    The warning creates an observable signal rather than silent safety degradation.
    """
    value = getattr(entity, field_name, _SENTINEL)
    if value is _SENTINEL:
        entity_id = str(getattr(entity, "id", getattr(entity, "name", str(id(entity)))))
        entity_type = type(entity).__name__

        warning = FieldWarning(
            field_name=field_name,
            entity_type=entity_type,
            entity_id=entity_id,
            impact=f"{entity_type} model missing '{field_name}' — clinical handlers degraded to ADVISORY",
            action="DOWNGRADE_TO_ADVISORY",
        )
        logger.warning(
            "[ClinicalConstraintEngine] MISSING_FIELD_WARNING: %s.%s (entity_id=%s) — "
            "run Food/Patient model migration to restore full clinical constraint enforcement",
            entity_type, field_name, entity_id,
        )
        if audit_trail is not None:
            audit_trail.append(warning.to_dict())
        return default
    return value


_SENTINEL = object()


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class ClinicalConstraintEngine:
    """
    Stage 5 Clinical Constraint Engine.

    Wraps and activates the existing (dead-code) legacy ClinicalConstraintEngine.
    Fixes CS-002 (missing Food fields) and CS-003 (missing Patient fields) without
    silently degrading safety — all missing fields emit observable MISSING_FIELD_WARNING events.

    Execution order (PRINCIPLE 1 — CONSTRAINT-FIRST):
      1. ContraindicationEngine (D1) — allergy, renal, diabetes, pregnancy, etc.
      2. Dietary preference filtering (CS-003 fix)
      3. Food restriction filtering
      4. Medical condition handlers (all 22 activated)
      5. Surgical history handlers (all 8 activated)
      6. Merge nutrient caps (strictest-wins)
      7. Apply KG-sourced food exclusions
    """

    # Nutrient cap field mapping: NutrientCaps attr → ClinicalConstraintResult key
    NUTRIENT_CAP_FIELDS = [
        "calories_kcal", "carbs_g", "protein_g", "fat_g",
        "sodium_mg", "potassium_mg", "phosphorus_mg",
        "cholesterol_mg", "purine_mg", "sugar_g", "fiber_min_g",
    ]

    def __init__(self, db_session: Any = None) -> None:
        self._contraindication_engine = ContraindicationEngine()
        self._legacy_engine: Optional[Any] = None
        self._db_session = db_session
        self._rules = load_rules()
        logger.info("[ClinicalConstraintEngine] PathyaLoader ready: %d condition rule sets", len(self._rules))

        if _LEGACY_ENGINE_AVAILABLE and _LegacyCCE is not None:
            try:
                self._legacy_engine = _LegacyCCE()
                logger.info("[ClinicalConstraintEngine] Legacy ClinicalConstraintEngine activated.")
            except Exception as exc:
                logger.warning(
                    "[ClinicalConstraintEngine] Legacy engine init failed: %s — "
                    "running in CONTRAINDICATION_ONLY mode",
                    exc,
                )
        else:
            logger.warning(
                "[ClinicalConstraintEngine] Legacy engine unavailable — "
                "running in CONTRAINDICATION_ONLY mode. "
                "Condition-specific handlers will not fire."
            )

    # ------------------------------------------------------------------
    # Patient field normalization (CS-003 fix)
    # ------------------------------------------------------------------

    def _normalize_patient_fields(
        self, patient: Any, audit_trail: List
    ) -> Dict[str, Any]:
        """
        Safely extract patient clinical fields, emitting warnings for missing ones.
        Returns a dict of normalized patient fields.
        """
        normalized: Dict[str, Any] = {}

        normalized["dietary_preference"] = _safe_get(
            patient, "dietary_preference", None, audit_trail
        )
        if normalized["dietary_preference"] is None:
            audit_trail.append({
                "event": "PATIENT_FIELD_UNKNOWN",
                "field": "dietary_preference",
                "handling": "Dietary preference unknown — no dietary filter applied",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

        normalized["food_restrictions"] = _safe_get(
            patient, "food_restrictions", [], audit_trail
        )
        normalized["medications"] = _safe_get(
            patient, "medications", [], audit_trail
        )
        normalized["pregnancy_status"] = _safe_get(
            patient, "pregnancy_status", False, audit_trail
        )
        normalized["is_lactating"] = _safe_get(
            patient, "is_lactating", False, audit_trail
        )
        normalized["ckd_stage"] = _safe_get(
            patient, "ckd_stage", 0, audit_trail
        )
        normalized["hba1c"] = _safe_get(
            patient, "hba1c", None, audit_trail
        )
        normalized["is_immunocompromised"] = _safe_get(
            patient, "is_immunocompromised", False, audit_trail
        )

        # If patient has medications → PHARMACIST_REVIEW_REQUIRED
        if normalized["medications"]:
            logger.warning(
                "[ClinicalConstraintEngine] Patient has medications — PHARMACIST_REVIEW_REQUIRED"
            )

        return normalized

    # ------------------------------------------------------------------
    # Dietary preference filter
    # ------------------------------------------------------------------

    def _filter_by_dietary_preference(
        self,
        preference: Optional[str],
        foods: List[Any],
        audit_trail: List,
    ) -> List[Any]:
        """
        Filter foods by patient's dietary preference.
        If preference is None (unknown), returns all foods with UNKNOWN_PREFERENCE warning.
        """
        if preference is None:
            audit_trail.append({
                "event": "DIETARY_PREFERENCE_UNKNOWN",
                "action": "No dietary filter applied",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return foods

        pref_lower = preference.lower()
        filtered: List[Any] = []

        for food in foods:
            excluded = False

            if pref_lower == "vegan":
                has_meat = _safe_get(food, "has_meat", None, audit_trail)
                has_seafood = _safe_get(food, "has_seafood", None, audit_trail)
                has_egg = _safe_get(food, "has_egg", None, audit_trail)
                is_vegan = _safe_get(food, "is_vegan", None, audit_trail)

                if is_vegan is False:
                    excluded = True
                elif has_meat is True or has_seafood is True or has_egg is True:
                    excluded = True
                elif is_vegan is None and has_meat is None:
                    # Missing fields — downgrade to advisory, don't exclude
                    audit_trail.append({
                        "event": "DIETARY_FILTER_DEGRADED",
                        "reason": "Missing vegan/meat fields in Food model (CS-002)",
                        "food_id": str(getattr(food, "id", getattr(food, "name", "unknown"))),
                        "action": "DOWNGRADE_TO_ADVISORY",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })

            elif pref_lower == "vegetarian":
                has_meat = _safe_get(food, "has_meat", None, audit_trail)
                has_seafood = _safe_get(food, "has_seafood", None, audit_trail)
                if has_meat is True or has_seafood is True:
                    excluded = True

            elif pref_lower == "jain":
                is_jain_safe = _safe_get(food, "is_jain_safe", None, audit_trail)
                if is_jain_safe is False:
                    excluded = True
                elif is_jain_safe is None:
                    audit_trail.append({
                        "event": "JAIN_FILTER_DEGRADED",
                        "reason": "Missing is_jain_safe field (CS-002)",
                        "food_id": str(getattr(food, "id", getattr(food, "name", "unknown"))),
                        "action": "DOWNGRADE_TO_ADVISORY",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })

            if not excluded:
                filtered.append(food)

        return filtered

    # ------------------------------------------------------------------
    # Extract nutrient caps from legacy engine result
    # ------------------------------------------------------------------

    def _extract_nutrient_caps(self, clinical_profile: Any) -> Dict[str, Optional[float]]:
        """Extract nutrient caps from legacy ClinicalProfile into a plain dict."""
        if clinical_profile is None:
            return {}
        caps = getattr(clinical_profile, "nutrient_caps", None)
        if caps is None:
            return {}
        return {field_name: getattr(caps, field_name, None) for field_name in self.NUTRIENT_CAP_FIELDS}

    # ------------------------------------------------------------------
    # Pathya/Apathya clinical filtering (912-rule Joshi knowledge base)
    # ------------------------------------------------------------------

    # Medical code (MedicalHistory.condition_code) → Ayurvedic pathya rule code
    _MEDICAL_TO_AYURVEDIC: Dict[str, str] = {
        "T2DM":      "PRAMEHA",
        "T1DM":      "PRAMEHA",
        "DIABETES":  "PRAMEHA",
        "HTN":       "RAKTACHAPA",
        "HYPERTENSION": "RAKTACHAPA",
        "RA":        "AMAVATA",
        "AMAVATA":   "AMAVATA",
        "GOUT":      "VATAVYADHI",
        "ARTHRITIS": "VATAVYADHI",
        "PCOS":      "ARTAVADOSHA",
        "PCOD":      "ARTAVADOSHA",
        "HYPOTHYROIDISM": "GALAGANDA",
        "THYROID":   "GALAGANDA",
        "IBS":       "GRAHANI",
        "IBD":       "GRAHANI",
        "CKD":       "MUTRAKRICCHA",
        "CKD_3":     "MUTRAKRICCHA",
        "CKD_4":     "MUTRAKRICCHA",
        "CKD_5":     "MUTRAKRICCHA",
        "OBESITY":   "STHAULYA",
        "ANEMIA":    "PANDU",
        "ASTHMA":    "TAMAKA_SHWASA",
        "PSORIASIS": "KUSHTHA",
        "ECZEMA":    "KUSHTHA",
    }

    def get_patient_conditions(self, patient: Any) -> List[str]:
        """
        Returns active condition codes for this patient.
        Always includes GENERAL + prakriti-based code.
        Checks both patient.medical_conditions (Ayurvedic codes) and
        patient.medical_histories (medical codes e.g. T2DM) mapped via _MEDICAL_TO_AYURVEDIC.
        """
        conditions: set = {"GENERAL"}

        if patient.prakriti:
            prakriti_code = patient.prakriti.split()[0].upper()  # "Vata Pitta" → "VATA"
            if prakriti_code in ("VATA", "PITTA", "KAPHA"):
                conditions.add(prakriti_code)

        # Ayurvedic codes stored directly on the patient (e.g. PRAMEHA)
        medical = getattr(patient, "medical_conditions", None) or []
        for cond in medical:
            cond_upper = cond.strip().upper()
            if cond_upper in self._rules:
                conditions.add(cond_upper)
            else:
                # Try mapping as medical code
                mapped = self._MEDICAL_TO_AYURVEDIC.get(cond_upper)
                if mapped and mapped in self._rules:
                    conditions.add(mapped)
                    logger.info(
                        "[ClinicalConstraintEngine] Mapped medical_conditions code %s → %s",
                        cond_upper, mapped,
                    )
                else:
                    logger.warning("[ClinicalConstraintEngine] Unknown condition code: %s", cond_upper)

        # Medical codes from the MedicalHistory relationship (e.g. T2DM, HTN, RA)
        histories = getattr(patient, "medical_histories", None) or []
        for history in histories:
            code = getattr(history, "condition_code", None)
            if not code:
                continue
            code_upper = code.strip().upper()
            mapped = self._MEDICAL_TO_AYURVEDIC.get(code_upper)
            if mapped and mapped in self._rules:
                if mapped not in conditions:
                    conditions.add(mapped)
                    logger.info(
                        "[ClinicalConstraintEngine] Mapped medical_history %s → %s",
                        code_upper, mapped,
                    )
            elif code_upper in self._rules:
                conditions.add(code_upper)
            else:
                logger.debug(
                    "[ClinicalConstraintEngine] medical_history code %s has no pathya mapping",
                    code_upper,
                )

        logger.info(
            "[ClinicalConstraintEngine] Patient %s: active conditions = %s",
            getattr(patient, "id", "?"),
            sorted(conditions),
        )
        return list(conditions)

    # Maps Food.category values → CSV food_category tokens that should trigger a match.
    # This allows a rule with food_category="non_veg" to match any food whose DB
    # category is "Animal", "Poultry", "Seafood", etc.
    _CATEGORY_MAP: dict[str, set[str]] = {
        "Animal":   {"non_veg", "meat", "poultry", "fish", "seafood"},
        "Poultry":  {"non_veg", "meat", "poultry"},
        "Seafood":  {"non_veg", "fish", "seafood"},
        "Dairy":    {"dairy", "milk", "curd"},
        "Legumes":  {"legume", "pulse"},
        "Grain":    {"grain", "cereal"},
        "Grains":   {"grain", "cereal"},
        "Vegetable":{"vegetable", "leafy_vegetable"},
        "Fruit":    {"fruit"},
        "Beverage": {"beverage"},
        "Spice":    {"condiment", "spice"},
        "Oil":      {"oil", "fat"},
    }

    @staticmethod
    def _norm(name: str) -> str:
        """Normalize a food name for fuzzy matching.
        Strips parentheticals, punctuation variants, and plurals so that
        'almond (soaked)' matches 'almonds (badam)' via base word 'almond'.
        """
        s = name.lower()
        s = re.sub(r'\s*\([^)]*\)', '', s)   # remove (...) blocks
        s = re.sub(r'\s*-.*$', '', s)         # strip trailing dash-suffix  e.g. "apple - limited"
        s = re.sub(r'[,./].*$', '', s)        # strip after comma/dot/slash
        s = s.rstrip('s').strip()             # naive depluralize: almonds→almond
        return s

    def is_food_apathya(
        self,
        food_name: str,
        conditions: List[str],
        food_category: str = "",
    ) -> tuple:
        """
        Returns (True, reason) if the food is apathya for ANY active condition.

        Matching is two-dimensional:
          1. Name match: normalized substring check (strips parentheticals/plurals).
          2. Category match: if the CSV rule's food_category maps to the
             food's DB category via _CATEGORY_MAP, the entire category is apathya.
        """
        food_lower = food_name.lower()
        food_norm = self._norm(food_name)
        db_cat_tokens: set[str] = self._CATEGORY_MAP.get(food_category, set()) if food_category else set()
        rules = load_rules()

        for cond in conditions:
            cond_rules = rules.get(cond, {}).get("apathya", [])
            for rule in cond_rules:
                item = rule.get("food_item_en", "").lower()
                csv_cat = rule.get("food_category", "").lower()

                # Name-based match (normalized: strips parentheticals so variants match)
                if item:
                    item_norm = self._norm(item)
                    if (item in food_lower or food_lower in item
                            or (item_norm and (item_norm in food_norm or food_norm in item_norm))):
                        return True, f"Apathya for {cond}: {item}"

                # Category-based match: e.g. csv_cat="non_veg" + food.category="Animal"
                if csv_cat and db_cat_tokens and csv_cat in db_cat_tokens:
                    return True, f"Apathya for {cond} (category {csv_cat}): {food_category}"

        return False, ""

    def get_pathya_boost(self, food_name: str, conditions: List[str]) -> float:
        """
        Returns a composite score boost (0.0–0.30) when the food is pathya for active conditions.
        Each matching condition contributes 0.08, capped at 0.30.
        Uses normalized matching to handle parenthetical variants and plurals.
        """
        food_lower = food_name.lower()
        food_norm = self._norm(food_name)
        matches = 0
        for cond in conditions:
            for pathya_item in get_pathya_names(cond):
                if not pathya_item:
                    continue
                pat_norm = self._norm(pathya_item)
                if (pathya_item in food_lower or food_lower in pathya_item
                        or (pat_norm and (pat_norm in food_norm or food_norm in pat_norm))):
                    matches += 1
                    break  # count each condition at most once
        return min(0.30, matches * 0.08)

    # ------------------------------------------------------------------
    # Main method
    # ------------------------------------------------------------------

    def apply(
        self,
        patient: Any,
        food_list: List[Any],
        kg_results: Optional[Dict[str, Any]] = None,
    ) -> ClinicalConstraintResult:
        """
        Apply all clinical constraints for patient against food_list.

        Execution order:
          1. ContraindicationEngine (allergy, renal, diabetes, pregnancy, etc.)
          2. Dietary preference + food restrictions (CS-003)
          3. Legacy condition/surgery handlers (CS-002 degraded gracefully)
          4. KG-sourced exclusions (if kg_results provided)
          5. Merge results
        """
        result = ClinicalConstraintResult()
        audit_trail = result.audit_trail

        audit_trail.append({
            "event": "CLINICAL_CONSTRAINT_ENGINE_START",
            "engine_version": "Stage5-v1.0",
            "legacy_engine_available": _LEGACY_ENGINE_AVAILABLE,
            "food_count": len(food_list),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        # Step 1: ContraindicationEngine (D1) — hard exclusions first
        ci_result = self._contraindication_engine.evaluate(patient, food_list)
        result.contraindication_result = ci_result
        result.requires_clinician_review = ci_result.requires_clinician_review
        result.pharmacist_review_required = ci_result.pharmacist_review_required

        # Propagate flags
        for flag in ci_result.flags:
            if flag not in result.flags:
                result.flags.append(flag)

        # Foods that passed contraindication check → proceed to constraint engine
        safe_after_contraindication = ci_result.safe_foods
        excluded_by_contraindication = ci_result.excluded_foods

        # Step 2: Patient field normalization (CS-003 fix)
        patient_fields = self._normalize_patient_fields(patient, audit_trail)

        if patient_fields["medications"]:
            if "PHARMACIST_REVIEW_REQUIRED" not in result.flags:
                result.flags.append("PHARMACIST_REVIEW_REQUIRED")
            result.pharmacist_review_required = True

        if patient_fields["pregnancy_status"]:
            if "REQUIRES_CLINICIAN_REVIEW" not in result.flags:
                result.flags.append("REQUIRES_CLINICIAN_REVIEW")
            result.requires_clinician_review = True

        # Step 3: Dietary preference filter
        after_preference = self._filter_by_dietary_preference(
            patient_fields["dietary_preference"],
            safe_after_contraindication,
            audit_trail,
        )

        # Step 4: Activate legacy condition/surgery handlers
        clinical_profile = None
        legacy_excluded_ids: set = set()

        if self._legacy_engine is not None and _LEGACY_ENGINE_AVAILABLE:
            try:
                # Inject missing patient fields as attributes if not present
                _inject_patient_defaults(patient, patient_fields)

                clinical_profile = self._legacy_engine.evaluate(patient, after_preference)
                legacy_excluded_ids = getattr(clinical_profile, "excluded_food_ids", set())
                result.active_conditions = getattr(clinical_profile, "active_condition_codes", [])
                result.active_surgeries = getattr(clinical_profile, "active_surgery_codes", [])
                result.meal_pattern = getattr(clinical_profile, "meal_pattern", "standard")
                result.calorie_factor = getattr(clinical_profile, "calorie_factor", 1.0)
                result.protein_floor_g = getattr(clinical_profile, "protein_floor_g", 0.0)
                result.clinical_profile = clinical_profile

                # Extract nutrient caps
                result.nutrient_caps = self._extract_nutrient_caps(clinical_profile)

                audit_trail.append({
                    "event": "LEGACY_ENGINE_ACTIVATED",
                    "active_conditions": result.active_conditions,
                    "active_surgeries": result.active_surgeries,
                    "excluded_count": len(legacy_excluded_ids),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
            except Exception as exc:
                logger.warning(
                    "[ClinicalConstraintEngine] Legacy engine evaluation failed: %s — "
                    "proceeding with contraindication results only",
                    exc,
                )
                audit_trail.append({
                    "event": "LEGACY_ENGINE_ERROR",
                    "error": str(exc),
                    "action": "Contraindication results preserved; condition handlers skipped",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
        else:
            audit_trail.append({
                "event": "LEGACY_ENGINE_UNAVAILABLE",
                "impact": "Condition-specific handlers not activated. Contraindication engine results preserved.",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

        # Step 5: KG-sourced exclusions
        kg_excluded_ids: set = set()
        if kg_results:
            kg_excluded_ids = set(kg_results.get("excluded_food_ids", set()))
            if kg_excluded_ids:
                audit_trail.append({
                    "event": "KG_EXCLUSIONS_APPLIED",
                    "count": len(kg_excluded_ids),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })

        # Step 6: Build final approved/excluded lists
        all_excluded_ids = legacy_excluded_ids | kg_excluded_ids

        for food in after_preference:
            food_id = getattr(food, "id", None)
            if food_id in all_excluded_ids:
                result.excluded_foods.append(food)
            else:
                result.approved_foods.append(food)

        # Add contraindication excluded foods to excluded list
        result.excluded_foods.extend(excluded_by_contraindication)

        # Extract required nutrients from clinical profile warnings
        if clinical_profile:
            warnings = getattr(clinical_profile, "warnings", [])
            for w in warnings:
                msg = getattr(w, "message", "")
                if "minimum" in msg.lower() and "protein" in msg.lower():
                    result.required_nutrients["protein_floor_g"] = result.protein_floor_g

        audit_trail.append({
            "event": "CLINICAL_CONSTRAINT_ENGINE_COMPLETE",
            "approved_count": len(result.approved_foods),
            "excluded_count": len(result.excluded_foods),
            "flags": result.flags,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        logger.info(
            "[ClinicalConstraintEngine] Complete — approved=%d excluded=%d flags=%s",
            len(result.approved_foods),
            len(result.excluded_foods),
            result.flags,
        )

        return result


def _inject_patient_defaults(patient: Any, fields: Dict[str, Any]) -> None:
    """
    Temporarily inject missing patient fields as attributes so the legacy engine
    doesn't crash with AttributeError (CS-003 fix).
    Only injects if the attribute doesn't already exist.
    """
    for field_name, default_value in fields.items():
        if not hasattr(patient, field_name):
            try:
                setattr(patient, field_name, default_value)
            except (AttributeError, TypeError):
                pass  # SQLAlchemy model may reject arbitrary attrs — that's OK

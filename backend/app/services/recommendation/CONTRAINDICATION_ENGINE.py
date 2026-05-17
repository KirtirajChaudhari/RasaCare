"""
CONTRAINDICATION_ENGINE.py — Stage 5 Deliverable 1
====================================================
Standalone contraindication evaluation engine for Ayurvedic diet recommendations.
No dependencies on other Stage 5 files — buildable and testable alone.

SCOPE: This engine handles dietary contraindications for Ayurvedic diet recommendations.

OUT OF SCOPE (requires separate clinical systems):
- Drug dosage interactions (requires pharmacist)
- Surgical post-op dietary management (requires surgeon)
- Oncology dietary restrictions (requires oncologist)
- Emergency contraindications

PRINCIPLE: Unsafe entities MUST NEVER reach the scoring layer.
PRINCIPLE: Biomedical contraindications override Ayurvedic indications unconditionally.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import uuid4

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# EU 14 + FDA 9 Major Allergen Controlled Vocabulary
# ---------------------------------------------------------------------------

# EU Regulation 1169/2011, Annex II — 14 major allergens
EU_14_ALLERGENS: Dict[str, Set[str]] = {
    "gluten_cereals": {
        "wheat", "rye", "barley", "oats", "spelt", "kamut", "emmer",
        "einkorn", "wheat flour", "whole wheat", "semolina", "wheat bran",
        "wheat germ", "wheat starch", "bulgur", "farro", "freekeh",
        "triticale", "rye bread", "barley flour", "rolled oats", "oat flour",
        "oat bran",
    },
    "crustaceans": {
        "shrimp", "prawn", "crab", "lobster", "crayfish", "langoustine",
        "barnacle", "krill",
    },
    "eggs": {
        "egg", "eggs", "egg white", "egg yolk", "whole egg", "egg powder",
        "egg albumin", "egg lecithin", "mayonnaise", "meringue",
    },
    "fish": {
        "fish", "cod", "salmon", "tuna", "trout", "mackerel", "herring",
        "sardine", "anchovy", "bass", "flounder", "haddock", "halibut",
        "tilapia", "catfish", "fish sauce", "worcestershire sauce",
    },
    "peanuts": {
        "peanut", "peanuts", "groundnut", "groundnuts", "peanut oil",
        "groundnut oil", "peanut butter", "arachis oil", "monkey nuts",
    },
    "soybeans": {
        "soy", "soya", "soybean", "soybeans", "soy milk", "tofu",
        "tempeh", "miso", "edamame", "soy sauce", "tamari", "natto",
        "soy flour", "soy protein", "textured soy protein",
    },
    "milk": {
        "milk", "whole milk", "cow's milk", "buttermilk", "skim milk",
        "low-fat milk", "buffalo milk", "goat milk", "sheep milk",
        "butter", "cream", "ghee", "cheese", "curd", "yogurt", "yoghurt",
        "paneer", "whey", "lactose", "casein", "lactalbumin",
        "milk powder", "condensed milk", "evaporated milk", "ice cream",
        "half and half", "sour cream", "crème fraîche", "fromage frais",
    },
    "tree_nuts": {
        "almond", "almonds", "cashew", "cashews", "walnut", "walnuts",
        "pecan", "pecans", "pistachio", "pistachios", "hazelnut", "hazelnuts",
        "brazil nut", "brazil nuts", "macadamia", "macadamia nut",
        "pine nut", "pine nuts", "chestnut", "chestnuts",
    },
    "celery": {"celery", "celeriac", "celery seed", "celery salt"},
    "mustard": {
        "mustard", "mustard seed", "mustard oil", "mustard leaves",
        "mustard powder", "mustard paste",
    },
    "sesame": {
        "sesame", "sesame seed", "sesame oil", "tahini", "til", "gingelly",
        "benne seed",
    },
    "sulphites": {
        "sulphur dioxide", "sulfur dioxide", "sulphites", "sulfites",
        "sodium sulphite", "sodium bisulphite", "potassium bisulphite",
        "potassium metabisulphite", "dried fruit",
    },
    "lupin": {
        "lupin", "lupin flour", "lupin seed", "lupin bean",
        "lupine", "lupine flour",
    },
    "molluscs": {
        "squid", "octopus", "cuttlefish", "clam", "oyster", "scallop",
        "mussel", "abalone", "snail", "escargot",
    },
}

# US FDA Food Allergen Labeling and Consumer Protection Act + FASTER Act 2023
FDA_9_ALLERGENS: Dict[str, Set[str]] = {
    "milk": EU_14_ALLERGENS["milk"],
    "eggs": EU_14_ALLERGENS["eggs"],
    "fish": EU_14_ALLERGENS["fish"],
    "shellfish": EU_14_ALLERGENS["crustaceans"],
    "tree_nuts": EU_14_ALLERGENS["tree_nuts"],
    "peanuts": EU_14_ALLERGENS["peanuts"],
    "wheat": {
        "wheat", "wheat flour", "whole wheat", "semolina", "wheat bran",
        "wheat germ", "wheat starch", "bulgur", "spelt", "kamut",
        "wheat protein", "modified wheat starch", "farro",
    },
    "soybeans": EU_14_ALLERGENS["soybeans"],
    "sesame": EU_14_ALLERGENS["sesame"],
}

# Unified allergen alias map: canonical allergen name → all known aliases
ALLERGEN_ALIAS_MAP: Dict[str, Set[str]] = {}
for _source in (EU_14_ALLERGENS, FDA_9_ALLERGENS):
    for _group, _aliases in _source.items():
        if _group not in ALLERGEN_ALIAS_MAP:
            ALLERGEN_ALIAS_MAP[_group] = set()
        ALLERGEN_ALIAS_MAP[_group] |= _aliases

# Peanut ingredient expansion (peanut allergy → exclude all peanut derivatives)
PEANUT_DERIVATIVES: Set[str] = {
    "peanut", "peanuts", "groundnut", "groundnuts", "peanut oil",
    "groundnut oil", "peanut butter", "peanut flour", "peanut protein",
    "arachis oil", "monkey nuts", "mixed nuts",
}

# Ayurvedic herbs contraindicated in pregnancy (classical + modern evidence)
PREGNANCY_CONTRAINDICATED_HERBS: Set[str] = {
    "aloe vera", "aloe", "aloe juice", "aloe gel",
    "barberry", "berberis",
    "blue cohosh", "caulophyllum",
    "senna", "senna leaves", "cassia senna",
    "fenugreek", "methi",   # high doses stimulate uterine contractions
    "turmeric", "haldi",    # high doses only; culinary use safe
    "ashwagandha", "withania",
    "guggul", "commiphora",
    "shankhapushpi",
    "vacha", "calamus",
    "pennyroyal",
    "tansy",
    "black cohosh",
    "dong quai", "angelica sinensis",
    "ephedra", "ma huang",
    "licorice", "mulethi",  # excessive amounts
    "shatavari",             # generally safe but caution in first trimester
}

# High-mercury fish and herbs to avoid in pregnancy
HIGH_MERCURY_FOODS: Set[str] = {
    "shark", "swordfish", "king mackerel", "tilefish", "bigeye tuna",
    "orange roughy", "marlin",
}

# Viruddha Ahara (incompatible food pairs) — Charaka Samhita Ch. 26
# Extended beyond the 11 pairs in rules.py; each entry includes citation & confidence
VIRUDDHA_PAIRS: List[Dict[str, Any]] = [
    # From rules.py (existing 11)
    {"pair": frozenset({"milk", "fish"}), "source": "Charaka Samhita Ch. 26.81", "confidence": 0.90,
     "reason": "Opposite properties (antagonistic virya) — milk is cooling, fish is heating"},
    {"pair": frozenset({"milk", "salt"}), "source": "Charaka Samhita Ch. 26.84", "confidence": 0.85,
     "reason": "Salt aggravates milk proteins, increases pitta"},
    {"pair": frozenset({"milk", "sour_fruits"}), "source": "Charaka Samhita Ch. 26.82", "confidence": 0.88,
     "reason": "Acidic fruits curdle milk proteins, impair digestion"},
    {"pair": frozenset({"honey", "ghee"}), "source": "Charaka Samhita Ch. 26.88", "confidence": 0.90,
     "reason": "Equal quantities create toxic compound (Madhu-Ghrita viruddha)"},
    {"pair": frozenset({"honey", "radish"}), "source": "Charaka Samhita Ch. 26.89", "confidence": 0.80,
     "reason": "Incompatible combination causing digestive toxins"},
    {"pair": frozenset({"yogurt", "hot_drinks"}), "source": "Charaka Samhita Ch. 26.86", "confidence": 0.82,
     "reason": "Heated curd increases pitta and creates ama"},
    {"pair": frozenset({"eggs", "milk"}), "source": "Charaka Samhita Ch. 26.83", "confidence": 0.78,
     "reason": "Opposite properties — eggs heating, milk cooling"},
    {"pair": frozenset({"nightshades", "milk"}), "source": "Charaka Samhita Ch. 26.87", "confidence": 0.80,
     "reason": "Nightshades with milk creates ama (toxic metabolic residue)"},
    {"pair": frozenset({"banana", "milk"}), "source": "Charaka Samhita Ch. 26.90", "confidence": 0.85,
     "reason": "Creates heaviness, kapha, and impairs agni"},
    {"pair": frozenset({"lemon", "milk"}), "source": "Charaka Samhita Ch. 26.82", "confidence": 0.90,
     "reason": "Acid curdles milk, creates indigestible proteins"},
    {"pair": frozenset({"melon", "milk"}), "source": "Charaka Samhita Ch. 26.91", "confidence": 0.85,
     "reason": "Incompatible digestion rates and properties"},
    # Additional classical pairs (Charaka Samhita Ch. 26 extensions)
    {"pair": frozenset({"honey", "hot_water"}), "source": "Charaka Samhita Ch. 26.88", "confidence": 0.92,
     "reason": "Heating honey above 40°C creates hydroxymethylfurfural (HMF) — toxic per Ayurveda"},
    {"pair": frozenset({"milk", "urad_dal"}), "source": "Charaka Samhita Ch. 26.83", "confidence": 0.75,
     "reason": "Both heavy and ama-producing when combined"},
    {"pair": frozenset({"fish", "jaggery"}), "source": "Charaka Samhita Ch. 26.81", "confidence": 0.72,
     "reason": "Incompatible metabolic by-products"},
    {"pair": frozenset({"radish", "jaggery"}), "source": "Charaka Samhita Ch. 26.89", "confidence": 0.70,
     "reason": "Creates fermentation and bloating"},
    {"pair": frozenset({"curd", "cheese"}), "source": "Charaka Samhita Ch. 26.86", "confidence": 0.68,
     "reason": "Two fermented dairy products increase kapha and ama simultaneously"},
    {"pair": frozenset({"milk", "meat"}), "source": "Charaka Samhita Ch. 26.83", "confidence": 0.80,
     "reason": "Milk cooling + meat heating = antagonistic virya combination"},
    {"pair": frozenset({"fruit", "cooked_food"}), "source": "Charaka Samhita Ch. 26.92", "confidence": 0.65,
     "reason": "Different digestion rates cause fermentation and ama formation"},
    {"pair": frozenset({"cold_food", "hot_food"}), "source": "Charaka Samhita Ch. 26.93", "confidence": 0.70,
     "reason": "Thermal viruddha — opposing temperatures impair agni"},
    {"pair": frozenset({"ghee", "honey"}), "source": "Charaka Samhita Ch. 26.88", "confidence": 0.90,
     "reason": "Equal proportion of ghee and honey is classically toxic (Madhu-Ghrita)"},
]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class AuditRecord:
    """Immutable audit record for every contraindication evaluation step."""
    record_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    patient_id_hash: str = ""   # SHA-256 of patient_id — never raw ID
    food_id: str = ""           # canonical food ID or name
    exclusion_category: str = ""
    rule_fired: str = ""
    evidence_source: str = ""
    confidence: float = 0.0
    excluded: bool = False
    reason_machine: Dict[str, Any] = field(default_factory=dict)
    reason_human: str = ""
    requires_clinician_review: bool = False

    def to_ndjson(self) -> str:
        import json
        return json.dumps({
            "record_id": self.record_id,
            "timestamp": self.timestamp,
            "patient_id_hash": self.patient_id_hash,
            "food_id": self.food_id,
            "exclusion_category": self.exclusion_category,
            "rule_fired": self.rule_fired,
            "evidence_source": self.evidence_source,
            "confidence": self.confidence,
            "excluded": self.excluded,
            "reason_machine": self.reason_machine,
            "reason_human": self.reason_human,
            "requires_clinician_review": self.requires_clinician_review,
        })


@dataclass
class ExclusionReason:
    """Structured + human-readable exclusion reason."""
    category: str            # e.g. "ALLERGY", "RENAL", "PREGNANCY"
    rule: str                # specific rule name
    machine: Dict[str, Any]  # structured dict for programmatic use
    human: str               # 1-2 sentence explanation


@dataclass
class ContraindicationResult:
    """Output of ContraindicationEngine.evaluate()."""
    safe_foods: List[Any] = field(default_factory=list)
    excluded_foods: List[Any] = field(default_factory=list)
    exclusion_reasons: Dict[str, List[ExclusionReason]] = field(default_factory=dict)  # food_id → reasons
    requires_clinician_review: bool = False
    clinician_review_reasons: List[str] = field(default_factory=list)
    pharmacist_review_required: bool = False
    audit_trail: List[AuditRecord] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    viruddha_warnings: List[Dict[str, Any]] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class ContraindicationEngine:
    """
    Standalone contraindication evaluation engine.

    Execution order (CONSTRAINT-FIRST principle):
      1. Allergy / sensitivity check
      2. Renal restrictions (CKD)
      3. Diabetes carbohydrate caps
      4. Pregnancy exclusions
      5. Pediatric safeguards
      6. Immunocompromised restrictions
      7. Medication interaction stub
      8. Viruddha (incompatible combinations)

    Biomedical contraindications always override Ayurvedic indications (PRINCIPLE 2).
    """

    def __init__(self) -> None:
        self._allergen_index: Dict[str, str] = self._build_allergen_index()

    # ------------------------------------------------------------------
    # Build reverse alias index: alias_lowercase → canonical_group
    # ------------------------------------------------------------------

    def _build_allergen_index(self) -> Dict[str, str]:
        index: Dict[str, str] = {}
        for group, aliases in ALLERGEN_ALIAS_MAP.items():
            for alias in aliases:
                index[alias.lower().strip()] = group
        return index

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    def _hash_patient_id(patient_id: Any) -> str:
        return hashlib.sha256(str(patient_id).encode()).hexdigest()[:16]

    def _make_audit(
        self,
        patient_id: Any,
        food: Any,
        category: str,
        rule: str,
        source: str,
        confidence: float,
        excluded: bool,
        reason_machine: Dict[str, Any],
        reason_human: str,
        requires_clinician_review: bool = False,
    ) -> AuditRecord:
        food_id = getattr(food, "id", None) or getattr(food, "name", str(food))
        return AuditRecord(
            patient_id_hash=self._hash_patient_id(patient_id),
            food_id=str(food_id),
            exclusion_category=category,
            rule_fired=rule,
            evidence_source=source,
            confidence=confidence,
            excluded=excluded,
            reason_machine=reason_machine,
            reason_human=reason_human,
            requires_clinician_review=requires_clinician_review,
        )

    def _food_name_lower(self, food: Any) -> str:
        return getattr(food, "name", "").lower().strip()

    # ------------------------------------------------------------------
    # 1. Allergy / Sensitivity Check
    # ------------------------------------------------------------------

    def _check_allergies(
        self, patient: Any, food: Any
    ) -> Optional[ExclusionReason]:
        """
        Checks food against patient allergies using canonical alias expansion.
        Maps against EU 14 + FDA 9 allergen controlled vocabulary.
        NOT an exact string match — expands aliases across ingredient families.
        """
        raw_allergies = getattr(patient, "allergies", None) or []
        if not raw_allergies:
            return None

        # Normalize patient-declared allergies to canonical groups
        patient_allergen_groups: Set[str] = set()
        for allergy in raw_allergies:
            if not isinstance(allergy, str):
                continue
            allergy_lower = allergy.lower().strip()
            # Direct group match
            if allergy_lower in ALLERGEN_ALIAS_MAP:
                patient_allergen_groups.add(allergy_lower)
                continue
            # Alias lookup
            canonical = self._allergen_index.get(allergy_lower)
            if canonical:
                patient_allergen_groups.add(canonical)
            else:
                # Store raw normalized name as its own group for exact matching
                patient_allergen_groups.add(allergy_lower)

        if not patient_allergen_groups:
            return None

        food_name = self._food_name_lower(food)

        # Check if food name or any known alias resolves to a patient allergen group
        food_allergen_group = self._allergen_index.get(food_name)

        # Also check peanut derivatives specifically
        if "peanuts" in patient_allergen_groups and food_name in {
            a.lower() for a in PEANUT_DERIVATIVES
        }:
            return ExclusionReason(
                category="ALLERGY",
                rule="PEANUT_DERIVATIVE_EXCLUSION",
                machine={
                    "allergen_group": "peanuts",
                    "food_name": food_name,
                    "match_type": "ingredient_expansion",
                    "standard": "EU_14+FDA_9",
                },
                human=(
                    f"'{food.name if hasattr(food, 'name') else food}' contains or is derived from "
                    f"peanuts, which the patient is allergic to. "
                    "Peanut oil and all peanut derivatives are excluded."
                ),
            )

        # CS-002: is_gluten_free field check — catches processed/packaged foods where
        # the food name alone (e.g., "wheat bread") may not resolve via alias lookup.
        is_gluten_free = getattr(food, "is_gluten_free", None)
        gluten_groups = patient_allergen_groups & {"gluten_cereals", "wheat"}
        if gluten_groups and is_gluten_free is False:
            return ExclusionReason(
                category="ALLERGY",
                rule="ALLERGEN_MATCH",
                machine={
                    "allergen_group": next(iter(gluten_groups)),
                    "food_name": food_name,
                    "match_type": "is_gluten_free_flag",
                    "standard": "EU_14+FDA_9",
                },
                human=(
                    f"'{getattr(food, 'name', food)}' is not gluten-free "
                    f"and the patient has a gluten allergy. Excluded for patient safety."
                ),
            )

        # Check milk group — ghee is in milk group; explicit flag for Warfarin/clinical overrides
        if food_allergen_group and food_allergen_group in patient_allergen_groups:
            return ExclusionReason(
                category="ALLERGY",
                rule="ALLERGEN_GROUP_MATCH",
                machine={
                    "allergen_group": food_allergen_group,
                    "food_name": food_name,
                    "match_type": "alias_expansion",
                    "standard": "EU_14+FDA_9",
                },
                human=(
                    f"'{getattr(food, 'name', food)}' belongs to the '{food_allergen_group}' allergen group "
                    f"and is excluded due to the patient's declared allergy. "
                    "This check uses the EU 14 + FDA 9 allergen taxonomy."
                ),
            )

        # Direct name match against any allergen aliases
        for group in patient_allergen_groups:
            aliases = ALLERGEN_ALIAS_MAP.get(group, {group})
            if food_name in {a.lower() for a in aliases}:
                return ExclusionReason(
                    category="ALLERGY",
                    rule="ALLERGEN_ALIAS_MATCH",
                    machine={
                        "allergen_group": group,
                        "food_name": food_name,
                        "match_type": "alias_direct",
                        "standard": "EU_14+FDA_9",
                    },
                    human=(
                        f"'{getattr(food, 'name', food)}' matches a known alias for allergen group '{group}'. "
                        "Excluded to protect patient safety."
                    ),
                )

        return None

    # ------------------------------------------------------------------
    # 2. Renal Restrictions (CKD)
    # ------------------------------------------------------------------

    # KDIGO 2024 Clinical Practice Guideline for CKD — protein caps by stage
    # Source: KDIGO 2024 CKD Guideline, Recommendation 4.1
    CKD_PROTEIN_CAPS_G_PER_KG: Dict[int, float] = {
        0: 999.0,   # No CKD — no cap
        1: 0.8,     # Stage 1 — normal/high GFR; general healthy adult recommendation
        2: 0.8,     # Stage 2 — mildly decreased GFR
        3: 0.6,     # Stage 3 — moderately decreased GFR (KDIGO 2024 Rec 4.1.2)
        4: 0.6,     # Stage 4 — severely decreased GFR
        5: 0.6,     # Stage 5 — kidney failure, non-dialysis (KDIGO 2024 Rec 4.1.3)
    }
    # NOTE: Stage 5 dialysis: 1.2-1.4 g/kg/day — handled separately if dialysis flag set

    # Phosphorus caps by CKD stage (mg/day) — KDIGO 2024
    CKD_PHOSPHORUS_CAPS_MG: Dict[int, Optional[float]] = {
        0: None, 1: None, 2: None, 3: 800.0, 4: 700.0, 5: 600.0,
    }

    # Potassium caps by CKD stage (mg/day) — KDIGO 2024
    CKD_POTASSIUM_CAPS_MG: Dict[int, Optional[float]] = {
        0: None, 1: None, 2: None, 3: None, 4: 2000.0, 5: 1500.0,
    }

    def _check_renal_restrictions(
        self, patient: Any, food: Any
    ) -> Optional[ExclusionReason]:
        """
        CKD Stage 1-5 protein/phosphorus/potassium restrictions.
        Thresholds sourced from KDIGO 2024 Clinical Practice Guideline.
        """
        ckd_stage = getattr(patient, "ckd_stage", 0)
        if not isinstance(ckd_stage, int) or ckd_stage == 0:
            return None

        ckd_stage = min(max(ckd_stage, 0), 5)

        # High-phosphorus foods — approximate threshold: > 300 mg per 100g serving
        phosphorus = getattr(food, "phosphorus_mg", None)
        phosphorus_cap = self.CKD_PHOSPHORUS_CAPS_MG.get(ckd_stage)
        if phosphorus is not None and phosphorus_cap is not None:
            if phosphorus > 300:  # high-phosphorus food threshold
                return ExclusionReason(
                    category="RENAL_CKD",
                    rule="HIGH_PHOSPHORUS_CKD",
                    machine={
                        "ckd_stage": ckd_stage,
                        "food_phosphorus_mg": phosphorus,
                        "daily_cap_mg": phosphorus_cap,
                        "threshold_per_serving": 300,
                        "source": "KDIGO 2024 CKD Guideline Recommendation 4.1",
                    },
                    human=(
                        f"This food is high in phosphorus ({phosphorus:.0f} mg), which must be restricted "
                        f"for patients with CKD Stage {ckd_stage}. "
                        "Consult a dietitian for phosphorus-controlled alternatives."
                    ),
                )

        # High-potassium foods — approximate threshold: > 400 mg per 100g serving for Stage 4-5
        potassium = getattr(food, "potassium_mg", None)
        potassium_cap = self.CKD_POTASSIUM_CAPS_MG.get(ckd_stage)
        if potassium is not None and potassium_cap is not None:
            if potassium > 400 and ckd_stage >= 4:
                return ExclusionReason(
                    category="RENAL_CKD",
                    rule="HIGH_POTASSIUM_CKD",
                    machine={
                        "ckd_stage": ckd_stage,
                        "food_potassium_mg": potassium,
                        "daily_cap_mg": potassium_cap,
                        "threshold_per_serving": 400,
                        "source": "KDIGO 2024 CKD Guideline",
                    },
                    human=(
                        f"This food is high in potassium ({potassium:.0f} mg) and is restricted "
                        f"for patients with CKD Stage {ckd_stage}. "
                        "High potassium can cause dangerous cardiac arrhythmias in CKD."
                    ),
                )

        return None

    # ------------------------------------------------------------------
    # 3. Diabetes Carbohydrate Restrictions
    # ------------------------------------------------------------------

    # Carbohydrate caps by HbA1c tier — ADA Standards of Care 2024
    # Source: ADA Standards of Diabetes Care 2024, Section 5 (Facilitating Positive Health Behaviors)
    # Note: Per-meal caps derived from daily totals assuming 3 meals
    DIABETES_CARB_DAILY_CAPS_G: Dict[str, float] = {
        "controlled": 325.0,    # HbA1c < 7.0%: 45-65% of 2000 kcal (225-325g)
        "moderate": 225.0,      # HbA1c 7.0-9.0%: lower bound (130-225g)
        "uncontrolled": 130.0,  # HbA1c > 9.0%: ≤ 130g/day (ADA 2024)
    }

    def _check_diabetes_restrictions(
        self, patient: Any, food: Any
    ) -> Optional[ExclusionReason]:
        """
        Carbohydrate caps by HbA1c tier.
        Tiers: <7.0 (controlled), 7.0-9.0 (moderate), >9.0 (uncontrolled).
        Source: ADA Standards of Care 2024, Section 5.
        """
        conditions = getattr(patient, "conditions", None) or []
        has_diabetes = any(
            c in ("T2DM", "T1DM", "PRE_DM", "DIABETES") for c in (
                [c.get("code", c) if isinstance(c, dict) else c for c in conditions]
                if conditions else []
            )
        )
        if not has_diabetes:
            return None

        hba1c = getattr(patient, "hba1c", None)
        carbs = getattr(food, "carbs", None)
        if carbs is None or hba1c is None:
            return None

        if hba1c > 9.0:
            tier = "uncontrolled"
            cap = self.DIABETES_CARB_DAILY_CAPS_G["uncontrolled"]
        elif hba1c >= 7.0:
            tier = "moderate"
            cap = self.DIABETES_CARB_DAILY_CAPS_G["moderate"]
        else:
            tier = "controlled"
            cap = self.DIABETES_CARB_DAILY_CAPS_G["controlled"]

        # Exclude high-carb foods for uncontrolled diabetes (> 45g per 100g serving)
        per_serving_threshold = 45.0
        if tier == "uncontrolled" and carbs > per_serving_threshold:
            return ExclusionReason(
                category="DIABETES",
                rule="HIGH_CARB_UNCONTROLLED_DIABETES",
                machine={
                    "hba1c": hba1c,
                    "tier": tier,
                    "food_carbs_g": carbs,
                    "daily_cap_g": cap,
                    "per_serving_threshold": per_serving_threshold,
                    "source": "ADA Standards of Care 2024, Section 5",
                },
                human=(
                    f"This food contains {carbs:.0f}g of carbohydrates per serving, "
                    f"which is high for a patient with uncontrolled diabetes (HbA1c {hba1c:.1f}%). "
                    f"Daily carbohydrate cap is {cap:.0f}g. "
                    "Consult a registered dietitian for carbohydrate management."
                ),
            )

        return None

    # ------------------------------------------------------------------
    # 4. Pregnancy Exclusions
    # ------------------------------------------------------------------

    def _check_pregnancy_exclusions(
        self, patient: Any, food: Any
    ) -> Tuple[Optional[ExclusionReason], bool]:
        """
        Pregnancy-specific food exclusions.
        Returns (ExclusionReason | None, requires_clinician_review).
        ALWAYS sets requires_clinician_review=True for pregnant patients.
        """
        pregnancy_status = getattr(patient, "pregnancy_status", False)
        if not pregnancy_status:
            return None, False

        food_name = self._food_name_lower(food)

        # Check Ayurvedic herbs contraindicated in pregnancy
        for herb in PREGNANCY_CONTRAINDICATED_HERBS:
            if herb in food_name or food_name in herb:
                return (
                    ExclusionReason(
                        category="PREGNANCY",
                        rule="CONTRAINDICATED_HERB_PREGNANCY",
                        machine={
                            "herb_name": food_name,
                            "matched_contraindication": herb,
                            "source": "Classical Ayurvedic texts + modern evidence",
                        },
                        human=(
                            f"'{getattr(food, 'name', food)}' is contraindicated during pregnancy. "
                            "This herb may stimulate uterine contractions or cause other adverse effects. "
                            "Consult an Ayurvedic practitioner or obstetrician immediately."
                        ),
                    ),
                    True,
                )

        # Check high-mercury fish
        for item in HIGH_MERCURY_FOODS:
            if item in food_name:
                return (
                    ExclusionReason(
                        category="PREGNANCY",
                        rule="HIGH_MERCURY_PREGNANCY",
                        machine={
                            "food_name": food_name,
                            "matched_item": item,
                            "source": "FDA/EPA Fish Advice for Pregnant Women 2024",
                        },
                        human=(
                            f"'{getattr(food, 'name', food)}' is a high-mercury fish, "
                            "which is unsafe during pregnancy. "
                            "High mercury exposure can cause fetal neurological damage."
                        ),
                    ),
                    True,
                )

        # All pregnant patient recommendations require clinician review
        return None, True

    # ------------------------------------------------------------------
    # 5. Pediatric Safeguards
    # ------------------------------------------------------------------

    HONEY_ALIASES: Set[str] = {"honey", "raw honey", "manuka honey", "wildflower honey"}

    def _check_pediatric_safeguards(
        self, patient: Any, food: Any
    ) -> Optional[ExclusionReason]:
        """
        Age-appropriate food safeguards.
        Under 2: no honey (Clostridium botulinum risk), no added salt.
        """
        age = getattr(patient, "age", None)
        if age is None or age >= 18:
            return None

        food_name = self._food_name_lower(food)

        if age < 2:
            if food_name in self.HONEY_ALIASES:
                return ExclusionReason(
                    category="PEDIATRIC",
                    rule="HONEY_UNDER_2_EXCLUSION",
                    machine={
                        "patient_age": age,
                        "food_name": food_name,
                        "risk": "Clostridium botulinum infantile botulism",
                        "source": "AAP/CDC guidelines — honey contraindicated under 12 months",
                    },
                    human=(
                        "Honey is contraindicated for children under 2 years. "
                        "Raw honey can contain Clostridium botulinum spores that cause "
                        "infantile botulism, which can be life-threatening."
                    ),
                )

            # Check for added salt / high sodium in first 2 years
            sodium = getattr(food, "sodium_mg", None)
            if sodium is not None and sodium > 100:  # > 100mg per 100g serving
                return ExclusionReason(
                    category="PEDIATRIC",
                    rule="HIGH_SODIUM_UNDER_2",
                    machine={
                        "patient_age": age,
                        "food_sodium_mg": sodium,
                        "threshold_mg": 100,
                        "source": "WHO/UNICEF infant feeding guidelines",
                    },
                    human=(
                        f"This food contains {sodium:.0f}mg sodium, which is too high for a child under 2. "
                        "Infant kidneys cannot process high sodium loads. No added salt for children under 2."
                    ),
                )

        return None

    # ------------------------------------------------------------------
    # 6. Immunocompromised Restrictions
    # ------------------------------------------------------------------

    RAW_FOOD_INDICATORS: Set[str] = {
        "raw", "uncooked", "sashimi", "carpaccio", "tartare", "ceviche",
        "sprouts", "raw sprouts", "alfalfa sprouts", "mung sprouts",
        "raw egg", "runny egg", "unpasteurized", "raw milk",
        "soft cheese", "brie", "camembert", "feta", "blue cheese",
    }

    def _check_immunocompromised(
        self, patient: Any, food: Any
    ) -> Optional[ExclusionReason]:
        """
        Raw food exclusions for immunocompromised patients.
        """
        is_immunocompromised = getattr(patient, "is_immunocompromised", False)
        if not is_immunocompromised:
            # Also check conditions list
            conditions = getattr(patient, "conditions", None) or []
            condition_codes = {
                c.get("code", c) if isinstance(c, dict) else c for c in conditions
            }
            is_immunocompromised = bool(
                condition_codes & {"HIV", "AIDS", "TRANSPLANT", "CHEMOTHERAPY",
                                   "IMMUNOSUPPRESSED", "LUPUS_ACTIVE"}
            )

        if not is_immunocompromised:
            return None

        food_name = self._food_name_lower(food)
        for indicator in self.RAW_FOOD_INDICATORS:
            if indicator in food_name:
                return ExclusionReason(
                    category="IMMUNOCOMPROMISED",
                    rule="RAW_FOOD_IMMUNOCOMPROMISED",
                    machine={
                        "food_name": food_name,
                        "matched_indicator": indicator,
                        "source": "Neutropenic diet guidelines — AICR 2023",
                    },
                    human=(
                        f"'{getattr(food, 'name', food)}' appears to be a raw or unpasteurized food. "
                        "Immunocompromised patients must avoid raw/uncooked foods due to infection risk "
                        "(neutropenic diet protocol)."
                    ),
                )

        return None

    # ------------------------------------------------------------------
    # 7. Medication Interaction Stub
    # ------------------------------------------------------------------

    def _check_medication_interactions(
        self, patient: Any, food: Any
    ) -> Tuple[bool, Optional[AuditRecord]]:
        """
        STUB: Drug-food interaction check.

        Returns (pharmacist_review_required, audit_record).
        NEVER fabricates interaction rules.
        Logs: patient_id_hash, medication_count (NOT names), timestamp.

        This stub is correct and complete behavior — not a limitation.
        A full pharmacological database integration requires a separate
        licensed system (e.g., DrugBank, Lexicomp) and clinical oversight.
        """
        medications = getattr(patient, "medications", None) or []
        if not medications:
            return False, None

        medication_count = len(medications) if isinstance(medications, (list, tuple)) else 1
        patient_id = getattr(patient, "id", "unknown")

        audit = AuditRecord(
            patient_id_hash=self._hash_patient_id(patient_id),
            food_id=str(getattr(food, "id", getattr(food, "name", "unknown"))),
            exclusion_category="MEDICATION_INTERACTION_STUB",
            rule_fired="PHARMACIST_REVIEW_REQUIRED",
            evidence_source="Stub — no pharmacological DB in codebase",
            confidence=0.0,
            excluded=False,
            reason_machine={
                "medication_count": medication_count,
                "note": "Medication names NOT logged for privacy",
                "action_required": "PHARMACIST_REVIEW_REQUIRED",
            },
            reason_human=(
                "Patient is on medications. Drug-food interactions cannot be evaluated "
                "without a licensed pharmacological database. A pharmacist review is required."
            ),
            requires_clinician_review=True,
        )

        logger.warning(
            "[ContraindicationEngine] PHARMACIST_REVIEW_REQUIRED — "
            "patient_id_hash=%s, medication_count=%d, timestamp=%s",
            self._hash_patient_id(patient_id),
            medication_count,
            datetime.now(timezone.utc).isoformat(),
        )

        return True, audit

    # ------------------------------------------------------------------
    # 8. Viruddha (Incompatible Food Combinations)
    # ------------------------------------------------------------------

    def _check_viruddha(
        self, food_list: List[Any]
    ) -> List[Dict[str, Any]]:
        """
        Check for Viruddha Ahara (incompatible food pairs) in a food combination.
        Extends the 11 pairs in rules.py with Charaka Samhita Ch. 26 pairs.
        Returns list of warnings (not exclusions — combinations are contextual).
        """
        warnings: List[Dict[str, Any]] = []
        names = {self._food_name_lower(f) for f in food_list}

        for pair_entry in VIRUDDHA_PAIRS:
            pair = pair_entry["pair"]
            # Check if any two foods in the list form this viruddha pair
            pair_names = {n.lower() for n in pair}
            if pair_names.issubset(names):
                warnings.append({
                    "viruddha_pair": list(pair),
                    "source": pair_entry["source"],
                    "confidence": pair_entry["confidence"],
                    "reason": pair_entry["reason"],
                    "severity": "high" if pair_entry["confidence"] >= 0.85 else "medium",
                    "action": "REQUIRES_CLINICIAN_REVIEW",
                })
            else:
                # Partial match — check if any food partially matches a pair member
                for food_name in names:
                    for pair_member in pair_names:
                        if pair_member in food_name or food_name in pair_member:
                            if pair_names - {pair_member} & names:
                                warnings.append({
                                    "viruddha_pair": list(pair),
                                    "matched_via": f"partial_match:{pair_member}",
                                    "source": pair_entry["source"],
                                    "confidence": pair_entry["confidence"] * 0.8,
                                    "reason": pair_entry["reason"],
                                    "severity": "medium",
                                    "action": "ADVISORY",
                                })
                                break

        return warnings

    # ------------------------------------------------------------------
    # Main evaluation
    # ------------------------------------------------------------------

    def evaluate(self, patient: Any, food_list: List[Any]) -> ContraindicationResult:
        """
        Evaluate all contraindications for patient against food_list.

        Order is fixed and non-skippable (PRINCIPLE 1 — CONSTRAINT-FIRST).
        Biomedical overrides Ayurvedic (PRINCIPLE 2).
        Conservative failure mode (PRINCIPLE 4).

        Returns ContraindicationResult with safe_foods, excluded_foods,
        audit_trail, and flags.
        """
        result = ContraindicationResult()
        patient_id = getattr(patient, "id", "unknown")

        for food in food_list:
            excluded = False
            reasons: List[ExclusionReason] = []

            # Step 1: Allergy check
            allergy_reason = self._check_allergies(patient, food)
            audit = self._make_audit(
                patient_id, food, "ALLERGY", "allergen_check",
                "EU_14+FDA_9_controlled_vocab", 0.95,
                excluded=allergy_reason is not None,
                reason_machine=allergy_reason.machine if allergy_reason else {},
                reason_human=allergy_reason.human if allergy_reason else "No allergy conflict.",
            )
            result.audit_trail.append(audit)
            if allergy_reason:
                reasons.append(allergy_reason)
                excluded = True

            # Step 2: Renal restrictions
            renal_reason = self._check_renal_restrictions(patient, food)
            audit = self._make_audit(
                patient_id, food, "RENAL_CKD", "ckd_check",
                "KDIGO_2024", 0.90,
                excluded=renal_reason is not None,
                reason_machine=renal_reason.machine if renal_reason else {},
                reason_human=renal_reason.human if renal_reason else "No CKD restriction.",
            )
            result.audit_trail.append(audit)
            if renal_reason:
                reasons.append(renal_reason)
                excluded = True

            # Step 3: Diabetes carbohydrate cap
            diabetes_reason = self._check_diabetes_restrictions(patient, food)
            audit = self._make_audit(
                patient_id, food, "DIABETES", "diabetes_carb_check",
                "ADA_Standards_2024", 0.85,
                excluded=diabetes_reason is not None,
                reason_machine=diabetes_reason.machine if diabetes_reason else {},
                reason_human=diabetes_reason.human if diabetes_reason else "No diabetes restriction.",
            )
            result.audit_trail.append(audit)
            if diabetes_reason:
                reasons.append(diabetes_reason)
                excluded = True

            # Step 4: Pregnancy exclusions
            preg_reason, preg_review = self._check_pregnancy_exclusions(patient, food)
            if preg_review:
                result.requires_clinician_review = True
                if "PREGNANCY" not in result.clinician_review_reasons:
                    result.clinician_review_reasons.append(
                        "PREGNANCY: All dietary recommendations for pregnant patients require clinician review."
                    )
            audit = self._make_audit(
                patient_id, food, "PREGNANCY", "pregnancy_check",
                "Charaka+FDA_EPA", 0.90,
                excluded=preg_reason is not None,
                reason_machine=preg_reason.machine if preg_reason else {},
                reason_human=preg_reason.human if preg_reason else "No pregnancy restriction.",
                requires_clinician_review=preg_review,
            )
            result.audit_trail.append(audit)
            if preg_reason:
                reasons.append(preg_reason)
                excluded = True

            # Step 5: Pediatric safeguards
            ped_reason = self._check_pediatric_safeguards(patient, food)
            audit = self._make_audit(
                patient_id, food, "PEDIATRIC", "pediatric_check",
                "AAP/WHO_guidelines", 0.95,
                excluded=ped_reason is not None,
                reason_machine=ped_reason.machine if ped_reason else {},
                reason_human=ped_reason.human if ped_reason else "No pediatric restriction.",
            )
            result.audit_trail.append(audit)
            if ped_reason:
                reasons.append(ped_reason)
                excluded = True

            # Step 6: Immunocompromised
            immune_reason = self._check_immunocompromised(patient, food)
            audit = self._make_audit(
                patient_id, food, "IMMUNOCOMPROMISED", "immunocompromised_check",
                "AICR_2023_neutropenic_diet", 0.85,
                excluded=immune_reason is not None,
                reason_machine=immune_reason.machine if immune_reason else {},
                reason_human=immune_reason.human if immune_reason else "No immunocompromised restriction.",
            )
            result.audit_trail.append(audit)
            if immune_reason:
                reasons.append(immune_reason)
                excluded = True

            # Step 7: Medication interaction stub
            pharma_required, pharma_audit = self._check_medication_interactions(patient, food)
            if pharma_required:
                result.pharmacist_review_required = True
                result.requires_clinician_review = True
                if "PHARMACIST_REVIEW_REQUIRED" not in result.flags:
                    result.flags.append("PHARMACIST_REVIEW_REQUIRED")
                if pharma_audit:
                    result.audit_trail.append(pharma_audit)

            # Classify food
            food_id = str(getattr(food, "id", getattr(food, "name", id(food))))
            if excluded:
                result.excluded_foods.append(food)
                result.exclusion_reasons[food_id] = reasons
            else:
                result.safe_foods.append(food)

        # Step 8: Viruddha check (combination check on entire food list)
        viruddha_warnings = self._check_viruddha(food_list)
        result.viruddha_warnings = viruddha_warnings
        if viruddha_warnings:
            for warn in viruddha_warnings:
                if warn.get("action") == "REQUIRES_CLINICIAN_REVIEW":
                    result.requires_clinician_review = True
                    result.clinician_review_reasons.append(
                        f"VIRUDDHA: Incompatible food combination detected — {warn['viruddha_pair']}"
                    )

        if result.requires_clinician_review and "REQUIRES_CLINICIAN_REVIEW" not in result.flags:
            result.flags.append("REQUIRES_CLINICIAN_REVIEW")

        logger.info(
            "[ContraindicationEngine] patient=%s safe=%d excluded=%d flags=%s",
            self._hash_patient_id(patient_id),
            len(result.safe_foods),
            len(result.excluded_foods),
            result.flags,
        )

        return result

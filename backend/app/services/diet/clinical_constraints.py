"""
clinical_constraints.py — Layer 0: Clinical Constraint Engine
==============================================================
Runs **before** dosha / viruddha / KG scoring.  Given a patient's
medical histories, surgical histories, dietary preference and free-form
food restrictions, it returns:

* ``excluded_food_ids``  — hard set of food IDs to remove from candidates
* ``nutrient_caps``      — per-nutrient daily ceilings the optimizer must honour
* ``calorie_factor``     — multiplier applied to default meal calorie budgets
* ``meal_pattern``       — ``"standard"`` (3 meals) or ``"frequent_small"`` (6)
* ``protein_floor_g``    — minimum daily protein grams (e.g. post-bariatric)
* ``warnings``           — list[Warning] that flow into the plan response

Design principles:
  • Pure functions — no DB writes, no side-effects.
  • Composable     — each condition / surgery handler returns partial
                     ``_ConstraintPatch``; patches are merged with
                     *strictest-wins* (minimum cap, maximum exclusion).
  • Fail-open      — unknown condition_code / surgery_code is logged and
                     skipped; generation always continues.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.models.food import Food
from app.constants.ayurvedic_terms import CONDITION_RULES

if TYPE_CHECKING:
    from app.models.patient import Patient

from app.services.diet.rules import Warning

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# Value objects
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class NutrientCaps:
    """
    Per-day nutrient ceilings.  ``None`` = uncapped.
    When two conditions both cap the same nutrient, the **lower** value wins.
    """
    calories_kcal: float | None = None
    carbs_g: float | None = None
    protein_g: float | None = None
    fat_g: float | None = None
    sodium_mg: float | None = None
    potassium_mg: float | None = None
    phosphorus_mg: float | None = None
    cholesterol_mg: float | None = None
    purine_mg: float | None = None
    sugar_g: float | None = None
    fiber_min_g: float | None = None   # floor, not cap — merged with max()

    def merge(self, other: NutrientCaps) -> NutrientCaps:
        """Return a new NutrientCaps taking the strictest of both."""
        def _min_opt(a: float | None, b: float | None) -> float | None:
            if a is None:
                return b
            if b is None:
                return a
            return min(a, b)

        def _max_opt(a: float | None, b: float | None) -> float | None:
            if a is None:
                return b
            if b is None:
                return a
            return max(a, b)

        return NutrientCaps(
            calories_kcal=_min_opt(self.calories_kcal, other.calories_kcal),
            carbs_g=_min_opt(self.carbs_g, other.carbs_g),
            protein_g=_min_opt(self.protein_g, other.protein_g),
            fat_g=_min_opt(self.fat_g, other.fat_g),
            sodium_mg=_min_opt(self.sodium_mg, other.sodium_mg),
            potassium_mg=_min_opt(self.potassium_mg, other.potassium_mg),
            phosphorus_mg=_min_opt(self.phosphorus_mg, other.phosphorus_mg),
            cholesterol_mg=_min_opt(self.cholesterol_mg, other.cholesterol_mg),
            purine_mg=_min_opt(self.purine_mg, other.purine_mg),
            sugar_g=_min_opt(self.sugar_g, other.sugar_g),
            fiber_min_g=_max_opt(self.fiber_min_g, other.fiber_min_g),
        )


@dataclass
class ClinicalProfile:
    """
    Aggregated output of the clinical constraint engine.
    Passed downstream to the filter → scorer → optimizer → presenter pipeline.
    """
    excluded_food_ids: set = field(default_factory=set)
    nutrient_caps: NutrientCaps = field(default_factory=NutrientCaps)
    calorie_factor: float = 1.0          # multiplier for default meal budgets
    meal_pattern: str = "standard"       # "standard" | "frequent_small"
    protein_floor_g: float = 0.0         # minimum daily protein
    warnings: list[Warning] = field(default_factory=list)
    active_condition_codes: list[str] = field(default_factory=list)
    active_surgery_codes: list[str] = field(default_factory=list)
    ayurvedic_overrides: dict = field(default_factory=dict)  # prefer_rasa, prefer_guna, prefer_virya


@dataclass
class _ConstraintPatch:
    """
    Internal intermediate result from a single condition/surgery handler.
    Merged into the final ClinicalProfile by the engine.
    """
    exclude_ids: set = field(default_factory=set)
    nutrient_caps: NutrientCaps = field(default_factory=NutrientCaps)
    calorie_factor: float = 1.0
    meal_pattern: str | None = None       # None = no preference
    protein_floor_g: float = 0.0
    warnings: list[Warning] = field(default_factory=list)
    ayurvedic_overrides: dict = field(default_factory=dict)  # prefer_rasa, prefer_guna, prefer_virya


# ═══════════════════════════════════════════════════════════════════════════
# Main engine
# ═══════════════════════════════════════════════════════════════════════════

class ClinicalConstraintEngine:
    """
    Stateless engine.  Call ``evaluate(patient, foods)`` to get a
    ``ClinicalProfile`` that feeds into the downstream pipeline.
    """

    # Map condition_code → handler method name
    _CONDITION_HANDLERS: dict[str, str] = {
        "T2DM":           "_h_diabetes",
        "T1DM":           "_h_diabetes",
        "PRE_DM":         "_h_prediabetes",
        "HTN":            "_h_hypertension",
        "CKD_1":          "_h_ckd",
        "CKD_2":          "_h_ckd",
        "CKD_3":          "_h_ckd",
        "CKD_3A":         "_h_ckd",
        "CKD_3B":         "_h_ckd",
        "CKD_4":          "_h_ckd",
        "CKD_5":          "_h_ckd",
        "GOUT":           "_h_gout",
        "HYPERURICEMIA":  "_h_gout",
        "HYPOTHYROID":    "_h_hypothyroid",
        "HYPERTHYROID":   "_h_hyperthyroid",
        "PCOS":           "_h_pcos",
        "OBESITY":        "_h_obesity",
        "NAFLD":          "_h_nafld",
        "HYPERLIPIDEMIA": "_h_hyperlipidemia",
        "DYSLIPIDEMIA":   "_h_hyperlipidemia",
        "IBS":            "_h_ibs",
        "CELIAC":         "_h_celiac",
        "KIDNEY_STONES":  "_h_kidney_stones",
        "GALLSTONES":     "_h_gallstones",
        "HEART_FAILURE":  "_h_heart_failure",
        "CAD":            "_h_cad",
        "LIVER_CIRRHOSIS": "_h_liver_cirrhosis",
        "ANEMIA_IRON":    "_h_anemia",
        "OSTEOPOROSIS":   "_h_osteoporosis",
        "GASTRITIS":      "_h_gastritis",
        "PEPTIC_ULCER":   "_h_gastritis",
        "AMAVATA":        "_h_amavata",
        "RA":             "_h_amavata",
    }

    _SURGERY_HANDLERS: dict[str, str] = {
        "CHOLECYSTECTOMY":  "_s_cholecystectomy",
        "BARIATRIC_SLEEVE": "_s_bariatric",
        "BARIATRIC_RYGB":   "_s_bariatric",
        "BARIATRIC_BAND":   "_s_bariatric",
        "NEPHRECTOMY":      "_s_nephrectomy",
        "CARDIAC_SURGERY":  "_s_cardiac_surgery",
        "GI_RESECTION":     "_s_gi_resection",
        "THYROIDECTOMY":    "_s_thyroidectomy",
    }

    # ------------------------------------------------------------------
    # Ayurvedic helper — applies CONDITION_RULES exclusions
    # ------------------------------------------------------------------

    def _apply_ayurvedic_filter(
        self,
        condition_key: str,
        foods: list[Food],
    ) -> set[int]:
        """
        Return food IDs that should be excluded based on CONDITION_RULES.
        Checks apathya_for, rasa, guna, virya, is_abhishyandi, ama_forming.
        """
        rule = CONDITION_RULES.get(condition_key)
        if not rule:
            return set()

        exclude_ids: set[int] = set()
        for f in foods:
            # 1. apathya_for check (highest priority)
            apathya = f.apathya_for if f.apathya_for else []
            if condition_key in apathya:
                exclude_ids.add(f.id)
                continue

            # 2. Forbidden rasa
            f_rasa = set(f.rasa) if f.rasa else set()
            if rule.get("exclude_rasa") and f_rasa & set(rule["exclude_rasa"]):
                exclude_ids.add(f.id)
                continue

            # 3. Forbidden guna
            f_guna = set(f.derived_guna) if f.derived_guna else set()
            if rule.get("exclude_guna") and f_guna & set(rule["exclude_guna"]):
                exclude_ids.add(f.id)
                continue

            # 4. Forbidden virya
            if rule.get("exclude_virya") and f.virya in rule["exclude_virya"]:
                exclude_ids.add(f.id)
                continue

            # 5. Abhishyandi check
            if rule.get("exclude_abhishyandi") and f.is_abhishyandi:
                exclude_ids.add(f.id)
                continue

            # 6. Ama-forming check
            if rule.get("exclude_ama_forming") and f.ama_forming:
                exclude_ids.add(f.id)
                continue

        return exclude_ids

    def _get_ayurvedic_promotions(self, condition_key: str) -> dict:
        """
        Return preferred rasa/guna/virya for a condition (for scoring hints).
        """
        rule = CONDITION_RULES.get(condition_key, {})
        return {
            "prefer_rasa": rule.get("prefer_rasa", []),
            "prefer_guna": rule.get("prefer_guna", []),
            "prefer_virya": rule.get("prefer_virya", []),
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate(self, patient: Patient, foods: list[Food]) -> ClinicalProfile:
        """
        Evaluate all clinical constraints for *patient* against *foods*.

        Returns a ``ClinicalProfile`` with the merged result of every
        active condition, surgery, dietary preference, and food restriction.
        """
        profile = ClinicalProfile()
        food_index = {f.id: f for f in foods}
        patches: list[_ConstraintPatch] = []

        # 1 ─ Dietary preference  (hardest filter — runs first)
        pref_patch = self._apply_dietary_preference(patient, foods)
        if pref_patch:
            patches.append(pref_patch)

        # 2 ─ Free-form food restrictions
        restr_patch = self._apply_food_restrictions(patient, foods)
        if restr_patch:
            patches.append(restr_patch)

        # 3 ─ Medical conditions
        for mh in (patient.medical_histories or []):
            if not mh.is_active:
                continue
            code = (mh.condition_code or "").strip().upper()
            handler_name = self._CONDITION_HANDLERS.get(code)
            if handler_name is None:
                logger.info(
                    "[Clinical] Unknown condition_code '%s' for patient %s — skipping",
                    code, patient.id,
                )
                continue
            handler = getattr(self, handler_name)
            try:
                patch: _ConstraintPatch = handler(mh, foods)
                patches.append(patch)
                profile.active_condition_codes.append(code)
            except Exception as exc:
                logger.warning(
                    "[Clinical] Handler %s failed for patient %s: %s",
                    handler_name, patient.id, exc,
                )

        # 4 ─ Surgical histories
        for sh in (patient.surgical_histories or []):
            if not sh.is_active:
                continue
            code = (sh.surgery_code or "").strip().upper()
            handler_name = self._SURGERY_HANDLERS.get(code)
            if handler_name is None:
                logger.info(
                    "[Clinical] Unknown surgery_code '%s' for patient %s — skipping",
                    code, patient.id,
                )
                continue
            handler = getattr(self, handler_name)
            try:
                patch = handler(sh, foods)
                patches.append(patch)
                profile.active_surgery_codes.append(code)
            except Exception as exc:
                logger.warning(
                    "[Clinical] Surgery handler %s failed for patient %s: %s",
                    handler_name, patient.id, exc,
                )

        # 5 ─ Merge all patches
        profile = self._merge_patches(patches, profile)

        logger.info(
            "[Clinical] Profile for patient %s: %d excluded, %d conditions, %d surgeries, "
            "cal_factor=%.2f, meal_pattern=%s, protein_floor=%.0fg",
            patient.id,
            len(profile.excluded_food_ids),
            len(profile.active_condition_codes),
            len(profile.active_surgery_codes),
            profile.calorie_factor,
            profile.meal_pattern,
            profile.protein_floor_g,
        )
        return profile

    # ------------------------------------------------------------------
    # Merge logic
    # ------------------------------------------------------------------

    @staticmethod
    def _merge_patches(
        patches: list[_ConstraintPatch],
        profile: ClinicalProfile,
    ) -> ClinicalProfile:
        """Merge all patches: union exclusions, strictest nutrient caps, lowest calorie factor."""
        for p in patches:
            profile.excluded_food_ids |= p.exclude_ids
            profile.nutrient_caps = profile.nutrient_caps.merge(p.nutrient_caps)
            profile.calorie_factor = min(profile.calorie_factor, p.calorie_factor)
            if p.protein_floor_g > profile.protein_floor_g:
                profile.protein_floor_g = p.protein_floor_g
            if p.meal_pattern and p.meal_pattern != "standard":
                profile.meal_pattern = p.meal_pattern
            profile.warnings.extend(p.warnings)
            # Merge ayurvedic_overrides (union of preferences)
            if p.ayurvedic_overrides:
                for key in ("prefer_rasa", "prefer_guna", "prefer_virya"):
                    existing = profile.ayurvedic_overrides.get(key, [])
                    new_vals = p.ayurvedic_overrides.get(key, [])
                    profile.ayurvedic_overrides[key] = list(set(existing) | set(new_vals))
        return profile

    # ==================================================================
    # DIETARY PREFERENCE HANDLERS
    # ==================================================================

    def _apply_dietary_preference(
        self, patient: Patient, foods: list[Food],
    ) -> _ConstraintPatch | None:
        pref = getattr(patient, "dietary_preference", None)
        if pref is None:
            return None

        pref_value = pref.value if hasattr(pref, "value") else str(pref)
        exclude_ids: set = set()
        label = pref_value.lower()

        for f in foods:
            if label == "veg":
                if f.has_meat or f.has_seafood or f.has_egg:
                    exclude_ids.add(f.id)
            elif label == "vegan":
                if not f.is_vegan:
                    # is_vegan=None treated as unknown → keep
                    if f.is_vegan is False:
                        exclude_ids.add(f.id)
            elif label == "jain":
                if f.is_jain_safe is False:
                    exclude_ids.add(f.id)
            elif label == "eggetarian":
                if f.has_meat or f.has_seafood:
                    exclude_ids.add(f.id)
            # non_veg → no food-type restriction

        if exclude_ids:
            return _ConstraintPatch(
                exclude_ids=exclude_ids,
                warnings=[Warning(
                    type="dietary_preference",
                    severity="low",
                    message=f"Dietary preference '{pref_value}': {len(exclude_ids)} food(s) excluded.",
                )],
            )
        return None

    # ==================================================================
    # FREE-FORM FOOD RESTRICTION HANDLERS
    # ==================================================================

    # Maps restriction keywords → (food attribute, value that triggers exclusion)
    _RESTRICTION_MAP: dict[str, tuple[str, object]] = {
        "gluten_free":     ("is_gluten_free", False),
        "no_gluten":       ("is_gluten_free", False),
        "no_nightshades":  ("is_nightshade", True),
        "no_nightshade":   ("is_nightshade", True),
        "no_goitrogens":   ("is_goitrogen", True),
        "no_goitrogen":    ("is_goitrogen", True),
        "no_meat":         ("has_meat", True),
        "no_seafood":      ("has_seafood", True),
        "no_egg":          ("has_egg", True),
        "no_dairy":        ("is_vegan", False),     # rough proxy
        "low_purine":      ("purine_content", "high"),
        "low_oxalate":     ("oxalate_content", "high"),
    }

    def _apply_food_restrictions(
        self, patient: Patient, foods: list[Food],
    ) -> _ConstraintPatch | None:
        restrictions = getattr(patient, "food_restrictions", None) or []
        if not restrictions:
            return None

        exclude_ids: set = set()
        applied: list[str] = []

        for restriction in restrictions:
            key = restriction.strip().lower().replace(" ", "_")
            mapping = self._RESTRICTION_MAP.get(key)
            if mapping is None:
                logger.info("[Clinical] Unknown food_restriction '%s' — skipping", restriction)
                continue

            attr, trigger_val = mapping
            for f in foods:
                val = getattr(f, attr, None)
                if val is not None and val == trigger_val:
                    exclude_ids.add(f.id)
            applied.append(restriction)

        if exclude_ids:
            return _ConstraintPatch(
                exclude_ids=exclude_ids,
                warnings=[Warning(
                    type="food_restriction",
                    severity="low",
                    message=(
                        f"Food restrictions [{', '.join(applied)}]: "
                        f"{len(exclude_ids)} food(s) excluded."
                    ),
                )],
            )
        return None

    # ==================================================================
    # MEDICAL CONDITION HANDLERS
    # ==================================================================

    # Each handler receives (medical_history_row, all_foods) and returns
    # a _ConstraintPatch.  Lab values on the MH row allow severity-aware
    # tuning (e.g. stricter carb cap when HbA1c > 9).

    def _h_diabetes(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """T2DM / T1DM — low GI, carb restriction, sugar limit."""
        hba1c = mh.hba1c or 7.0
        severity = (mh.severity or "moderate").lower()

        # Carb cap based on HbA1c / severity (Modern nutrient cap for HOW MUCH)
        if hba1c >= 9.0 or severity == "severe":
            carb_cap = 130.0      # very strict
            sugar_cap = 15.0
            cal_factor = 0.90
            sev = "high"
        elif hba1c >= 7.5 or severity == "moderate":
            carb_cap = 180.0
            sugar_cap = 25.0
            cal_factor = 0.95
            sev = "medium"
        else:
            carb_cap = 220.0
            sugar_cap = 35.0
            cal_factor = 1.0
            sev = "medium"

        # Ayurvedic Exclusion: PRAMEHA apathya or (Madhura rasa + Guru guna)
        exclude_ids: set = set()
        for f in foods:
            apathya = f.apathya_for if f.apathya_for else []
            if "PRAMEHA" in apathya:
                exclude_ids.add(f.id)
            else:
                rasa = f.rasa if f.rasa else []
                guna = f.derived_guna if f.derived_guna else []
                if "madhura" in rasa and "guru" in guna:
                    exclude_ids.add(f.id)

        warnings = [Warning(
            type="clinical_diabetes",
            severity=sev,
            message=(
                f"Prameha (Diabetes, HbA1c {hba1c:.1f}%): "
                f"carbs ≤{carb_cap:.0f}g, sugar ≤{sugar_cap:.0f}g. "
                f"Ayurvedic rules active: {len(exclude_ids)} Madhura/Guru foods excluded."
            ),
        )]

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                carbs_g=carb_cap,
                sugar_g=sugar_cap,
                fiber_min_g=25.0,  # high fiber is protective
            ),
            calorie_factor=cal_factor,
            warnings=warnings,
        )

    def _h_prediabetes(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """PRE_DM — moderate carb restriction, favour low GI."""
        exclude_ids: set = set()
        for f in foods:
            apathya = f.apathya_for if f.apathya_for else []
            if "PRAMEHA" in apathya:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                carbs_g=250.0,
                sugar_g=40.0,
                fiber_min_g=25.0,
            ),
            warnings=[Warning(
                type="clinical_prediabetes",
                severity="medium",
                message="Pre-diabetes (Early Prameha): moderate carb restriction, Apathya foods limited.",
            )],
        )

    def _h_hypertension(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """HTN — sodium restriction (DASH-aligned) + Lavana Rasa restriction."""
        bp_sys = mh.bp_systolic or 140
        severity = (mh.severity or "moderate").lower()

        if bp_sys >= 160 or severity == "severe":
            sodium_cap = 1500.0
        else:
            sodium_cap = 2000.0

        # Ayurvedic: exclude Lavana (salty) rasa dominant foods
        exclude_ids: set = set()
        for f in foods:
            f_rasa = set(f.rasa) if f.rasa else set()
            # Lavana rasa increases fluid retention, aggravates HTN
            if "lavana" in f_rasa:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                sodium_mg=sodium_cap,
                potassium_mg=4700.0,   # DASH target (floor, not cap — but kept as ref)
                fiber_min_g=30.0,
            ),
            warnings=[Warning(
                type="clinical_hypertension",
                severity="high" if bp_sys >= 160 else "medium",
                message=(
                    f"Hypertension (BP {bp_sys:.0f}): sodium ≤{sodium_cap:.0f}mg/day (DASH). "
                    f"Lavana Rasa foods excluded ({len(exclude_ids)})."
                ),
            )],
        )

    def _h_ckd(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """
        CKD stages 1–5 — progressive protein, potassium, phosphorus restriction.
        Uses eGFR when available; falls back to condition_code stage.
        Ayurvedic: MUTRAKRICHRA apathya exclusion + Lavana Rasa restriction.
        """
        egfr = mh.egfr
        code = (mh.condition_code or "").upper()

        # Determine CKD stage from eGFR or code
        if egfr is not None:
            if egfr >= 90:
                stage = 1
            elif egfr >= 60:
                stage = 2
            elif egfr >= 30:
                stage = 3
            elif egfr >= 15:
                stage = 4
            else:
                stage = 5
        else:
            # Parse from code: CKD_3, CKD_3A, CKD_3B, CKD_4, CKD_5
            stage = 3  # default
            for s in (5, 4, 3, 2, 1):
                if str(s) in code:
                    stage = s
                    break

        # Protein restriction tightens with stage
        protein_caps = {1: None, 2: 80.0, 3: 60.0, 4: 45.0, 5: 40.0}
        potassium_caps = {1: None, 2: None, 3: 3000.0, 4: 2500.0, 5: 2000.0}
        phosphorus_caps = {1: None, 2: None, 3: 1000.0, 4: 800.0, 5: 700.0}
        sodium_caps = {1: 2300.0, 2: 2300.0, 3: 2000.0, 4: 1800.0, 5: 1500.0}

        # Ayurvedic exclusions: MUTRAKRICHRA apathya + Lavana Rasa
        exclude_ids = self._apply_ayurvedic_filter("MUTRAKRICHRA", foods)
        for f in foods:
            f_rasa = set(f.rasa) if f.rasa else set()
            if "lavana" in f_rasa:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                protein_g=protein_caps.get(stage),
                potassium_mg=potassium_caps.get(stage),
                phosphorus_mg=phosphorus_caps.get(stage),
                sodium_mg=sodium_caps.get(stage),
            ),
            warnings=[Warning(
                type="clinical_ckd",
                severity="high" if stage >= 4 else "medium",
                message=(
                    f"CKD (Mutrakrichra) stage {stage}"
                    f"{' (eGFR ' + str(int(egfr)) + ')' if egfr else ''}: "
                    f"protein ≤{protein_caps.get(stage, 'N/A')}g, "
                    f"Na ≤{sodium_caps.get(stage, 'N/A')}mg/day. "
                    f"Ayurvedic: {len(exclude_ids)} Mutrakrichra-apathya/Lavana foods excluded."
                ),
            )],
        )

    def _h_gout(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """GOUT (Vatarakta) — exclude high-purine foods AND Ayurvedic Apathya."""
        uric_acid = mh.uric_acid or 7.0

        exclude_ids: set = set()
        for f in foods:
            purine = (f.purine_content or "").lower()
            apathya = f.apathya_for if f.apathya_for else []
            rasa = f.rasa if f.rasa else []
            dominant_rasa = rasa[0] if rasa else ""

            if purine == "high" or "VATARAKTA" in apathya:
                exclude_ids.add(f.id)
            elif dominant_rasa in ["amla", "lavana", "katu"] and f.is_abhishyandi:
                exclude_ids.add(f.id)

        severity_str = "high" if uric_acid >= 9 else "medium"
        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(purine_mg=200.0),
            warnings=[Warning(
                type="clinical_gout",
                severity=severity_str,
                message=(
                    f"Vatarakta (Gout, uric acid {uric_acid:.1f}): "
                    f"{len(exclude_ids)} food(s) excluded (High-Purine / Apathya / Abhishyandi)."
                ),
            )],
        )

    def _h_hypothyroid(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """
        HYPOTHYROID — restrict raw goitrogens, favour iodine-rich foods.
        Ayurvedic: Katu (pungent) rasa and Ushna (hot) virya preferred to stimulate Agni.
        """
        tsh = mh.tsh or 6.0

        exclude_ids: set = set()
        for f in foods:
            if f.is_goitrogen:
                exclude_ids.add(f.id)

        # Count preferred Ayurvedic foods for messaging
        katu_ushna_count = 0
        for f in foods:
            if f.id not in exclude_ids:
                f_rasa = set(f.rasa) if f.rasa else set()
                if "katu" in f_rasa or f.virya == "ushna":
                    katu_ushna_count += 1

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            ayurvedic_overrides={"prefer_rasa": ["katu"], "prefer_virya": ["ushna"]},
            warnings=[Warning(
                type="clinical_hypothyroid",
                severity="medium",
                message=(
                    f"Hypothyroidism (TSH {tsh:.1f}): "
                    f"{len(exclude_ids)} goitrogenic food(s) excluded. "
                    f"Katu Rasa & Ushna Virya foods preferred ({katu_ushna_count} available)."
                ),
            )],
        )

    def _h_hyperthyroid(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """HYPERTHYROID — include goitrogens (they slow thyroid), restrict iodine."""
        # Opposite of hypothyroid: goitrogens are actually helpful
        return _ConstraintPatch(
            warnings=[Warning(
                type="clinical_hyperthyroid",
                severity="medium",
                message=(
                    "Hyperthyroidism: goitrogenic foods (cruciferous) encouraged; "
                    "limit iodine-rich foods (seaweed, iodised salt)."
                ),
            )],
        )

    def _h_pcos(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """
        PCOS — low GI, anti-inflammatory, moderate calorie restriction.
        Ayurvedic: MEDOROGA protocol — avoid Guru+Snigdha+Madhura, prefer Tikta/Kashaya/Katu.
        """
        exclude_ids: set = set()

        # Modern: high GI exclusion
        for f in foods:
            if f.glycemic_index and f.glycemic_index > 65:
                exclude_ids.add(f.id)

        # Ayurvedic: MEDOROGA apathya + Kapha-aggravating properties
        medoroga_excluded = self._apply_ayurvedic_filter("MEDOROGA", foods)
        exclude_ids |= medoroga_excluded

        # Additional: exclude Guru + Snigdha + Madhura combo
        for f in foods:
            if f.id in exclude_ids:
                continue
            f_guna = set(f.derived_guna) if f.derived_guna else set()
            f_rasa = set(f.rasa) if f.rasa else set()
            # Heavy + oily + sweet = Kapha-increasing → avoid
            if "guru" in f_guna and "snigdha" in f_guna and "madhura" in f_rasa:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                carbs_g=200.0,
                sugar_g=30.0,
                fiber_min_g=25.0,
            ),
            calorie_factor=0.90,
            ayurvedic_overrides={"prefer_rasa": ["tikta", "kashaya", "katu"]},
            warnings=[Warning(
                type="clinical_pcos",
                severity="medium",
                message=(
                    f"PCOS (Medoroga protocol): low-GI, anti-inflammatory diet; "
                    f"{len(exclude_ids)} food(s) excluded (high-GI/Guru-Snigdha-Madhura). "
                    f"Tikta/Kashaya/Katu rasas preferred."
                ),
            )],
        )

    def _h_obesity(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """OBESITY — caloric deficit based on BMI."""
        bmi = mh.bmi or 32.0

        if bmi >= 40:
            cal_factor = 0.70
            severity = "high"
        elif bmi >= 35:
            cal_factor = 0.78
            severity = "high"
        elif bmi >= 30:
            cal_factor = 0.85
            severity = "medium"
        else:
            cal_factor = 0.90
            severity = "medium"

        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(
                fat_g=50.0,
                sugar_g=25.0,
                fiber_min_g=30.0,
            ),
            calorie_factor=cal_factor,
            warnings=[Warning(
                type="clinical_obesity",
                severity=severity,
                message=f"Obesity (BMI {bmi:.1f}): calorie budget ×{cal_factor:.2f}, fat ≤50g/day.",
            )],
        )

    def _h_nafld(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """NAFLD (Yakritodara) — exclude Apathya, Abhishyandi + Snigdha/Guru."""
        exclude_ids: set = set()
        for f in foods:
            apathya = f.apathya_for if f.apathya_for else []
            guna = f.derived_guna if f.derived_guna else []
            
            if "YAKRITODARA" in apathya:
                exclude_ids.add(f.id)
            elif f.is_abhishyandi and ("snigdha" in guna or "guru" in guna):
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                fat_g=45.0,
                sugar_g=20.0,
                fiber_min_g=25.0,
            ),
            calorie_factor=0.90,
            warnings=[Warning(
                type="clinical_nafld",
                severity="medium",
                message=(
                    f"Yakritodara (NAFLD): low-fat, low-fructose. "
                    f"Ayurvedic rules active: {len(exclude_ids)} Apathya/Abhishyandi foods excluded."
                ),
            )],
        )

    def _h_amavata(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """AMAVATA (RA) — Ama-reducing diet, exclude Abhishyandi and Guru-Snigdha."""
        exclude_ids: set = set()
        for f in foods:
            apathya = f.apathya_for if f.apathya_for else []
            
            if "AMAVATA" in apathya or getattr(f, "ama_forming", False) or getattr(f, "is_abhishyandi", False):
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            warnings=[Warning(
                type="clinical_amavata",
                severity="high",
                message=(
                    f"Amavata (Rheumatoid Arthritis) protocol: Ama-reducing diet active. "
                    f"Abhishyandi, Ama-forming, and Guru-Snigdha foods excluded ({len(exclude_ids)})."
                ),
            )],
        )

    def _h_hyperlipidemia(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """
        HYPERLIPIDEMIA / DYSLIPIDEMIA — restrict saturated fat, cholesterol.
        Ayurvedic: MEDOROGA protocol + exclude Abhishyandi foods (channel-blocking).
        """
        ldl = mh.cholesterol_ldl or 160
        tg = mh.triglycerides or 200

        fat_cap = 55.0 if ldl < 190 else 40.0
        chol_cap = 200.0 if ldl < 190 else 150.0

        # Ayurvedic: MEDOROGA apathya + Abhishyandi exclusion
        exclude_ids = self._apply_ayurvedic_filter("MEDOROGA", foods)
        for f in foods:
            if f.is_abhishyandi:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                fat_g=fat_cap,
                cholesterol_mg=chol_cap,
                fiber_min_g=25.0,
            ),
            ayurvedic_overrides={"prefer_rasa": ["tikta", "katu"], "prefer_guna": ["laghu", "ruksha"]},
            warnings=[Warning(
                type="clinical_hyperlipidemia",
                severity="high" if ldl >= 190 else "medium",
                message=(
                    f"Hyperlipidemia (LDL {ldl:.0f}, TG {tg:.0f}): "
                    f"fat ≤{fat_cap:.0f}g, cholesterol ≤{chol_cap:.0f}mg/day. "
                    f"Ayurvedic: {len(exclude_ids)} Medoroga-apathya/Abhishyandi foods excluded."
                ),
            )],
        )

    def _h_ibs(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """IBS — advisory low-FODMAP guidance (no food-level flags yet)."""
        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(fiber_min_g=20.0),
            warnings=[Warning(
                type="clinical_ibs",
                severity="medium",
                message=(
                    "IBS: low-FODMAP phase recommended. Avoid excess garlic, onion, "
                    "wheat, legumes in large portions. Consult dietitian for elimination phase."
                ),
            )],
        )

    def _h_celiac(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """CELIAC — strict gluten-free mandatory."""
        exclude_ids: set = set()
        for f in foods:
            if f.is_gluten_free is False:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            warnings=[Warning(
                type="clinical_celiac",
                severity="critical",
                message=f"Celiac disease: strict gluten-free; {len(exclude_ids)} food(s) excluded.",
            )],
        )

    def _h_kidney_stones(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """
        KIDNEY_STONES — restrict high-oxalate foods.
        Ayurvedic: ASHMARI protocol — exclude Madhura+Guru combo, prefer Tikta/Kashaya.
        """
        exclude_ids: set = set()

        # Modern: high-oxalate exclusion
        for f in foods:
            ox = (f.oxalate_content or "").lower()
            if ox == "high":
                exclude_ids.add(f.id)

        # Ayurvedic: ASHMARI apathya
        ashmari_excluded = self._apply_ayurvedic_filter("ASHMARI", foods)
        exclude_ids |= ashmari_excluded

        # Additional: Madhura + Guru combo (stone-promoting)
        for f in foods:
            if f.id in exclude_ids:
                continue
            f_guna = set(f.derived_guna) if f.derived_guna else set()
            f_rasa = set(f.rasa) if f.rasa else set()
            if "madhura" in f_rasa and "guru" in f_guna:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(sodium_mg=2300.0),
            ayurvedic_overrides={"prefer_rasa": ["tikta", "kashaya"]},
            warnings=[Warning(
                type="clinical_kidney_stones",
                severity="medium",
                message=(
                    f"Kidney stones (Ashmari): {len(exclude_ids)} food(s) excluded "
                    f"(high-oxalate/Madhura-Guru). Tikta/Kashaya rasas preferred."
                ),
            )],
        )

    def _h_gallstones(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """GALLSTONES — low fat to reduce biliary colic."""
        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(fat_g=40.0),
            warnings=[Warning(
                type="clinical_gallstones",
                severity="medium",
                message="Gallstones: fat ≤40g/day to reduce biliary colic.",
            )],
        )

    def _h_heart_failure(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """HEART_FAILURE — strict sodium, fluid-aware."""
        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(
                sodium_mg=1500.0,
                fat_g=50.0,
            ),
            warnings=[Warning(
                type="clinical_heart_failure",
                severity="high",
                message="Heart failure: sodium ≤1500mg/day, low-fat, fluid-conscious diet.",
            )],
        )

    def _h_cad(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """CAD (Coronary Artery Disease) — heart-healthy diet."""
        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(
                fat_g=50.0,
                cholesterol_mg=200.0,
                sodium_mg=2000.0,
                fiber_min_g=25.0,
            ),
            warnings=[Warning(
                type="clinical_cad",
                severity="high",
                message="CAD: heart-healthy diet — low fat, low cholesterol, high fibre.",
            )],
        )

    def _h_liver_cirrhosis(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """LIVER_CIRRHOSIS — moderate protein (avoid excess), sodium restriction."""
        severity = (mh.severity or "moderate").lower()
        protein_cap = 50.0 if severity == "severe" else 70.0
        sodium_cap = 1500.0 if severity == "severe" else 2000.0

        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(
                protein_g=protein_cap,
                sodium_mg=sodium_cap,
            ),
            meal_pattern="frequent_small",
            warnings=[Warning(
                type="clinical_cirrhosis",
                severity="high" if severity == "severe" else "medium",
                message=(
                    f"Liver cirrhosis ({severity}): protein ≤{protein_cap:.0f}g, "
                    f"sodium ≤{sodium_cap:.0f}mg; frequent small meals recommended."
                ),
            )],
        )

    def _h_anemia(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """ANEMIA_IRON — favour iron-rich foods; advisory only."""
        return _ConstraintPatch(
            warnings=[Warning(
                type="clinical_anemia",
                severity="medium",
                message=(
                    "Iron-deficiency anemia: prioritise iron-rich foods (leafy greens, "
                    "lentils, dates, jaggery). Pair with vitamin C for absorption."
                ),
            )],
        )

    def _h_osteoporosis(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """OSTEOPOROSIS — calcium/vitamin D focus; advisory."""
        return _ConstraintPatch(
            warnings=[Warning(
                type="clinical_osteoporosis",
                severity="medium",
                message=(
                    "Osteoporosis: prioritise calcium-rich foods (dairy, ragi, sesame). "
                    "Limit excess sodium and caffeine (calcium loss)."
                ),
            )],
            nutrient_caps=NutrientCaps(sodium_mg=2300.0),
        )

    def _h_gastritis(self, mh, foods: list[Food]) -> _ConstraintPatch:
        """GASTRITIS / PEPTIC_ULCER — avoid highly spicy / acidic foods."""
        # No food-level flags for spice currently; advisory warning
        return _ConstraintPatch(
            meal_pattern="frequent_small",
            warnings=[Warning(
                type="clinical_gastritis",
                severity="medium",
                message=(
                    "Gastritis/peptic ulcer: avoid very spicy, fried, and acidic foods. "
                    "Small frequent meals recommended."
                ),
            )],
        )

    # ==================================================================
    # SURGICAL HISTORY HANDLERS
    # ==================================================================

    def _s_cholecystectomy(self, sh, foods: list[Food]) -> _ConstraintPatch:
        """Post-cholecystectomy — low fat diet, especially first 6 months."""
        months = sh.months_post_op or 3.0

        if months <= 3:
            fat_cap = 25.0
            severity = "high"
        elif months <= 12:
            fat_cap = 40.0
            severity = "medium"
        else:
            fat_cap = 55.0
            severity = "low"

        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(fat_g=fat_cap),
            meal_pattern="frequent_small" if months <= 6 else None,
            warnings=[Warning(
                type="surgical_cholecystectomy",
                severity=severity,
                message=(
                    f"Post-cholecystectomy ({months:.0f}mo): fat ≤{fat_cap:.0f}g/day"
                    + (", frequent small meals" if months <= 6 else "")
                    + "."
                ),
            )],
        )

    def _s_bariatric(self, sh, foods: list[Food]) -> _ConstraintPatch:
        """
        Post-bariatric surgery — phased approach:
          0-3 mo:  liquid/soft, tiny portions, 60g+ protein
          3-6 mo:  soft solids, small frequent meals, 70g+ protein
          6+ mo:   regular texture, moderate portions, 60g+ protein
        """
        months = sh.months_post_op or 3.0
        surgery_type = (sh.surgery_type or sh.surgery_code or "").lower()

        if months <= 3:
            cal_factor = 0.50
            protein_floor = 60.0
            meal_pattern = "frequent_small"
            phase = "early recovery (liquid/soft)"
        elif months <= 6:
            cal_factor = 0.65
            protein_floor = 70.0
            meal_pattern = "frequent_small"
            phase = "soft-solid transition"
        elif months <= 12:
            cal_factor = 0.75
            protein_floor = 60.0
            meal_pattern = "frequent_small"
            phase = "solid foods, small meals"
        else:
            cal_factor = 0.80
            protein_floor = 60.0
            meal_pattern = "standard"
            phase = "long-term maintenance"

        # Exclude high-sugar (dumping syndrome risk)
        exclude_ids: set = set()
        for f in foods:
            if f.glycemic_index and f.glycemic_index > 65 and months <= 12:
                exclude_ids.add(f.id)

        return _ConstraintPatch(
            exclude_ids=exclude_ids,
            nutrient_caps=NutrientCaps(
                sugar_g=15.0 if months <= 6 else 25.0,
                fat_g=40.0,
            ),
            calorie_factor=cal_factor,
            meal_pattern=meal_pattern,
            protein_floor_g=protein_floor,
            warnings=[Warning(
                type="surgical_bariatric",
                severity="high" if months <= 6 else "medium",
                message=(
                    f"Post-bariatric ({surgery_type}, {months:.0f}mo — {phase}): "
                    f"cal ×{cal_factor:.2f}, protein ≥{protein_floor:.0f}g, "
                    f"sugar ≤{15 if months <= 6 else 25}g."
                ),
            )],
        )

    def _s_nephrectomy(self, sh, foods: list[Food]) -> _ConstraintPatch:
        """Post-nephrectomy — protein restriction to protect remaining kidney."""
        months = sh.months_post_op or 6.0

        protein_cap = 50.0 if months <= 6 else 60.0

        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(
                protein_g=protein_cap,
                sodium_mg=2000.0,
            ),
            warnings=[Warning(
                type="surgical_nephrectomy",
                severity="high" if months <= 6 else "medium",
                message=(
                    f"Post-nephrectomy ({months:.0f}mo): protein ≤{protein_cap:.0f}g, "
                    f"sodium ≤2000mg to protect remaining kidney."
                ),
            )],
        )

    def _s_cardiac_surgery(self, sh, foods: list[Food]) -> _ConstraintPatch:
        """Post-cardiac surgery — heart-healthy recovery diet."""
        months = sh.months_post_op or 3.0

        return _ConstraintPatch(
            nutrient_caps=NutrientCaps(
                fat_g=45.0,
                sodium_mg=1500.0,
                cholesterol_mg=200.0,
            ),
            meal_pattern="frequent_small" if months <= 3 else None,
            warnings=[Warning(
                type="surgical_cardiac",
                severity="high" if months <= 3 else "medium",
                message=(
                    f"Post-cardiac surgery ({months:.0f}mo): low-fat, low-sodium recovery diet."
                ),
            )],
        )

    def _s_gi_resection(self, sh, foods: list[Food]) -> _ConstraintPatch:
        """Post-GI resection — small meals, gradual fibre reintroduction."""
        months = sh.months_post_op or 3.0

        return _ConstraintPatch(
            meal_pattern="frequent_small",
            nutrient_caps=NutrientCaps(
                fiber_min_g=10.0 if months <= 3 else 20.0,
            ),
            calorie_factor=0.85 if months <= 3 else 0.95,
            warnings=[Warning(
                type="surgical_gi_resection",
                severity="high" if months <= 3 else "medium",
                message=(
                    f"Post-GI resection ({months:.0f}mo): frequent small meals, "
                    f"gradual fibre reintroduction."
                ),
            )],
        )

    def _s_thyroidectomy(self, sh, foods: list[Food]) -> _ConstraintPatch:
        """Post-thyroidectomy — calcium monitoring, easy-to-swallow foods early."""
        months = sh.months_post_op or 1.0

        return _ConstraintPatch(
            meal_pattern="frequent_small" if months <= 1 else None,
            warnings=[Warning(
                type="surgical_thyroidectomy",
                severity="medium",
                message=(
                    f"Post-thyroidectomy ({months:.0f}mo): monitor calcium levels, "
                    f"soft foods if early recovery."
                ),
            )],
        )

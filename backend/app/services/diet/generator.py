"""
generator.py — Layer 6: Thin Orchestrator
==========================================
Public API consumed by the router.  Exactly the same interface as
the legacy DietGenerator: DietGenerator(db).generate_plan(patient_id) → dict.

Call sequence:
  1. PatientRepository    → patient object
  2. FoodRepository       → all food rows
  3. Filter (3-tier)      → candidate pool
  4. FoodScorer           → ScoredEntry list
  5. MealOptimizer        → MealBuild × 3
  6. KGRuleEngine         → KG warnings
  7. compute_plan_confidence → PlanScore
  8. collect_plan_warnings   → list[Warning]
  9. build_plan_response     → dict  (presenter)
"""

from __future__ import annotations

import logging
from sqlalchemy.orm import Session

from app.models.food import Food
from app.services.recommendation.CLINICAL_CONSTRAINT_ENGINE import (
    ClinicalConstraintEngine as PathyaCCE,
)
from app.services.diet.optimizer import (
    MealOptimizer,
    ScoredEntry,
    get_category_group,
)
from app.services.diet.presenter import build_plan_response
from app.services.diet.repository import FoodRepository, PatientRepository
from app.services.diet.rules import (
    DoshaRuleEngine,
    KGRuleEngine,
    PathyaEngine,
    ViruddhaEngine,
    Warning,
    _dosha_list,
)
from app.services.diet.scorer import (
    FoodScorer,
    collect_plan_warnings,
    compute_plan_confidence,
    resolve_weights,
)

logger = logging.getLogger(__name__)

# Minimum candidate pool size before filter relaxation
_MIN_CANDIDATES = 8


class DietGenerator:
    """
    Generates an Ayurvedic diet plan for a patient.

    Usage:
        generator = DietGenerator(db)
        plan_dict = generator.generate_plan(patient_id)
    """

    def __init__(self, db: Session) -> None:
        self._db = db
        self._dosha_engine = DoshaRuleEngine(db_session=db)
        self._viruddha_engine = ViruddhaEngine()
        self._pathya_engine = PathyaEngine()
        self._kg_engine = KGRuleEngine()
        self._cce = PathyaCCE(db_session=db)
        self._weights = resolve_weights()
        # FoodScorer is created per-plan (needs patient_age), see generate_plan()
        self._optimizer = MealOptimizer(self._viruddha_engine)

    # -----------------------------------------------------------------------
    # Public entry point
    # -----------------------------------------------------------------------

    def generate_plan(self, patient_id: str) -> dict:
        """
        Generate a full 3-meal Ayurvedic diet plan.

        Returns a dict matching the legacy engine contract so the router
        requires zero changes.
        """
        # --- 1. Fetch patient ---
        patient = PatientRepository(self._db).get_by_id(patient_id)
        if not patient:
            raise ValueError("Patient not found")
        prakriti = patient.prakriti
        if not prakriti:
            raise ValueError("Patient Prakriti is not set. Please update patient profile first.")

        dominant_doshas = _dosha_list(prakriti)

        # --- Create per-plan scorer with patient age for age/season modulation ---
        scorer = FoodScorer(
            dosha_engine=self._dosha_engine,
            viruddha_engine=self._viruddha_engine,
            pathya_engine=self._pathya_engine,
            kg_engine=self._kg_engine,
            weights=self._weights,
            patient_age=patient.age,
        )

        # --- 2. Fetch all foods ---
        all_foods = FoodRepository(self._db).get_all()

        # --- 3. Three-tier candidate filtering ---
        candidate_pool = self._filter_candidates(all_foods, patient.allergies or [], prakriti, dominant_doshas)

        # --- 3b. Clinical pathya/apathya filter (912-rule Joshi knowledge base) ---
        # KG aggravating set computed here so it can serve as a hard veto in 3b
        aggravating_set = self._kg_engine.aggravating_foods(prakriti)
        patient_conditions = self._cce.get_patient_conditions(patient)
        filtered: list[Food] = []
        apathya_removed = 0
        kg_vetoed = 0
        for food in candidate_pool:
            # Fix B3: KG hard-veto — foods the knowledge graph confirms aggravate this
            # prakriti are excluded before scoring, not merely penalised afterwards.
            if food.name.lower() in aggravating_set:
                logger.info("[CCE] KG hard-veto: '%s' aggravates %s", food.name, prakriti)
                kg_vetoed += 1
                continue
            is_ap, reason = self._cce.is_food_apathya(food.name, patient_conditions, food.category or "")
            if is_ap:
                logger.info("[CCE] Apathya removed '%s': %s", food.name, reason)
                apathya_removed += 1
            else:
                boost = self._cce.get_pathya_boost(food.name, patient_conditions)
                if boost > 0:
                    try:
                        food._pathya_boost = boost
                    except (AttributeError, TypeError):
                        pass
                filtered.append(food)
        logger.info(
            "[CCE] Filter summary: KG-vetoed=%d, Apathya-removed=%d, Pool=%d (was %d)",
            kg_vetoed, apathya_removed, len(filtered), len(candidate_pool),
        )
        candidate_pool = filtered

        # --- 4. Score each candidate ---
        # aggravating_set already computed above
        scored_pool: list[ScoredEntry] = []
        for food in candidate_pool:
            sc = scorer.score(food, prakriti, dominant_doshas, aggravating_set)
            scored_pool.append(ScoredEntry(
                food=food,
                composite_score=sc.composite_score,
                kg_score=sc.kg_score,
                aggravation_penalty=sc.aggravation_penalty,
                kg_component=sc.kg_component,
                rule_effect=sc.rule_effect,
                rule_score=sc.rule_score,
                rule_component=sc.rule_component,
                taste_dosha_score=sc.taste_dosha_score,
                nutrient_alignment_score=sc.nutrient_alignment_score,
                viruddha_risk_penalty=sc.viruddha_risk_penalty,
                pathya_apathya_class=sc.pathya_apathya_class,
                pathya_apathya_reason=sc.pathya_apathya_reason,
                pathya_component=sc.pathya_component,
                ml_score_raw=sc.ml_score_raw,
                ml_component=sc.ml_component,
            ))

        # Rank descending: composite → kg_component → food name (stable tie-break)
        scored_pool.sort(
            key=lambda e: (e.composite_score, e.kg_component, e.food.name.lower()),
            reverse=True,
        )

        # --- 5. Build meals ---
        used_ids: set[int] = set()
        breakfast_build = self._optimizer.build_meal(scored_pool, "Breakfast", dominant_doshas, used_ids)
        lunch_build     = self._optimizer.build_meal(scored_pool, "Lunch",     dominant_doshas, used_ids)
        dinner_build    = self._optimizer.build_meal(scored_pool, "Dinner",    dominant_doshas, used_ids)

        # --- 6. KG warnings for all selected foods ---
        all_selected_names = (
            [e.food.name for e in breakfast_build.selected]
            + [e.food.name for e in lunch_build.selected]
            + [e.food.name for e in dinner_build.selected]
        )
        kg_warnings: list[Warning] = self._kg_engine.get_warnings(all_selected_names, prakriti)

        # --- 7. Plan confidence ---
        plan_score = compute_plan_confidence(
            [breakfast_build, lunch_build, dinner_build],
            prakriti,
            dominant_doshas,
        )

        # --- 8. Aggregate structured warnings ---
        all_warnings = collect_plan_warnings(
            [breakfast_build, lunch_build, dinner_build],
            kg_warnings,
            plan_score,
            dominant_doshas,
        )

        # --- 8b. Calorie floor check — Fix B5 ---
        # Vata patients need ≥ 1600 kcal/day; Pitta/Kapha ≥ 1400 kcal/day.
        total_eff_cal = sum(
            sum(
                (e.food.calories or 0)
                * _get_serving_grams(e.food)
                / 100.0
                * _get_dry_factor(e.food)
                for e in build.selected
            )
            for build in [breakfast_build, lunch_build, dinner_build]
        )
        cal_floor = 1600.0 if "vata" in prakriti.lower() else 1400.0
        if total_eff_cal < cal_floor:
            logger.warning(
                "[DietEngine] Calorie shortfall: %.0f kcal vs %.0f kcal floor for %s",
                total_eff_cal, cal_floor, prakriti,
            )
            all_warnings.append(Warning(
                type="calorie_shortfall",
                severity="high",
                message=(
                    f"Plan delivers ~{round(total_eff_cal)} kcal — below the "
                    f"{round(cal_floor)} kcal daily floor for {prakriti} constitution. "
                    "Increase serving sizes of Pathya foods (ghee, soaked almonds, dates) "
                    "or add a warm mid-meal snack."
                ),
            ))

        # --- 9. Format output (presenter) ---
        return build_plan_response(
            patient=patient,
            prakriti=prakriti,
            dominant_doshas=dominant_doshas,
            breakfast_build=breakfast_build,
            lunch_build=lunch_build,
            dinner_build=dinner_build,
            plan_score=plan_score,
            all_warnings=all_warnings,
            kg_engine=self._kg_engine,
            apathya_removed=apathya_removed,
            kg_vetoed=kg_vetoed,
        )

    # -----------------------------------------------------------------------
    # Private helpers
    # -----------------------------------------------------------------------

    def _filter_candidates(
        self,
        all_foods: list[Food],
        allergies: list[str],
        prakriti: str,
        dominant_doshas: list[str],
    ) -> list[Food]:
        """
        Three-tier adaptive filtering.

        Tier 1 (STRICT)  — rasa match + virya match + not-aggravating
        Tier 2 (RELAXED) — dosha_effect acceptable OR KG-beneficial OR missing metadata
        Tier 3 (FALLBACK)— all non-allergenic, non-aggravating foods

        Each tier is only used if the previous tier yields fewer than _MIN_CANDIDATES.
        Structured warnings are emitted for relaxation events but never block generation.
        """
        allergy_set: set[str] = set(allergies)
        target_rasas = _balancing_rasas(prakriti)
        target_viryas = _balancing_viryas(prakriti)
        kg_beneficial = self._kg_engine.beneficial_foods(prakriti)

        def _allergenic(f: Food) -> bool:
            return f.name in allergy_set

        def _aggravates(f: Food) -> bool:
            return self._dosha_engine.effect_for_food(f.name, dominant_doshas) == "Aggravates"

        # Tier 1
        tier1: list[Food] = []
        for food in all_foods:
            if _allergenic(food) or _aggravates(food):
                continue
            food_rasas = food.rasa if food.rasa else []
            if not any(r in target_rasas for r in food_rasas):
                continue
            if food.virya and food.virya not in target_viryas:
                continue
            tier1.append(food)

        if len(tier1) >= _MIN_CANDIDATES:
            logger.info("[DietEngine] STRICT filter: %d candidates", len(tier1))
            return tier1

        # Tier 2
        tier2_ids = {f.id for f in tier1}
        tier2 = list(tier1)
        for food in all_foods:
            if food.id in tier2_ids or _allergenic(food) or _aggravates(food):
                continue
            rule_eff = self._dosha_engine.effect_for_food(food.name, dominant_doshas)
            if rule_eff in ("Pacifies", "Moderate", "Neutral"):
                tier2_ids.add(food.id)
                tier2.append(food)
                continue
            if food.name.lower() in kg_beneficial:
                tier2_ids.add(food.id)
                tier2.append(food)
                continue
            if rule_eff is None:
                # Fix B2: No dosha rule found → treat as neutral regardless of rasa.
                # Previously required `not food.rasa`, which excluded foods that had any
                # rasa data but the wrong taste for this dosha — collapsing the pool to
                # only a handful of foods and causing meal repetition.
                tier2_ids.add(food.id)
                tier2.append(food)

        if len(tier2) >= _MIN_CANDIDATES:
            logger.warning(
                "[DietEngine] RELAXED filter (tier 2): %d candidates (was %d in tier 1)",
                len(tier2), len(tier1),
            )
            return tier2

        # Tier 3
        tier3 = [f for f in all_foods if not _allergenic(f) and not _aggravates(f)]
        if tier3:
            logger.warning(
                "[DietEngine] FALLBACK filter (tier 3): %d candidates", len(tier3)
            )
            return tier3

        logger.error("[DietEngine] No candidates even in FALLBACK — using all foods (allergies overridden)")
        return all_foods


# ---------------------------------------------------------------------------
# Dosha balancing rasas / viryas
# ---------------------------------------------------------------------------

def _balancing_rasas(prakriti: str) -> list[str]:
    p = prakriti.lower()
    if "vata" in p:
        return ["Sweet", "Sour", "Salty"]
    if "pitta" in p:
        return ["Sweet", "Bitter", "Astringent"]
    if "kapha" in p:
        return ["Pungent", "Bitter", "Astringent"]
    return ["Sweet", "Bitter", "Pungent", "Astringent", "Sour", "Salty"]


def _balancing_viryas(prakriti: str) -> list[str]:
    p = prakriti.lower()
    if "pitta" in p:
        return ["Cold"]
    if "vata" in p or "kapha" in p:
        return ["Hot"]
    return ["Hot", "Cold"]


# ---------------------------------------------------------------------------
# Calorie estimation helpers (used in generator calorie floor check)
# ---------------------------------------------------------------------------

def _get_serving_grams(food) -> float:
    """Return serving size in grams for a food using the optimizer lookup table."""
    from app.services.diet.optimizer import get_serving_grams, get_category_group
    cg = get_category_group(food.category, food.name)
    return get_serving_grams(food.name, cg)


def _get_dry_factor(food) -> float:
    """Return dry-to-cooked correction factor for a food."""
    from app.services.diet.optimizer import _dry_cooked_factor
    return _dry_cooked_factor(food.name)

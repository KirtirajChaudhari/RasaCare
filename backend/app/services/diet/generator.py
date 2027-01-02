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

        # Charaka Sutrasthana: treat the Vikriti to restore the Prakriti. When Vikriti
        # is set, it drives scoring (dominant_doshas, balancing rasas+viryas, calorie
        # floor). Prakriti remains the constitutional baseline for KG aggravation,
        # KG benefits, post-hoc warnings, and audit context.
        active_driver, vikriti_override = _resolve_active_driver(
            getattr(patient, "vikriti", None), prakriti
        )
        dominant_doshas = _dosha_list(active_driver)
        if vikriti_override:
            logger.info(
                "[VIKRITI] Patient %s: active_doshas=%s (Vikriti=%s overrides Prakriti=%s)",
                patient.id, dominant_doshas, vikriti_override, prakriti,
            )
        else:
            logger.info(
                "[VIKRITI] Patient %s: no Vikriti override — using Prakriti=%s",
                patient.id, prakriti,
            )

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
        candidate_pool = self._filter_candidates(
            all_foods, patient.allergies or [], prakriti, active_driver, dominant_doshas,
        )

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

        # --- 5b. Fix A + Fix B: post-composition KG veto and cross-meal dedup ---
        _post_process_meals(
            breakfast_build, lunch_build, dinner_build,
            scored_pool, used_ids, prakriti, self._kg_engine,
        )

        # --- 6. KG warnings for all selected foods (runs on the cleaned selection) ---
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

        # --- 8b. Calorie enforcement gate — Fix C ---
        # Vata ≥ 2000 kcal, Pitta ≥ 1800, Kapha ≥ 1600. Must hit 80% floor.
        # Driven by active_driver (Vikriti when set) — a Kapha-Prakriti patient
        # with Vata Vikriti (emaciation) needs the Vata floor, not Kapha's.
        cal_floor = _dosha_cal_floor(active_driver)

        def _eff_cal_entry(e: ScoredEntry) -> float:
            return (
                (e.food.calories or 0)
                * _get_serving_grams(e.food)
                / 100.0
                * _get_dry_factor(e.food)
                * e.quantity_scale
            )

        total_eff_cal = sum(
            _eff_cal_entry(e)
            for build in [breakfast_build, lunch_build, dinner_build]
            for e in build.selected
        )

        if total_eff_cal < cal_floor * 0.80:
            # (a) Scale up pathya foods ×1.3
            for build in [breakfast_build, lunch_build, dinner_build]:
                for entry in build.selected:
                    if entry.pathya_apathya_class == "Pathya":
                        entry.quantity_scale = 1.3
            total_eff_cal = sum(
                _eff_cal_entry(e)
                for build in [breakfast_build, lunch_build, dinner_build]
                for e in build.selected
            )
            logger.info("[CALORIE_GATE] After ×1.3 pathya scaling: %.0f kcal", total_eff_cal)

            # (b) Add Madhyahna snack from unused scored_pool pathya foods
            if total_eff_cal < cal_floor * 0.80:
                snack_candidates = sorted(
                    (e for e in scored_pool if e.food.id not in used_ids and (e.food.calories or 0) > 0),
                    key=lambda e: (e.pathya_apathya_class == "Pathya", e.composite_score),
                    reverse=True,
                )
                snack_added = 0
                for cand in snack_candidates[:3]:
                    snack_cal = _eff_cal_entry(cand)
                    lunch_build.selected.append(cand)
                    used_ids.add(cand.food.id)
                    _cg = get_category_group(cand.food.category, cand.food.name)
                    lunch_build.group_composition[_cg] = lunch_build.group_composition.get(_cg, 0) + 1
                    total_eff_cal += snack_cal
                    snack_added += 1
                    logger.info(
                        "[CALORIE_GATE] Madhyahna snack: '%s' +%.0f kcal", cand.food.name, snack_cal,
                    )
                    if total_eff_cal >= cal_floor * 0.80:
                        break
                if snack_added:
                    logger.info(
                        "[CALORIE_GATE] Added %d snack item(s); total now %.0f kcal",
                        snack_added, total_eff_cal,
                    )

            # (c) Still below 80%? → CALORIE_FAIL + cap confidence
            if total_eff_cal < cal_floor * 0.80:
                logger.error(
                    "[CALORIE_FAIL] Cannot meet target %.0f — achieved %.0f for %s",
                    cal_floor, total_eff_cal, prakriti,
                )
                if plan_score.confidence > 0.49:
                    plan_score.confidence = 0.49
                    plan_score.level = "Low"
                all_warnings.append(Warning(
                    type="calorie_shortfall",
                    severity="high",
                    message=(
                        f"Plan delivers ~{round(total_eff_cal)} kcal — below the "
                        f"{round(cal_floor * 0.80)} kcal minimum for {prakriti} constitution. "
                        "Serving sizes scaled up; snack added. Consider warm sesame ladoo or dates with ghee."
                    ),
                ))

        # Every plan under the daily target says so, including one that needed no scaling.
        if cal_floor * 0.80 <= total_eff_cal < cal_floor:
            all_warnings.append(Warning(
                type="calorie_shortfall",
                severity="medium",
                message=(
                    f"Plan delivers ~{round(total_eff_cal)} kcal — below the "
                    f"{round(cal_floor)} kcal daily target for {prakriti} constitution. "
                    "Increase serving sizes of Pathya foods (ghee, soaked almonds, dates)."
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
        active_driver: str,
        dominant_doshas: list[str],
    ) -> list[Food]:
        """
        Three-tier adaptive filtering.

        Tier 1 (STRICT)  — rasa match + virya match + not-aggravating
        Tier 2 (RELAXED) — dosha_effect acceptable OR KG-beneficial OR missing metadata
        Tier 3 (FALLBACK)— all non-allergenic, non-aggravating foods

        Each tier is only used if the previous tier yields fewer than _MIN_CANDIDATES.
        Structured warnings are emitted for relaxation events but never block generation.

        active_driver (Vikriti if set, else Prakriti) governs target rasas + viryas.
        prakriti is retained for KG beneficial-foods lookup (constitutional baseline).
        """
        allergy_set: set[str] = set(allergies)
        target_rasas = _balancing_rasas(active_driver)
        target_viryas = _balancing_viryas(active_driver)
        kg_beneficial = self._kg_engine.beneficial_foods(prakriti)

        def _allergenic(f: Food) -> bool:
            return f.name in allergy_set

        def _aggravates(f: Food) -> bool:
            return self._dosha_engine.effect_for_food(f.name, dominant_doshas) == "Aggravates"

        def _dosha_pacifies(f: Food) -> bool:
            """True when dosha_effect explicitly says Pacifies (bypass virya check)."""
            return self._dosha_engine.effect_for_food(f.name, dominant_doshas) == "Pacifies"

        # Tier 1
        tier1: list[Food] = []
        for food in all_foods:
            if _allergenic(food) or _aggravates(food):
                continue
            food_rasas = food.rasa if food.rasa else []
            if not any(r in target_rasas for r in food_rasas):
                continue
            # Virya check: skip if dosha_effect explicitly says Pacifies (e.g. Ghee for Vata —
            # Cold virya but Snigdha quality is still pacifying per classical Ayurveda).
            if food.virya and food.virya not in target_viryas and not _dosha_pacifies(food):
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
# Vikriti resolution (clinical override of Prakriti for scoring)
# ---------------------------------------------------------------------------

import re

_DUAL_CANONICAL: dict[frozenset[str], str] = {
    frozenset(["Vata", "Pitta"]): "Vata-Pitta",
    frozenset(["Vata", "Kapha"]): "Vata-Kapha",
    frozenset(["Pitta", "Kapha"]): "Pitta-Kapha",
    frozenset(["Vata", "Pitta", "Kapha"]): "Tridosha",
}

_VIKRITI_NULL_TOKENS = {"", "not set", "none", "n/a", "na", "null"}


def _parse_vikriti(raw: str | None) -> str | None:
    """
    Normalize free-text Vikriti to canonical hyphen-titlecase form.

    Clinicians type inconsistently — accepts 'vata-pitta', 'Vata Pitta', 'VATA',
    'pitta/kapha', 'Kapha-Vata', etc. Returns one of: 'Vata', 'Pitta', 'Kapha',
    'Vata-Pitta', 'Vata-Kapha', 'Pitta-Kapha', 'Tridosha', 'Sama', or None for
    empty / 'Not set' / unrecognized input.
    """
    if not raw:
        return None
    s = raw.strip().lower()
    if s in _VIKRITI_NULL_TOKENS:
        return None
    if s in ("sama", "balanced"):
        return "Sama"
    if s in ("tridosha", "tri", "tridoshic"):
        return "Tridosha"
    parts = [p for p in re.split(r"[-,/\s]+", s) if p]
    doshas: list[str] = []
    for p in parts:
        if p in ("vata", "v") and "Vata" not in doshas:
            doshas.append("Vata")
        elif p in ("pitta", "p") and "Pitta" not in doshas:
            doshas.append("Pitta")
        elif p in ("kapha", "k") and "Kapha" not in doshas:
            doshas.append("Kapha")
    if not doshas:
        return None
    if len(doshas) == 1:
        return doshas[0]
    return _DUAL_CANONICAL.get(frozenset(doshas))


def _resolve_active_driver(vikriti_raw: str | None, prakriti: str) -> tuple[str, str | None]:
    """
    Returns (active_driver, vikriti_canonical_or_None).

    When Vikriti is set and not Sama, it drives diet scoring (dominant doshas,
    balancing rasas+viryas, calorie floor). Otherwise Prakriti drives. KG
    aggravation/benefit lookups and warnings continue to use Prakriti regardless
    — the constitutional baseline informs long-term safety.
    """
    vikriti = _parse_vikriti(vikriti_raw)
    if vikriti and vikriti != "Sama":
        return vikriti, vikriti
    return prakriti, None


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
    # Include Sanskrit synonyms: ushna=Hot, sheeta=Cold
    if "pitta" in p:
        return ["Cold", "sheeta"]
    if "vata" in p or "kapha" in p:
        return ["Hot", "ushna"]
    return ["Hot", "Cold", "ushna", "sheeta"]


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


# ---------------------------------------------------------------------------
# Fix A / Fix B / Fix C helpers
# ---------------------------------------------------------------------------

def _dosha_cal_floor(prakriti: str) -> float:
    """Minimum daily calorie target by prakriti (Fix C)."""
    p = prakriti.lower()
    if "vata" in p:
        return 2000.0
    if "pitta" in p:
        return 1800.0
    return 1600.0  # Kapha


def _rebuild_group_comp(build) -> None:
    """Recompute group_composition after selected items change (Fix A / Fix B)."""
    build.group_composition = {}
    for entry in build.selected:
        cg = get_category_group(entry.food.category, entry.food.name)
        build.group_composition[cg] = build.group_composition.get(cg, 0) + 1


def _post_process_meals(
    breakfast_build,
    lunch_build,
    dinner_build,
    scored_pool: list,
    used_ids: set,
    prakriti: str,
    kg_engine,
) -> None:
    """
    Fix A: Retroactively hard-veto any food the post-hoc KG scan flags as kg_conflict.
           aggravating_foods() catches AGGRAVATES relations; get_warnings() also
           catches INCREASES — this pass removes any stragglers that slipped through.
    Fix B: Remove cross-meal duplicates with category-aware slot refill.
           Priority: breakfast > lunch > dinner (dinner loses the duplicate first).
           PRIMARY and PROTEIN slots are refilled with a food of the same category;
           CONDIMENT/FRUIT/OTHER slots accept any unused food.
    Both passes rebuild group_composition in-place.
    """
    builds = [breakfast_build, lunch_build, dinner_build]

    # --- Fix A: KG hard-veto (post-composition) ---
    all_names = [e.food.name for b in builds for e in b.selected]
    veto_names: set[str] = {
        w.food.lower()
        for w in kg_engine.get_warnings(all_names, prakriti)
        if w.type == "kg_conflict" and w.food
    }
    for build in builds:
        new_sel: list = []
        vetoed_entries: list = []
        for entry in build.selected:
            if entry.food.name.lower() in veto_names:
                logger.info(
                    "[Fix-A] KG hard-veto (post): '%s' removed from %s",
                    entry.food.name, build.meal_type,
                )
                used_ids.discard(entry.food.id)
                vetoed_entries.append(entry)
            else:
                new_sel.append(entry)

        if vetoed_entries:
            for vetoed_entry in vetoed_entries:
                required_group = get_category_group(vetoed_entry.food.category, vetoed_entry.food.name)
                replacement = None
                for cand in scored_pool:
                    if cand.food.id in used_ids or cand.food.name.lower() in veto_names:
                        continue
                    cand_group = get_category_group(cand.food.category, cand.food.name)
                    if required_group in ("PRIMARY", "PROTEIN") and cand_group != required_group:
                        continue
                    replacement = cand
                    break
                if replacement:
                    new_sel.append(replacement)
                    used_ids.add(replacement.food.id)
                    logger.info(
                        "[Fix-A] %s: replaced KG-vetoed '%s' (%s) with '%s'",
                        build.meal_type, vetoed_entry.food.name, required_group,
                        replacement.food.name,
                    )
                else:
                    logger.warning(
                        "[Fix-A] %s: no %s-matching replacement for KG-vetoed '%s' — slot empty",
                        build.meal_type, required_group, vetoed_entry.food.name,
                    )
            build.selected = new_sel
            _rebuild_group_comp(build)

    # --- Fix B: Cross-meal deduplication with category-aware refill ---
    seen_ids: dict[int, str] = {}
    for build in builds:
        new_sel = []
        removed_entries: list = []  # (entry, required_group) pairs

        for entry in build.selected:
            if entry.food.id in seen_ids:
                logger.info(
                    "[DIVERSITY] Removed duplicate '%s' from %s (already in %s)",
                    entry.food.name, build.meal_type, seen_ids[entry.food.id],
                )
                used_ids.discard(entry.food.id)
                required_group = get_category_group(entry.food.category, entry.food.name)
                removed_entries.append((entry, required_group))
            else:
                seen_ids[entry.food.id] = build.meal_type
                new_sel.append(entry)

        if removed_entries:
            for removed_entry, required_group in removed_entries:
                replacement = None
                for cand in scored_pool:
                    if cand.food.id in used_ids:
                        continue
                    cand_group = get_category_group(cand.food.category, cand.food.name)
                    if required_group in ("PRIMARY", "PROTEIN") and cand_group != required_group:
                        continue
                    replacement = cand
                    break
                if replacement:
                    new_sel.append(replacement)
                    used_ids.add(replacement.food.id)
                    seen_ids[replacement.food.id] = build.meal_type
                    logger.info(
                        "[DIVERSITY] %s: replaced '%s' (dup, %s) with '%s' (%s)",
                        build.meal_type, removed_entry.food.name, required_group,
                        replacement.food.name,
                        get_category_group(replacement.food.category, replacement.food.name),
                    )
                else:
                    logger.warning(
                        "[DIVERSITY] %s: no %s-matching replacement for '%s' — slot empty",
                        build.meal_type, required_group, removed_entry.food.name,
                    )
            build.selected = new_sel
            _rebuild_group_comp(build)

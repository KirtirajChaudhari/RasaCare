"""
presenter.py — Layer 5: Output Formatter
==========================================
Pure formatting.  No business logic.
Converts internal objects (MealBuild, ScoredEntry, PlanScore, Warnings)
into the dict structure consumed by the router and stored in DietPlanVersion.

Output contract (matches existing router expectations):
  {
    "patient_name": str,
    "prakriti": str,
    "dominant_doshas": list[str],
    "meals": {
      "breakfast": <meal_dict>,
      "lunch": <meal_dict>,
      "dinner": <meal_dict>,
    },
    "viruddha_warnings": list[str],      # backward-compat: plain strings
    "kg_warnings": list[dict],           # legacy format for router save
    "structured_warnings": list[dict],   # new structured format
    "diet_confidence": float,
    "confidence_level": str,
    "nutritional_summary": dict,
    "ayurvedic_analysis": dict,
  }

Each meal_dict:
  {
    "type": str,
    "items": list[str],
    "item_scores": list[dict],
    "group_composition": dict,
    "calories": float,
    "macros": dict,
    "effective_calories": float,
    "effective_macros": dict,
    "why_this_meal": str,
  }
"""

from __future__ import annotations

from app.models.patient import Patient
from app.services.diet.optimizer import (
    MealBuild,
    ScoredEntry,
    _item_explanation,
    get_category_group,
    get_serving_grams,
)
from app.services.diet.rules import KGRuleEngine, ViruddhaEngine, Warning
from app.services.diet.scorer import PlanScore
from app.services.diet.optimizer import _dry_cooked_factor
from app.services.diet.nutrition_checks import annotate_atwater
from app.services.recommendation.EXPLAINABILITY_ENGINE import RECOMMENDATION_DISCLAIMER


# The rendered warning lists and the summary counters both filter with these,
# so a counter can never disagree with the list it summarises.
VIRUDDHA_WARNING_TYPES = ("viruddha_pair", "virya_conflict", "honey_heat")
KG_WARNING_TYPES = ("kg_conflict", "kg_info", "kg_unavailable")


def _warning_message(w: Warning) -> str:
    """Every warning carries a reason; an engine that emits none is named, not blanked."""
    msg = (w.message or "").strip()
    return msg or f"{w.type.replace('_', ' ')}: no reason provided by the rule engine"


def _severity_counts(warnings: list[Warning], types: tuple[str, ...]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for w in warnings:
        if w.type in types:
            counts[w.severity] = counts.get(w.severity, 0) + 1
    return counts


def _warning_to_dict(w: Warning) -> dict:
    # Fix A: kg_conflict warnings are non-overrideable (KG-confirmed dosha aggravation).
    # Borderline pathya items are overrideable by a clinician; hard KG conflicts are not.
    is_overrideable = w.type not in ("kg_conflict",)
    return {
        "type": w.type,
        "severity": w.severity,
        "message": _warning_message(w),
        "food": w.food,
        "is_overrideable": is_overrideable,
    }


# ---------------------------------------------------------------------------
# Dosha-specific dietary guidance (sourced from Ayurvedic literature)
# ---------------------------------------------------------------------------

_DIETARY_GUIDANCE: dict[str, dict[str, str]] = {
    "Vata": {
        "foods_to_favor": (
            "Sweet, sour, and salty tastes. Rice, wheat, urad dal, milk, ghee, oil, "
            "curd, dry fruits. Warm and freshly prepared foods. Spices like asafoetida, "
            "cumin, ginger, black salt, jaggery, and carom seeds."
        ),
        "foods_to_avoid": (
            "Bitter, astringent, or pungent (spicy) foods. Millets (bajra, nachni, jowar), "
            "dry fish. Cold foods directly from the refrigerator."
        ),
        "lifestyle": (
            "Follow a consistent daily routine. Prioritize warmth and comfort. "
            "Gentle, grounding exercises like yoga or walking. Warm oil massages. "
            "Adequate, restorative sleep. Stay hydrated with warm water."
        ),
    },
    "Pitta": {
        "foods_to_favor": (
            "Sweet, bitter, and astringent tastes. Rice, wheat, mung bean, toor dal, "
            "amla, ghee, milk, pomegranate, ash gourd, pumpkin, beans. "
            "Include bitter taste generously — it keeps Pitta in balance. "
            "Cooling spices: cardamom, fenugreek, nutmeg."
        ),
        "foods_to_avoid": (
            "Chilies, pickles, and foods that are too spicy. "
            "Excess oily foods. Fermented and sour foods in excess."
        ),
        "lifestyle": (
            "Maintain a consistent daily routine. Avoid midday heat. "
            "Cool, calming exercises — swimming, walking. "
            "Self-massage with cooling oils (coconut). "
            "Mindfulness through meditation or journaling."
        ),
    },
    "Kapha": {
        "foods_to_favor": (
            "Bitter, pungent, and astringent tastes. Mung bean, barley, "
            "finger millet (ragi), pearl millet, buttermilk, bitter leafy vegetables, "
            "sweet potato, elephant foot yam. High fiber content. "
            "Warming spices: ginger, cumin, carom seeds, turmeric, cloves."
        ),
        "foods_to_avoid": (
            "Sweets, baked items, cold foods. Heavy, oily foods. "
            "Excess sweet and sour foods."
        ),
        "lifestyle": (
            "Regular, invigorating exercise. Light, warming diet with spices. "
            "Dynamic yoga or cardio workouts. Avoid heavy, oily cooking. "
            "Pranayama (Kapalabhati) to invigorate mind and body."
        ),
    },
    "Vata-Pitta": {
        "foods_to_favor": (
            "Sweet, juicy fruits: mango, peaches, dates, avocado, coconut. "
            "Well-cooked vegetables: beets (fall/winter), carrots, okra, sweet potatoes. "
            "Whole grains: basmati rice, quinoa, buckwheat. "
            "Non-heating spices: fresh ginger, turmeric, fennel, coriander, cardamom. "
            "Oils: ghee, olive oil, sunflower oil."
        ),
        "foods_to_avoid": (
            "Raw and cold foods. Dry, rough, stale foods. Hot, spicy foods. "
            "Nightshades (tomatoes, potatoes, peppers, eggplant). "
            "Refined sugar, processed food, alcohol."
        ),
        "lifestyle": (
            "Balanced routine with consistent meal timing. "
            "Moderate exercises like yoga or swimming. "
            "Hydrate with room-temperature water. "
            "Cooling oil self-massage (coconut, sunflower)."
        ),
    },
    "Pitta-Kapha": {
        "foods_to_favor": (
            "Light, easy-to-digest proteins: fish, chicken, egg whites, mung beans. "
            "Fiber-rich grains: buckwheat, quinoa, millet. Bitter and astringent vegetables: "
            "asparagus, celery. Low-sugar fruits: apples, blueberries, cherries. "
            "Lighter oils: ghee, sunflower oil. Warming digestive spices: ginger, turmeric."
        ),
        "foods_to_avoid": (
            "Nightshades, red meat, refined carbohydrates, sugar. "
            "Heavy grains (wheat, oats). Fatty/fried foods. "
            "No eating after 7pm."
        ),
        "lifestyle": (
            "Regular moderate exercise — swimming, brisk walking. "
            "Cooling, non-spicy diet with bitter and astringent tastes. "
            "Ginger tea or CCF tea (cumin, coriander, fennel) between meals."
        ),
    },
    "Vata-Kapha": {
        "foods_to_favor": (
            "Lean, easy-to-digest proteins: fish, chicken, egg whites, mung beans. "
            "Well-cooked soups, stews, dal, kitchari. "
            "Low-sugar fruits: berries, peaches, cherries. "
            "Lighter grains: quinoa, buckwheat, millet. "
            "Warming spices: fresh ginger, turmeric, coriander. Honey (unheated)."
        ),
        "foods_to_avoid": (
            "Raw and cold foods. Heavy grains (wheat, oats). "
            "Refined sugar, processed food. Iced beverages. "
            "No eating after 7pm."
        ),
        "lifestyle": (
            "Warm, grounding routine with regular mealtimes. "
            "Gentle exercise like yoga. Warm water for hydration. "
            "Warm oil self-massage. Adequate restorative sleep."
        ),
    },
}


def _get_dietary_guidance(clinical_label: str) -> dict[str, str]:
    """Return dietary guidance for the active clinical dosha state.

    clinical_label is derived from dominant_doshas (Vikriti-aware), not constitutional
    prakriti — so a Vata-prakriti patient with Pitta-Vikriti gets Pitta guidance, and
    a Vata-Pitta dual state gets the combined Vata-Pitta entry.
    """
    p = clinical_label.strip()
    # Direct match (covers all canonical single and dual keys)
    if p in _DIETARY_GUIDANCE:
        return _DIETARY_GUIDANCE[p]
    # Three-dosha / Tridosha — all three doshas present
    if all(d.lower() in p.lower() for d in ("vata", "pitta", "kapha")):
        return {
            "foods_to_favor": (
                "Balanced diet with all six tastes in moderation. "
                "Easy-to-digest, freshly prepared foods. "
                "Kitchari, warm soups, and dal are ideal staples."
            ),
            "foods_to_avoid": "Processed, stale, or excessively spicy, oily, or cold foods.",
            "lifestyle": (
                "Maintain a balanced daily routine with regular moderate exercise, "
                "adequate sleep, and mindful eating."
            ),
        }
    # Handle order swaps (e.g., "Pitta-Vata" → try canonical ordering)
    parts = [d.strip() for d in p.replace("/", "-").split("-") if d.strip()]
    for order in [parts, list(reversed(parts))]:
        candidate = "-".join(order)
        if candidate in _DIETARY_GUIDANCE:
            return _DIETARY_GUIDANCE[candidate]
    # Fallback: first dominant dosha present in the label
    for dosha in ("Vata", "Pitta", "Kapha"):
        if dosha.lower() in p.lower():
            return _DIETARY_GUIDANCE[dosha]
    return {
        "foods_to_favor": "Balanced diet with all six tastes in moderation.",
        "foods_to_avoid": "Avoid processed and excessively spicy foods.",
        "lifestyle": "Maintain a balanced daily routine with regular exercise and rest.",
    }


def portion_nutrition(food, category_group: str, quantity_scale: float = 1.0) -> dict:
    """One serving of a food: grams, kcal and macros from its per-100 g row."""
    grams = get_serving_grams(food.name, category_group) * quantity_scale
    mult = grams / 100.0 * _dry_cooked_factor(food.name)  # compensate raw/dry nutrient data
    return {
        "serving_grams": round(grams, 1),
        "effective_calories": round((food.calories or 0) * mult, 1),
        "effective_macros": {
            "protein": round((food.protein or 0) * mult, 1),
            "carbs":   round((food.carbs   or 0) * mult, 1),
            "fats":    round((food.fats    or 0) * mult, 1),
            "fiber":   round((food.fiber   or 0) * mult, 1),
        },
    }


def _build_item_score_dict(
    entry: ScoredEntry,
    prakriti: str,
    dominant_doshas: list[str],
    viruddha_flags: dict[str, list[str]],
    kg_engine: KGRuleEngine,
) -> dict:
    food = entry.food
    cg = get_category_group(food.category, food.name)
    # Fix C: apply portion scale when calorie enforcement expanded the serving size
    portion = portion_nutrition(food, cg, getattr(entry, 'quantity_scale', 1.0))

    explanation = _item_explanation(
        food.name,
        cg,
        entry.rule_effect,
        entry.pathya_apathya_class,
        dominant_doshas,
    )

    return annotate_atwater({
        "name": food.name,
        "category": food.category,
        "category_group": cg,
        # Serving intelligence (scaled up if Fix C calorie enforcement applied)
        **portion,
        # Scoring transparency
        "total_score": round(
            entry.composite_score + entry.pairwise_viruddha_penalty + entry.template_bonus_val, 4
        ),
        "base_composite_score": round(entry.composite_score, 4),
        "template_bonus": round(entry.template_bonus_val, 4),
        "kg_score": round(entry.kg_score, 4),
        "aggravation_penalty": round(entry.aggravation_penalty, 4),
        "kg_component": round(entry.kg_component, 4),
        "dosha_rule_effect": entry.rule_effect or "Neutral",
        "dosha_rule_score": round(entry.rule_score, 4),
        "dosha_rule_component": round(entry.rule_component, 4),
        "taste_dosha_score": round(entry.taste_dosha_score, 4),
        "nutrient_alignment_score": round(entry.nutrient_alignment_score, 4),
        "viruddha_risk_penalty": round(entry.viruddha_risk_penalty, 4),
        "pairwise_viruddha_penalty": round(entry.pairwise_viruddha_penalty, 4),
        "ml_score_raw": round(entry.ml_score_raw, 4),
        "ml_component": round(entry.ml_component, 4),
        "dosha_effect": kg_engine.explain_food_dosha(food.name, prakriti),
        "viruddha_flags": viruddha_flags.get(food.name.lower(), []),
        # Clinical context
        "pathya_class": entry.pathya_apathya_class,
        "pathya_reason": entry.pathya_apathya_reason,
        "pathya_component": round(entry.pathya_component, 4),
        "explanation": explanation,
    }, "effective_calories", "effective_macros")


def _format_meal(
    build: MealBuild,
    prakriti: str,
    dominant_doshas: list[str],
    kg_engine: KGRuleEngine,
) -> dict:
    selected_names = [e.food.name for e in build.selected]
    viruddha_flags = ViruddhaEngine().get_item_flags(selected_names)

    item_scores = [
        _build_item_score_dict(entry, prakriti, dominant_doshas, viruddha_flags, kg_engine)
        for entry in build.selected
    ]

    # Effective nutrition sums
    eff_cal   = sum(d["effective_calories"] for d in item_scores)
    eff_prot  = sum(d["effective_macros"]["protein"] for d in item_scores)
    eff_carb  = sum(d["effective_macros"]["carbs"] for d in item_scores)
    eff_fat   = sum(d["effective_macros"]["fats"] for d in item_scores)
    eff_fib   = sum(d["effective_macros"]["fiber"] for d in item_scores)

    return annotate_atwater({
        "type": build.meal_type,
        "items": selected_names,
        "item_scores": item_scores,
        "group_composition": build.group_composition,
        # Raw per-100g sums (backward compat)
        "calories": sum(e.food.calories for e in build.selected if e.food.calories),
        "macros": {
            "protein": sum(e.food.protein for e in build.selected if e.food.protein),
            "carbs":   sum(e.food.carbs   for e in build.selected if e.food.carbs),
            "fats":    sum(e.food.fats    for e in build.selected if e.food.fats),
        },
        # Serving-adjusted effective nutrition
        "effective_calories": round(eff_cal, 1),
        "effective_macros": {
            "protein": round(eff_prot, 1),
            "carbs":   round(eff_carb, 1),
            "fats":    round(eff_fat, 1),
            "fiber":   round(eff_fib, 1),
        },
        "why_this_meal": build.why_this_meal,
    }, "effective_calories", "effective_macros")


def _nutritional_summary(meal_dicts: list[dict]) -> dict:
    total_cal  = sum(m["effective_calories"] for m in meal_dicts)
    total_prot = sum(m["effective_macros"]["protein"] for m in meal_dicts)
    total_carb = sum(m["effective_macros"]["carbs"] for m in meal_dicts)
    total_fat  = sum(m["effective_macros"]["fats"] for m in meal_dicts)
    total_fib  = sum(m["effective_macros"]["fiber"] for m in meal_dicts)
    return annotate_atwater({
        "total_daily_calories": round(total_cal, 1),
        "total_macros": {
            "protein": round(total_prot, 1),
            "carbs":   round(total_carb, 1),
            "fats":    round(total_fat, 1),
            "fiber":   round(total_fib, 1),
        },
    }, "total_daily_calories", "total_macros")


def _added_item(name: str, food) -> dict:
    """An item the generator did not score. No food row or no kcal means no numbers, never 0."""
    if food is None or food.calories is None:
        return {"name": name, "explanation": "Added by the doctor. No nutrition data."}
    cg = get_category_group(food.category, food.name)
    return annotate_atwater({
        "name": name,
        "category": food.category,
        "category_group": cg,
        **portion_nutrition(food, cg),
        "explanation": "Added by the doctor.",
    }, "effective_calories", "effective_macros")


def recompute_plan(meal_plan: dict, load_foods) -> dict:
    """Make item scores and totals match `items` after a doctor's edit.

    Foods that stayed keep their generated score (portion scaling included); others are
    computed from the food table. `load_foods()` returns rows keyed by lowercase name.
    Plans that never had item scores are returned unchanged.
    """
    meals = meal_plan.get("meals") or {}
    if not any("item_scores" in (m or {}) for m in meals.values()):
        return meal_plan

    foods_by_name = load_foods()
    new_meals, numeric, missing, n_items = {}, [], [], 0
    for key, meal in meals.items():
        meal = dict(meal or {})
        kept = {s["name"]: s for s in meal.get("item_scores") or []
                if s.get("name") and s.get("effective_calories") is not None}
        names = meal.get("items") or []
        scores = [kept.get(n) or _added_item(n, foods_by_name.get(n.strip().lower())) for n in names]
        known = [s for s in scores if s.get("effective_calories") is not None]
        unknown = [s["name"] for s in scores if s.get("effective_calories") is None]
        totals = {
            "effective_calories": round(sum(s["effective_calories"] for s in known), 1),
            "effective_macros": {
                k: round(sum(s["effective_macros"].get(k, 0) for s in known), 1)
                for k in ("protein", "carbs", "fats", "fiber")
            },
        }
        numeric.append(totals)
        n_items += len(names)
        missing += unknown

        # Per-100 g sums and checks from before the edit no longer describe the meal.
        for stale in ("calories", "macros", "effective_calories", "effective_macros", "atwater_kcal", "atwater_ok"):
            meal.pop(stale, None)
        meal["item_scores"] = scores
        meal["incomplete_items"] = unknown
        meal["group_composition"] = {}
        for s in known:
            if s.get("category_group"):
                meal["group_composition"][s["category_group"]] = meal["group_composition"].get(s["category_group"], 0) + 1
        if known or not names:
            meal.update(annotate_atwater(totals.copy(), "effective_calories", "effective_macros"))
        new_meals[key] = meal

    summary = _nutritional_summary(numeric) if len(missing) < n_items or not n_items else {}
    if missing:
        summary["incomplete_items"] = missing
    return {**meal_plan, "meals": new_meals, "nutritional_summary": summary}


def _ayurvedic_analysis(
    prakriti: str,
    dominant_doshas: list[str],
    plan_score: PlanScore,
    all_warnings: list[Warning],
    apathya_removed: int = 0,
    kg_vetoed: int = 0,
) -> dict:
    # apathya_food warnings come from the old PathyaEngine on selected foods.
    # apathya_removed is the count removed from the candidate pool by the Joshi CSV filter.
    apathya_count = sum(1 for w in all_warnings if w.type == "apathya_food")
    viruddha_count = sum(1 for w in all_warnings if w.type in VIRUDDHA_WARNING_TYPES)
    kg_conflict_count = sum(1 for w in all_warnings if w.type == "kg_conflict")
    kg_info_count = sum(1 for w in all_warnings if w.type == "kg_info")
    calorie_shortfall = any(w.type == "calorie_shortfall" for w in all_warnings)
    return {
        "prakriti": prakriti,
        "dominant_doshas": dominant_doshas,
        "confidence": round(plan_score.confidence, 4),
        "confidence_level": plan_score.level,
        "score_breakdown": {
            "composite_avg": round(plan_score.composite_avg, 4),
            "kg_avg": round(plan_score.kg_avg, 4),
            "viruddha_safety": round(plan_score.viruddha_safety, 4),
            "calorie_adequacy": round(plan_score.cal_adequacy, 4),
            "balance_score": round(plan_score.balance_score, 4),
        },
        "warning_summary": {
            # apathya_items_in_plan: selected foods flagged by PathyaEngine (old engine)
            "apathya_items": apathya_count,
            # apathya_blocked_by_filter: foods removed from candidate pool by Joshi CSV rules
            "apathya_blocked_by_filter": apathya_removed,
            # kg_vetoed: foods hard-vetoed because KG confirms they aggravate this prakriti
            "kg_vetoed": kg_vetoed,
            # Same filter as the rendered viruddha_warnings list (all three viruddha types).
            "viruddha_violations": viruddha_count,
            "viruddha_by_severity": _severity_counts(all_warnings, VIRUDDHA_WARNING_TYPES),
            "kg_conflicts": kg_conflict_count,
            "kg_info": kg_info_count,
            "kg_unavailable": any(w.type == "kg_unavailable" for w in all_warnings),
            "calorie_shortfall": calorie_shortfall,
            "total": len(all_warnings),
        },
    }


def build_plan_response(
    patient: Patient,
    prakriti: str,
    dominant_doshas: list[str],
    breakfast_build: MealBuild,
    lunch_build: MealBuild,
    dinner_build: MealBuild,
    plan_score: PlanScore,
    all_warnings: list[Warning],
    kg_engine: KGRuleEngine,
    apathya_removed: int = 0,
    kg_vetoed: int = 0,
) -> dict:
    """
    Assemble the final plan dict that the router saves and returns.
    Maintains full backward-compatibility with the legacy engine output.
    """
    breakfast_dict = _format_meal(breakfast_build, prakriti, dominant_doshas, kg_engine)
    lunch_dict     = _format_meal(lunch_build,     prakriti, dominant_doshas, kg_engine)
    dinner_dict    = _format_meal(dinner_build,    prakriti, dominant_doshas, kg_engine)

    meal_dicts = [breakfast_dict, lunch_dict, dinner_dict]
    nutritional_summary = _nutritional_summary(meal_dicts)
    ayurvedic_analysis  = _ayurvedic_analysis(
        prakriti, dominant_doshas, plan_score, all_warnings,
        apathya_removed=apathya_removed, kg_vetoed=kg_vetoed,
    )

    # Backward-compat: plain-string viruddha_warnings (router reads this list)
    viruddha_str_warnings = [
        _warning_message(w) for w in all_warnings if w.type in VIRUDDHA_WARNING_TYPES
    ]

    # Backward-compat: kg_warnings as list of dicts (router stores in DietPlanVersion.warnings)
    kg_raw_warnings = [
        _warning_to_dict(w) for w in all_warnings if w.type in KG_WARNING_TYPES
    ]

    return {
        "patient_name": patient.name,
        # Stored with every version, so the patient portal and the PDF show the same text.
        "disclaimer": RECOMMENDATION_DISCLAIMER,
        "prakriti": prakriti,
        "dominant_doshas": dominant_doshas,
        "meals": {
            "breakfast": breakfast_dict,
            "lunch":     lunch_dict,
            "dinner":    dinner_dict,
        },
        # Legacy fields (router + DietPlanVersion schema depend on these)
        "viruddha_warnings": viruddha_str_warnings,
        "kg_warnings": kg_raw_warnings,
        # New structured field (full typed warnings)
        "structured_warnings": [_warning_to_dict(w) for w in all_warnings],
        # Confidence
        "diet_confidence": round(plan_score.confidence, 4),
        "confidence_level": plan_score.level,
        # Plan score details for evaluation
        "plan_score": {
            "confidence": plan_score.confidence,
            "level": plan_score.level,
            "composite_avg": round(plan_score.composite_avg, 4),
            "kg_avg": round(plan_score.kg_avg, 4),
            "viruddha_safety": round(plan_score.viruddha_safety, 4),
            "cal_adequacy": round(plan_score.cal_adequacy, 4),
            "balance_score": round(plan_score.balance_score, 4),
        },
        # Stored in DietPlanVersion columns
        "nutritional_summary": nutritional_summary,
        "ayurvedic_analysis": ayurvedic_analysis,
        # Dietary guidance derived from dominant_doshas (Vikriti-aware, not just prakriti).
        # dominant_doshas already reflects the active clinical state set by the generator.
        "dietary_guidance": _get_dietary_guidance(
            "-".join(dominant_doshas) if dominant_doshas else prakriti
        ),
    }

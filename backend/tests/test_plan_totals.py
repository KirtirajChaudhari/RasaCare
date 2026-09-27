"""D2: meal and day totals are the sums of their items, and every level carries an Atwater check."""
from types import SimpleNamespace

from app.services.diet.optimizer import MealBuild, ScoredEntry
from app.services.diet.presenter import build_plan_response
from app.services.diet.rules import KGRuleEngine
from app.services.diet.scorer import PlanScore


def _food(name, category, kcal, p, c, f, fiber=0.0):
    return SimpleNamespace(name=name, category=category, calories=kcal, protein=p, carbs=c, fats=f, fiber=fiber,
                           virya=None, rasa=None)


def _entry(food):
    return ScoredEntry(food=food, composite_score=0.3, kg_score=0.0, aggravation_penalty=0.0, kg_component=0.0,
                       rule_effect=None, rule_score=0.0, rule_component=0.0, taste_dosha_score=0.0,
                       nutrient_alignment_score=0.0, viruddha_risk_penalty=0.0, pathya_apathya_class=None,
                       pathya_apathya_reason=None, pathya_component=0.0)


def _plan(builds):
    kg = KGRuleEngine.__new__(KGRuleEngine)
    kg._kg = None
    return build_plan_response(
        patient=SimpleNamespace(name="Demo"), prakriti="Kapha", dominant_doshas=["Kapha"],
        breakfast_build=builds[0], lunch_build=builds[1], dinner_build=builds[2],
        plan_score=PlanScore(0.7, "Moderate", 0.3, 0.0, 1.0, 1.0, 1.0), all_warnings=[], kg_engine=kg,
    )


def test_totals_equal_sum_of_items_and_bad_rows_are_flagged():
    rice = _food("Rice, raw, milled", "Grain", 356.4, 7.94, 78.24, 0.52, 2.81)          # IFCT A015
    beet = _food("Beetroot", "Vegetable", 327, 33.73, 78.83, 18.64)                       # synthetic row
    plan = _plan([
        MealBuild("Breakfast", [_entry(rice), _entry(beet)], {}, [], ""),
        MealBuild("Lunch", [_entry(rice)], {}, [], ""),
        MealBuild("Dinner", [], {}, [], ""),
    ])
    meals = plan["meals"]
    for meal in meals.values():
        items = meal["item_scores"]
        assert abs(meal["effective_calories"] - sum(i["effective_calories"] for i in items)) < 0.2
        for k in ("protein", "carbs", "fats", "fiber"):
            assert abs(meal["effective_macros"][k] - sum(i["effective_macros"][k] for i in items)) < 0.2
    ns = plan["nutritional_summary"]
    assert abs(ns["total_daily_calories"] - sum(m["effective_calories"] for m in meals.values())) < 0.2

    by_name = {i["name"]: i for i in meals["breakfast"]["item_scores"]}
    assert by_name["Rice, raw, milled"]["atwater_ok"] is True
    assert by_name["Beetroot"]["atwater_ok"] is False
    assert meals["breakfast"]["atwater_ok"] is False      # a bad item makes its meal fail
    assert meals["lunch"]["atwater_ok"] is True
    assert "atwater_kcal" in ns and ns["atwater_ok"] is False

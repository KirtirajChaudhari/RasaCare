"""Issue #3: warning lists and summary counters must derive from the same data."""
from types import SimpleNamespace

from app.services.diet.optimizer import MealBuild
from app.services.diet.presenter import VIRUDDHA_WARNING_TYPES, build_plan_response
from app.services.diet.rules import KGRuleEngine, Warning
from app.services.diet.scorer import PlanScore


def _plan(warnings):
    empty = lambda t: MealBuild(t, [], {}, [], "")
    kg = KGRuleEngine.__new__(KGRuleEngine)
    kg._kg = None
    return build_plan_response(
        patient=SimpleNamespace(name="Demo"),
        prakriti="Vata",
        dominant_doshas=["Vata"],
        breakfast_build=empty("Breakfast"),
        lunch_build=empty("Lunch"),
        dinner_build=empty("Dinner"),
        plan_score=PlanScore(0.79, "High", 0.47, 0.2, 1.0, 1.0, 1.0),
        all_warnings=warnings,
        kg_engine=kg,
    )


WARNINGS = [
    Warning("virya_conflict", "medium", "Meal contains foods with opposing potency (Hot + Cold virya)."),
    Warning("viruddha_pair", "high", "Incompatible combination: banana + milk"),
    Warning("kg_info", "low", "'Jeera Rice' pacifies Vata (source: KG)", food="Jeera Rice"),
    Warning("kg_conflict", "high", "Avoid 'Curd' because it aggravates Vata (source: KG)", food="Curd"),
    Warning("kg_info", "low", "", food="Ghee"),  # blank message from an engine
]


def test_viruddha_counter_matches_rendered_list():
    plan = _plan(WARNINGS)
    ws = plan["ayurvedic_analysis"]["warning_summary"]
    assert ws["viruddha_violations"] == len(plan["viruddha_warnings"]) == 2
    assert ws["viruddha_by_severity"] == {"medium": 1, "high": 1}
    # The rendered strings are the structured messages of the same types, in the same order.
    structured = [w["message"] for w in plan["structured_warnings"] if w["type"] in VIRUDDHA_WARNING_TYPES]
    assert plan["viruddha_warnings"] == structured


def test_kg_counters_match_rendered_list():
    plan = _plan(WARNINGS)
    ws = plan["ayurvedic_analysis"]["warning_summary"]
    kg_types = [w["type"] for w in plan["kg_warnings"]]
    assert ws["kg_conflicts"] == kg_types.count("kg_conflict") == 1
    assert ws["kg_info"] == kg_types.count("kg_info") == 2
    assert ws["kg_unavailable"] is False


def test_no_warning_has_blank_body():
    plan = _plan(WARNINGS)
    for w in plan["structured_warnings"] + plan["kg_warnings"]:
        assert w["message"].strip(), w
    assert all(m.strip() for m in plan["viruddha_warnings"])


def test_kg_soft_fail_is_reported():
    kg = KGRuleEngine.__new__(KGRuleEngine)
    kg._kg = None
    ws = kg.get_warnings(["Jeera Rice"], "Vata")
    assert [(w.type, w.message) for w in ws] == [("kg_unavailable", "KG unavailable — signal skipped")]

    class Boom:
        def get_kg_warnings_for_foods(self, *a):
            raise RuntimeError("neo4j down")

    kg._kg = Boom()
    assert kg.get_warnings(["Jeera Rice"], "Vata")[0].type == "kg_unavailable"

    plan = _plan([ws[0]])
    assert plan["kg_warnings"][0]["message"] == "KG unavailable — signal skipped"
    assert plan["ayurvedic_analysis"]["warning_summary"]["kg_unavailable"] is True


def test_virya_conflict_names_the_conflicting_foods():
    # C1: the warning must say which foods conflict, not just that some do.
    from app.services.diet.rules import ViruddhaEngine

    foods = [
        SimpleNamespace(name="Jeera Rice", virya="Hot"),
        SimpleNamespace(name="Cucumber Raita", virya="Cold"),
        SimpleNamespace(name="Roti", virya=None),
    ]
    [w] = [w for w in ViruddhaEngine().check_meal(foods) if w.type == "virya_conflict"]
    assert "Jeera Rice" in w.message and "Cucumber Raita" in w.message
    assert "Roti" not in w.message
    plan = _plan([w])
    assert plan["viruddha_warnings"] == [w.message]
    assert plan["ayurvedic_analysis"]["warning_summary"]["viruddha_violations"] == 1

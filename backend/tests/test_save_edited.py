"""Saving a doctor's edit recomputes item and total nutrition from the food table."""
import uuid
from datetime import datetime
from types import SimpleNamespace

from fastapi import HTTPException

from app.models.diet_plan import DietPlan, DietPlanVersion
from app.models.food import Food
from app.models.patient import Patient
from app.models.user import UserRole
from app.routers import diet
from app.schemas.diet_plan import SaveEditedDietPlanRequest


class _Query:
    def __init__(self, rows):
        self._rows = rows

    def filter(self, *a):
        return self

    def order_by(self, *a):
        return self

    def first(self):
        return self._rows[0] if self._rows else None

    def all(self):
        return self._rows


class _DB:
    def __init__(self, tables):
        self._tables = tables
        self.added = []

    def query(self, model):
        return _Query(self._tables.get(model, []))

    def add(self, row):
        self.added.append(row)
        self._tables.setdefault(type(row), []).insert(0, row)  # newest first, as the router queries

    def commit(self):
        pass

    def refresh(self, row):
        row.id, row.created_at = uuid.uuid4(), datetime(2027, 1, 1)


def _score(name, kcal, protein, grams):
    return {"name": name, "serving_grams": grams, "effective_calories": kcal,
            "effective_macros": {"protein": protein, "carbs": 10.0, "fats": 1.0, "fiber": 1.0}}


def _food(name, kcal, protein, carbs, fats, category="Vegetable"):
    return SimpleNamespace(name=name, category=category, calories=kcal, protein=protein,
                           carbs=carbs, fats=fats, fiber=2.0)


def _save(monkeypatch, breakfast, lunch):
    monkeypatch.setattr(diet, "log_action", lambda *a, **k: None)
    doctor, patient_id, plan_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    generated = {
        "meals": {
            "breakfast": {"items": ["Poha", "Ghee"], "calories": 999,
                          "item_scores": [_score("Poha", 369.0, 6.0, 150), _score("Ghee", 90.0, 0.0, 10)]},
            "lunch": {"items": ["Rice"], "item_scores": [_score("Rice", 535.0, 12.0, 150)]},
            "dinner": {"items": [], "item_scores": []},
        },
        "nutritional_summary": {"total_daily_calories": 994.0,
                                "total_macros": {"protein": 18.0, "carbs": 30.0, "fats": 3.0, "fiber": 3.0}},
    }
    db = _DB({
        Patient: [SimpleNamespace(id=patient_id, doctor_id=doctor, patient_code="RC-1")],
        DietPlan: [SimpleNamespace(id=plan_id, patient_id=patient_id)],
        DietPlanVersion: [SimpleNamespace(id=uuid.uuid4(), version_number="v1", meal_plan=generated,
                                          nutritional_summary=generated["nutritional_summary"],
                                          ayurvedic_analysis={})],
        Food: [_food("Carrot, red", 38.2, 1.0, 6.7, 0.5)],
    })
    source_id = db._tables[DietPlanVersion][0].id
    response = diet.save_edited_diet_plan(
        db=db,
        current_user=SimpleNamespace(id=doctor, role=UserRole.DOCTOR),
        payload=SaveEditedDietPlanRequest(
            patient_id=patient_id, original_plan_id=plan_id, source_version_id=source_id, overrides={},
            meals={"breakfast": breakfast, "lunch": lunch, "dinner": []},
        ),
    )
    version = next(r for r in db.added if isinstance(r, DietPlanVersion))
    assert version.nutritional_summary == response.meal_plan["nutritional_summary"]
    return response.meal_plan


def test_removed_and_added_foods_change_item_and_total_numbers(monkeypatch):
    plan = _save(monkeypatch, breakfast=["Ghee", "Carrot, red"], lunch=["Rice"])  # Poha removed

    ghee, carrot = plan["meals"]["breakfast"]["item_scores"]
    assert ghee["effective_calories"] == 90.0 and ghee["serving_grams"] == 10      # kept as generated
    assert carrot["serving_grams"] == 100 and carrot["effective_calories"] == 38.2  # from the food table
    assert carrot["effective_macros"]["protein"] == 1.0
    assert plan["meals"]["breakfast"]["effective_calories"] == 128.2
    assert "calories" not in plan["meals"]["breakfast"]
    summary = plan["nutritional_summary"]
    assert summary["total_daily_calories"] == 663.2
    assert summary["total_macros"]["protein"] == 13.0
    assert "incomplete_items" not in summary


def test_unknown_food_gets_no_numbers_and_totals_say_so(monkeypatch):
    plan = _save(monkeypatch, breakfast=["Ghee", "Nani's laddoo"], lunch=["Rice"])

    laddoo = plan["meals"]["breakfast"]["item_scores"][1]
    assert "effective_calories" not in laddoo and "serving_grams" not in laddoo
    assert plan["meals"]["breakfast"]["incomplete_items"] == ["Nani's laddoo"]
    assert plan["nutritional_summary"]["incomplete_items"] == ["Nani's laddoo"]
    assert plan["nutritional_summary"]["total_daily_calories"] == 625.0


def test_only_unknown_foods_means_no_totals(monkeypatch):
    plan = _save(monkeypatch, breakfast=["Nani's laddoo"], lunch=[])

    assert "effective_calories" not in plan["meals"]["breakfast"]
    assert plan["nutritional_summary"] == {"incomplete_items": ["Nani's laddoo"]}


def test_saving_twice_removes_only_overridden_warnings(monkeypatch):
    """Override indexes only mean something against the version the client read them from."""
    logged = []
    monkeypatch.setattr(diet, "log_action", lambda *a, **k: logged.append(k["details"]))
    doctor, patient_id, plan_id, v1 = (uuid.uuid4() for _ in range(4))
    plan = {"meals": {},
            "kg_warnings": [{"type": "kg_conflict", "message": m} for m in "ABC"],
            "viruddha_warnings": ["X", "Y"],
            "structured_warnings": [{"type": "kg_conflict", "message": "A"},
                                    {"type": "viruddha_pair", "message": "X", "severity": "high"},
                                    {"type": "honey_heat", "message": "Y", "severity": "low"}]}
    db = _DB({
        Patient: [SimpleNamespace(id=patient_id, doctor_id=doctor, patient_code="RC-1")],
        DietPlan: [SimpleNamespace(id=plan_id, patient_id=patient_id)],
        DietPlanVersion: [SimpleNamespace(id=v1, version_number="v1", meal_plan=plan, ayurvedic_analysis={})],
    })

    def save(source_version_id, overrides):
        return diet.save_edited_diet_plan(
            db=db,
            current_user=SimpleNamespace(id=doctor, role=UserRole.DOCTOR),
            payload=SaveEditedDietPlanRequest(
                patient_id=patient_id, original_plan_id=plan_id, source_version_id=source_version_id,
                overrides=overrides, meals={"breakfast": [], "lunch": [], "dinner": []},
            ),
        )

    first_overrides = {k: [{"index": 0, "overridden": True, "reason": "tolerated"}] for k in ("kg", "viruddha")}
    first = save(v1, first_overrides)

    # A client that still holds the v1 lists (stale screen, second tab, retry) sends the same indexes.
    try:
        save(v1, first_overrides)
    except HTTPException as exc:
        assert exc.status_code == 409

    latest = db._tables[DietPlanVersion][0].meal_plan
    assert [w["message"] for w in latest["kg_warnings"]] == ["B", "C"]
    assert latest["viruddha_warnings"] == ["Y"]
    # The UI pairs viruddha_warnings with the viruddha entries here by position.
    assert [w["message"] for w in latest["structured_warnings"]] == ["A", "Y"]
    assert [o["warning"] for d in logged for o in d["overrides"]] == ["A", "X"]

    second = save(first.version_id, {})
    assert second.meal_plan["kg_warnings"] == latest["kg_warnings"]
    assert second.meal_plan["viruddha_warnings"] == ["Y"]

"""A plan below the daily calorie target must carry a warning."""
import uuid
from types import SimpleNamespace

import pytest

from app.models.food import Food
from app.services.diet import generator, repository, rules


def _plan(monkeypatch, floor):
    foods = [
        Food(id=uuid.uuid4(), name=f"Test Food {i}", category=category, calories=150.0,
             protein=5.0, carbs=20.0, fats=3.0, fiber=2.0, rasa=["Sweet"], virya="Hot",
             dosha_effect={}, guna=[], contraindications=[], pathya_for=[], apathya_for=[])
        for i, category in enumerate(["Grain", "Pulse", "Vegetable", "Dairy", "Fruit"] * 4)
    ]
    patient = SimpleNamespace(
        id="x", name="test", prakriti="Vata", vikriti=None, age=30, allergies=[],
        medical_conditions=[], medical_histories=[], surgical_histories=[],
        dietary_preference=None, food_restrictions=[],
    )
    monkeypatch.setattr(rules, "_KG_AVAILABLE", False)
    monkeypatch.setattr(repository, "_food_cache", foods)
    monkeypatch.setattr(repository.PatientRepository, "get_by_id", lambda self, pid: patient)
    monkeypatch.setattr(generator, "_dosha_cal_floor", lambda prakriti: floor)
    plan = generator.DietGenerator(None).generate_plan("x")
    total = sum(meal["effective_calories"] for meal in plan["meals"].values())
    severities = [w["severity"] for w in plan["structured_warnings"]
                  if w["type"] == "calorie_shortfall" and "kcal" in w["message"]]
    return total, severities


@pytest.mark.parametrize("share_of_target, expected", [(1.1, []), (0.9, ["medium"])])
def test_warns_whenever_total_is_below_target(monkeypatch, share_of_target, expected):
    total, _ = _plan(monkeypatch, 1.0)
    # Floor set from the plan's own total, so no scaling step runs for either case.
    assert _plan(monkeypatch, total / share_of_target)[1] == expected

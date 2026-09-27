"""E5: the 22+6 engine itself caps protein and excludes ghee for the seeded CKD-5 + milk-allergy demo patient.

The live /diet/generate path does not call this engine (AUDIT.md E2, D-4); this test shows what the engine
does when it is called, using the exact demo-patient spec from scripts/seed_demo_patients.py.
"""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import app.services.diet  # noqa: F401  must precede the engine import, or a circular import disables the 22+6 handlers
from app.services.recommendation.CLINICAL_CONSTRAINT_ENGINE import ClinicalConstraintEngine
from app.services.recommendation.SAFETY_TEST_SUITE import MockFood, MockPatient

_spec = importlib.util.spec_from_file_location(
    "seed_demo_patients", Path(__file__).resolve().parents[1] / "scripts" / "seed_demo_patients.py"
)
seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seed)


def _demo_patient():
    spec = next(p for p in seed.DEMO_PATIENTS if p["key"] == "ckd")
    histories = [SimpleNamespace(id=f"MH{i}", is_active=True, current_medications=[], lab_values={}, **mh)
                 for i, mh in enumerate(spec["medical_histories"])]
    return MockPatient(age=spec["age"], prakriti=spec["prakriti"], allergies=spec["allergies"],
                       ckd_stage=spec["ckd_stage"], medical_histories=histories)


def _foods():
    foods = [
        MockFood(name="Ghee", id="F1", protein=0.0, phosphorus_mg=0.0),
        MockFood(name="Paneer", id="F2", protein=18.0, phosphorus_mg=130.0),
        MockFood(name="Rice", id="F3", protein=2.0, phosphorus_mg=40.0),
    ]
    for f in foods:
        f.derived_guna = []
    return foods


def test_demo_patient_is_obviously_fictional():
    for p in seed.DEMO_PATIENTS:
        assert p["name"].startswith("Demo Patient")
        assert p["phone"].startswith("+91 90000 0000")
    assert seed.DEMO_EMAIL_DOMAIN.endswith(".invalid")


def test_engine_caps_protein_and_excludes_ghee_as_dairy_alias():
    result = ClinicalConstraintEngine().apply(_demo_patient(), _foods())
    assert "CKD_5" in result.active_conditions
    assert result.nutrient_caps["protein_g"] == 40.0
    excluded = {f.name for f in result.excluded_foods}
    assert {"Ghee", "Paneer"} <= excluded and "Rice" not in excluded
    reasons = result.contraindication_result.exclusion_reasons["F1"]
    assert reasons[0].machine["match_type"] == "alias_expansion"
    assert reasons[0].machine["allergen_group"] == "milk"

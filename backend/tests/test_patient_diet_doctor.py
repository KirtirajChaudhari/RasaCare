"""F2: the patient's diet list names the prescribing doctor from DoctorProfile."""
import uuid
from datetime import datetime
from types import SimpleNamespace

from app.models.diet_plan import DietPlan, DietPlanVersion
from app.models.doctor_profile import DoctorProfile
from app.models.patient import Patient
from app.routers.patients import read_patient_diet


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

    def query(self, model):
        return _Query(self._tables.get(model, []))


def test_diet_items_carry_the_doctor_name():
    doctor_id, patient_user = uuid.uuid4(), uuid.uuid4()
    patient = SimpleNamespace(id=uuid.uuid4(), doctor_id=doctor_id, user_id=patient_user)
    plan = SimpleNamespace(id=uuid.uuid4(), doctor_id=doctor_id, created_at=datetime(2026, 6, 21), status="prescribed")
    version = SimpleNamespace(meal_plan={"meals": {}})
    db = _DB({
        Patient: [patient],
        DietPlan: [plan],
        DietPlanVersion: [version],
        DoctorProfile: [SimpleNamespace(user_id=doctor_id, name="Dr. Demo Clinician (DEMO)")],
    })
    [item] = read_patient_diet(db=db, id=str(patient.id), current_user=SimpleNamespace(id=patient_user, role=None))
    assert item.doctor_name == "Dr. Demo Clinician (DEMO)"
    assert item.disclaimer

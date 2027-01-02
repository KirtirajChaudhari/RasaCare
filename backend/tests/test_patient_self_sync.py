"""Signing in again must never replace a patient's code or erase recorded facts."""
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.models.user import UserRole
from app.routers.patients import sync_patient_self
from app.schemas.patient import PatientSelfSync


class _DB:
    def __init__(self, own):
        self.own, self.calls = own, 0

    def query(self, model):
        return self

    def filter(self, *a):
        return self

    def first(self):
        self.calls += 1
        return self.own if self.calls == 1 else None  # later queries look for conflicts

    def commit(self):
        pass

    def refresh(self, row):
        pass


def _sync(record, **payload):
    user = SimpleNamespace(id=uuid.uuid4(), role=UserRole.PATIENT)
    return sync_patient_self(db=_DB(record), current_user=user,
                             payload=PatientSelfSync(name="A", phone="1", **payload))


def test_existing_record_keeps_code_and_unsent_facts():
    record = SimpleNamespace(patient_code="RC-111111", gender="female")
    _sync(record, patient_code="")
    assert (record.patient_code, record.gender) == ("RC-111111", "female")


def test_existing_code_cannot_be_reassigned():
    with pytest.raises(HTTPException) as refused:
        _sync(SimpleNamespace(patient_code="RC-111111"), patient_code="RC-222222")
    assert refused.value.status_code == 409

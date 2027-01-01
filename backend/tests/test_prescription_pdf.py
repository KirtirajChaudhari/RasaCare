"""Prescription PDF: patient block is filled, access is checked, upload failures are errors."""
from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException

from app.models.patient import Patient
from app.models.user import UserRole
from app.routers import diet
from app.services.pdf_service import PdfService

PATIENT = NS(doctor_id="doc-1", user_id="user-1", name="Demo Patient", patient_code="RC-1", dob=None, age=40,
             gender="Female", medical_conditions=[], conditions=[], vikriti="Pitta", prakriti="Kapha")


class FakeDb:
    """Answers the Patient lookup; every other query finds nothing."""

    def query(self, model):
        row = PATIENT if model is Patient else None
        return NS(filter=lambda *a: NS(first=lambda: row))


def _user(user_id, role=UserRole.DOCTOR):
    return NS(id=user_id, role=role, email="d@example.test")


def _fake_service(seen):
    return NS(generate_diet_pdf=lambda plan, **kw: seen.update(kw) or b"%PDF",
              upload_pdf=lambda data, path: ("https://example.test/x.pdf", 3600))


def test_own_doctor_gets_the_patient_block(monkeypatch):
    seen = {}
    monkeypatch.setattr(diet, "PdfService", lambda: _fake_service(seen))
    res = diet.generate_pdf(db=FakeDb(), diet_plan={"patient_id": "p1"}, current_user=_user("doc-1"))
    assert res["url"] == "https://example.test/x.pdf"
    assert seen["patient_info"]["name"] == "Demo Patient"
    assert seen["patient_info"]["age"] == "40"


@pytest.mark.parametrize("user", [_user("doc-2"), _user("user-2", UserRole.PATIENT)])
def test_someone_else_cannot_print_the_patient(monkeypatch, user):
    monkeypatch.setattr(diet, "PdfService", lambda: pytest.fail("must refuse before building a PDF"))
    with pytest.raises(HTTPException) as err:
        diet.generate_pdf(db=FakeDb(), diet_plan={"patient_id": "p1"}, current_user=user)
    assert err.value.status_code == 403


def _service(supabase):
    service = PdfService.__new__(PdfService)
    service.supabase = supabase
    return service


def _supabase(upload=lambda **kw: None, signed=None):
    bucket = NS(upload=upload, create_signed_url=lambda path, ttl: signed or {})
    return NS(storage=NS(from_=lambda name: bucket))


def _refused(**kw):
    raise PermissionError("row-level security")


@pytest.mark.parametrize("supabase", [None, _supabase(upload=_refused), _supabase()])
def test_failed_upload_raises(supabase):
    with pytest.raises((RuntimeError, PermissionError)):
        _service(supabase).upload_pdf(b"%PDF", "a.pdf")


def test_successful_upload_returns_the_link():
    service = _service(_supabase(signed={"signedURL": "https://example.test/x.pdf"}))
    assert service.upload_pdf(b"%PDF", "a.pdf") == ("https://example.test/x.pdf", 3600)

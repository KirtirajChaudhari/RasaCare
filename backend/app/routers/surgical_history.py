"""
Surgical-history CRUD endpoints.

All routes are nested under /patients/{patient_id}/surgical-histories.
The router is mounted in main.py with the patients prefix.
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api import deps
from app.database import get_db
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.surgical_history import SurgicalHistory
from app.schemas.surgical_history import (
    SurgicalHistoryCreate,
    SurgicalHistoryUpdate,
    SurgicalHistoryResponse,
)

router = APIRouter()


# ── helpers ──────────────────────────────────────────────────────────────────

def _get_patient_or_404(db: Session, patient_id: str) -> Patient:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


def _assert_read_access(patient: Patient, current_user: User) -> None:
    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
    is_self = current_user.role == UserRole.PATIENT and str(patient.user_id) == str(current_user.id)
    if not (is_admin or is_doctor or is_self):
        raise HTTPException(status_code=403, detail="Not enough permissions")


def _assert_write_access(patient: Patient, current_user: User) -> None:
    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
    if not (is_admin or is_doctor):
        raise HTTPException(status_code=403, detail="Only the treating doctor or admin can modify surgical history")


# ── endpoints ────────────────────────────────────────────────────────────────

@router.get(
    "/{patient_id}/surgical-histories",
    response_model=List[SurgicalHistoryResponse],
    summary="List surgical histories for a patient",
)
def list_surgical_histories(
    patient_id: str,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_read_access(patient, current_user)

    query = db.query(SurgicalHistory).filter(SurgicalHistory.patient_id == patient_id)
    if active_only:
        query = query.filter(SurgicalHistory.is_active == True)  # noqa: E712
    return query.order_by(SurgicalHistory.surgery_date.desc().nullslast()).all()


@router.get(
    "/{patient_id}/surgical-histories/{history_id}",
    response_model=SurgicalHistoryResponse,
    summary="Get a single surgical-history record",
)
def get_surgical_history(
    patient_id: str,
    history_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_read_access(patient, current_user)

    record = (
        db.query(SurgicalHistory)
        .filter(SurgicalHistory.id == history_id, SurgicalHistory.patient_id == patient_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Surgical history record not found")
    return record


@router.post(
    "/{patient_id}/surgical-histories",
    response_model=SurgicalHistoryResponse,
    status_code=201,
    summary="Add a surgical-history record",
)
def create_surgical_history(
    patient_id: str,
    payload: SurgicalHistoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_write_access(patient, current_user)

    record = SurgicalHistory(
        patient_id=patient.id,
        **payload.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.put(
    "/{patient_id}/surgical-histories/{history_id}",
    response_model=SurgicalHistoryResponse,
    summary="Update a surgical-history record",
)
def update_surgical_history(
    patient_id: str,
    history_id: str,
    payload: SurgicalHistoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_write_access(patient, current_user)

    record = (
        db.query(SurgicalHistory)
        .filter(SurgicalHistory.id == history_id, SurgicalHistory.patient_id == patient_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Surgical history record not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(record, field, value)

    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.delete(
    "/{patient_id}/surgical-histories/{history_id}",
    status_code=204,
    summary="Delete a surgical-history record",
)
def delete_surgical_history(
    patient_id: str,
    history_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> None:
    patient = _get_patient_or_404(db, patient_id)
    _assert_write_access(patient, current_user)

    record = (
        db.query(SurgicalHistory)
        .filter(SurgicalHistory.id == history_id, SurgicalHistory.patient_id == patient_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Surgical history record not found")

    db.delete(record)
    db.commit()

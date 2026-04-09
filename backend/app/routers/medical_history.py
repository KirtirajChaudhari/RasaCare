"""
Medical-history CRUD endpoints.

All routes are nested under /patients/{patient_id}/medical-histories.
The router is mounted in main.py with the patients prefix.
"""

from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api import deps
from app.database import get_db
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.medical_history import MedicalHistory
from app.schemas.medical_history import (
    MedicalHistoryCreate,
    MedicalHistoryUpdate,
    MedicalHistoryResponse,
)

router = APIRouter()


# ── helpers ──────────────────────────────────────────────────────────────────

def _get_patient_or_404(db: Session, patient_id: str) -> Patient:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


def _assert_read_access(patient: Patient, current_user: User) -> None:
    """Admin, treating doctor, or the patient themselves may read."""
    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
    is_self = current_user.role == UserRole.PATIENT and str(patient.user_id) == str(current_user.id)
    if not (is_admin or is_doctor or is_self):
        raise HTTPException(status_code=403, detail="Not enough permissions")


def _assert_write_access(patient: Patient, current_user: User) -> None:
    """Only treating doctor or admin may create / update / delete."""
    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
    if not (is_admin or is_doctor):
        raise HTTPException(status_code=403, detail="Only the treating doctor or admin can modify medical history")


# ── endpoints ────────────────────────────────────────────────────────────────

@router.get(
    "/{patient_id}/medical-histories",
    response_model=List[MedicalHistoryResponse],
    summary="List medical histories for a patient",
)
def list_medical_histories(
    patient_id: str,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_read_access(patient, current_user)

    query = db.query(MedicalHistory).filter(MedicalHistory.patient_id == patient_id)
    if active_only:
        query = query.filter(MedicalHistory.is_active == True)  # noqa: E712
    return query.order_by(MedicalHistory.diagnosed_on.desc().nullslast()).all()


@router.get(
    "/{patient_id}/medical-histories/{history_id}",
    response_model=MedicalHistoryResponse,
    summary="Get a single medical-history record",
)
def get_medical_history(
    patient_id: str,
    history_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_read_access(patient, current_user)

    record = (
        db.query(MedicalHistory)
        .filter(MedicalHistory.id == history_id, MedicalHistory.patient_id == patient_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Medical history record not found")
    return record


@router.post(
    "/{patient_id}/medical-histories",
    response_model=MedicalHistoryResponse,
    status_code=201,
    summary="Add a medical-history record",
)
def create_medical_history(
    patient_id: str,
    payload: MedicalHistoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_write_access(patient, current_user)

    record = MedicalHistory(
        patient_id=patient.id,
        **payload.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.put(
    "/{patient_id}/medical-histories/{history_id}",
    response_model=MedicalHistoryResponse,
    summary="Update a medical-history record",
)
def update_medical_history(
    patient_id: str,
    history_id: str,
    payload: MedicalHistoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = _get_patient_or_404(db, patient_id)
    _assert_write_access(patient, current_user)

    record = (
        db.query(MedicalHistory)
        .filter(MedicalHistory.id == history_id, MedicalHistory.patient_id == patient_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Medical history record not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(record, field, value)

    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.delete(
    "/{patient_id}/medical-histories/{history_id}",
    status_code=204,
    summary="Delete a medical-history record",
)
def delete_medical_history(
    patient_id: str,
    history_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> None:
    patient = _get_patient_or_404(db, patient_id)
    _assert_write_access(patient, current_user)

    record = (
        db.query(MedicalHistory)
        .filter(MedicalHistory.id == history_id, MedicalHistory.patient_id == patient_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Medical history record not found")

    db.delete(record)
    db.commit()

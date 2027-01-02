from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.api import deps
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.diet_plan import DietPlan, DietPlanVersion
from app.models.doctor_profile import DoctorProfile
from app.schemas.patient import (
    Patient as PatientSchema,
    PatientCreate,
    PatientUpdate,
    PatientLinkRequest,
    PatientSelf,
    PatientSelfSync,
    PatientDietItem,
)
from app.database import get_db
from app.services.patient_code import generate_unique_patient_code
from app.services.recommendation.EXPLAINABILITY_ENGINE import RECOMMENDATION_DISCLAIMER
from app.services.audit_service import log_action

router = APIRouter()

@router.get("", response_model=List[PatientSchema])
def read_patients(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve patients.
    """
    if current_user.role == UserRole.ADMIN:
        patients = db.query(Patient).offset(skip).limit(limit).all()
    else:
        patients = db.query(Patient).filter(Patient.doctor_id == current_user.id).offset(skip).limit(limit).all()
    return patients

@router.post("", response_model=PatientSchema)
def create_patient(
    *,
    db: Session = Depends(get_db),
    patient_in: PatientCreate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new patient.
    """
    if current_user.role == UserRole.PATIENT:
        raise HTTPException(status_code=400, detail="Patients cannot create other patients")

    existing_phone = db.query(Patient).filter(Patient.phone == patient_in.phone).first()
    if existing_phone:
        raise HTTPException(status_code=409, detail="Phone already registered with another patient")

    patient_payload = patient_in.model_dump()
    if not patient_payload.get("patient_code"):
        patient_payload["patient_code"] = generate_unique_patient_code(db)

    patient = Patient(
        **patient_payload,
        doctor_id=current_user.id,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/self", response_model=PatientSelf)
def read_patient_self(
    *,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """Get the current patient's own profile."""

    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Only patients can view their own profile")

    patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Profile not found")

    return patient

@router.get("/{id}", response_model=PatientSchema)
def read_patient(
    *,
    db: Session = Depends(get_db),
    id: str,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get patient by ID.
    """
    patient = db.query(Patient).filter(Patient.id == id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = patient.doctor_id == current_user.id
    is_self = patient.user_id == current_user.id
    if not (is_admin or is_doctor or is_self):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return patient


@router.patch("/{id}", response_model=PatientSchema)
@router.put("/{id}", response_model=PatientSchema)
def update_patient(
    *,
    db: Session = Depends(get_db),
    id: str,
    patient_in: PatientUpdate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    patient = db.query(Patient).filter(Patient.id == id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only doctors can update patient profiles")

    if current_user.role == UserRole.DOCTOR and patient.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    update_data = patient_in.model_dump(exclude_unset=True)
    if "patient_code" in update_data and update_data["patient_code"]:
        update_data["patient_code"] = update_data["patient_code"].strip().upper()

    for field, value in update_data.items():
        setattr(patient, field, value)

    patient.last_visit = datetime.now(timezone.utc)

    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/{id}/diet", response_model=List[PatientDietItem])
def read_patient_diet(
    *,
    db: Session = Depends(get_db),
    id: str,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get diet plans for a patient.
    """
    patient = db.query(Patient).filter(Patient.id == id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Permission check
    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = patient.doctor_id == current_user.id
    is_self = patient.user_id == current_user.id
    
    if not (is_admin or is_doctor or is_self):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    diet_plans = db.query(DietPlan).filter(DietPlan.patient_id == id).order_by(DietPlan.created_at.desc()).all()
    doctor_ids = {p.doctor_id for p in diet_plans if p.doctor_id}
    doctor_names = {
        dp.user_id: dp.name
        for dp in (db.query(DoctorProfile).filter(DoctorProfile.user_id.in_(doctor_ids)).all() if doctor_ids else [])
    }
    
    result = []
    for plan in diet_plans:
        # Get latest version for meal plan
        latest_version = (
            db.query(DietPlanVersion)
            .filter(DietPlanVersion.diet_plan_id == plan.id)
            .order_by(DietPlanVersion.created_at.desc())
            .first()
        )
        
        result.append(PatientDietItem(
            diet_plan_id=plan.id,
            created_at=plan.created_at,
            status=plan.status.value if hasattr(plan.status, "value") else str(plan.status),
            meal_plan=latest_version.meal_plan if latest_version else {},
            # Versions saved before the disclaimer was stored in meal_plan still get it here.
            disclaimer=RECOMMENDATION_DISCLAIMER,
            doctor_name=doctor_names.get(plan.doctor_id),
        ))
        
    return result

@router.post("/link", response_model=PatientSchema)
def link_patient_by_code(
    *,
    db: Session = Depends(get_db),
    payload: PatientLinkRequest,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """Allow doctors to attach an existing patient record using the shareable code."""

    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only doctors can link patients")

    code = payload.patient_code.strip().upper()
    patient = db.query(Patient).filter(func.upper(Patient.patient_code) == code).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Invalid patient code")

    if patient.doctor_id and patient.doctor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=409, detail="Patient already linked to another doctor")

    if current_user.role == UserRole.DOCTOR:
        patient.doctor_id = current_user.id

    db.add(patient)
    db.commit()
    db.refresh(patient)
    log_action(db, user_id=current_user.id, action="patient_linked", details={
        "patient_id": str(patient.id),
        "patient_code": code,
    })
    return patient


@router.post("/self", response_model=PatientSchema)
def sync_patient_self(
    *,
    db: Session = Depends(get_db),
    payload: PatientSelfSync,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """Allow a patient account to create or update their own patient profile."""

    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Only patients can sync their own profile")

    patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()

    # A code is given once. Signing in again must not replace it.
    requested = (payload.patient_code or "").strip().upper()
    current = (patient.patient_code or "").upper() if patient else ""
    if current and requested and requested != current:
        raise HTTPException(status_code=409, detail="Patient code cannot be reassigned")
    code = current or requested or generate_unique_patient_code(db)

    phone_conflict = (
        db.query(Patient)
        .filter(Patient.phone == payload.phone, Patient.user_id != current_user.id)
        .first()
    )
    if phone_conflict:
        raise HTTPException(status_code=409, detail="Phone already registered with another patient")

    code_conflict = (
        db.query(Patient)
        .filter(func.upper(Patient.patient_code) == code, Patient.user_id != current_user.id)
        .first()
    )
    if code_conflict:
        raise HTTPException(status_code=409, detail="Patient code already in use")

    # An absent value never erases a recorded one.
    payload_data = payload.model_dump(exclude_none=True)
    payload_data["patient_code"] = code

    if not patient:
        patient = Patient(
            **payload_data,
            user_id=current_user.id,
        )
        db.add(patient)
    else:
        for field, value in payload_data.items():
            setattr(patient, field, value)

    db.commit()
    db.refresh(patient)
    return patient

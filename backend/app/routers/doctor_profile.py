from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api import deps
from app.models.user import User, UserRole
from app.models.doctor_profile import DoctorProfile
from app.schemas import doctor_profile as schemas
from app.database import get_db

router = APIRouter()

QUALIFICATION_FIELDS = [
    "name", "gender", "contact_details",
    "ug_degree", "pg_degree", "pg_specialisation",
    "university", "state_of_registration", "registration_number",
    "clinic_name", "clinic_address",
]


def _build_qualification(profile: DoctorProfile) -> str:
    parts = []
    if profile.ug_degree:
        parts.append(profile.ug_degree)
    pg = profile.pg_degree
    if pg and pg.lower() not in ("none", ""):
        spec = f" ({profile.pg_specialisation})" if profile.pg_specialisation else ""
        parts.append(f"{pg}{spec}")
    return " ".join(parts) if parts else "Ayurvedic Physician"


def _is_profile_complete(profile: DoctorProfile) -> bool:
    return bool(profile.ug_degree and profile.registration_number)


def _enrich(profile: DoctorProfile, email: str) -> dict:
    data = schemas.DoctorProfile.model_validate(profile).model_dump()
    data["email"] = email
    data["display_qualification"] = _build_qualification(profile)
    return data


@router.get("/profile")
def get_doctor_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Not authorized")

    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    return _enrich(profile, current_user.email)


@router.post("/profile")
def create_doctor_profile(
    *,
    db: Session = Depends(get_db),
    profile_in: schemas.DoctorProfileCreate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Not authorized")

    existing = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Profile already exists")

    data = profile_in.dict(exclude_unset=False)
    profile = DoctorProfile(user_id=current_user.id, **{k: data.get(k) for k in QUALIFICATION_FIELDS if data.get(k) is not None})
    profile.profile_complete = _is_profile_complete(profile)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _enrich(profile, current_user.email)


@router.put("/profile")
@router.patch("/profile")
def update_doctor_profile(
    *,
    db: Session = Depends(get_db),
    profile_in: schemas.DoctorProfileUpdate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Not authorized")

    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    update_data = profile_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    profile.profile_complete = _is_profile_complete(profile)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _enrich(profile, current_user.email)

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api import deps
from app.models.user import User, UserRole
from app.models.doctor_profile import DoctorProfile
from app.schemas import doctor_profile as schemas
from app.database import get_db

router = APIRouter()

@router.get("/profile", response_model=schemas.DoctorProfile)
def get_doctor_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get current user's doctor profile.
    """
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
        
    return profile

@router.post("/profile", response_model=schemas.DoctorProfile)
def create_doctor_profile(
    *,
    db: Session = Depends(get_db),
    profile_in: schemas.DoctorProfileCreate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new doctor profile for current user.
    """
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    existing_profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if existing_profile:
        raise HTTPException(status_code=400, detail="Profile already exists")
        
    profile = DoctorProfile(
        user_id=current_user.id,
        name=profile_in.name,
        gender=profile_in.gender,
        contact_details=profile_in.contact_details
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile

@router.put("/profile", response_model=schemas.DoctorProfile)
def update_doctor_profile(
    *,
    db: Session = Depends(get_db),
    profile_in: schemas.DoctorProfileUpdate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Update current user's doctor profile.
    """
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
        
    update_data = profile_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)
        
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile

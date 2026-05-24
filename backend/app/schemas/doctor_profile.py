from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from uuid import UUID


class DoctorProfileBase(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    contact_details: Optional[str] = None
    ug_degree: Optional[str] = None
    pg_degree: Optional[str] = None
    pg_specialisation: Optional[str] = None
    university: Optional[str] = None
    state_of_registration: Optional[str] = None
    registration_number: Optional[str] = None
    clinic_name: Optional[str] = None
    clinic_address: Optional[str] = None


class DoctorProfileCreate(DoctorProfileBase):
    name: str


class DoctorProfileUpdate(DoctorProfileBase):
    pass


class DoctorProfile(DoctorProfileBase):
    id: UUID
    user_id: UUID
    name: str
    profile_complete: bool = False
    created_at: datetime
    email: Optional[str] = None          # populated by router from User.email
    display_qualification: Optional[str] = None  # computed by router

    class Config:
        from_attributes = True

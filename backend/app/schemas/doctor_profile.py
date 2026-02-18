from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from uuid import UUID

# Shared properties
class DoctorProfileBase(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    contact_details: Optional[str] = None

# Properties to receive on creation
class DoctorProfileCreate(DoctorProfileBase):
    name: str

# Properties to receive on update
class DoctorProfileUpdate(DoctorProfileBase):
    pass

# Properties to return to client
class DoctorProfile(DoctorProfileBase):
    id: UUID
    user_id: UUID
    name: str # Enforce name is present
    created_at: datetime

    class Config:
        from_attributes = True

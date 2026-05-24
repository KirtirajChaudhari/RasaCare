from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from app.models.user import UserRole

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: UUID
    role: UserRole
    patient_code: Optional[str] = None
    profile_needs_update: Optional[bool] = None

class TokenData(BaseModel):
    id: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    patient_code: Optional[str] = None

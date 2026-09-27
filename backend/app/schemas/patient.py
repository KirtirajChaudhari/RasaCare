from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any, Literal
from uuid import UUID
from datetime import date, datetime

# Mirrors the CHECK constraint in migration c3a7d9e1b2f4.
# Sama / None both mean "no override — use Prakriti in diet generation".
_VikritiValue = Optional[Literal[
    "Vata", "Pitta", "Kapha",
    "Vata-Pitta", "Vata-Kapha", "Pitta-Kapha",
    "Tridosha", "Sama",
]]

class PatientBase(BaseModel):
    name: str
    age: Optional[int] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    prakriti: Optional[str] = None
    vikriti: _VikritiValue = None
    phone: Optional[str] = None
    allergies: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    lifestyle: Optional[str] = None
    agni: Optional[str] = None
    notes: Optional[str] = None
    patient_code: Optional[str] = None
    dietary_preference:   Optional[str]       = None
    food_restrictions:    Optional[List[str]] = None
    medications:          Optional[List[str]] = None
    pregnancy_status:     Optional[bool]      = False
    is_lactating:         Optional[bool]      = False
    ckd_stage:            Optional[int]       = None
    hba1c:                Optional[float]     = None
    is_immunocompromised: Optional[bool]      = False
    medical_conditions:   Optional[List[str]] = Field(default_factory=list)

class PatientCreate(PatientBase):
    phone: str
    user_id: Optional[UUID] = None

class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    prakriti: Optional[str] = None
    vikriti: _VikritiValue = None
    phone: Optional[str] = None
    allergies: Optional[List[str]] = None
    conditions: Optional[List[str]] = None
    lifestyle: Optional[str] = None
    agni: Optional[str] = None
    notes: Optional[str] = None
    patient_code: Optional[str] = None
    dietary_preference:   Optional[str]       = None
    food_restrictions:    Optional[List[str]] = None
    medications:          Optional[List[str]] = None
    pregnancy_status:     Optional[bool]      = None
    is_lactating:         Optional[bool]      = None
    ckd_stage:            Optional[int]       = None
    hba1c:                Optional[float]     = None
    is_immunocompromised: Optional[bool]      = None
    medical_conditions:   Optional[List[str]] = None

class PatientInDBBase(PatientBase):
    id: UUID
    doctor_id: Optional[UUID] = None
    user_id: UUID
    patient_code: str
    last_visit: Optional[datetime] = None

    class Config:
        from_attributes = True

class Patient(PatientInDBBase):
    pass


class PatientLinkRequest(BaseModel):
    patient_code: str
    doctor_id: Optional[UUID] = None


class PatientSelf(BaseModel):
    id: UUID
    name: str
    phone: str
    patient_code: str
    age: Optional[int] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    doctor_id: Optional[UUID] = None
    prakriti: Optional[str] = None
    vikriti: _VikritiValue = None

    class Config:
        from_attributes = True


class PatientSelfSync(BaseModel):
    name: str
    phone: str
    patient_code: str
    age: Optional[int] = None
    dob: Optional[date] = None
    gender: Optional[str] = None

    @field_validator("dob")
    @classmethod
    def validate_dob_not_future(cls, value: Optional[date]) -> Optional[date]:
        if value and value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class PatientDietItem(BaseModel):
    diet_plan_id: UUID
    created_at: datetime
    status: str
    meal_plan: Optional[Dict[str, Any]] = None
    disclaimer: str = ""
    doctor_name: Optional[str] = None

    class Config:
        from_attributes = True

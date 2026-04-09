"""Pydantic schemas for MedicalHistory CRUD."""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import date, datetime


class MedicalHistoryBase(BaseModel):
    condition_code: str = Field(..., description="Standardised code, e.g. T2DM, HTN, CKD_3, GOUT")
    condition_name: str = Field(..., description="Human-readable label")
    severity: Optional[str] = Field(None, description="mild | moderate | severe, or CKD stage")

    # Key clinical markers
    hba1c: Optional[float] = None
    egfr: Optional[float] = None
    bmi: Optional[float] = None
    bp_systolic: Optional[float] = None
    bp_diastolic: Optional[float] = None
    cholesterol_total: Optional[float] = None
    cholesterol_ldl: Optional[float] = None
    cholesterol_hdl: Optional[float] = None
    triglycerides: Optional[float] = None
    uric_acid: Optional[float] = None
    creatinine: Optional[float] = None
    tsh: Optional[float] = None

    # Extra structured data
    lab_values: Optional[Dict[str, Any]] = Field(default_factory=dict)

    # Metadata
    diagnosed_on: Optional[date] = None
    is_active: bool = True
    notes: Optional[str] = None


class MedicalHistoryCreate(MedicalHistoryBase):
    """Body for POST — patient_id comes from the URL path."""
    pass


class MedicalHistoryUpdate(BaseModel):
    """All fields optional for PATCH-style updates."""
    condition_code: Optional[str] = None
    condition_name: Optional[str] = None
    severity: Optional[str] = None
    hba1c: Optional[float] = None
    egfr: Optional[float] = None
    bmi: Optional[float] = None
    bp_systolic: Optional[float] = None
    bp_diastolic: Optional[float] = None
    cholesterol_total: Optional[float] = None
    cholesterol_ldl: Optional[float] = None
    cholesterol_hdl: Optional[float] = None
    triglycerides: Optional[float] = None
    uric_acid: Optional[float] = None
    creatinine: Optional[float] = None
    tsh: Optional[float] = None
    lab_values: Optional[Dict[str, Any]] = None
    diagnosed_on: Optional[date] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class MedicalHistoryResponse(MedicalHistoryBase):
    """Returned to clients — includes server-generated fields."""
    id: UUID
    patient_id: UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

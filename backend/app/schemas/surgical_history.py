"""Pydantic schemas for SurgicalHistory CRUD."""

from pydantic import BaseModel, Field
from typing import Optional, List, Any
from uuid import UUID
from datetime import date, datetime


class SurgicalHistoryBase(BaseModel):
    surgery_code: str = Field(..., description="Standardised code, e.g. CHOLECYSTECTOMY, BARIATRIC_SLEEVE")
    surgery_name: str = Field(..., description="Human-readable label")
    surgery_type: Optional[str] = Field(None, description="Sub-type, e.g. 'sleeve' / 'rygb' for bariatric")

    # Timing
    surgery_date: Optional[date] = None
    months_post_op: Optional[float] = None

    # Clinical context
    complications: Optional[List[Any]] = Field(default_factory=list)
    current_status: Optional[str] = Field(None, description="acute_recovery | stable | chronic_adaptation")

    # Metadata
    is_active: bool = True
    notes: Optional[str] = None


class SurgicalHistoryCreate(SurgicalHistoryBase):
    """Body for POST — patient_id comes from the URL path."""
    pass


class SurgicalHistoryUpdate(BaseModel):
    """All fields optional for PATCH-style updates."""
    surgery_code: Optional[str] = None
    surgery_name: Optional[str] = None
    surgery_type: Optional[str] = None
    surgery_date: Optional[date] = None
    months_post_op: Optional[float] = None
    complications: Optional[List[Any]] = None
    current_status: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class SurgicalHistoryResponse(SurgicalHistoryBase):
    """Returned to clients — includes server-generated fields."""
    id: UUID
    patient_id: UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

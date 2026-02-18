from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from app.models.diet_plan import DietPlanStatus

class DietPlanBase(BaseModel):
    patient_id: UUID
    status: DietPlanStatus = DietPlanStatus.DRAFT

class DietPlanCreate(DietPlanBase):
    meal_plan: Dict[str, Any]
    nutritional_summary: Optional[Dict[str, Any]] = None
    ayurvedic_analysis: Optional[Dict[str, Any]] = None
    warnings: List[str] = []

class DietPlanUpdate(BaseModel):
    status: Optional[DietPlanStatus] = None
    meal_plan: Optional[Dict[str, Any]] = None
    nutritional_summary: Optional[Dict[str, Any]] = None
    ayurvedic_analysis: Optional[Dict[str, Any]] = None
    warnings: Optional[List[str]] = None

class DietPlanVersionOut(BaseModel):
    id: UUID
    version_number: str
    created_at: datetime
    meal_plan: Dict[str, Any]
    nutritional_summary: Optional[Dict[str, Any]]
    ayurvedic_analysis: Optional[Dict[str, Any]]
    warnings: List[str]

    class Config:
        from_attributes = True

class DietPlanOut(DietPlanBase):
    id: UUID
    doctor_id: UUID
    created_at: datetime
    versions: List[DietPlanVersionOut] = []

    class Config:
        from_attributes = True

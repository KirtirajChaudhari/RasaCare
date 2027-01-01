from pydantic import BaseModel, model_validator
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


class WarningOverrideItem(BaseModel):
    index: int
    overridden: bool = False
    reason: Optional[str] = None

    @model_validator(mode="after")
    def _override_needs_rationale(self) -> "WarningOverrideItem":
        # Paper + safety suite: an override without a rationale is rejected.
        if self.overridden and not (self.reason or "").strip():
            raise ValueError(f"override of warning {self.index} needs a clinical rationale")
        self.reason = (self.reason or "").strip() or None
        return self


class DietEditedMeals(BaseModel):
    breakfast: List[str] = []
    lunch: List[str] = []
    dinner: List[str] = []


class DietOverridesPayload(BaseModel):
    kg: List[WarningOverrideItem] = []
    viruddha: List[WarningOverrideItem] = []


class SaveEditedDietPlanRequest(BaseModel):
    patient_id: UUID
    original_plan_id: UUID
    # The version whose warning lists the override indexes point into.
    source_version_id: UUID
    meals: DietEditedMeals
    overrides: DietOverridesPayload
    doctor_notes: Optional[str] = None


class SaveEditedDietPlanResponse(BaseModel):
    diet_plan_id: UUID
    version_id: UUID
    version_number: str
    saved_at: datetime
    meal_plan: Dict[str, Any]
    disclaimer: Optional[str] = None

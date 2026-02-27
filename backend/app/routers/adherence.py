"""
Adherence log endpoints — patients record daily wellness data.
Also serves the daily-plan endpoint for the checklist view.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.api import deps
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.adherence import AdherenceLog
from app.models.diet_plan import DietPlan, DietPlanVersion
from app.services.audit_service import log_action

router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────────────

class AdherenceCreate(BaseModel):
    date: date
    water_intake: float = Field(ge=0)
    bowel_movement: str = "Normal"
    mood: str = "Good"
    sleep_quality: int = Field(ge=1, le=10, default=7)
    notes: str | None = None


class AdherenceOut(BaseModel):
    id: str
    patient_id: str
    date: date
    water_intake: float
    bowel_movement: str
    mood: str
    sleep_quality: int
    notes: str | None
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def from_orm_row(cls, row) -> "AdherenceOut":
        return cls(
            id=str(row.id),
            patient_id=str(row.patient_id),
            date=row.date,
            water_intake=row.water_intake,
            bowel_movement=row.bowel_movement,
            mood=row.mood,
            sleep_quality=row.sleep_quality,
            notes=row.notes,
            created_at=row.created_at,
        )


class DailyMealItem(BaseModel):
    id: int
    text: str
    time: str
    type: str
    tags: list[str] = []


class DailyPlanOut(BaseModel):
    meals: list[DailyMealItem]
    plan_date: str


# ── Helpers ──────────────────────────────────────────────────────────────────

MEAL_TIMES = {"breakfast": "08:00 AM", "lunch": "12:30 PM", "snack": "04:00 PM", "dinner": "07:30 PM"}


def _resolve_patient(db: Session, user: User) -> Patient:
    patient = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    return patient


# ── CRUD ─────────────────────────────────────────────────────────────────────

@router.post("", response_model=AdherenceOut)
def create_adherence_log(
    payload: AdherenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
):
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Only patients can log adherence")

    patient = _resolve_patient(db, current_user)

    entry = AdherenceLog(
        patient_id=patient.id,
        date=payload.date,
        water_intake=payload.water_intake,
        bowel_movement=payload.bowel_movement,
        mood=payload.mood,
        sleep_quality=payload.sleep_quality,
        notes=payload.notes,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    log_action(db, user_id=current_user.id, action="adherence_logged", details={
        "patient_id": str(patient.id),
        "date": str(payload.date),
    })

    return AdherenceOut.from_orm_row(entry)


@router.get("", response_model=List[AdherenceOut])
def list_adherence_logs(
    limit: int = Query(30, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
):
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Only patients can view their adherence logs")

    patient = _resolve_patient(db, current_user)

    rows = (
        db.query(AdherenceLog)
        .filter(AdherenceLog.patient_id == patient.id)
        .order_by(desc(AdherenceLog.date))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [AdherenceOut.from_orm_row(r) for r in rows]


# ── Daily Plan (derived from latest diet plan) ──────────────────────────────

@router.get("/daily-plan", response_model=DailyPlanOut)
def get_daily_plan(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
):
    """Return today's meal checklist derived from the patient's latest prescribed diet plan."""
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Only patients can view their daily plan")

    patient = _resolve_patient(db, current_user)

    latest_plan = (
        db.query(DietPlan)
        .filter(DietPlan.patient_id == patient.id)
        .order_by(DietPlan.created_at.desc())
        .first()
    )

    if not latest_plan:
        return DailyPlanOut(meals=[], plan_date=date.today().isoformat())

    latest_version = (
        db.query(DietPlanVersion)
        .filter(DietPlanVersion.diet_plan_id == latest_plan.id)
        .order_by(DietPlanVersion.created_at.desc())
        .first()
    )

    if not latest_version or not latest_version.meal_plan:
        return DailyPlanOut(meals=[], plan_date=date.today().isoformat())

    meals_data = latest_version.meal_plan.get("meals", {})
    result_meals: list[DailyMealItem] = []
    counter = 1

    for meal_type in ("breakfast", "lunch", "snack", "dinner"):
        section = meals_data.get(meal_type)
        if not section:
            continue
        items = section.get("items") or []
        time = MEAL_TIMES.get(meal_type, "")
        for item_text in items:
            if not item_text or not str(item_text).strip():
                continue
            result_meals.append(DailyMealItem(
                id=counter,
                text=str(item_text).strip(),
                time=time,
                type=meal_type,
                tags=section.get("tags", []),
            ))
            counter += 1

    return DailyPlanOut(meals=result_meals, plan_date=date.today().isoformat())

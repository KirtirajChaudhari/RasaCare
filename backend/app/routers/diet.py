from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.api import deps
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.diet_plan import DietPlan, DietPlanVersion, DietPlanStatus
from app.database import get_db
from app.services.diet import DietGenerator
from app.services.pdf_service import PdfService
from app.services.audit_service import log_action
from app.schemas.diet_plan import SaveEditedDietPlanRequest, SaveEditedDietPlanResponse
import uuid
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


def _next_version_number(existing_versions: list[DietPlanVersion]) -> str:
    max_number = 0
    for version in existing_versions:
        raw = (version.version_number or "").strip().lower()
        if raw.startswith("v") and raw[1:].isdigit():
            max_number = max(max_number, int(raw[1:]))
    return f"v{max_number + 1}"


def _assert_plan_access(db: Session, current_user: User, diet_plan: DietPlan) -> None:
    patient = db.query(Patient).filter(Patient.id == diet_plan.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
    is_self = current_user.role == UserRole.PATIENT and str(patient.user_id) == str(current_user.id)
    if not (is_admin or is_doctor or is_self):
        raise HTTPException(status_code=403, detail="Not enough permissions")

@router.post("/generate/{patient_id}", response_model=Any)
def generate_diet_plan(
    *,
    db: Session = Depends(get_db),
    patient_id: str,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Generate a diet plan for a patient based on Ayurvedic principles.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Permission check: admin or the patient's doctor
    if current_user.role != UserRole.ADMIN and str(patient.doctor_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    if not patient.prakriti:
        raise HTTPException(status_code=400, detail="Patient Prakriti Not Assessed")

    generator = DietGenerator(db)
    try:
        plan = generator.generate_plan(str(patient.id))

        diet_plan = DietPlan(
            patient_id=patient.id,
            doctor_id=current_user.id,
            status=DietPlanStatus.PRESCRIBED,
        )
        db.add(diet_plan)
        db.flush()

        version = DietPlanVersion(
            diet_plan_id=diet_plan.id,
            version_number="v1",
            meal_plan=plan,
            nutritional_summary=plan.get("nutritional_summary"),
            ayurvedic_analysis=plan.get("ayurvedic_analysis"),
            warnings=plan.get("viruddha_warnings", []),
        )
        db.add(version)

        patient.last_visit = datetime.now(timezone.utc)
        db.add(patient)

        db.commit()
        log_action(db, user_id=current_user.id, action="diet_plan_generated", details={
            "patient_id": str(patient.id),
            "diet_plan_id": str(diet_plan.id),
        })
        return {
            **plan,
            "diet_plan_id": str(diet_plan.id),
            "version_id": str(version.id),
            "version_number": version.version_number,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/save-edited", response_model=SaveEditedDietPlanResponse)
def save_edited_diet_plan(
    *,
    payload: SaveEditedDietPlanRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Persist clinician-edited meal plan as a new version with warning override audit trail.
    """
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only doctors can save edited diet plans")

    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    if current_user.role == UserRole.DOCTOR and str(patient.doctor_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    diet_plan = db.query(DietPlan).filter(DietPlan.id == payload.original_plan_id).first()
    if not diet_plan:
        raise HTTPException(status_code=404, detail="Diet plan not found")

    if str(diet_plan.patient_id) != str(payload.patient_id):
        raise HTTPException(status_code=400, detail="Diet plan does not belong to this patient")

    latest_version = (
        db.query(DietPlanVersion)
        .filter(DietPlanVersion.diet_plan_id == diet_plan.id)
        .order_by(DietPlanVersion.created_at.desc())
        .first()
    )
    if not latest_version:
        raise HTTPException(status_code=404, detail="No existing diet plan version found")

    previous_plan = latest_version.meal_plan or {}
    previous_kg_warnings = previous_plan.get("kg_warnings", [])
    previous_viruddha_warnings = previous_plan.get("viruddha_warnings", [])

    active_kg_warnings = [
        warning
        for idx, warning in enumerate(previous_kg_warnings)
        if not any(o.index == idx and o.overridden for o in payload.overrides.kg)
    ]
    active_viruddha_warnings = [
        warning
        for idx, warning in enumerate(previous_viruddha_warnings)
        if not any(o.index == idx and o.overridden for o in payload.overrides.viruddha)
    ]

    edited_meal_plan = {
        **previous_plan,
        "meals": {
            **(previous_plan.get("meals") or {}),
            "breakfast": {
                **((previous_plan.get("meals") or {}).get("breakfast") or {}),
                "items": payload.meals.breakfast,
            },
            "lunch": {
                **((previous_plan.get("meals") or {}).get("lunch") or {}),
                "items": payload.meals.lunch,
            },
            "dinner": {
                **((previous_plan.get("meals") or {}).get("dinner") or {}),
                "items": payload.meals.dinner,
            },
        },
        "kg_warnings": active_kg_warnings,
        "viruddha_warnings": active_viruddha_warnings,
    }

    existing_versions = db.query(DietPlanVersion).filter(DietPlanVersion.diet_plan_id == diet_plan.id).all()
    version_number = _next_version_number(existing_versions)

    audit_payload = {
        "edited_by_doctor_id": str(current_user.id),
        "edited_at": datetime.now(timezone.utc).isoformat(),
        "doctor_notes": payload.doctor_notes,
        "overrides": payload.overrides.model_dump(),
        "source_version_id": str(latest_version.id),
    }

    edited_version = DietPlanVersion(
        diet_plan_id=diet_plan.id,
        version_number=version_number,
        meal_plan=edited_meal_plan,
        nutritional_summary=latest_version.nutritional_summary,
        ayurvedic_analysis={
            **(latest_version.ayurvedic_analysis or {}),
            "clinical_edit_audit": audit_payload,
        },
        warnings=active_viruddha_warnings,
    )
    db.add(edited_version)

    diet_plan.status = DietPlanStatus.PRESCRIBED
    diet_plan.doctor_id = current_user.id
    db.add(diet_plan)
    db.commit()
    db.refresh(edited_version)

    log_action(db, user_id=current_user.id, action="diet_plan_edited", details={
        "patient_id": str(payload.patient_id),
        "diet_plan_id": str(diet_plan.id),
        "version_number": edited_version.version_number,
        "kg_overrides": len([o for o in payload.overrides.kg if o.overridden]),
        "viruddha_overrides": len([o for o in payload.overrides.viruddha if o.overridden]),
    })

    logger.info(
        "diet_plan_edit_saved plan_id=%s patient_id=%s version=%s doctor_id=%s kg_overrides=%s viruddha_overrides=%s",
        diet_plan.id,
        payload.patient_id,
        edited_version.version_number,
        current_user.id,
        len([o for o in payload.overrides.kg if o.overridden]),
        len([o for o in payload.overrides.viruddha if o.overridden]),
    )

    return SaveEditedDietPlanResponse(
        diet_plan_id=diet_plan.id,
        version_id=edited_version.id,
        version_number=edited_version.version_number,
        saved_at=edited_version.created_at,
        meal_plan=edited_version.meal_plan,
    )


@router.get("/versions/{plan_id}")
def get_diet_plan_versions(
    *,
    plan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    diet_plan = db.query(DietPlan).filter(DietPlan.id == plan_id).first()
    if not diet_plan:
        raise HTTPException(status_code=404, detail="Diet plan not found")

    _assert_plan_access(db, current_user, diet_plan)

    versions = (
        db.query(DietPlanVersion)
        .filter(DietPlanVersion.diet_plan_id == diet_plan.id)
        .order_by(DietPlanVersion.created_at.asc())
        .all()
    )

    return {
        "diet_plan_id": str(diet_plan.id),
        "patient_id": str(diet_plan.patient_id),
        "versions": [
            {
                "id": str(v.id),
                "version_number": v.version_number,
                "created_at": v.created_at,
                "meal_plan": v.meal_plan,
                "warnings": v.warnings or [],
                "clinical_edit_audit": (v.ayurvedic_analysis or {}).get("clinical_edit_audit"),
            }
            for v in versions
        ],
    }


@router.get("/compare/{plan_id}")
def compare_diet_plan_versions(
    *,
    plan_id: str,
    version_a: str,
    version_b: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    diet_plan = db.query(DietPlan).filter(DietPlan.id == plan_id).first()
    if not diet_plan:
        raise HTTPException(status_code=404, detail="Diet plan not found")

    _assert_plan_access(db, current_user, diet_plan)

    versions = (
        db.query(DietPlanVersion)
        .filter(DietPlanVersion.diet_plan_id == diet_plan.id)
        .all()
    )
    by_version = {v.version_number: v for v in versions}

    left = by_version.get(version_a)
    right = by_version.get(version_b)
    if not left or not right:
        raise HTTPException(status_code=404, detail="One or both versions not found")

    left_meals = (left.meal_plan or {}).get("meals", {})
    right_meals = (right.meal_plan or {}).get("meals", {})
    meal_types = ("breakfast", "lunch", "dinner")
    diff: dict[str, Any] = {}
    for meal in meal_types:
        left_items = ((left_meals.get(meal) or {}).get("items")) or []
        right_items = ((right_meals.get(meal) or {}).get("items")) or []
        left_set = {str(i).strip().lower() for i in left_items if str(i).strip()}
        right_set = {str(i).strip().lower() for i in right_items if str(i).strip()}
        diff[meal] = {
            "from": left_items,
            "to": right_items,
            "added": sorted(list(right_set - left_set)),
            "removed": sorted(list(left_set - right_set)),
        }

    return {
        "diet_plan_id": str(diet_plan.id),
        "patient_id": str(diet_plan.patient_id),
        "version_a": {
            "id": str(left.id),
            "version_number": left.version_number,
            "created_at": left.created_at,
            "clinical_edit_audit": (left.ayurvedic_analysis or {}).get("clinical_edit_audit"),
            "warnings": {
                "kg": (left.meal_plan or {}).get("kg_warnings", []),
                "viruddha": (left.meal_plan or {}).get("viruddha_warnings", []),
            },
        },
        "version_b": {
            "id": str(right.id),
            "version_number": right.version_number,
            "created_at": right.created_at,
            "clinical_edit_audit": (right.ayurvedic_analysis or {}).get("clinical_edit_audit"),
            "warnings": {
                "kg": (right.meal_plan or {}).get("kg_warnings", []),
                "viruddha": (right.meal_plan or {}).get("viruddha_warnings", []),
            },
        },
        "meal_diff": diff,
    }

@router.post("/utils/generate-pdf", response_model=Any)
def generate_pdf(
    *,
    diet_plan: dict = Body(...),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Generate a PDF from a diet plan object and upload it to Supabase Storage.
    Returns the public URL of the generated PDF.
    """
    pdf_service = PdfService()
    try:
        # Generate PDF bytes
        pdf_bytes = pdf_service.generate_diet_pdf(diet_plan)
        
        # Create a unique filename
        filename = f"diet_plan_{uuid.uuid4()}.pdf"
        
        # Upload
        url = pdf_service.upload_pdf(pdf_bytes, filename)
        
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.get("/prescriptions")
def list_doctor_prescriptions(
    *,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """Return all diet plans prescribed by the current doctor."""
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only doctors can list prescriptions")

    query = db.query(DietPlan).order_by(DietPlan.created_at.desc())
    if current_user.role == UserRole.DOCTOR:
        query = query.filter(DietPlan.doctor_id == current_user.id)

    plans = query.all()
    result = []
    for plan in plans:
        patient = db.query(Patient).filter(Patient.id == plan.patient_id).first()
        latest_version = (
            db.query(DietPlanVersion)
            .filter(DietPlanVersion.diet_plan_id == plan.id)
            .order_by(DietPlanVersion.created_at.desc())
            .first()
        )
        result.append({
            "diet_plan_id": str(plan.id),
            "patient_id": str(plan.patient_id),
            "patient_name": patient.name if patient else "Unknown",
            "created_at": plan.created_at.isoformat() if plan.created_at else None,
            "status": plan.status.value if hasattr(plan.status, "value") else str(plan.status),
            "meal_plan": latest_version.meal_plan if latest_version else {},
        })
    return result

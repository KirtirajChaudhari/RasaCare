from typing import Any
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Body
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime, timezone, date
from app.api import deps
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.diet_plan import DietPlan, DietPlanVersion, DietPlanStatus, DietJob, DietJobStatus
from app.models.doctor_profile import DoctorProfile
from app.database import get_db, SessionLocal
from app.services.diet import DietGenerator
from app.services.diet.presenter import VIRUDDHA_WARNING_TYPES, recompute_plan
from app.services.diet.repository import FoodRepository
from app.services.pdf_service import PdfService
from app.services.audit_service import log_action
from app.data.conditions_registry import condition_display_name
from app.schemas.diet_plan import SaveEditedDietPlanRequest, SaveEditedDietPlanResponse
import uuid
import logging

try:
    from app.services.recommendation.RECOMMENDATION_PIPELINE import (
        RecommendationPipeline, PipelineError
    )
    RECOMMENDATION_PIPELINE_AVAILABLE = True
except ImportError:
    RECOMMENDATION_PIPELINE_AVAILABLE = False

router = APIRouter()
logger = logging.getLogger(__name__)

from app.services.recommendation.EXPLAINABILITY_ENGINE import RECOMMENDATION_DISCLAIMER as CLINICAL_DISCLAIMER


def _next_version_number(existing_versions: list[DietPlanVersion]) -> str:
    max_number = 0
    for version in existing_versions:
        raw = (version.version_number or "").strip().lower()
        if raw.startswith("v") and raw[1:].isdigit():
            max_number = max(max_number, int(raw[1:]))
    return f"v{max_number + 1}"


def _convert_recommendation_to_diet_plan(result: Any, patient: Any) -> dict:
    """Convert RecommendationPipeline result to the meal_plan dict used by DietPlanVersion."""
    recs = sorted(result.recommendations, key=lambda r: getattr(r, "rank", 999))

    def _food_name(scored_food: Any) -> str:
        food_obj = getattr(scored_food, "food", scored_food)
        name = getattr(food_obj, "name", getattr(food_obj, "food_name", None))
        return str(name).strip() if name else str(food_obj).strip()

    return {
        "meals": {
            "breakfast": {"items": [_food_name(r) for r in recs[0:3]]},
            "lunch":     {"items": [_food_name(r) for r in recs[3:6]]},
            "dinner":    {"items": [_food_name(r) for r in recs[6:9]]},
        },
        "nutritional_summary": {},
        "ayurvedic_analysis": {
            "generated_by": "RecommendationPipeline",
            "pipeline_run_id": result.pipeline_run_id,
            "scoring_formula_version": result.scoring_formula_version,
            "total_candidates_evaluated": result.total_candidates_evaluated,
            "pipeline_duration_ms": result.pipeline_duration_ms,
            "flags": result.flags,
            "prakriti": getattr(patient, "prakriti", ""),
            "generated_at": result.generated_at,
            "disclaimer": result.disclaimer,
            "recommendations_summary": [
                {
                    "food_name": _food_name(r),
                    "canonical_id": getattr(r, "food_canonical_id", None),
                    "final_score": getattr(r, "final_score", None),
                    "rank": getattr(r, "rank", None),
                    "confidence": getattr(r, "confidence", None),
                }
                for r in recs[:9]
            ],
        },
        "viruddha_warnings": [],
        "kg_warnings": [],
        "source": "recommendation_pipeline",
    }


def _override_audit(payload: SaveEditedDietPlanRequest, kg_warnings: list, viruddha_warnings: list) -> list[dict]:
    """Each override with the warning it silenced and the clinician's rationale, for the audit log."""
    def _text(w: Any) -> str:
        return w.get("message", "") if isinstance(w, dict) else str(w)

    out = []
    for kind, items, source in (("kg", payload.overrides.kg, kg_warnings), ("viruddha", payload.overrides.viruddha, viruddha_warnings)):
        for o in items:
            if o.overridden:
                warning = _text(source[o.index]) if 0 <= o.index < len(source) else ""
                out.append({"kind": kind, "index": o.index, "warning": warning, "rationale": o.reason})
    return out


def _foods_by_name(db: Session) -> dict:
    return {f.name.strip().lower(): f for f in FoodRepository(db).get_all()}


def _assert_patient_access(db: Session, current_user: User, patient_id) -> Patient:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    is_admin = current_user.role == UserRole.ADMIN
    is_doctor = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
    is_self = current_user.role == UserRole.PATIENT and str(patient.user_id) == str(current_user.id)
    if not (is_admin or is_doctor or is_self):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return patient


def _assert_plan_access(db: Session, current_user: User, diet_plan: DietPlan) -> None:
    _assert_patient_access(db, current_user, diet_plan.patient_id)


def _run_diet_generation(job_id: str, patient_id: str, doctor_id: str) -> None:
    """Background task: run generation, persist result, update job status."""
    db = SessionLocal()
    try:
        job = db.query(DietJob).filter(DietJob.id == job_id).first()
        if not job:
            return

        job.status = DietJobStatus.RUNNING
        job.updated_at = datetime.now(timezone.utc)
        db.commit()

        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            job.status = DietJobStatus.FAILED
            job.error = "Patient not found"
            job.updated_at = datetime.now(timezone.utc)
            db.commit()
            return

        generator = DietGenerator(db)
        plan = generator.generate_plan(str(patient.id))
        plan_status = DietPlanStatus.PRESCRIBED

        db.rollback()
        diet_plan = DietPlan(
            patient_id=patient.id,
            doctor_id=uuid.UUID(doctor_id),
            status=plan_status,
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

        result = {
            **plan,
            "diet_plan_id": str(diet_plan.id),
            "patient_id": patient_id,
            "version_id": str(version.id),
            "version_number": version.version_number,
            "status": plan_status.value,
            "disclaimer": CLINICAL_DISCLAIMER,
        }

        job.status = DietJobStatus.COMPLETE
        job.result = result
        job.updated_at = datetime.now(timezone.utc)
        db.commit()

        log_action(db, user_id=uuid.UUID(doctor_id), action="diet_plan_generated", details={
            "patient_id": patient_id,
            "patient_code": patient.patient_code,
            "diet_plan_id": str(diet_plan.id),
        })
    except Exception as exc:
        db.rollback()
        logger.exception("Diet generation job %s failed", job_id)
        try:
            job = db.query(DietJob).filter(DietJob.id == job_id).first()
            if job:
                job.status = DietJobStatus.FAILED
                job.error = str(exc)
                job.updated_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


@router.post("/generate/{patient_id}", status_code=202)
def generate_diet_plan(
    *,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    patient_id: str,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Enqueue an async diet plan generation job. Returns 202 with job_id immediately.
    Poll GET /diet/jobs/{job_id} to check status.
    """
    try:
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error during patient lookup") from exc
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    if current_user.role != UserRole.ADMIN and str(patient.doctor_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not enough permissions")

    if not patient.prakriti:
        raise HTTPException(status_code=400, detail="Patient Prakriti Not Assessed")

    job = DietJob(
        patient_id=patient.id,
        doctor_id=current_user.id,
        status=DietJobStatus.PENDING,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(
        _run_diet_generation,
        job_id=str(job.id),
        patient_id=str(patient.id),
        doctor_id=str(current_user.id),
    )

    return JSONResponse(
        status_code=202,
        content={"job_id": str(job.id), "status": "pending"},
    )


@router.get("/jobs/{job_id}")
def get_diet_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """Poll diet generation job status."""
    job = db.query(DietJob).filter(DietJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Verify the caller has access to this patient's jobs.
    patient = db.query(Patient).filter(Patient.id == job.patient_id).first()
    if patient:
        is_admin   = current_user.role == UserRole.ADMIN
        is_doctor  = current_user.role == UserRole.DOCTOR and str(patient.doctor_id) == str(current_user.id)
        is_self    = current_user.role == UserRole.PATIENT and str(patient.user_id) == str(current_user.id)
        if not (is_admin or is_doctor or is_self):
            raise HTTPException(status_code=403, detail="Not enough permissions")

    resp: dict[str, Any] = {
        "job_id": str(job.id),
        "status": job.status.value if hasattr(job.status, "value") else str(job.status),
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }
    if job.status == DietJobStatus.COMPLETE:
        resp["result"] = job.result
    if job.status == DietJobStatus.FAILED:
        resp["error"] = job.error
    return resp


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
    if str(latest_version.id) != str(payload.source_version_id):
        # Saving removes overridden warnings, so old indexes would silence different ones.
        raise HTTPException(
            status_code=409,
            detail="This plan was saved again after these warnings were loaded, so nothing was changed. "
                   "Generate a new plan to continue.",
        )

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
    # The UI pairs viruddha_warnings with these entries by position, so drop the same ones.
    structured = previous_plan.get("structured_warnings") or []
    positions = [i for i, w in enumerate(structured) if w.get("type") in VIRUDDHA_WARNING_TYPES]
    dropped = {positions[o.index] for o in payload.overrides.viruddha if o.overridden and 0 <= o.index < len(positions)}
    if dropped:
        edited_meal_plan["structured_warnings"] = [w for i, w in enumerate(structured) if i not in dropped]
    edited_meal_plan = recompute_plan(edited_meal_plan, lambda: _foods_by_name(db))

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
        nutritional_summary=edited_meal_plan.get("nutritional_summary"),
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
        "patient_code": patient.patient_code,
        "diet_plan_id": str(diet_plan.id),
        "version_number": edited_version.version_number,
        "kg_overrides": len([o for o in payload.overrides.kg if o.overridden]),
        "viruddha_overrides": len([o for o in payload.overrides.viruddha if o.overridden]),
        "overrides": _override_audit(payload, previous_kg_warnings, previous_viruddha_warnings),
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
        disclaimer=CLINICAL_DISCLAIMER,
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
    db: Session = Depends(get_db),
    diet_plan: dict = Body(...),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Generate a clinical PDF from a diet plan and upload it to Supabase Storage.
    Returns a signed URL valid for 1 hour.
    """
    # The PDF prints the patient's record, so check access before the try below
    # (its broad except would turn a 403 into a 500).
    patient_id = str(diet_plan.get("patient_id") or "")
    patient = _assert_patient_access(db, current_user, patient_id) if patient_id else None

    pdf_service = PdfService()
    try:
        # Fetch the prescribing doctor's profile for the PDF header
        doctor_profile = (
            db.query(DoctorProfile)
            .filter(DoctorProfile.user_id == current_user.id)
            .first()
        )
        doctor_info: dict = {}
        if doctor_profile:
            doctor_info = {
                "name": doctor_profile.name,
                "ug_degree": doctor_profile.ug_degree,
                "pg_degree": doctor_profile.pg_degree,
                "pg_specialisation": doctor_profile.pg_specialisation,
                "registration_number": doctor_profile.registration_number,
                "state_of_registration": doctor_profile.state_of_registration,
                "clinic_name": doctor_profile.clinic_name,
                "email": current_user.email,
            }

        prescription_id = str(uuid.uuid4())

        patient_info: dict = {}
        if patient:
            age = "—"
            if patient.dob:
                today = date.today()
                computed = (
                    today.year - patient.dob.year
                    - ((today.month, today.day) < (patient.dob.month, patient.dob.day))
                )
                age = str(computed) if computed > 0 else "—"
            elif patient.age:
                age = str(patient.age)

            # medical_conditions is ARRAY(Text); conditions is JSON — use whichever has data
            mc = [c for c in (patient.medical_conditions or []) if c]
            cj = patient.conditions if isinstance(patient.conditions, list) else []
            conditions_list = mc if mc else cj
            conditions = (
                ", ".join(condition_display_name(str(c)) for c in conditions_list) if conditions_list else "—"
            )

            patient_info = {
                "name": patient.name or "—",
                "patient_code": patient.patient_code or "—",
                "age": age,
                "gender": patient.gender or "—",
                "conditions": conditions,
                "vikriti": patient.vikriti or "—",
                "prakriti": patient.prakriti or "—",
            }

        # Versions saved before edits were recomputed still carry stale numbers.
        pdf_bytes = pdf_service.generate_diet_pdf(
            recompute_plan(diet_plan, lambda: _foods_by_name(db)),
            doctor_info=doctor_info,
            patient_info=patient_info,
            patient_id=patient_id,
            prescription_id=prescription_id,
        )

        path = f"diet-pdfs/{patient_id or 'unknown'}/{prescription_id}.pdf"
        signed_url, expires_in = pdf_service.upload_pdf(pdf_bytes, path)

        return {"pdf_url": signed_url, "url": signed_url, "expires_in": expires_in}
    except Exception as e:
        logger.exception("PDF generation failed")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.post("/utils/debug/kg-score")
def debug_kg_score(
    *,
    db: Session = Depends(get_db),
    body: dict = Body(...),
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Debug endpoint: show what conditions + pathya rules the CCE resolves for a patient.
    Body: { "patient_id": "<uuid>" }
    Returns active conditions, matched rule counts per condition, and sample pathya/apathya lists.
    """
    patient_id = body.get("patient_id")
    if not patient_id:
        raise HTTPException(status_code=400, detail="patient_id required")

    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    try:
        from app.services.recommendation.CLINICAL_CONSTRAINT_ENGINE import ClinicalConstraintEngine
        from app.services.pathya_loader import load_rules, get_pathya_names, get_apathya_names

        cce = ClinicalConstraintEngine(db_session=db)
        all_rules = load_rules()
        conditions = cce.get_patient_conditions(patient)

        condition_details = {}
        for code in conditions:
            rules = all_rules.get(code, {})
            condition_details[code] = {
                "pathya_count":  len(rules.get("pathya", [])),
                "apathya_count": len(rules.get("apathya", [])),
                "sample_pathya":  get_pathya_names(code)[:10],
                "sample_apathya": get_apathya_names(code)[:10],
            }

        medical_histories = [
            {"condition_code": getattr(h, "condition_code", None)}
            for h in (getattr(patient, "medical_histories", None) or [])
        ]

        return {
            "patient_id": str(patient_id),
            "prakriti": patient.prakriti,
            "medical_conditions": getattr(patient, "medical_conditions", None) or [],
            "medical_histories": medical_histories,
            "active_conditions": sorted(conditions),
            "total_rules_available": len(all_rules),
            "condition_details": condition_details,
        }
    except Exception as exc:
        logger.exception("debug_kg_score failed")
        raise HTTPException(status_code=500, detail=str(exc))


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

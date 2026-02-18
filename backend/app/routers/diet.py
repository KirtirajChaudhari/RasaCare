from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.api import deps
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.diet_plan import DietPlan, DietPlanVersion, DietPlanStatus
from app.schemas.ml import PrakritiPredictRequest
from app.services.prakriti_service import PrakritiPredictionService
from app.database import get_db
from app.services.diet_engine import DietGenerator
from app.services.pdf_service import PdfService
import uuid

router = APIRouter()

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
        predictor = PrakritiPredictionService()
        predicted_prakriti, _confidence = predictor.predict(
            PrakritiPredictRequest(
                age=patient.age or 0,
                gender=patient.gender or "unknown",
                digestion="unknown",
                sleep_pattern="unknown",
                appetite="unknown",
                body_frame="unknown",
                energy_level="unknown",
                skin_type="unknown",
                temperature_preference="unknown",
                bowel_pattern="unknown",
            )
        )
        patient.prakriti = predicted_prakriti
        db.add(patient)
        db.flush()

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
        return plan
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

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

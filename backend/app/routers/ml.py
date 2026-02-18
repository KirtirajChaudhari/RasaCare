from fastapi import APIRouter, Depends, HTTPException

from app.api import deps
from app.models.user import User, UserRole
from app.schemas.ml import PrakritiPredictRequest, PrakritiPredictResponse
from app.services.prakriti_service import PrakritiPredictionService

router = APIRouter()


@router.post("/prakriti-predict", response_model=PrakritiPredictResponse)
def predict_prakriti(
    payload: PrakritiPredictRequest,
    current_user: User = Depends(deps.get_current_active_user),
) -> PrakritiPredictResponse:
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only doctors can access prakriti prediction")

    service = PrakritiPredictionService()
    result = service.predict(payload)
    return PrakritiPredictResponse(
        predicted_prakriti=result["prediction"],
        confidence_score=result["confidence"],
        probabilities=result.get("probabilities", {}),
        inference_mode=result.get("mode", "ml"),
    )

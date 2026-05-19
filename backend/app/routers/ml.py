from fastapi import APIRouter, Depends, HTTPException

from app.api import deps
from app.ml.questionnaire import QUESTIONNAIRE_SPEC
from app.models.user import User, UserRole
from app.schemas.ml import (
    PrakritiPredictRequest,
    PrakritiPredictResponse,
    QuestionnairePredictRequest,
    QuestionnairePredictResponse,
    QuestionnaireQuestionSchema,
)
from app.services.prakriti_service import PrakritiPredictionService

router = APIRouter()


def _ensure_doctor_access(current_user: User) -> None:
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Only doctors can access prakriti prediction")


@router.post("/prakriti-predict", response_model=PrakritiPredictResponse)
def predict_prakriti(
    payload: PrakritiPredictRequest,
    current_user: User = Depends(deps.get_current_active_user),
) -> PrakritiPredictResponse:
    _ensure_doctor_access(current_user)

    service = PrakritiPredictionService()
    result = service.predict(payload)
    return PrakritiPredictResponse(
        predicted_prakriti=result["prediction"],
        confidence_score=result["confidence"],
        probabilities=result.get("probabilities", {}),
        inference_mode=result.get("mode", "ml"),
        secondary_prakriti=result.get("secondary_prakriti"),
        combined_prakriti=result.get("combined_prakriti"),
        is_dual_constitution=result.get("is_dual_constitution", False),
    )


@router.get("/prakriti-questionnaire", response_model=list[QuestionnaireQuestionSchema])
def get_prakriti_questionnaire(
    current_user: User = Depends(deps.get_current_active_user),
) -> list[QuestionnaireQuestionSchema]:
    _ensure_doctor_access(current_user)
    return [
        QuestionnaireQuestionSchema(
            key=question["key"],
            title=question["title"],
            options=[{"value": opt["value"], "label": opt["label"]} for opt in question["options"]],
        )
        for question in QUESTIONNAIRE_SPEC
    ]


@router.post("/prakriti-predict-questionnaire", response_model=QuestionnairePredictResponse)
def predict_prakriti_from_questionnaire(
    payload: QuestionnairePredictRequest,
    current_user: User = Depends(deps.get_current_active_user),
) -> QuestionnairePredictResponse:
    _ensure_doctor_access(current_user)

    service = PrakritiPredictionService()
    result = service.predict_from_questionnaire(payload)
    return QuestionnairePredictResponse(
        predicted_prakriti=result["prediction"],
        confidence_score=result["confidence"],
        probabilities=result.get("probabilities", {}),
        inference_mode=result.get("mode", "ml"),
        secondary_prakriti=result.get("secondary_prakriti"),
        combined_prakriti=result.get("combined_prakriti"),
        is_dual_constitution=result.get("is_dual_constitution", False),
        dosha_scores=result.get("dosha_scores", {}),
        dominant_doshas=result.get("dominant_doshas", []),
        score_profile=result.get("score_profile", ""),
        mapped_features=result.get("mapped_features", {}),
        rule_based_profile=result.get("rule_based_profile", ""),
        ensemble_warning=result.get("ensemble_warning"),
        decision_source=result.get("decision_source", "ml_ambiguous_rules"),
        rule_dominance=result.get("rule_dominance", 0.0),
        ml_raw_prediction=result.get("ml_raw_prediction"),
    )

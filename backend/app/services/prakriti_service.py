from app.ml.questionnaire import dominant_doshas, questionnaire_to_model_features, score_profile_label
from app.ml.prakriti_model import PrakritiModel
from app.schemas.ml import PrakritiPredictRequest, QuestionnairePredictRequest


class PrakritiPredictionService:
    def __init__(self) -> None:
        self.model = PrakritiModel()

    def predict(self, payload: PrakritiPredictRequest) -> dict[str, object]:
        return self.model.predict(payload.model_dump())

    def predict_from_questionnaire(self, payload: QuestionnairePredictRequest) -> dict[str, object]:
        mapped_features, scores = questionnaire_to_model_features(payload.model_dump())
        inference = self.model.predict(mapped_features)
        rule_profile = score_profile_label(scores)
        ml_prediction = str(inference["prediction"])
        ensemble_warning: str | None = None
        if ml_prediction != rule_profile:
            ensemble_warning = (
                f"Rule engine suggests {rule_profile} but ML predicts {ml_prediction}. "
                "ML prediction has been prioritized."
            )

        return {
            **inference,
            "dosha_scores": scores,
            "dominant_doshas": dominant_doshas(scores),
            "score_profile": rule_profile,
            "rule_based_profile": rule_profile,
            "mapped_features": mapped_features,
            "ensemble_warning": ensemble_warning,
        }

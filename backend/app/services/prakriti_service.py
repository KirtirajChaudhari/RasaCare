from app.ml.prakriti_model import PrakritiModel
from app.schemas.ml import PrakritiPredictRequest


class PrakritiPredictionService:
    def __init__(self) -> None:
        self.model = PrakritiModel()

    def predict(self, payload: PrakritiPredictRequest) -> dict[str, object]:
        return self.model.predict(payload.model_dump())

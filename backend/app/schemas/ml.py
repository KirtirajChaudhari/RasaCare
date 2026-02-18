from typing import Dict, Literal

from pydantic import BaseModel, Field


class PrakritiPredictRequest(BaseModel):
    age: int = Field(ge=0)
    gender: str
    digestion: str
    sleep_pattern: str
    appetite: str
    body_frame: str
    energy_level: str
    skin_type: str
    temperature_preference: str
    bowel_pattern: str
    weight_tendency: str | None = None
    hair_type: str | None = None
    climate_preference: str | None = None
    sweating: str | None = None
    activity_level: str | None = None
    emotional_tendency: str | None = None
    memory_type: str | None = None
    speech_pattern: str | None = None


class PrakritiPredictResponse(BaseModel):
    predicted_prakriti: Literal["Vata", "Pitta", "Kapha", "Vata-Pitta", "Pitta-Kapha", "Vata-Kapha"]
    confidence_score: float = Field(ge=0, le=1)
    probabilities: Dict[str, float] = Field(default_factory=dict)
    inference_mode: Literal["ml", "heuristic"] = "ml"

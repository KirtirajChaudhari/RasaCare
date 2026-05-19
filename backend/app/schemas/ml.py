from typing import Dict, List, Literal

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
    secondary_prakriti: str | None = None
    combined_prakriti: str | None = None
    is_dual_constitution: bool = False


class QuestionnairePredictRequest(BaseModel):
    q1: int = Field(ge=1, le=4)
    q2: int = Field(ge=1, le=4)
    q3: int = Field(ge=1, le=4)
    q4: int = Field(ge=1, le=4)
    q5: int = Field(ge=1, le=4)
    q6: int = Field(ge=1, le=4)
    q7: int = Field(ge=1, le=4)
    q8: int = Field(ge=1, le=4)
    q9: int = Field(ge=1, le=4)
    q10: int = Field(ge=1, le=4)
    q11: int = Field(ge=1, le=4)
    q12: int = Field(ge=1, le=4)
    q13: int = Field(ge=1, le=4)
    q14: int = Field(ge=1, le=4)
    q15: int = Field(ge=1, le=4)
    q16: int = Field(ge=1, le=4)
    q17: int = Field(ge=1, le=4)
    q18: int = Field(ge=1, le=4)
    q19: int = Field(ge=1, le=4)
    q20: int = Field(ge=1, le=4)


class QuestionnaireOptionSchema(BaseModel):
    value: int
    label: str


class QuestionnaireQuestionSchema(BaseModel):
    key: str
    title: str
    options: List[QuestionnaireOptionSchema]


class QuestionnairePredictResponse(PrakritiPredictResponse):
    dosha_scores: Dict[Literal["Vata", "Pitta", "Kapha"], int] = Field(default_factory=dict)
    dominant_doshas: List[Literal["Vata", "Pitta", "Kapha"]] = Field(default_factory=list)
    score_profile: str
    mapped_features: Dict[str, str | None] = Field(default_factory=dict)
    rule_based_profile: str
    ensemble_warning: str | None = None
    # Reconciliation metadata — tells the UI which engine made the final call.
    decision_source: Literal["rule_engine_dominant", "ml_ambiguous_rules", "ml_only"] = "ml_ambiguous_rules"
    rule_dominance: float = Field(default=0.0, ge=0.0, le=1.0)
    ml_raw_prediction: str | None = None

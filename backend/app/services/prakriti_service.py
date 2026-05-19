import logging
from typing import Literal

from app.ml.questionnaire import dominant_doshas, questionnaire_to_model_features, score_profile_label
from app.ml.prakriti_model import PrakritiModel
from app.schemas.ml import PrakritiPredictRequest, QuestionnairePredictRequest

LOGGER = logging.getLogger(__name__)

# Rule-engine dominance threshold.  When one dosha captures >= 55% of rule-score
# votes the rule engine is considered "clearly dominant" and overrides ML.
# Below this threshold the rules are genuinely ambiguous and ML arbitrates.
RULE_DOMINANCE_THRESHOLD = 0.55


def _reconcile(
    rule_scores: dict[str, int],
    ml_inference: dict,
    rule_profile: str,
) -> tuple[str, float, Literal["rule_engine_dominant", "ml_ambiguous_rules", "ml_only"], str | None]:
    """
    Return (final_prediction, final_confidence, decision_source, ensemble_warning).

    Policy:
      - rule_dominance >= RULE_DOMINANCE_THRESHOLD → rule engine wins
      - rule_dominance <  RULE_DOMINANCE_THRESHOLD → ML wins (rules are ambiguous)
      - total == 0                                 → ML only (no rule data)
    """
    total = sum(rule_scores.values())
    ml_prediction = str(ml_inference["prediction"])
    ml_confidence = float(ml_inference.get("confidence", 0.0))

    if total == 0:
        LOGGER.warning("[PrakritiService] No rule scores available — using ML only")
        return ml_prediction, ml_confidence, "ml_only", None

    rule_top = max(rule_scores, key=rule_scores.get)
    rule_dominance = rule_scores[rule_top] / total

    LOGGER.info(
        "[PrakritiService] Rule scores — Vata:%d Pitta:%d Kapha:%d  dominance=%.2f  rule_top=%s",
        rule_scores.get("Vata", 0), rule_scores.get("Pitta", 0), rule_scores.get("Kapha", 0),
        rule_dominance, rule_top,
    )
    LOGGER.info(
        "[PrakritiService] ML prediction=%s  confidence=%.3f  probabilities=%s",
        ml_prediction, ml_confidence, ml_inference.get("probabilities", {}),
    )

    if rule_dominance >= RULE_DOMINANCE_THRESHOLD:
        if ml_prediction != rule_top:
            LOGGER.warning(
                "[PrakritiService] OVERRIDE: ML predicted %s (%.2f) "
                "but rule engine clearly indicates %s (dominance %.2f). "
                "Trusting rule engine. Possible ML training bug — investigate.",
                ml_prediction, ml_confidence, rule_top, rule_dominance,
            )
            warning = (
                f"ML model predicted {ml_prediction} ({ml_confidence * 100:.0f}%) "
                f"but rule engine indicates {rule_top} with {rule_dominance * 100:.0f}% "
                f"dominance — clinical rules prioritized. Flag for review."
            )
        else:
            LOGGER.info("[PrakritiService] Rule engine and ML agree: %s", rule_top)
            warning = None
        return rule_top, rule_dominance, "rule_engine_dominant", warning

    # Ambiguous rules — defer to ML
    if ml_prediction != rule_profile:
        warning = (
            f"Rule scores are mixed ({rule_dominance * 100:.0f}% dominance for {rule_top}) — "
            f"ML model resolves to {ml_prediction} ({ml_confidence * 100:.0f}%)."
        )
    else:
        warning = None
    LOGGER.info(
        "[PrakritiService] Rules ambiguous (dominance %.2f) — using ML: %s",
        rule_dominance, ml_prediction,
    )
    return ml_prediction, ml_confidence, "ml_ambiguous_rules", warning


class PrakritiPredictionService:
    def __init__(self) -> None:
        self.model = PrakritiModel()

    def predict(self, payload: PrakritiPredictRequest) -> dict[str, object]:
        return self.model.predict(payload.model_dump())

    def predict_from_questionnaire(self, payload: QuestionnairePredictRequest) -> dict[str, object]:
        mapped_features, scores = questionnaire_to_model_features(payload.model_dump())
        ml_inference = self.model.predict(mapped_features)
        rule_profile = score_profile_label(scores)
        ml_prediction = str(ml_inference["prediction"])

        final_prediction, final_confidence, decision_source, ensemble_warning = _reconcile(
            scores, ml_inference, rule_profile
        )

        # Rebuild constitution fields from the reconciled prediction.
        # If the rule engine overrides ML, secondary/dual fields come from ML probs
        # only when the final prediction still matches what ML found; otherwise clear them.
        if final_prediction == ml_prediction:
            secondary = ml_inference.get("secondary_prakriti")
            is_dual = ml_inference.get("is_dual_constitution", False)
            combined = ml_inference.get("combined_prakriti") or final_prediction
        else:
            # Rule engine chose a different dosha — drop ML's dual-constitution claim
            secondary = None
            is_dual = False
            combined = final_prediction

        return {
            **ml_inference,
            "prediction": final_prediction,
            "confidence": final_confidence,
            "secondary_prakriti": secondary,
            "is_dual_constitution": is_dual,
            "combined_prakriti": combined,
            "dosha_scores": scores,
            "dominant_doshas": dominant_doshas(scores),
            "score_profile": rule_profile,
            "rule_based_profile": rule_profile,
            "mapped_features": mapped_features,
            "ensemble_warning": ensemble_warning,
            "decision_source": decision_source,
            "rule_dominance": sum(scores.values()) and max(scores.values()) / sum(scores.values()) or 0.0,
            "ml_raw_prediction": ml_prediction,
        }

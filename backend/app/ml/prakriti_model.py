from collections import Counter
from typing import Dict, Tuple


class StubPrakritiClassifier:
    """Rule-based fallback used when the ML artifact is unavailable."""

    def predict(self, features: Dict[str, str | int]) -> Tuple[str, float, Dict[str, float]]:
        score = Counter({"Vata": 0, "Pitta": 0, "Kapha": 0})

        age = int(features.get("age", 0) or 0)
        if age >= 55:
            score["Vata"] += 1
        elif age <= 25:
            score["Kapha"] += 1
        else:
            score["Pitta"] += 1

        digestion = str(features.get("digestion", "")).lower()
        appetite = str(features.get("appetite", "")).lower()
        sleep_pattern = str(features.get("sleep_pattern", "")).lower()
        energy_level = str(features.get("energy_level", "")).lower()
        skin_type = str(features.get("skin_type", "")).lower()
        body_frame = str(features.get("body_frame", "")).lower()
        temperature_preference = str(features.get("temperature_preference", "")).lower()
        bowel_pattern = str(features.get("bowel_pattern", "")).lower()

        if "irregular" in digestion or "variable" in appetite or "light" in sleep_pattern:
            score["Vata"] += 2
        if "sharp" in digestion or "strong" in appetite or "warm" in temperature_preference:
            score["Pitta"] += 2
        if "slow" in digestion or "low" in appetite or "cold" in temperature_preference:
            score["Kapha"] += 2

        if "dry" in skin_type or "thin" in body_frame:
            score["Vata"] += 1
        if "oily" in skin_type or "medium" in body_frame:
            score["Pitta"] += 1
        if "moist" in skin_type or "broad" in body_frame:
            score["Kapha"] += 1

        if "high" in energy_level:
            score["Pitta"] += 1
        if "steady" in energy_level:
            score["Kapha"] += 1
        if "variable" in energy_level:
            score["Vata"] += 1

        if "constipation" in bowel_pattern:
            score["Vata"] += 1
        if "loose" in bowel_pattern:
            score["Pitta"] += 1
        if "slow" in bowel_pattern:
            score["Kapha"] += 1

        top = score.most_common(2)
        top_label, top_score = top[0]
        second_label, second_score = top[1]

        total = max(sum(score.values()), 1)
        confidence = round(top_score / total, 2)

        probabilities = {dosha: value / total for dosha, value in score.items()}

        if top_score - second_score <= 1:
            pair = "-".join(sorted([top_label, second_label]))
            probabilities[pair] = max(confidence, 0.55)
            return pair, max(confidence, 0.55), probabilities

        return top_label, max(confidence, 0.6), probabilities


class PrakritiModel:
    """Facade that prefers the trained model but gracefully falls back."""

    def __init__(self) -> None:
        self._stub = StubPrakritiClassifier()

    def predict(self, payload: Dict[str, str | int]) -> Dict[str, object]:
        try:
            from app.ml import inference

            result = inference.predict_prakriti(payload)
            result["mode"] = "ml"
            return result
        except (FileNotFoundError, ImportError, ModuleNotFoundError, ValueError):
            label, confidence, probabilities = self._stub.predict(payload)
            return {
                "prediction": label,
                "confidence": confidence,
                "probabilities": probabilities,
                "mode": "heuristic",
                "secondary_prakriti": None,
                "combined_prakriti": label,
                "is_dual_constitution": False,
            }

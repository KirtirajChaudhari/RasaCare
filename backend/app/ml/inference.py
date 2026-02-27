"""Runtime helpers for Prakriti inference."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

from app.ml.preprocessing import ALL_FEATURES, engineer_features_single

LOGGER = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BASE_DIR / "models" / "prakriti_xgb.pkl"

_MODEL_CACHE: Optional[object] = None

# Probability thresholds for dual/tri dosha detection.
# If primary probability < DUAL_THRESHOLD, the second-strongest class is
# declared a co-dominant dosha (returned as secondary_prakriti).
DUAL_THRESHOLD = 0.30


def _ensure_model():
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Prakriti model not found at {MODEL_PATH}. "
                "Run `python -m app.ml.train` to generate it."
            )
        LOGGER.info("Loading Prakriti model from %s", MODEL_PATH)
        _MODEL_CACHE = joblib.load(MODEL_PATH)
    return _MODEL_CACHE


def _coerce_features(features: Dict[str, object]) -> pd.DataFrame:
    # Compute engineered numeric features from the raw answers first
    engineered = engineer_features_single(features)
    features = {**features, **engineered}

    normalized: Dict[str, object] = {}
    for column in ALL_FEATURES:
        value = features.get(column)
        normalized[column] = value if value not in ("", None) else None
    return pd.DataFrame([normalized])


def _detect_constitution(
    classes: List[str],
    probabilities: List[float],
) -> tuple[str, str | None, float]:
    """
    Detect primary (and optional secondary) dosha from calibrated probabilities.

    Logic:
      - Primary  = highest probability class (always returned)
      - Secondary = second-highest class IF its probability >= DUAL_THRESHOLD
                    AND it is within 20 percentage points of the primary

    Returns:
      (primary, secondary | None, confidence)
    """
    sorted_pairs = sorted(zip(classes, probabilities), key=lambda x: x[1], reverse=True)
    primary, primary_prob = sorted_pairs[0]
    secondary: str | None = None

    if len(sorted_pairs) >= 2:
        second, second_prob = sorted_pairs[1]
        gap = primary_prob - second_prob
        if second_prob >= DUAL_THRESHOLD and gap <= 0.20:
            secondary = second

    return primary, secondary, float(primary_prob)


def predict_prakriti(features: Dict[str, object]) -> Dict[str, object]:
    """
    Predict Prakriti (Ayurvedic constitution) from questionnaire features.

    Returns:
      {
        "prediction":          str,           # dominant dosha (e.g. "Vata")
        "secondary_prakriti":  str | None,    # co-dominant dosha if probabilities close
        "combined_prakriti":   str,           # e.g. "Vata-Pitta" or "Vata"
        "confidence":          float,         # probability of primary prediction
        "probabilities":       dict[str, float],
        "is_dual_constitution": bool,
      }
    """
    artifact = _ensure_model()
    if isinstance(artifact, dict) and "model" in artifact:
        model = artifact["model"]
        label_encoder = artifact.get("label_encoder")
    else:
        model = artifact
        label_encoder = None

    frame = _coerce_features(features)
    raw_probs: np.ndarray = model.predict_proba(frame)[0]
    classes = list(label_encoder.classes_) if label_encoder is not None else list(model.classes_)

    primary, secondary, confidence = _detect_constitution(classes, raw_probs.tolist())

    combined = f"{primary}-{secondary}" if secondary else primary
    probability_map = {str(label): float(prob) for label, prob in zip(classes, raw_probs)}

    return {
        "prediction": primary,
        "secondary_prakriti": secondary,
        "combined_prakriti": combined,
        "confidence": confidence,
        "probabilities": probability_map,
        "is_dual_constitution": secondary is not None,
    }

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
# V1 is a full sklearn Pipeline (preprocessor + classifier) and handles raw string
# features correctly.  V2 is a bare XGBClassifier saved without its preprocessor
# and cannot accept object-dtype columns — it is kept as a secondary fallback only.
MODEL_PATH = BASE_DIR / "models" / "prakriti_xgb.pkl"
_MODEL_PATH_V2 = BASE_DIR / "models" / "prakriti_xgb_v2.pkl"

_MODEL_CACHE: Optional[object] = None
_MODEL_IS_STUB: bool = False

# Probability thresholds for dual/tri dosha detection.
# If primary probability < DUAL_THRESHOLD, the second-strongest class is
# declared a co-dominant dosha (returned as secondary_prakriti).
DUAL_THRESHOLD = 0.30

_HEURISTIC_WARNING = (
    "prakriti_xgb_v2.pkl not found. Prakriti assessments are heuristic-only. "
    "Surface this warning to the clinician before acting on results."
)


def _ensure_model():
    global _MODEL_CACHE, _MODEL_IS_STUB
    if _MODEL_CACHE is None:
        if MODEL_PATH.exists():
            LOGGER.info("Loading Prakriti V1 pipeline model from %s", MODEL_PATH)
            _MODEL_CACHE = joblib.load(MODEL_PATH)
            _MODEL_IS_STUB = False
        elif _MODEL_PATH_V2.exists():
            LOGGER.warning(
                "prakriti_xgb.pkl not found at %s. V2 model lacks preprocessing pipeline "
                "and may not produce accurate results. Prakriti assessments may be unreliable.",
                MODEL_PATH,
            )
            _MODEL_CACHE = joblib.load(_MODEL_PATH_V2)
            _MODEL_IS_STUB = True
        else:
            LOGGER.warning(_HEURISTIC_WARNING)
            _MODEL_CACHE = {"_stub": True}
            _MODEL_IS_STUB = True
    return _MODEL_CACHE


def _coerce_features(features: Dict[str, object], is_pipeline: bool = False) -> pd.DataFrame:
    engineered = engineer_features_single(features)
    features = {**features, **engineered}

    if is_pipeline:
        # V1 Pipeline model handles OHE internally — pass all features as-is.
        normalized: Dict[str, object] = {}
        for column in ALL_FEATURES:
            value = features.get(column)
            normalized[column] = value if value not in ("", None) else None
        return pd.DataFrame([normalized])

    # V2 bare classifier — numeric columns only (engineered features).
    numeric: Dict[str, object] = {}
    from app.ml.preprocessing import ENGINEERED_FEATURES
    for column in ENGINEERED_FEATURES:
        numeric[column] = features.get(column, 0)
    return pd.DataFrame([numeric])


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
        "prediction":           str,
        "secondary_prakriti":   str | None,
        "combined_prakriti":    str,
        "confidence":           float,
        "probabilities":        dict[str, float],
        "is_dual_constitution": bool,
        "mode":                 "model" | "heuristic",
        "warning":              str | None,   # set when mode == "heuristic"
      }
    """
    artifact = _ensure_model()

    # Stub/fallback path — model file was missing at startup
    if isinstance(artifact, dict) and artifact.get("_stub"):
        return {
            "prediction": "Vata",
            "secondary_prakriti": None,
            "combined_prakriti": "Vata",
            "confidence": 0.0,
            "probabilities": {"Vata": 0.34, "Pitta": 0.33, "Kapha": 0.33},
            "is_dual_constitution": False,
            "mode": "heuristic",
            "warning": "Model unavailable — heuristic only. Do not use for clinical decisions.",
        }

    if isinstance(artifact, dict) and "model" in artifact:
        model = artifact["model"]
        label_encoder = artifact.get("label_encoder")
    else:
        model = artifact
        label_encoder = None

    # V1 model is a full sklearn Pipeline; V2 is a bare XGBClassifier.
    from sklearn.pipeline import Pipeline as _Pipeline
    is_pipeline = isinstance(model, _Pipeline)
    frame = _coerce_features(features, is_pipeline=is_pipeline)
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
        "mode": "heuristic" if _MODEL_IS_STUB else "model",
        "warning": _HEURISTIC_WARNING if _MODEL_IS_STUB else None,
    }

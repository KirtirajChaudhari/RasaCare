"""Runtime helpers for Prakriti inference."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd

from app.ml.preprocessing import ALL_FEATURES

LOGGER = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = BASE_DIR / "models" / "prakriti_xgb.pkl"

_MODEL_CACHE: Optional[object] = None


def _ensure_model():
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Prakriti model not found at {MODEL_PATH}. Run `python -m app.ml.train` to generate it."
            )
        LOGGER.info("Loading Prakriti model from %s", MODEL_PATH)
        _MODEL_CACHE = joblib.load(MODEL_PATH)
    return _MODEL_CACHE


def _coerce_features(features: Dict[str, object]) -> pd.DataFrame:
    normalized: Dict[str, object] = {}
    for column in ALL_FEATURES:
        value = features.get(column)
        normalized[column] = value if value not in ("", None) else None
    return pd.DataFrame([normalized])


def predict_prakriti(features: Dict[str, object]) -> Dict[str, object]:
    model = _ensure_model()
    frame = _coerce_features(features)
    probabilities = model.predict_proba(frame)[0]
    classes = model.classes_

    best_idx = int(np.argmax(probabilities))
    prediction = classes[best_idx]
    confidence = float(probabilities[best_idx])

    probability_map = {label: float(prob) for label, prob in zip(classes, probabilities)}
    return {
        "prediction": prediction,
        "confidence": confidence,
        "probabilities": probability_map,
    }

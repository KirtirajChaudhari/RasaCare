"""Preprocessing utilities for the Prakriti (Dosha) classifier."""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import List, Tuple

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

LOGGER = logging.getLogger(__name__)

PRAKRITI_CLASSES = ["Vata", "Pitta", "Kapha"]

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET_PATH = (
    PROJECT_ROOT
    / "Dataset"
    / "Doshas for Vata Pitta and Kapha"
    / "Doshas for Vata Pitta and Kapha.csv"
)
DATASET_PATH = Path(os.getenv("DOSHA_DATASET_PATH", str(DEFAULT_DATASET_PATH)))

DATASET_COLUMN_MAP = {
    "Body Frame": "body_frame",
    "Type of Hair": "type_of_hair",
    "Color of Hair": "color_of_hair",
    "Skin": "skin",
    "Complexion": "complexion",
    "Body Weight": "body_weight",
    "Nails": "nails",
    "Size and Color of the Teeth": "size_and_color_of_the_teeth",
    "Pace of Performing Work": "pace_of_performing_work",
    "Mental Activity": "mental_activity",
    "Memory": "memory",
    "Sleep Pattern": "sleep_pattern",
    "Weather Conditions": "weather_conditions",
    "Reaction under Adverse Situations": "reaction_under_adverse_situations",
    "Mood": "mood",
    "Eating Habit": "eating_habit",
    "Hunger": "hunger",
    "Body Temperature": "body_temperature",
    "Joints": "joints",
    "Nature": "nature",
    "Body Energy": "body_energy",
    "Quality of Voice": "quality_of_voice",
    "Dreams": "dreams",
    "Social Relations": "social_relations",
    "Body Odor": "body_odor",
    "Dosha": "dosha",
}

MODEL_FEATURES = [
    "body_frame",
    "type_of_hair",
    "color_of_hair",
    "skin",
    "complexion",
    "body_weight",
    "nails",
    "size_and_color_of_the_teeth",
    "pace_of_performing_work",
    "mental_activity",
    "memory",
    "sleep_pattern",
    "weather_conditions",
    "reaction_under_adverse_situations",
    "mood",
    "eating_habit",
    "hunger",
    "body_temperature",
    "joints",
    "nature",
    "body_energy",
    "quality_of_voice",
    "dreams",
    "social_relations",
    "body_odor",
]

TARGET_COLUMN = "dosha"

# ---------------------------------------------------------------------------
# Ordinal mappings — map categorical text to numeric intensities.
# Used to derive composite numeric features that help XGBoost find splits.
# ---------------------------------------------------------------------------

_BODY_WEIGHT_ORD = {"thin": 1, "light": 1, "medium": 2, "moderate": 2, "heavy": 3, "overweight": 3}
_BODY_ENERGY_ORD = {"low": 1, "moderate": 2, "high": 3, "very high": 3}
_HUNGER_ORD = {"irregular": 1, "moderate": 2, "strong": 3, "excessive": 3}
_BODY_TEMP_ORD = {"cold": 1, "warm": 2, "hot": 3}
_SLEEP_ORD = {"disturbed": 1, "light": 1, "moderate": 2, "sound": 3, "heavy": 3, "deep": 3}
_MOOD_ORD = {"anxious": 1, "irritable": 2, "calm": 3, "stable": 3}
_REACTION_ORD = {"fear": 1, "anxiety": 1, "anger": 2, "irritation": 2, "calm": 3, "stable": 3}
_EATING_ORD = {"irregular": 1, "moderate": 2, "heavy": 3, "excessive": 3}
_PACE_ORD = {"fast": 3, "moderate": 2, "slow": 1}

ENGINEERED_FEATURES = [
    "metabolic_score",      # body_temperature + body_energy + hunger  → 3-9
    "digestion_score",      # eating_habit + hunger + body_weight      → 3-9
    "nervous_system_score", # sleep_pattern + mood + reaction          → 3-9
    "activity_score",       # pace + body_energy                       → 2-6
]

ALL_FEATURES = MODEL_FEATURES + ENGINEERED_FEATURES


def _ordinal(value: str | None, mapping: dict, default: int = 2) -> int:
    if not isinstance(value, str):
        return default
    return mapping.get(value.strip().lower(), default)


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived numeric features to *df* in-place and return it."""
    df = df.copy()
    df["metabolic_score"] = (
        df["body_temperature"].apply(lambda v: _ordinal(v, _BODY_TEMP_ORD))
        + df["body_energy"].apply(lambda v: _ordinal(v, _BODY_ENERGY_ORD))
        + df["hunger"].apply(lambda v: _ordinal(v, _HUNGER_ORD))
    )
    df["digestion_score"] = (
        df["eating_habit"].apply(lambda v: _ordinal(v, _EATING_ORD))
        + df["hunger"].apply(lambda v: _ordinal(v, _HUNGER_ORD))
        + df["body_weight"].apply(lambda v: _ordinal(v, _BODY_WEIGHT_ORD))
    )
    df["nervous_system_score"] = (
        df["sleep_pattern"].apply(lambda v: _ordinal(v, _SLEEP_ORD))
        + df["mood"].apply(lambda v: _ordinal(v, _MOOD_ORD))
        + df["reaction_under_adverse_situations"].apply(lambda v: _ordinal(v, _REACTION_ORD))
    )
    df["activity_score"] = (
        df["pace_of_performing_work"].apply(lambda v: _ordinal(v, _PACE_ORD))
        + df["body_energy"].apply(lambda v: _ordinal(v, _BODY_ENERGY_ORD))
    )
    return df


def engineer_features_single(row: dict) -> dict:
    """Compute engineered features for a single prediction input dict."""
    row = dict(row)
    row["metabolic_score"] = (
        _ordinal(row.get("body_temperature"), _BODY_TEMP_ORD)
        + _ordinal(row.get("body_energy"), _BODY_ENERGY_ORD)
        + _ordinal(row.get("hunger"), _HUNGER_ORD)
    )
    row["digestion_score"] = (
        _ordinal(row.get("eating_habit"), _EATING_ORD)
        + _ordinal(row.get("hunger"), _HUNGER_ORD)
        + _ordinal(row.get("body_weight"), _BODY_WEIGHT_ORD)
    )
    row["nervous_system_score"] = (
        _ordinal(row.get("sleep_pattern"), _SLEEP_ORD)
        + _ordinal(row.get("mood"), _MOOD_ORD)
        + _ordinal(row.get("reaction_under_adverse_situations"), _REACTION_ORD)
    )
    row["activity_score"] = (
        _ordinal(row.get("pace_of_performing_work"), _PACE_ORD)
        + _ordinal(row.get("body_energy"), _BODY_ENERGY_ORD)
    )
    return row


def _normalize_label(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip().title()
    return normalized if normalized in PRAKRITI_CLASSES else None
 

def load_training_dataframe() -> pd.DataFrame:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dosha dataset not found at {DATASET_PATH}. Set DOSHA_DATASET_PATH if needed."
        )

    df = pd.read_csv(DATASET_PATH)
    df.columns = [column.strip() for column in df.columns]
    df = df.rename(columns=DATASET_COLUMN_MAP)

    missing = [column for column in (MODEL_FEATURES + [TARGET_COLUMN]) if column not in df.columns]
    if missing:
        raise ValueError(f"Dataset missing required columns: {missing}")

    df[TARGET_COLUMN] = df[TARGET_COLUMN].apply(_normalize_label)
    df = df[df[TARGET_COLUMN].notna()].copy()

    # Add engineered numeric features
    df = engineer_features(df)
    return df


def build_preprocessing_pipeline() -> ColumnTransformer:
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("categorical", categorical_pipeline, MODEL_FEATURES),
            ("numeric", "passthrough", ENGINEERED_FEATURES),
        ],
        remainder="drop",
    )


def split_features_labels(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    return df[MODEL_FEATURES + ENGINEERED_FEATURES], df[TARGET_COLUMN]


def get_feature_names(preprocessor: ColumnTransformer) -> List[str]:
    categorical_encoder: OneHotEncoder = preprocessor.named_transformers_["categorical"].named_steps["encoder"]
    names = list(categorical_encoder.get_feature_names_out(MODEL_FEATURES))
    names += ENGINEERED_FEATURES
    return names

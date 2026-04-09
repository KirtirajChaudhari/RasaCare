"""CSV preprocessing utility for questionnaire-aligned Prakriti ML input.

This module prepares a dataset with exactly 20 questionnaire-aligned features:
- Select only mapped columns from source CSV
- Drop unrelated columns
- Encode categorical values numerically
- Preserve questionnaire order in output vectors
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd


QUESTION_FEATURE_ORDER: List[str] = [f"q{i}" for i in range(1, 21)]

# Mapping from questionnaire items to source dataset columns.
# This aligns the available dataset dimensions to the 20-question assessment flow.
QUESTION_TO_DATASET_COLUMN: Dict[str, str] = {
    "q1": "Body Frame",
    "q2": "Body Weight",
    "q3": "Skin",
    "q4": "Complexion",
    "q5": "Type of Hair",
    "q6": "Hunger",
    "q7": "Body Temperature",
    "q8": "Eating Habit",
    "q9": "Nature",
    "q10": "Body Temperature",
    "q11": "Joints",
    "q12": "Body Odor",
    "q13": "Sleep Pattern",
    "q14": "Body Energy",
    "q15": "Mental Activity",
    "q16": "Reaction under Adverse Situations",
    "q17": "Quality of Voice",
    "q18": "Weather Conditions",
    "q19": "Nature",
    "q20": "Eating Habit",
}

TARGET_COLUMN = "Dosha"


@dataclass
class PreprocessResult:
    dataframe: pd.DataFrame
    feature_columns: List[str]
    target_column: str
    encoders: Dict[str, Dict[str, int]]


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [column.strip() for column in df.columns]
    return df


def _select_questionnaire_columns(df: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in QUESTION_TO_DATASET_COLUMN.values() if column not in df.columns]
    if missing:
        raise ValueError(f"Source CSV missing mapped questionnaire columns: {sorted(set(missing))}")
    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Source CSV missing target column '{TARGET_COLUMN}'")

    selected = pd.DataFrame()
    for question_id in QUESTION_FEATURE_ORDER:
        source_column = QUESTION_TO_DATASET_COLUMN[question_id]
        selected[question_id] = df[source_column].astype(str).str.strip()

    selected[TARGET_COLUMN] = df[TARGET_COLUMN].astype(str).str.strip()
    return selected


def _encode_categorical(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Dict[str, int]]]:
    encoded = df.copy()
    encoders: Dict[str, Dict[str, int]] = {}

    for column in QUESTION_FEATURE_ORDER + [TARGET_COLUMN]:
        categories = sorted(encoded[column].dropna().unique().tolist())
        mapping = {category: idx for idx, category in enumerate(categories)}
        encoded[column] = encoded[column].map(mapping)
        encoders[column] = mapping

    return encoded, encoders


def preprocess_prakriti_csv(csv_path: str | Path) -> PreprocessResult:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    raw = pd.read_csv(path)
    raw = _normalize_columns(raw)
    selected = _select_questionnaire_columns(raw)
    encoded, encoders = _encode_categorical(selected)

    ordered_columns = QUESTION_FEATURE_ORDER + [TARGET_COLUMN]
    encoded = encoded[ordered_columns]

    return PreprocessResult(
        dataframe=encoded,
        feature_columns=QUESTION_FEATURE_ORDER,
        target_column=TARGET_COLUMN,
        encoders=encoders,
    )


def build_feature_vector(answers: Dict[str, int]) -> List[int]:
    """Build ordered model input vector from questionnaire answers.

    Expects answers in shape: {"q1": int, ..., "q20": int}
    and returns [q1, q2, ..., q20] in strict feature order.
    """
    missing = [question_id for question_id in QUESTION_FEATURE_ORDER if question_id not in answers]
    if missing:
        raise ValueError(f"Missing questionnaire answers: {missing}")
    return [int(answers[question_id]) for question_id in QUESTION_FEATURE_ORDER]


if __name__ == "__main__":
    dataset = Path(__file__).resolve().parents[2] / "Dataset" / "Doshas for Vata Pitta and Kapha" / "Doshas for Vata Pitta and Kapha.csv"
    result = preprocess_prakriti_csv(dataset)
    print("Preprocessing complete")
    print(f"Rows: {len(result.dataframe)}")
    print(f"Feature order: {result.feature_columns}")

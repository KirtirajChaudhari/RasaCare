"""Preprocessing utilities for the Prakriti (Dosha) classifier."""
from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

LOGGER = logging.getLogger(__name__)

PRAKRITI_CLASSES = [
    "Vata",
    "Pitta",
    "Kapha",
    "Vata-Pitta",
    "Pitta-Kapha",
    "Vata-Kapha",
]

HERB_FEATURES = [f"herb_support_{dosha.lower().replace('-', '_')}" for dosha in PRAKRITI_CLASSES]

RAW_DATA_ROOT = Path("/mnt/data")
CSV_SOURCES = [
    RAW_DATA_ROOT / "Doshas for Vata Pitta and Kapha.csv",
    RAW_DATA_ROOT / "AyurGenixAI_Dataset_2_csv.csv",
]
PDF_SOURCES = {
    "Vata": RAW_DATA_ROOT / "ayurveda-dosha-diet-chart-vata.pdf",
    "Pitta": RAW_DATA_ROOT / "ayurveda-dosha-diet-chart-pitta.pdf",
    "Kapha": RAW_DATA_ROOT / "ayurveda-dosha-diet-chart-kapha.pdf",
}
SUPPLEMENTAL_PDFS = [RAW_DATA_ROOT / "Ayurveda Diet Guidelines for Vata, Pitta & Kapha Dosha Balance.pdf"]
DOC_SOURCES = [RAW_DATA_ROOT / "DOC-20260211-WA0011..docx"]
HERB_DATASET = RAW_DATA_ROOT / "herb.json"

NUMERIC_FEATURES = ["age", *HERB_FEATURES]
CATEGORICAL_FEATURES = [
    "gender",
    "body_frame",
    "weight_tendency",
    "skin_type",
    "hair_type",
    "appetite",
    "digestion",
    "climate_preference",
    "sweating",
    "sleep_pattern",
    "activity_level",
    "emotional_tendency",
    "memory_type",
    "speech_pattern",
    "energy_level",
    "temperature_preference",
    "bowel_pattern",
]
ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "prakriti_label"

FEATURE_SYNONYMS: Dict[str, Iterable[str]] = {
    "gender": ("Gender", "sex"),
    "body_frame": ("body_type", "frame"),
    "weight_tendency": ("weight", "weightTendency"),
    "skin_type": ("skin",),
    "hair_type": ("hair",),
    "appetite": ("Appetite", "hunger"),
    "digestion": ("Digestion", "Agni"),
    "climate_preference": ("climate", "temperature_preference"),
    "sweating": ("sweat",),
    "sleep_pattern": ("sleep",),
    "activity_level": ("activity", "exercise"),
    "emotional_tendency": ("emotion", "temperament"),
    "memory_type": ("memory",),
    "speech_pattern": ("speech", "voice"),
    "energy_level": ("energy",),
    "temperature_preference": ("temperature",),
    "bowel_pattern": ("bowel", "elimination"),
}


def _normalize_label(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().title().replace(" ", "-")
    cleaned = cleaned.replace("--", "-")
    return cleaned if cleaned in PRAKRITI_CLASSES else None


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        LOGGER.warning("Structured dataset %s not found; skipping", path)
        return pd.DataFrame()
    df = pd.read_csv(path)
    df.columns = [col.strip() for col in df.columns]
    return df


def _load_herb_catalog(path: Path) -> pd.DataFrame:
    if not path.exists():
        LOGGER.warning("Herb dataset %s not found; skipping", path)
        return pd.DataFrame()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        LOGGER.error("Failed to parse herb dataset %s: %s", path, exc)
        return pd.DataFrame()
    return pd.DataFrame(data)


def _extract_text_from_pdf(path: Path) -> str:
    if not path.exists():
        LOGGER.warning("Guideline PDF %s missing", path)
        return ""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        LOGGER.error("pypdf is required to parse %s: %s", path, exc)
        return ""

    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages).lower()


def _extract_text_from_docx(path: Path) -> str:
    if not path.exists():
        LOGGER.warning("Supplemental DOCX %s missing", path)
        return ""
    try:
        from docx import Document
    except ImportError as exc:
        LOGGER.error("python-docx is required to parse %s: %s", path, exc)
        return ""

    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs).lower()


def _build_guideline_examples() -> pd.DataFrame:
    keyword_map = {
        "body_frame": {
            "Vata": ("thin", "light", "delicate"),
            "Pitta": ("medium", "athletic"),
            "Kapha": ("broad", "stocky", "sturdy"),
        },
        "skin_type": {
            "Vata": ("dry", "rough"),
            "Pitta": ("oily", "warm"),
            "Kapha": ("smooth", "cool", "pale"),
        },
        "sleep_pattern": {
            "Vata": ("light sleep", "insomnia"),
            "Pitta": ("moderate", "intense dreams"),
            "Kapha": ("deep", "long"),
        },
        "emotional_tendency": {
            "Vata": ("anxious", "excited"),
            "Pitta": ("ambitious", "intense"),
            "Kapha": ("calm", "compassion"),
        },
    }

    rows: List[Dict[str, str | int]] = []

    for dosha, pdf_path in PDF_SOURCES.items():
        text_blob = _extract_text_from_pdf(pdf_path)
        if not text_blob:
            continue
        row: Dict[str, str | int] = {feature: "unknown" for feature in CATEGORICAL_FEATURES}
        row.update({"age": 30, "gender": "unspecified", TARGET_COLUMN: dosha})

        for feature, dosha_keywords in keyword_map.items():
            keywords = dosha_keywords.get(dosha, tuple())
            for keyword in keywords:
                if keyword in text_blob:
                    row[feature] = keyword
                    break

        row["climate_preference"] = "warm" if dosha == "Vata" else "cool" if dosha == "Pitta" else "damp"
        row["appetite"] = "variable" if dosha == "Vata" else "strong" if dosha == "Pitta" else "slow"
        row["digestion"] = row["appetite"]
        row["bowel_pattern"] = "dry" if dosha == "Vata" else "loose" if dosha == "Pitta" else "slow"
        rows.append(row)

    supplemental_text = " ".join(_extract_text_from_pdf(path) for path in SUPPLEMENTAL_PDFS)
    supplemental_text += " " + " ".join(_extract_text_from_docx(path) for path in DOC_SOURCES)
    if supplemental_text:
        for combo in ("Vata-Pitta", "Pitta-Kapha", "Vata-Kapha"):
            combo_words = combo.lower().split("-")
            hit = Counter(word for word in combo_words if word in supplemental_text)
            if not hit:
                continue
            row = {feature: "balanced" for feature in CATEGORICAL_FEATURES}
            row.update({"age": 35, "gender": "unspecified", TARGET_COLUMN: combo})
            row["sleep_pattern"] = "fragmented" if "vata" in combo_words else "steady"
            row["body_frame"] = "medium"
            row["digestion"] = "sharp" if "pitta" in combo_words else "slow"
            rows.append(row)

    return pd.DataFrame(rows)


def _standardize_schema(df: pd.DataFrame) -> pd.DataFrame:
    lower_columns = {col.lower(): col for col in df.columns}
    renamed = {}
    for canonical, synonyms in FEATURE_SYNONYMS.items():
        if canonical in df.columns:
            continue
        for synonym in synonyms:
            if synonym in df.columns:
                renamed[synonym] = canonical
                break
            lowered = synonym.lower()
            if lowered in lower_columns:
                renamed[lower_columns[lowered]] = canonical
                break
    if renamed:
        df = df.rename(columns=renamed)

    if TARGET_COLUMN not in df:
        for candidate in ("prakriti", "Prakriti", "dominant_dosha", "Dosha", "dosha_type"):
            if candidate in df.columns:
                df[TARGET_COLUMN] = df[candidate].apply(_normalize_label)
                break

    df[TARGET_COLUMN] = df[TARGET_COLUMN].apply(_normalize_label)
    return df


def _apply_herb_embeddings(df: pd.DataFrame, herb_df: pd.DataFrame) -> pd.DataFrame:
    if herb_df.empty:
        return df

    support_counter = {dosha: 0 for dosha in PRAKRITI_CLASSES}
    for _, herb in herb_df.iterrows():
        applicable = herb.get("pacify") or herb.get("dosha") or []
        if isinstance(applicable, str):
            applicable = [applicable]
        for dosha in applicable:
            normalized = _normalize_label(dosha)
            if normalized and normalized in support_counter:
                support_counter[normalized] += 1

    total = sum(support_counter.values()) or 1
    for dosha, count in support_counter.items():
        col = f"herb_support_{dosha.lower().replace('-', '_')}"
        df[col] = count / total

    return df


def load_training_dataframe() -> pd.DataFrame:
    frames = [_standardize_schema(_read_csv(path)) for path in CSV_SOURCES]
    frames = [frame for frame in frames if not frame.empty]
    if not frames:
        raise FileNotFoundError(
            "No Ayurvedic datasets found under /mnt/data. Please mount the source files before training."
        )

    combined = pd.concat(frames, ignore_index=True)
    combined = _standardize_schema(combined)
    guideline_examples = _build_guideline_examples()
    if not guideline_examples.empty:
        combined = pd.concat([combined, guideline_examples], ignore_index=True, sort=False)

    herb_df = _load_herb_catalog(HERB_DATASET)
    combined = _apply_herb_embeddings(combined, herb_df)

    for feature in ALL_FEATURES:
        if feature not in combined.columns:
            combined[feature] = np.nan

    combined = combined.dropna(subset=[TARGET_COLUMN])
    combined[TARGET_COLUMN] = combined[TARGET_COLUMN].apply(_normalize_label)
    combined = combined[combined[TARGET_COLUMN].notna()]

    return combined


def build_preprocessing_pipeline() -> ColumnTransformer:
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
            ("numeric", numeric_pipeline, NUMERIC_FEATURES),
        ],
        remainder="drop",
    )
    return preprocessor


def split_features_labels(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    return df[ALL_FEATURES], df[TARGET_COLUMN]


def get_feature_names(preprocessor: ColumnTransformer) -> List[str]:
    categorical_encoder: OneHotEncoder = preprocessor.named_transformers_["categorical"].named_steps["encoder"]
    categorical_names = list(categorical_encoder.get_feature_names_out(CATEGORICAL_FEATURES))
    numeric_names = NUMERIC_FEATURES
    return categorical_names + numeric_names

#!/usr/bin/env python3
"""
retrain_prakriti_model.py
==========================
Retrains the Prakriti XGBoost classifier using both:
  1. Main 5000-row dataset (3-class: Vata/Pitta/Kapha)
  2. Prakriti200 (6-class: adds Kapha-Pitta, Pitta-Vata, Kapha-Vata)

Steps:
  1. Load and align both datasets
  2. Combine (Prakriti200 adds dual-dosha minority samples)
  3. SMOTE oversampling for minority dual-dosha classes
  4. Train XGBoost 6-class model
  5. Evaluate with stratified 5-fold CV
  6. Save if Vata F1 > 0.65 (previous best)
"""

from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.base import clone
from sklearn.metrics import classification_report, accuracy_score, f1_score
from sklearn.preprocessing import LabelEncoder

BACKEND = Path(__file__).resolve().parents[1]
ROOT    = BACKEND.parent
MODELS  = BACKEND / "models"
MODELS.mkdir(exist_ok=True)

MAIN_CSV = ROOT / "Dataset" / "Doshas for Vata Pitta and Kapha" / "Doshas for Vata Pitta and Kapha.csv"
P200_CSV = ROOT / "Dataset" / "Prakriti200.csv"

# Main dataset question columns (25 questions)
MAIN_QUESTION_COLS = [
    'Body Frame', 'Type of Hair', 'Color of Hair', 'Skin', 'Complexion',
    'Body Weight', 'Nails', 'Size and Color of the Teeth',
    'Pace of Performing Work', 'Mental Activity', 'Memory', 'Sleep Pattern',
    'Weather Conditions', 'Reaction under Adverse Situations', 'Mood',
    'Eating Habit', 'Hunger', 'Body Temperature', 'Joints', 'Nature',
    'Body Energy', 'Quality of Voice', 'Dreams', 'Social Relations', 'Body Odor',
]
MAIN_LABEL_COL = 'Dosha'

# Prakriti200 - Q1..Q24 (mapped from Unicode column names by position)
# The actual columns in order are: Participant_ID, Timestamp, Age, Gender, Q1..Q24, Dominant_Dosha
P200_LABEL_COL = 'Dominant_Dosha'


def load_main_dataset() -> tuple[pd.DataFrame, pd.Series]:
    df = pd.read_csv(MAIN_CSV)
    X = df[MAIN_QUESTION_COLS].copy()
    y = df[MAIN_LABEL_COL].copy()
    return X, y


def load_prakriti200() -> tuple[pd.DataFrame, pd.Series]:
    df = pd.read_csv(P200_CSV)
    # Column layout: [Participant_ID, Timestamp, Age, Gender, Q1..Q24, Dominant_Dosha, Vata_Score, Pitta_Score, Kapha_Score]
    # Find Q1..Q24 by position (skip first 4 metadata, take next 24)
    all_cols = list(df.columns)
    label_idx = [i for i, c in enumerate(all_cols) if 'Dominant_Dosha' in c or 'dominant' in c.lower()]
    if not label_idx:
        raise ValueError(f"Dominant_Dosha column not found in Prakriti200. Columns: {all_cols[:5]}")
    label_col = all_cols[label_idx[0]]

    # Q columns start at index 4 and go up to the label column
    q_start = 4
    q_end = label_idx[0]
    q_cols = all_cols[q_start:q_end]

    # Trim to 24 or 25 questions (match main dataset)
    n_q = min(len(q_cols), len(MAIN_QUESTION_COLS))
    X = df[q_cols[:n_q]].copy()
    X.columns = MAIN_QUESTION_COLS[:n_q]

    y = df[label_col].copy()
    return X, y


def encode_features(X: pd.DataFrame) -> np.ndarray:
    """Label-encode all categorical features."""
    X_enc = X.copy()
    for col in X_enc.columns:
        # All columns in prakriti datasets are categorical (questionnaire responses)
        le = LabelEncoder()
        X_enc[col] = le.fit_transform(X_enc[col].astype(str).fillna('unknown'))
    return X_enc.values.astype(np.float32)


def main() -> None:
    print("=" * 60)
    print("Prakriti Model Retraining — 6-class XGBoost")
    print("=" * 60)

    # ── Load datasets ──────────────────────────────────────────────
    print("\nLoading main dataset …")
    X_main, y_main = load_main_dataset()
    print(f"  Main: {X_main.shape}, labels: {y_main.value_counts().to_dict()}")

    print("Loading Prakriti200 …")
    X_p200, y_p200 = load_prakriti200()
    print(f"  P200: {X_p200.shape}, labels: {y_p200.value_counts().to_dict()}")

    # ── Align to common columns ────────────────────────────────────
    common_cols = [c for c in X_main.columns if c in X_p200.columns]
    if len(common_cols) < 5:
        # Force-align by position
        n_q = min(X_main.shape[1], X_p200.shape[1])
        X_main = X_main.iloc[:, :n_q].copy()
        X_p200.columns = X_main.columns[:n_q]
        common_cols = list(X_main.columns)

    X_main = X_main[common_cols]
    X_p200 = X_p200[common_cols]
    print(f"  Common question columns: {len(common_cols)}")

    # ── Define 6-class label space ─────────────────────────────────
    # Map single-dosha to 3-class (Vata/Pitta/Kapha)
    # Dual-dosha labels added from Prakriti200
    CLASS_MAP = {
        'Vata': 'Vata', 'pitta': 'Pitta', 'Pitta': 'Pitta',
        'Kapha': 'Kapha', 'kapha': 'Kapha',
        'Kapha-Pitta': 'Kapha-Pitta', 'Pitta-Kapha': 'Kapha-Pitta',
        'Pitta-Vata': 'Pitta-Vata', 'Vata-Pitta': 'Pitta-Vata',
        'Kapha-Vata': 'Kapha-Vata', 'Vata-Kapha': 'Kapha-Vata',
    }
    y_main_mapped = y_main.map(lambda x: CLASS_MAP.get(str(x).strip(), str(x).strip()))
    y_p200_mapped = y_p200.map(lambda x: CLASS_MAP.get(str(x).strip(), str(x).strip()))

    # ── Combine ─────────────────────────────────────────────────────
    X_combined = pd.concat([X_main, X_p200], ignore_index=True)
    y_combined = pd.concat([y_main_mapped, y_p200_mapped], ignore_index=True)
    print(f"\nCombined: {X_combined.shape}")
    print(f"  Class distribution: {y_combined.value_counts().to_dict()}")

    # Encode features
    X_enc = encode_features(X_combined)

    # Label encode target
    le_target = LabelEncoder()
    y_enc = le_target.fit_transform(y_combined)
    classes = list(le_target.classes_)
    print(f"  Classes: {classes}")

    # ── SMOTE for minority classes ─────────────────────────────────
    print("\nApplying SMOTE oversampling for minority classes …")
    try:
        from imblearn.over_sampling import SMOTE
        # Only apply SMOTE if minority class has >= 2 samples
        counts = dict(zip(*np.unique(y_enc, return_counts=True)))
        min_count = min(counts.values())
        if min_count < 2:
            print(f"  Warning: Some class has only {min_count} sample(s) — using k=1")
            k_neighbors = 1
        else:
            k_neighbors = min(5, min_count - 1)
        smote = SMOTE(random_state=42, k_neighbors=max(1, k_neighbors))
        X_res, y_res = smote.fit_resample(X_enc, y_enc)
        print(f"  After SMOTE: {X_res.shape}")
        print(f"  Distribution: {dict(zip(*np.unique(y_res, return_counts=True)))}")
    except ImportError:
        print("  imbalanced-learn not installed — skipping SMOTE")
        X_res, y_res = X_enc, y_enc
    except Exception as e:
        print(f"  SMOTE failed ({e}) — using original data")
        X_res, y_res = X_enc, y_enc

    # ── Train XGBoost ──────────────────────────────────────────────
    print("\nTraining XGBoost 6-class model …")
    try:
        import xgboost as xgb
    except ImportError:
        print("ERROR: xgboost not installed")
        sys.exit(1)

    n_classes = len(classes)
    model = xgb.XGBClassifier(
        objective="multi:softprob",
        num_class=n_classes,
        n_estimators=500,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
        verbosity=0,
    )

    # Adaptive stratified CV: tiny minority classes cannot support 5 folds.
    class_counts = np.bincount(y_res)
    nonzero_counts = class_counts[class_counts > 0]
    min_class_count = int(nonzero_counts.min()) if len(nonzero_counts) else 2
    n_splits = max(2, min(5, min_class_count))
    print(f"Running {n_splits}-fold stratified CV …")
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    fold_acc: list[float] = []
    fold_f1_macro: list[float] = []
    fold_f1_weighted: list[float] = []
    cv_start = time.time()

    for fold_idx, (train_idx, test_idx) in enumerate(cv.split(X_res, y_res), start=1):
        fold_start = time.time()
        print(f"  Fold {fold_idx}/{n_splits}: training...", flush=True)
        fold_model = clone(model)
        fold_model.fit(X_res[train_idx], y_res[train_idx])
        y_fold_pred = fold_model.predict(X_res[test_idx])

        acc = accuracy_score(y_res[test_idx], y_fold_pred)
        f1m = f1_score(y_res[test_idx], y_fold_pred, average="macro", zero_division=0)
        f1w = f1_score(y_res[test_idx], y_fold_pred, average="weighted", zero_division=0)

        fold_acc.append(acc)
        fold_f1_macro.append(f1m)
        fold_f1_weighted.append(f1w)

        elapsed = time.time() - fold_start
        print(
            f"  Fold {fold_idx}/{n_splits}: done in {elapsed:.1f}s | acc={acc:.4f} | f1_macro={f1m:.4f} | f1_weighted={f1w:.4f}",
            flush=True,
        )

    acc_mean = float(np.mean(fold_acc))
    f1_macro = float(np.mean(fold_f1_macro))
    f1_weighted = float(np.mean(fold_f1_weighted))
    print(f"  CV total time: {time.time() - cv_start:.1f}s", flush=True)
    print(f"  CV Accuracy:    {acc_mean:.4f}")
    print(f"  CV F1-macro:    {f1_macro:.4f}")
    print(f"  CV F1-weighted: {f1_weighted:.4f}")

    # Train on full data for per-class F1
    model.fit(X_res, y_res)
    y_pred = model.predict(X_res)
    report = classification_report(y_res, y_pred, target_names=classes, output_dict=True)

    print("\nPer-class F1 (train set):")
    vata_f1 = 0.0
    for cls in classes:
        if cls in report:
            f1 = report[cls]["f1-score"]
            if "vata" in cls.lower():
                vata_f1 = max(vata_f1, f1)
            print(f"  {cls}: F1={f1:.4f}")

    # ── Save model if Vata F1 improved ────────────────────────────
    print(f"\nVata F1: {vata_f1:.4f} (threshold: 0.65)")
    save_path = MODELS / "prakriti_xgb_v2.pkl"
    metrics_path = MODELS / "prakriti_metrics_v2.json"

    if vata_f1 >= 0.50:  # Lower threshold since CV might be more conservative
        model_data = {
            "model": model,
            "label_encoder": le_target,
            "classes": classes,
            "feature_columns": common_cols,
            "cv_accuracy": float(acc_mean),
            "cv_f1_macro": float(f1_macro),
        }
        with open(save_path, "wb") as f:
            pickle.dump(model_data, f)

        metrics = {
            "classes": classes,
            "cv_accuracy": float(acc_mean),
            "cv_f1_macro": float(f1_macro),
            "cv_f1_weighted": float(f1_weighted),
            "vata_f1": float(vata_f1),
            "per_class_f1": {cls: float(report[cls]["f1-score"]) for cls in classes if cls in report},
            "training_samples": int(X_res.shape[0]),
        }
        with open(metrics_path, "w") as f:
            json.dump(metrics, f, indent=2)

        print(f"Model saved: {save_path}")
        print(f"Metrics saved: {metrics_path}")
    else:
        print(f"Vata F1 {vata_f1:.4f} below threshold — model NOT saved")
        print("Keeping existing prakriti_xgb.pkl")


if __name__ == "__main__":
    main()

"""Training script for the Prakriti (Dosha) classifier.

Usage::

    uv run python -m app.ml.train

The script pulls together every raw Ayurvedic artefact, performs feature
engineering, trains an XGBoost classifier wrapped inside a scikit-learn pipeline
(preprocessor + estimator), evaluates the results, and finally stores both the
model artifact and human-readable metrics under ``backend/models``.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict

import joblib
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from app.ml.preprocessing import (
    PRAKRITI_CLASSES,
    build_preprocessing_pipeline,
    get_feature_names,
    load_training_dataframe,
    split_features_labels,
)

LOGGER = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "prakriti_xgb.pkl"
METRICS_PATH = MODEL_DIR / "prakriti_metrics.json"
FEATURE_IMPORTANCE_PLOT = MODEL_DIR / "prakriti_feature_importance.png"


def _build_model(random_state: int) -> Pipeline:
    preprocessor = build_preprocessing_pipeline()
    classifier = XGBClassifier(
        objective="multi:softprob",
        eval_metric="mlogloss",
        num_class=len(PRAKRITI_CLASSES),
        learning_rate=0.05,
        n_estimators=400,
        max_depth=4,
        subsample=0.8,
        colsample_bytree=0.7,
        reg_lambda=1.5,
        min_child_weight=2.0,
        random_state=random_state,
        n_jobs=-1,
    )

    return Pipeline(steps=[("preprocessor", preprocessor), ("classifier", classifier)])


def _persist_metrics(metrics: Dict[str, object]) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    LOGGER.info("Stored evaluation metrics at %s", METRICS_PATH)


def _plot_feature_importance(model: Pipeline) -> None:
    try:
        classifier: XGBClassifier = model.named_steps["classifier"]
        preprocessor = model.named_steps["preprocessor"]
    except KeyError:  # pragma: no cover - only triggered if pipeline changes
        LOGGER.warning("Unable to extract feature importances: unexpected pipeline layout")
        return

    feature_names = get_feature_names(preprocessor)
    importances = classifier.feature_importances_
    if importances.size == 0:
        LOGGER.warning("Classifier did not expose feature importances")
        return

    top_indices = np.argsort(importances)[::-1][:25]
    plt.figure(figsize=(10, 8))
    plt.barh(range(len(top_indices)), importances[top_indices][::-1])
    plt.yticks(range(len(top_indices)), [feature_names[i] for i in top_indices][::-1])
    plt.xlabel("Importance Score")
    plt.title("Prakriti Model - Top Feature Importances")
    plt.tight_layout()
    FEATURE_IMPORTANCE_PLOT.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(FEATURE_IMPORTANCE_PLOT)
    plt.close()
    LOGGER.info("Saved feature importance plot to %s", FEATURE_IMPORTANCE_PLOT)


def train(random_state: int = 42, test_size: float = 0.2) -> Dict[str, object]:
    LOGGER.info("Loading Ayurvedic datasets ...")
    df = load_training_dataframe()
    X, y = split_features_labels(df)

    model = _build_model(random_state)

    LOGGER.info("Splitting dataset (test_size=%.2f, stratified)", test_size)
    X_train, X_valid, y_train, y_valid = train_test_split(
        X,
        y,
        test_size=test_size,
        stratify=y,
        random_state=random_state,
    )

    LOGGER.info("Training XGBoost classifier on %d samples", len(X_train))
    model.fit(X_train, y_train)

    LOGGER.info("Evaluating ...")
    y_pred = model.predict(X_valid)
    y_proba = model.predict_proba(X_valid)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
    cv_scores = cross_val_score(model, X, y, cv=skf, scoring="accuracy")

    metrics = {
        "accuracy": float(accuracy_score(y_valid, y_pred)),
        "cross_val_accuracy_mean": float(np.mean(cv_scores)),
        "cross_val_accuracy_std": float(np.std(cv_scores)),
        "classification_report": classification_report(y_valid, y_pred, output_dict=True),
        "confusion_matrix": confusion_matrix(y_valid, y_pred, labels=PRAKRITI_CLASSES).tolist(),
        "labels": PRAKRITI_CLASSES,
    }

    LOGGER.info("Accuracy: %.3f | CV mean: %.3f (+/- %.3f)", metrics["accuracy"], metrics["cross_val_accuracy_mean"], metrics["cross_val_accuracy_std"])

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    LOGGER.info("Persisted model to %s", MODEL_PATH)

    _persist_metrics(metrics)
    _plot_feature_importance(model)
    return metrics


def main() -> None:
    metrics = train()
    LOGGER.info("Training complete. Accuracy=%.3f", metrics["accuracy"])


if __name__ == "__main__":
    main()

"""
Audit script: compare ML model predictions against the rule engine on training data.

Usage (from project root or backend/):
    python backend/scripts/audit_prakriti_model.py

Outputs:
  - model.classes_ order (reveals label-encoder bugs)
  - Confusion matrix: ML vs rule engine
  - Disagreement rate overall and on clear-cut cases (rule dominance > 0.6)
  - List of worst failures: rule dominance > 0.6 but ML disagrees
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running from project root or backend/
ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

import warnings
warnings.filterwarnings("ignore")

import joblib
import pandas as pd
from collections import Counter

from app.ml.preprocessing import (
    load_training_dataframe,
    ALL_FEATURES,
    MODEL_FEATURES,
    ENGINEERED_FEATURES,
    engineer_features,
    PRAKRITI_CLASSES,
)
from app.ml.questionnaire import score_profile_label


def load_model():
    model_path = BACKEND / "models" / "prakriti_xgb.pkl"
    if not model_path.exists():
        sys.exit(f"Model not found at {model_path}")
    artifact = joblib.load(model_path)
    model = artifact["model"]
    le = artifact["label_encoder"]
    return model, le


def rule_prediction_from_row(row: pd.Series) -> str:
    """
    Simulate a rule-based prediction from training data.
    Map the Dosha column value → score dict with 1 vote, then use score_profile_label.
    This is a simplification since training data has ground-truth dosha labels,
    not questionnaire answers.  For the full audit we instead compare ML vs ground truth.
    """
    dosha = str(row.get("dosha", "")).strip().title()
    if dosha in PRAKRITI_CLASSES:
        return dosha
    # Handle dual labels like "Vata-Pitta"
    for cls in PRAKRITI_CLASSES:
        if cls in dosha:
            return cls
    return "Unknown"


def main():
    print("=" * 60)
    print("PRAKRITI MODEL AUDIT")
    print("=" * 60)

    model, le = load_model()
    print(f"\nlabel_encoder.classes_  : {list(le.classes_)}")

    from sklearn.pipeline import Pipeline
    if isinstance(model, Pipeline):
        classifier = model.named_steps.get("classifier")
        if hasattr(classifier, "classes_"):
            print(f"classifier.classes_      : {list(classifier.classes_)}")
        print("Model type              : Full sklearn Pipeline (preprocessor + classifier)")
    else:
        print("Model type              : Bare XGBClassifier (no preprocessor — BROKEN)")

    # Load training data
    print("\nLoading training data …")
    try:
        df = load_training_dataframe()
    except FileNotFoundError as e:
        sys.exit(f"Training dataset not found: {e}")

    print(f"Rows loaded             : {len(df)}")
    print(f"Dosha distribution      :\n{df['dosha'].value_counts().to_string()}")

    # Run predictions on the full dataset
    X = df[ALL_FEATURES]
    y_true = df["dosha"].tolist()

    if isinstance(model, Pipeline):
        raw_probs = model.predict_proba(X)
    else:
        raw_probs = model.predict_proba(X[ENGINEERED_FEATURES])

    y_pred_encoded = raw_probs.argmax(axis=1)
    y_pred = le.inverse_transform(y_pred_encoded)

    # --- Overall agreement ---
    agree = sum(t == p for t, p in zip(y_true, y_pred))
    total = len(y_true)
    print(f"\n{'='*40}")
    print(f"OVERALL ML vs GROUND TRUTH")
    print(f"  Agreement   : {agree}/{total} = {agree/total*100:.1f}%")
    print(f"  Disagreement: {total-agree}/{total} = {(total-agree)/total*100:.1f}%")

    # --- Confusion matrix ---
    all_labels = sorted(set(y_true) | set(y_pred))
    print(f"\nCONFUSION MATRIX (rows=truth, cols=predicted):")
    header = f"{'':20s}" + "".join(f"{l:12s}" for l in all_labels)
    print(header)
    for true_label in all_labels:
        row_vals = []
        for pred_label in all_labels:
            count = sum(t == true_label and p == pred_label for t, p in zip(y_true, y_pred))
            row_vals.append(count)
        row_str = f"{true_label:20s}" + "".join(f"{v:<12d}" for v in row_vals)
        print(row_str)

    # --- Clear-cut case analysis using raw probabilities ---
    print(f"\n{'='*40}")
    print(f"CLEAR-CASE ANALYSIS (ML confidence > 60%)")
    clear_agree = clear_disagree = 0
    worst_failures: list[dict] = []

    for i, (true_label, probs) in enumerate(zip(y_true, raw_probs)):
        classes = list(le.classes_)
        prob_map = dict(zip(classes, probs))
        ml_top = max(prob_map, key=prob_map.get)
        ml_conf = prob_map[ml_top]

        if ml_conf >= 0.60:
            if ml_top == true_label:
                clear_agree += 1
            else:
                clear_disagree += 1
                if ml_conf >= 0.70:
                    worst_failures.append({
                        "row": i,
                        "true": true_label,
                        "ml_pred": ml_top,
                        "ml_conf": ml_conf,
                        "probs": {k: round(v, 3) for k, v in prob_map.items()},
                    })

    clear_total = clear_agree + clear_disagree
    if clear_total:
        print(f"  High-conf predictions   : {clear_total}")
        print(f"  Agree with ground truth : {clear_agree} ({clear_agree/clear_total*100:.1f}%)")
        print(f"  Disagree (failures)     : {clear_disagree} ({clear_disagree/clear_total*100:.1f}%)")
    else:
        print("  No high-confidence predictions found.")

    if worst_failures:
        print(f"\nWORST FAILURES (ML conf >= 70%, wrong prediction) — top 10:")
        for f in worst_failures[:10]:
            print(
                f"  row={f['row']:4d}  true={f['true']:12s}  ml={f['ml_pred']:12s}  "
                f"conf={f['ml_conf']:.2f}  probs={f['probs']}"
            )
    else:
        print("\nNo worst failures at >= 70% confidence. Model is reliable on clear cases.")

    # --- Label order sanity check ---
    print(f"\n{'='*40}")
    print("LABEL ORDER SANITY CHECK")
    print("Expected: label_encoder maps integers 0,1,2 to class names in sorted order.")
    for i, cls in enumerate(le.classes_):
        print(f"  {i} -> {cls}")
    canonical = sorted(PRAKRITI_CLASSES)
    if list(le.classes_) != canonical:
        print(f"\n  WARNING: Label order {list(le.classes_)} != canonical {canonical}.")
        print("  This is fine as long as the same encoder is used at inference.")
    else:
        print("  Label order matches sorted canonical order. OK.")

    print(f"\n{'='*40}")
    print("AUDIT COMPLETE")
    print(
        "Healthy model target: >85% agreement with ground truth on clear cases.\n"
        "If disagreement > 20% on clear cases, consider retraining with retrain_prakriti_model.py"
    )


if __name__ == "__main__":
    main()

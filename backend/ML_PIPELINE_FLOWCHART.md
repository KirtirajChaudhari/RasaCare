# Prakriti Determination ML Flowchart (RasaCare)

This document explains the **actual implemented flow** across:
- `backend/app/ml/preprocessing.py`
- `backend/app/ml/train.py`
- `backend/app/ml/inference.py`
- `backend/app/ml/questionnaire.py`
- `backend/app/ml/prakriti_model.py`
- `backend/utils/csvPreprocessor.py`

---

## 1) Data Inputs and Feature Sources

### Primary training dataset
- CSV: `Dataset/Doshas for Vata Pitta and Kapha/Doshas for Vata Pitta and Kapha.csv`
- Target: `Dosha`
- Mapped target classes: `Vata`, `Pitta`, `Kapha`

### Feature set used by training model (`preprocessing.py`)
25 categorical features:
1. `body_frame`
2. `type_of_hair`
3. `color_of_hair`
4. `skin`
5. `complexion`
6. `body_weight`
7. `nails`
8. `size_and_color_of_the_teeth`
9. `pace_of_performing_work`
10. `mental_activity`
11. `memory`
12. `sleep_pattern`
13. `weather_conditions`
14. `reaction_under_adverse_situations`
15. `mood`
16. `eating_habit`
17. `hunger`
18. `body_temperature`
19. `joints`
20. `nature`
21. `body_energy`
22. `quality_of_voice`
23. `dreams`
24. `social_relations`
25. `body_odor`

### Questionnaire-driven input (`questionnaire.py`)
- 20 MCQs (`q1` ... `q20`) from doctor input.
- Each selected option maps to:
  - Dosha score contribution (`Vata`, `Pitta`, `Kapha`, or `Balanced=0`)
  - Feature overrides for the 25 model features.

---

## 2) Preprocessing Techniques

Implemented in `preprocessing.py` (training pipeline):
1. Column rename/normalization from raw CSV headers to canonical feature names.
2. Label normalization for target (`Dosha`) to allowed classes.
3. Missing-value handling with `SimpleImputer(strategy="most_frequent")`.
4. Categorical encoding with `OneHotEncoder(handle_unknown="ignore")`.
5. Final transform orchestrated by `ColumnTransformer`.

Additional utility preprocessing in `backend/utils/csvPreprocessor.py`:
1. Select only questionnaire-aligned columns.
2. Drop unrelated columns.
3. Encode categorical values into integer maps.
4. Enforce strict feature order (`q1` ... `q20`).
5. Build ordered feature vector from questionnaire answers.

---

## 3) Training Flow (XGBoost)

```mermaid
flowchart TD
    A[Load CSV dataset<br/>Doshas for Vata Pitta and Kapha.csv] --> B[Trim headers + rename columns]
    B --> C[Validate required 25 features + target Dosha]
    C --> D[Normalize labels to Vata/Pitta/Kapha]
    D --> E[Split X and y]
    E --> F[Encode y with LabelEncoder]
    F --> G[Train/Validation split<br/>stratified]
    G --> H[Preprocessing Pipeline<br/>Imputer + OneHotEncoder]
    H --> I[XGBoost Classifier<br/>multi:softprob]
    I --> J[Validation predictions]
    J --> K[Metrics<br/>accuracy, CV mean/std, report, confusion matrix]
    K --> L[Save model artifact<br/>prakriti_xgb.pkl]
    K --> M[Save metrics JSON<br/>prakriti_metrics.json]
    K --> N[Save feature importance plot<br/>prakriti_feature_importance.png]
```

### Model artifact format
Saved via `joblib` as:
- `{"model": sklearn_pipeline, "label_encoder": LabelEncoder}`

---

## 4) Inference Flow (ML + Rule Engine + Fallback)

```mermaid
flowchart TD
    A[Doctor fills 20-question MCQ] --> B[questionnaire.py<br/>map answers to 25 model features]
    A --> C[questionnaire.py<br/>compute dosha scores V/P/K]
    B --> D[PrakritiModel.predict]
    D --> E{Model artifact exists?}

    E -- Yes --> F[inference.py load joblib artifact]
    F --> G[Build single-row DataFrame<br/>using ALL_FEATURES order]
    G --> H[model.predict_proba]
    H --> I[Predicted class + confidence + probabilities]

    E -- No --> J[StubPrakritiClassifier<br/>heuristic scoring fallback]
    J --> I2[Heuristic prediction + confidence]

    C --> K[Rule profile from dosha scores<br/>dominant >= 12 else max]
    I --> L{ML prediction == rule profile?}
    I2 --> L
    L -- Yes --> M[Return prediction + scores]
    L -- No --> N[Return ML prediction with ensemble warning<br/>ML prioritized]
```

### Important behavior
- **Primary path**: ML (`mode="ml"`) from `inference.py`.
- **Fallback path**: Heuristic (`mode="heuristic"`) only when model file missing (`FileNotFoundError`).
- Ensemble metadata returned by service includes:
  - `dosha_scores`
  - `score_profile` / `rule_based_profile`
  - `ensemble_warning` when rule and ML disagree.

---

## 5) End-to-End Data Usage Summary

```mermaid
flowchart LR
    D1[Dataset CSV] --> P1[preprocessing.py]
    P1 --> T1[train.py -> XGBoost model]
    T1 --> A1[models/prakriti_xgb.pkl]

    Q1[Doctor MCQ q1..q20] --> Q2[questionnaire.py mapping]
    Q2 --> F1[25-feature inference row]
    F1 --> I1[inference.py predict_proba]
    I1 --> O1[Prakriti prediction + confidence]

    Q1 --> R1[Rule dosha scores]
    R1 --> E1[Ensemble compare]
    O1 --> E1
    E1 --> O2[Final response to portal]
```

---

## 6) Notes for Presentation

- Training and inference are **feature-consistent** via canonical names in `preprocessing.py` and `questionnaire.py`.
- The system combines:
  1. **Deterministic dosha scoring** (rule engine), and
  2. **Probabilistic ML classification** (XGBoost).
- In conflict cases, current implementation explicitly prioritizes ML and returns a warning for transparency.

# Notebook & Prompt Audit — RasaCare Forensic Audit

*Generated: 2026-05-16 | Stage 1 — Read-Only Forensic Investigation*

---

## Executive Summary

15+ notebooks exist under `Dataset/`. None are integrated into the production ML pipeline. The production ML pipeline is driven by `backend/app/ml/train.py` and `backend/scripts/build_xgboost_with_real_data.py`. No LLM prompt injection risks exist in production request paths — LLMs are not called at inference time. The primary risks are a broken notebook with a `NameError`, mass notebook duplication, and a production XGBoost model with R²≈0.004 (near-random) carrying 48% scoring weight.

---

## Inventory

| Artifact | Location | Status | Model/Method | Output Artifacts |
|---|---|---|---|---|
| `classifier-model-for-dosha-assessment.ipynb` | `Dataset/` | BROKEN (NameError cell-8) | sklearn | None integrated |
| 10 duplicate notebooks | `Dataset/smtg from kaggle/` | ABANDONED — exact duplicates | Various | None |
| `build_xgboost_with_real_data.py` | `backend/scripts/` | OPERATIONAL | XGBoost | `xgboost_diet_model_realdata_*.pkl` |
| `build_xgboost_diet_model.py` | `backend/scripts/` | SUPERSEDED | XGBoost | Older `.pkl` artifacts |
| `build_real_training_dataset.py` | `backend/scripts/` | OPERATIONAL | Rule-based | `real_ayurvedic_training_data.csv` |
| `evaluate_diet_model.py` | `backend/` | OPERATIONAL | Evaluation | Console output only |

---

## Detailed Analysis

### `classifier-model-for-dosha-assessment.ipynb`
- **Status:** Broken — cell-8 references a variable defined in a later cell, causing `NameError` on sequential execution.
- **Integration:** Not imported or called anywhere in production.
- **Risk:** LOW (no production effect), MEDIUM (misleads future developers).

### Duplicate Notebooks (`Dataset/smtg from kaggle/`)
- **Status:** 10 notebooks are exact copies of notebooks in `Dataset/`.
- **Risk:** Creates confusion about canonical experimentation artifacts. No production effect.
- **Remediation:** Delete or archive the `smtg from kaggle/` directory.

### `build_xgboost_with_real_data.py`
- **Status:** Operational. Trains the diet scoring XGBoost model.
- **Training data:** `backend/data/real_ayurvedic_training_data.csv` — 581 rows, Dr. Joshi extracted food-condition pairs.
- **Model stats:** MSE=60.03 train / 980.92 test, MAE=25.85, **R²≈0.004** — effectively random.
- **Output:** `backend/models/xgboost_diet_model_realdata_*.pkl`
- **Production weight:** 48% of food scoring composite (per `config.py` `ML_MODEL_WEIGHT`).
- **Risk:** HIGH — a near-random model at 48% weight degrades recommendation quality significantly.

### Prompt Files
- No dedicated `.txt` or `.json` prompt files exist in the project.
- Prompts used during PDF extraction (Dr. Joshi guidelines, `DevDataset/`) are not preserved. Extraction outputs cannot be reproduced without the original model and prompt.
- `AGENTS.md` and `AI_AGENT_PLAYBOOK.md` describe agent orchestration intent but are planning documents, not executable pipelines.

---

## Prompt Evolution & Drift

No versioned prompts are stored. All LLM-based extraction was done in one-off scripts or external sessions. The `real_ayurvedic_training_data.csv` was built from Dr. Joshi PDFs via a rule-based encoder (`build_real_training_dataset.py`) — no LLM involved — which means it is reproducible but limited to hand-coded condition-food rules.

---

## Reproducibility Assessment

| Artifact | Reproducible? | Notes |
|---|---|---|
| `real_ayurvedic_training_data.csv` | YES | Deterministic rule-based script |
| `xgboost_diet_model_realdata_*.pkl` | YES | Re-run `build_xgboost_with_real_data.py` |
| PDF extraction outputs in `DevDataset/` | UNKNOWN | No prompts preserved |
| Prakriti model `.pkl` | UNKNOWN | Training script exists but dataset not confirmed |

---

## Findings

### F-NB-01
- **Severity:** HIGH
- **Evidence:** `backend/scripts/build_xgboost_with_real_data.py` — MSE=980.92 (test), R²≈0.004
- **File:** `backend/scripts/build_xgboost_with_real_data.py`, `backend/app/core/config.py` (`ML_MODEL_WEIGHT`)
- **Affected systems:** Diet recommendation scoring for all patients
- **Confidence:** HIGH
- **Remediation:** Reduce `ML_MODEL_WEIGHT` to ≤0.10 until model is retrained on adequate data (minimum 5,000 validated food-condition pairs). Document weight rationale.

### F-NB-02
- **Severity:** MEDIUM
- **Evidence:** `NameError` in cell-8 of `classifier-model-for-dosha-assessment.ipynb`
- **File:** `Dataset/classifier-model-for-dosha-assessment.ipynb`
- **Affected systems:** None (not in production)
- **Confidence:** HIGH
- **Remediation:** Fix cell ordering or archive the notebook.

### F-NB-03
- **Severity:** LOW
- **Evidence:** 10 identical notebooks in `Dataset/smtg from kaggle/`
- **File:** `Dataset/smtg from kaggle/`
- **Affected systems:** Developer confusion, repo size
- **Confidence:** HIGH
- **Remediation:** Delete duplicates; add a README identifying canonical notebooks.

### F-NB-04
- **Severity:** MEDIUM
- **Evidence:** No prompt files stored; PDF extraction outputs cannot be reproduced
- **File:** `DevDataset/` (extraction outputs)
- **Affected systems:** Data lineage, reproducibility
- **Confidence:** HIGH
- **Remediation:** Store extraction prompts and model versions alongside output files.

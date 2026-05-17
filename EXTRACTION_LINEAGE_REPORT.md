# EXTRACTION LINEAGE REPORT & NOTEBOOK/PROMPT AUDIT — RasaCare
**Audit Date:** 2026-05-16  
**Auditor:** Forensic Agent (Claude Code)  
**Status:** Stage 1 — Read-Only Forensic Audit

---

## PART 1 — EXTRACTION PIPELINE MAP

### 1.1 Four Distinct Extraction Pipelines

There are **four distinct extraction pipelines** operating independently with no unified orchestration:

---

**Pipeline A: Academic Paper Extraction (Reference/Literature)**
- **Scripts:** `extract_papers.py`, `extract_papers2.py`, `backend/scripts/_scan_refs.py`, `backend/scripts/_scan_refs2.py`
- **Source:** `Ref for review/` — 18 medical/AI-Ayurveda PDFs
- **Method:** PyPDF2 text extraction, pages 1–8 + last 4 pages per paper. No LLM. Raw text dump only.
- **Outputs:** `paper_extracts.txt`, `paper_extracts2.txt` (both identical content — V2 added UTF-8 fix)
- **Purpose:** Literature review for academic paper writing session
- **Downstream:** ORPHANED — not wired into any production system
- **Reproducibility:** FULL — deterministic PyPDF2 extraction from static PDFs

---

**Pipeline B: Dr. Joshi PDF Extraction (Clinical Diet Rules)**
- **Source:** `Dataset/by Dr. Joshi Sir/` — 10 Marathi-language clinical PDF guides (Diabetes, Skin, Amavata, CKD, etc.)
- **Three successive extraction attempts:**

| Version | Script | Method | Output | Status |
|---|---|---|---|---|
| V1 | `backend/scripts/extract_diet_data_from_pdfs.py` | Python regex + keyword matching on PDF text | `real_diet_training_data.csv` | ORPHANED — not in production |
| V2 | External ChatGPT session | LLM extraction (model/prompt not preserved) | `DevDataset/.../llm_extracted_output/joshi_pathya_apathya.csv` (2,036 rows), `joshi_disease_rules.csv` (1,358 rows), `joshi_dosha_rules.csv`, `joshi_prakriti_rules.csv`, `PathyaApathya_byJoshiSir.csv` | ORPHANED — richest extraction, disconnected from production |
| V3 | `backend/scripts/build_real_training_dataset.py` | Hardcoded Python dictionaries encoding 6 conditions | `backend/data/real_ayurvedic_training_data.csv` (581 rows) | **ACTIVE — feeds production XGBoost model** |

**CRITICAL:** The richest extraction (V2, 2,036 rows from LLM) is disconnected. Production uses only V3's 581 manually re-encoded rows. The V2 data includes Marathi-named foods, HIGH/MEDIUM/LOW confidence tags, and per-page source attribution — significant clinical value that is unused.

---

**Pipeline C: Caraka Samhita Web Scraping**
- **Directory:** `webscrap/`
- **Script 1:** `webscrap/scrape_caraka.py` — scrapes `carakasamhitaonline.com` for 10 disease conditions via live URL and Wayback Machine CDX fallback
- **Script 2:** `webscrap/rescrape_missing.py` — supplements with curated classical text data for conditions not found online
- **Script 3:** `webscrap/build_condition_csv.py` — transforms `scraped_caraka_raw.json` → `pathya_apathya_condition_rules.csv` + merges with existing rules to produce `pathya_apathya_rules_v2.csv`
- **Output:** `webscrap/scraped_caraka_raw.json` (populated), `webscrap/pathya_apathya_rules_v2.csv`
- **Downstream:** `pathya_apathya_rules_v2.csv` was **NEVER PROMOTED** to `backend/data/pathya_apathya_rules.csv`. The merged output with Caraka citations exists locally but is not in production.
- **Reproducibility:** PARTIAL — live URLs may 404; Wayback Machine snapshots not pinned to a timestamp

---

**Pipeline D: Prakriti Model Training**
- **Script:** `backend/app/ml/train.py` (primary), `backend/scripts/retrain_prakriti_model.py` (v2)
- **Sources:**
  - `Dataset/Doshas for Vata Pitta and Kapha/Doshas for Vata Pitta and Kapha.csv` (5,000 rows, 3 dosha classes)
  - `Dataset/Prakriti200.csv` (200 rows, 6 dual-dosha classes) — used by retrain script only
- **Method:** Calibrated XGBoost via sklearn Pipeline (CalibratedClassifierCV, isotonic regression, cv=3), 400 estimators
- **Models:**
  - `backend/models/prakriti_xgb.pkl` — active production model (older, v1)
  - `backend/models/prakriti_xgb_v2.pkl` — retraining output (CV accuracy 0.8433, F1-macro 0.5656) — **unused by any production path**
- **Reproducibility:** FULL — all data and scripts present

---

### 1.2 Step Output Files — Pipeline Stage Mapping

| File | Pipeline Stage | What It Represents |
|---|---|---|
| `step4_output.txt` | Nutrient enrichment | `enrich_indb_nutrition.py` run: 2,344 foods matched, **0 enriched** (silent bug — matched records not written) |
| `step6_output.txt` | Prakriti retraining | `retrain_prakriti_model.py` — 5,200 combined samples, 4-fold CV, `prakriti_xgb_v2.pkl` saved |
| `step7_output.txt` | KG initialization | `init_kg.py` run — Neo4j connection **REFUSED** (WinError 10061 on localhost:7687); KG seeding failed |
| `step8_eval_output.txt` | Diet model evaluation | `evaluate_diet_model.py` — 12 test patients, Neo4j unavailable, sklearn version warning on every inference |
| `step8_observe_output.txt` | Observation metrics | `observe_diet_metrics.py` — 322 foods in DB, 97.5% with 4 macros, meal diversity 0.69 |
| `eval_output.txt`, `eval_output_with_nutrient_fix.txt`, `evaluation_output.txt`, `final_eval_results.txt` | Various evaluation runs | Different passes during development iterations |

---

### 1.3 Lineage Chain: Dr. Joshi PDFs → Production Diet Engine

```
Dr. Joshi PDFs (Marathi, 10 files, Dataset/by Dr. Joshi Sir/)
  │
  ├─► [V1] extract_diet_data_from_pdfs.py (PyPDF2 + regex, English keywords only)
  │       → real_diet_training_data.csv
  │       STATUS: ORPHANED — not in production pipeline
  │
  ├─► [V2] External ChatGPT session (no script preserved)
  │       → DevDataset/.../llm_extracted_output/joshi_pathya_apathya.csv (2,036 rows) ◄ RICHEST
  │       → DevDataset/.../llm_extracted_output/joshi_disease_rules.csv (1,358 rows)
  │       → DevDataset/.../llm_extracted_output/joshi_dosha_rules.csv
  │       → DevDataset/.../llm_extracted_output/joshi_prakriti_rules.csv
  │       STATUS: ORPHANED — not connected to production
  │
  └─► [V3] build_real_training_dataset.py (hardcoded Python dicts)
          → backend/data/real_ayurvedic_training_data.csv (581 rows, numpy random labels)
          → build_xgboost_with_real_data.py
              → xgboost_diet_model_realdata_20260326_184212.pkl  ← 48% weight
                  → app/services/diet/xgboost_scorer.py
                      → app/services/diet/scorer.py
                          → diet generator → patient diet plan ✅ PRODUCTION
```

---

## PART 2 — NOTEBOOK AUDIT

### 2.1 Notebook Inventory

| Notebook | Location | Status |
|---|---|---|
| `classifier-model-for-dosha-assessment.ipynb` | `Dataset/` | BROKEN (NameError cell-8); not in production |
| `diet-recommender.ipynb` | `Dataset/` | Reference/archived; not in production |
| `dosha-ml.ipynb` | `Dataset/` | Reference/archived; not in production |
| `naive-bayes-gauss-multi-bernoulli-adaboost.ipynb` | `Dataset/` | Reference/archived; not in production |
| `Project 13 - Ayurveda Dosha - Own source code.ipynb` | `Dataset/` | Reference/archived; not in production |
| `TASTEset_gold_standard_exploratory_analysis.ipynb` | `Dataset/` | Dataset exploration only |
| 5 notebooks (exact duplicates of above) | `Dataset/smtg from kaggle/` | **ABANDONED DUPLICATES** |
| `food-recommendation-system.ipynb` | `New folder/Diet-Recommendation-System-main/` | Reference project |
| Multiple notebooks | `New folder/Prakriti-Determine-main/` | Reference projects |

**None of the 20+ notebooks are connected to the production pipeline.** The production Prakriti model is trained via `backend/app/ml/train.py` (standalone script).

---

## PART 3 — PROMPT AUDIT

### 3.1 Prompt Inventory

| File | Location | Lines | Purpose | Model |
|---|---|---|---|---|
| `backend/evaluation/prompt.txt` | `backend/evaluation/` | 678 | Multi-step Claude Code agent prompt for: dataset investigation, CSV building, nutrient enrichment, model retraining, KG initialization, evaluation (Steps 1–8+) | Claude Code (claude-sonnet) |
| `DevDataset/.../chatgpt.txt` | `DevDataset/Dataset-20260507T025102Z-3-001/` | ~50 | ChatGPT session — project compliance/gap analysis | ChatGPT (OpenAI, unversioned) |
| `backend/app/ml/instructions by mam.txt` | `backend/app/ml/` | 2 | Instruction to create ML flowchart | None (instruction note) |

**No inference-time prompts exist.** There is no LLM called at runtime anywhere in the backend. All LLM use was offline, during development.

### 3.2 Model Usage Inventory

| Model | Used For | Invoked | Preserved? |
|---|---|---|---|
| ChatGPT (OpenAI, unversioned) | Extraction of Dr. Joshi PDFs → structured CSVs; compliance gap analysis | Manual paste/upload session | **NO — no script, no prompt, no model version** |
| Claude Code (claude-sonnet-4-6) | Multi-step pipeline orchestration (678-line prompt), code generation for all backend scripts | Via Claude Code CLI | YES — `backend/evaluation/prompt.txt` |
| XGBoost (local, sklearn 1.7.2) | Prakriti classification | `backend/app/ml/train.py` | YES — scripts + data present |
| XGBoost (local, sklearn 1.7.2) | Diet food scoring | `backend/scripts/build_xgboost_with_real_data.py` | YES — scripts + data present |
| Rule-based heuristic | Prakriti fallback | `backend/app/ml/prakriti_model.py` | YES (hardcoded) |

---

## PART 4 — CRITICAL FINDINGS

### CRITICAL

**EL-C1 — Richest Dr. Joshi Extraction Orphaned from Production**  
*File:* `DevDataset/Dataset-20260507T025102Z-3-001/Dev-Dataset/llm_extracted_output/joshi_pathya_apathya.csv`

2,036 LLM-extracted Pathya/Apathya rows (vs 581 in production) with confidence tags and per-page source attribution are disconnected from the production pipeline. No import or reference to `llm_extracted_output` anywhere in `backend/scripts/` or `backend/data/`. Connecting this data could significantly improve PATHYA_APATHYA component (currently 0.082 mean).

**EL-C2 — Production Model Has sklearn Version Mismatch**  
*File:* `backend/models/xgboost_diet_model_realdata_20260326_184212.pkl`

Model was pickled with sklearn 1.7.2; runtime runs sklearn 1.8.0. Warning fires on every inference call:
> `InconsistentVersionWarning: Trying to unpickle estimator StandardScaler from version 1.7.2 when using version 1.8.0. This might lead to breaking code or invalid results.`

Confirmed in `step8_eval_output.txt` — fires 12+ times per evaluation run. Silent numeric discrepancies in feature scaling affect every patient evaluation.

### HIGH

**EL-H1 — Caraka Samhita v2 CSV Never Promoted to Production**  
*File:* `webscrap/pathya_apathya_rules_v2.csv`

The Caraka web scraping pipeline produced a merged v2 CSV with condition-specific rules and classical text citations that was never copied to `backend/data/pathya_apathya_rules.csv`. The production file uses the older version without these Caraka Samhita references.

**EL-H2 — XGBoost Diet Model Has R²≈0.004 at 48% Weight**  
*File:* `backend/models/xgboost_diet_model_realdata_20260326_184212.pkl`

Training MSE=60.03, test MSE=980.92 (16x variance ratio). Model is effectively random on unseen data. `backend/evaluation/updates.txt` confirms "Food selection accuracy (0% positive scores)" after real-data retraining — acknowledged but unresolved.

**EL-H3 — step4 Nutrient Enrichment Failed Silently**  
*File:* `step4_output.txt`

INDB enrichment matched 2,344 foods but enriched 0. "Coverage: 0/322 foods received nutrient updates." Contradictory output suggesting a bug where matched records were not written. Fiber data is only 60.2% complete (194/322 foods) as a result.

**EL-H4 — KG Consistently Offline During All Evaluations**  
*Files:* `step7_output.txt`, `step8_eval_output.txt`

All evaluation runs show Neo4j connection refused (WinError 10061 on localhost:7687). The KG component (10% weight) contributes 0.064 mean only when Neo4j happens to be running. KG was never initialized during documented evaluation runs (step7 failed).

**EL-H5 — ChatGPT Extraction Not Reproducible (No Script Preserved)**  
*Location:* `DevDataset/.../llm_extracted_output/`

The 2,036-row CSV files were produced via ChatGPT in an external session. No extraction script, no API call log, no prompt template, no model version is preserved. These outputs cannot be regenerated or verified for accuracy.

### MEDIUM

**EL-M1 — Better Prakriti Model (v2) Unused**  
*Files:* `backend/models/prakriti_xgb.pkl` vs `backend/models/prakriti_xgb_v2.pkl`

`prakriti_xgb_v2.pkl` (CV accuracy 0.8433, F1-macro 0.5656, 6-class) is not referenced by any production code. The inferior v1 model is active. `backend/app/ml/inference.py` hardcodes `MODEL_PATH` to the v1 file.

**EL-M2 — Duplicate Notebooks with No Canonical Version**  
*Location:* `Dataset/smtg from kaggle/` (10 notebooks = exact duplicates of `Dataset/`)  
Ambiguity about which notebook represents the canonical ML experimentation baseline.

**EL-M3 — paper_extracts.txt and paper_extracts2.txt Are Identical**  
Both files contain the same 18 papers. Both are orphaned — no script reads them as input. Stale disk waste.

**EL-M4 — Web Scraping URLs Not Pinned (Wayback Machine)**  
*File:* `webscrap/scrape_caraka.py`  
Uses `"https://web.archive.org/web/2/{url}"` (latest snapshot). Re-running produces different results if Wayback indexes new snapshots. Not reproducible at a specific historical state.

### LOW

**EL-L1 — Old XGBoost Artifacts Not Cleaned**  
`backend/models/xgboost_diet_model_20260326_180941.pkl` and its scaler (original synthetic-data model) are superseded by the realdata version but still occupy space.

**EL-L2 — Development Detritus in Root**  
9 step*_output.txt and eval*_output.txt files at repo root. Should be in `logs/` directory.

**EL-L3 — `New folder/` Reference Projects (9 zips + 9 extracted) Not Cleaned**  
Occupy significant disk space; attribution unclear for data sourced from these.

---

## PART 5 — REPRODUCIBILITY ASSESSMENT

| Pipeline | Reproducibility | Blocking Factors |
|---|---|---|
| Academic paper extraction | FULL | Source PDFs at `Ref for review/` |
| Dr. Joshi regex extraction (V1) | FULL | Source PDFs at `Dataset/by Dr. Joshi Sir/` |
| Dr. Joshi LLM extraction (V2) | **NONE** | No script, no prompt, no model version preserved |
| Dr. Joshi hardcoded encoding (V3) | FULL | Deterministic Python dictionaries |
| Caraka web scraping | PARTIAL | Wayback URLs not pinned; site may be down |
| Prakriti model training | FULL | Dataset CSVs + train.py present |
| XGBoost diet model training | FULL | CSVs + scripts present |
| KG initialization | PARTIAL | Requires Neo4j on localhost:7687 (was refused during eval) |

---

## PART 6 — STALE/ORPHANED ARTIFACTS

| Artifact | Status |
|---|---|
| `paper_extracts.txt` / `paper_extracts2.txt` | No downstream consumer — delete or archive |
| `docx_output.txt` / `docx_full.txt` | Paper writing session output — delete |
| `step4_output.txt` through `step8_observe_output.txt` | Dev run logs — move to `logs/` |
| `eval_output.txt`, `final_eval_results.txt`, etc. | Evaluation runs — move to `logs/` |
| `DevDataset/.../llm_extracted_output/*.csv` | **HIGH PRIORITY — should be integrated into production** |
| `webscrap/pathya_apathya_rules_v2.csv` | Never promoted to `backend/data/` — should be promoted |
| `backend/models/prakriti_xgb_v2.pkl` | Should replace v1 as the production model |
| `backend/models/xgboost_diet_model_20260326_180941.pkl` | Superseded by realdata version — dead artifact |
| `backend/models/xgboost_scaler_20260326_180941.pkl` | Superseded — dead artifact |
| `New folder/` reference projects (9 zips + 9 folders) | Cleanup candidate |

---

## KEY FILE PATHS REFERENCE

- `D:/Engineering Masala/Sem 7/RasaCare/Dev/extract_papers.py` — Paper PDF extraction
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/webscrap/scrape_caraka.py` — Caraka web scraper
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/webscrap/build_condition_csv.py` — Caraka → CSV transformer
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/webscrap/scraped_caraka_raw.json` — Caraka scraping output
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/webscrap/pathya_apathya_rules_v2.csv` — Merged rules (never promoted)
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/scripts/extract_diet_data_from_pdfs.py` — Joshi V1 regex extractor
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/scripts/build_real_training_dataset.py` — Joshi V3 hardcoded encoder
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/scripts/build_xgboost_with_real_data.py` — XGBoost diet trainer
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/scripts/retrain_prakriti_model.py` — Prakriti v2 retrainer
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/app/ml/train.py` — Prakriti production trainer
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/app/ml/inference.py` — Production Prakriti inference (hardcoded v1 path)
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/models/prakriti_xgb_v2.pkl` — Better Prakriti model (unused)
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/models/xgboost_diet_model_realdata_20260326_184212.pkl` — Active diet ML model (sklearn version mismatch)
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/evaluation/prompt.txt` — 678-line Claude Code orchestration prompt
- `D:/Engineering Masala/Sem 7/RasaCare/Dev/DevDataset/Dataset-20260507T025102Z-3-001/Dev-Dataset/llm_extracted_output/joshi_pathya_apathya.csv` — 2,036-row LLM-extracted Joshi data (ORPHANED — highest clinical value)

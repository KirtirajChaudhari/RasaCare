# DATASET FORENSICS REPORT — RasaCare Forensic Audit
**Audit Date:** 2026-05-16  
**Auditor:** Forensic Agent (Claude Code)  
**Status:** Stage 1 — Read-Only Forensic Audit

---

## 1. COMPLETE DATASET INVENTORY

### Section A: Source / Raw Datasets (37 files)

| # | File | Location | Format | Records (est.) | Source | Classification |
|---|---|---|---|---|---|---|
| 1 | USDA.csv | `Dataset/` | CSV | ~8,789 | USDA SR Legacy | **authoritative** |
| 2 | ABBREV_csv.csv | `Dataset/` | CSV | ~8,789 | USDA Abbreviated (SR) | **authoritative** |
| 3 | ABBREV.xlsx | `Dataset/` | Excel | ~8,789 | USDA Abbreviated | **duplicate of #2** |
| 4 | food.csv | `Dataset/FoodData_Central_csv_2025-04-24/` | CSV | ~1M+ | USDA FoodData Central 2025 | **authoritative** |
| 5 | food_nutrient.csv | `Dataset/FoodData_Central_csv_2025-04-24/` | CSV | ~28M+ | USDA FoodData Central 2025 | **authoritative** |
| 6 | branded_food.csv | `Dataset/FoodData_Central_csv_2025-04-24/` | CSV | ~400K+ | USDA FoodData Central 2025 | **authoritative** |
| 7 | nutrient.csv | `Dataset/FoodData_Central_csv_2025-04-24/` | CSV | ~200 | USDA | **authoritative** |
| 8 | INDB.xlsx | `Dataset/Indian-Nutrient-Databank-INDB--main/` | Excel | ~1,000+ | ICMR (Indian NDB) | **authoritative** |
| 9 | ifct2017_compositions.csv | `Dataset/smtg from kaggle/archive (1)/` | CSV | ~560+ | IFCT 2017 (ICMR) | **authoritative** |
| 10 | ifct2017_compositions.xlsx | `Dataset/smtg from kaggle/archive (1)/` | Excel | ~560+ | IFCT 2017 (ICMR) | **duplicate of #9** |
| 11 | recipes.xlsx / recipes_names.xlsx | `Dataset/Indian-Nutrient-Databank-INDB--main/` | Excel | 300+ | INDB Indian recipes | **authoritative** |
| 12 | herb.json | `Dataset/herb-database-main/` | JSON | 500+ | Web-scraped herb DB | **derived** |
| 13 | AyurGenixAI_Dataset_2_csv.csv | `Dataset/AyurGenixAI_Dataset/` | CSV | 500+ | AyurGenixAI (academic) | **authoritative (unvalidated)** |
| 14 | AyurGenixAI_Dataset_2.xlsx | `Dataset/AyurGenixAI_Dataset/` | Excel | 500+ | AyurGenixAI | **duplicate of #13** |
| 15 | AyurKOSH Dataset.xlsx | `Dataset/IEEE DataPort/` | Excel | unknown | IEEE DataPort | **authoritative** |
| 16 | AyurKOSH Dataset.xlsx | `Dataset/` (root) | Excel | unknown | IEEE DataPort | **DUPLICATE of #15** |
| 17 | Prakriti200.csv | `Dataset/` (root) | CSV | 200 | Original data collection | **authoritative** |
| 18 | Prakriti200.csv | `Dataset/IEEE DataPort/` | CSV | 200 | Same | **DUPLICATE of #17** |
| 19 | ayurveda_food_prototype_110.csv | `Dataset/` | CSV | 110 | Hand-curated by team | **authoritative** |
| 20 | ayurvedic_food_dishes_dataset_large.csv | `Dataset/` | CSV | ~2,000+ | Kaggle (synthetic) | **CORRUPTED — fabricated macros** |
| 21 | ayurvedic_food_dishes_dataset_large(1).csv | `DevDataset/` | CSV | ~2,000+ | Same | **DUPLICATE of #20** |
| 22 | Doshas for Vata Pitta and Kapha.csv | `Dataset/Doshas for Vata Pitta and Kapha/` | CSV | ~5,000 | Kaggle phenotype survey | **authoritative** |
| 23 | TASTEset.csv | `Dataset/` | CSV | ~700 | TASTE NLP dataset | **IRRELEVANT — cocktail recipes** |
| 24 | my_project_2042_updated.csv | `Dataset/` | CSV | ~200+ | Local survey data | **authoritative** |
| 25 | epi_r.csv | `Dataset/` | CSV | ~20,000+ | Epicurious recipes | **NOT USED** |
| 26 | indian_food.csv | `Dataset/` | CSV | ~255 | Kaggle | **reference** |
| 27 | nutrients_csvfile.csv | `Dataset/` | CSV | ~2,000+ | USDA subset | **derived** |
| 28 | Dataset.csv | `Dataset/smtg from kaggle/archive (2)/` | CSV | ~6,700+ | BMI/BMR health metrics | **NOT USED** |
| 29 | Food and Calories - Sheet1.csv | `Dataset/smtg from kaggle/archive (3)/` | CSV | ~200+ | Simple calorie list | **NOT USED** |
| 30 | RAW_recipes.csv | `Dataset/smtg from kaggle/archive (4)/` | CSV | ~230,000 | Food.com | **NOT USED** |
| 31 | Ayurveda books/texts (20+ PDFs/TXTs) | `Dataset/smtg from kaggle/Ayurveda Dataset/` | PDF/TXT | — | Ayurvedic literature | **authoritative (not integrated)** |
| 32 | byt5-purvashraya Sanskrit corpus | `Dataset/byt5-purvashraya/raw_data/` | text dirs | — | Sanskrit Samhitas | **authoritative (NOT USED)** |
| 33 | Dr. Joshi PDFs (10 files) | `Dataset/by Dr. Joshi Sir/` | PDF | — | SHREEAROGYAM clinical guides (Marathi) | **authoritative** |
| 34 | IFCT2017.pdf | `Dataset/` | PDF | — | ICMR reference | **authoritative** |
| 35 | Food_Recipes_From_AYUSH.pdf | `Dataset/` | PDF | — | Ministry of AYUSH | **authoritative** |
| 36 | RWMF datasets | `Dataset/RWMF/` | CSV | — | RWMF food logging | **NOT USED** |
| 37 | Reference projects (8 dirs) | `New folder/` | mixed | — | Competing implementations | **reference only (hidden data source)** |

### Section B: Derived / Processed Datasets (backend/data/)

| # | File | Records | Classification | Generating Script |
|---|---|---|---|---|
| 38 | `dosha_food_rules.csv` | ~7,500+ rows | **derived (CONFLICTED)** | `enrich_dosha_rules.py` + `load_large_food_dataset.py` |
| 39 | `ayurvedic_properties.csv` | ~3,000+ | **derived** | `enrich_dosha_rules.py`, `enrich_ayurvedic_properties.py` |
| 40 | `foods_enriched.csv` | ~400 | **derived** | `enrich_foods.py` |
| 41 | `foods_ayurvedic_enrichment_preview.csv` | 200+ | **derived** | `enrich_ayurvedic_properties.py` |
| 42 | `foods_ayurvedic_unmatched.csv` | small | **derived** | `enrich_ayurvedic_properties.py` |
| 43 | `dosha_diet_templates.csv` | small | **generated** | Manual/seed |
| 44 | `dosha_taste_rules.csv` | 12 rows | **generated** | Manual (canonical Ayurveda) |
| 45 | `pathya_apathya_rules.csv` | 400+ | **derived** | `build_pathya_rules_master.py`, `patch_pathya_classical_rules.py` |
| 46 | `real_ayurvedic_training_data.csv` | 581 | **generated (NOT real data)** | `build_real_training_dataset.py` |
| 47 | `herbs_merged.json` | 500+ | **derived** | `merge_herbs.py` |
| 48 | `nutrient_standards.json` | — | **generated** | Manual |

### Section C: ML Model Artifacts (backend/models/)

| # | File | Classification | Generating Script |
|---|---|---|---|
| 49 | `xgboost_diet_model_20260326_180941.pkl` | **deprecated** | `build_xgboost_diet_model.py` |
| 50 | `xgboost_scaler_20260326_180941.pkl` | **deprecated** | `build_xgboost_diet_model.py` |
| 51 | `xgboost_diet_model_realdata_20260326_184212.pkl` | **active (version mismatch)** | `build_xgboost_with_real_data.py` |
| 52 | `xgboost_scaler_realdata_20260326_184212.pkl` | **active (version mismatch)** | `build_xgboost_with_real_data.py` |
| 53 | `prakriti_xgb.pkl` | **active (older model)** | `backend/app/ml/train.py` |
| 54 | `prakriti_xgb_v2.pkl` | **unused (better model)** | `retrain_prakriti_model.py` |

---

## 2. CRITICAL FINDINGS

### DS-001 — CRITICAL | dosha_food_rules.csv Has 833+ Contradictory Rows
**File:** `backend/data/dosha_food_rules.csv`

The file contains 833+ `(Dosha, Item)` pairs with BOTH "Aggravates" AND "Pacifies" entries simultaneously. Confirmed example: "Ghee" for each dosha:

| Food | Dosha | Row | Effect |
|---|---|---|---|
| Ghee | Kapha | 648 | Aggravates |
| Ghee | Kapha | 649 | Pacifies |
| Ghee | Pitta | 3148 | Aggravates |
| Ghee | Pitta | 3149 | Neutral |
| Ghee | Pitta | 3150 | Pacifies |
| Ghee | Vata | 5600 | Aggravates |
| Ghee | Vata | 5601 | Neutral |

The `DoshaRulesEngine` in `dosha_rules.py` returns the **first match found** — the result is order-dependent. The same food may score positively or negatively depending on CSV row order.

A `dedup_dosha_rules.py` script exists to fix this but it is unknown whether it has been run against the current production file.

### DS-002 — CRITICAL | Large Dataset Has Fabricated Macros
**File:** `Dataset/ayurvedic_food_dishes_dataset_large.csv`

Wildly inconsistent values for the same food across rows:

| Food | Row | Calories/100g | Correct Value |
|---|---|---|---|
| Rice | 2 | 152 kcal | ~130 kcal |
| White Rice | 111 | 470 kcal | ~130 kcal |
| Brown Rice | 134 | 228 kcal | ~216 kcal |
| Ghee | Multiple | 163 / 213 / 301 kcal | **884 kcal** (6x underreported) |
| Jasmine Rice | 16 | 95 kcal | ~130 kcal |
| Jasmine Rice | 153 | 102 kcal | |
| Jasmine Rice | 192 | **548 kcal** | |
| Pomegranate | — | **509 kcal** | **83 kcal** (6x inflated) |

This dataset is likely synthetically generated or crowd-sourced with minimal quality control.

### DS-003 — CRITICAL | Rice and Ghee Rasa/Virya Classified Incorrectly in Large Dataset
**File:** `Dataset/ayurvedic_food_dishes_dataset_large.csv` vs `Dataset/ayurveda_food_prototype_110.csv`

| Food | prototype_110 (team-curated) | large_dataset (Kaggle) | Classical Ayurveda |
|---|---|---|---|
| Rice (White) | Rasa: Madhura (Sweet) | Rasa: **Tikta (Bitter)** | Madhura — CONFLICT |
| Rice (White) | Virya: Sheeta (Cooling) | Virya: **Ushna (Hot)** | Sheeta — CONFLICT |
| Ghee | Rasa: Madhura | Rasa: **Amla (Sour)** | Madhura — CONFLICT |
| Ghee | Virya: Ushna | Virya: **Shita** | Ushna — CONFLICT |
| Basmati Rice | N/A | Rasa: **Tikta** | Madhura — CONFLICT |

Rice as Tikta/Ushna is a fundamental Ayurvedic error. Rice is universally classified as Madhura/Sheeta in all classical texts (Charaka Samhita, Sushruta Samhita, Ashtanga Hridayam).

### DS-004 — HIGH | real_ayurvedic_training_data.csv Labels Are numpy Random Floats
**File:** `backend/data/real_ayurvedic_training_data.csv`

Despite being called "real," this file is generated by `build_real_training_dataset.py` which hardcodes disease guidelines into Python dictionaries, then assigns scores via `np.random` (seed=42). The labels (75.9, 82.2, 80.5, etc.) are random floats.

This is the training data for the XGBoost diet model — the dominant 48% weight component in food scoring. The model is trained on 581 food-condition pairs with R²≈0.004 (essentially no predictive power), consistent with random labels as training targets.

### DS-005 — HIGH | INDB Energy in kJ Not Converted to kcal
**Files:** `enrich_indb_nutrition.py`, `Dataset/Indian-Nutrient-Databank-INDB--main/INDB.xlsx`

INDB uses `enerc` column in kJ (1 kJ ≈ 0.239 kcal). Example: Amaranth = 1490 kJ (= ~356 kcal). USDA uses kcal exclusively. The enrichment script maps `enerc` to the `calories` column without applying a conversion factor. This results in calorie values 4.18x inflated for any food sourced from INDB (e.g., Amaranth appears as 1490 "calories" instead of 356 kcal).

### DS-006 — HIGH | No Food ID Cross-Reference — All Joins Are Fuzzy String Matching
**Files:** All enrichment scripts

No cross-dataset food ID mapping exists:
- USDA.csv: integer IDs (1001, 1002...)
- FoodData Central: `fdc_id` integers (1105904...)
- ABBREV: `NDB_No` with leading zeros (01001)
- `foods_enriched.csv`: UUID4 strings
- `dosha_food_rules.csv`: food names only (no ID)
- canonicalization/: SQLite sequences (F000001 format) — never connected

All cross-dataset joins use `SequenceMatcher` (difflib) fuzzy string matching. This means matches are probabilistic — "Ghee" correctly matches "Clarified Butter (Ghee)" but "Mung Dal" may match "Mung Bean Soup" or fail entirely.

### DS-007 — HIGH | dosha_food_rules.csv Has No Provenance Column
**File:** `backend/data/dosha_food_rules.csv`

Built by sequential runs of multiple scripts from multiple sources (`enrich_dosha_rules.py` → `load_large_food_dataset.py` → sync scripts). No source column tracks which row came from which source. It is impossible to audit or remove rows from a specific source.

Sources include data from `New folder/` reference projects (competing implementations) whose quality is unknown.

---

## 3. CONFLICT MATRIX

### Rasa/Virya Conflicts

| Food | prototype_110 Rasa | large_dataset Rasa | Classical Ayurveda | Conflict |
|---|---|---|---|---|
| White Rice | Madhura (Sweet) | **Tikta (Bitter)** | Madhura | CRITICAL |
| Ghee | Madhura | **Amla (Sour)** | Madhura | CRITICAL |
| Basmati Rice | N/A | **Tikta** | Madhura | CRITICAL |
| Pomegranate | N/A | **Lavana (Salty)** | Kashaya/Madhura | CRITICAL |

| Food | prototype_110 Virya | large_dataset Virya | Classical | Conflict |
|---|---|---|---|---|
| White Rice | Sheeta (Cooling) | **Ushna (Hot)** | Sheeta | CRITICAL |
| Ghee | Ushna | Ushna / **Shita** | Ushna | Partial |

### Dosha Effect Conflicts (in dosha_food_rules.csv)

| Food | Dosha | Conflicting Effects |
|---|---|---|
| Ghee | Vata | Aggravates + Neutral |
| Ghee | Pitta | Aggravates + Neutral + Pacifies |
| Ghee | Kapha | Aggravates + Pacifies |
| Black Pepper | Vata | Aggravates (KG) vs Pacifies (ML training data) |
| Turmeric | Kapha | Reduces + Aggravates (fixed by `fix_kg_conflicts.py` but re-created on re-ingest) |

---

## 4. PROVENANCE CHAINS

### Chain 1: Production Food Rules (active in diet engine)
```
Dr. Joshi PDFs (Marathi, Dataset/by Dr. Joshi Sir/)
   → manual encoding in build_real_training_dataset.py (Python dicts)
   → backend/data/real_ayurvedic_training_data.csv (581 rows, numpy random labels)
   → build_xgboost_with_real_data.py
   → xgboost_diet_model_realdata_20260326_184212.pkl  ← 48% weight in scorer

ayurveda_food_prototype_110.csv + New folder/ reference projects
   → enrich_dosha_rules.py
   → dosha_food_rules.csv (with 833+ contradictions)
   → dosha_rules.py (DoshaRulesEngine)  ← 12% weight in scorer

ayurvedic_food_dishes_dataset_large.csv (fabricated macros)
   → load_large_food_dataset.py
   → dosha_food_rules.csv (appended, adding contradictions)
   → pathya_apathya_rules.csv (appended)
```

### Chain 2: Nutrient Data (8% weight in scorer)
```
USDA.csv (SR Legacy) + INDB.xlsx (kJ not converted) + ifct2017_compositions.csv
   → enrich_food_nutrition.py / enrich_indb_nutrition.py
   → foods_enriched.csv
   → Food model in Supabase DB (via SQLAlchemy)
   → scorer.py nutrient component
```

### Chain 3: Prakriti Model
```
Prakriti200.csv (200 patients) + Doshas for Vata Pitta and Kapha.csv (5,000 rows)
   → backend/app/ml/train.py
   → prakriti_xgb.pkl (active, older)
   → prakriti_xgb_v2.pkl (unused, 84.3% CV accuracy)
   → backend/app/ml/prakriti_model.py (active)
```

### Chain 4: Knowledge Graph
```
herb.json (web-scraped) → merge_herbs.py → herbs_merged.json → Neo4j
AyurKOSH Dataset.xlsx → load_ayurkosh_neo4j.py → Neo4j (unused by KGService)
dosha_food_rules.csv → sync_dosha_rules.py → Neo4j
init_kg.py (25 foods hardcoded, Title Case) → Neo4j (naming conflict with other loaders)
```

---

## 5. DATASETS USED IN PRODUCTION vs. ORPHANED

| Dataset | Production Use | Scorer Weight |
|---|---|---|
| `dosha_food_rules.csv` | YES — DoshaRulesEngine | 12% (dosha_rule) |
| `real_ayurvedic_training_data.csv` (trained XGBoost) | YES — XGBoost diet model | 48% (ml_model) |
| `ayurvedic_properties.csv` | YES — rasa/virya/vipaka lookup | 8% (taste_dosha) |
| `foods_enriched.csv` | YES — Food DB source | 8% (nutrient) |
| `pathya_apathya_rules.csv` | YES — PathyaEngine | 8% (pathya_apathya) |
| `dosha_diet_templates.csv` | YES — meal templates | meal structure |
| `dosha_taste_rules.csv` | YES — taste-dosha matrix | 8% (taste_dosha) |
| `nutrient_standards.json` | YES — scoring targets | nutrient scoring |
| `herbs_merged.json` | YES — KG seeding | 10% (kg, ~0.064 actual) |
| `prakriti_xgb.pkl` | YES — prakriti assessment | primary diagnosis |
| USDA FoodData Central (food.csv, food_nutrient.csv) | SCRIPTS ONLY — not runtime | enrichment |
| INDB.xlsx | SCRIPTS ONLY | enrichment |
| AyurGenixAI Dataset | REFERENCE ONLY | not directly used |
| Dr. Joshi PDFs | SCRIPTS ONLY — manually encoded | training data source |
| TASTEset.csv | **NOT USED** | irrelevant (cocktail NLP) |
| epi_r.csv | **NOT USED** | no production reference |
| RAW_recipes.csv | **NOT USED** | no production reference |
| byt5-purvashraya Sanskrit corpus | **NOT USED** | no pipeline integration |
| RWMF datasets | **NOT USED** | no pipeline integration |
| AyurKOSH (non-food nodes) | KG only — unused by KGService | AyurKOSH knowledge wasted |

---

## 6. MULTILINGUAL ISSUES

1. **Rasa terms**: Mixed Sanskrit/English across datasets.
   - `ayurveda_food_prototype_110.csv`: Pure Sanskrit ("Madhura", "Sheeta")
   - `ayurvedic_food_dishes_dataset_large.csv`: Hybrid ("Madhura (Sweet)", "Sheeta (Cold)")
   - `dosha_taste_rules.csv`: English only ("Sweet", "Sour")
   - No universal normalization at intake

2. **Prakriti200.csv columns**: Bilingual English/Hindi (e.g., `"Q1. Body Size (शरीर का आकार)"`) — non-standard column names complicate programmatic parsing

3. **Dr. Joshi PDFs**: All in Marathi script. `extract_diet_data_from_pdfs.py` uses English keyword scanning on PDFs — cannot read Marathi text, misses most content

4. **AyurGenixAI**: Three languages per disease entry (Hindi Name, Marathi Name, English) — only English fields used in scripts

---

## 7. FOOD ID CONSISTENCY

IDs are NOT consistent across datasets:
- USDA.csv: integer IDs (1001...)
- FoodData Central: `fdc_id` integers (1105904...)
- ABBREV: `NDB_No` with leading zeros (01001)
- `foods_enriched.csv`: UUID4 strings
- `dosha_food_rules.csv`: food names only (no ID)
- canonicalization/: F000001 scheme — never connected to any dataset

**No cross-dataset food ID mapping exists anywhere in the codebase.**

---

## SUMMARY

| ID | Severity | Finding | File(s) |
|---|---|---|---|
| DS-001 | CRITICAL | `dosha_food_rules.csv` has 833+ contradictory Aggravates+Pacifies rows | `backend/data/dosha_food_rules.csv` |
| DS-002 | CRITICAL | Large dataset has fabricated macros (Ghee: 163–301 kcal vs actual 884; Pomegranate: 509 kcal) | `Dataset/ayurvedic_food_dishes_dataset_large.csv` |
| DS-003 | CRITICAL | Rice classified Tikta/Ushna in large dataset (should be Madhura/Sheeta) | `Dataset/ayurvedic_food_dishes_dataset_large.csv` |
| DS-004 | HIGH | `real_ayurvedic_training_data.csv` labels are numpy random floats, not real clinical scores | `backend/data/real_ayurvedic_training_data.csv` |
| DS-005 | HIGH | INDB energy in kJ not converted to kcal — Indian food calories 4.18x inflated | `enrich_indb_nutrition.py` |
| DS-006 | HIGH | No food ID cross-reference — all joins are fuzzy string matching | All enrichment scripts |
| DS-007 | HIGH | `dosha_food_rules.csv` has no provenance column — cannot audit by source | `backend/data/dosha_food_rules.csv` |
| DS-008 | HIGH | AyurGenixAI clinical claims unvalidated — no citation trail | `Dataset/AyurGenixAI_Dataset/` |
| DS-009 | MEDIUM | Duplicate files: AyurKOSH, Prakriti200, large CSV across multiple directories | Multiple |
| DS-010 | MEDIUM | TASTEset.csv, epi_r.csv, RAW_recipes.csv stored but never used (~3GB) | `Dataset/` |
| DS-011 | MEDIUM | byt5-purvashraya Sanskrit Samhita corpus not integrated into any pipeline | `Dataset/byt5-purvashraya/` |
| DS-012 | MEDIUM | `New folder/` reference project data used as hidden source in `enrich_dosha_rules.py` | `New folder/` |
| DS-013 | MEDIUM | Rasa/Virya term format inconsistent across all Ayurvedic datasets | Multiple |
| DS-014 | LOW | RWMF `Prakriti200.csv` filename collision (different content from root `Dataset/Prakriti200.csv`) | `Dataset/RWMF/` |

# RasaCare Dataset Trust Hierarchy
## Biomedical Data Governance Specification — Stage 2
**Version:** 1.0.0  
**Status:** AUTHORITATIVE  
**Date:** 2026-05-16  
**Scope:** All datasets ingested into any RasaCare pipeline (diet generation, prakriti assessment, knowledge graph, ML training)  
**Grounded in:** `DATASET_FORENSICS_REPORT.md`, `CLINICAL_SAFETY_REPORT.md`, `backend/data/`, `DevDataset/`

---

## 1. Trust Tier Definitions

Every dataset field used in any RasaCare pipeline MUST carry a trust tier assignment. Pipelines MUST enforce tier-based filtering at ingestion time. No Tier 4 data SHALL ever reach a production model or recommendation endpoint.

---

### TIER 1 — Clinically Authoritative

**Definition:** Data produced by a government body, national health institution, or peer-reviewed publication, using standardized, reproducible methodology, with no fabrication evidence.

**Inclusion Criteria (ALL required):**
- Published by government agency, national institute, or accredited academic journal
- Methodology documented, standardized, independently reproducible
- No fabrication evidence detected
- Unit system consistent and documented
- Version/edition clearly identified

**Permitted Uses:** Primary source for nutritional values; ground truth for model evaluation; conflict resolution authority.

**Datasets:**
- USDA FoodData Central 2025 / SR Legacy (`USDA.csv`, `ABBREV.xlsx`)
- INDB — Indian Nutrient Databank, ICMR (`INDB.xlsx`) **after kJ→kcal conversion ONLY**
- IFCT 2017 — Indian Food Composition Tables, ICMR
- Prakriti200.csv — IEEE DataPort patient survey corpus

---

### TIER 2 — Academically Acceptable

**Definition:** Data from a published academic source with a citable DOI, ISBN, or verifiable institutional attribution. May require normalization. No fabrication evidence.

**Inclusion Criteria (ALL required):**
- Citable: has DOI, ISBN, conference proceedings ID, or named institutional author
- No fabrication evidence (no statistically impossible values, no uniform synthetic distributions)
- May require unit normalization, schema mapping, or transliteration normalization
- Source independently verifiable

**Permitted Uses:** Ayurvedic property fields where no Tier 1 source exists; training data labels ONLY after clinician validation; KG population with provenance tags.

**Datasets:**
- AyurKOSH Dataset (IEEE DataPort)
- Dr. Joshi PDFs (SHREEAROGYAM series, 16 Marathi clinical guides) — clinically authored by named Vaidya
- LLM-extracted outputs from Dr. Joshi PDFs: `joshi_pathya_apathya.csv`, `joshi_disease_rules.csv`, `joshi_dosha_rules.csv`, `joshi_prakriti_rules.csv`, `PathyaApathya_byJoshiSir.csv` — Tier 2 with LLM extraction confidence penalty
- AyurGenixAI Dataset (`AyurGenixAI_Dataset_2.xlsx/csv`) — **cited rows only**; uncited rows default to Tier 3
- Caraka Samhita scrape (`webscrap/pathya_apathya_rules_v2.csv`) — page-cited classical text
- byt5-purvashraya Sanskrit corpus — raw Samhita texts
- Ayurvedic Pharmacopoeia of India PDFs (Ministry of AYUSH)

---

### TIER 3 — Heuristic / Reference

**Definition:** Reference material with no confirmed fabrication, but lacking formal citation, peer review, or institutional authorship. MUST NOT be used as primary source for any production field.

**Permitted Uses:** Gap-filling for non-critical fields (display names, alternate names); candidate suggestions for clinician review; development/prototyping only.

**Datasets:**
- `ayurveda_food_prototype_110.csv` — team-curated, correct methodology, uncited
- `herb-database-main/herb.json` — web-scraped herb properties
- `my_project_2042_updated.csv` — competing implementation reference
- `indian_food.csv` — source unclear, no institutional attribution
- `nutrients_csvfile.csv` — source unclear
- `DOC-20260211-WA0011.docx` — unattributed document

---

### TIER 4 — Prohibited / Quarantined

**Definition:** Data with confirmed fabrication, fundamental domain errors, corrupted labels, zero domain relevance, or unresolved contradictions. MUST NOT be used as input to any production pipeline.

**Permitted Uses:** NONE in production. Historical archival only.

**Datasets — Permanently Quarantined:**
- `ayurvedic_food_dishes_dataset_large.csv` (both copies) — confirmed fabricated macros (Ghee: 163–301 kcal vs actual 884 kcal; Pomegranate: 509 kcal vs 83 kcal); fundamental Ayurvedic errors (Rice classified Tikta/Ushna)
- `TASTEset.csv` — cocktail NLP dataset, zero Ayurvedic content
- `epi_r.csv` — Epicurious recipes, zero Ayurvedic relevance

**Datasets — Conditionally Quarantined (may be promoted after remediation):**
- `dosha_food_rules.csv` (current `backend/data/` version) — 833+ Pacifies+Aggravates contradictions; no provenance column; PROHIBITED until `dosha_food_rules_v2.csv` is produced
- `real_ayurvedic_training_data.csv` (current) — ML training labels are `numpy.random.uniform(seed=42)` floats, not clinical scores; PROHIBITED for model training until real labels assigned

---

## 2. Dataset Classification Table

| Dataset | Tier | Fields It CAN Contribute | Fields It MUST NOT Contribute | Known Issues |
|---|---|---|---|---|
| USDA FoodData Central 2025 | 1 | energy_kcal, all macros/micros, food_name_en | rasa, virya, vipaka, dosha_effect | English names only; limited Indian food coverage |
| INDB.xlsx (raw) | **4** for energy field | — | energy_kcal (raw label contains kJ) | **MANDATORY**: convert energy: `energy_kcal = energy_kj / 4.184` before use |
| INDB.xlsx (post-conversion) | 1 | energy_kcal (converted), protein_g, fat_g, carbs_g | rasa, virya, vipaka | Energy unit mislabel |
| IFCT 2017 | 1 | energy_kcal, macros, micronutrients | rasa, virya, vipaka | PDF parsing required |
| Prakriti200.csv | 1 | prakriti_label, survey_responses | dosha_effect, food_ratings | Small N (200); self-reported |
| AyurKOSH Dataset | 2 | rasa, virya, vipaka, guna, dosha_effect, dravya_name | energy_kcal, macros | Multi-language; transliteration normalization needed |
| Dr. Joshi PDFs | 2 | pathya_food_list, apathya_food_list, disease_diet_rules | energy_kcal, macros | Marathi language; LLM extraction introduces -0.10 trust penalty |
| joshi_pathya_apathya.csv (LLM) | 2 | pathya_apathya_flag, disease_context, food_name_marathi | dosha_effect standalone | LLM hallucination risk; validate against PDF page citations |
| joshi_disease_rules.csv (LLM) | 2 | disease_diet_rule, food_name, rule_type | dosha_effect standalone | 1,358 rows; requires deduplication |
| PathyaApathya_byJoshiSir.csv | 2 | pathya_apathya_flag, disease_category | macronutrients | Entity name normalization needed |
| AyurGenixAI (cited rows) | 2 | dosha_effect (cited), rasa (cited) | energy_kcal, macros | Uncited rows are Tier 3 |
| AyurGenixAI (uncited rows) | 3 | food_name reference | any production field | Default Tier 3 without citation |
| Caraka Samhita scrape | 2 | rasa, virya, vipaka, dosha_effect, classical_reference | energy_kcal, macros | Page citations must be verified |
| ayurveda_food_prototype_110.csv | 3 | rasa (validated), virya (validated) | energy_kcal, macros | Must be cross-validated before use |
| herb-database-main/ | 3 | herb_name (reference) | dosha_effect, clinical_indications | Web-scraped; no peer review |
| **ayurvedic_food_dishes_dataset_large.csv** | **4 — QUARANTINED** | **NONE** | **ALL FIELDS** | Fabricated macros; wrong Rasa/Virya |
| **dosha_food_rules.csv (current)** | **4 — CONDITIONAL** | NONE until v2 | ALL FIELDS | 833+ contradictions |
| **real_ayurvedic_training_data.csv (current)** | **4 — CONDITIONAL** | food_name (structural only) | score/label (random floats) | numpy.random.uniform labels |
| **TASTEset.csv** | **4 — PERMANENT** | **NONE** | **ALL FIELDS** | Wrong domain |
| **epi_r.csv** | **4 — PERMANENT** | **NONE** | **ALL FIELDS** | Wrong domain |

---

## 3. Field-Level Trust Rules (Key Cases)

### 3.1 INDB Energy Field — Critical Bug

```
Raw INDB column "energy_kcal" actually contains kJ values.
Ghee in INDB raw: ~3700 (kJ) — mistakenly used as kcal
Ghee actual kcal: 884 (= 3700 / 4.184)

REQUIRED PREPROCESSING:
  energy_kcal_corrected = raw_energy_column / 4.184

This conversion MUST be applied in backend/scripts/enrich_indb_nutrition.py before any
merge with USDA data or use in diet generation. Current script does NOT apply this
conversion — it is the D-03 item in REFACTOR_PRIORITY_MATRIX.md.
```

### 3.2 ayurvedic_food_dishes_dataset_large.csv — Evidence of Fabrication

| Food | Field | Dataset Value | USDA Actual | Deviation |
|---|---|---|---|---|
| Ghee | energy_kcal | 163–301 | 884 | 72–82% wrong |
| Pomegranate | energy_kcal | 509 | 83 | 513% wrong |
| Rice | rasa | Tikta | Madhura | Fundamentally wrong |
| Rice | virya | Ushna | Sheeta | Fundamentally wrong |

This dataset is the primary source of the 833+ contradictions in `dosha_food_rules.csv`.

### 3.3 real_ayurvedic_training_data.csv — Synthetic Labels

Verification: load the file and check `df['score'].describe()`. The distribution will be uniform between 5.5 and 96.4, consistent with `numpy.random.uniform(5.5, 96.4, n_samples, random_state=42)` or similar. Real clinical scores cluster around condition-specific thresholds, not uniform distributions.

---

## 4. Trust Score Formula

```
base = source_tier_base(highest_tier_source)
  Tier 1 → 0.90
  Tier 2 → 0.70
  Tier 3 → 0.40
  Tier 4 → 0.00  (OVERRIDE: return 0.0 immediately)

modifiers (additive):
  +0.05  if ≥2 independent Tier 1 sources agree
  +0.05  if value in both Caraka Samhita AND another Tier 2 source
  +0.10  if clinician_reviewed = true
  -0.05  if LLM extraction, confidence tag HIGH
  -0.10  if LLM extraction, confidence tag MEDIUM or untagged
  -0.15  if LLM extraction, confidence tag LOW
  -0.20  if ≥2 same-tier sources conflict
  -0.30  if cross-tier conflict, lower-tier source not discarded

trust_score = clamp(base + modifiers, 0.0, 1.0)

HARD OVERRIDES:
  - Any Tier 4 source contributes → trust_score = 0.00
  - Training label from random generator → trust_score = 0.00
  - Status = DISPUTED → trust_score = null (unresolvable)
```

### Trust Score Usage Thresholds

| Range | Production Use |
|---|---|
| 0.85–1.00 | ALLOWED in all recommendation pathways |
| 0.70–0.84 | ALLOWED; include confidence indicator |
| 0.50–0.69 | ALLOWED with disclaimer; flag for clinician review |
| 0.30–0.49 | Non-clinical contexts only |
| 0.00–0.29 | MUST NOT be used in recommendations |
| null (DISPUTED) | MUST NOT be used; excluded entirely |

---

## 5. Quarantine Protocol

### 5.1 Steps for ayurvedic_food_dishes_dataset_large.csv

1. Create evidence file: `DevDataset/quarantine/evidence/large_food_dataset_evidence.json`
2. Move files to `DevDataset/quarantine/datasets/` (read-only permissions)
3. Register in `backend/app/core/data_governance.py`:
   ```python
   QUARANTINED_DATASETS = [
       "ayurvedic_food_dishes_dataset_large.csv",
       "ayurvedic_food_dishes_dataset_large(1).csv",
       "TASTEset.csv",
       "epi_r.csv",
   ]
   ```
4. Scan and disable all pipeline references:
   ```bash
   grep -r "food_dishes_dataset_large" backend/ --include="*.py" -l
   ```
5. Known affected script: `backend/scripts/append_large_dataset.py` — add `raise QuarantineViolationError` at top

### 5.2 DataIngestionGuard (to implement)

```python
class DataIngestionGuard:
    def validate_source(self, filepath: str) -> None:
        filename = os.path.basename(filepath)
        if filename in QUARANTINED_DATASETS:
            raise QuarantineViolationError(
                f"BLOCKED: {filename} is quarantined. "
                f"See DevDataset/quarantine/evidence/ for details."
            )
```

All dataset-loading functions MUST call `DataIngestionGuard.validate_source()` before reading any CSV.

---

## 6. Conflict Priority Rules

### 6.1 Ayurvedic Properties (Rasa/Virya/Vipaka/Guna/Dosha Effect)

Priority order (1 = highest):
1. Caraka Samhita (page-cited)
2. Sushruta Samhita (page-cited)
3. Ashtanga Hridayam (page-cited)
4. Ayurvedic Pharmacopoeia of India (Ministry of AYUSH)
5. Dr. Joshi PDFs (SHREEAROGYAM, clinician-reviewed)
6. AyurKOSH Dataset
7. AyurGenixAI (cited rows only)
8. ayurveda_food_prototype_110.csv (cross-validated entries)
9. **PROHIBITED**: ayurvedic_food_dishes_dataset_large.csv

### 6.2 Nutritional Values

Priority order (1 = highest):
1. USDA FoodData Central 2025 — for any food present
2. INDB (post kJ→kcal conversion) — for Indian foods not in USDA
3. IFCT 2017 — for Indian foods not in USDA or INDB
4. If absent from all Tier 1 sources → `null` (DO NOT fabricate)
5. **PROHIBITED**: ayurvedic_food_dishes_dataset_large.csv, TASTEset.csv, epi_r.csv

### 6.3 Pathya / Apathya Classification

1. Dr. Joshi PDFs (LLM-extracted, HIGH confidence, clinician-reviewed)
2. Dr. Joshi PDFs (LLM-extracted, HIGH confidence, not reviewed)
3. AyurKOSH Dataset
4. AyurGenixAI (cited rows)
5. Caraka Samhita (when pathya/apathya context explicit)

---

## 7. Dataset Onboarding Checklist

Any dataset proposed for addition MUST pass ALL items before use.

**Source Verification:**
- [ ] Publisher identified (government / named institution / named academic author)
- [ ] DOI, ISBN, URL, or institutional document reference obtained and verified
- [ ] 10% sample cross-checked against the cited source
- [ ] No licensing restrictions for commercial health application use

**Fabrication Detection:**
- [ ] For energy fields: 20-food sample vs USDA; flag if any value deviates >50% from USDA median
- [ ] Protein+fat+carb+moisture+ash ≈ 100g (±10g) for representative sample
- [ ] For label fields: verify labels are not uniform random distributions
- [ ] 5 canonical foods (Rice, Ghee, Turmeric, Ginger, Milk) Rasa/Virya checked against Caraka Samhita

**Unit Consistency:**
- [ ] Unit system identified for ALL numeric fields
- [ ] Conversion factors documented
- [ ] Conversions validated on 10-food sample

**Conflict Impact Assessment:**
- [ ] Conflict detection run against all existing Tier 1 and Tier 2 datasets
- [ ] If new conflicts >10% of new rows: BLOCK until resolution plan documented

**Tier Assignment Approval:**
- [ ] Proposed tier documented with justification
- [ ] Second engineer review for Tier 1 or Tier 2 assignment
- [ ] Ayurvedic domain expert review if dataset contains clinical claims
- [ ] Added to Section 2 table before merging to main branch

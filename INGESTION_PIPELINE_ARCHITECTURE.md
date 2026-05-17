# INGESTION PIPELINE ARCHITECTURE — RasaCare
**Version:** 1.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Grounded in:** `EXTRACTION_LINEAGE_REPORT.md`, `backend/scripts/`, `backend/kg/`, `DevDataset/`, `DATASET_TRUST_HIERARCHY.md`, `CONFLICT_RESOLUTION_FRAMEWORK.md`

---

## 1. Current State — 4 Disconnected Pipelines

The audit identified 4 extraction pipelines that operate independently with no shared data model, canonical ID system, or conflict detection.

| Pipeline | Input | Output | Status | Primary Issue |
|---|---|---|---|---|
| **P1 — Academic Papers** | USDA.csv, INDB.xlsx, AyurGenixAI | Postgres `foods` table | Partially active | INDB energy in kJ, not kcal |
| **P2 — Dr. Joshi PDFs** | 16 Marathi PDFs (SHREEAROGYAM) | `DevDataset/.../llm_extracted_output/` CSVs | ORPHANED — never reaches production | 2,036-row corpus disconnected |
| **P3 — Caraka Web Scraping** | wisdomlib.org scrape | `webscrap/pathya_apathya_rules_v2.csv` | ORPHANED — never promoted to `backend/data/` | V2 CSV exists but not deployed |
| **P4 — Prakriti/ML** | Prakriti200.csv, various CSVs | XGBoost pkl models | Partially active | sklearn version mismatch; v2 model unused |

---

## 2. Target Architecture: Unified Ingestion Pipeline

All 4 pipelines MUST feed through a common ingestion layer that enforces:
1. Trust tier validation (block Tier 4 at entry)
2. Canonical ID resolution (via `CanonicalIDRegistry`)
3. Conflict detection (against existing data)
4. Provenance tagging (per `PROVENANCE_SPEC.md`)
5. Immutable audit logging (per `CONFLICT_RESOLUTION_FRAMEWORK.md` Section 6)

```
Source Documents
    │
    ▼
┌──────────────────────────────────────────────────────┐
│  INGESTION GATEWAY                                    │
│  • DataIngestionGuard.validate_source()               │
│  • Tier assignment verification                       │
│  • Schema validation                                  │
│  • Pipeline run registration                          │
└──────────────────┬───────────────────────────────────┘
                   │
    ┌──────────────┼──────────────┐
    ▼              ▼              ▼
┌────────┐   ┌──────────┐  ┌───────────┐
│  P1    │   │  P2      │  │  P3       │
│ Nutri- │   │  LLM     │  │  Classical│
│ tional │   │  Extrac- │  │  Text     │
│  Data  │   │  tion    │  │  Scrape   │
└───┬────┘   └────┬─────┘  └─────┬─────┘
    │              │               │
    └──────────────┼───────────────┘
                   │
    ┌──────────────▼───────────────────────────────────┐
    │  CANONICAL ENTITY RESOLVER                        │
    │  • normalize_name()                               │
    │  • CanonicalIDRegistry.lookup_or_create()         │
    │  • Alias registration                             │
    └──────────────┬───────────────────────────────────┘
                   │
    ┌──────────────▼───────────────────────────────────┐
    │  CONFLICT DETECTOR                                │
    │  • Check (canonical_id, field) against all existing│
    │  • Apply resolution rules                         │
    │  • Mark DISPUTED if unresolvable                  │
    │  • Write to conflict_audit_log.ndjson             │
    └──────────────┬───────────────────────────────────┘
                   │
    ┌──────────────▼───────────────────────────────────┐
    │  PROVENANCE TAGGER                                │
    │  • Attach ProvenanceRecord to each field           │
    │  • Calculate confidence per RELATION_CONFIDENCE_  │
    │    MODEL.md Section 3                             │
    └──────────────┬───────────────────────────────────┘
                   │
         ┌─────────┴─────────┐
         ▼                   ▼
    ┌─────────┐         ┌─────────┐
    │ Postgres│         │  Neo4j  │
    │  foods  │         │  KG V2  │
    │  herbs  │         │         │
    │ diseases│         │         │
    └─────────┘         └─────────┘
```

---

## 3. Pipeline P1 — Nutritional Data

### 3.1 Sources (in priority order)

1. USDA FoodData Central 2025 (`USDA.csv`, `ABBREV.xlsx`)
2. INDB (post-conversion: `INDB_converted.csv`)
3. IFCT 2017 (PDF-parsed)

### 3.2 Steps

```python
# backend/scripts/run_nutritional_pipeline.py

def run_nutritional_pipeline():
    registry = CanonicalIDRegistry(db_path="backend/data/canonical_ids.db")
    guard = DataIngestionGuard()
    
    # Step 1: Load USDA (Tier 1)
    guard.validate_source("USDA.csv")
    usda_df = pd.read_csv("DevDataset/.../USDA.csv")
    usda_df = normalize_usda_schema(usda_df)  # Rename columns to canonical schema
    
    # Step 2: Load and convert INDB (Tier 1 after conversion)
    guard.validate_source("INDB.xlsx")
    indb_df = pd.read_excel("DevDataset/.../INDB.xlsx")
    indb_df = apply_indb_energy_conversion(indb_df)
    # CRITICAL: energy_kj / 4.184 → energy_kcal (D-03 fix)
    
    # Step 3: Merge (USDA wins on conflict per CONFLICT_RESOLUTION_FRAMEWORK.md 3.2)
    merged = merge_nutritional_sources(usda_df, indb_df, priority="usda_primary")
    
    # Step 4: For each food, resolve canonical ID
    for _, row in merged.iterrows():
        canonical_id, was_created = registry.lookup_or_create(
            EntityType.FOOD, row["food_name"]
        )
        
        # Step 5: Write to Postgres with provenance
        upsert_food_record(canonical_id, row, source_tier=1,
                          evidence_level="peer_reviewed",
                          source_name="USDA FoodData Central 2025")
    
    # Step 6: Run conflict detection on any fields that changed
    run_conflict_detection(entity_type="Food", fields=["energy_kcal", "protein_g", "fat_g"])
    
    # Step 7: Log pipeline run
    log_pipeline_run("run_nutritional_pipeline", sources=["USDA.csv", "INDB.xlsx"])
```

### 3.3 INDB Energy Conversion (D-03)

```python
def apply_indb_energy_conversion(df: pd.DataFrame) -> pd.DataFrame:
    """Convert INDB energy from kJ to kcal. Critical bug fix."""
    # The INDB column is labeled "Energy(Kcal)" but contains kJ values
    if "Energy(Kcal)" in df.columns:
        # Validate the conversion is needed (median > 2000 → definitely kJ)
        median_val = df["Energy(Kcal)"].median()
        if median_val > 2000:
            df["energy_kcal"] = df["Energy(Kcal)"] / 4.184
            df["energy_kj_original"] = df["Energy(Kcal)"]  # Preserve original
            df = df.drop(columns=["Energy(Kcal)"])
        else:
            df["energy_kcal"] = df["Energy(Kcal)"]
    return df
```

---

## 4. Pipeline P2 — LLM Extraction (Dr. Joshi PDFs)

This pipeline connects the orphaned 2,036-row Joshi corpus to production.

### 4.1 Input Files

```
DevDataset/.../llm_extracted_output/
    joshi_pathya_apathya.csv     (2,036 rows — pathya/apathya rules)
    joshi_disease_rules.csv      (1,358 rows — disease-specific rules)
    joshi_dosha_rules.csv        (variable — dosha effects)
    joshi_prakriti_rules.csv     (variable — prakriti recommendations)
    PathyaApathya_byJoshiSir.csv (variable — structured rules)
```

### 4.2 Steps

```python
# backend/scripts/run_joshi_pipeline.py

def run_joshi_pipeline():
    registry = CanonicalIDRegistry(db_path="backend/data/canonical_ids.db")
    
    # Step 1: Load joshi_pathya_apathya.csv
    df = pd.read_csv("DevDataset/.../joshi_pathya_apathya.csv")
    # Schema: food_name, marathi_name, classification, condition, category, source, source_page, confidence
    
    # Step 2: Normalize English food names
    df["food_name_normalized"] = df["food_name"].apply(normalize_name)
    
    # Step 3: Transliterate Marathi names to IAST
    df["marathi_name_iast"] = df["marathi_name"].apply(devanagari_to_iast)
    
    # Step 4: Resolve canonical IDs (English first, then Marathi)
    resolved = []
    unmatched = []
    for _, row in df.iterrows():
        cid = registry.get_by_alias(row["food_name_normalized"])
        if cid is None and row["marathi_name_iast"]:
            cid = registry.get_by_alias(row["marathi_name_iast"])
        
        if cid is not None:
            # Register Marathi alias if new
            if row["marathi_name_iast"] and registry.get_by_alias(row["marathi_name_iast"]) is None:
                registry.register_alias(cid, row["marathi_name_iast"])
            resolved.append({**row.to_dict(), "canonical_id": cid})
        else:
            unmatched.append(row.to_dict())
    
    # Step 5: Log unmatched for manual review
    if unmatched:
        pd.DataFrame(unmatched).to_csv(
            "backend/data/audit/joshi_pipeline_unmatched.csv", index=False
        )
    
    # Step 6: Write pathya/apathya rules to production file
    rules_df = pd.DataFrame(resolved)
    write_pathya_apathya_rules(
        rules_df,
        output_path="backend/data/pathya_apathya_rules.csv",
        source_tier=2,
        evidence_level="expert_clinical",
        # Confidence = base 0.75 (expert_clinical) × LLM factor
        confidence_fn=lambda row: calculate_joshi_confidence(row["confidence"])
    )
    
    # Step 7: Update KG with pathya/apathya edges
    write_kg_edges(rules_df)

def calculate_joshi_confidence(raw_confidence: float) -> float:
    """Apply Dr. Joshi LLM extraction confidence model."""
    base = 0.75  # expert_clinical base
    if raw_confidence >= 0.8:
        adjustment = -0.05  # LLM HIGH: -0.05
    elif raw_confidence >= 0.5:
        adjustment = -0.15  # LLM MEDIUM: -0.15
    else:
        adjustment = -0.25  # LLM LOW: -0.25
    return max(0.0, base + adjustment)
```

---

## 5. Pipeline P3 — Classical Text Scrape

### 5.1 The V2 CSV Gap

`webscrap/pathya_apathya_rules_v2.csv` exists with 590+ rows from the Caraka Samhita scrape. It has NEVER been promoted to `backend/data/pathya_apathya_rules.csv`. The current production file has 77 rows.

### 5.2 Promotion Steps

```python
# backend/scripts/promote_caraka_v2.py

def promote_caraka_v2():
    registry = CanonicalIDRegistry(db_path="backend/data/canonical_ids.db")
    
    # Step 1: Load v2 CSV
    v2_df = pd.read_csv("webscrap/pathya_apathya_rules_v2.csv")
    
    # Step 2: Validate (no Tier 4 sources in this file)
    # Caraka scrape is Tier 2; no validation failure expected
    
    # Step 3: Assign canonical IDs
    v2_df["canonical_id"] = v2_df["food_name"].apply(
        lambda n: registry.lookup_or_create(EntityType.FOOD, n)[0]
    )
    
    # Step 4: Add provenance columns
    v2_df["source_tier"] = 2
    v2_df["evidence_level"] = "classical_text"
    v2_df["source_name"] = "Caraka Samhita (webscrap)"
    v2_df["confidence"] = 0.85  # classical_text base
    
    # Step 5: Run conflict detection against existing 77-row file
    existing_df = pd.read_csv("backend/data/pathya_apathya_rules.csv")
    conflicts = detect_pathya_conflicts(v2_df, existing_df)
    
    if conflicts:
        write_conflict_records(conflicts, conflict_type="PROP")
    
    # Step 6: Merge (v2 wins for matching entities if higher confidence)
    merged_df = merge_with_conflict_resolution(existing_df, v2_df)
    
    # Step 7: Write to backend/data/
    merged_df.to_csv("backend/data/pathya_apathya_rules.csv", index=False)
    
    log_pipeline_run("promote_caraka_v2", sources=["webscrap/pathya_apathya_rules_v2.csv"])
```

---

## 6. Pipeline P4 — Prakriti / ML

### 6.1 sklearn Version Mismatch Fix (M-01)

The models were pickled with sklearn 1.7.2 but the environment runs 1.8.0:

```python
# backend/scripts/retrain_xgboost_with_sklearn_180.py

def retrain_xgboost():
    import sklearn
    assert sklearn.__version__ >= "1.8.0", f"Need sklearn 1.8.0+, got {sklearn.__version__}"
    
    # Load training data (must not use Tier 4 sources)
    # real_ayurvedic_training_data.csv labels are RANDOM FLOATS — MUST NOT USE
    # Use Dr. Joshi-derived training data instead
    df = pd.read_csv("backend/data/joshi_training_data_clean.csv")
    
    X = prepare_features(df)
    y = prepare_labels(df)  # Real clinical labels, not random floats
    
    # Train and save with current sklearn version
    model = XGBRegressor(n_estimators=500, random_state=42)
    model.fit(X, y)
    
    joblib.dump(model, "backend/models/xgboost_diet_model_sklearn180.pkl")
    
    # Save version metadata alongside the model
    metadata = {
        "sklearn_version": sklearn.__version__,
        "trained_at": datetime.utcnow().isoformat(),
        "training_rows": len(df),
        "features": list(X.columns)
    }
    with open("backend/models/xgboost_diet_model_sklearn180_metadata.json", "w") as f:
        json.dump(metadata, f)
```

### 6.2 Activate prakriti_xgb_v2.pkl (M-02)

```python
# backend/app/ml/inference.py — change model path

# Current (broken):
MODEL_PATH = "backend/models/prakriti_xgb.pkl"

# Fix:
MODEL_PATH = "backend/models/prakriti_xgb_v2.pkl"  # CV 84.3% vs v1's lower accuracy
```

The v2 model at `backend/models/prakriti_xgb_v2.pkl` exists and has better cross-validation accuracy (84.3%). It is not being used only because the path was never updated in `inference.py`.

---

## 7. Orchestration: Full Pipeline Run Order

When setting up a new environment or running a full data refresh, execute pipelines in this order:

```bash
# Phase 0: Backups
neo4j-admin dump --database=neo4j --to=backups/neo4j_$(date +%Y%m%d).dump
cp backend/data/canonical_ids.db backups/canonical_ids_$(date +%Y%m%d).db

# Phase 1: Seed alias registry (MUST run before any pipeline)
python backend/scripts/seed_alias_registry.py

# Phase 2: Quarantine Tier 4 datasets
python backend/scripts/quarantine_tier4_datasets.py

# Phase 3: Resolve dosha conflicts (produces dosha_food_rules_v2.csv)
python backend/scripts/dedup_dosha_rules.py
python backend/scripts/validate_dosha_rules_v2.py

# Phase 4: Nutritional data pipeline
python backend/scripts/run_nutritional_pipeline.py

# Phase 5: Promote Caraka V2 CSV
python backend/scripts/promote_caraka_v2.py

# Phase 6: Joshi LLM extraction integration
python backend/scripts/run_joshi_pipeline.py

# Phase 7: KG V2 migration (init with V2 schema)
python backend/scripts/init_kg.py --schema v2

# Phase 8: Assign canonical IDs to all KG nodes
python backend/scripts/migrate_assign_canonical_ids.py

# Phase 9: Post-migration conflict detection
python backend/scripts/fix_kg_conflicts.py

# Phase 10: ML model retrain (if needed)
python backend/scripts/retrain_xgboost_with_sklearn_180.py

# Phase 11: Validation
python backend/scripts/validate_canonical_consistency.py
python backend/evaluate_diet_model.py --all-profiles
```

---

## 8. Scripts to Create / Modify

| Action | Script | Priority |
|---|---|---|
| **Create** | `backend/scripts/seed_alias_registry.py` | Week 1 |
| **Create** | `backend/scripts/quarantine_tier4_datasets.py` | Week 1 |
| **Create** | `backend/scripts/run_nutritional_pipeline.py` | Week 2 |
| **Create** | `backend/scripts/run_joshi_pipeline.py` | Week 2 |
| **Create** | `backend/scripts/promote_caraka_v2.py` | Week 2 |
| **Create** | `backend/scripts/migrate_assign_canonical_ids.py` | Week 2 |
| **Create** | `backend/scripts/retrain_xgboost_with_sklearn_180.py` | Week 3 |
| **Create** | `backend/scripts/validate_canonical_consistency.py` | Week 2 |
| **Modify** | `backend/scripts/enrich_indb_nutrition.py` — add kJ→kcal conversion | Week 1 |
| **Modify** | `backend/scripts/init_kg.py` — add `:Entity` base label, canonical_id, V2 constraints | Week 2 |
| **Modify** | `backend/kg/neo4j_writer.py` — named relationship types, provenance properties | Week 2 |
| **Modify** | `backend/app/ml/inference.py:MODEL_PATH` — switch to prakriti_xgb_v2.pkl | Week 1 (2 lines) |
| **Modify** | `backend/scripts/dedup_dosha_rules.py` — integrate conflict audit log output | Week 1 |
| **Disable** | `backend/scripts/append_large_dataset.py` — add QuarantineViolationError | Week 1 |

---

## 9. Validation Criteria — Pipeline Complete

The ingestion pipeline is considered complete when ALL of the following are true:

1. `python backend/scripts/validate_canonical_consistency.py` exits 0 with zero failures
2. `dosha_food_rules_v2.csv` exists; zero non-DISPUTED contradictions
3. KG has ≥1,000 food nodes; all have `canonical_id` property
4. KG alias coverage test: ≥70% of test food names resolve via alias lookup
5. INDB energy conversion: `SELECT AVG(energy_kcal) FROM foods WHERE source='indb'` returns value in 50–900 range (not 200–4000 kJ range)
6. Prakriti v2 model active: `backend/app/ml/inference.py` references `prakriti_xgb_v2.pkl`
7. XGBoost model repackaged: no sklearn version warning on inference
8. `python backend/evaluate_diet_model.py --all-profiles` produces composite score ≥ 0.4 with non-zero KG component
9. `backend/data/audit/pipeline_runs.ndjson` has run entries for all Phase 1–10 scripts
10. Zero Tier 4 imports: `grep -r "food_dishes_dataset_large\|TASTEset\|epi_r" backend/ --include="*.py"` returns empty

# CANONICAL ETL PIPELINE — RasaCare
**Version:** 1.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Stage:** 3 — Canonical ETL Reconstruction  

---

## 1. Overview

The Canonical ETL Pipeline replaces the four disconnected ingestion scripts that currently operate independently with no canonical entity deduplication, no conflict detection, and no clinical safety gate.

**Before:** 4 isolated pipelines → fuzzy string joins → 833+ dosha conflicts → ~10% KG hit rate  
**After:** 1 deterministic DAG → canonical ID resolution → conflict arbitration → clinical filter → KG V2

The pipeline is implemented as `backend/etl/` — a standalone Python package that depends only on `backend/canonicalization/` (existing) and optional `neo4j` driver.

---

## 2. Package Structure

```
backend/etl/
├── __init__.py                  — Layer dependency documentation
├── MULTILINGUAL_NORMALIZER.py   — Layer 0: name normalization (8-step algorithm)
├── SOURCE_TRUST_SCORER.py       — Layer 0: tier-based confidence scoring
├── FOOD_ENTITY_RESOLVER.py      — Layer 1: alias → canonical_id resolution
├── DATASET_VALIDATION_ENGINE.py — Layer 1: quarantine + fabrication detection
├── PROVENANCE_ENRICHER.py       — Layer 1: ProvenanceRecord attachment
├── CONFLICT_RESOLVER.py         — Layer 2: contradiction detection + resolution
├── RULE_RECONCILIATION_ENGINE.py— Layer 3: Ayurvedic rule arbitration
├── CLINICAL_SAFETY_FILTER.py    — Layer 3: hard exclusion gate
├── KG_V2_INGESTOR.py            — Layer 4: Neo4j canonical writer (V2 schema)
└── PIPELINE_ORCHESTRATOR.py     — Layer 5: deterministic DAG runner
```

```
backend/etl/CANONICAL_ALIAS_REGISTRY.db — SQLite alias registry (auto-created)
```

---

## 3. Architecture

### 3.1 Layer Dependency Graph

```
CSV / Records Input
        │
        ▼
┌──────────────────────────────────────────┐
│ LAYER 0 — Trust & Normalization          │
│  MULTILINGUAL_NORMALIZER  ←  any input   │
│  SOURCE_TRUST_SCORER      ←  source name │
│  (no upstream ETL deps)                  │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│ LAYER 1 — Validation & Identity          │
│  DATASET_VALIDATION_ENGINE               │
│  FOOD_ENTITY_RESOLVER  ←  alias registry │
│  PROVENANCE_ENRICHER                     │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│ LAYER 2 — Conflict Resolution            │
│  CONFLICT_RESOLVER                       │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│ LAYER 3 — Domain Safety                  │
│  RULE_RECONCILIATION_ENGINE              │
│  CLINICAL_SAFETY_FILTER                  │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│ LAYER 4 — KG Ingestion                   │
│  KG_V2_INGESTOR → Neo4j                  │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│ LAYER 5 — Orchestration                  │
│  PIPELINE_ORCHESTRATOR (runs Layer 0-4)  │
│  Writes pipeline_runs.ndjson audit log   │
└──────────────────────────────────────────┘
```

### 3.2 Critical Design Constraints

1. **Quarantined datasets are hard-blocked before any row is read.** `DATASET_VALIDATION_ENGINE.py` checks `QUARANTINED_FILE_STEMS` and returns `ValidationStatus.BLOCKED` before opening the file. This is not configurable.

2. **Every record must have provenance before reaching Layer 2.** `PROVENANCE_ENRICHER.py` attaches `_provenance`, `_confidence`, and `_source_tier` to each row dict. Any record missing `_provenance` is rejected by `CONFLICT_RESOLVER.py`.

3. **MERGE semantics in KG.** `KG_V2_INGESTOR.py` uses `MERGE` (not `CREATE`) for all Neo4j writes, making the pipeline safe to re-run. Identical inputs produce identical KG state.

4. **Canonical IDs never derived from names.** `FOOD_ENTITY_RESOLVER.py` allocates IDs via the existing `backend/canonicalization/` package, which uses a per-entity-type sequence counter in SQLite WAL mode. IDs are stable across pipeline runs.

5. **DISPUTED edges write to KG but are excluded from recommendations.** A `PACIFIES` or `AGGRAVATES` edge where `disputed=True` is written to Neo4j with `confidence=0.0`. The recommendation scorer ignores edges where `disputed=True`.

---

## 4. Quarantined Datasets

The following datasets are **permanently blocked** from this pipeline:

| File | Reason | Status |
|------|--------|--------|
| `ayurvedic_food_dishes_dataset_large.csv` | Fabricated macros (Ghee 163 kcal vs actual 884; Pomegranate 509 kcal; Rice classified Tikta/Ushna) | QUARANTINED |
| `TASTEset.csv` | Unverified community data, no source citation | QUARANTINED |
| `epi_r.csv` | Irrelevant epidemiology data mixed with Ayurvedic labels | QUARANTINED |
| `real_ayurvedic_training_data.csv` | Labels are numpy.random floats, not real clinical data | QUARANTINED |
| `dosha_food_rules.csv` (original) | 833+ contradictory Aggravates+Pacifies rows for same (food, dosha) pairs | QUARANTINED |

**Replacement datasets:**
- `dosha_food_rules_v2.csv` — deduplicated using `CONFLICT_RESOLVER.py` → use this
- `INDB.csv` → requires kJ→kcal conversion (applied automatically by pipeline)

---

## 5. Multilingual Resolution

`MULTILINGUAL_NORMALIZER.py` implements an 8-step normalization producing lowercase ASCII from any input:

```
Input: "Haridra" | "हरिद्रा" | "Curcuma longa" | "HARIDRA"
  Step 1: Detect script → Devanagari? transliterate via indic_transliteration (or fallback table)
  Step 2: Lowercase
  Step 3: Strip parenthetical annotations
  Step 4: Unicode NFD decomposition
  Step 5: Strip combining characters (diacritics, vowel signs)
  Step 6: Encode ASCII, drop non-ASCII residuals
  Step 7: Remove trailing punctuation
  Step 8: Collapse internal whitespace
Output: "haridra" (all four inputs)
```

`FOOD_ENTITY_RESOLVER.py` uses this normalized key to look up the alias registry:

```python
"Ghee"              → normalize → "ghee"              → alias hit → F000001
"Go Ghrita"         → normalize → "go ghrita"         → alias hit → F000001
"ghee, clarified butter" → normalize → "ghee clarified butter" → alias hit → F000001
"घी"               → normalize → "ghi"               → alias hit → F000001 (after seed)
```

All aliases for F000001 are stored in `CANONICAL_ALIAS_REGISTRY.db` and in `canonical_aliases[]` on the Neo4j node.

---

## 6. Conflict Resolution

`CONFLICT_RESOLVER.py` resolves contradictions using a 4-strategy priority ladder:

| Priority | Strategy | Condition |
|----------|----------|-----------|
| 1 | `DEFER_TO_CLASSICAL` | Any source has `source_type = "classical_text"` |
| 2 | `DEFER_TO_HIGHER_TIER` | Sources have different tiers |
| 3 | `DEFER_TO_MAJORITY` | Same tier, majority agree |
| 4 | `MARK_DISPUTED` | Equal evidence, no resolution → `disputed=True` in KG |

All resolutions are written to `backend/data/audit/conflict_resolutions.ndjson`.

### 6.1 Dosha Food Rules Conflict Resolution

For `dosha_food_rules.csv` (833+ conflicts):

```python
from backend.etl.PIPELINE_ORCHESTRATOR import PipelineOrchestrator, PipelineConfig

orch = PipelineOrchestrator(neo4j_password="rasacare", dry_run=True)
report = orch.run(PipelineConfig(
    source_path=Path("backend/data/dosha_food_rules_v2.csv"),
    source_name="dosha_food_rules_v2",
    source_tier=2,
    entity_type="food",
    conflict_detection=True,
))
print(report.summary())
```

---

## 7. Provenance Model

Every edge in Neo4j V2 carries:

```cypher
(f:Entity:Food {canonical_id: "F000001"})
-[r:PACIFIES {
    confidence:           0.95,
    evidence_level:       "classical_text",
    source_tier:          2,
    source_ref:           "Charaka Samhita Sutrasthana 25.38",
    source_name:          "Charaka Samhita",
    chapter:              "Sutrasthana 25",
    sutra:                "25.38",
    extraction_method:    "classical_text",
    extraction_script:    "webscrap/scrape_caraka.py",
    clinician_verified:   false,
    ingested_at:          datetime("2026-05-16T10:00:00Z"),
    disputed:             false
}]->
(d:Entity:Dosha {canonical_name: "pitta"})
```

---

## 8. Clinical Safety Gate

`CLINICAL_SAFETY_FILTER.py` implements hard exclusions that cannot be overridden:

| Class | Condition | Example Exclusion |
|-------|-----------|-------------------|
| Drug-Food | warfarin | Grapefruit, cranberry |
| Drug-Food | MAOIs | Aged cheese, wine, beer |
| Allergen | celiac | Wheat, barley, rye |
| Condition | diabetes | Sugar, jaggery, maida |
| Condition | renal_failure | Banana, potato (high K+) |
| Population | pediatric_under_1 | Honey (botulism risk) |
| Population | pregnancy | Papaya, pineapple |

At dataset ingestion time, a neutral `PatientContext()` is used (no conditions → only universal hard blocks checked). Patient-specific filtering happens at recommendation time in the diet generator.

---

## 9. KG V2 Schema

`KG_V2_INGESTOR.py` writes using named relationship types, replacing the old generic `:RELATION {type: "PACIFIES"}`:

| V1 (old) | V2 (new) |
|----------|----------|
| `RELATION {type: "PACIFIES"}` | `:PACIFIES` |
| `RELATION {type: "AGGRAVATES"}` | `:AGGRAVATES` |
| `RELATION {type: "HAS_TASTE"}` | `:HAS_RASA` |
| `RELATION {type: "HAS_POTENCY"}` | `:HAS_VIRYA` |

V1→V2 migration Cypher is generated by `KGV2Ingestor.generate_v2_migration_cypher()`.

Node lookup now uses `canonical_id` + `canonical_aliases` array, never `toLower(name)` fuzzy match:

```cypher
-- V1 (broken — ~90% miss rate for USDA names vs classical names)
MATCH (f:Food) WHERE toLower(f.name) = toLower($food_name)

-- V2 (correct — any alias resolves to canonical entity)
MATCH (f:Entity:Food) WHERE f.canonical_id = $canonical_id
   OR $normalized_name IN f.canonical_aliases
```

---

## 10. Ordered Pipeline Run Sequence

Per `INGESTION_PIPELINE_ARCHITECTURE.md`, datasets must be ingested in this order:

| Phase | Dataset | Source | Action |
|-------|---------|--------|--------|
| 1 | `dosha_food_rules_v2.csv` | Tier 2 | Conflict-resolve + ingest |
| 2 | `INDB.csv` | Tier 1 | Apply kJ→kcal + ingest nutrients |
| 3 | `USDA FoodData Central` | Tier 1 | Ingest nutrients, fill gaps |
| 4 | AyurKOSH dataset | Tier 2 | Ingest Ayurvedic properties |
| 5 | `joshi_pathya_apathya.csv` | Tier 2 | Ingest LLM-extracted pathya/apathya |
| 6 | Caraka Samhita V2 CSV | Tier 2 | Promote webscrap output → ingested |
| 7 | `prakriti_xgb_v2.pkl` retrain | n/a | Retrain with sklearn 1.8.0 |

---

## 11. Audit Log Files

All pipeline activity is recorded:

| File | Contents |
|------|----------|
| `backend/data/audit/pipeline_runs.ndjson` | One record per `PipelineOrchestrator.run()` call |
| `backend/data/audit/conflict_resolutions.ndjson` | One record per conflict resolved or marked disputed |
| `backend/data/audit/clinical_safety_exclusions.ndjson` | One record per food excluded by clinical filter |

---

## 12. Validation Criteria for "Pipeline Complete"

The pipeline is considered complete when all 10 of the following are true:

1. `QUARANTINED_FILE_STEMS` datasets produce `BLOCKED` status — verified by test
2. `dosha_food_rules.csv` conflicts < 10 after conflict resolution (down from 833+)
3. "Ghee" and "ghee, clarified butter" resolve to the same `canonical_id` in alias registry
4. INDB energy values for Ghee = 884 kcal/100g (not 3698 kJ incorrectly labeled as kcal)
5. All KG edges have `source_tier` property (not null)
6. All KG edges have `confidence` ≥ 0.0 (disputed edges have `disputed=True`, `confidence=0.0`)
7. `pipeline_runs.ndjson` contains at least one SUCCESS record per source dataset
8. `KGService.score_food("ghee")` returns non-zero KG component (alias bridge works)
9. Zero records from `real_ayurvedic_training_data.csv` appear in Neo4j
10. All `ProvenanceRecord` objects for Tier 1/2 sources have at least one locator field set

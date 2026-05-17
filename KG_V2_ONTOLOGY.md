# KG V2 ONTOLOGY — RasaCare Knowledge Graph Schema
**Version:** 2.0  
**Date:** 2026-05-16  
**Status:** Implementation-Grade Specification  
**Supersedes:** `ONTOLOGY_SPEC.md` (declarative outline), `backend/scripts/init_kg.py` (V1 schema)  
**Grounded in:** `KG_AUDIT_REPORT.md`, `CLINICAL_SAFETY_REPORT.md`, `backend/app/services/kg_service.py`, `backend/scripts/init_kg.py`, `backend/kg/neo4j_writer.py`

---

## 1. V1 Problems This Schema Fixes

| V1 Problem | File | V2 Fix |
|---|---|---|
| Dual uniqueness constraint system — `init_kg.py` uses `:Food` label, `neo4j_writer.py` uses `:Entity` label | `init_kg.py:91-93`, `neo4j_writer.py:13-17` | Single `:Entity` base label on all nodes; subtype labels additive |
| Generic `:RELATION {type: "PACIFIES"}` edge — no confidence, no evidence | `neo4j_writer.py:178` | 22 named relationship types; all edges carry mandatory `confidence`, `evidence_level`, `source_tier` |
| Title Case canonical names — "Ghee" in KG vs "ghee, clarified butter" at runtime → 90% miss rate | `init_kg.py:251`, `kg_service.py:122` | `canonical_name` stored lowercase; `aliases` array stores all surface forms; lookup uses aliases |
| No canonical ID — KG nodes not linked to `backend/canonicalization/` system | All loaders | Every node carries `canonical_id` matching `F000001` / `H000001` / `D000001` format |
| Duplicate nodes on re-ingestion — conflicts re-introduced every run | `KG_AUDIT_REPORT.md KG-H3` | MERGE on `canonical_id` not name; `fix_kg_conflicts.py` integrated as post-ingest step |

---

## 2. Label Architecture

All nodes carry **two labels**: `:Entity` (base) + one subtype label.

```
:Entity:Food
:Entity:Herb
:Entity:Disease
:Entity:Dosha          — CV: 3 values
:Entity:Rasa           — CV: 6 values
:Entity:Virya          — CV: 2 values
:Entity:Vipaka         — CV: 3 values
:Entity:Guna           — CV: 20 values
:Entity:Dhatu          — CV: 7 values (Rasa, Rakta, Mamsa, Meda, Asthi, Majja, Shukra)
:Entity:Agni
:Entity:Prakriti
:Entity:Season         — CV: 6 values (Vasanta, Grishma, Varsha, Sharada, Hemanta, Shishira)
:Entity:DietTemplate
:Entity:Recipe
:Entity:Compound       — Ayurvedic formulation (e.g. Triphala, Chyawanprash)
```

"CV" = controlled vocabulary: nodes for these types are seeded once and never duplicated.

### Rationale for `:Entity` base label

`neo4j_writer.py` already uses `:Entity`. `init_kg.py` uses `:Food` only. The V1 inconsistency means `CREATE CONSTRAINT FOR (e:Entity) REQUIRE e.name IS UNIQUE` and `CREATE CONSTRAINT FOR (f:Food) REQUIRE f.name IS UNIQUE` can coexist on the same DB and enforce different sets. V2 drops the name-based constraint entirely (replaced by canonical_id).

---

## 3. Node Schema

### 3.1 `:Entity` — Base Properties (all nodes)

| Property | Type | Required | Description |
|---|---|---|---|
| `canonical_id` | String | **YES** | Format: `F000001`, `H000001`, `D000001`, etc. from canonicalization system |
| `canonical_name` | String | **YES** | Lowercase, ASCII-normalized (e.g. `"ghee"`, not `"Ghee"`) |
| `aliases` | String[] | **YES** | All known surface forms: `["ghee", "ghee clarified butter", "clarified butter", "go ghrita"]` |
| `source_tier` | Integer | **YES** | 1–4 per DATASET_TRUST_HIERARCHY.md |
| `ingested_at` | DateTime | **YES** | ISO 8601 UTC |
| `provenance_source` | String | **YES** | File or URL origin |
| `confidence` | Float | **YES** | 0.0–1.0 |
| `clinician_verified` | Boolean | **YES** | `false` default; set `true` only by clinical reviewer |

### 3.2 `:Entity:Food` — Additional Properties

| Property | Type | Required | Description |
|---|---|---|---|
| `rasa` | String[] | YES | Array of Rasa values (lowercase) |
| `virya` | String | YES | `"ushna"` or `"sheeta"` |
| `vipaka` | String | YES | `"madhura"`, `"amla"`, or `"katu"` |
| `guna` | String[] | YES | Array of Guna values |
| `dosha_effects` | Object | YES | `{"vata": -1.0, "pitta": 0.0, "kapha": 1.0}` (negative=pacifies, positive=aggravates) |
| `energy_kcal` | Float | NO | Must be from Tier 1/2 source; Ghee must be ≥800 kcal/100g |
| `protein_g` | Float | NO | Per 100g |
| `fat_g` | Float | NO | Per 100g |
| `carbohydrate_g` | Float | NO | Per 100g |
| `is_gluten_free` | Boolean | NO | Required by `ClinicalConstraintEngine._h_celiac` |
| `is_vegan` | Boolean | NO | Required by `ClinicalConstraintEngine._apply_dietary_preference` |
| `has_meat` | Boolean | NO | |
| `has_seafood` | Boolean | NO | |
| `has_egg` | Boolean | NO | |
| `is_jain_safe` | Boolean | NO | |
| `is_nightshade` | Boolean | NO | |
| `is_goitrogen` | Boolean | NO | Required by `ClinicalConstraintEngine._h_hypothyroid` |
| `is_abhishyandi` | Boolean | NO | Required by gout, NAFLD, amavata, hyperlipidemia handlers |
| `ama_forming` | Boolean | NO | Required by `ClinicalConstraintEngine._h_amavata` |
| `purine_content` | Float | NO | mg/100g — required by `ClinicalConstraintEngine._h_gout` |
| `oxalate_content` | Float | NO | mg/100g — required by kidney stone handler |
| `water` | Float | NO | g/100g — required by `scorer.py:308` |
| `indb_id` | String | NO | Cross-reference to INDB dataset |
| `usda_fdc_id` | String | NO | Cross-reference to USDA FoodData Central |

**Clinical note:** The `is_gluten_free`, `purine_content`, `is_goitrogen`, etc. fields are NOT currently present in `backend/app/models/food.py` — this is CS-002 from the clinical safety report. KG nodes should carry these fields even before the SQL model is updated, so the constraint engine can query the KG as a secondary source.

### 3.3 `:Entity:Herb` — Additional Properties

| Property | Type | Required | Description |
|---|---|---|---|
| `botanical_name` | String | YES | Binomial Latin name |
| `ayurvedic_name` | String | YES | Sanskrit canonical name |
| `rasa` | String[] | YES | |
| `virya` | String | YES | |
| `vipaka` | String | YES | |
| `guna` | String[] | YES | |
| `prabhava` | String | NO | Special potency not explained by taste/virya |
| `therapeutic_actions` | String[] | NO | |
| `ayurkosh_id` | String | NO | Cross-reference to AyurKOSH compound DB |

### 3.4 `:Entity:Disease` — Additional Properties

| Property | Type | Required | Description |
|---|---|---|---|
| `icd10_code` | String | NO | International classification code |
| `ayurvedic_name` | String | YES | Sanskrit name (e.g. `"madhumeha"` for diabetes) |
| `dosha_associations` | String[] | YES | Primary aggravated doshas |
| `symptoms` | String[] | NO | |
| `contraindicated_foods` | String[] | NO | Canonical IDs of hard-excluded foods |

### 3.5 Controlled-Vocabulary Nodes

These are seeded once; no new nodes created after initial seed.

**Dosha** (3): `vata`, `pitta`, `kapha`  
**Rasa** (6): `madhura`, `amla`, `lavana`, `katu`, `tikta`, `kashaya`  
**Virya** (2): `ushna`, `sheeta`  
**Vipaka** (3): `madhura`, `amla`, `katu`  
**Guna** (20): `guru`, `laghu`, `snigdha`, `ruksha`, `ushna`, `sheeta`, `manda`, `tikshna`, `sthira`, `sara`, `mridu`, `kathina`, `vishada`, `picchila`, `slakshna`, `khara`, `suksma`, `sthula`, `sandra`, `drava`  
**Dhatu** (7): `rasa`, `rakta`, `mamsa`, `meda`, `asthi`, `majja`, `shukra`  
**Season** (6): `vasanta`, `grishma`, `varsha`, `sharada`, `hemanta`, `shishira`

---

## 4. Relationship Schema — 22 Named Types

All V1 generic `:RELATION {type: "..."}` edges are replaced with named relationship types. All edges carry **mandatory properties**.

### 4.1 Mandatory Edge Properties (all relationship types)

| Property | Type | Required | Description |
|---|---|---|---|
| `confidence` | Float | **YES** | 0.0–1.0 per RELATION_CONFIDENCE_MODEL.md |
| `evidence_level` | String | **YES** | `"classical_text"`, `"peer_reviewed"`, `"expert_clinical"`, `"curated_dataset"`, `"ml_extracted"`, `"heuristic"` |
| `source_tier` | Integer | **YES** | 1–4; matches source dataset tier |
| `source_ref` | String | **YES** | Citation: `"Charaka Samhita Sutrasthana 25.38"` or filename + row |
| `clinician_verified` | Boolean | **YES** | `false` default |
| `ingested_at` | DateTime | **YES** | ISO 8601 UTC |
| `disputed` | Boolean | **YES** | `true` when a contradicting edge exists with similar confidence |

### 4.2 Dosha-Effect Relationships

| Relationship | Source | Target | Notes |
|---|---|---|---|
| `PACIFIES` | Food, Herb | Dosha | Reduces dosha aggravation |
| `AGGRAVATES` | Food, Herb | Dosha | Increases dosha imbalance |
| `NEUTRAL_FOR` | Food, Herb | Dosha | No significant effect |

Additional optional properties: `magnitude` (Float, 0–1.0), `context` (String, e.g. `"when consumed in excess"`)

### 4.3 Taste/Property Relationships

| Relationship | Source | Target | Notes |
|---|---|---|---|
| `HAS_RASA` | Food, Herb | Rasa | Primary taste; multiple allowed |
| `HAS_VIRYA` | Food, Herb | Virya | One per food |
| `HAS_VIPAKA` | Food, Herb | Vipaka | One per food |
| `HAS_GUNA` | Food, Herb | Guna | Multiple allowed |
| `NOURISHES` | Food, Herb | Dhatu | Tissue nourished |

### 4.4 Clinical Relationships

| Relationship | Source | Target | Notes |
|---|---|---|---|
| `BENEFICIAL_FOR` | Food, Herb | Disease | Therapeutic; requires clinical evidence |
| `CONTRAINDICATED_FOR` | Food, Herb | Disease | Hard exclusion; requires clinical evidence |
| `PATHYA` | Food | Disease | Classical "suitable food" per Samhita |
| `APATHYA` | Food | Disease | Classical "unsuitable food" per Samhita |
| `VIRUDDHA_WITH` | Food | Food | Incompatible food pair per Viruddha Ahara rules |

Additional `VIRUDDHA_WITH` properties: `incompatibility_type` (String: `"samyoga"`, `"krama"`, `"desha"`, `"kala"`, `"matra"`), `classical_reference` (String)

### 4.5 Compound/Formulation Relationships

| Relationship | Source | Target | Notes |
|---|---|---|---|
| `CONTAINS` | Compound, Recipe | Food, Herb | Ingredient membership |
| `INDICATED_FOR` | Compound | Disease | Traditional indication |
| `CONTRAINDICATED_WITH` | Compound | Compound, Food, Herb | Drug-formulation interactions |

### 4.6 Seasonal/Contextual Relationships

| Relationship | Source | Target | Notes |
|---|---|---|---|
| `RECOMMENDED_IN` | Food, DietTemplate | Season | Seasonal recommendation |
| `AVOIDED_IN` | Food | Season | Seasonal contraindication |

### 4.7 Provenance Relationships

| Relationship | Source | Target | Notes |
|---|---|---|---|
| `EXTRACTED_FROM` | Food, Herb, Disease, (any entity) | Document node | Links KG node to source document |
| `ALIAS_OF` | Entity | Entity | Canonical name consolidation |

---

## 5. Constraints

### 5.1 Uniqueness (replace all V1 constraints)

```cypher
-- Drop V1 constraints before applying these
CREATE CONSTRAINT entity_canonical_id IF NOT EXISTS
  FOR (e:Entity) REQUIRE e.canonical_id IS UNIQUE;

-- NOT a name constraint — names can collide across languages/aliases
```

**No name-based uniqueness constraint.** The V1 `REQUIRE f.name IS UNIQUE` and `REQUIRE e.name IS UNIQUE` must both be dropped. Identity is `canonical_id` only.

### 5.2 Existence (property presence)

```cypher
CREATE CONSTRAINT entity_canonical_name IF NOT EXISTS
  FOR (e:Entity) REQUIRE e.canonical_name IS NOT NULL;

CREATE CONSTRAINT entity_source_tier IF NOT EXISTS
  FOR (e:Entity) REQUIRE e.source_tier IS NOT NULL;

CREATE CONSTRAINT entity_confidence IF NOT EXISTS
  FOR (e:Entity) REQUIRE e.confidence IS NOT NULL;
```

### 5.3 Edge Property Existence

```cypher
-- Apply to each named relationship type
CREATE CONSTRAINT rel_confidence IF NOT EXISTS
  FOR ()-[r:PACIFIES]-() REQUIRE r.confidence IS NOT NULL;
-- Repeat for AGGRAVATES, NEUTRAL_FOR, HAS_RASA, BENEFICIAL_FOR, CONTRAINDICATED_FOR, PATHYA, APATHYA, VIRUDDHA_WITH
```

---

## 6. Indexes

```cypher
CREATE INDEX entity_aliases IF NOT EXISTS FOR (e:Entity) ON (e.aliases);
CREATE INDEX food_canonical_id IF NOT EXISTS FOR (e:Entity:Food) ON (e.canonical_id);
CREATE INDEX herb_canonical_id IF NOT EXISTS FOR (e:Entity:Herb) ON (e.canonical_id);
CREATE INDEX disease_icd10 IF NOT EXISTS FOR (e:Entity:Disease) ON (e.icd10_code);
CREATE INDEX food_source_tier IF NOT EXISTS FOR (e:Entity:Food) ON (e.source_tier);
```

---

## 7. Lookup Pattern (fixes KG naming mismatch)

The V1 `KGService.score_food()` at `backend/app/services/kg_service.py:122` uses:
```cypher
MATCH (f:Food) WHERE toLower(f.name) = toLower($food)
```
This produces ~90% miss rate because runtime passes `"ghee, clarified butter"` while KG stores `"Ghee"`.

**V2 lookup pattern:**
```cypher
MATCH (e:Entity:Food)
WHERE $food_name IN e.aliases OR toLower(e.canonical_name) = toLower($food_name)
WITH e
MATCH (e)-[r:PACIFIES|AGGRAVATES|NEUTRAL_FOR]->(d:Entity:Dosha)
RETURN e.canonical_id, e.canonical_name, type(r) as effect, d.canonical_name as dosha,
       r.confidence, r.evidence_level, r.disputed
ORDER BY r.confidence DESC
```

This matches any alias. The aliases array for Ghee would contain: `["ghee", "ghee clarified butter", "clarified butter", "go ghrita", "grita", "ghritam", "ghee, clarified butter"]`.

---

## 8. V1 → V2 Migration Steps (idempotent)

Run in order. Each step is safe to re-run.

### Step 1 — Backup

```bash
neo4j-admin dump --database=neo4j --to=/backup/rasacare_v1_$(date +%Y%m%d).dump
```

### Step 2 — Drop V1 Constraints

```cypher
DROP CONSTRAINT food_name_unique IF EXISTS;
DROP CONSTRAINT entity_name_unique IF EXISTS;
```

### Step 3 — Add `:Entity` Base Label to All Existing Nodes

```cypher
MATCH (n) WHERE NOT n:Entity
SET n:Entity
RETURN count(n) as labeled;
```

### Step 4 — Lowercase All canonical_name Values

```cypher
MATCH (e:Entity) WHERE e.name IS NOT NULL AND e.canonical_name IS NULL
SET e.canonical_name = toLower(e.name);

MATCH (e:Entity) WHERE e.canonical_name IS NOT NULL
SET e.canonical_name = toLower(e.canonical_name);
```

### Step 5 — Build aliases Arrays

```cypher
MATCH (e:Entity) WHERE e.aliases IS NULL
SET e.aliases = [e.canonical_name];
```

### Step 6 — Assign canonical_id from Canonicalization System

Run `backend/scripts/migrate_kg_canonical_ids.py` (to be written per CANONICAL_ID_INTEGRATION_PLAN.md). This script calls `CanonicalRegistry.resolve_or_create()` for each node and writes back `canonical_id`.

### Step 7 — Convert Generic RELATION Edges to Named Types

```cypher
MATCH ()-[r:RELATION]->()
CALL apoc.refactor.setType(r, r.type)
YIELD input, output
RETURN count(output) as converted;
```

Requires APOC library. Alternative: Python script using py2neo iterating all `:RELATION` edges.

### Step 8 — Apply V2 Constraints and Indexes

Run the `CREATE CONSTRAINT` and `CREATE INDEX` statements from Section 5 and 6.

### Step 9 — Post-Migration Validation

```cypher
-- Verify no nodes without canonical_id
MATCH (e:Entity) WHERE e.canonical_id IS NULL RETURN count(e);

-- Verify no generic RELATION edges remain
MATCH ()-[r:RELATION]->() RETURN count(r);

-- Verify all PACIFIES/AGGRAVATES edges have confidence
MATCH ()-[r:PACIFIES|AGGRAVATES]-() WHERE r.confidence IS NULL RETURN count(r);
```

All three should return 0.

---

## 9. Production Query Patterns

### 9.1 Food Scoring (replaces `kg_service.py:122`)

```cypher
MATCH (e:Entity:Food)
WHERE $food_input IN e.aliases OR toLower(e.canonical_name) = toLower($food_input)
WITH e
MATCH (e)-[r:PACIFIES|AGGRAVATES|NEUTRAL_FOR]->(d:Entity:Dosha {canonical_name: $dosha})
WHERE r.confidence >= 0.50 AND r.disputed = false
RETURN type(r) as effect, r.confidence, r.evidence_level
ORDER BY r.confidence DESC
LIMIT 1
```

### 9.2 Clinical Contraindication Check

```cypher
MATCH (f:Entity:Food)
WHERE $food_id = f.canonical_id
MATCH (f)-[r:CONTRAINDICATED_FOR|APATHYA]->(dis:Entity:Disease {canonical_name: $disease})
WHERE r.confidence >= 0.70
RETURN f.canonical_name, type(r), r.confidence, r.source_ref
```

### 9.3 Viruddha (Incompatible Food Pair) Check

```cypher
MATCH (f1:Entity:Food)-[r:VIRUDDHA_WITH]-(f2:Entity:Food)
WHERE f1.canonical_id IN $meal_food_ids AND f2.canonical_id IN $meal_food_ids
RETURN f1.canonical_name, f2.canonical_name, r.incompatibility_type, r.classical_reference, r.confidence
```

### 9.4 Disease-Pathway Query (AyurKOSH integration)

```cypher
MATCH (d:Entity:Disease {canonical_name: $disease})
MATCH (h:Entity:Herb)-[r:BENEFICIAL_FOR]->(d)
WHERE r.confidence >= 0.60
OPTIONAL MATCH (h)-[c:CONTAINS]-(compound:Entity:Compound)
RETURN h.canonical_name, h.botanical_name, r.confidence, r.evidence_level,
       collect(compound.canonical_name) as formulations
ORDER BY r.confidence DESC
```

### 9.5 Alias Resolution for Ingestion

```cypher
MATCH (e:Entity)
WHERE $input_name IN e.aliases OR toLower(e.canonical_name) = toLower($input_name)
RETURN e.canonical_id, e.canonical_name, e.aliases
LIMIT 1
```

---

## 10. Files to Modify in Implementation

| File | Change Required |
|---|---|
| `backend/kg/neo4j_writer.py` | Replace generic `:RELATION {type:...}` with named relationship types; add mandatory edge properties |
| `backend/scripts/init_kg.py` | Add `:Entity` base label; switch MERGE to use `canonical_id`; switch constraint to `canonical_id`-based |
| `backend/app/services/kg_service.py:122` | Replace name-exact lookup with aliases-array lookup (pattern from Section 7) |
| `backend/scripts/load_ayurkosh_neo4j.py` | Add alias normalization for herb name variants |
| `backend/scripts/fix_kg_conflicts.py` | Run post-ingest; update to use canonical_id for dedup |
| `backend/scripts/migrate_kg_canonical_ids.py` | **New file** — V1→V2 migration step 6 |

---

## 11. What Is NOT In This Spec

- **SQL schema changes** for `Food` model: covered in `CLINICAL_SAFETY_REPORT.md` CS-002 and the implementation plan
- **Canonical ID format details**: covered in `CANONICAL_ENTITY_SCHEMA.md`
- **Dataset trust tier assignments**: covered in `DATASET_TRUST_HIERARCHY.md`
- **Ingestion pipeline orchestration**: covered in `INGESTION_PIPELINE_ARCHITECTURE.md`
- **Conflict resolution rules for contradicting edges**: covered in `CONFLICT_RESOLUTION_FRAMEWORK.md`

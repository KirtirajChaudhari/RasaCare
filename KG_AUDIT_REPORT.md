# KG AUDIT REPORT — RasaCare Ayurvedic Health Platform
**Audit Date:** 2026-05-16  
**Auditor:** Forensic Agent (Claude Code)  
**Status:** Stage 1 — Read-Only Forensic Audit

---

## 1. COMPLETE KG FILE INVENTORY

### Core KG Pipeline (`backend/kg/`)
| File | Purpose |
|---|---|
| `kg_builder.py` | Orchestration pipeline: load text → extract triples → deduplicate → write to Neo4j |
| `extractor.py` | spaCy NLP pipeline: entity recognition, triple extraction from Ayurvedic texts |
| `cleaner.py` | Text pre-processing: Unicode cleanup, dosha name normalization |
| `loader.py` | Reads `.txt` files from dataset directories |
| `neo4j_writer.py` | Cypher writer: schema creation, batch MERGE operations, quality audit queries |
| `term_loader.py` | Pulls live food/herb vocabulary from Postgres DB to augment static dictionaries |
| `test_kg_modules.py` | Smoke test for extractor pipeline |

### Initialization Scripts (`backend/scripts/`)
| File | Purpose |
|---|---|
| `init_kg.py` | Hard-coded seed: 25 foods + 10 herbs + 3 doshas (Charaka/Sushruta citations) |
| `load_ayurkosh_neo4j.py` | Loads AyurKOSH Excel workbook (8 sheet types, multi-node-type schema) |
| `sync_dosha_rules.py` | Syncs CSV-backed dosha food rules + taste rules + diet templates to Neo4j |
| `sync_dosha_rules_v2.py` | Second version (parallel sync pathway) — purpose overlaps with v1 |
| `fix_kg_conflicts.py` | Detects and deletes conflicting food-dosha relations (e.g., turmeric-Kapha) |
| `load_herbs.py` | Async Postgres loader for herb records (JSON source) |
| `truncate_herbs.py` | Removes herbs from DB |
| `merge_herbs.py` | Deduplication utility for herb records |

### Root-Level Setup
| File | Purpose |
|---|---|
| `setup_kg.py` | Interactive setup wizard: checks Neo4j Desktop installation, connectivity |
| `verify_kg_setup.py` | Environment pre-flight checker |

### Service Layer
| File | Purpose |
|---|---|
| `backend/app/services/kg_service.py` | Neo4j query service: food/herb lookups, food scoring, KG warnings |
| `backend/app/services/diet/rules.py` | `KGRuleEngine`: soft-fail wrapper around `KGService` used during diet generation |
| `backend/app/routers/kg.py` | REST API: 12 endpoints for food/herb queries, explain, score, stats |

### Canonicalization Infrastructure (`backend/canonicalization/`)
| File | Purpose |
|---|---|
| `models.py` | Pydantic schemas: `CanonicalIDRecord`, `SequenceState`, `EntityType` enum |
| `repository.py` | SQLite-backed ID registry: transactional sequence allocation, audit log |
| `id_generator.py` | Service facade: `generate()`, `generate_batch()` |
| `validators.py` | Format validation: regex patterns `F\d{6+}`, `H\d{6+}`, `D\d{6+}` |
| `exceptions.py` | Exception hierarchy: `CanonicalIDCollision`, `SequenceCorruption`, etc. |
| `__init__.py` | Public exports |

### Specification Documents
- `ONTOLOGY_SPEC.md` — canonical ontology (node types, relationships, constraints)
- `TRACKA_CANONICAL_ENTITY_SYSTEM.md` — canonical ID system design spec (F/H/D prefixes)
- `KG_INTEGRATION_STATUS.md` — integration status document
- `NEO4J_SETUP.md`, `NEO4J_QUICK_START.md`, `NEO4J_DESKTOP_GUIDE.md` — deployment guides

---

## 2. ONTOLOGY MAP

### Node Types Actually Created in Neo4j

| Source | Node Labels Created |
|---|---|
| `neo4j_writer.py` batch writer | `:Entity` + `:Food` or `:Herb` or `:Dosha` (multi-label) |
| `init_kg.py` | `:Food`, `:Herb`, `:Dosha` (separate, no `:Entity` base) |
| `sync_dosha_rules.py` | `:Entity:Food`, `:Entity:Dosha`, `:Entity:Taste`, `:DietTemplate` |
| `load_ayurkosh_neo4j.py` | `:Entity` typed by `entity_type` property: Disease, Symptom, Group, Compound, Quality, Rasa, Dhatu, Prakruti, Property, Herb |

### Ontology Spec Node Types (ONTOLOGY_SPEC.md)
The spec defines: `Food`, `Herb`, `Disease`, `Dosha`, `Rasa`, `Virya`, `Vipaka`

### Relationship Types Actually Written

| Source | Relationship Type | Description |
|---|---|---|
| `neo4j_writer.py` | `:RELATION {type: "pacifies"/"aggravates"/"increases"/"reduces"}` | All edges use single `:RELATION` type with `type` property |
| `sync_dosha_rules.py` | `:RELATION`, `:TASTE_RULE`, `:HAS_TEMPLATE` | Three distinct edge types |
| `load_ayurkosh_neo4j.py` | `:RELATION` (reused) with varied `relation` values: `belongs_to_group`, `alternate_of`, `has_quality`, `used_in_compound`, `treats`, `treated_by` | AyurKOSH relations encoded in generic `:RELATION` |

### Ontology Spec Relationships (ONTOLOGY_SPEC.md)
The spec defines **named** edge types: `PACIFIES`, `AGGRAVATES`, `BENEFICIAL_FOR`, `CONTRAINDICATED_FOR`, `HAS_RASA`, `HAS_VIRYA`, `HAS_VIPAKA` — **none of these named types are implemented**.

---

## 3. DATA FLOW: SOURCE TO KG

```
1. Text Corpora (Ayurveda books/texts as .txt)
       → kg_builder.py → extractor.py (spaCy NLP, 16 food terms only)
       → Triples {subject, relation, object, source_document}
       → neo4j_writer.py → Neo4j (:Entity nodes + :RELATION edges)

2. Postgres DB (Food.dosha_effect, Herb.pacify/aggravate)
       → kg/term_loader.py → augments spaCy vocab
       → structured_relations_from_db() → Triples → Neo4j

3. Hard-coded Seed Data (25 foods, 10 herbs)
       → backend/scripts/init_kg.py
       → MERGE :Food/:Herb nodes + :RELATION edges to :Dosha
       [Uses Title Case names — NOT `:Entity` base label]

4. CSV Rules (dosha_food_rules.csv, dosha_taste_rules.csv, dosha_diet_templates.csv)
       → sync_dosha_rules.py
       → MERGE :Entity:Food, :Entity:Dosha, :Entity:Taste, :DietTemplate nodes

5. AyurKOSH Excel Workbook
       → load_ayurkosh_neo4j.py
       → MERGE :Entity nodes (Disease, Compound, Quality, Herb, etc.)
       → :RELATION edges with varied type property values
       [UNUSED BY PRODUCTION QUERIES]

6. Neo4j → KGService.score_food() → KGRuleEngine → diet/scorer.py (10% weight)
       [~90% miss rate due to naming mismatch]
```

---

## 4. SCHEMA INCONSISTENCY MATRIX

| Dimension | `init_kg.py` | `neo4j_writer.py` | `sync_dosha_rules.py` | `load_ayurkosh_neo4j.py` |
|---|---|---|---|---|
| **Base node label** | None (direct `:Food`/`:Herb`) | `:Entity` always applied | `:Entity` always applied | `:Entity` always applied |
| **Uniqueness constraint** | `FOR (f:Food) REQUIRE f.name IS UNIQUE` | `FOR (e:Entity) REQUIRE e.name IS UNIQUE` | Uses Entity constraint | Uses Entity constraint |
| **Food node creation** | `MERGE (f:Food {name: $name})` | `MERGE (s:Entity {name:...}) SET s:Food` | `MERGE (f:Entity {name:...}) SET f:Food` | Property-typed Entity |
| **Name casing** | **Title Case** ("Rice", "Ghee") | **Lowercase** (NLP normalized) | CSV-derived, mixed case | Raw Excel, mixed case |
| **Relation provenance** | `{type, source}` | `{type, source}` | `{type}` only | `{relation, source}` |

**CRITICAL**: `init_kg.py` creates `FOR (f:Food) REQUIRE f.name IS UNIQUE` while `neo4j_writer.py` creates `FOR (e:Entity) REQUIRE e.name IS UNIQUE`. Both run against the same database. These two constraint systems do not cross-enforce — duplicate nodes can exist in different label spaces.

---

## 5. ENTITY DUPLICATION FINDINGS

### Title Case vs. Lowercase Duplication
`init_kg.py` stores foods as: `"Ghee"`, `"Rice"`, `"Mung Beans"`, `"Sesame Oil"` (Title Case)  
`neo4j_writer.py` normalizes to lowercase: `"ghee"`, `"rice"`, `"mung"`, `"sesame"`

`MERGE` on `{name: "Ghee"}` and `MERGE` on `{name: "ghee"}` create **two distinct Neo4j nodes**.

| Concept | init_kg.py | NLP Pipeline | USDA DB |
|---|---|---|---|
| Clarified butter | "Ghee" | "ghee" | "ghee clarified butter" |
| Rice | "Rice" | "rice" | "rice white long-grain" |
| Mung bean | "Mung Beans" | "mung" | "mung beans mature seeds" |

`KGService.score_food()` uses `toLower(f.name) = toLower($food)` — handles Title Case vs. lowercase, but `"mung beans"` still won't match `"mung"` or `"green gram"`.

### AyurKOSH Herb Duplication
`load_ayurkosh_neo4j.py` imports raw Excel strings: `"Ashwagandha"`, `"ashvagandha"`, `"Aswagandha"` — all stored as distinct `Entity` nodes with no alias normalization at insertion time.

### Hard-coded NLP Vocabulary Gap
`extractor.py` FOOD_TERMS contains only **16 items**: `{"ghee", "milk", "rice", "barley", "wheat", "mung", "lentils", "yogurt", "curd", "honey", "sesame", "almond", "ginger tea", "buttermilk", "pomegranate", "coconut water"}`. The production food database contains thousands of foods — NLP extraction misses >99% of them.

---

## 6. CANONICALIZATION PIPELINE STATUS

The `backend/canonicalization/` package is a fully implemented, production-quality system:
- SQLite-backed transactional sequence allocation
- Thread-safe with `RLock`
- Audit log
- UUID5 metadata determinism
- Format validation (`F000001`, `H000001`, `D000001`)

**However, it is completely disconnected from the KG.** No loaders, no KG scripts, no service code imports or calls `CanonicalIDGenerator` or `SQLiteCanonicalIDRepository`. Every Neo4j node is identified only by its name string. This violates:
- `ONTOLOGY_SPEC.md` Constraint 5 ("Canonical IDs are immutable")
- `TRACKA_CANONICAL_ENTITY_SYSTEM.md` Validation Rule T1 ("No graph node without canonical ID")

Both are violated for **100% of nodes** in the production graph.

---

## 7. CRITICAL FINDINGS

### CRITICAL

**C1 — Dual Uniqueness Constraint System**  
*Files:* `neo4j_writer.py:13-17`, `init_kg.py:91-93`  
Two incompatible `CREATE CONSTRAINT` statements target the same logical entities via different labels (`:Entity` vs. `:Food`/`:Herb`/`:Dosha`). Running both loaders creates a fragmented constraint environment. Nodes from `init_kg.py` are not de-duplicated against nodes from `neo4j_writer.py`, creating duplicate physical nodes for the same logical food entity.

**C2 — Canonical ID System Never Connected to Neo4j**  
*Files:* `backend/canonicalization/` — all 5 modules unused  
Full canonicalization infrastructure exists but no KG loader, script, or service ever imports or calls it. Every node in Neo4j is identified only by its name string. 100% spec violation.

**C3 — Naming Mismatch Breaks KG-Diet Integration**  
*Files:* `kg_service.py:122`, `init_kg.py:121-245`  
KG nodes use classical/short names ("Ghee"), diet generator passes USDA-format names ("ghee, clarified butter"). Exact-match Cypher after `toLower()` returns zero results for ~90% of production foods. Root cause of observed KG component score = 0.064.

### HIGH

**H1 — Multi-Label Node Duplication**  
*Files:* `neo4j_writer.py:178` vs `init_kg.py:251`  
`MERGE (s:Entity {name: ...})` and `MERGE (f:Food {name: ...})` are independent MERGE operations in Neo4j. A `:Food` node is NOT found by a `:Entity` MERGE. Both pipelines run — creating ghost duplicate nodes.

**H2 — Ontology Spec vs. Implementation Divergence**  
*Files:* `ONTOLOGY_SPEC.md` vs `neo4j_writer.py`  
Spec requires named edge types (`PACIFIES`, `AGGRAVATES`, `HAS_RASA`) and metadata (`confidence`, `page`, `validator`, `clinician_verified`). Implementation uses single `:RELATION {type: string}` with only `type` and `source`. Zero evidence metadata stored on any edge.

**H3 — Conflict Re-Introduction on Re-Ingestion**  
*Files:* `fix_kg_conflicts.py`, `neo4j_writer.py`  
`fix_kg_conflicts.py` deletes contradictory relations. However, re-running any ingestion script re-creates conflicting edges because MERGE uses `{type, source}` — allows one edge per source document. Conflicts re-appear on every re-ingest from any new source.

**H4 — AyurKOSH Multi-Type Nodes Unused in Production**  
*Files:* `load_ayurkosh_neo4j.py`  
AyurKOSH loader creates Disease, Compound, Symptom, Group, Quality, Dhatu, Prakruti, Property nodes. `KGService` queries only `:Food`, `:Herb`, `:Dosha`. All AyurKOSH clinical knowledge contributes zero value to diet generation.

### MEDIUM

**M1 — Hard-coded Absolute Windows Path**  
*File:* `kg_builder.py:210`  
`default_root = Path(r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Dataset\...")` — fails on any other machine or CI.

**M2 — Only 16 Food Terms in NLP Extractor**  
*File:* `extractor.py:15-32`  
16-item FOOD_TERMS set vs. thousands in production database. NLP triple extraction misses >99% of food entities from Ayurvedic texts.

**M3 — Neutral Relations Silently Dropped**  
*Files:* `init_kg.py:257`, `init_kg.py:337`  
Foods with neutral effects have zero edges — indistinguishable from "unknown food" in KG queries. `score_food()` returns 0.0 for both cases. Clinically meaningful "neutral" distinction is lost.

**M4 — KGRuleEngine Creates New Driver Per Request**  
*File:* `kg.py:21,39,57`  
Every API endpoint call creates new `KGService()` with `GraphDatabase.driver()` + `verify_connectivity()`. No connection pool or singleton. Excessive overhead under load.

**M5 — `fix_kg_conflicts.py` Accesses Private `_driver`**  
*File:* `fix_kg_conflicts.py:33`  
Direct access to `kg._driver.session()` bypasses connection management.

### LOW

**L1 — Default Credentials Visible in Source**  
*File:* `init_kg.py:418`  
`default="rasacare"` — default Neo4j password visible in CLI help output and source code.

**L2 — Mixed Cypher MERGE Syntax**  
*File:* `sync_dosha_rules.py:239`  
Uses compound label `MERGE (d:Entity:Dosha {...})` — inconsistent with other scripts that use `MERGE (...:Entity) SET ...:Dosha`. Risk of unintended node duplication on repeated runs.

**L3 — AyurKOSH `_infer_entity_type` is Heuristic-Only**  
*File:* `load_ayurkosh_neo4j.py:68-91`  
Entity type inferred by keyword matching in lowercased mixed-language strings. Non-deterministic for ambiguous Sanskrit/Hindi/English names.

---

## SUMMARY TABLE

| Severity | Count | Key Issues |
|---|---|---|
| CRITICAL | 3 | Dual constraint system; canonicalization orphaned; naming mismatch kills KG-diet integration |
| HIGH | 4 | Duplicate nodes from multi-label MERGE; ontology spec gap; conflicts re-introduced on re-ingest; AyurKOSH data unused |
| MEDIUM | 5 | Hard-coded paths; tiny NLP vocabulary; neutral relations dropped; no connection pooling; private attribute access |
| LOW | 3 | Default credentials in source; mixed Cypher patterns; heuristic type inference |

**Bottom line:** The KG infrastructure has working production-connected code (registered router, soft-fail scorer integration), but the naming mismatch (C3) makes KG contribution near-zero for the real food corpus. The canonicalization system (C2) is production-grade orphaned code. The dual constraint / multi-label node creation paths (C1, H1) mean the graph accumulates duplicate nodes across ingestion runs.

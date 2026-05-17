# CANONICAL_ID_INTEGRATION_PLAN.md
# RasaCare — Canonical ID Integration Plan
**Version:** 1.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Depends on:** `CANONICAL_ENTITY_SCHEMA.md`  
**Grounded in:** `backend/canonicalization/` (all 5 files), `backend/scripts/init_kg.py`, `backend/kg/neo4j_writer.py`, `backend/scripts/load_ayurkosh_neo4j.py`, `backend/app/models/food.py`

---

## 1. Current State

### 1.1 What Exists in `backend/canonicalization/`

| File | Class/Function | Status |
|---|---|---|
| `id_generator.py` | `CanonicalIDGenerator.generate()`, `generate_batch()`, `register_existing()` | FULLY IMPLEMENTED |
| `repository.py` | `SQLiteCanonicalIDRepository` — WAL-mode SQLite, transactional sequences, atomic batch allocation, audit log | FULLY IMPLEMENTED |
| `validators.py` | `format_canonical_id()`, `validate_canonical_id_format()`, `normalize_entity_type()` | FULLY IMPLEMENTED |
| `models.py` | `EntityType` enum (food/herb/disease), `CanonicalIDRecord`, `SequenceState` | FULLY IMPLEMENTED |
| `exceptions.py` | `CanonicalIDCollision`, `SequenceCorruption`, `InvalidEntityType`, `InvalidCanonicalIDFormat` | FULLY IMPLEMENTED |

**SQLite database file:** `backend/data/canonical_ids.db` (created on first `SQLiteCanonicalIDRepository` init)

### 1.2 Zero Consumers — Verified by Audit

`grep -rn "from backend.canonicalization" backend/` and `grep -rn "import canonicalization" backend/` both return zero results. The entire `backend/canonicalization/` package is implemented but has no callers anywhere in production code, scripts, or loaders.

### 1.3 Gap Analysis

| Problem | Impact |
|---|---|
| 820 Neo4j nodes identified only by `name` string | "Ghee" / "ghee" / "ghee, clarified butter" = 3 disconnected nodes |
| `init_kg.py` uses Title Case names; `neo4j_writer.py` uses lowercase; `load_ayurkosh_neo4j.py` uses AyurKOSH original casing | Minimum 3x node duplication per entity |
| No `canonical_id` property on any Neo4j node | Graph queries cannot cross-reference Postgres food records |
| `kg_service.py:122` uses `toLower(f.name) = toLower($food)` exact match | ~90% miss rate due to naming variants |
| No `canonical_id` column on Postgres `foods` table | Postgres and Neo4j are semantically disconnected |

---

## 2. Integration Architecture

### 2.1 New Module: `backend/canonicalization/registry.py`

This module MUST be created. It wraps `CanonicalIDGenerator` and `SQLiteCanonicalIDRepository` with alias-aware lookup-or-create logic. All ingestion scripts call this single entry point.

```python
class CanonicalIDRegistry:
    def __init__(self, db_path: str | Path) -> None: ...

    def lookup_or_create(
        self,
        entity_type: EntityType | str,
        raw_name: str,
        extra_aliases: list[str] | None = None,
    ) -> tuple[str, bool]:
        """
        Returns (canonical_id, was_created).
        was_created is True if new ID was allocated; False if existing ID returned.
        Normalizes raw_name, checks alias table, allocates if not found.
        Registers all extra_aliases as pointing to the returned canonical_id.
        Raises CanonicalIDCollision if alias already maps to a different canonical_id.
        """

    def register_alias(self, canonical_id: str, alias: str) -> None:
        """Register additional alias for existing canonical_id."""

    def get_by_alias(self, alias: str) -> str | None:
        """Return canonical_id for a normalized alias, or None if not found."""

    def get_by_canonical_id(self, canonical_id: str) -> CanonicalIDRecord | None:
        """Return the full record for a canonical_id, or None."""
```

### 2.2 SQLite Schema Additions (add to `SQLiteCanonicalIDRepository._initialize()`)

```sql
CREATE TABLE IF NOT EXISTS canonical_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alias_normalized TEXT NOT NULL UNIQUE,
    canonical_id TEXT NOT NULL REFERENCES canonical_entities(canonical_id),
    alias_raw TEXT NOT NULL,
    source_dataset TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_aliases_canonical_id
    ON canonical_aliases(canonical_id);
```

### 2.3 New Module: `backend/canonicalization/normalizer.py`

```python
import unicodedata
import re

def normalize_name(raw: str) -> str:
    """Canonical name normalization for alias registry lookups."""
    s = raw.strip().lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.encode("ascii", errors="ignore").decode("ascii")
    s = re.sub(r"\s+", " ", s).strip()
    return s
```

This function MUST be used consistently across ALL ingestion scripts and `CanonicalIDRegistry`.

---

## 3. Lookup-or-Create Pattern (Mandatory for All Ingestion Scripts)

```
Step 1. Normalize name
    canonical_name = normalize_name(raw_name)

Step 2. Query CanonicalIDRegistry
    result = registry.get_by_alias(canonical_name)

Step 3a. Alias found → use existing ID
    canonical_id = result
    was_created = False
    LOG: "MATCHED existing {entity_type} {canonical_id} for input '{raw_name}'"

Step 3b. Alias not found → allocate new ID
    canonical_id = registry.lookup_or_create(entity_type, raw_name).canonical_id
    was_created = True
    LOG: "CREATED new {entity_type} {canonical_id} for input '{raw_name}'"

Step 4. Write canonical_id to Neo4j node
    SET node.canonical_id = canonical_id

Step 5. Write canonical_id to Postgres record (where applicable)
    UPDATE foods SET canonical_id = canonical_id WHERE name = canonical_name

Step 6. Register all extra aliases
    for alias in extra_aliases:
        registry.register_alias(canonical_id, alias)

Step 7. Audit log entry (automatic via SQLiteCanonicalIDRepository)
```

---

## 4. Pre-Seeded Alias Mappings

`backend/scripts/seed_alias_registry.py` MUST be created and run BEFORE any migration or ingestion. It seeds the most critical known alias groups:

| Canonical Name | Aliases |
|---|---|
| `ghee` | `ghee, clarified butter`, `clarified butter`, `navneet`, `ghrita`, `navanita` |
| `mung bean` | `moong dal`, `moong dhal`, `mung dhal`, `green gram`, `mudga`, `mung beans, mature seeds` |
| `amla` | `amalaki`, `amlaki`, `indian gooseberry`, `emblica officinalis` |
| `ashwagandha` | `ashvagandha`, `aswagandha`, `withania somnifera`, `winter cherry`, `indian ginseng` |
| `turmeric` | `haldi`, `haridra`, `curcuma longa`, `haridrā` |
| `ginger` | `adrak`, `sunthi`, `shunthi`, `zingiber officinale` |
| `sesame oil` | `til oil`, `sesame seed oil`, `oil, sesame, salad or cooking` |
| `bitter gourd` | `karela`, `bitter melon`, `momordica charantia` |
| `pomegranate` | `anar`, `dadim`, `punica granatum` |
| `rice` | `chawal`, `shali`, `oryza sativa` |

---

## 5. Migration Plan: 820 Existing Neo4j Nodes

### Phase 0: Prerequisites

1. Ensure Neo4j is running.
2. Run `backend/scripts/seed_alias_registry.py`.
3. Backup: `cp backend/data/canonical_ids.db backend/data/canonical_ids.db.pre_migration`
4. Neo4j dump: `neo4j-admin dump --database=neo4j --to=neo4j_pre_migration.dump`

### Phase 1: Export All Existing Nodes

```cypher
MATCH (n)
WHERE n.name IS NOT NULL
RETURN
    elementId(n)       AS element_id,
    labels(n)          AS labels,
    n.name             AS name,
    n.entity_type      AS entity_type_prop
ORDER BY labels, name
```

Output: `backend/data/migration/phase1_all_nodes.jsonl`

### Phase 2: Normalize Names + Determine Entity Type

For each node: apply `normalize_name(node["name"])`. Determine entity type from labels:
- Labels contain `Food` OR property `entity_type == "Food"` → `EntityType.FOOD`
- Labels contain `Herb` OR property `entity_type == "Herb"` → `EntityType.HERB`
- Property `entity_type == "Disease"` → `EntityType.DISEASE`
- Labels contain `Dosha`, or `entity_type` in `['Rasa','Virya','Vipaka','Guna','Dhatu','Season','Prakriti','Compound','Symptom']` → **SKIP** (controlled vocab)

Output: `backend/data/migration/phase2_normalized.jsonl`

### Phase 3: Match Against Alias Registry

For each normalized record: `existing_id = registry.get_by_alias(canonical_name_normalized)`.
- Found: record as `MATCHED` → `backend/data/migration/phase3_matches.jsonl`
- Not found: record as `UNMATCHED` → `backend/data/migration/phase3_unmatched.jsonl`

**STOP AND REVIEW `phase3_unmatched.jsonl` before proceeding.** Every unmatched node will receive a new canonical ID. Manual review prevents obvious duplicate IDs from being allocated for name variants.

### Phase 4: Allocate IDs for Unmatched Entities

For each UNMATCHED entity (alphabetical order for reproducible assignment):
```python
canonical_id, was_created = registry.lookup_or_create(entity_type, canonical_name_normalized)
```

Use `generate_batch()` per entity type to minimize SQLite transactions.

Output: `backend/data/migration/phase4_assignments.jsonl`

### Phase 5: Write `canonical_id` to Neo4j

```cypher
MATCH (n)
WHERE elementId(n) = $element_id
SET n.canonical_id = $canonical_id
```

Batch in transactions of 500 nodes. Run dry-run first (log only, no writes).

**Verification:**
```cypher
MATCH (n)
WHERE n.name IS NOT NULL
  AND n.canonical_id IS NULL
  AND NOT 'Dosha' IN labels(n)
  AND NOT (n.entity_type IN ['Rasa','Virya','Vipaka','Guna','Dhatu','Season','Prakriti','Symptom','Compound'])
RETURN count(n) AS untagged_count
-- Expected: 0
```

### Phase 5b: Deduplicate Nodes with Same canonical_id

```cypher
MATCH (n)
WHERE n.canonical_id IS NOT NULL
WITH n.canonical_id AS cid, collect(n) AS nodes
WHERE size(nodes) > 1
RETURN cid, size(nodes) AS duplicate_count
```

For each group: keep node with most relationships; redirect all edges to surviving node; delete duplicates. Log to `backend/data/migration/phase5b_merges.jsonl`.

---

## 6. Schema Changes Required

### 6.1 Neo4j Constraints

```cypher
-- Drop name-based uniqueness (V1)
DROP CONSTRAINT food_name_unique IF EXISTS;
DROP CONSTRAINT entity_name_unique IF EXISTS;

-- Add canonical_id uniqueness (V2)
CREATE CONSTRAINT food_canonical_id IF NOT EXISTS
    FOR (f:Food) REQUIRE f.canonical_id IS UNIQUE;
CREATE CONSTRAINT herb_canonical_id IF NOT EXISTS
    FOR (h:Herb) REQUIRE h.canonical_id IS UNIQUE;
CREATE CONSTRAINT entity_canonical_id IF NOT EXISTS
    FOR (e:Entity) REQUIRE e.canonical_id IS UNIQUE;

CREATE INDEX node_canonical_id IF NOT EXISTS
    FOR (n:Entity) ON (n.canonical_id);
```

### 6.2 Postgres Alembic Migration

```sql
ALTER TABLE foods ADD COLUMN canonical_id VARCHAR(20) UNIQUE;
CREATE UNIQUE INDEX idx_foods_canonical_id ON foods(canonical_id) WHERE canonical_id IS NOT NULL;

ALTER TABLE herbs ADD COLUMN canonical_id VARCHAR(20) UNIQUE;
CREATE UNIQUE INDEX idx_herbs_canonical_id ON herbs(canonical_id) WHERE canonical_id IS NOT NULL;
```

**SQLAlchemy model changes:**

`backend/app/models/food.py`:
```python
canonical_id = Column(String(20), unique=True, index=True, nullable=True)
```

`backend/app/models/herb.py`:
```python
canonical_id = Column(String(20), unique=True, index=True, nullable=True)
```

---

## 7. Files to Create / Modify

| Action | File |
|---|---|
| **Create** | `backend/canonicalization/registry.py` — `CanonicalIDRegistry` class |
| **Create** | `backend/canonicalization/normalizer.py` — `normalize_name()` function |
| **Create** | `backend/scripts/seed_alias_registry.py` — pre-seeded alias mappings |
| **Create** | `backend/scripts/migrate_assign_canonical_ids.py` — executes Phases 1–5 |
| **Create** | `backend/scripts/validate_canonical_consistency.py` — cross-system validation |
| **Modify** | `backend/scripts/init_kg.py` — add `registry.lookup_or_create()` call before every MERGE |
| **Modify** | `backend/kg/neo4j_writer.py` — add canonical_id to node creation |
| **Modify** | `backend/scripts/load_ayurkosh_neo4j.py` — add alias normalization + canonical_id |
| **Modify** | `backend/app/models/food.py` — add `canonical_id` column |
| **Modify** | `backend/app/services/kg_service.py:122` — use aliases lookup pattern |
| **Alembic** | New migration file adding `canonical_id` to `foods` and `herbs` tables |

---

## 8. Rollback Strategy

### Neo4j Rollback
```bash
neo4j-admin load --from=neo4j_pre_migration.dump --force
```
Drop V2 constraints:
```cypher
DROP CONSTRAINT food_canonical_id IF EXISTS;
DROP CONSTRAINT herb_canonical_id IF EXISTS;
DROP CONSTRAINT entity_canonical_id IF EXISTS;
```

### SQLite Rollback
```bash
cp backend/data/canonical_ids.db.pre_migration backend/data/canonical_ids.db
```

### Postgres Rollback (additive — safe)
```sql
ALTER TABLE foods DROP COLUMN IF EXISTS canonical_id;
ALTER TABLE herbs DROP COLUMN IF EXISTS canonical_id;
```

---

## 9. Validation Checklist

All checks MUST pass before migration is considered complete.

```python
# 1. No alias maps to more than one canonical_id
cursor.execute("SELECT alias_normalized, COUNT(DISTINCT canonical_id) FROM canonical_aliases GROUP BY alias_normalized HAVING COUNT(DISTINCT canonical_id) > 1")
assert cursor.fetchall() == []

# 2. No Food/Herb Neo4j node missing canonical_id
# MATCH (n) WHERE (n:Food OR n:Herb) AND n.canonical_id IS NULL RETURN count(n) -- expect 0

# 3. No duplicate canonical_id values on nodes
# MATCH (n) WHERE n.canonical_id IS NOT NULL WITH n.canonical_id AS cid, count(*) AS cnt WHERE cnt > 1 RETURN cid -- expect empty

# 4. End-to-end smoke test — diet plan generates with non-zero KG component
# python backend/evaluate_diet_model.py --patient vata_patient_1 -- verify kg_component > 0.0
```

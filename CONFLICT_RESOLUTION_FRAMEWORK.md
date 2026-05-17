# RasaCare Conflict Resolution Framework
## Data Conflict Detection, Resolution, and Audit Specification — Stage 2
**Version:** 1.0.0  
**Status:** AUTHORITATIVE  
**Date:** 2026-05-16  
**Dependencies:** `DATASET_TRUST_HIERARCHY.md`  
**Grounded in:** `backend/data/dosha_food_rules.csv` (833+ conflicts), `backend/scripts/fix_kg_conflicts.py`, `backend/scripts/dedup_dosha_rules.py`, `DATASET_FORENSICS_REPORT.md`

---

## 1. Conflict Taxonomy

Every conflict MUST be classified into exactly one type before resolution proceeds.

### Type 1 — Macronutrient Conflict (MACRO)

Same food entity, different value for same nutritional field from ≥2 sources.

**Severity:** CRITICAL ≥50% deviation from Tier 1; HIGH 30–49%; MEDIUM 15–29%; LOW 5–14%; NOISE <5% (silent).

**Example:** Ghee energy_kcal: 163 (large dataset) vs 884 (USDA) = CRITICAL.

### Type 2 — Rasa Conflict (RASA)

Same food/dravya entity, different PRIMARY Rasa from ≥2 sources.

**Example:** Rice: Madhura (Caraka) vs Tikta (large dataset) = CRITICAL.

### Type 3 — Virya Conflict (VIRYA)

Same food/dravya entity, different Virya (binary: Ushna/Sheeta) from ≥2 sources. All Virya disagreements are conflicts.

**Example:** Rice: Sheeta (Caraka) vs Ushna (large dataset) = CRITICAL.

### Type 4 — Dosha-Effect Conflict (DOSHA)

Same (food, dosha) pair has both "Pacifies" AND "Aggravates" from any sources.

- **DOSHA-INTRA:** Both values in same source file (e.g., `dosha_food_rules.csv` has both rows for Ghee+Vata)
- **DOSHA-INTER:** Values conflict across different source files

**Example (INTRA):** `dosha_food_rules.csv` contains (Ghee, Vata, Pacifies) AND (Ghee, Vata, Aggravates).  
**Example (INTER):** Black pepper: Vata-Aggravating in KG vs Vata-Pacifying in ML training data.

### Type 5 — Entity Identity Conflict (ENTITY)

Two string representations that may or may not refer to the same food entity, where identity cannot be deterministically resolved from strings alone.

- **ENTITY-ALIAS:** Different common names for same food ("Ghee" / "Clarified Butter" / "ghee, clarified butter")
- **ENTITY-TRANSLITERATION:** Same dravya name with different transliterations ("Shunthi" / "Sunthi" / "Suntha")
- **ENTITY-AMBIGUOUS:** Names that could refer to >1 food ("Rice" could be white/brown/basmati)

### Type 6 — Unit Conflict (UNIT)

Same field appears in different units, or source uses incorrect units (mislabeled).

**Example:** INDB energy field labeled "kcal" but containing kJ values.

### Type 7 — Vipaka / Guna Conflict (PROP)

Same food/dravya, conflicting Vipaka or Guna values from ≥2 sources.

---

## 2. Conflict Detection Rules

### 2.1 Detection Triggers

Run at:
1. **Ingestion time** — every dataset load
2. **Scheduled audit** — weekly scan of all active datasets

### 2.2 Dosha-Effect Detection

```python
# For each (food_canonical_id, dosha) pair across all sources:
effects = set(all_rows_for_pair.effect)
if "Pacifies" in effects and "Aggravates" in effects:
    create_conflict_record(type="DOSHA", severity="HIGH", ...)
    entity.dosha_effect[dosha].status = "CONFLICT_PENDING"
```

Cypher equivalent:
```cypher
MATCH (f:Entity:Food)-[r1:PACIFIES]->(d:Entity:Dosha)
MATCH (f)-[r2:AGGRAVATES]->(d)
SET r1.disputed = true, r2.disputed = true
RETURN f.canonical_name, d.canonical_name, r1.confidence, r2.confidence
```

### 2.3 Nutritional Outlier Detection

```python
for field in ["energy_kcal", "protein_g", "fat_g", "carbohydrate_g"]:
    tier1_median = median([row.value for row in rows if row.tier == 1])
    for row in rows:
        if row.tier > 1:
            deviation = abs(row.value - tier1_median) / tier1_median * 100
            if deviation >= 50:
                create_conflict_record(type="MACRO", severity="CRITICAL", ...)
            elif deviation >= 30:
                create_conflict_record(type="MACRO", severity="HIGH", ...)
```

### 2.4 Rasa / Virya Detection

```python
# Rasa
rasa_values = {row.rasa_primary: row.source for row in rows}
if len(set(rasa_values.keys())) >= 2:
    severity = "CRITICAL" if ("madhura" in rasa_values and "tikta" in rasa_values) else "HIGH"
    create_conflict_record(type="RASA", severity=severity, ...)

# Virya (binary — any disagreement is CRITICAL)
virya_values = {row.virya: row.source for row in rows}
if "ushna" in virya_values and "sheeta" in virya_values:
    create_conflict_record(type="VIRYA", severity="CRITICAL", ...)
```

### 2.5 Unit Conflict Detection

```python
# Energy field mislabeled as kcal but containing kJ
if field_name contains "kcal" and statistical_median(column) > 2000:
    # kcal for 100g serving cannot exceed ~900 kcal; values >2000 indicate kJ
    create_conflict_record(type="UNIT", suspected_unit="kJ", ...)
```

---

## 3. Resolution Decision Tree

### 3.1 DOSHA-EFFECT Conflict

```
STEP 1 — Discard Tier 4 sources:
  Remove all rows with source_tier == 4.
  IF only one value remains → RESOLVED (method: "tier4_source_discard") → STOP

STEP 2 — Apply trust tier priority:
  min_tier = min tier among remaining values
  top_tier_values = values at min_tier
  IF len(top_tier_values) == 1 → RESOLVED (method: "trust_tier_priority") → STOP

STEP 3 — Apply source priority order within same tier (Tier 2):
  Priority: Caraka(1) > Sushruta(2) > Ashtanga(3) > AyushPharmacopoeia(4)
             > Dr.Joshi(5) > AyurKOSH(6) > AyurGenixAI-cited(7) > prototype_110(8)
  IF top-priority source is unique → RESOLVED (method: "source_priority_order") → STOP

STEP 4 — Classical text vs. clinical source disagree:
  This may represent valid context-specific advice (general Rasa vs. disease-specific modification)
  → SET status = "CONTEXT_DEPENDENT"
  → STORE both values with source and context tags
  → ROUTE to Ayurvedic clinician review queue → STOP

STEP 5 — Algorithmically unresolvable:
  → SET status = "DISPUTED"
  → SET trust_score = null
  → EXCLUDE from production recommendations
  → ROUTE to clinician review queue (max 90 days)
```

### 3.2 Nutritional Value (MACRO) Conflict

```
STEP 1 — USDA available?
  IF usda_value IS NOT NULL:
    → USE usda_value. DO NOT average. DISCARD all other source values.
    → method: "usda_primary" → STOP

STEP 2 — INDB available (post-conversion)?
  IF indb_converted_value IS NOT NULL:
    → USE indb_value. method: "indb_primary" → STOP

STEP 3 — IFCT available?
  IF ifct_value IS NOT NULL:
    → USE ifct_value. method: "ifct_primary" → STOP

STEP 4 — No Tier 1 source:
  → SET field = null. DO NOT fabricate. DO NOT use Tier 3/4 values for nutritional fields.
```

### 3.3 Rasa / Virya Conflict

```
STEP 1 — Remove Tier 4 sources. If resolved: method "tier4_discard" → STOP
STEP 2 — Apply source priority order (Section 6.1 of DATASET_TRUST_HIERARCHY.md)
STEP 3 — Classical texts differ (Charaka vs Sushruta):
  → Use Caraka as canonical (highest priority classical text)
  → Store all classical variants with specific text citations
  → SET status = "CLASSICAL_VARIANT"; method "caraka_canonical_with_variants" → STOP
STEP 4 — Unresolvable:
  → SET status = "DISPUTED", trust_score = null → ROUTE to clinician review
```

### 3.4 Entity Identity Conflict

```
STEP 1 — Check USDA fdc_id:
  IF both names map to same USDA fdc_id → MERGE; method "usda_fdc_id_match" → STOP

STEP 2 — Check transliteration table:
  IF transliteration_match(name_A, name_B) → MERGE alias; method "transliteration_table_match" → STOP

STEP 3 — Manual review (similarity >= 0.85 but no automated match):
  → SET status = "ENTITY_REVIEW_REQUIRED"
  → ROUTE to canonical food map maintenance queue. DO NOT auto-merge.
```

### 3.5 Unit Conflict

```
STEP 1 — Known conversion (kJ → kcal):
  corrected = raw / 4.184; rename column. method: "unit_conversion_kj_to_kcal" → STOP

STEP 2 — Other documented conversions:
  Apply conversion factor. Document in UNIT_CONVERSIONS registry → STOP

STEP 3 — Unit unknown:
  → SET field.status = "UNIT_UNKNOWN". DO NOT use field in any calculation.
```

---

## 4. DISPUTED Entity Policy

### 4.1 DISPUTED Field Behavior

A DISPUTED field MUST:
1. Store ALL conflicting values with their source and timestamp
2. Have `trust_score = null` (not 0.0 — null means unresolvable, not unreliable)
3. Be excluded from all recommendation scoring
4. Be included in API responses with `"status": "DISPUTED"` and `"conflicting_sources": [...]`
5. NOT be included in ML training data for dosha-related models
6. NOT remain unresolved beyond 90 days (escalated to CRITICAL at 90 days)

### 4.2 Clinician Review Queue Entry

```json
{
  "review_id": "REV-{timestamp}-{entity_id}",
  "entity_canonical_id": "F000102",
  "field": "dosha_effect.vata",
  "conflict_type": "DOSHA",
  "conflicting_values": [
    {"value": "Pacifies", "source": "AyurKOSH", "tier": 2, "confidence": 0.70},
    {"value": "Aggravates", "source": "joshi_dosha_rules.csv", "tier": 2, "confidence": 0.65}
  ],
  "classical_text_evidence": "Charaka Samhita — no explicit mention found",
  "priority": "HIGH",
  "created_at": "ISO-8601",
  "deadline": "ISO-8601 (created_at + 90 days)",
  "assigned_to": null
}
```

### 4.3 Minimum Evidence to Resolve DISPUTED Status

ALL of the following MUST be met:
1. Licensed Ayurvedic practitioner (Vaidya) or Ayurvedic academic (PhD or equivalent) reviewed the specific entity-field combination
2. Written rationale citing ≥1 classical text OR peer-reviewed source
3. Countersigned by a second qualified reviewer
4. Recorded in ConflictAuditLog with `clinician_reviewed = true`, `reviewer_credential`, `review_reference`
5. If resolution involves disease-specific context, encode as `condition_modifier` field, not flat override

---

## 5. The 833+ dosha_food_rules.csv Conflicts — Resolution Plan

### 5.1 Background

`backend/data/dosha_food_rules.csv` contains 7,500+ rows with 833+ confirmed (food, dosha) pairs where both "Pacifies" AND "Aggravates" appear. Root cause: `ayurvedic_food_dishes_dataset_large.csv` (Tier 4) was merged with higher-tier sources without conflict detection. The `source` column is absent, making attribution retroactive.

### 5.2 Phase 1 — Retroactive Source Attribution

For each row, check against known sources (in this order):
1. If food_name in `ayurvedic_food_dishes_dataset_large.csv` with matching effect → `tier = 4`
2. If food_name in `AyurKOSH` with matching effect → `tier = 2`, `source = "ayurkosh"`
3. If food_name in `joshi_dosha_rules.csv` with matching effect → `tier = 2`, `source = "joshi_dosha_rules_llm"`
4. If food_name in `ayurveda_food_prototype_110.csv` with matching effect → `tier = 3`, `source = "prototype_110"`
5. If food_name in Caraka scrape with matching effect → `tier = 2`, `source = "caraka_samhita_scrape"`
6. If no match found → `tier = null`, `source = "unknown_provenance"`, FLAG for manual review

### 5.3 Phase 2 — Conflict Group Identification

```python
df = pd.read_csv('backend/data/dosha_food_rules.csv')
conflicts = df.groupby(['food_name', 'dosha'])['effect'].agg(set).reset_index()
conflict_groups = conflicts[
    conflicts['effect'].apply(lambda s: 'Pacifies' in s and 'Aggravates' in s)
]
# Expected: 833+ groups
```

### 5.4 Phase 3 — Resolution per Group

For each conflict group (food_name, dosha):

```
STEP 1: Discard all rows where tier == 4
  → Log each discarded row to ConflictAuditLog
  → remaining_rows = rows where tier < 4

STEP 2: Check if conflict resolved
  IF only one effect remains → RESOLVED, write to dosha_food_rules_v2.csv

STEP 3: Apply source priority:
  PRIORITY_ORDER = [
    "caraka_samhita_scrape",      # Priority 1
    "sushruta_samhita_scrape",    # Priority 2
    "ashtanga_hridayam_scrape",   # Priority 3
    "ayurveda_pharmacopoeia",     # Priority 4
    "joshi_dosha_rules_llm",      # Priority 5
    "ayurkosh",                   # Priority 6
    "ayurgenixai_cited",          # Priority 7
    "prototype_110",              # Priority 8
    "unknown_provenance"          # Priority 9
  ]
  winning_row = first match by priority
  IF all remaining agree on effect → RESOLVED, method "unanimous_remaining_sources"
  ELIF unique top priority → RESOLVED, method "source_priority_order"
  ELSE → MARK as DISPUTED → ROUTE to clinician review queue
```

### 5.5 Phase 4 — dosha_food_rules_v2.csv Schema

| Column | Type | Description |
|---|---|---|
| food_canonical_id | string | Canonical entity ID |
| food_name | string | Canonical food name |
| dosha | string | Vata / Pitta / Kapha |
| effect | string | Pacifies / Aggravates / Neutral / DISPUTED |
| trust_score | float | 0.0–1.0 |
| source | string | Source dataset identifier |
| source_tier | int | 1 / 2 / 3 / 4 |
| resolution_method | string | How conflict was resolved |
| classical_reference | string | Citation if from classical text |
| clinician_reviewed | bool | false by default |
| created_at | string | ISO-8601 |
| conflict_log_id | string | Reference to ConflictAuditLog |

### 5.6 Phase 5 — Validation of v2 Output

```python
df_v2 = pd.read_csv('dosha_food_rules_v2.csv')

non_disputed = df_v2[df_v2['effect'] != 'DISPUTED']
conflicts_remaining = (
    non_disputed.groupby(['food_canonical_id', 'dosha'])['effect']
    .agg(set)
    .apply(lambda s: 'Pacifies' in s and 'Aggravates' in s)
    .sum()
)
assert conflicts_remaining == 0, f"FAIL: {conflicts_remaining} unresolved conflicts remain"
assert df_v2['source'].notna().all(), "FAIL: rows with null source"
assert df_v2['trust_score'].notna().all(), "FAIL: rows with null trust_score"
assert (df_v2['source_tier'] != 4).all(), "FAIL: Tier 4 source rows present in v2"

disputed_count = (df_v2['effect'] == 'DISPUTED').sum()
print(f"DISPUTED entries: {disputed_count} — route all to clinician review queue")
# Expected: 200–300 (after Tier 4 discard resolves most of the 833)
```

### 5.7 Phase 6 — Deprecate Current File

1. Rename: `backend/data/dosha_food_rules.csv` → `backend/data/dosha_food_rules_v1_DEPRECATED.csv`
2. Update all pipeline imports to reference `dosha_food_rules_v2.csv`
3. Add `dosha_food_rules_v1_DEPRECATED.csv` to `QUARANTINED_DATASETS`

---

## 6. Conflict Audit Log Schema

Every resolution event produces an immutable audit log entry. The log is append-only and MUST never be deleted or modified.

### 6.1 Entry Schema

```json
{
  "conflict_id": "CONF-YYYYMMDD-000001",
  "entity_canonical_id": "F000102",
  "entity_display_name": "Ghee",
  "conflict_type": "DOSHA",
  "conflict_sub_type": "DOSHA-INTRA",
  "severity": "HIGH",
  "field": "dosha_effect.kapha",
  "conflicting_values": [
    {
      "value": "Pacifies",
      "source_dataset": "init_kg.py (AyurKOSH-derived)",
      "source_tier": 2,
      "trust_score_at_conflict": 0.70,
      "ingested_at": "2026-03-26T00:00:00Z"
    },
    {
      "value": "Aggravates",
      "source_dataset": "ayurvedic_food_dishes_dataset_large.csv",
      "source_tier": 4,
      "trust_score_at_conflict": 0.00,
      "ingested_at": "2026-03-26T00:00:00Z"
    }
  ],
  "resolution": "Pacifies",
  "resolution_method": "tier4_source_discard",
  "resolved_by": "automated",
  "resolved_at": "2026-05-16T10:00:00Z",
  "clinician_reviewed": false,
  "dispute_raised": false,
  "pipeline_impact": ["diet_generation", "knowledge_graph"],
  "notes": "Tier 4 source (fabricated macros dataset) discarded. AyurKOSH Tier 2 value retained."
}
```

### 6.2 Storage

- Format: NDJSON (newline-delimited JSON), one entry per line
- Location: `backend/data/audit/conflict_audit_log.ndjson`
- Retention: Permanent (never delete)
- Access: Append-only in production

### 6.3 Resolution Method Codes

| Code | Meaning |
|---|---|
| `tier4_source_discard` | Tier 4 value removed; higher-tier value retained |
| `trust_tier_priority` | Higher tier value won |
| `source_priority_order` | Named source priority order applied within same tier |
| `usda_primary` | USDA used as primary nutritional source |
| `indb_primary` | INDB (converted) used as primary nutritional source |
| `unit_conversion_kj_to_kcal` | kJ→kcal correction applied |
| `unanimous_remaining_sources` | All non-Tier-4 sources agreed after Tier 4 discard |
| `caraka_canonical_with_variants` | Caraka canonical; classical variants stored |
| `escalated_to_clinician` | Cannot resolve algorithmically |
| `clinician_resolved` | Expert review completed |
| `context_dependent` | Classical vs. disease-specific context; both stored |

---

## 7. Re-Ingestion Safety Protocol

### 7.1 Rule RSAF-01: Canonical ID Lookup Before MERGE

```python
def ingest_food(row):
    canonical_id = registry.get_by_alias(normalize_name(row.food_name))
    if canonical_id is None:
        canonical_id = registry.lookup_or_create(EntityType.FOOD, row.food_name)
    merge_food_node(canonical_id, row)  # Idempotent MERGE, not INSERT
```

### 7.2 Rule RSAF-02: Trust Tier Filter at Entry

```python
class DataIngestionPipeline:
    def load_dataset(self, filepath: str, declared_tier: int) -> pd.DataFrame:
        DataIngestionGuard.validate_source(filepath)  # Raises if quarantined
        if declared_tier == 4:
            raise TierViolationError(f"BLOCKED: Tier 4 dataset cannot be loaded: {filepath}")
        return pd.read_csv(filepath)
```

### 7.3 Rule RSAF-03: Conflict Log Prevents Overwriting Resolved Conflicts

```python
def write_field_value(canonical_id, field, value, source, tier):
    existing_resolution = query_conflict_log(canonical_id, field)
    if existing_resolution:
        if tier > existing_resolution.winning_tier:
            LOG_INFO(f"Skipping lower-priority value for {canonical_id}.{field}")
            return
        elif tier == existing_resolution.winning_tier and value != existing_resolution.resolution:
            create_new_conflict_record(...)
            return
    write_to_entity_store(canonical_id, field, value, source, tier)
```

### 7.4 Rule RSAF-04: Idempotent MERGE Operations

```cypher
MERGE (f:Food {canonical_id: $canonical_id})
ON CREATE SET f.food_name = $food_name, f.created_at = datetime()
ON MATCH SET f.updated_at = datetime()
-- DO NOT use ON MATCH SET for dosha_effect or trust-tier-governed fields
```

### 7.5 Rule RSAF-05: Pipeline Run Registry

Every pipeline run MUST be logged to `backend/data/audit/pipeline_runs.ndjson`:

```json
{
  "run_id": "RUN-20260516-script_name",
  "script": "backend/scripts/enrich_dosha_rules.py",
  "source_datasets": ["dosha_food_rules_v2.csv"],
  "rows_processed": 7500,
  "conflicts_detected": 0,
  "tier4_rows_blocked": 0,
  "run_at": "ISO-8601",
  "git_commit": "SHA of HEAD",
  "status": "SUCCESS"
}
```

---

## Appendix A: Quick Reference

### A.1 Conflict Priority Order — Ayurvedic Properties

| Rank | Source | Tier |
|---|---|---|
| 1 | Caraka Samhita (page-cited) | 2 |
| 2 | Sushruta Samhita (page-cited) | 2 |
| 3 | Ashtanga Hridayam (page-cited) | 2 |
| 4 | Ayurvedic Pharmacopoeia of India | 2 |
| 5 | Dr. Joshi PDFs (clinician-reviewed) | 2 |
| 6 | AyurKOSH Dataset | 2 |
| 7 | AyurGenixAI (cited rows) | 2 |
| 8 | prototype_110 (validated) | 3 |
| PROHIBITED | ayurvedic_food_dishes_dataset_large.csv | 4 |

### A.2 Conflict Priority Order — Nutritional Values

| Rank | Source | Tier |
|---|---|---|
| 1 | USDA FoodData Central 2025 | 1 |
| 2 | INDB (post kJ→kcal conversion) | 1 |
| 3 | IFCT 2017 | 1 |
| null | Absent from all Tier 1 sources | — |
| PROHIBITED | ayurvedic_food_dishes_dataset_large.csv | 4 |

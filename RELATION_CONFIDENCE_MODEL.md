# RELATION CONFIDENCE MODEL — RasaCare Knowledge Graph
**Version:** 2.0  
**Date:** 2026-05-16  
**Status:** Implementation-Grade Specification  
**Depends on:** `KG_V2_ONTOLOGY.md`, `DATASET_TRUST_HIERARCHY.md`  
**Grounded in:** `backend/app/services/kg_service.py`, `backend/kg/neo4j_writer.py`, `backend/scripts/fix_kg_conflicts.py`, `backend/app/services/diet/scorer.py`

---

## 1. Purpose

The current KG stores edges as `:RELATION {type: "PACIFIES"}` with only `{type, source}` properties. This means:
- Every edge has implicit confidence = 1.0 (not stored, not calculated)
- No evidence level — "Charaka Samhita" and "LLM extraction" are treated identically
- No conflict detection — contradicting edges coexist silently
- `kg_service.py` returns the first matched edge; no quality weighting

This spec defines the confidence model that will make KG edges meaningful in scoring and safety filtering.

---

## 2. Evidence Level Taxonomy (6 Levels)

All edges in the V2 KG MUST have an `evidence_level` property drawn from this controlled vocabulary.

| Level | Code | Base Confidence | Description | Examples |
|---|---|---|---|---|
| 1 | `classical_text` | **0.95** | Direct quote from a Samhita or Ayurvedic Pharmacopoeia; sutra/chapter/verse cited | Charaka Samhita Ch. 27, Bhavaprakasha, Ayurvedic Pharmacopoeia of India |
| 2 | `peer_reviewed` | **0.85** | Published in a peer-reviewed journal with DOI; study design stated | PubMed indexed papers, IEEE DataPort publications |
| 3 | `expert_clinical` | **0.75** | Named licensed Ayurvedic practitioner (Vaidya) with documented clinical experience | Dr. Joshi SHREEAROGYAM series (Tier 2 source) |
| 4 | `curated_dataset` | **0.60** | Team-curated or institutional dataset without formal peer review | AyurGenixAI dataset (cited rows), ayurveda_food_prototype_110.csv (validated entries) |
| 5 | `ml_extracted` | **0.40** | LLM-extracted from text sources; not manually verified | `DevDataset/.../llm_extracted_output/joshi_pathya_apathya.csv` |
| 6 | `heuristic` | **0.30** | Derived by rule inference, nutritional proxy, or algorithmic computation | `dosha_rules.py` inference from rasa/virya/vipaka combination |

**Hard floor for Tier 4 sources:** Any edge sourced from a Tier 4 dataset (per `DATASET_TRUST_HIERARCHY.md`) MUST have its confidence overridden to `0.00` and the `disputed` flag set to `true`, regardless of evidence_level.

---

## 3. Confidence Calculation Formula

The confidence stored on each edge is calculated once at ingestion time. It is NOT recalculated at query time (except during conflict re-evaluation).

### 3.1 Base Formula

```
confidence = clamp(base_confidence + Σ adjustments, 0.00, 1.00)
```

where `base_confidence` is determined by the `evidence_level` (Section 2).

### 3.2 Adjustments (additive, applied in order)

| Adjustment | Value | Condition |
|---|---|---|
| Multi-classical agreement | +0.05 | Same value confirmed by ≥2 different Samhitas (Charaka + Sushruta, etc.) |
| Cross-source agreement | +0.05 | Same value confirmed by ≥2 independent Tier 2 sources |
| Clinician verified | +0.10 | `clinician_verified = true` set by licensed Vaidya |
| LLM confidence HIGH | -0.05 | `evidence_level = ml_extracted` AND extraction confidence tag = HIGH |
| LLM confidence MEDIUM | -0.15 | `evidence_level = ml_extracted` AND extraction confidence tag = MEDIUM |
| LLM confidence LOW | -0.25 | `evidence_level = ml_extracted` AND extraction confidence tag = LOW |
| Single source only | -0.05 | Only one source supports this edge; no cross-validation available |
| Tier 4 source involved | Override → 0.00 | Source dataset is Tier 4; overrides all other calculations |
| Source not citeable | -0.10 | Source is string description without verifiable DOI/sutra/page reference |

### 3.3 Calculation Examples

**Example 1 — Turmeric PACIFIES Pitta (Caraka Samhita + AyurKOSH agree):**
```
base_confidence = 0.95  (classical_text)
+ 0.05  (cross-source agreement: AyurKOSH also lists Pitta-pacifying)
+ 0.00  (not clinician-verified in system yet)
= clamp(1.00, 0.00, 1.00) = 1.00 → capped at 1.00
```

**Example 2 — Joshi LLM extraction: Bitter Gourd BENEFICIAL_FOR T2DM (confidence HIGH):**
```
base_confidence = 0.75  (expert_clinical — Dr. Joshi is the source)
- 0.05  (LLM extraction with HIGH tag)
= 0.70
```

**Example 3 — Rule-inferred dosha effect from rasa/virya/vipaka combination:**
```
base_confidence = 0.30  (heuristic)
- 0.05  (single source; no cross-validation)
= 0.25
```

**Example 4 — Value from ayurvedic_food_dishes_dataset_large.csv (Tier 4):**
```
Override: confidence = 0.00  (Tier 4 source; hard override)
```

---

## 4. Conflict Detection and DISPUTED Status

### 4.1 DISPUTED Trigger Conditions

An edge is flagged `disputed = true` when ANY of the following conditions hold:

1. **Hard conflict**: A contradicting edge exists between the same (source_node, target_node) pair with the same relationship type. Example: `:Food {name:"ghee"}-[:PACIFIES]->:Dosha{name:"vata"}` AND `:Food {name:"ghee"}-[:AGGRAVATES]->:Dosha{name:"vata"}`.

2. **Low-confidence isolated edge**: `confidence < 0.30` AND no higher-confidence corroborating edge exists.

3. **Tier 4 contamination**: The edge was ingested from a Tier 4 source (auto-flagged during ingestion).

4. **Structural impossible pair**: Edge asserts a relationship that violates ontological constraints. Example: a food simultaneously has `HAS_VIRYA -> Ushna` AND `HAS_VIRYA -> Sheeta` (Virya is binary).

### 4.2 DISPUTED Behavior in Production

- `disputed = true` edges are EXCLUDED from `KGService.score_food()` by default
- They are NOT deleted — they remain in the graph for audit purposes
- They appear in `/api/v1/kg/conflicts` audit endpoint
- A food with ALL dosha-effect edges disputed has `kg_score = 0.0` and a `"kg_data_unavailable"` flag in the API response
- `fix_kg_conflicts.py` MUST be run after every ingestion to identify new disputed edges

### 4.3 Detection Cypher (run post-ingestion)

```cypher
-- Find contradicting PACIFIES/AGGRAVATES pairs
MATCH (f:Entity:Food)-[r1:PACIFIES]->(d:Entity:Dosha)
MATCH (f)-[r2:AGGRAVATES]->(d)
WHERE f.canonical_id = r1.source_entity_id
SET r1.disputed = true, r2.disputed = true
RETURN f.canonical_name, d.canonical_name, r1.confidence, r2.confidence

-- Find isolated low-confidence edges
MATCH ()-[r:PACIFIES|AGGRAVATES|NEUTRAL_FOR]->()
WHERE r.confidence < 0.30 AND r.disputed = false
SET r.disputed = true
RETURN count(r) as newly_disputed
```

---

## 5. Multi-Hop Confidence Propagation

For query patterns that traverse multiple relationship hops (e.g., Food → Dosha → Disease), confidence must be propagated across the path.

### 5.1 Propagation Formula

```
path_confidence = min(c₁, c₂, ..., cₙ) × (0.9 ^ (hop_count - 1))
```

Where:
- `c₁, c₂, ..., cₙ` are the confidence values of each edge in the path
- `hop_count` is the number of edges traversed (1-hop = no decay)
- The `0.9` factor models the epistemic uncertainty introduced by each additional inference step

### 5.2 Propagation Examples

**1-hop (direct):** Food PACIFIES Dosha — `confidence = c₁` (no decay)

**2-hop:** Food PACIFIES Dosha × Dosha ASSOCIATED_WITH Disease  
`path_confidence = min(0.90, 0.75) × 0.9 = 0.75 × 0.9 = 0.675`

**3-hop:** Food CONTAINS Compound × Compound BENEFICIAL_FOR Disease × Disease AFFECTS Dhatu  
`path_confidence = min(0.85, 0.70, 0.65) × 0.9² = 0.65 × 0.81 = 0.527`

### 5.3 Path Confidence Cypher Pattern

```cypher
MATCH path = (f:Entity:Food)-[r1:PACIFIES|AGGRAVATES]->(d:Entity:Dosha)-[r2]->(dis:Entity:Disease)
WHERE f.canonical_id = $food_id
  AND ALL(r IN relationships(path) WHERE r.disputed = false)
WITH f, dis, [r IN relationships(path) | r.confidence] AS confidences,
     length(path) AS hops
WITH f, dis, confidences,
     REDUCE(m = 1.0, c IN confidences | CASE WHEN c < m THEN c ELSE m END) AS min_conf,
     hops
RETURN f.canonical_name, dis.canonical_name,
       round(min_conf * (0.9 ^ (hops - 1)) * 1000) / 1000 AS path_confidence
ORDER BY path_confidence DESC
```

---

## 6. Operational Thresholds

These thresholds govern how the diet generator and clinical engine use KG-derived scores.

| Threshold | Range | Behavior |
|---|---|---|
| **Primary recommendation** | ≥ 0.70 | KG score used directly in composite food scoring; no warning |
| **Secondary with warning** | 0.50 – 0.69 | Used with reduced weight (50% of normal KG weight); response includes `"kg_confidence": "moderate"` |
| **Reference only** | 0.30 – 0.49 | Not used in scoring; shown in food metadata as informational |
| **Excluded** | < 0.30 | Not shown to user; not used in any scoring |
| **DISPUTED** | `disputed = true` | Always excluded regardless of confidence value |

### 6.1 KG Score Calculation in `kg_service.py`

The V2 `score_food()` method MUST apply these thresholds:

```python
def score_food(self, food_name: str, dosha: str) -> float:
    result = self.query("""
        MATCH (f:Entity:Food)
        WHERE $food_name IN f.aliases OR toLower(f.canonical_name) = toLower($food_name)
        MATCH (f)-[r:PACIFIES|AGGRAVATES|NEUTRAL_FOR]->(d:Entity:Dosha {canonical_name: $dosha})
        WHERE r.disputed = false AND r.confidence >= 0.30
        RETURN type(r) AS effect, r.confidence AS confidence
        ORDER BY r.confidence DESC LIMIT 1
    """, food_name=food_name, dosha=dosha)
    
    if not result:
        return 0.0
    
    effect, confidence = result[0]["effect"], result[0]["confidence"]
    
    # Apply operational threshold scaling
    if confidence >= 0.70:
        weight = 1.0
    elif confidence >= 0.50:
        weight = 0.5
    elif confidence >= 0.30:
        weight = 0.0  # reference only, not scored
    else:
        return 0.0
    
    base_score = -1.0 if effect == "PACIFIES" else 1.0 if effect == "AGGRAVATES" else 0.0
    return base_score * weight * confidence
```

---

## 7. Confidence Thresholds for Clinical Safety

Clinical safety decisions use stricter thresholds than recommendation scoring. These thresholds apply to `CONTRAINDICATED_FOR`, `APATHYA`, and `VIRUDDHA_WITH` edges.

| Use Case | Minimum Confidence | Rationale |
|---|---|---|
| Hard food exclusion (celiac, CKD) | ≥ 0.85 | Safety-critical; only classical_text + clinician_verified |
| Pathya/Apathya classification | ≥ 0.70 | Clinical guidance; expert_clinical or better |
| Viruddha pair detection | ≥ 0.70 | Classical incompatibility; well-documented |
| Drug-food interaction warning | ≥ 0.60 | Safety-informative; expert_clinical acceptable |
| Informational note only | ≥ 0.50 | Low-stakes advisory |
| Not used clinically | < 0.50 | Below clinical threshold |

These thresholds are consumed by `ClinicalConstraintEngine` once it is wired into the diet generator (per `CLINICAL_SAFETY_REPORT.md` CS-001).

---

## 8. Implementation: Edge Property Template

Every edge created by any KG loader MUST use this property structure:

```python
# Template for all KG edge creation in Python (py2neo / neo4j driver)
edge_properties = {
    "confidence": float,          # Calculated per Section 3
    "evidence_level": str,        # One of 6 levels from Section 2
    "source_tier": int,           # 1–4 per DATASET_TRUST_HIERARCHY.md
    "source_ref": str,            # "Charaka Samhita Sutrasthana 27.38" or "joshi_pathya_apathya.csv:row_412"
    "clinician_verified": bool,   # False by default
    "ingested_at": datetime,      # UTC
    "disputed": bool,             # False by default; set True by post-ingest fix_kg_conflicts.py
}
```

### 8.1 Cypher Write Pattern

```cypher
MATCH (f:Entity:Food {canonical_id: $food_id})
MATCH (d:Entity:Dosha {canonical_name: $dosha_name})
MERGE (f)-[r:PACIFIES]->(d)
ON CREATE SET
    r.confidence         = $confidence,
    r.evidence_level     = $evidence_level,
    r.source_tier        = $source_tier,
    r.source_ref         = $source_ref,
    r.clinician_verified = false,
    r.ingested_at        = datetime(),
    r.disputed           = false
ON MATCH SET
    r.updated_at = datetime()
    // Do NOT automatically overwrite confidence on re-ingestion
    // Trust tier guard enforces this — see CONFLICT_RESOLUTION_FRAMEWORK.md Rule RSAF-03
```

---

## 9. Migration: V1 Edges to V2 Confidence Model

Existing `:RELATION {type: "PACIFIES"}` edges have no confidence. The migration assigns confidence based on the available `source` property.

### 9.1 Migration Logic

```cypher
-- Step 1: Convert generic RELATION edges to named types + add confidence
MATCH ()-[r:RELATION]->()
WITH r, r.type AS rel_type, r.source AS source_str
CALL apoc.refactor.setType(r, rel_type) YIELD output AS new_rel

-- Step 2: Assign evidence_level and confidence based on source string
SET new_rel.evidence_level = CASE
    WHEN source_str CONTAINS "Charaka" OR source_str CONTAINS "Sushruta"
         OR source_str CONTAINS "Bhavaprakasha" OR source_str CONTAINS "Ashtanga"
        THEN "classical_text"
    WHEN source_str CONTAINS "joshi" OR source_str CONTAINS "Joshi"
        THEN "expert_clinical"
    WHEN source_str CONTAINS "AyurKOSH" OR source_str CONTAINS "ayurkosh"
        THEN "peer_reviewed"
    WHEN source_str CONTAINS "llm" OR source_str CONTAINS "extracted"
        THEN "ml_extracted"
    ELSE "heuristic"
END

SET new_rel.confidence = CASE new_rel.evidence_level
    WHEN "classical_text"  THEN 0.95
    WHEN "peer_reviewed"   THEN 0.85
    WHEN "expert_clinical" THEN 0.75
    WHEN "curated_dataset" THEN 0.60
    WHEN "ml_extracted"    THEN 0.40
    ELSE 0.30
END

SET new_rel.source_tier = 2  -- default; override manually for Tier 1/3/4 sources
SET new_rel.clinician_verified = false
SET new_rel.ingested_at = datetime()
SET new_rel.disputed = false
```

After migration, run `fix_kg_conflicts.py` to detect and mark disputed edges.

---

## 10. Validation Queries

Run after every ingestion and after migration to verify confidence model integrity.

```cypher
-- Check 1: No edges without confidence
MATCH ()-[r:PACIFIES|AGGRAVATES|NEUTRAL_FOR|BENEFICIAL_FOR|CONTRAINDICATED_FOR]->()
WHERE r.confidence IS NULL
RETURN count(r) AS missing_confidence
// Expected: 0

-- Check 2: No edges with confidence > 1.0 or < 0.0
MATCH ()-[r]->()
WHERE r.confidence IS NOT NULL AND (r.confidence > 1.0 OR r.confidence < 0.0)
RETURN type(r), r.confidence LIMIT 10
// Expected: empty

-- Check 3: No edges without evidence_level
MATCH ()-[r:PACIFIES|AGGRAVATES]->()
WHERE r.evidence_level IS NULL
RETURN count(r) AS missing_evidence_level
// Expected: 0

-- Check 4: Count disputed edges (for monitoring)
MATCH ()-[r:PACIFIES|AGGRAVATES]->()
WHERE r.disputed = true
RETURN count(r) AS disputed_count
// Track over time; decreasing = good

-- Check 5: Confidence distribution (sanity check)
MATCH ()-[r:PACIFIES|AGGRAVATES]->()
WHERE r.disputed = false
RETURN
    count(r) AS total,
    avg(r.confidence) AS mean_confidence,
    min(r.confidence) AS min_confidence,
    max(r.confidence) AS max_confidence
// Expected: mean > 0.60 for a well-sourced graph
```

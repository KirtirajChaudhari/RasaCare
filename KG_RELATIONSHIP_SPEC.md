# KG RELATIONSHIP SPECIFICATION — RasaCare V2
**Version:** 2.0.0  
**Date:** 2026-05-16  
**Status:** Implementation Grade  
**Enforced by:** `backend/etl/KG_V2_INGESTOR.py` (`V2_RELATIONSHIP_TYPES`), `backend/kg/v2/GRAPH_VALIDATION_ENGINE.py`

---

## 1. Overview

This document defines every named relationship type in the RasaCare V2 Knowledge Graph. No anonymous or generic relationships (`RELATION {type: string}`) are permitted. Each section specifies:

- **Source → Target** node type pair
- **Required edge properties** (missing any = write rejected)
- **Inference semantics** (what traversal of this edge means)
- **Clinical weight** (HIGH = feeds recommendation scoring; LOW = audit/display only)
- **Allowed source_types** (provenance tier restriction)
- **Forbidden usage** (patterns explicitly prohibited)

---

## 2. Node Type Reference

| Label | canonical_id Prefix | Description |
|-------|---------------------|-------------|
| `:Entity:Food` | `F` | Ingested food item or ingredient |
| `:Entity:Herb` | `H` | Medicinal herb or botanical |
| `:Entity:Dosha` | `D` / `DO` | Vata, Pitta, or Kapha |
| `:Entity:Nutrient` | `ND` | Nutritional component (protein, fat, etc.) |
| `:Entity:AyurvedicProperty` | `AP` | Rasa, Virya, Vipaka, Guna value node |
| `:Entity:Condition` | `CL` | Medical/Ayurvedic condition |
| `:Entity:Symptom` | `SY` | Symptom node |
| `:Entity:ClinicalConstraint` | `CC` | Hard clinical exclusion rule |
| `:SourceDocument` | `SD` | Source PDF, CSV, or web document |
| `:ExtractionRun` | `ER` | Pipeline execution record |
| `:Entity:PreparationMethod` | `PM` | Cooking/preparation method |
| `:Entity:Region` | `RG` | Geographic/cultural region |
| `:Entity:DoshaProfile` | `DP` | Patient prakriti profile |

---

## 3. Dosha-Effect Relationships

### 3.1 PACIFIES

**Source → Target:** `:Food`|`:Herb` → `:Dosha`  
**Meaning:** This food/herb tends to reduce or balance the target dosha when consumed appropriately.  
**Clinical Weight:** HIGH — directly included in recommendation scoring  
**Minimum Confidence for Scoring:** 0.50  

**Required Edge Properties:**
```
confidence:         float [0.0, 1.0]  — from RELATION_CONFIDENCE_MODEL.md
evidence_level:     string            — "classical_text" | "peer_reviewed" | "expert_clinical" | "curated_dataset" | "llm_extracted" | "heuristic"
source_tier:        int [1, 4]
source_name:        string
source_ref:         string            — full citation (e.g., "Charaka Samhita Sutrasthana 25.38")
extraction_method:  string
ingested_at:        datetime (ISO-8601)
disputed:           boolean           — false unless CONFLICT_RESOLVER marked it disputed
created_by_script:  string
```

**Allowed source_types:** all (classical_text preferred for Tier-2 sources)  
**Forbidden:** Cannot coexist with `AGGRAVATES` edge to same dosha from same source at same confidence level — that's a conflict requiring `CONFLICT_RESOLVER`

---

### 3.2 AGGRAVATES

**Source → Target:** `:Food`|`:Herb` → `:Dosha`  
**Meaning:** This food/herb tends to increase or imbalance the target dosha.  
**Clinical Weight:** HIGH — food is penalized in scoring if it aggravates patient's dominant dosha  
**Minimum Confidence for Scoring:** 0.50  

**Required Edge Properties:** same as PACIFIES  

**Forbidden:** Cannot have `AGGRAVATES` + `PACIFIES` edges to the same dosha from the same source. If detected, `CONFLICT_RESOLVER` must resolve or mark both as `disputed=true`.

---

### 3.3 NEUTRAL_FOR

**Source → Target:** `:Food`|`:Herb` → `:Dosha`  
**Meaning:** Classical texts explicitly state this food is neutral for this dosha (not unknown — explicitly neutral).  
**Clinical Weight:** MEDIUM — contributes 0.0 delta to scoring (neither benefit nor penalty)  
**Minimum Confidence for Scoring:** 0.60 (higher threshold — neutral claims are often weakly sourced)  

**Required Edge Properties:** same as PACIFIES  

**Key distinction:** Absence of `PACIFIES`/`AGGRAVATES` edge ≠ neutral. `NEUTRAL_FOR` is a positive assertion from a classical source. Unknown foods have no dosha edges at all.

---

## 4. Ayurvedic Property Relationships

### 4.1 HAS_RASA

**Source → Target:** `:Food`|`:Herb` → `:AyurvedicProperty:Rasa`  
**Meaning:** This food has this taste classification per Ayurvedic theory.  
**Clinical Weight:** MEDIUM — used by RULE_RECONCILIATION_ENGINE to validate dosha predictions  
**Minimum Confidence:** 0.40 (rasa classifications are relatively stable across sources)  

**Required Properties:** confidence, evidence_level, source_tier, source_name, ingested_at, disputed  
**Allowed source_types:** `classical_text` (Tier 2) strongly preferred; peer_reviewed acceptable  
**Forbidden:** `llm_extracted`-only source for `HAS_RASA` — must have at least one classical_text secondary source

---

### 4.2 HAS_VIRYA

**Source → Target:** `:Food`|`:Herb` → `:AyurvedicProperty:Virya`  
**Meaning:** This food has this potency (hot/cold thermal quality).  
**Clinical Weight:** MEDIUM — virya directly influences dosha effect predictions  
**Minimum Confidence:** 0.40  

**Required Properties:** same as HAS_RASA  
**Note:** Only two valid Virya target nodes: AP000007 (ushna) and AP000008 (sheeta). Any other target = ontology violation.

---

### 4.3 HAS_VIPAKA

**Source → Target:** `:Food`|`:Herb` → `:AyurvedicProperty` (Rasa node used for vipaka)  
**Meaning:** This food has this post-digestive taste effect.  
**Clinical Weight:** LOW — used in advanced Ayurvedic analysis; not in primary scoring  
**Note:** When missing, `RULE_RECONCILIATION_ENGINE` infers vipaka from rasa (with −0.05 confidence penalty)

---

### 4.4 HAS_GUNA

**Source → Target:** `:Food`|`:Herb` → `:AyurvedicProperty:Guna`  
**Meaning:** This food has this quality (heavy/light, dry/moist, etc.).  
**Clinical Weight:** LOW  
**Note:** Multiple HAS_GUNA edges to different Guna nodes allowed (a food can have multiple gunas).

---

## 5. Clinical Relationships

### 5.1 IS_PATHYA_FOR

**Source → Target:** `:Food`|`:Herb` → `:Condition`  
**Meaning:** This food is recommended (pathya = beneficial) for patients with this condition per Ayurvedic clinical texts.  
**Clinical Weight:** HIGH — positive signal for condition-specific recommendations  
**Minimum Confidence for Scoring:** 0.65  

**Required Properties:** all mandatory provenance fields + `source_ref` (must cite specific text)  
**Allowed source_types:** `classical_text`, `expert_clinical`, `peer_reviewed` only  
**Forbidden:** `heuristic` or `llm_extracted`-only source for IS_PATHYA_FOR  

---

### 5.2 IS_APATHYA_FOR

**Source → Target:** `:Food`|`:Herb` → `:Condition`  
**Meaning:** This food is explicitly contraindicated (apathya = harmful) for this condition.  
**Clinical Weight:** CRITICAL — acts as veto; food is excluded from ANY recommendation for patients with this condition regardless of other scores  
**Minimum Confidence for Scoring:** 0.50 (lower threshold — safety-first; false positive exclusion preferred over false negative)  
**Minimum source_tier:** ≤ 2  

**Required Properties:** all mandatory fields + `source_ref`  
**Allowed source_types:** `classical_text`, `expert_clinical`, `peer_reviewed` only  
**Forbidden:** `heuristic`, `user_input`, or `llm_extracted`-only

---

### 5.3 CONTRAINDICATED_FOR

**Source → Target:** `:Food`|`:Herb` → `:ClinicalConstraint` OR `:Condition`  
**Meaning:** Western biomedical contraindication (drug-food interaction, allergen, disease-specific).  
**Clinical Weight:** CRITICAL — veto with audit log entry; overrides Ayurvedic recommendations  
**Source requirement:** Must originate from `peer_reviewed` source (Tier 1/2)  

**Required Properties:** confidence, source_tier, source_name, ingested_at, disputed  
**Note:** This relationship type bridges Ayurvedic and biomedical knowledge. Use IS_APATHYA_FOR for purely Ayurvedic contraindications; CONTRAINDICATED_FOR for biomedical ones.

---

### 5.4 BENEFICIAL_FOR

**Source → Target:** `:Food`|`:Herb` → `:Condition`  
**Meaning:** Weak beneficial association (not as strong as IS_PATHYA_FOR). May include nutritional benefit evidence.  
**Clinical Weight:** MEDIUM — positive signal but not a primary therapeutic recommendation  
**Note:** Use IS_PATHYA_FOR for strong classical recommendations; BENEFICIAL_FOR for weaker evidence.

---

### 5.5 TREATS

**Source → Target:** `:Herb` → `:Condition` (herbs only, not foods)  
**Meaning:** Strong therapeutic indication from classical texts (NOT a cure claim — means "used in treatment of").  
**Clinical Weight:** MEDIUM (informational for clinicians; not surfaced to patients directly)  
**Forbidden:** `(Food)-[:TREATS]->(Condition)` — foods use IS_PATHYA_FOR, not TREATS

---

### 5.6 VIRUDDHA_WITH

**Source → Target:** `:Food` → `:Food`  
**Meaning:** These two foods are incompatible per Viruddha Ahara doctrine (Charaka Samhita Sutrasthana 26).  
**Clinical Weight:** MEDIUM — surfaced as a warning in diet plans that combine these foods  
**Required Properties:** confidence, source_ref (must cite Sutrasthana 26 or equivalent), source_tier

---

## 6. Provenance and Structural Relationships

### 6.1 ALIAS_OF

**Source → Target:** `:Entity` → `:Entity` (same entity type)  
**Meaning:** The source node is an alternate name/script version of the target node. Target is the canonical node (lower canonical_id sequence).  
**Clinical Weight:** NONE — structural only  
**Note:** Prefer the `canonical_aliases` array property over ALIAS_OF edges for performance. ALIAS_OF edges are created only when an alias was previously an independent node (V1 migration artifact).

---

### 6.2 DERIVED_FROM

**Source → Target:** `:Entity` → `:Entity`  
**Meaning:** The source entity is derived from / processed form of the target (e.g., "Ghee" derived from "Milk").  
**Clinical Weight:** LOW — used in provenance tracing  

---

### 6.3 EXTRACTED_FROM

**Source → Target:** `:Entity` → `:SourceDocument`  
**Meaning:** The source node's properties were extracted from this source document.  
**Clinical Weight:** NONE — provenance tracing only  

---

### 6.4 SUPPORTED_BY

**Source → Target:** Relationship → `:SourceDocument`  
**Note:** Neo4j does not natively support edges-to-edges. SUPPORTED_BY is modeled as a relationship from the *subject* entity to a SourceDocument node with a property referencing the edge ID. Implementation uses APOC if relationship-to-node links are needed.

---

### 6.5 DISPUTED_BY

**Source → Target:** `:Entity` → `:ConflictRecord` (virtual node, audit-only)  
**Meaning:** This entity's property is involved in an unresolved conflict.  
**Note:** In practice, disputes are tracked via the `disputed=true` edge property + `conflict_resolutions.ndjson` audit log. DISPUTED_BY edges are optional enrichment for graph-native dispute querying.

---

## 7. Stage 4 Additional Relationship Types

### 7.1 MAY_SUPPORT

**Source → Target:** `:Food`|`:Herb` → `:Condition`  
**Meaning:** Weaker than BENEFICIAL_FOR. Probabilistic support exists but below evidence threshold.  
**Clinical Weight:** LOW — advisory only; never the sole basis for recommendation  
**Allowed confidence range:** 0.20 – 0.50 (above 0.50 should be BENEFICIAL_FOR instead)

---

### 7.2 REQUIRES_REVIEW

**Source → Target:** `:Food`|`:Herb` → `:Condition`|`:Dosha`  
**Meaning:** A candidate relationship exists but requires clinician validation before activation.  
**Clinical Weight:** NONE — invisible to recommendation engine  
**Access:** DOCTOR role only  

---

### 7.3 AGGRAVATES_DISEASE

**Source → Target:** `:Food`|`:Herb` → `:Condition`  
**Meaning:** This food may worsen this condition (not a contraindication — a weaker association).  
**Clinical Weight:** MEDIUM — negative signal for condition-targeted plans  

---

## 8. Forbidden Patterns

The following combinations are ontology violations and are blocked by `GRAPH_VALIDATION_ENGINE.py`:

| Pattern | Reason |
|---------|--------|
| `(Food)-[:TREATS]->(Condition)` | TREATS is herbs-only |
| `(Food)-[:PACIFIES]->(Condition)` | PACIFIES is dosha-only |
| `(Food)-[:AGGRAVATES]->(Condition)` | AGGRAVATES is dosha-only |
| `(Dosha)-[:PACIFIES]->()` | Doshas don't pacify things |
| `()-[:IS_APATHYA_FOR {source_tier: 3}]->()` | Clinical exclusions must be Tier 1/2 |
| `()-[:IS_APATHYA_FOR {disputed: true}]->()` | Disputed exclusions cannot be used as vetoes |
| Any `RELATION {type: string}` edge | V1 pattern; fully prohibited in V2 |

---

## 9. Confidence Minimums Summary

| Relationship | Minimum for Scoring | Notes |
|-------------|---------------------|-------|
| PACIFIES | 0.50 | Below 0.30 = excluded entirely |
| AGGRAVATES | 0.50 | — |
| NEUTRAL_FOR | 0.60 | Higher because neutral claims are often weakly sourced |
| IS_PATHYA_FOR | 0.65 | Strong therapeutic claim |
| IS_APATHYA_FOR | 0.50 | Safety-first; lower threshold is intentional |
| CONTRAINDICATED_FOR | 0.50 | Same safety reasoning |
| BENEFICIAL_FOR | 0.55 | — |
| HAS_RASA | 0.40 | Classification, not clinical |
| HAS_VIRYA | 0.40 | — |
| VIRUDDHA_WITH | 0.60 | — |
| MAY_SUPPORT | 0.20 | Advisory only |

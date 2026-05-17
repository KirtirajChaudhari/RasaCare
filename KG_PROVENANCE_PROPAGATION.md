# KG PROVENANCE PROPAGATION — RasaCare V2
**Version:** 1.0.0  
**Date:** 2026-05-16  
**Status:** Implementation Grade  
**Implemented by:** `backend/kg/v2/EDGE_CONFIDENCE_ENGINE.py`  
**Specified in:** `RELATION_CONFIDENCE_MODEL.md` (base formula), this document (graph extension)

---

## 1. Problem Statement

Every recommendation produced by RasaCare must be traceable to its source evidence. A recommendation without a provenance chain is indistinguishable from a hallucination. This document specifies how provenance propagates through inference chains in the V2 knowledge graph.

Three propagation problems require separate solutions:

1. **Confidence propagation** — How does the confidence of a multi-hop inference relate to the individual edge confidences?
2. **Evidence inheritance** — Which provenance properties must carry forward from source document to recommendation output?
3. **Rollback lineage** — Given a bad recommendation, how do we trace it back to its source dataset row?

---

## 2. Confidence Propagation Formula

### 2.1 Single-Edge Confidence

Each edge carries a `confidence` float in [0.0, 1.0] computed at ingestion time by `SOURCE_TRUST_SCORER.py`:

```
confidence = base(source_type) + extraction_delta + clinician_delta
```

Where:
- `base(classical_text) = 0.95`, `base(peer_reviewed) = 0.90`, ..., `base(heuristic) = 0.40`
- `extraction_delta` ∈ {+0.05 for dataset_lookup, 0.00 for classical_text, ..., −0.25 for unknown}
- `clinician_delta` = +0.10 if `clinician_verified = true`

Full formula in `RELATION_CONFIDENCE_MODEL.md`.

### 2.2 Multi-Hop Path Confidence

For an inference chain of N edges with confidences c₁, c₂, ..., cₙ:

```
path_confidence = min(c₁, c₂, ..., cₙ) × (0.9^(hop_count - 1))
```

**Intuition:**
- The minimum enforces that the weakest link bounds the entire chain.
- The decay factor `0.9^(n-1)` penalizes longer inference chains, since each additional hop introduces uncertainty.

**Example:**
- Direct edge: `(Ghee)-[:PACIFIES {confidence: 0.95}]->(Pitta)` → path_confidence = 0.95
- 2-hop: `(Ghee)-[:HAS_RASA {confidence: 0.90}]->(Madhura)-[:PACIFIES {confidence: 0.85}]->(Pitta)` → path_confidence = min(0.90, 0.85) × 0.9¹ = 0.85 × 0.9 = **0.765**
- 3-hop: additional decay → multiply by 0.9 again

### 2.3 Evidence Combination (Multiple Sources)

When multiple independent edges support the same (food, dosha, effect) claim:

```
combined_confidence = 1 - Π(1 - cᵢ) for all supporting edges
```

This is the noisy-OR model: independent evidence combines multiplicatively in belief, not additively.

**Example:** Two PACIFIES edges for Ghee→Pitta:
- Edge 1: confidence 0.95 (Charaka Samhita)
- Edge 2: confidence 0.80 (AyurKOSH dataset)

```
combined = 1 - (1 - 0.95) × (1 - 0.80) = 1 - 0.05 × 0.20 = 1 - 0.01 = 0.99
```

### 2.4 Trust Decay by Source Type

Maximum confidence caps applied before propagation:

| source_type | Max Confidence Cap |
|-------------|-------------------|
| classical_text | 0.95 |
| peer_reviewed | 0.90 |
| expert_clinical | 0.80 |
| curated_dataset | 0.70 |
| llm_extracted | 0.65 |
| heuristic | 0.40 |
| user_input | 0.30 |

An LLM-extracted edge with base confidence 0.75 is capped to 0.65 regardless.

---

## 3. Evidence Inheritance Rules

### 3.1 Required Propagation Fields

When an inference chain leads to a recommendation, these fields MUST be present in the `ProvenanceTrace` attached to the recommendation:

| Field | Source | Notes |
|-------|--------|-------|
| `source_name` | Highest-confidence edge in chain | Human-readable citation |
| `source_ref` | Highest-confidence edge | Full citation (sutra, page, etc.) |
| `evidence_level` | Highest-confidence edge | "classical_text", etc. |
| `confidence` | Computed (Section 2) | Path or combined confidence |
| `ingested_at` | Earliest edge in chain | When this evidence entered the system |
| `extraction_method` | Highest-confidence edge | How the original data was extracted |
| `disputed` | Any edge in chain | True if ANY edge is disputed |
| `clinician_verified` | Any edge in chain | True if ANY edge is clinician-verified |

### 3.2 Inheritance Priority

When multiple edges in a chain have conflicting provenance (different sources, different tiers), the `ProvenanceTrace` uses the **highest-confidence, lowest-tier** edge as the primary citation.

Example: if an inference uses one classical_text edge (confidence 0.95) and one llm_extracted edge (confidence 0.55), the classical_text edge is cited.

### 3.3 Disputed Edge Propagation Block

If ANY edge in an inference chain has `disputed = true`:
- `path_confidence` is forced to 0.0
- The chain is excluded from recommendation scoring
- The `ProvenanceTrace` records `disputed = true` and `dispute_reason`

This is unconditional — there is no override for disputed edges.

---

## 4. ProvenanceTrace Schema

Every recommendation output must carry a `ProvenanceTrace`:

```python
@dataclass
class ProvenanceTrace:
    canonical_id: str               # Which food/herb entity
    entity_name: str                # Display name
    dosha_or_condition: str         # What the inference is about
    inference_type: str             # "direct_edge" | "rasa_inference" | "pathya_rule"
    path_length: int                # Number of hops
    path_confidence: float          # Final confidence (Section 2)
    individual_confidences: list[float]
    primary_source_name: str
    primary_source_ref: str
    primary_evidence_level: str
    all_source_names: list[str]     # All sources in chain
    disputed: bool
    clinician_verified: bool
    ingested_at_earliest: str       # ISO-8601
    pipeline_run_id: str            # Which pipeline run created the primary edge
```

---

## 5. Rollback Lineage System

### 5.1 Lineage Components

A complete rollback lineage for any recommendation consists of:

```
Recommendation
  └── ProvenanceTrace.pipeline_run_id
       └── backend/data/audit/pipeline_runs.ndjson [run record]
            ├── source_datasets[].path → original CSV file
            ├── source_datasets[].sha256 → file integrity check
            └── source_datasets[].row_index → specific row that created the edge
                 └── DevDataset/ or backend/data/ → raw source data
                      └── (for llm_extracted) DevDataset/llm_extractions/.../metadata.json
                           └── extraction_model, prompt_version, temperature
```

### 5.2 Audit Log Trail

Three NDJSON logs jointly constitute the full audit trail:

| Log | Path | Captures |
|-----|------|---------|
| Pipeline runs | `backend/data/audit/pipeline_runs.ndjson` | Which source → how many nodes/edges created/updated |
| Conflict resolutions | `backend/data/audit/conflict_resolutions.ndjson` | Which conflicts were resolved, how, by which source tier |
| Clinical exclusions | `backend/data/audit/clinical_safety_exclusions.ndjson` | Which foods were excluded for which conditions |

### 5.3 Replay Protocol

To replay the provenance chain for a specific recommendation:

1. Get `pipeline_run_id` from `ProvenanceTrace`
2. Read the matching record from `pipeline_runs.ndjson`
3. Load the source CSV at `source_datasets[].path` using the recorded `sha256` to verify integrity
4. Filter to `row_index` to find the exact source row
5. If LLM-extracted: load `DevDataset/llm_extractions/{extraction_id}/metadata.json` for model/prompt version
6. If conflict resolution was applied: load the matching record from `conflict_resolutions.ndjson`

---

## 6. Inference Trace Examples

### 6.1 Classical Text — Direct Edge

```
Patient prakriti: Pitta
Recommended food: Ghee (F000001)
Recommendation basis: PACIFIES(Pitta)

ProvenanceTrace:
  inference_type: "direct_edge"
  path_length: 1
  path_confidence: 0.95
  primary_source_name: "Charaka Samhita"
  primary_source_ref: "Charaka Samhita Sutrasthana 25.38"
  primary_evidence_level: "classical_text"
  disputed: false
  clinician_verified: false
```

### 6.2 Rasa-Inferred — 2-Hop

```
Patient prakriti: Pitta
Candidate food: New food, no direct PACIFIES edge
Inference: food HAS_RASA madhura; madhura is known to PACIFY pitta

ProvenanceTrace:
  inference_type: "rasa_inference"
  path_length: 2
  individual_confidences: [0.70, 0.90]  -- [HAS_RASA, rasa→dosha rule]
  path_confidence: 0.70 × 0.9 = 0.63
  primary_evidence_level: "curated_dataset"  -- source of HAS_RASA edge
  disputed: false
```

### 6.3 LLM-Extracted — Confidence Capped

```
Source: Dr. Joshi SHREEAROGYAM (llm_extracted)
Edge: food PACIFIES vata
Raw confidence before cap: 0.72
After llm_extracted cap (0.65): 0.65

ProvenanceTrace:
  primary_evidence_level: "llm_extracted"
  path_confidence: 0.65
  primary_source_name: "Dr. Joshi SHREEAROGYAM"
  extraction_method: "llm_extraction"
  disputed: false
  clinician_verified: false
  # Note: this edge must be validated by second source before confidence > 0.65
```

---

## 7. What Constitutes Provenance Failure

A ProvenanceTrace is invalid (recommendation must not be surfaced) if:

1. `disputed = true` on any edge in path
2. `path_confidence = 0.0`
3. `primary_source_name = "unknown"` (unregistered source)
4. `ingested_at_earliest` is missing (untraceable to pipeline run)
5. `inference_type = "rasa_inference"` AND `path_confidence < 0.40` (too weak for rasa-only inference)
6. `inference_type = "llm_extracted_only"` AND `clinician_verified = false` for IS_PATHYA_FOR type edges (single LLM source requires clinical review)

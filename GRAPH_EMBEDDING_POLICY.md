# GRAPH EMBEDDING POLICY — RasaCare V2
**Version:** 1.0.0  
**Date:** 2026-05-16  
**Status:** Implementation Grade

---

## 1. Purpose

This document defines what vector embeddings may and may not do within the RasaCare system. It establishes hard isolation boundaries between the embedding/semantic-search layer and the governed clinical inference graph.

**Core principle:** Embeddings are a retrieval aid, not a knowledge source. The KG is authoritative. Embeddings may never override, supplement, or substitute for KG-governed inference.

---

## 2. What Embeddings MAY Do

| Capability | Description | Scope |
|------------|-------------|-------|
| **Alias expansion** | Surface additional candidate entities for a query term (e.g., "warm milk" → search returns "milk", "go-ksheera") | Pre-retrieval only; must be validated against CANONICAL_ALIAS_REGISTRY |
| **Fuzzy food search** | Help a user find the canonical name for an unfamiliar food | UI/search layer only; result is a canonical_id lookup, not a score |
| **Similar entity discovery** | Find entities with similar nutritional or Ayurvedic property embeddings | For REQUIRES_REVIEW candidate generation only — not for direct recommendations |
| **Document search** | Search source documents (PDFs, CSVs) for relevant passages | Research/audit tooling only; findings must be manually validated |
| **Ontology enrichment proposals** | Suggest new aliases or entity synonyms for human review | Must go through FOOD_ENTITY_RESOLVER.register_alias() with human confirmation |

---

## 3. What Embeddings MAY NEVER Do

The following uses are **permanently prohibited** regardless of embedding quality or confidence:

| Prohibited Use | Risk | Why Blocked |
|----------------|------|-------------|
| **Influence confidence scores** | Inflated confidence for poorly-evidenced claims | Confidence is derived from source_tier + extraction_method only (RELATION_CONFIDENCE_MODEL.md) |
| **Override KG edge existence** | "Embedding says X is like Y, so X should PACIFY Z" | Semantic similarity ≠ clinical equivalence |
| **Supplement missing KG edges** | "No PACIFIES edge exists, but cosine similarity is 0.85" | Absence of evidence is not evidence |
| **Resolve disputed edges** | "Both sources disagree, but embedding clusters them together" | Disputed resolution requires source-tier arbitration, not semantic proximity |
| **Assign provenance** | "This embedding came from classical texts" | Provenance requires structured ProvenanceRecord, not embedding metadata |
| **Clinical exclusion bypass** | "Embedding says this allergen is safe for this prakriti" | CLINICAL_SAFETY_FILTER veto is unconditional |
| **Determine source_tier** | "Embedding quality suggests Tier 1 source" | Tier is determined by DATASET_TRUST_HIERARCHY, not semantic signal |
| **Generate KG edges directly** | LLM-style "I embed this as PACIFIES" | All edges require ETL pipeline + provenance + conflict resolution |
| **Produce patient-facing recommendations** | Embedding-ranked food list surfaced as recommendation | All recommendations must pass through governed graph inference path |

---

## 4. Hallucination Containment

### 4.1 Embedding-to-Graph Bridge Rule

Any entity suggested by an embedding model must be resolved through the canonical identity layer before any action:

```
Embedding retrieval → [raw name candidate]
                    → MULTILINGUAL_NORMALIZER.normalize_str()
                    → FOOD_ENTITY_RESOLVER.resolve()
                    → [canonical_id or None]
                    → if None: flag for human review; do NOT auto-create
```

### 4.2 Confidence Firewall

Embedding similarity scores (cosine, dot product, etc.) are **never written to any edge property** in Neo4j. They exist only in memory during retrieval and are discarded after the canonical_id lookup is complete.

### 4.3 LLM-Generated Graph Content

If LLM-generated content is used to propose new KG edges (e.g., from Dr. Joshi PDF extraction):
1. Content enters the system as `source_type = "llm_extracted"`
2. Confidence is capped at 0.65 regardless of LLM confidence score
3. Edge is created with `requires_clinician_review = true` until validated
4. `REQUIRES_REVIEW` relationship type is used, not PACIFIES/AGGRAVATES
5. Only after clinician validation does the edge become `PACIFIES`/`AGGRAVATES`

---

## 5. Semantic Search Isolation

Semantic (embedding-based) search is isolated in a separate query pathway that never touches the clinical inference engine:

```
[Search Path]  User query → embed → vector search → return canonical_ids
                                                                    ↓
[Lookup Path]  canonical_ids → KG traversal → governed inference → recommendation
```

The search path and the lookup/inference path are never merged. A high vector similarity score does not influence the KG traversal result.

---

## 6. Retrieval Boundaries

### 6.1 Semantic search may retrieve:
- Entity nodes by name similarity (fuzzy food/herb lookup)
- SourceDocument nodes by content similarity (finding relevant source passages)
- Alias candidates for new entity registrations

### 6.2 Semantic search may NOT retrieve (use KG traversal instead):
- PACIFIES/AGGRAVATES relationships (must use Cypher traversal on canonical_ids)
- IS_APATHYA_FOR/CONTRAINDICATED_FOR exclusions
- Confidence scores (stored in KG, not in vector space)
- Disputed edge status

---

## 7. Embedding Model Governance

If vector embeddings are used in this system, the following governance applies:

| Requirement | Specification |
|-------------|---------------|
| Model selection | Requires documentation in `backend/data/source_registry.json` |
| Model version | Must be pinned; version change triggers re-indexing |
| Re-indexing trigger | Any change to `canonical_aliases` array or `canonical_name` on indexed nodes |
| Storage location | Separate vector index (not Neo4j unless using neo4j vector index plugin) |
| Access pattern | Read-only from recommendation engine; writes via ETL pipeline only |
| Audit | Embedding index version tracked in pipeline_runs.ndjson |

---

## 8. Future-Safe Embedding Boundary

As the system grows, embeddings may be considered for:
- **Expanded use:** Multi-lingual semantic search across canonical_aliases in new scripts
- **Never expanded to:** Clinical inference, confidence modification, or provenance substitution

Any proposal to expand embedding use beyond Section 2 must:
1. Have a clinical safety review
2. Update this document
3. Be approved by the responsible clinician (per CLINICAL_GOVERNANCE_SPEC.md)

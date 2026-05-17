# RasaCare Phase 2 — Execution Blueprint

This document defines the exact execution sequence for transforming RasaCare into a computational Ayurvedic clinical intelligence infrastructure.

This is the operational blueprint for:

- Codex
- Claude Code
- Antigravity
- human contributors
- future maintainers

---

# SECTION 1 — PHASE 2 PRIMARY OBJECTIVE

# Primary Goal

Build the:

# Unified Ayurvedic Nutrition Intelligence Graph (UNIG)

This becomes:

- the canonical semantic layer,
- the knowledge graph substrate,
- the recommendation reasoning engine,
- the explainability backbone,
- and the evidence-grounded intelligence infrastructure.

---

# SECTION 2 — CURRENT PROJECT STATUS

## Already Completed

### Infrastructure

- FastAPI backend
- Next.js frontend
- PostgreSQL integration
- Neo4j integration
- Authentication
- Clinical workflow
- ML scoring engine
- Rule engines
- Existing KG integration

### Existing Intelligence

- Dosha scoring
- Pathya-apathya logic
- Viruddha logic
- AyurKOSH ingestion
- Prakriti prediction
- Disease-aware recommendations

---

# Current Bottleneck

The bottleneck is NOT:

- UI
- endpoints
- infrastructure
- frontend
- deployment

The bottleneck IS:

# Canonical structured Ayurvedic intelligence.

---

# SECTION 3 — IMMEDIATE EXECUTION PRIORITIES

# PRIORITY ORDER

| Priority | Objective |
|---|---|
| P1 | Canonical food ontology |
| P2 | Entity normalization |
| P3 | Evidence registry |
| P4 | Knowledge graph redesign |
| P5 | Structured extraction pipeline |
| P6 | Explainability infrastructure |
| P7 | Graph-aware ML |

---

# SECTION 4 — DEVELOPMENT TRACKS

Phase 2 is divided into 7 parallel development tracks.

---

# TRACK A — CANONICAL ENTITY SYSTEM

## Objective

Build the master semantic registry for all Ayurvedic and nutritional entities.

---

# Deliverables

## Required File

```text
master_food_registry.csv
```

---

# Required Fields

| Field |
|---|
| canonical_food_id |
| canonical_name |
| scientific_name |
| sanskrit_name |
| aliases |
| category |
| subcategory |
| rasa |
| virya |
| vipaka |
| guna |
| dosha_effects |
| pathya_conditions |
| apathya_conditions |
| compatible_foods |
| incompatible_foods |
| source_references |
| confidence_score |

---

# Required Engineering Tasks

## Task A1

Build alias normalization engine.

### Requirements

- fuzzy matching
- transliteration normalization
- Sanskrit normalization
- deterministic outputs
- confidence scoring

---

## Task A2

Build canonical ID generation system.

### Rules

- immutable IDs
- migration-safe
- collision-safe

---

## Task A3

Build duplicate resolution pipeline.

### Requirements

- semantic similarity checks
- ontology-safe merges
- provenance preservation

---

# TRACK B — DATA INGESTION SYSTEM

## Objective

Build standardized ingestion pipelines for:

- Ayurvedic texts
- PDFs
- datasets
- ontology exports
- CSV rules

---

# Required Directory Structure

```text
backend/
  ingestion/
    raw/
    cleaned/
    chunked/
    extracted/
    validated/
```

---

# Required Pipelines

## Pipeline B1 — OCR Cleaning

### Responsibilities

- Unicode normalization
- OCR cleanup
- Sanskrit cleanup
- punctuation normalization
- metadata extraction

---

## Pipeline B2 — Semantic Chunking

### Responsibilities

- chunk boundary preservation
- source page tracking
- semantic coherence
- overlap handling

---

## Pipeline B3 — Metadata Extraction

### Responsibilities

- source mapping
- chapter mapping
- text hierarchy preservation

---

# TRACK C — AYURVEDIC EXTRACTION ENGINE

## Objective

Extract structured Ayurvedic semantics from unstructured texts.

---

# Required Entity Types

| Entity |
|---|
| Food |
| Herb |
| Disease |
| Symptom |
| Dosha |
| Rasa |
| Virya |
| Vipaka |
| Guna |
| Season |
| Agni |
| Ama |

---

# Required Relations

| Relation |
|---|
| PACIFIES |
| AGGRAVATES |
| BENEFICIAL_FOR |
| CONTRAINDICATED_FOR |
| INCREASES |
| REDUCES |
| SUITABLE_FOR |
| UNSUITABLE_FOR |
| IMPROVES_AGNI |
| CAUSES_AMA |

---

# Required Extraction Outputs

```json
{
  "entity": "Garlic",
  "relation": "PACIFIES",
  "target": "Kapha",
  "source": "Bhavaprakasha",
  "page": 221,
  "confidence": 0.82,
  "extraction_method": "hybrid_llm_rule"
}
```

---

# TRACK D — EVIDENCE REGISTRY

## Objective

Build the provenance and explainability backbone.

---

# Required File

```text
evidence_registry.csv
```

---

# Required Fields

| Field |
|---|
| evidence_id |
| entity |
| relation |
| target |
| source_document |
| source_page |
| extraction_chunk |
| extraction_method |
| confidence |
| validator |
| clinician_verified |
| timestamp |

---

# Critical Rules

## Rule D1

No graph relation may exist without evidence.

---

## Rule D2

All recommendations must reference evidence.

---

## Rule D3

LLM-only evidence cannot exceed low-confidence status.

---

# TRACK E — KNOWLEDGE GRAPH REDESIGN

## Objective

Rebuild the Neo4j graph as a clinically explainable semantic reasoning graph.

---

# Required Node Types

| Node |
|---|
| Food |
| Herb |
| Disease |
| Dosha |
| Nutrient |
| Recipe |
| Meal |
| Symptom |
| Season |
| Guna |
| Rasa |
| Virya |
| Vipaka |

---

# Required Relation Metadata

Every edge must include:

- source
- confidence
- extraction_method
- evidence_id
- clinician_verified

---

# Required Engineering Tasks

## Task E1

Design graph schema versioning.

---

## Task E2

Build idempotent Neo4j ingestion.

---

## Task E3

Build graph validation pipeline.

---

## Task E4

Build graph migration system.

---

# TRACK F — EXPLAINABILITY SYSTEM

## Objective

Ensure every recommendation is fully explainable.

---

# Every Recommendation Must Answer

- Why was this recommended?
- Which dosha rule triggered?
- Which KG path triggered?
- Which disease logic applied?
- Which evidence supports this?
- What contraindications exist?
- What confidence exists?

---

# Example Explainability Output

```text
Ash Gourd recommended because:
- cooling virya
- pacifies Pitta
- beneficial in hyperacidity
- low inflammatory profile
- supported by Charaka Samhita
- confidence: HIGH
```

---

# TRACK G — GRAPH-AWARE ML

## Objective

Transition from flat scoring models to graph-aware reasoning.

---

# Current State

- XGBoost scoring
- feature-vector ranking

---

# Future State

- Node embeddings
- GraphSAGE
- GraphRAG
- hybrid retrieval
- graph-aware reranking

---

# IMPORTANT RULE

ML is ranking assistance.

ML is NOT the primary truth layer.

---

# SECTION 5 — REQUIRED REPOSITORY STRUCTURE

```text
backend/
  ontology/
  ingestion/
  extraction/
  canonicalization/
  evidence/
  graph/
  explainability/
  validation/
  retrieval/
```

---

# SECTION 6 — WEEK-BY-WEEK EXECUTION PLAN

# WEEK 1

## Goal

Canonicalization foundation.

---

# Deliverables

- master_food_registry.csv
- alias normalization engine
- canonical ID generator
- duplicate resolver

---

# WEEK 2

## Goal

Evidence-grounded extraction.

---

# Deliverables

- extraction pipeline
- chunking engine
- relation extraction
- evidence registry

---

# WEEK 3

## Goal

Knowledge graph redesign.

---

# Deliverables

- Neo4j schema redesign
- graph validation
- idempotent ingestion
- provenance edges

---

# WEEK 4

## Goal

Explainability infrastructure.

---

# Deliverables

- evidence traces
- recommendation reasoning
- confidence decomposition
- contraindication traces

---

# SECTION 7 — DEVELOPMENT RULES

# Rule 1

Never allow LLM-generated relations into production without provenance.

---

# Rule 2

Never bypass canonical IDs.

---

# Rule 3

Never insert graph edges without confidence.

---

# Rule 4

Never allow hidden scoring logic.

---

# Rule 5

All recommendations must remain clinically explainable.

---

# SECTION 8 — SUCCESS CRITERIA

Phase 2 succeeds when:

- ontology is canonical,
- provenance is complete,
- KG is explainable,
- extraction is traceable,
- recommendations are evidence-grounded,
- and reasoning becomes graph-native.

---

# FINAL OBJECTIVE

RasaCare should evolve from:

```text
A diet recommendation platform
```

into:

```text
A computational Ayurvedic clinical reasoning infrastructure.
```


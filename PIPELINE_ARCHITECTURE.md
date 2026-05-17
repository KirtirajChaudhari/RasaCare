# FILE 4 — PIPELINE_ARCHITECTURE.md

```md
# PIPELINE_ARCHITECTURE.md

# RasaCare Intelligence Pipeline Architecture

## Purpose

Defines:

- ingestion,
- extraction,
- canonicalization,
- graph insertion,
- evidence aggregation,
- and scoring pipelines.

---

# Global Pipeline

PDF/Text
→ OCR/Cleaning
→ Chunking
→ Entity Extraction
→ Relation Extraction
→ Canonical Mapping
→ Evidence Aggregation
→ Confidence Scoring
→ Graph Validation
→ Neo4j Insertion
→ Retrieval Layer
→ Recommendation Engine
→ Explainability Layer

---

# Stage 1 — Ingestion

## Input

- PDFs
- books
- OCR text
- CSV datasets
- structured ontology exports

## Output

Normalized raw text artifacts.

---

# Stage 2 — OCR & Cleaning

## Responsibilities

- OCR correction
- transliteration cleanup
- encoding normalization
- Sanskrit token normalization

---

# Stage 3 — Chunking

## Responsibilities

- semantic chunking
- sentence preservation
- metadata retention
- page tracking

---

# Stage 4 — Entity Extraction

## Extracted Entities

- Foods
- Herbs
- Diseases
- Doshas
- Rasa
- Virya
- Vipaka
- Guna
- Conditions
- Symptoms

---

# Stage 5 — Relation Extraction

## Extracted Relations

- PACIFIES
- AGGRAVATES
- BENEFICIAL_FOR
- CONTRAINDICATED_FOR
- INCREASES
- REDUCES
- SUITABLE_FOR
- UNSUITABLE_FOR

---

# Stage 6 — Canonical Mapping

## Responsibilities

- synonym resolution
- transliteration normalization
- alias collapsing
- canonical ID assignment

---

# Stage 7 — Evidence Aggregation

## Responsibilities

- duplicate evidence merging
- multi-source validation
- confidence aggregation
- provenance tracking

---

# Stage 8 — Confidence Scoring

## Confidence Sources

- classical references
- clinician rules
- AyurKOSH
- ML confidence
- extraction quality

---

# Stage 9 — Graph Validation

## Validation Rules

- no orphan relations
- no duplicate nodes
- provenance required
- canonical IDs required

---

# Stage 10 — Neo4j Insertion

## Responsibilities

- validated node insertion
- relation insertion
- metadata preservation
- idempotent writes

---

# Stage 11 — Recommendation Engine

## Inputs

- graph retrieval
- nutritional DB
- clinical rules
- ML ranking
- patient profile

## Outputs

- explainable recommendations
- score decomposition
- contraindications
- confidence metrics

---

# Stage 12 — Explainability Layer

## Responsibilities

- evidence trace generation
- rule explanations
- KG traversal reasoning
- source citations
```

---

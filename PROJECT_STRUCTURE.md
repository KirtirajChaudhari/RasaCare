# PROJECT_STRUCTURE.md

# RasaCare — Repository & System Structure Authority

## Purpose

This document defines:

- repository structure,
- service boundaries,
- ontology boundaries,
- module ownership,
- dependency flow,
- graph-layer isolation,
- and implementation architecture.

This file is the authoritative repository architecture specification.

AI agents MUST follow this structure.

---

# SECTION 1 — CORE ARCHITECTURAL PHILOSOPHY

# Principle 1 — Strict Separation of Concerns

Every module must have:

- one responsibility,
- explicit interfaces,
- isolated logic,
- deterministic behavior.

---

# Principle 2 — Ontology Isolation

Ontology logic must remain isolated from:

- UI logic,
- retrieval logic,
- ML pipelines,
- and API orchestration.

---

# Principle 3 — Canonicalization Before Reasoning

All reasoning must operate on canonical IDs.

Never perform semantic reasoning directly on:

- aliases,
- OCR strings,
- recipe names,
- or user-entered text.

---

# Principle 4 — Graph as Semantic Backbone

Neo4j is the semantic reasoning substrate.

All explainability and semantic intelligence eventually routes through the graph layer.

---

# Principle 5 — Evidence-First Architecture

No:

- graph edge,
- recommendation,
- ontology property,
- or ML label

may exist without provenance.

---

# SECTION 2 — REPOSITORY ROOT STRUCTURE

```text
rasacare/
│
├── frontend/
├── backend/
├── docs/
├── datasets/
├── ontology/
├── experiments/
├── tests/
├── scripts/
├── infra/
├── notebooks/
└── deployment/
```

---

# SECTION 3 — FRONTEND STRUCTURE

```text
frontend/
  app/
  components/
  lib/
  hooks/
  services/
  contexts/
  styles/
  public/
```

---

# FRONTEND RESPONSIBILITIES

Frontend handles:

- rendering,
- interaction,
- visualization,
- explainability presentation,
- and user workflows.

Frontend must NOT contain:

- ontology logic,
- scoring logic,
- KG reasoning,
- canonicalization logic.

---

# SECTION 4 — BACKEND STRUCTURE

```text
backend/
  api/
  core/
  ontology/
  canonicalization/
  ingestion/
  extraction/
  evidence/
  graph/
  retrieval/
  explainability/
  recommendation/
  ml/
  validation/
  persistence/
  monitoring/
  logging/
  security/
  tests/
```

---

# SECTION 5 — MODULE RESPONSIBILITIES

# backend/api/

## Responsibility

API routing and transport orchestration.

### Must NOT contain

- business logic
- ontology logic
- KG traversal logic
- scoring logic

---

# backend/core/

## Responsibility

Global configuration and shared abstractions.

### Includes

- settings
- dependency injection
- app lifecycle
- shared enums
- global constants

---

# backend/ontology/

## Responsibility

Canonical ontology definitions.

### Includes

- ontology schemas
- semantic enums
- ontology validators
- graph constraints
- controlled vocabularies

### Must NOT contain

- API orchestration
- ML logic
- retrieval pipelines

---

# backend/canonicalization/

## Responsibility

Semantic identity resolution.

### Includes

- alias normalization
- transliteration
- duplicate detection
- canonical ID assignment
- entity conflict resolution

### Critical Rule

All semantic reasoning begins AFTER canonicalization.

---

# backend/ingestion/

## Responsibility

Raw data intake.

### Includes

- PDF ingestion
- OCR intake
- CSV ingestion
- dataset normalization
- metadata extraction

### Output

Normalized ingestion artifacts.

---

# backend/extraction/

## Responsibility

Ayurvedic semantic extraction.

### Includes

- entity extraction
- relation extraction
- chunking
- semantic parsing
- extraction confidence scoring

---

# backend/evidence/

## Responsibility

Provenance and evidence management.

### Includes

- evidence registry
- provenance validation
- confidence aggregation
- source tracking

### Critical Rule

Every relation must have evidence.

---

# backend/graph/

## Responsibility

Knowledge graph infrastructure.

### Includes

- Neo4j ingestion
- graph validation
- graph traversal
- graph migrations
- graph schema versioning

### Critical Rule

No graph edge without provenance.

---

# backend/retrieval/

## Responsibility

Retrieval orchestration.

### Includes

- GraphRAG
- vector retrieval
- hybrid retrieval
- semantic retrieval

---

# backend/explainability/

## Responsibility

Recommendation explainability.

### Includes

- evidence traces
- reasoning chains
- score decomposition
- contraindication tracing
- graph path explanations

---

# backend/recommendation/

## Responsibility

Clinical recommendation orchestration.

### Includes

- rule orchestration
- scoring orchestration
- meal generation
- therapeutic filtering

### Must NOT contain

- ontology mutation
- KG schema logic

---

# backend/ml/

## Responsibility

ML lifecycle management.

### Includes

- training
- inference
- feature pipelines
- graph embeddings
- ranking systems

### Critical Rule

ML does NOT override ontology truth.

---

# backend/validation/

## Responsibility

Clinical and ontology validation.

### Includes

- ontology validation
- KG integrity checks
- rule consistency
- recommendation audits

---

# backend/persistence/

## Responsibility

Database persistence.

### Includes

- PostgreSQL
- Neo4j persistence
- migrations
- repositories

---

# SECTION 6 — DATASET STRUCTURE

```text
datasets/
  raw/
  processed/
  canonical/
  validated/
  embeddings/
  exports/
```

---

# DATASET RULES

## raw/

Immutable originals.

Never modify.

---

## processed/

Intermediate cleaned outputs.

---

## canonical/

Canonical registries.

---

## validated/

Clinically verified datasets.

---

# SECTION 7 — ONTOLOGY STRUCTURE

```text
ontology/
  schemas/
  vocabularies/
  constraints/
  mappings/
  registries/
```

---

# SECTION 8 — TESTING STRUCTURE

```text
tests/
  ontology/
  canonicalization/
  extraction/
  graph/
  recommendation/
  explainability/
  integration/
```

---

# SECTION 9 — DEPENDENCY RULES

# Allowed Flow

```text
Ingestion
→ Extraction
→ Canonicalization
→ Evidence
→ Graph
→ Retrieval
→ Recommendation
→ Explainability
```

---

# Forbidden Flow

```text
Recommendation
→ Ontology mutation
```

---

# Forbidden Flow

```text
Frontend
→ Canonicalization logic
```

---

# Forbidden Flow

```text
ML
→ Direct graph writes
```

---

# SECTION 10 — AI AGENT RULES

AI agents must:

- preserve folder boundaries,
- preserve dependency direction,
- avoid circular imports,
- isolate ontology logic,
- and maintain deterministic behavior.

---

# SECTION 11 — SUCCESS CRITERIA

Project structure succeeds when:

- module responsibilities are isolated,
- ontology remains protected,
- provenance remains enforceable,
- and semantic intelligence remains maintainable.

---

# FINAL OBJECTIVE

The repository structure must support:

- ontology evolution,
- graph scalability,
- GraphRAG,
- explainable reasoning,
- and clinical-grade semantic intelligence.

====================================================================
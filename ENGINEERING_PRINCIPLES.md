# FILE 5 — ENGINEERING_PRINCIPLES.md

```md
# ENGINEERING_PRINCIPLES.md

# Engineering Principles

## Purpose

Defines:

- coding standards,
- architectural philosophy,
- implementation rules,
- and AI-agent operational constraints.

---

# Core Principles

## 1. Determinism Preferred

All critical reasoning pipelines should remain deterministic.

Given identical inputs:

- scores,
- recommendations,
- and graph traversals

should remain stable.

---

## 2. Explainability Mandatory

No recommendation may exist without:

- rule traceability,
- provenance,
- confidence,
- and evidence.

---

## 3. Canonicalization First

All semantic operations must operate on canonical IDs.

Never reason directly on raw aliases.

---

## 4. Rule Engines Override ML

Safety-critical rule systems take precedence over:

- ML predictions,
- LLM reasoning,
- and retrieval generation.

---

## 5. LLMs Are Assistive

LLMs may:

- summarize,
- retrieve,
- normalize,
- and assist extraction.

LLMs may NOT:

- mutate ontology,
- insert high-confidence facts,
- or bypass provenance systems.

---

# Required Coding Standards

## Backend

- typed Python
- pydantic schemas
- repository pattern
- service isolation
- immutable evidence objects
- explicit interfaces

---

## Graph Layer

- idempotent graph writes
- canonical node IDs
- relation metadata preservation
- migration-safe schema

---

## ML Layer

- reproducible training
- versioned models
- feature traceability
- confidence preservation

---

# Testing Requirements

Every critical module must include:

- unit tests
- edge-case tests
- ontology consistency tests
- provenance tests
- duplicate resolution tests
- invalid input tests

---

# Logging Requirements

Critical systems must log:

- extraction failures
- canonicalization conflicts
- ontology violations
- relation collisions
- confidence anomalies

---

# AI-Agent Instructions

AI coding agents must:

- preserve ontology consistency,
- never invent schema,
- preserve provenance,
- avoid hidden inference,
- and maintain deterministic behavior.

All generated code must remain:

- modular,
- explainable,
- testable,
- and migration-safe.
```

---

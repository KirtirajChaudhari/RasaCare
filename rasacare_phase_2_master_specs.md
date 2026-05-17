# RasaCare Phase 2 — Master Specification Suite

This document contains the foundational specification files for the Phase 2 transformation of RasaCare into a computational Ayurvedic clinical intelligence system.

---

# FILE 1 — SYSTEM_VISION.md

```md
# SYSTEM_VISION.md

# RasaCare — Computational Ayurvedic Clinical Intelligence System

## Vision

RasaCare is a hybrid Ayurvedic clinical intelligence platform that combines:

- Ayurvedic ontology
- Nutritional science
- Knowledge graphs
- Evidence-grounded reasoning
- Machine learning
- Explainable recommendation systems
- Clinical dietetics
- Graph-based retrieval systems

The system is NOT a generic chatbot or recipe recommender.

The system is intended to become:

- a computational Ayurvedic reasoning infrastructure,
- an explainable therapeutic diet system,
- a structured Ayurvedic intelligence platform,
- and a research-grade knowledge architecture.

---

# Core Mission

To create a clinically grounded, evidence-traceable, ontology-aware Ayurvedic intelligence system capable of generating:

- personalized dietary recommendations,
- therapeutic reasoning,
- explainable food suitability,
- disease-aware meal planning,
- prakriti-sensitive nutrition,
- and graph-grounded Ayurvedic insights.

---

# System Philosophy

## Foundational Principle

The system prioritizes:

1. Canonical structured knowledge
2. Evidence provenance
3. Deterministic reasoning
4. Explainability
5. Clinical traceability
6. Semantic consistency

Machine learning and LLMs are assistive components.

They are NOT authoritative truth sources.

---

# Truth Hierarchy

| Priority | Source |
|---|---|
| 1 | Clinically validated ontology |
| 2 | Classical Ayurvedic references |
| 3 | AyurKOSH structured graph |
| 4 | Dr. Joshi clinical rules |
| 5 | Structured nutritional databases |
| 6 | ML model inference |
| 7 | LLM-generated inference |

---

# Architectural Principles

## 1. Explainability First

Every recommendation must be explainable.

Every recommendation must provide:

- evidence,
- source,
- triggered rules,
- dosha reasoning,
- contraindications,
- and confidence.

---

## 2. Canonicalization First

All foods, herbs, diseases, and Ayurvedic entities must map to canonical identifiers.

No duplicate semantic entities are allowed.

---

## 3. Provenance Required

Every extracted relation must store:

- source,
- extraction method,
- confidence,
- timestamp,
- and evidence reference.

---

## 4. Deterministic Reasoning

Rule systems must remain deterministic whenever possible.

Given identical inputs:

- scoring,
- KG traversal,
- and recommendations

must remain stable.

---

## 5. Safety Over Creativity

The system must prefer:

- clinically conservative outputs,
- evidence-backed recommendations,
- and explainable reasoning

over creative or speculative outputs.

---

# LLM Role

LLMs are allowed to:

- summarize,
- explain,
- assist extraction,
- normalize terminology,
- and assist retrieval.

LLMs are NOT allowed to:

- mutate canonical ontology,
- create high-confidence relations autonomously,
- override clinical rules,
- or become source-of-truth.

---

# Knowledge Graph Role

The Knowledge Graph acts as:

- the semantic backbone,
- ontology substrate,
- explainability engine,
- retrieval layer,
- and reasoning foundation.

All semantic intelligence should eventually route through the graph.

---

# Long-Term Objective

To create:

- a foundational Ayurvedic nutrition ontology,
- a clinically explainable recommendation engine,
- and a reusable Ayurvedic computational intelligence infrastructure.
```

---

# FILE 2 — ONTOLOGY_SPEC.md

```md
# ONTOLOGY_SPEC.md

# Canonical Ontology Specification

## Purpose

Defines:

- entity types,
- graph relationships,
- ontology constraints,
- canonicalization rules,
- semantic invariants,
- and graph semantics.

---

# Entity Types

## Food

Canonical edible entity.

### Required Fields

- canonical_food_id
- canonical_name
- scientific_name
- aliases
- category
- rasa
- virya
- vipaka
- guna
- dosha_effects
- evidence_sources
- confidence_score

---

## Herb

Medicinal Ayurvedic botanical entity.

### Required Fields

- canonical_herb_id
- canonical_name
- botanical_name
- rasa
- virya
- vipaka
- guna
- prabhava
- therapeutic_actions

---

## Disease

Clinical disease or Ayurvedic disorder entity.

### Required Fields

- disease_id
- canonical_name
- ayurvedic_name
- dosha_associations
- symptoms

---

## Dosha

Represents:

- Vata
- Pitta
- Kapha

---

## Rasa

Represents Ayurvedic taste categories.

Values:

- madhura
- amla
- lavana
- katu
- tikta
- kashaya

---

## Virya

Represents energetic potency.

Values:

- ushna
- sheeta

---

## Vipaka

Represents post-digestive effect.

Values:

- madhura
- amla
- katu

---

# Graph Relations

## PACIFIES

### Source
Food or Herb

### Target
Dosha

### Requirements

- evidence_required = true
- confidence_required = true
- provenance_required = true

---

## AGGRAVATES

### Source
Food or Herb

### Target
Dosha

### Requirements

- evidence_required = true
- confidence_required = true
- provenance_required = true

---

## BENEFICIAL_FOR

### Source
Food or Herb

### Target
Disease

### Requirements

- therapeutic evidence required

---

## CONTRAINDICATED_FOR

### Source
Food or Herb

### Target
Disease

### Requirements

- clinical evidence required

---

## HAS_RASA

### Source
Food or Herb

### Target
Rasa

---

## HAS_VIRYA

### Source
Food or Herb

### Target
Virya

---

## HAS_VIPAKA

### Source
Food or Herb

### Target
Vipaka

---

# Ontology Constraints

## Constraint 1

One alias may map to exactly one canonical entity.

---

## Constraint 2

No KG relation may exist without provenance.

---

## Constraint 3

No extracted LLM relation may exceed confidence 0.4 without human validation.

---

## Constraint 4

Every canonical entity must contain:

- evidence metadata,
- confidence metadata,
- and source traceability.

---

## Constraint 5

Canonical IDs are immutable.

---

# Canonicalization Rules

All entity normalization must:

- resolve aliases,
- normalize transliteration,
- collapse duplicates,
- and preserve provenance.

---

# Required Metadata

Every relation must store:

- source,
- page,
- extraction_method,
- confidence,
- timestamp,
- validator,
- clinician_verified.
```

---

# FILE 3 — DATA_GOVERNANCE.md

```md
# DATA_GOVERNANCE.md

# Data Governance Specification

## Purpose

Defines:

- data integrity rules,
- provenance standards,
- canonicalization governance,
- validation protocols,
- and evidence management.

---

# Core Principles

## 1. Raw Data Preservation

Original datasets must never be modified.

All transformations must occur downstream.

---

## 2. Canonical Registry Required

All foods, herbs, diseases, and Ayurvedic entities must map to canonical IDs.

---

## 3. Provenance Mandatory

Every:

- extracted relation,
- property,
- inference,
- and recommendation

must preserve source traceability.

---

# Required Evidence Fields

Every extracted relation must include:

- source_document
- source_page
- extraction_chunk
- extraction_method
- confidence_score
- timestamp
- validator
- clinician_verified

---

# Confidence Rules

## High Confidence

Requires:

- multiple trusted sources,
- or clinician validation.

---

## Medium Confidence

Requires:

- single trusted source.

---

## Low Confidence

Includes:

- inferred relations,
- weak extraction,
- LLM-only reasoning.

---

# Forbidden Operations

## Forbidden

- ontology mutation without review
- relation insertion without provenance
- duplicate canonical entities
- implicit alias insertion
- hidden scoring logic

---

# Data Versioning

Every major ontology update must:

- increment dataset version,
- preserve migration logs,
- and preserve backward compatibility.

---

# Clinical Review Requirements

All high-impact clinical rules require:

- Ayurvedic clinician review,
- evidence verification,
- and approval logging.
```

---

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

# FILE 6 — AI_AGENT_PLAYBOOK.md

```md
# AI_AGENT_PLAYBOOK.md

# AI Agent Operational Playbook

## Purpose

Defines how Codex, Claude Code, Antigravity, and future AI agents should interact with the RasaCare codebase.

---

# Golden Rule

AI agents are implementation assistants.

AI agents are NOT ontology designers.

Ontology, truth hierarchy, and semantic rules are defined by the specification documents.

---

# Required Context Before Any Task

Every task prompt must include:

- system role,
- architectural context,
- input/output contracts,
- ontology constraints,
- invariants,
- and failure modes.

---

# Prompt Structure

## Required Sections

- Context
- Goal
- Inputs
- Outputs
- Constraints
- Failure Cases
- Deliverables
- Tests Required

---

# Example Prompt Template

## Context

RasaCare is a computational Ayurvedic clinical intelligence platform using:

- canonical ontology,
- Neo4j knowledge graphs,
- evidence-grounded reasoning,
- and deterministic rule systems.

## Goal

Build canonical food alias resolver.

## Constraints

- one alias maps to one canonical ID
- provenance required
- deterministic output required
- transliteration normalization required

## Failure Cases

- Sanskrit mismatch
- duplicate aliases
- OCR ambiguity
- transliteration collisions

## Deliverables

- architecture
- implementation
- tests
- migration notes
- logging
- edge-case handling

---

# Required Engineering Behavior

AI agents must:

- preserve ontology consistency,
- avoid schema invention,
- maintain deterministic outputs,
- and preserve provenance.

---

# Forbidden AI-Agent Behaviors

AI agents must NOT:

- silently mutate ontology
- create hidden inference paths
- bypass provenance requirements
- generate undocumented schema
- insert unexplained scoring logic

---

# Validation Checklist

Before merging generated code:

- ontology validated
- provenance preserved
- canonicalization tested
- KG compatibility verified
- explainability preserved
- migration-safe confirmed
```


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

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

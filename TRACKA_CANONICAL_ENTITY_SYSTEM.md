# TRACKA_CANONICAL_ENTITY_SYSTEM.md

# Track A — Canonical Entity System

## Purpose

Track A establishes the semantic identity infrastructure for the entire RasaCare platform.

This is the foundational intelligence layer.

Every downstream system depends on canonical identity consistency.

---

# SECTION 1 — CORE OBJECTIVE

# Goal

Build a deterministic, ontology-safe canonical entity infrastructure for:

- foods
- herbs
- diseases
- Ayurvedic entities
- nutrients
- recipes
- and semantic relations.

---

# SECTION 2 — WHY THIS SYSTEM EXISTS

Ayurvedic datasets contain:

- synonyms
- transliteration variance
- OCR corruption
- regional terminology
- Sanskrit naming variance
- inconsistent nutrition labels
- recipe aliasing

Without canonicalization:

- KG reasoning collapses,
- ML labels drift,
- explainability becomes unreliable,
- and semantic duplication explodes.

---

# SECTION 3 — CANONICALIZATION PRINCIPLE

# One Semantic Concept
# One Canonical ID

Example:

| Raw Alias | Canonical |
|---|---|
| moong dal | Mung Bean |
| mudga | Mung Bean |
| green gram | Mung Bean |
| yellow moong | Mung Bean |
| split moong | Mung Bean |

All resolve to:

```text
F000341
```

---

# SECTION 4 — CORE DELIVERABLES

# Deliverable 1

```text
master_food_registry.csv
```

---

# Deliverable 2

```text
master_herb_registry.csv
```

---

# Deliverable 3

```text
master_disease_registry.csv
```

---

# Deliverable 4

```text
alias_resolution_map.csv
```

---

# Deliverable 5

```text
canonicalization_conflicts.csv
```

---

# SECTION 5 — MASTER FOOD REGISTRY

# Required Schema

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
| clinician_verified |
| created_at |
| updated_at |

---

# SECTION 6 — CANONICAL ID SYSTEM

# Food IDs

```text
F000001
```

---

# Herb IDs

```text
H000001
```

---

# Disease IDs

```text
D000001
```

---

# RULES

## Rule T1

IDs are immutable.

---

## Rule T2

IDs are deterministic.

---

## Rule T3

IDs may never be recycled.

---

## Rule T4

Aliases may evolve.

Canonical IDs may not.

---

# SECTION 7 — ALIAS NORMALIZATION ENGINE

# Responsibilities

- alias resolution
- Sanskrit normalization
- transliteration handling
- OCR cleanup
- duplicate collapse
- semantic mapping

---

# REQUIRED MATCHING STRATEGIES

| Strategy |
|---|
| exact alias |
| fuzzy similarity |
| transliteration normalization |
| ontology constraints |
| phonetic matching |
| semantic embeddings |

---

# SECTION 8 — TRANSLITERATION NORMALIZATION

# Required Features

- Unicode normalization
- diacritic normalization
- Devanagari handling
- Sanskrit transliteration mapping
- phonetic normalization

---

# Example

| Variant |
|---|
| amalaki |
| amlaki |
| amla |
| आमलकी |

Must resolve to:

```text
Amla
```

---

# SECTION 9 — DUPLICATE DETECTION

# Objective

Detect semantic duplicates across:

- INDB
- AyurKOSH
- PDFs
- books
- USDA
- recipes

---

# Duplicate Signals

| Signal |
|---|
| alias overlap |
| scientific name |
| ontology similarity |
| nutrient similarity |
| semantic embeddings |
| Sanskrit mapping |

---

# Conflict States

| State |
|---|
| SAFE_MERGE |
| REVIEW_REQUIRED |
| SOURCE_CONFLICT |
| ONTOLOGY_CONFLICT |

---

# SECTION 10 — AYURVEDIC PROPERTY NORMALIZATION

# Controlled Values

## Rasa

- madhura
- amla
- lavana
- katu
- tikta
- kashaya

---

## Virya

- ushna
- sheeta

---

## Vipaka

- madhura
- amla
- katu

---

## Guna

- guru
- laghu
- snigdha
- ruksha
- manda
- tikshna
- sthira
- sara
- mridu
- kathina
- picchila
- vishada

---

# SECTION 11 — EVIDENCE REQUIREMENTS

Every property must contain:

- source
- page
- extraction_method
- confidence
- validator
- clinician_verified

---

# Example

```json
{
  "entity": "Mung Bean",
  "property": "virya",
  "value": "sheeta",
  "source": "Bhavaprakasha",
  "page": 141,
  "confidence": 0.91,
  "clinician_verified": true
}
```

---

# SECTION 12 — REQUIRED PIPELINES

# Pipeline 1

Canonical ID generation.

---

# Pipeline 2

Alias normalization.

---

# Pipeline 3

Transliteration normalization.

---

# Pipeline 4

Duplicate detection.

---

# Pipeline 5

Conflict review.

---

# Pipeline 6

Registry insertion.

---

# SECTION 13 — VALIDATION RULES

## Validation Rule T1

No graph node without canonical ID.

---

## Validation Rule T2

No alias mapped to multiple canonical IDs.

---

## Validation Rule T3

No Ayurvedic property without provenance.

---

## Validation Rule T4

Low-confidence mappings require manual review.

---

# SECTION 14 — TESTING REQUIREMENTS

# Unit Tests

- alias resolution
- transliteration handling
- duplicate detection
- canonical ID generation

---

# Edge Case Tests

- OCR corruption
- Unicode collisions
- transliteration ambiguity
- duplicate scientific names

---

# Integration Tests

- INDB mapping
- AyurKOSH mapping
- KG insertion
- provenance linkage

---

# SECTION 15 — SUCCESS CRITERIA

Track A succeeds when:

- all semantic reasoning uses canonical IDs,
- aliases normalize deterministically,
- duplicates are controlled,
- provenance remains intact,
- and ontology consistency becomes enforceable.

---

# FINAL OBJECTIVE

Track A establishes the semantic identity substrate for:

- KG reasoning,
- explainability,
- GraphRAG,
- ML consistency,
- and computational Ayurvedic intelligence.
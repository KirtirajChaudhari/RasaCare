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

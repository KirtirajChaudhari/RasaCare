# CANONICAL_ENTITY_SCHEMA.md
# RasaCare — Canonical Entity Data Model Specification
**Version:** 2.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Authority:** This document supersedes `ONTOLOGY_SPEC.md` and `TRACKA_CANONICAL_ENTITY_SYSTEM.md` for schema definitions.  
**Grounded in:** `backend/canonicalization/models.py`, `backend/canonicalization/validators.py`, `backend/app/models/food.py`, `backend/app/services/diet/clinical_constraints.py`

---

## Ground Truth Constraints

- `backend/canonicalization/models.py` defines `EntityType` enum: `food`, `herb`, `disease`; prefixes `F`, `H`, `D`.
- `backend/canonicalization/validators.py` produces IDs in format `F000001` (minimum 6-digit zero-padded).
- `backend/app/models/food.py` is the canonical Postgres Food table.
- `backend/app/services/diet/clinical_constraints.py` `NutrientCaps` defines 11 nutrient dimensions.
- Neo4j currently uses name-only identity — no `canonical_id` property on any node.

---

## 1. Entity Type Taxonomy

### 1.1 Complete Entity Type Registry

| Entity Type | Canonical ID Prefix | Scope | Source in Codebase |
|---|---|---|---|
| `Food` | `F` | Any edible substance consumed for nutrition or ritual | `EntityType.FOOD` |
| `Herb` | `H` | Medicinal Ayurvedic botanical used therapeutically | `EntityType.HERB` |
| `Disease` | `D` | Clinical disease, disorder, or Ayurvedic nidana | `EntityType.DISEASE` |
| `Dosha` | *(controlled vocab — no sequential ID)* | Vata, Pitta, or Kapha | `:Dosha` nodes in Neo4j |
| `Rasa` | *(controlled vocab)* | One of 6 canonical tastes | `rasa` column on Food, Herb |
| `Virya` | *(controlled vocab)* | `ushna` or `sheeta` | `virya` column on Food, Herb |
| `Vipaka` | *(controlled vocab)* | `madhura`, `amla`, or `katu` | `vipaka` column on Food, Herb |
| `Guna` | *(controlled vocab)* | One of 12–20 gunas | `guna` column on Food, Herb |
| `Dhatu` | *(controlled vocab)* | One of 7 body tissues | Future: `:Dhatu` Neo4j nodes |
| `Agni` | *(controlled vocab)* | One of 4 digestive fire states | `agni` on Patient model |
| `Season` | *(controlled vocab)* | One of 6 Ritucharya seasons | Future |
| `Prakriti` | *(controlled vocab)* | One of 7 body constitutions | `prakriti` on Patient model |
| `Recipe` | *(future prefix `R`)* | Composed dish | `backend/app/models/recipe.py` |

### 1.2 Entity Type Distinguishing Rules

**Food vs Herb:** An entity is `Food` if its primary cultural context is nutritional. It is `Herb` if its primary context is medicinal/therapeutic. Substances appearing in both contexts (Turmeric, Ginger, Garlic) MUST be assigned to exactly one type based on dominant classical text usage. A `ALSO_USED_AS_HERB` relationship in Neo4j records the dual nature.

**Ingredient** is NOT a standalone type. Every ingredient reference MUST be resolved to a `Food` or `Herb` canonical ID during ingestion. Unresolvable ingredients are logged in `canonicalization_conflicts.csv`.

**Controlled Vocabulary Entities** (Dosha, Rasa, Virya, Vipaka, Guna, Dhatu, Agni, Season, Prakriti) MUST NOT receive sequential IDs. They are seeded as fixed Neo4j nodes. No new controlled vocabulary value may be added without ontology review.

---

## 2. Canonical Food Entity Schema

### 2.1 Complete Field Specification

```json
{
  "canonical_id": "F000001",
  "canonical_name": "mung bean",
  "scientific_name": "Vigna radiata",
  "common_names": {
    "en": "mung bean",
    "hi": "moong",
    "mr": "mug",
    "sa": "mudga",
    "ta": "pachai payaru",
    "te": "pesara pappu",
    "kn": "hesaru kalu",
    "gu": "mag"
  },
  "aliases": [
    "moong dal", "moong dhal", "mung dhal", "green gram",
    "green gram dhal", "split moong", "yellow moong", "mudga",
    "mung beans, mature seeds", "Mung Beans"
  ],
  "source_ids": {
    "usda_fdc_id": "174256",
    "indb_id": "GRN_008",
    "ayurgenix_id": "AYG_341",
    "ayurkosh_id": "AK_Mudga",
    "dr_joshi_id": null
  },
  "entity_type": "Food",
  "category": "legume",
  "subcategory": "dal",
  "food_group": "pulses_and_legumes",

  "ayurvedic_properties": {
    "rasa": {
      "value": ["madhura"],
      "confidence": 0.95,
      "source": "Charaka Samhita",
      "source_page": 141,
      "extraction_method": "classical_text",
      "clinician_verified": true
    },
    "virya": {
      "value": "sheeta",
      "confidence": 0.92,
      "source": "Charaka Samhita",
      "source_page": 141,
      "extraction_method": "classical_text",
      "clinician_verified": true
    },
    "vipaka": {
      "value": "madhura",
      "confidence": 0.90,
      "source": "Charaka Samhita",
      "source_page": 141,
      "extraction_method": "classical_text",
      "clinician_verified": true
    },
    "guna": {
      "value": ["laghu", "ruksha"],
      "confidence": 0.88,
      "source": "Bhavaprakasha",
      "source_page": 88,
      "extraction_method": "classical_text",
      "clinician_verified": true
    },
    "dosha_effect": {
      "vata": {
        "effect": "neutral",
        "numeric_score": 0.0,
        "confidence": 0.85,
        "source": "Charaka Samhita",
        "source_page": 141,
        "extraction_method": "classical_text",
        "clinician_verified": true
      },
      "pitta": {
        "effect": "pacifies",
        "numeric_score": -1.0,
        "confidence": 0.92,
        "source": "Charaka Samhita",
        "source_page": 141,
        "extraction_method": "classical_text",
        "clinician_verified": true
      },
      "kapha": {
        "effect": "pacifies",
        "numeric_score": -1.0,
        "confidence": 0.90,
        "source": "Charaka Samhita",
        "source_page": 141,
        "extraction_method": "classical_text",
        "clinician_verified": true
      }
    }
  },

  "nutritional_properties": {
    "per_100g_raw": {
      "calories_kcal": 347.0,
      "protein_g": 23.86,
      "carbs_g": 62.62,
      "fat_g": 1.15,
      "fiber_g": 16.3,
      "sugar_g": 6.6,
      "sodium_mg": 15.0,
      "potassium_mg": 1246.0,
      "phosphorus_mg": 367.0,
      "calcium_mg": 132.0,
      "iron_mg": 6.74,
      "zinc_mg": 2.68,
      "magnesium_mg": 189.0,
      "vitamin_c_mg": 4.8,
      "vitamin_b12_mcg": 0.0,
      "folate_mcg": 625.0,
      "cholesterol_mg": 0.0
    },
    "glycemic_index": 25,
    "glycemic_load": 15,
    "data_source": "USDA FoodData Central",
    "data_confidence": "high"
  },

  "clinical_properties": {
    "is_veg": true,
    "is_vegan": true,
    "has_egg": false,
    "has_meat": false,
    "has_seafood": false,
    "is_jain_safe": true,
    "is_gluten_free": true,
    "is_nightshade": false,
    "is_goitrogen": false,
    "is_abhishyandi": false,
    "ama_forming": false,
    "purine_content": "low",
    "oxalate_content": "low",
    "phosphorus_category": "high",
    "potassium_category": "high",
    "sodium_category": "low"
  },

  "pathya_apathya": {
    "pathya_for": ["T2DM", "OBESITY", "SKIN_DISEASE", "AMAVATA", "FEVER"],
    "apathya_for": [],
    "contraindications": [],
    "viruddha_combinations": [
      {
        "food_canonical_id": "F000089",
        "food_name": "milk",
        "reason": "Samanya viruddha — incompatible heating combination",
        "source": "Charaka Samhita",
        "confidence": 0.75
      }
    ]
  },

  "trust_score": 0.91,
  "trust_components": {
    "source_tier_score": 1.0,
    "completeness_score": 0.88,
    "clinician_verified_score": 1.0,
    "cross_source_agreement_score": 0.85
  },

  "provenance": {
    "primary_source": "Charaka Samhita",
    "primary_source_tier": 1,
    "dataset_sources": ["usda_fdc", "indb", "ayurgenix"],
    "created_by_script": "backend/scripts/init_kg.py",
    "last_enriched_by": "backend/scripts/enrich_ayurvedic_properties.py"
  },

  "status": "active",
  "is_deprecated": false,
  "deprecated_in_favor_of": null,
  "deprecation_reason": null,
  "created_at": "2026-01-15T10:22:00Z",
  "updated_at": "2026-05-16T08:00:00Z",
  "version": 3
}
```

### 2.2 Field Definitions — Identity

| Field | Type | Required | Rules |
|---|---|---|---|
| `canonical_id` | `string` | MUST | Format: `F` + zero-padded 6-digit minimum integer from `CanonicalIDGenerator`. Immutable after creation. |
| `canonical_name` | `string` | MUST | Lowercase, ASCII-normalized, stripped diacritics, trimmed. |
| `scientific_name` | `string\|null` | SHOULD | Linnaean binomial. Null for blends/preparations. |
| `common_names` | `object` | MUST | BCP-47 language tag → name. MUST include `en`. SHOULD include `hi`, `mr`, `sa`. |
| `aliases` | `array[string]` | MUST | All known variants across all datasets. Each alias is globally unique in the registry. |
| `source_ids` | `object` | SHOULD | Cross-reference IDs: `usda_fdc_id`, `indb_id`, `ayurgenix_id`, `ayurkosh_id`, `dr_joshi_id`. |

### 2.3 Ayurvedic Property — Provenance-Wrapped Format

Every Ayurvedic property MUST be stored as a provenance-wrapped object:

```json
{
  "value": "<controlled_vocab_value>",
  "confidence": 0.0,
  "source": "<citation string>",
  "source_page": null,
  "extraction_method": "<see controlled vocab below>",
  "clinician_verified": false
}
```

**Extraction method controlled vocabulary:**
- `"classical_text"` — direct quote from Charaka/Sushruta/Bhavaprakasha/Ashtanga Hridayam
- `"dataset_lookup"` — from AyurGenixAI, AyurKOSH, or Dr. Joshi datasets
- `"rule_inference"` — derived by `dosha_rules.py` from rasa/virya/vipaka combination
- `"llm_extraction"` — LLM-extracted from PDF; confidence MUST NOT exceed 0.40 without clinician validation
- `"nutritional_proxy"` — inferred from nutritional profile

**Dosha effect `numeric_score` mapping:** `pacifies` = `-1.0`, `aggravates` = `+1.0`, `neutral` = `0.0`. This numeric_score is consumed by `dosha_rules.py` and `scorer.py`.

### 2.4 Clinical Properties — 15 Required Fields

All 15 of these fields are currently absent from `backend/app/models/food.py` (CS-002 in `CLINICAL_SAFETY_REPORT.md`). They must be added via Alembic migration before `ClinicalConstraintEngine` can be activated.

`null` means undetermined. `null` MUST be treated as the most conservative assumption — worst-case exclusion applies.

| Field | Type | Drives |
|---|---|---|
| `is_veg` | `bool\|null` | Vegetarian filter |
| `is_vegan` | `bool\|null` | Vegan filter |
| `has_egg` | `bool\|null` | Eggetarian / vegan filter |
| `has_meat` | `bool\|null` | Non-veg filter |
| `has_seafood` | `bool\|null` | Seafood filter |
| `is_jain_safe` | `bool\|null` | Jain diet filter |
| `is_gluten_free` | `bool\|null` | `_h_celiac` — Celiac constraint |
| `is_nightshade` | `bool\|null` | Arthritis / autoimmune protocol |
| `is_goitrogen` | `bool\|null` | `_h_hypothyroid` — Hypothyroidism constraint |
| `is_abhishyandi` | `bool\|null` | CKD/edema Ayurvedic constraint; gout, NAFLD, amavata handlers |
| `ama_forming` | `bool\|null` | `_h_amavata` handler |
| `purine_content` | `"low"\|"moderate"\|"high"\|null` | `_h_gout` — Gout constraint |
| `oxalate_content` | `"low"\|"moderate"\|"high"\|null` | Kidney stone protocol |
| `phosphorus_category` | `"low"\|"moderate"\|"high"\|null` | CKD protocol. low <100mg, moderate 100–300mg, high >300mg per 100g |
| `potassium_category` | `"low"\|"moderate"\|"high"\|null` | CKD/cardiac. low <200mg, moderate 200–400mg, high >400mg |

---

## 3. Canonical Herb Entity Schema

### 3.1 Key Fields

```json
{
  "canonical_id": "H000001",
  "canonical_name": "ashwagandha",
  "scientific_name": "Withania somnifera",
  "common_names": {
    "en": "ashwagandha",
    "sa": "ashvagandha",
    "ta": "amukkira"
  },
  "aliases": ["ashvagandha", "Aswagandha", "winter cherry", "Indian ginseng", "withania"],
  "entity_type": "Herb",
  "herb_parts_used": ["root", "leaf", "berry"],
  "herb_form": ["powder", "decoction", "tablet", "churna"],
  "therapeutic_category": "rasayana",
  "ayurvedic_properties": { ... },
  "therapeutic_actions": [
    { "action": "adaptogenic", "source": "Charaka Samhita", "confidence": 0.95, "clinician_verified": true }
  ],
  "clinical_applications": {
    "indicated_for": ["FATIGUE", "ANXIETY", "INFERTILITY", "JOINT_PAIN"],
    "contraindicated_for": ["HYPERTHYROIDISM", "PREGNANCY_FIRST_TRIMESTER"],
    "drug_interactions": [
      { "drug_class": "thyroid_medications", "interaction_type": "potentiation", "severity": "moderate" }
    ]
  },
  "dosage": {
    "standard_adult_g_per_day": 3.0,
    "maximum_g_per_day": 12.0,
    "form": "root powder"
  }
}
```

### 3.2 Herb-Specific Rules

- Herb entities do NOT include `nutritional_properties` (herbs are not nutritionally tracked)
- Herb entities do NOT include the 15 `clinical_properties` boolean flags
- All `ayurvedic_properties` follow identical provenance-wrapped structure as Food
- `herb_parts_used` controlled vocabulary: `root`, `leaf`, `seed`, `bark`, `flower`, `fruit`, `rhizome`, `whole_plant`, `berry`
- `therapeutic_category` controlled vocabulary: `rasayana`, `medhya`, `digestive`, `antipyretic`, `analgesic`, `adaptogenic`, `immunomodulatory`

---

## 4. Canonical Disease Entity Schema

### 4.1 Key Fields

```json
{
  "canonical_id": "D000001",
  "canonical_name": "type 2 diabetes mellitus",
  "icd10_code": "E11",
  "ayurvedic_name": "Madhumeha",
  "condition_code": "T2DM",
  "entity_type": "Disease",
  "ayurvedic_pathology": {
    "dosha_associations": { "primary": "kapha", "secondary": ["pitta", "vata"], "confidence": 0.91 },
    "dhatu_affected": ["medo", "mamsa", "rakta", "shukra"]
  },
  "clinical_criteria": {
    "diagnostic_markers": { "hba1c_threshold_percent": 6.5, "fasting_glucose_mgdl": 126 }
  },
  "diet_constraints": {
    "nutrient_caps": { "sugar_g_per_day": 25.0, "simple_carbs_percent": 0.40 },
    "excluded_food_categories": ["high_gi_grains", "refined_sugar"],
    "recommended_food_categories": ["low_gi_grains", "legume", "bitter_gourd"]
  }
}
```

`condition_code` MUST match the `ConditionCode` enum in `backend/app/services/diet/clinical_constraints.py`.

---

## 5. Controlled Vocabulary Entity Schemas

### 5.1 Dosha (3 nodes, permanently seeded)
Values: `"Vata"`, `"Pitta"`, `"Kapha"`

### 5.2 Rasa (6 nodes)
Values: `"madhura"`, `"amla"`, `"lavana"`, `"katu"`, `"tikta"`, `"kashaya"`

### 5.3 Virya (2 nodes)
Values: `"ushna"`, `"sheeta"` — mutually exclusive on any single entity

### 5.4 Vipaka (3 nodes)
Values: `"madhura"`, `"amla"`, `"katu"`

### 5.5 Guna (12 primary nodes)
Values: `"guru"`, `"laghu"`, `"snigdha"`, `"ruksha"`, `"manda"`, `"tikshna"`, `"sthira"`, `"sara"`, `"mridu"`, `"kathina"`, `"picchila"`, `"vishada"`

### 5.6 Dhatu (7 nodes)
Values: `"rasa"`, `"rakta"`, `"mamsa"`, `"meda"`, `"asthi"`, `"majja"`, `"shukra"`

### 5.7 Season (6 nodes)
Values: `"vasanta"`, `"grishma"`, `"varsha"`, `"sharada"`, `"hemanta"`, `"shishira"`

---

## 6. Entity Uniqueness and Alias Rules

### 6.1 Primary Key
`canonical_id` is immutable. MUST NOT be changed. MUST NOT be recycled after deprecation.

### 6.2 Name Normalization Algorithm
Before any ID lookup or creation, the input name MUST be normalized:
1. `name.lower()`
2. Unicode NFD decomposition → strip combining characters (diacritics)
3. Encode as ASCII ignoring non-ASCII characters
4. Strip leading/trailing whitespace
5. Collapse all internal whitespace sequences to single space

Example: `"Āmalakī"` → `"amalaki"`. Example: `"Ghee, Clarified Butter"` → `"ghee, clarified butter"`.

### 6.3 Alias Uniqueness Constraint
One alias MUST map to exactly one `canonical_id`. Violation raises `CanonicalIDCollision` and writes to `canonicalization_conflicts.csv`. MUST NOT silently overwrite.

### 6.4 Conflict States

| State | Condition | Action |
|---|---|---|
| `SAFE_MERGE` | Scientific name match + full alias overlap | Auto-merge allowed |
| `REVIEW_REQUIRED` | Alias overlap, conflicting properties | Block ingestion; require human review |
| `SOURCE_CONFLICT` | Same name, contradictory dosha effects from classical sources | Use higher-confidence source; flag for expert |
| `ONTOLOGY_CONFLICT` | One source Food, another Herb | Classify by dominant usage; create cross-reference |

---

## 7. Confidence and Trust Scores

### 7.1 Per-Field Confidence Caps by Extraction Method

| Method | Max Confidence | Notes |
|---|---|---|
| `classical_text` + `clinician_verified: true` | 1.0 | Gold standard |
| `classical_text` without verification | 0.85 | Awaiting validation |
| `dataset_lookup` (AyurGenixAI, AyurKOSH) | 0.75 | Secondary source |
| `rule_inference` | 0.65 | Derived |
| `nutritional_proxy` | 0.50 | Estimated |
| `llm_extraction` unvalidated | 0.40 | Hard cap |
| `llm_extraction` + `clinician_verified: true` | 0.85 | After validation |

### 7.2 Overall Trust Score Formula

```
trust_score = mean(source_tier_score, completeness_score, clinician_verified_score, cross_source_agreement_score)
```

| Source Tier | Tier Score |
|---|---|
| Tier 1 (USDA/ICMR/classical text) | 1.0 |
| Tier 2 (Dr. Joshi/AyurKOSH) | 0.85 |
| Tier 3 (AyurGenixAI, prototype) | 0.70 |
| Tier 4 (quarantined) | 0.00 |

### 7.3 Trust Score Behavior Thresholds

| Range | Behavior |
|---|---|
| 0.90–1.00 | Used without warnings |
| 0.70–0.89 | Used; `data_confidence: "medium"` set |
| 0.50–0.69 | Used with warning in plan |
| 0.00–0.49 | Excluded from recommendations; flagged for enrichment |

---

## 8. Versioning and Deprecation

### 8.1 Immutable Fields
`canonical_id`, `entity_type`, `created_at`

### 8.2 Modification Protocol
On any field change: increment `version`; update `updated_at`; write audit log entry.

### 8.3 Deprecation Protocol
NEVER delete. Set `is_deprecated: true`; set `deprecated_in_favor_of` to surviving canonical_id; transfer all aliases to surviving entity; add `MERGED_INTO` Neo4j relationship. All registry queries MUST default to `WHERE is_deprecated = false`.

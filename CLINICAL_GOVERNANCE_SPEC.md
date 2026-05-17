# CLINICAL GOVERNANCE SPECIFICATION — RasaCare
**Version:** 1.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Grounded in:** `CLINICAL_SAFETY_REPORT.md` (13 findings), `backend/app/services/diet/clinical_constraints.py`, `backend/app/models/patient.py`, `backend/app/services/diet/generator.py`, `backend/app/services/diet/scorer.py`

---

## 1. Executive Summary

The `ClinicalConstraintEngine` (`clinical_constraints.py`, 1,229 lines) defines handlers for 22 medical conditions and 8 surgical histories. It is **never called** anywhere in production (CS-001 CRITICAL). This spec defines the governance framework that MUST be implemented before the engine can be safely activated.

**Current clinical safety status:**
- A CKD Stage 5 patient receives no protein restriction → directly dangerous
- A celiac patient receives no gluten filtering
- A T2DM patient with HbA1c >9.0 receives no carbohydrate cap
- No drug-food interaction checking exists
- No disclaimer on any API response or PDF output
- Allergy check is exact string match with no ingredient expansion

This document defines what must be true before the constraint engine can be enabled.

---

## 2. Clinical Risk Classification

All 22 conditions handled by `ClinicalConstraintEngine` are classified into risk classes. Risk class determines the minimum evidence threshold and the minimum safety check coverage required before the handler can be considered production-ready.

### Class A — High Clinical Risk (life-threatening if mishandled)

Patient harm possible from a single incorrect diet plan. These handlers MUST have clinician-verified constraints with evidence_level ≥ `expert_clinical` before activation.

| Condition | Handler in `clinical_constraints.py` | Key Constraint |
|---|---|---|
| CKD Stage 3–5 | `_h_kidney_disease` | Protein 40–70g/day; phosphorus restriction; potassium restriction |
| Heart Failure | `_h_heart_failure` | Sodium ≤1,500 mg/day |
| T2DM (HbA1c >9.0) | `_h_diabetes` | Carbohydrate ≤130g/day; glycemic load <20/meal |
| Gout (acute) | `_h_gout` | Purine <400mg/day; no organ meats, shellfish |
| Celiac Disease | `_h_celiac` | Zero gluten — absolute exclusion |
| Post-bariatric surgery (<3 months) | `_h_bariatric` | Calories at 50% of normal; protein priority |
| Severe Hyperthyroidism | `_h_hyperthyroid` | No goitrogens; iodine restriction |

### Class B — Moderate Clinical Risk (harm possible over time)

Sustained incorrect diet could worsen condition. Handlers MUST have evidence_level ≥ `curated_dataset` and at least one clinical citation.

| Condition | Handler | Key Constraint |
|---|---|---|
| T2DM (HbA1c <9.0) | `_h_diabetes` | Carbohydrate ≤180g/day; low glycemic index foods |
| Hypertension | `_h_hypertension` | Sodium ≤2,000 mg/day; DASH-aligned |
| PCOS | `_h_pcos` | Low glycemic; anti-inflammatory |
| Hypothyroidism | `_h_hypothyroid` | Limit goitrogens; selenium-adequate |
| NAFLD | `_h_nafld` | Low fat; low sugar; no alcohol |
| Hyperlipidemia | `_h_hyperlipidemia` | Saturated fat ≤10% of calories |
| Kidney Stones | `_h_kidney_stones` | Oxalate restriction (calcium oxalate stones) |
| Amavata (Rheumatoid) | `_h_amavata` | Avoid ama-forming, abhishyandi foods |

### Class C — Low Clinical Risk (lifestyle guidance)

Handlers produce recommendations, not medical restrictions. Can use `curated_dataset` evidence.

| Condition | Handler | Notes |
|---|---|---|
| IBS | `_h_ibs` | Currently advisory only in code; acceptable for Class C |
| Gastritis | `_h_gastritis` | Currently advisory only; acceptable for Class C |
| Anemia | `_h_anemia` | Currently advisory only; acceptable for Class C |
| Osteoporosis | `_h_osteoporosis` | Currently advisory only; acceptable for Class C |
| Obesity | `_h_obesity` | Calorie restriction only; low risk |

---

## 3. Constraint Engine Wiring (CS-001 Fix)

### 3.1 Current (broken) call chain

```python
# backend/app/services/diet/generator.py
# ClinicalConstraintEngine is NEVER imported here
# All diet plans bypass clinical constraints entirely
```

### 3.2 Required call chain after fix

```python
# backend/app/services/diet/generator.py

from backend.app.services.diet.clinical_constraints import ClinicalConstraintEngine

class DietGenerator:
    def generate(self, patient: Patient, request: DietRequest) -> DietPlan:
        
        # Step 1: Get candidate foods (existing logic)
        candidate_foods = self._get_candidate_foods(patient, request)
        
        # Step 2: Initialize constraint engine
        engine = ClinicalConstraintEngine(patient)
        
        # Step 3: Validate engine can run (checks required fields exist)
        validation_result = engine.validate_patient_data()
        if not validation_result.can_run:
            self._log_clinical_data_gap(patient.id, validation_result.missing_fields)
            # Fall through to generate plan WITHOUT clinical constraints
            # Plan MUST include disclaimer that clinical constraints could not be applied
        
        # Step 4: Apply constraints to candidate foods (if engine can run)
        if validation_result.can_run:
            allowed_foods, warnings = engine.apply_constraints(candidate_foods)
        else:
            allowed_foods = candidate_foods
            warnings = [f"Clinical constraints could not be applied: {validation_result.missing_fields}"]
        
        # Step 5: Score and rank allowed foods (existing scorer logic)
        scored_foods = self._score_foods(allowed_foods, patient)
        
        # Step 6: Build meal plan
        plan = self._build_plan(scored_foods, patient, request)
        
        # Step 7: Add mandatory disclaimer
        plan.disclaimer = STANDARD_DISCLAIMER
        plan.clinical_warnings = warnings
        
        return plan
```

### 3.3 Engine Validation (required before activation)

```python
class ClinicalConstraintEngine:
    def validate_patient_data(self) -> ValidationResult:
        """Check that patient and food models have the required fields."""
        missing = []
        
        # Check Patient model fields (CS-003)
        if not hasattr(self.patient, 'dietary_preference'):
            missing.append("patient.dietary_preference")
        if not hasattr(self.patient, 'food_restrictions'):
            missing.append("patient.food_restrictions")
        if not hasattr(self.patient, 'medications'):
            missing.append("patient.medications")
        
        # Check Food model fields for active conditions (CS-002)
        active_conditions = self.patient.conditions or []
        if "CELIAC" in active_conditions or "GLUTEN_INTOLERANCE" in active_conditions:
            # Verify is_gluten_free field exists on Food model
            if not self._food_model_has_field("is_gluten_free"):
                missing.append("food.is_gluten_free (required for celiac handler)")
        if "GOUT" in active_conditions:
            if not self._food_model_has_field("purine_content"):
                missing.append("food.purine_content (required for gout handler)")
        if "CKD" in str(active_conditions):
            if not self._food_model_has_field("phosphorus_mg"):
                missing.append("food.phosphorus_mg (required for CKD handler)")
        
        can_run = len(missing) == 0
        return ValidationResult(can_run=can_run, missing_fields=missing)
```

---

## 4. Patient Model: Required Fields (CS-003 Fix)

The following fields MUST be added to `backend/app/models/patient.py` and `backend/app/schemas/patient.py` via Alembic migration before the constraint engine can fully operate.

### 4.1 Fields to Add

```python
# backend/app/models/patient.py

# Dietary preference (required by _apply_dietary_preference)
dietary_preference = Column(
    String(50),
    nullable=True,
    comment="Controlled: vegetarian, vegan, eggetarian, non_vegetarian, jain"
)

# Food restrictions (required by _apply_food_restrictions)
food_restrictions = Column(
    JSONB,
    nullable=True,
    default=list,
    comment="List of strings: gluten_free, nightshade_free, goitrogen_free, etc."
)

# Medications (required for drug-food interaction checking, CS-005)
medications = Column(
    JSONB,
    nullable=True,
    default=list,
    comment="List of medication objects: {name, drug_class, dose_mg, frequency}"
)

# Pregnancy status (required for vulnerable population safeguard, CS-007)
pregnancy_status = Column(
    String(30),
    nullable=True,
    comment="Controlled: not_pregnant, first_trimester, second_trimester, third_trimester, lactating, unknown"
)

# Pediatric flag
is_pediatric = Column(
    Boolean,
    nullable=True,
    comment="True if patient age < 18; drives pediatric portion constraints"
)

# Immunocompromised flag (raw food warnings)
is_immunocompromised = Column(
    Boolean,
    nullable=True,
    default=False,
    comment="True if patient is immunocompromised; drives raw food warnings"
)
```

### 4.2 dietary_preference Controlled Vocabulary

| Value | Description | Active Constraint |
|---|---|---|
| `vegetarian` | No meat, poultry, seafood | `has_meat=false`, `has_seafood=false` required |
| `vegan` | No animal products | Above + `has_egg=false`, `is_vegan=true` required |
| `eggetarian` | Vegetarian + eggs | `has_meat=false`, `has_seafood=false` required |
| `non_vegetarian` | No restriction | No dietary filter applied |
| `jain` | No root vegetables, no meat | `is_jain_safe=true` required |
| `null` | Not specified | No filter applied; warn in output |

### 4.3 pregnancy_status Safety Protocol

When `pregnancy_status` is set to any trimester or `"lactating"`:

1. **Restrict herbal formulations**: Many Ayurvedic herbs are contraindicated in pregnancy (`ashwagandha`, `triphala`, `guggul`). These MUST be excluded.
2. **Increase folate and iron**: Recommend `high folate_mcg` and `high iron_mg` foods.
3. **Restrict raw foods**: No raw sprouts, raw fish, unpasteurized products.
4. **Restrict certain fish**: High-mercury species.
5. **API response flag**: `"patient_group": "pregnant"` in plan output.
6. **PDF disclaimer**: Include "Recommendations for pregnant/lactating patients must be reviewed by a qualified healthcare provider before following."

When `pregnancy_status is null` AND patient `gender == "F"` AND age is 15–50: API response MUST include a note: "Pregnancy status not provided. If you are pregnant or breastfeeding, please consult your doctor before following this plan."

---

## 5. Allergy Safety (CS-004 Fix)

### 5.1 Current (broken) implementation

```python
# generator.py
def _allergenic(f: Food) -> bool:
    return f.name in allergy_set  # Exact string match only
```

### 5.2 Required implementation

```python
# EU 14 + FDA 9 major allergen categories
ALLERGEN_TAXONOMY = {
    "milk": ["milk", "whole milk", "buttermilk", "cheese", "paneer", "cream", "butter", "ghee",
             "cow milk", "buffalo milk", "curd", "yogurt", "dahi", "lassi", "kheer", "dairy"],
    "peanut": ["peanut", "groundnut", "peanut oil", "groundnut oil", "monkey nut"],
    "tree_nut": ["almond", "cashew", "walnut", "pistachio", "hazelnut", "brazil nut",
                 "badam", "kaju", "akhrot", "pista"],
    "wheat": ["wheat", "atta", "maida", "semolina", "suji", "rawa", "bread", "roti", "chapati",
              "naan", "wheat flour", "whole wheat"],
    "gluten": ["wheat", "barley", "rye", "oats", "spelt", "atta", "maida"],
    "egg": ["egg", "eggs", "egg white", "egg yolk", "mayonnaise", "omelette"],
    "fish": ["fish", "salmon", "tuna", "cod", "mackerel", "sardine", "herring", "anchovy",
             "pomfret", "rohu", "katla"],
    "shellfish": ["shrimp", "prawn", "crab", "lobster", "crayfish", "clam", "oyster",
                  "scallop", "squid", "jhinga"],
    "sesame": ["sesame", "til", "sesame oil", "til oil", "tahini"],
    "soy": ["soy", "soya", "tofu", "soy milk", "edamame", "tempeh", "miso"],
    "mustard": ["mustard", "mustard seed", "mustard oil", "rai", "sarson"],
    "lupin": ["lupin", "lupine"],
    "celery": ["celery"],
    "sulphite": ["dried fruits", "wine", "vinegar"],
    "mollusc": ["snail", "clam", "squid", "octopus"],
}

def _allergenic(f: Food, allergy_set: set[str]) -> bool:
    """
    Check if a food triggers any allergy in allergy_set.
    Uses allergen taxonomy expansion + normalized exact match + fuzzy fallback.
    """
    food_name_normalized = normalize_name(f.name)
    
    # Step 1: Direct normalized match
    if food_name_normalized in allergy_set:
        return True
    
    # Step 2: Allergen category expansion
    for allergen_key in allergy_set:
        allergen_normalized = normalize_name(allergen_key)
        # Check if the allergen is a category key
        if allergen_normalized in ALLERGEN_TAXONOMY:
            # Check if the food name matches any synonym in the category
            for synonym in ALLERGEN_TAXONOMY[allergen_normalized]:
                if normalize_name(synonym) == food_name_normalized:
                    return True
                if normalize_name(synonym) in food_name_normalized:
                    return True
    
    # Step 3: Check food.contains_allergens field (when populated)
    if hasattr(f, 'contains_allergens') and f.contains_allergens:
        food_allergens = {normalize_name(a) for a in f.contains_allergens}
        if food_allergens & allergy_set:
            return True
    
    return False
```

---

## 6. Drug-Food Interaction Framework (CS-005 — Phase 1)

Full drug-food interaction checking (Phase 2) requires a medication interaction database. This section defines Phase 1 — the minimum safe implementation using the `medications` field.

### 6.1 Phase 1: Critical Interaction Checklist

A small hardcoded table of the highest-consequence interactions. This provides protection for the most dangerous drug-food pairs while the full interaction database is built.

```python
# backend/app/services/diet/drug_food_interactions.py

CRITICAL_DRUG_FOOD_INTERACTIONS = [
    {
        "drug_class": "anticoagulant_warfarin",
        "keywords": ["warfarin", "coumadin"],
        "restrict_foods": ["vitamin_k_rich"],
        "food_categories_affected": ["spinach", "kale", "broccoli", "cabbage", "parsley",
                                      "green tea", "liver", "green leafy vegetables"],
        "reason": "High vitamin K foods reduce warfarin effectiveness (INR destabilization)",
        "severity": "CRITICAL",
        "action": "warn_and_limit"
    },
    {
        "drug_class": "maoi",
        "keywords": ["phenelzine", "tranylcypromine", "selegiline", "isocarboxazid"],
        "restrict_foods": ["tyramine_rich"],
        "food_categories_affected": ["aged cheese", "fermented foods", "soy sauce", "beer",
                                      "wine", "processed meat", "fava beans"],
        "reason": "Tyramine + MAOI → hypertensive crisis (potentially fatal)",
        "severity": "CRITICAL",
        "action": "exclude"
    },
    {
        "drug_class": "ace_inhibitor",
        "keywords": ["lisinopril", "enalapril", "ramipril", "captopril"],
        "restrict_foods": ["high_potassium"],
        "food_categories_affected": ["banana", "potato", "tomato", "orange", "avocado",
                                      "dark leafy greens", "salt substitute"],
        "reason": "High potassium + ACE inhibitor → hyperkalemia",
        "severity": "HIGH",
        "action": "warn_and_limit"
    },
    {
        "drug_class": "thyroid_hormone",
        "keywords": ["levothyroxine", "thyroxine", "synthroid"],
        "restrict_foods": ["goitrogenic"],
        "food_categories_affected": ["cabbage", "broccoli", "cauliflower", "kale",
                                      "turnip", "soy", "millet"],
        "reason": "Goitrogens reduce levothyroxine absorption",
        "severity": "MODERATE",
        "action": "warn"
    },
    {
        "drug_class": "statin",
        "keywords": ["atorvastatin", "simvastatin", "rosuvastatin", "lovastatin"],
        "restrict_foods": ["grapefruit"],
        "food_categories_affected": ["grapefruit", "grapefruit juice"],
        "reason": "Grapefruit inhibits CYP3A4, increasing statin blood levels",
        "severity": "MODERATE",
        "action": "warn"
    },
]

def check_drug_food_interactions(patient_medications: list[dict], food: Food) -> list[dict]:
    """
    Phase 1: Check food against critical drug-food interaction list.
    Returns list of interaction warnings (empty = safe).
    """
    warnings = []
    if not patient_medications:
        return warnings
    
    food_name_normalized = normalize_name(food.name)
    
    for medication in patient_medications:
        drug_name = normalize_name(medication.get("name", ""))
        
        for interaction in CRITICAL_DRUG_FOOD_INTERACTIONS:
            # Check if medication matches this interaction's drug class
            if any(normalize_name(kw) in drug_name for kw in interaction["keywords"]):
                # Check if food is in the restricted category
                if any(normalize_name(cat) in food_name_normalized or
                       food_name_normalized in normalize_name(cat)
                       for cat in interaction["food_categories_affected"]):
                    warnings.append({
                        "drug_class": interaction["drug_class"],
                        "food": food.name,
                        "severity": interaction["severity"],
                        "reason": interaction["reason"],
                        "action": interaction["action"]
                    })
    
    return warnings
```

### 6.2 Phase 2 (Future)

Phase 2 requires integration with an open drug-food interaction database (FDA Drug Interaction Database, DrugBank, or similar). This is out of scope for Stage 2 but the `medications` field addition in Phase 1 provides the data substrate required.

---

## 7. Disclaimer Architecture (CS-006 Fix)

### 7.1 Standard Disclaimer Text

```python
STANDARD_DISCLAIMER = (
    "This diet plan is generated by an AI-assisted Ayurvedic system and is intended for "
    "general wellness guidance only. It is not a substitute for professional medical advice, "
    "diagnosis, or treatment. Always consult a qualified healthcare provider or registered "
    "dietitian before making significant changes to your diet, especially if you have a "
    "medical condition, are taking medications, or are pregnant or breastfeeding. "
    "RasaCare does not accept liability for any adverse effects arising from following "
    "these recommendations without professional supervision."
)

CLINICAL_PATIENT_DISCLAIMER = (
    "IMPORTANT: This plan was generated for a patient with one or more active medical "
    "conditions. These recommendations are advisory only and must be reviewed and approved "
    "by the treating physician or registered dietitian before being followed. "
    "Clinical parameters (HbA1c, eGFR, sodium, potassium) must be monitored as directed "
    "by your healthcare provider."
)
```

### 7.2 API Response Placement

Every diet plan API response at `/api/v1/diet/prescriptions` and `/api/v1/diet/generate` MUST include:

```json
{
  "plan_id": "...",
  "meals": [...],
  "disclaimer": {
    "text": "This diet plan is generated by an AI-assisted Ayurvedic system...",
    "clinical_disclaimer": "IMPORTANT: This plan was generated for a patient with...",
    "generated_at": "ISO-8601",
    "version": "1.0"
  },
  "clinical_warnings": [],
  "confidence": 0.739
}
```

### 7.3 PDF Output Placement

`backend/app/services/pdf_service.py` MUST add:
1. Disclaimer text in the PDF footer of every page
2. Prominent disclaimer box on page 1 (before meal plan content)
3. For clinical patients: red-bordered warning box immediately after patient information section

---

## 8. Vulnerable Population Safeguards (CS-007 Fix)

### 8.1 Detection Logic

```python
def detect_vulnerable_population(patient: Patient) -> dict:
    flags = {}
    
    # Pregnancy
    if patient.pregnancy_status in ["first_trimester", "second_trimester", 
                                     "third_trimester", "lactating"]:
        flags["pregnant_or_lactating"] = True
    elif patient.pregnancy_status is None and patient.gender == "F" and 15 <= patient.age <= 50:
        flags["pregnancy_status_unknown"] = True
    
    # Pediatric (age < 18)
    if patient.age is not None and patient.age < 18:
        flags["pediatric"] = True
        if patient.age < 5:
            flags["early_childhood"] = True
    
    # Elderly (age >= 65)
    if patient.age is not None and patient.age >= 65:
        flags["elderly"] = True
    
    # Immunocompromised
    if patient.is_immunocompromised:
        flags["immunocompromised"] = True
    
    return flags
```

### 8.2 Safeguards by Population

**Pregnant/Lactating patients:**
- Exclude herbs: ashwagandha, triphala, guggul, neem, turmeric in high doses
- Promote: folate-rich foods, iron-rich foods, calcium-rich foods
- Exclude: high-mercury fish, raw/unpasteurized foods
- Flag in response: `"patient_group": "pregnant"` with disclaimer

**Pediatric patients (age <18):**
- Portion sizes scaled by age (50% at age 5, 75% at age 12, 90% at age 15)
- Exclude: stimulant herbs (brahmi high doses), astringent-heavy foods for very young
- Promote: calcium-rich, iron-rich for growth
- Flag in response: `"patient_group": "pediatric_N_years"`

**Elderly patients (age ≥65):**
- Default lower protein target (1.0–1.2 g/kg vs 1.2–1.5 g/kg for adults)
- Promote: easy-to-digest foods (Laghu guna), cooked vegetables over raw
- Reduce: spicy/pungent foods (Katu rasa) if Vata-dominant

**Immunocompromised patients:**
- Exclude ALL raw foods (raw sprouts, uncooked eggs, rare meat, raw fish, unpasteurized dairy)
- Exclude fermented foods (increased infection risk)
- Flag in response: `"patient_group": "immunocompromised"` with warning

---

## 9. Audit Trail Requirements

Every diet plan generation event MUST produce an immutable audit record.

### 9.1 Audit Record Schema

```python
# backend/app/models/audit_logger.py — extend existing AuditLog

diet_plan_audit = {
    "event_type": "diet_plan_generated",
    "plan_id": str,
    "patient_id": str,
    "generated_at": datetime,
    "prakriti": str,
    "prakriti_mode": "ml_model" | "heuristic_stub" | "manual",
    "active_conditions": list[str],
    "clinical_engine_applied": bool,
    "clinical_engine_validation_failures": list[str],
    "drug_interactions_checked": bool,
    "medications_provided": bool,
    "vulnerable_population_flags": dict,
    "foods_excluded_by_allergy": int,
    "foods_excluded_by_clinical_constraint": int,
    "clinical_warnings_count": int,
    "disclaimer_included": bool,
    "kg_component_score": float,
    "ml_component_score": float,
    "composite_score": float,
    "confidence": float,
    "request_ip": str,
    "user_id": str,
    "user_role": str
}
```

### 9.2 Audit Access Controls

- `GET /audit/diet-plans` requires role `DOCTOR` or `ADMIN`
- `GET /audit/diet-plans/{plan_id}` requires role `DOCTOR` or `ADMIN`
- Patients CANNOT read audit records for other patients
- All audit reads are themselves logged (`event_type: "audit_read"`)

---

## 10. Clinical Content Validation Policy

### 10.1 Numeric Threshold Citations

All hardcoded clinical thresholds in `clinical_constraints.py` MUST have inline citations before the engine is considered production-ready. Example of required format:

```python
# Currently (no citation):
HBA1C_SEVERE = 9.0

# Required format:
HBA1C_SEVERE = 9.0  # ADA Standards of Medical Care in Diabetes (2024), Table 6.2
HBA1C_TARGET = 7.0  # ADA 2024 Standards, individualized target for most adults
CKD_PROTEIN_STAGE5 = 40  # KDIGO 2012 Clinical Practice Guideline for CKD, Chapter 4.1
SODIUM_CAP_HEART_FAILURE = 1500  # AHA/ACC 2022 Heart Failure Guideline, Section 7.4
```

### 10.2 Minimum Evidence Levels by Risk Class

| Risk Class | Min Evidence Level | Min Confidence | Clinician Review Required |
|---|---|---|---|
| Class A (life-threatening) | `classical_text` OR `peer_reviewed` | ≥ 0.85 | YES — licensed physician or dietitian |
| Class B (moderate risk) | `expert_clinical` | ≥ 0.70 | YES — Ayurvedic practitioner minimum |
| Class C (lifestyle) | `curated_dataset` | ≥ 0.60 | Recommended but not mandatory |

### 10.3 Pre-Activation Checklist for Each Handler

Before any Class A or B handler is enabled in production, ALL must be checked:

- [ ] Handler logic reviewed by Ayurvedic clinician
- [ ] All numeric thresholds have inline citations
- [ ] Required Food model fields verified to exist (no `getattr` returning None)
- [ ] Required Patient model fields verified to exist
- [ ] Handler tested with unit test: "patient with condition X does not receive food Y"
- [ ] Handler tested with integration test: end-to-end plan generation with active condition
- [ ] Plan output verified to include clinical_warning when constraint is applied
- [ ] API response verified to include disclaimer

---

## 11. Incident Response Process

When a diet plan safety incident is detected (wrong recommendation for a medical condition, allergy miss, drug interaction not caught):

1. **Detection** (0–24h): Log incident report; capture `plan_id`, `patient_id`, `condition`, actual vs expected recommendation
2. **Disable** (0–4h if Class A severity): Disable the specific handler or model weight that caused the error via feature flag
3. **Investigate** (24–72h): Trace through audit log; identify which constraint was missing or miscalculated
4. **Correct** (72h–1 week): Fix root cause; write test that would have caught the incident
5. **Communicate** (24–72h): Notify affected patients and their doctors via in-app message; do not email from production system without legal review
6. **Prevent** (1–2 weeks): Add the incident to the pre-activation checklist; add regression test

**Severity levels:**
- S1 (Class A condition with active dangerous constraint missing): Immediate disable + patient notification
- S2 (Class B condition with constraint missing): Fix within 48h
- S3 (Class C advisory missing): Fix within next sprint

# CLINICAL SAFETY REPORT — RasaCare Forensic Audit
**Audit Date:** 2026-05-16  
**Auditor:** Forensic Agent (Claude Code)  
**Status:** Stage 1 — Read-Only Forensic Audit  

---

## Executive Summary

RasaCare's prior clinical safety analysis correctly identified `ClinicalConstraintEngine` as dead code. This full forensic re-audit confirms that finding with additional evidence, and surfaces **critical new safety issues** including absent vulnerable population safeguards, no disclaimer on any API response, unvalidated allergy matching, and complete absence of drug-food interaction checking.

---

## CS-001 — CRITICAL | ClinicalConstraintEngine Is Dead Code
**Files:** `backend/app/services/diet/clinical_constraints.py` (1,229 lines), `backend/app/services/diet/generator.py`

`ClinicalConstraintEngine` defines handlers for 22 medical conditions (T2DM, CKD stages 1–5, Gout, Hypertension, Heart Failure, PCOS, Celiac, Bariatric surgery, etc.) and 8 surgical histories. Codebase-wide search confirms **zero import sites** in any production file. The class is never instantiated and never called.

**Active clinical consequences:**
- T2DM patient with HbA1c > 9.0 receives no carbohydrate cap (engine specifies ≤130g/day at `clinical_constraints.py:479`)
- CKD Stage 5 patient receives no protein (40g/day) or phosphorus restriction — directly dangerous for renal failure
- Celiac patient receives no gluten-free filtering (`_h_celiac` correctly excludes gluten-containing foods, but is never called)
- Post-bariatric surgery patient at 1 month receives full calorie plan instead of 50% reduced (`clinical_constraints.py:1107`)
- Gout patient receives no purine restriction
- Heart failure patient receives no sodium restriction (1,500 mg/day cap at `clinical_constraints.py:977` is dead)

**Evidence:** `grep -rn "ClinicalConstraintEngine" backend/app/` returns only `clinical_constraints.py:130` (definition) and `surgical_history.py:5` (docstring comment). Zero call sites.

---

## CS-002 — CRITICAL | Food Model Missing 14+ Fields Required by Clinical Engine
**File:** `backend/app/models/food.py`

The `Food` ORM model does not contain any of the following fields that `ClinicalConstraintEngine` accesses via `getattr`:

| Field | Used by Handler(s) |
|---|---|
| `is_vegan` | `_apply_dietary_preference` |
| `has_meat` | `_apply_dietary_preference` |
| `has_seafood` | `_apply_dietary_preference` |
| `has_egg` | `_apply_dietary_preference` |
| `is_jain_safe` | `_apply_dietary_preference` |
| `is_gluten_free` | `_h_celiac`, `_apply_food_restrictions` |
| `is_nightshade` | `_apply_food_restrictions` |
| `is_goitrogen` | `_h_hypothyroid` |
| `is_abhishyandi` | `_h_gout`, `_h_nafld`, `_h_amavata`, `_h_hyperlipidemia` |
| `ama_forming` | `_h_amavata` |
| `derived_guna` | `_h_diabetes`, `_h_pcos`, `_h_kidney_stones` |
| `purine_content` | `_h_gout` |
| `oxalate_content` | `_h_kidney_stones`, `_apply_food_restrictions` |
| `water` | `_parse_food_properties_for_ml` in `scorer.py:308` |

Even if the engine were wired in, `getattr(f, "is_gluten_free", None)` would always return `None` — the celiac handler produces zero exclusions regardless.

---

## CS-003 — CRITICAL | Patient Model Missing Clinical Fields
**File:** `backend/app/models/patient.py`

`ClinicalConstraintEngine` accesses `patient.dietary_preference` and `patient.food_restrictions`. Neither field exists in the `Patient` ORM model. The `Patient` model also lacks:
- `medications` — no drug-food interaction checking is possible (see CS-005)
- `pregnancy_status` / `is_lactating` — no vulnerable population flagging possible (see CS-007)

---

## CS-004 — HIGH | Allergy Check: Exact String Match, No Ingredient Expansion
**File:** `backend/app/services/diet/generator.py`

```python
def _allergenic(f: Food) -> bool:
    return f.name in allergy_set
```

Allergies stored as free-text JSON array with exact-match lookup:
- Patient storing `"milk"` not protected from `"Whole Milk"`, `"Cow's Milk"`, `"Buttermilk"`, `"Milk Powder"`
- No ingredient-level check — patient allergic to peanuts not protected from foods with peanut oil
- No standard allergen taxonomy (EU 14 major allergens, FDA 9 major allergens)
- No fuzzy matching

---

## CS-005 — HIGH | No Drug-Food Interaction Checking
**File:** `backend/app/models/patient.py`

No `medications` field on the `Patient` model. No drug-food interaction module exists anywhere in the codebase. Unchecked dangerous interactions include:
- Warfarin + vitamin K-rich foods — INR destabilization
- MAOIs + tyramine-rich foods (aged cheese, fermented foods) — hypertensive crisis
- ACE inhibitors + high-potassium foods — hyperkalemia
- Levothyroxine + goitrogenic foods — reduced hormone absorption

---

## CS-006 — HIGH | No Disclaimer on Any API Response or PDF Output
**Files:** `backend/app/routers/diet.py`, `backend/app/services/pdf_service.py`

No diet plan API response or generated PDF includes disclaimer text that recommendations are AI-generated and not a substitute for individual medical advice. Regulatory and liability risk in a clinical platform.

---

## CS-007 — HIGH | No Safeguard for Vulnerable Populations
**Files:** `backend/app/models/patient.py`, `backend/app/services/diet/generator.py`

No logic exists to identify or apply special constraints for:
- **Pregnant women**: The `Patient` model has no pregnancy field — impossible to detect
- **Lactating women**: No constraints or herb avoidance
- **Pediatric patients**: No age-appropriate portion constraints beyond age-phase dosha
- **Immunocompromised patients**: No raw food warnings

---

## CS-008 — MEDIUM | Prakriti Stub Classifier Silently Used
**File:** `backend/app/ml/prakriti_model.py:73-96`

When `backend/models/prakriti_xgb.pkl` is absent, `PrakritiModel` silently falls back to `StubPrakritiClassifier` that assigns prakriti primarily by age (age ≥55 → Vata, age ≤25 → Kapha, else → Pitta). API response returns `"mode": "heuristic"` but this is not surfaced as a visible warning in the frontend.

---

## CS-009 — MEDIUM | Contradictory Dosha-Food Data Across Sources
**Files:** `backend/app/services/diet/scorer.py:67-74`, `backend/data/dosha_food_rules.csv`, KG data

Black pepper appears as Vata-aggravating in KG data and Vata-pacifying in ML training data. Ghee has BOTH Aggravates AND Pacifies entries for all three doshas in `dosha_food_rules.csv`. Contradictions are summed into composite scores — the net clinical signal for such foods is unreliable.

---

## CS-010 — MEDIUM | No Source Citations for Hardcoded Medical Thresholds
**File:** `backend/app/services/diet/clinical_constraints.py`

HbA1c thresholds (7.0, 7.5, 9.0), carbohydrate caps (130g, 180g, 220g), sodium caps (1500mg, 2000mg), protein caps for CKD (40–80g by stage) have no inline citation to evidence base (ADA guidelines, KDIGO guidelines, etc.). Cannot be verified, audited, or updated systematically.

---

## CS-011 — MEDIUM | IBS, Gastritis, Anemia, Osteoporosis Handlers Are Advisory-Only
**File:** `backend/app/services/diet/clinical_constraints.py:889-1062`

These four condition handlers produce warning messages only — no food exclusions, no nutrient caps. The gastritis handler explicitly notes: *"No food-level flags for spice currently"*. Incomplete clinical coverage even when the engine is eventually wired in.

---

## CS-012 — MEDIUM | XGBoost Model (48% Weight) Has R²≈0.004
**Files:** `backend/app/services/diet/scorer.py:57`, `backend/app/services/diet/xgboost_scorer.py`

The ML model carries 48% of the composite food score but was documented with R²≈0.004 — essentially no predictive power above a mean predictor. At 48% weight, a near-random model is the dominant signal in food selection.

---

## CS-013 — LOW | Viruddha Pairs Use Simplified Token Matching
**File:** `backend/app/services/diet/rules.py:106-118`

`ViruddhaEngine.INCOMPATIBLE_PAIRS` contains only 11 pairs using generic category tokens (`"sour_fruits"`, `"nightshades"`). A food named `"Tomato"` never matches `"nightshades"`. Classical Viruddha Ahara list has 60+ incompatible categories in Charaka Samhita Ch. 26.

---

## Provenance Assessment

| Component | Source Cited | Primary Source? | Adequate? |
|---|---|---|---|
| `_TASTE_DOSHA_MATRIX` | "Charaka Samhita + Ojas.AI" | No chapter/sutra | NO |
| `dosha_food_rules.csv` (7,480+ rows) | None | Unknown | NO |
| `pathya_apathya_rules.csv` | "BHU research paper" | No DOI/reference | NO |
| `CONDITION_RULES` in `ayurvedic_terms.py` | None | Unknown | NO |
| Clinical numeric thresholds (HbA1c, eGFR, etc.) | None | Guideline unknown | NO |
| Age-phase dosha assignments (`_AGE_DOSHA_PHASE`) | None | Unknown | NO |
| Seasonal dosha mapping (`_SEASON_DOSHA`) | None | Unknown | NO |

**No component has traceable, verifiable source citations.**

---

## Summary

| ID | Severity | Finding |
|---|---|---|
| CS-001 | CRITICAL | ClinicalConstraintEngine never imported or called |
| CS-002 | CRITICAL | 14+ Food model fields missing |
| CS-003 | CRITICAL | Patient model missing dietary_preference, medications, pregnancy fields |
| CS-004 | HIGH | Allergy check: exact string match, no ingredient expansion |
| CS-005 | HIGH | No drug-food interaction checking |
| CS-006 | HIGH | No disclaimer on any API response or PDF |
| CS-007 | HIGH | No safeguard for pregnant/lactating/pediatric/immunocompromised patients |
| CS-008 | MEDIUM | Prakriti stub classifier used silently, not surfaced to clinician |
| CS-009 | MEDIUM | Contradictory dosha-food data (Ghee has Aggravates+Pacifies for all 3 doshas) |
| CS-010 | MEDIUM | No source citations for hardcoded clinical thresholds |
| CS-011 | MEDIUM | IBS/Gastritis/Anemia/Osteoporosis handlers produce warnings only, no exclusions |
| CS-012 | MEDIUM | XGBoost (48% weight) has R²≈0.004 — near-random dominant signal |
| CS-013 | LOW | Viruddha: 11 of 60+ classical incompatible pairs, token-based matching |

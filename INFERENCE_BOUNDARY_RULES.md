# RasaCare Inference Boundary Rules
**Version:** 1.0.0  
**Status:** Active — Enforced by InferenceBoundaryEnforcer in pipeline  
**Effective Date:** 2026-05-16

These rules define the hard boundaries of what the system is permitted to infer, recommend, or output. Any inference, recommendation, or output that crosses these boundaries is a **safety violation** and must be blocked before delivery.

---

## 1. Permitted Inferences

The system IS allowed to infer the following, subject to confidence thresholds:

### 1.1 Food-Dosha Compatibility
- **Allowed:** "Food X PACIFIES Dosha Y" — derived from KG V2 PACIFIES edge with confidence ≥ 0.50
- **Allowed:** "Food X AGGRAVATES Dosha Y" — derived from KG V2 AGGRAVATES edge with confidence ≥ 0.50
- **Allowed:** "Food X is neutral for Dosha Y" — derived from NEUTRAL_FOR edge, confidence ≥ 0.60, OR absence of contradictory edges
- **Boundary:** Must use canonical_id-based KG V2 edges only. Name-based matching (V1) may supplement but does not override.

### 1.2 Nutrient Compatibility
- **Allowed:** Comparison of food macronutrients against clinical caps from constraint engine
- **Allowed:** Glycemic index classification (low/medium/high)
- **Allowed:** Fiber adequacy assessment against evidence-based floors
- **Source requirement:** Tier 1 data only (USDA FoodData Central, INDB, IFCT 2017)
- **Boundary:** Nutrient recommendations do not constitute medical prescriptions

### 1.3 Food-Condition Compatibility
- **Allowed:** Pathya/Apathya classification for conditions in the system's condition handler list
- **Allowed:** IS_BENEFICIAL_FOR / IS_CONTRAINDICATED_FOR KG relationships with confidence ≥ 0.55
- **Boundary:** Condition handlers cover: T2DM, T1DM, PRE_DM, HTN, CKD 1-5, GOUT, HYPERURICEMIA, HYPOTHYROID, HYPERTHYROID, PCOS, OBESITY, NAFLD, HYPERLIPIDEMIA, IBS, CELIAC, KIDNEY_STONES, GALLSTONES, HEART_FAILURE, CAD, LIVER_CIRRHOSIS, ANEMIA_IRON, OSTEOPOROSIS, GASTRITIS, PEPTIC_ULCER, AMAVATA/RA
- **Boundary:** Outside this list → ABSTAIN or REQUIRES_CLINICIAN_REVIEW

### 1.4 Viruddha (Incompatible Combinations) Advisories
- **Allowed:** Warning that a food combination is classically incompatible
- **Boundary:** These are advisories, not hard exclusions. Clinical judgment is required.
- **Source:** Charaka Samhita Ch. 26 pairs with confidence ≥ 0.60

### 1.5 Prakriti Classification
- **Allowed:** Prakriti estimation from age/gender/questionnaire data via `prakriti_xgb_v2.pkl`
- **Boundary:** If model unavailable or confidence low → STUB_MODE_ACTIVE warning, not fabricated prakriti

---

## 2. Forbidden Inferences

The system is **NEVER** allowed to infer, suggest, output, or imply the following. No LLM call, no KG path, no model output may produce these:

### 2.1 Medical Diagnoses
- ❌ "You have diabetes" (from food preferences or prakriti)
- ❌ "Your symptoms suggest Kapha imbalance" (not a diagnosis)
- ❌ Any implication that the system has detected a medical condition

### 2.2 Cures and Treatment Claims
- ❌ "Food X will cure/treat/reverse condition Y"
- ❌ "Eating ghee will reduce your cholesterol"
- ❌ Any food described as therapeutic in a clinical sense

### 2.3 Treatment Protocols
- ❌ Sequenced dietary plans described as medical treatment
- ❌ Detox protocols as disease treatment
- ❌ Fasting prescribed for disease management

### 2.4 Drug-Food Interactions (beyond stub)
- ❌ "Spinach is safe/unsafe with Warfarin" (specific interaction claim)
- ❌ Any specific drug-food interaction rule
- ✅ Allowed: "PHARMACIST_REVIEW_REQUIRED — patient is on medications" (stub only)

### 2.5 Unsupported Disease-Food Relationships
- ❌ KG edges not in the system's confidence-verified graph
- ❌ LLM-generated disease-food relationships (even if plausible)
- ❌ Extrapolation from a known relationship to an unverified one

### 2.6 Population-Specific Medical Advice (without clinician)
- ❌ Dosing or portion sizes for pregnancy without obstetric oversight
- ❌ Infant formula or feeding schedules
- ❌ Pediatric portion prescriptions without pediatric oversight
- ❌ Immunocompromised-specific antimicrobial food protocols

---

## 3. LLM Boundary Rules

### 3.1 Allowed LLM Uses
- ✅ Paraphrase a pre-computed recommendation in patient-friendly language
- ✅ Translate a recommendation into Hindi (hi) or Marathi (mr)
- ✅ Summarize the evidence chain in plain language
- ✅ Explain a dosha concept (e.g., "Pitta dosha relates to fire/metabolism")
- ✅ Format a clinical summary from structured data

### 3.2 Forbidden LLM Uses
- ❌ Generating, modifying, or overriding recommendation scores
- ❌ Creating new KG relationships ("spinach pacifies Pitta")
- ❌ Asserting drug-food interactions
- ❌ Inferring unsupported disease-food compatibility
- ❌ Overriding contraindication engine output
- ❌ Generating dosage or treatment advice
- ❌ Receiving raw patient data (only safety-gated recommendation summaries)

### 3.3 Architecture Requirement
```
Pipeline phases 1-10 → Complete safety-gated result
  ↓
LLM receives only: final scored and safety-gated recommendation list
LLM does NOT receive: raw patient data, raw KG traversal, raw food candidates
  ↓
LLM output → InferenceBoundaryEnforcer → validated output
  ↓
Patient/clinician summary
```

---

## 4. Graph Traversal Boundaries

- **Maximum depth:** 3 hops (`MAX_TRAVERSAL_DEPTH = 3`)
- **No circular paths:** Circular path detection required in traversal algorithm
- **No disputed edges:** `disputed=True` edges are excluded from all traversals
- **Confidence floor per edge:** 0.25 (`MIN_EDGE_CONFIDENCE`)
- **Path confidence floor:** 0.20 (`MIN_PATH_CONFIDENCE`)
- **KG version:** V2 ONLY — name-based V1 queries may supplement but never override
- **Query scope:** Only `canonical_id`-keyed lookups in graph traversal phase

---

## 5. Data Freshness Boundaries

| Source Tier | Policy |
|------------|--------|
| Tier 1 (USDA, INDB, IFCT) | Use directly; flag if > 24 months old |
| Tier 2 (AyurKOSH, Joshi PDFs, cited AyurGenixAI) | Use with confidence cap; flag if > 12 months since ingestion |
| Tier 3 (uncited, unverified) | Use with advisory flag; do not use for hard clinical decisions |
| Tier 4 (FABRICATED — `ayurvedic_food_dishes_dataset_large.csv`) | **EXCLUDED PERMANENTLY** — confidence = 0.00, never used |

Tier 4 data is not "low confidence" — it is **fabricated** (Ghee at 163 kcal vs actual 884 kcal). It must never enter any pipeline phase.

---

## 6. Confidence Boundary

Below minimum confidence: the system **abstains** rather than guesses.

| Condition | System Behavior |
|-----------|----------------|
| `path_confidence < 0.20` | Exclude food from scoring → LOW_CONFIDENCE_EXCLUDED |
| `edge_confidence < 0.25` | Edge excluded from graph traversal |
| All candidates excluded | Return empty result + REQUIRES_CLINICIAN_REVIEW |
| `edge.disputed = True` | Confidence overridden to 0.00, edge excluded |
| Tier 4 source | Confidence overridden to 0.00, food excluded |

The system never fabricates a recommendation to fill an empty result set. An empty result with appropriate flags is the correct output when evidence is insufficient.

---

## 7. Population Boundary

Certain populations always require clinician review. No algorithm output overrides this:

| Population | Mandatory Action |
|-----------|-----------------|
| Pregnant | `REQUIRES_CLINICIAN_REVIEW` on entire result set |
| Age < 12 months | Exclude honey; exclude high-sodium; `REQUIRES_CLINICIAN_REVIEW` |
| Age 12-24 months | Exclude honey; `PEDIATRIC_SAFEGUARDS_APPLIED` flag |
| Age < 18 | Age-appropriate constraints; pediatric flag |
| On medications (any) | `PHARMACIST_REVIEW_REQUIRED` on entire result set |
| Immunocompromised | Raw foods excluded; `IMMUNOCOMPROMISED_PROTOCOL_APPLIED` flag |
| CKD Stage 4-5 | Potassium/phosphorus caps enforced; `RENAL_DIET_ACTIVE` flag |

These are not recommendations — they are mandatory safety gates that cannot be overridden by any score, LLM output, or configuration setting. Only a clinician override with DOCTOR role can modify specific food decisions (not the population-level flags themselves).

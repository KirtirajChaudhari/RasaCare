# KG REASONING RULES — RasaCare V2
**Version:** 1.0.0  
**Date:** 2026-05-16  
**Status:** Implementation Grade  
**Enforced by:** `backend/kg/v2/EDGE_CONFIDENCE_ENGINE.py`, `backend/etl/CLINICAL_SAFETY_FILTER.py`

---

## 1. Governance Preamble

The RasaCare knowledge graph supports dietary recommendations for Ayurvedic health management. It is NOT a diagnostic system, a treatment system, or a substitute for clinical judgment.

Every inference rule in this document exists to ensure that:
- Recommendations are backed by traceable classical or peer-reviewed evidence
- Clinical safety constraints are never overridden by any graph inference
- The system cannot be coerced into making therapeutic claims it cannot support

Any code path that violates these rules is a patient safety issue, not a software bug.

---

## 2. Allowed Inference Paths

### 2.1 Direct Dosha-Effect Inference

**Pattern:** `(Food {canonical_id: X})-[:PACIFIES|:AGGRAVATES]->(Dosha)`  
**Minimum Confidence:** 0.50  
**Action:** Include food in (+) or exclude from (−) the dosha-balancing candidate list  
**Label in output:** "Classical recommendation" (if source_tier ≤ 2) or "Evidence-based" (if source_tier = 3)

---

### 2.2 Rasa-Mediated Inference (2-hop)

**Pattern:** `(Food)-[:HAS_RASA]->(Rasa)-[rasa_effect]->(Dosha)`  
**Rasa→Dosha rule is a fixed table** (not a KG edge — hardcoded in `RULE_RECONCILIATION_ENGINE.py`):

| Rasa | Vata | Pitta | Kapha |
|------|------|-------|-------|
| madhura | pacifies | pacifies | aggravates |
| amla | pacifies | aggravates | aggravates |
| lavana | pacifies | aggravates | aggravates |
| katu | aggravates | aggravates | pacifies |
| tikta | aggravates | pacifies | pacifies |
| kashaya | aggravates | pacifies | pacifies |

**Minimum Confidence for this path:** `HAS_RASA.confidence × 0.9` (one hop decay)  
**Minimum absolute confidence:** 0.40  
**Label in output:** "Rasa-based inference" — always labeled as inferred, not direct  
**Overriding rule:** If a direct PACIFIES/AGGRAVATES edge also exists, the direct edge takes precedence; the rasa inference is discarded

---

### 2.3 Pathya/Apathya Condition Inference

**Pattern:** `(Food)-[:IS_PATHYA_FOR]->(Condition)` where patient has this condition  
**Action:** Boost food score for this patient  
**Minimum Confidence:** 0.65 (higher because this is condition-specific, not just prakriti)  
**Label:** "Therapeutic recommendation per [source_ref]"

---

### 2.4 Apathya Veto

**Pattern:** `(Food)-[:IS_APATHYA_FOR]->(Condition)` where patient has this condition  
**Action:** UNCONDITIONAL VETO — food is removed from all candidate lists regardless of any other score  
**Minimum Confidence to activate:** 0.50 (lower threshold — false positive exclusion preferred)  
**Override:** NONE — this is a hard exclusion. Even a food with confidence 1.0 PACIFIES Pitta will be excluded if it has a IS_APATHYA_FOR edge for the patient's condition.

---

### 2.5 CONTRAINDICATED_FOR Veto

**Pattern:** `(Food)-[:CONTRAINDICATED_FOR]->(ClinicalConstraint|Condition)` matching patient  
**Action:** UNCONDITIONAL VETO — applies before any scoring  
**Note:** This handles biomedical contraindications (drug-food, allergens). IS_APATHYA_FOR handles Ayurvedic contraindications. Both have equal veto weight.

---

### 2.6 Multi-Source Evidence Combination

**Pattern:** Multiple PACIFIES or AGGRAVATES edges for same (food, dosha) pair from different sources  
**Action:** Combine using noisy-OR formula (see `KG_PROVENANCE_PROPAGATION.md` Section 2.3)  
**Prerequisite:** No edge in the set may have `disputed = true`; if any is disputed, fall back to highest single non-disputed confidence

---

## 3. Forbidden Inference Paths

These patterns produce invalid or unsafe inferences and MUST be blocked by `EDGE_CONFIDENCE_ENGINE.py` before any recommendation output:

### 3.1 Clinical Claim Prohibition

| Forbidden Pattern | Why | Safe Alternative |
|-------------------|-----|-----------------|
| Infer "treats disease X" from food properties | Ayurvedic dietary foods don't cure diseases | Use IS_PATHYA_FOR (supportive) |
| Infer "prevents disease X" from food properties | Epidemiological claim requiring clinical trial evidence | No alternative; do not infer |
| Combine PACIFIES + TREATS to imply "heals" | False precision; treatment is medical claim | Display separately: "may support balance of vata" |
| Reverse AGGRAVATES to infer "reduces pitta risk" | Does not follow logically | Silence; do not infer opposite |

### 3.2 Structural Forbidden Patterns

| Forbidden Pattern | Why |
|-------------------|-----|
| Single LLM-extracted edge → clinical recommendation | No corroboration; llm_extracted-only chains require `clinician_verified = true` or secondary source |
| Any `disputed = true` edge in recommendation path | Unresolved contradiction; outcome is unsafe |
| Any edge with `confidence < 0.30` in recommendation | Below evidence threshold; too weak to act on |
| `heuristic` source_type for IS_APATHYA_FOR or CONTRAINDICATED_FOR | Safety exclusions must be evidence-based |
| Multi-hop path confidence < 0.40 for any recommendation | Path is too speculative |
| 4+ hop inference chains | Inference too speculative; cap at 3 hops for clinical use |

### 3.3 Inverse Inference Prohibition

It is EXPLICITLY FORBIDDEN to infer:
- `NOT PACIFIES` from absence of a PACIFIES edge (absence ≠ aggravates)
- `NOT AGGRAVATES` from absence of an AGGRAVATES edge
- Effectiveness for condition A from effectiveness for a related condition B
- Safety for one patient from safety for another patient (personalized inference requires patient context)

---

## 4. Clinical Safety Override Rules

These rules apply BEFORE any graph traversal. They cannot be overridden by confidence scores:

### 4.1 Vulnerable Population Rules

| Population | Rule |
|------------|------|
| Pregnancy | IS_APATHYA_FOR pregnancy edges are absolute; additionally check `CLINICAL_SAFETY_FILTER.VULNERABLE_POPULATION_EXCLUSIONS` |
| Pediatric under 1 year | Honey excluded unconditionally (botulism) |
| Renal failure | High-potassium foods excluded unconditionally |

### 4.2 Drug-Food Interaction Rules

All drug-food interactions in `CLINICAL_SAFETY_FILTER._ABSOLUTE_CONTRAINDICATIONS` are hard exclusions regardless of KG confidence. The KG does not override drug safety databases.

### 4.3 Allergen Rules

Any food matching a patient's declared allergen list is excluded before any KG traversal begins. Allergen matching uses both the `canonical_aliases` array and the `ALLERGEN_FOOD_MAP` in `CLINICAL_SAFETY_FILTER.py`.

---

## 5. Confidence Thresholds for Inference by Type

| Inference Type | Min Confidence | Source Tier Max | Notes |
|---------------|----------------|-----------------|-------|
| Direct PACIFIES | 0.50 | any | Below 0.30 = silent exclusion |
| Direct AGGRAVATES | 0.50 | any | |
| IS_APATHYA_FOR veto activation | 0.50 | 2 | Lower threshold = safety-first |
| CONTRAINDICATED_FOR veto | 0.50 | 2 | Same |
| IS_PATHYA_FOR therapeutic | 0.65 | 2 | Higher standard for therapeutic claim |
| Rasa-mediated (2-hop) | 0.40 | any | Always labeled "inferred" |
| BENEFICIAL_FOR | 0.55 | any | |
| MAY_SUPPORT | 0.20 | any | Advisory only; never sole basis |
| VIRUDDHA_WITH warning | 0.60 | 2 | Warning to clinician/user |
| TREATS (herb) | 0.70 | 2 | Never surfaced directly to patient |

---

## 6. Graph Inference Governance Checklist

Before any recommendation is surfaced to a patient or clinician:

- [ ] All edges in path have `disputed = false`
- [ ] `path_confidence ≥ 0.40` (or 0.50 for direct dosha edges)
- [ ] No IS_APATHYA_FOR or CONTRAINDICATED_FOR veto applies
- [ ] Patient allergens checked against `canonical_aliases` array
- [ ] Drug-food interactions checked against `CLINICAL_SAFETY_FILTER`
- [ ] `ClinicalClearance.is_safe = True` from clinical safety layer
- [ ] If inference_type = "rasa_inference": labeled as "inferred" not "classical"
- [ ] If source_type = "llm_extracted": labeled with LLM extraction caveat
- [ ] ProvenanceTrace is attached to output
- [ ] Disclaimer included per `CLINICAL_GOVERNANCE_SPEC.md`

---

## 7. What the Graph May NOT Assert

The RasaCare KG may never output, imply, or be used to infer:

1. **Diagnosis** — "You have Pitta imbalance" is a clinical assessment, not a graph inference
2. **Treatment prescription** — "Take 500mg of Ashwagandha" requires licensed practitioner
3. **Drug dosage** — herb dosages are never stored in the KG
4. **Cure claims** — no food or herb "cures" any condition per this system
5. **Absolute safety** — absence of CONTRAINDICATED_FOR edge ≠ safe for all patients
6. **Pediatric dosing** — the KG stores no pediatric-specific recommendations
7. **Pregnancy safety beyond exclusions** — IS_APATHYA_FOR covers known exclusions; absence is not safety confirmation

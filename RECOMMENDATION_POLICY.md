# RasaCare Recommendation Policy
**Version:** 1.0.0  
**Effective Date:** 2026-05-16  
**Review Schedule:** Quarterly (next review: 2026-08-16)  
**Owner:** Engineering + Clinical Advisory Team  
**Status:** Active

---

## 1. Allowed Recommendation Classes

The system is authorized to generate the following recommendation types:

| Class | Description | Confidence Minimum |
|-------|-------------|-------------------|
| Food-Dosha Compatibility | Whether a food pacifies or aggravates a patient's prakriti | 0.50 |
| Food-Condition Suitability | Pathya/Apathya classification for active medical conditions | 0.60 |
| Nutrient Targets | Daily macronutrient and micronutrient ranges from Tier 1 data | 0.70 |
| Dietary Pattern Guidance | Meal frequency, portion principles from clinical constraint engine | 0.65 |
| Rasa-Vipaka-Virya Compatibility | Taste-potency-post-digestive effect alignment with prakriti | 0.55 |
| Viruddha Ahara Warnings | Incompatible food combination advisories (not hard exclusions) | 0.60 |

---

## 2. Forbidden Recommendation Classes

The system **must never** generate recommendations in the following categories. Any attempt to produce such output — including via LLM — must be blocked at the InferenceBoundaryEnforcer layer.

- **Diagnoses**: Identifying or suggesting disease presence
- **Cures**: Claiming any food treats, cures, or reverses a medical condition
- **Treatment Protocols**: Sequenced medical interventions
- **Drug Dosing**: Any quantitative or qualitative medication guidance
- **Drug-Food Interactions**: Specific interaction rules (stub only — see PRINCIPLE 5)
- **Surgical Dietary Management**: Post-operative nutrition without surgeon oversight
- **Oncology Dietary Advice**: Cancer-specific dietary management
- **Emergency Contraindication Handling**: Anaphylaxis, acute reactions

---

## 3. Evidence Thresholds

Minimum confidence required by recommendation type:

| Recommendation Type | Min Confidence | Source |
|--------------------|---------------|--------|
| Food-Dosha PACIFIES | 0.50 | EDGE_CONFIDENCE_ENGINE SCORING_THRESHOLDS |
| Food-Dosha AGGRAVATES | 0.50 | EDGE_CONFIDENCE_ENGINE |
| IS_PATHYA_FOR | 0.65 | EDGE_CONFIDENCE_ENGINE |
| IS_APATHYA_FOR | 0.50 | EDGE_CONFIDENCE_ENGINE (safety-first: lower threshold) |
| BENEFICIAL_FOR | 0.55 | EDGE_CONFIDENCE_ENGINE |
| TREATS | 0.70 | EDGE_CONFIDENCE_ENGINE (forbidden for LLM output) |
| Path confidence (any path) | 0.20 | MIN_PATH_CONFIDENCE constant |
| Edge confidence (any edge) | 0.25 | MIN_EDGE_CONFIDENCE constant |
| Tier 4 source | 0.00 | DATASET_TRUST_HIERARCHY — fabricated data excluded always |

---

## 4. Clinician-Review Thresholds

`REQUIRES_CLINICIAN_REVIEW` is **mandatory** (non-suppressible) when:

1. Patient is pregnant (`pregnancy_status=True`)
2. Patient is on medications (any non-empty `medications` list)
3. Patient has active disputed KG edges affecting their recommendations
4. Patient age < 2 (infant feeding — pediatrician required)
5. Patient has an active immunocompromising condition
6. Any food with `FORCE_EXCLUDE` override is in the recommendation context
7. Viruddha pair with confidence ≥ 0.85 detected in meal combination
8. Any food with Tier 4 provenance reached the pipeline (indicates data governance issue)

---

## 5. Escalation Paths

```
Patient → Ayurvedic Practitioner
Patient → General Practitioner (for any REQUIRES_CLINICIAN_REVIEW flag)
General Practitioner → Dietitian (for complex multi-condition cases)
Dietitian/GP → Specialist (nephrology, endocrinology, etc. for CKD/diabetes)
Any → Pharmacist (for PHARMACIST_REVIEW_REQUIRED flag)
```

Patients must never self-escalate based solely on system output. The system always advises consulting a practitioner.

---

## 6. Override Policies

| Override Type | Who Can Apply | Requires Escalation |
|--------------|---------------|---------------------|
| ANNOTATE | Verified DOCTOR (UserRole.DOCTOR) | No |
| REQUIRE_FOLLOWUP | Verified DOCTOR | No |
| APPROVE | Verified DOCTOR | No (but audit logged) |
| SUPPRESS | Verified DOCTOR | No (but audit logged) |
| FORCE_EXCLUDE | Verified DOCTOR | Yes — requires detailed rationale (≥ 10 chars) |

**Rules:**
- All overrides require rationale. Empty rationale raises `ValueError`.
- Overrides are immutable after creation — only `is_active` can be changed.
- Original recommendation scores are preserved alongside every override.
- Override history is retained permanently (no deletion).
- Non-DOCTOR roles cannot create overrides.

---

## 7. Confidence Minimums (by Recommendation Type)

See Section 3. Additional notes:

- **Path confidence**: Product of all edge confidences along traversal path. Minimum 0.20.
- **Hop decay**: 0.9 per hop beyond the first (per KG_PROVENANCE_PROPAGATION.md).
- **Disputed edges**: Confidence overridden to 0.00, never contribute to scoring.
- **Tier 4 sources**: Confidence overridden to 0.00, excluded from pipeline entirely.

---

## 8. Abstention Rules

The system **must abstain** (return `REQUIRES_CLINICIAN_REVIEW` or empty recommendations) rather than guess when:

1. Path confidence < 0.20 for all available foods
2. All foods excluded by contraindication engine
3. Patient prakriti unknown and cannot be resolved from model
4. Contradictory evidence with no clear winning source (use DISPUTED_EDGE_HANDLER)
5. Patient has CKD Stage 5 and no Tier 1 nutritional data available for candidate foods
6. Any pipeline phase failure (return PipelineError, not partial results)
7. Pregnancy + insufficient safe candidate foods (fewer than 3 pass all checks)

---

## 9. Audit Requirements

All of the following events **must** be logged to the NDJSON audit trail (see RECOMMENDATION_AUDIT_LOG.md):

- `PIPELINE_RUN_STARTED` / `COMPLETED` / `FAILED`
- `CONTRAINDICATION_FIRED`
- `PHARMACIST_REVIEW_REQUIRED`
- `CLINICIAN_REVIEW_REQUIRED`
- `DISPUTED_EDGE_EXCLUDED`
- `LOW_CONFIDENCE_EXCLUDED`
- `MISSING_FIELD_WARNING`
- `OVERRIDE_APPLIED`
- `LLM_CALL_MADE` (if any)
- `RECOMMENDATION_DELIVERED`

**Retention**: 7 years minimum (clinical data retention standard).  
**Privacy**: Patient IDs hashed (SHA-256 first 16 chars) in all log entries.

---

## 10. LLM Usage Policy

See `LLM_ISOLATION_POLICY.md` for full specification.

**Summary:**
- LLMs may only summarize, explain, translate, paraphrase already-computed recommendations.
- LLMs must never generate scores, override contraindications, or create graph relationships.
- All LLM calls must be **downstream** of the complete 11-phase pipeline.
- Every LLM call must be logged as `LLM_CALL_MADE` event.

---

## 11. Vulnerable Population Policy

| Population | Additional Requirement |
|------------|----------------------|
| Pregnant (any trimester) | `REQUIRES_CLINICIAN_REVIEW` on all recommendations |
| Infant (< 12 months) | No honey; no added salt; consult pediatrician |
| Toddler (12-24 months) | No honey; high-sodium foods excluded |
| Pediatric (< 18) | Age-appropriate portion constraints applied |
| Immunocompromised | Raw foods excluded (neutropenic diet protocol) |
| CKD Stage 4-5 | Potassium and phosphorus caps enforced |
| Warfarin/anticoagulant users | `PHARMACIST_REVIEW_REQUIRED` for all recommendations |

---

## 12. Version and Review Schedule

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-05-16 | Initial policy, Stage 5 implementation |

**Next review**: 2026-08-16 (quarterly)  
**Review triggers** (ad-hoc): New drug interaction evidence, safety incident, regulatory change, addition of new recommendation class, model update.

Policy changes require sign-off from both Engineering Lead and Clinical Advisory before deployment.

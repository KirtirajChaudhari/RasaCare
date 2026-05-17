# RasaCare Scoring Formula Specification
**Formula Version:** SCORING_FORMULA_V1 (`v1.0.0`)  
**Status:** Active  
**Effective Date:** 2026-05-16  
**Supersedes:** scorer.py v0 (XGBoost 48% weight, R²≈0.004 — retired)

---

## 1. Formula Version

Every `ScoredFood` object stores `scoring_formula_version = "v1.0.0"`.  
Formula changes require a version bump and migration notice.

---

## 2. Score Components

All components normalized to `[0, 1]` before weighting. Weights sum to exactly 1.0.

```
final_score = (
    dosha_alignment_score     * 0.30
  + rasa_vipaka_virya_score   * 0.20
  + condition_compatibility   * 0.25
  + provenance_confidence     * 0.15
  + nutrient_profile_score    * 0.10
)
```

### Component 1: `dosha_alignment_score` — Weight 0.30

**Rationale:** The primary Ayurvedic principle. KG V2 edges with explicit confidence scores are the highest-quality signal available for dosha-food relationships.

**Source:** KG V2 PACIFIES/AGGRAVATES edges via `canonical_id` lookup  
**Input range:** `[-1.0, +1.0]` raw → normalized to `[0, 1]`

| Raw value | Meaning | Normalized |
|-----------|---------|-----------|
| +1.0 × edge_confidence | PACIFIES target dosha | 0.5 + 0.5 × edge_conf |
| 0.0 | No KG edge (neutral — not a penalty) | 0.5 |
| −1.0 | AGGRAVATES target dosha | 0.0 |
| Disputed edge | Excluded; neutral assigned | 0.5 |

**Missing KG edge behavior:** Score = 0.5 (neutral). Absence of evidence ≠ evidence of harm.

---

### Component 2: `rasa_vipaka_virya_score` — Weight 0.20

**Rationale:** Secondary Ayurvedic properties (taste, potency, post-digestive effect) are well-evidenced in classical texts and stable across sources.

**Source:** `food.rasa`, `food.virya`, `food.vipaka` from canonical ontology  
**Sub-weights:**
- Rasa (taste): 60% of component
- Virya (potency): 25% of component
- Vipaka (post-digestive): 15% of component

**Classical source:** Charaka Samhita Sutrasthana Ch. 1; Ashtanga Hridayam Sutrasthana.

---

### Component 3: `condition_compatibility` — Weight 0.25

**Rationale:** Condition-food compatibility is clinically relevant and safety-adjacent. Higher weight than rasa because conditions can change safety classification.

**Source:** `food.pathya_for`/`food.apathya_for` + KG IS_PATHYA_FOR/IS_APATHYA_FOR edges  

| Outcome | Score |
|---------|-------|
| Apathya (unwholesome) for patient condition | 0.10 |
| No condition data | 0.50 (neutral) |
| Pathya (wholesome) for patient condition | 0.85 |
| KG BENEFICIAL_FOR with confidence c | `0.5 + 0.4 × c` |
| KG CONTRAINDICATED_FOR with confidence c | `0.5 − 0.4 × c` |

---

### Component 4: `provenance_confidence` — Weight 0.15

**Rationale:** Meta-signal that naturally rewards well-evidenced foods and penalizes fabricated or uncited data. Does not introduce substantive clinical logic — amplifies quality of other signals.

**Source:** EDGE_CONFIDENCE_ENGINE path confidence  
**Formula:** `path_confidence = ∏(edge_confidence_i) × HOP_DECAY^(hops−1)`

Where `HOP_DECAY = 0.9`, `MAX_HOP_COUNT = 3`.

**Fallback (no KG):**

| Tier | Default Confidence |
|------|-------------------|
| Tier 1 (USDA, INDB, IFCT 2017) | 0.85 |
| Tier 2 (AyurKOSH, Joshi PDFs, cited AyurGenixAI) | 0.65 |
| Tier 3 (uncited AyurGenixAI, unverified) | 0.40 |
| Tier 4 (FABRICATED) | **0.00** |

---

### Component 5: `nutrient_profile_score` — Weight 0.10

**Rationale:** Grounding signal from objective nutritional data. Tier 1 data only. Lower weight because Ayurvedic properties are the primary signal, but nutritional context matters.

**Source:** Tier 1 only — USDA FoodData Central, INDB (kJ→kcal corrected), IFCT 2017  
**Inputs:** `protein`, `glycemic_index`, `fiber` from food model  

| Factor | Logic |
|--------|-------|
| Protein | Lower cap → penalty; above floor → bonus |
| Glycemic index | < 55 → 0.9; 55-70 → 0.6; > 70 → 0.3 |
| Fiber | ≥ 5g → 0.85; 2-5g → 0.65; < 2g → 0.45 |

---

## 3. XGBoost Inclusion Criteria

XGBoost is an **optional signal**, not a primary driver.

**Inclusion conditions (ALL must be true):**
1. Model file exists at configured path
2. `sklearn` is importable
3. Model R² > 0.10 (checked at runtime from model metadata)

**If included:** Replaces up to 10% of the `nutrient_profile_score` weight  
**If excluded:** Full `nutrient_profile_score` weight (0.10) applies  
**Current status:** Excluded — `xgboost_diet_model_realdata_20260326.pkl` has R²≈0.004

**Why excluded by default:** XGBoost at R²≈0.004 is a near-random signal. Giving it 48% weight (as in the old scorer.py) made it the dominant — and most unreliable — factor. SCORING_FORMULA_V1 caps it at 10% and requires R² > 0.10.

---

## 4. Confidence Math

### Path Product Formula

```
path_confidence = edge_confidence_1 × edge_confidence_2 × ... × edge_confidence_n
                × HOP_DECAY^(n−1)
```

Where:
- `HOP_DECAY = 0.9` per KG_PROVENANCE_PROPAGATION.md
- `n` = number of hops in path
- Maximum `n` = 3 (`MAX_TRAVERSAL_DEPTH`)

### Example: 2-hop path

```
edge_1 confidence = 0.80
edge_2 confidence = 0.70
path_confidence = 0.80 × 0.70 × 0.9^(2-1) = 0.504
```

### Source-type caps (from EDGE_CONFIDENCE_ENGINE)

| Source type | Confidence cap |
|------------|---------------|
| classical_text | 0.95 |
| peer_reviewed | 0.90 |
| expert_clinical | 0.80 |
| curated_dataset | 0.70 |
| llm_extracted | 0.65 |
| heuristic | 0.40 |
| user_input | 0.30 |
| unknown | 0.20 |

---

## 5. Contraindication Penalty

**There is no negative score injection from contraindications.**

Foods excluded by ContraindicationEngine or ClinicalConstraintEngine **never reach the scorer**. They are excluded in phases 3-5 of the pipeline. Therefore:

- Approved foods: No contraindication penalty applied. Score reflects positive attributes only.
- Excluded foods: Score = N/A (excluded before scoring).
- Disputed foods: Score = N/A (excluded in phase 4).

This design prevents score pollution from unsafe foods appearing as "low score" rather than "excluded."

---

## 6. Evidence-Tier Weighting Table

Applied to `provenance_confidence` component (Component 4):

| Trust Tier | Source Examples | Confidence Multiplier |
|-----------|----------------|----------------------|
| Tier 1 | USDA FoodData Central, INDB (kJ→kcal), IFCT 2017, Prakriti200 | 1.0 |
| Tier 2 | AyurKOSH, Dr. Joshi PDFs (cited), Caraka scrape, AyurGenixAI (cited rows) | 0.76 |
| Tier 3 | Uncited AyurGenixAI, unverified web scrapes | 0.47 |
| Tier 4 | FABRICATED — `ayurvedic_food_dishes_dataset_large.csv` | **0.00** |

Tier 4 multiplier = 0.00 is absolute. No override is possible. If a food's only source is Tier 4, it is excluded from the pipeline regardless of other properties.

---

## 7. Override Priority

When a clinician override is applied:

| Override Type | Score Effect | Original Score |
|--------------|-------------|----------------|
| APPROVE | Score set to 1.0 | Preserved in `original_score_preserved` |
| SUPPRESS | Score set to 0.0 | Preserved in `original_score_preserved` |
| FORCE_EXCLUDE | Score set to 0.0 | Preserved in `original_score_preserved` |
| ANNOTATE | Score unchanged | No modification |
| REQUIRE_FOLLOWUP | Score unchanged | No modification |

Original scores are **always** preserved. Override is additive context, never destructive erasure of evidence.

---

## 8. Normalization Method

All five score components are independently normalized to `[0, 1]`:

```python
normalized = max(0.0, min(1.0, (raw - lo) / (hi - lo)))
```

Where `lo` and `hi` are the component's raw range.

Final score is a weighted sum of normalized components and is itself in `[0, 1]`.

---

## 9. Tie-Breaking Rule

When two foods have equal `final_score` (within floating-point precision):

**Tie-breaker:** Higher `provenance_confidence` wins.

**Rationale:** Prefer better-evidenced recommendations when scores are otherwise equivalent.

```python
scored.sort(
    key=lambda sf: (sf.final_score, sf.score_components.provenance_confidence),
    reverse=True,
)
```

---

## 10. Score Versioning

Every `ScoredFood` object includes:

```python
scoring_formula_version: str = "v1.0.0"
scored_at: str = "<UTC ISO timestamp>"
```

`RecommendationResult` also stores `scoring_formula_version` at the pipeline level.

When the formula changes, the version must be bumped and all stored recommendations must record which formula version they used. This enables retrospective audit of recommendations scored under different formula versions.

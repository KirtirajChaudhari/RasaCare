# Diet Generator ML Model Evaluation Guide

## Overview

This evaluation framework calculates the **overall accuracy** of the RasaCare diet generator model across multiple dimensions:

✅ **Success Rate** - Percentage of successful plan generations
✅ **Confidence Scores** - Model's confidence in generated plans
✅ **Component Accuracy** - Individual scoring component performance
✅ **Food Selection** - Correctness of food recommendations
✅ **Meal Structure** - Structural compliance and balance
✅ **Plan Quality** - Nutritional and ayurvedic rule adherence

---

## Accuracy Components

### 1. **Success Rate** (20% weight)
- % of patient profiles where diet plan generation succeeds
- Target: 100%

### 2. **Confidence Score** (25% weight)
- Average confidence score from model (0-1 scale)
- "High" (≥0.75), "Moderate" (0.40-0.75), "Low" (<0.40)
- Target: >0.75 average

### 3. **Plan Quality** (30% weight)
- Based on average composite scores of selected foods
- Incorporates all 6 scoring components:
  - Dosha rule match
  - Taste-dosha compatibility
  - Knowledge Graph alignment
  - Nutrient alignment
  - Viruddha intrinsic risk
  - Pathya-apathya classification
- Target: >0.70 (normalized to 0-1)

### 4. **Food Selection Accuracy** (15% weight)
- % of foods classified as "Pathya" (wholesome)
- Ensures recommendations align with constitutional benefits
- Target: >80%

### 5. **Meal Structure Compliance** (10% weight)
- % of meals with PRIMARY group (grain component)
- Ensures structural balance across meals
- Target: 100%

---

## Quick Start

### Prerequisites
```bash
# Ensure backend is set up
cd backend
pip install -r requirements.txt

# Ensure database is initialized
alembic upgrade head
```

### Run Evaluation

```bash
# From project root
cd backend
python evaluate_diet_model.py
```

### Output
1. **Console Report** - Summary metrics and scores printed to console
2. **JSON Results** - Detailed results saved to:
   ```
   backend/diet_model_evaluation_YYYYMMDD_HHMMSS.json
   ```

---

## Metrics Explained

### Confidence Analysis
```
Average Confidence Score: 0.762     ← Model's average certainty (0-1)
Distribution:
  - High: 58.3%   ← Plans the model is very confident about
  - Moderate: 33.3%
  - Low: 8.3%     ← Plans needing review
```

### Component Scores
```
DOSHA_RULE              Mean: 0.545   ← How well foods match patient's dosha
TASTE_DOSHA             Mean: 0.423   ← Rasa compatibility
KG                      Mean: 0.612   ← Knowledge Graph alignment
NUTRIENT                Mean: 0.438   ← Nutritional targets
VIRUDDHA                Mean: -0.087  ← Incompatible food combinations (negative is bad)
PATHYA_APATHYA          Mean: 0.521   ← Constitutional suitability
```

### Overall Accuracy Score
```
Final Score: 74.5%

Breakdown:
  Success Rate         78.0%  × 0.20 = 15.6%
  Confidence           76.2%  × 0.25 = 19.0%
  Plan Quality         72.1%  × 0.30 = 21.6%
  Food Selection       82.3%  × 0.15 = 12.3%
  Meal Structure       95.0%  × 0.10 =  9.5%
                                      ─────────
                               TOTAL: 78.0%
```

---

## Test Patient Profiles

The evaluation tests 12 diverse patient profiles:

**By Prakriti:**
- Vata (3 patients: young, middle-aged, senior)
- Pitta (3 patients: young, middle-aged, senior)
- Kapha (3 patients: young, middle-aged, senior)
- Mixed: Vata-Pitta, Pitta-Kapha, Vata-Kapha

**Considerations:**
- Age variation (diet needs differ by life stage)
- Health conditions (some with conditions like anxiety, acid reflux)
- Allergies (tests constraint handling)

---

## Key Metrics to Monitor

| Metric | Excellent | Good | Fair | Poor |
|--------|-----------|------|------|------|
| Overall Accuracy | >85% | 75-85% | 65-75% | <65% |
| Success Rate | 100% | 98-100% | 95-98% | <95% |
| Avg Confidence | > 0.80 | 0.70-0.80 | 0.50-0.70 | < 0.50 |
| Pathya Ratio | >85% | 75-85% | 60-75% | <60% |
| Meal Structure (Primary) | 100% | 95-100% | 85-95% | <85% |

---

## Understanding Component Scores

Each food item is scored on 6 weighted components:

1. **Dosha Rule (25%)** - Rule-based dosha compatibility
   - Range: -1 (aggravates) to +1 (pacifies)
   - Higher is better

2. **Taste-Dosha (12%)** - Rasa (taste) based compatibility
   - Range: -1 to +1
   - Incorporates age and seasonal factors

3. **KG Component (22%)** - Knowledge Graph alignment
   - Range: -1 to +1
   - Based on Ayurvedic literature

4. **Nutrient Alignment (18%)** - Macronutrient targets
   - Range: -1 to +1
   - Compared against prakriti-specific targets

5. **Viruddha (10%)** - Incompatibility risk
   - Range: -1 (highly incompatible) to 0 (compatible)
   - Lower (closer to 0) is better

6. **Pathya-Apathya (13%)** - Constitutional suitability
   - Range: -1 (not suitable) to +1 (very suitable)
   - Classified as Pathya/Neutral/Apathya

---

## Interpreting Results

### Confidence Level Distribution
```
High (≥0.75):     Plans the model is most confident in
Moderate (0.40-0.75): Acceptable plans that could use refinement
Low (<0.40):      Plans requiring doctor review/adjustment
```

**Target Distribution:**
- High: > 60%
- Moderate: 20-40%
- Low: < 10%

### Food Selection Metrics
- **Positive Score Ratio**: % of foods with positive composite scores
- **Pathya Ratio**: % of foods marked as "wholesome" for constitution
- **Rasa Match Ratio**: % of foods with known rasa properties

### Warnings & Violations
- Tracks structural warnings (calorie shortfall, imbalance, etc.)
- Tracks Viruddha violations (incompatible food combinations)
- Lower is better (fewer warnings = higher quality)

---

## A/B Testing

To compare model versions:
1. Run evaluation on current version
2. Note the JSON output filename
3. Make model changes
4. Run evaluation again
5. Compare JSON files:
   ```bash
   diff -u diet_model_evaluation_v1.json diet_model_evaluation_v2.json
   ```

---

## Troubleshooting

### No Patient Data Generated
```
Error: "No candidates even in FALLBACK filter"
```
**Fix:** Ensure food database is populated with foods having rasa/virya data

### Low Confidence Scores
**Possible Causes:**
- Insufficient food metadata (rasa, virya)
- Weight configuration imbalance
- Limited food database

**Fix:**
- Check `backend/data/ayurvedic_properties.csv`
- Verify weight sum = 1.0 in config
- Add more foods to database

### High Warning Count
**Indicates:**
- Viruddha violations detected
- Nutritional targets not met
- Insufficient candidates

**Review:**
- Check `structured_warnings` in JSON output
- Consider filter relaxation

---

## Next Steps

1. **Baseline**: Run evaluation, save results
2. **Iterate**: Adjust weights, add foods, refine rules
3. **Monitor**: Track metrics across versions
4. **Optimize**: Target weak components
5. **Validate**: Compare against expert recommendations

---

## Questions?

For detailed implementation: See `backend/evaluate_diet_model.py`

Key files:
- `backend/app/services/diet/scorer.py` - Scoring logic
- `backend/app/services/diet/generator.py` - Plan generation
- `backend/app/services/diet/optimizer.py` - Meal building
- `backend/app/services/diet/rules.py` - Ayurvedic rules

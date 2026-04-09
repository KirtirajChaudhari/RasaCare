# Diet Generator ML Model Evaluation - Analysis & Fixes

## Issue Identified 🔍

The initial evaluation results showed **0.3% overall accuracy**, which was critically wrong despite:
- ✅ 100% success rate (all plans generated)
- ✅ All plans marked as successful
- ✅ Models working correctly

### Root Cause
The evaluation script was not correctly extracting data from the plan response dictionary.

**Problems Found:**

1. **Plan Structure Mismatch**
   - Script looked for `plan.get("confidence")` → Should be `plan.get("diet_confidence")`
   - Script looked for `plan.get("breakfast")` → Should be `plan.get("meals").get("breakfast")`
   - Script looked for meal `"items"` → Should be `"item_scores"` for detailed scoring

2. **Missing Plan Metrics**
   - The presenter response didn't include detailed plan score metrics (composite_avg, kg_avg, etc.)
   - Only `diet_confidence` and `confidence_level` were included
   - All plan metrics showed as 0.000

3. **Empty Item Scores**
   - Meal items weren't being extracted → All counts showed 0
   - Component analysis showed empty objects
   - Food selection accuracy all 0%

---

## Fixes Applied ✅

### 1. **Updated Presenter Output** (`presenter.py`)
Added full `plan_score` details to the response:
```python
"plan_score": {
    "confidence": plan_score.confidence,
    "level": plan_score.level,
    "composite_avg": round(plan_score.composite_avg, 4),
    "kg_avg": round(plan_score.kg_avg, 4),
    "viruddha_safety": round(plan_score.viruddha_safety, 4),
    "cal_adequacy": round(plan_score.cal_adequacy, 4),
    "balance_score": round(plan_score.balance_score, 4),
}
```

### 2. **Fixed Data Extraction** (`evaluate_diet_model.py`)
- Updated to use correct dict keys (`diet_confidence`, `meals`, `item_scores`)
- Extract `item_scores` for component analysis
- Use `group_composition` directly from meal data
- Properly collect all items from all meals

### 3. **Improved Robustness**
- Better handling of missing/zero values
- Fallback calculations using available data
- Component selection logic (either from plan_score or calculated from items)

---

## Expected Results After Fixes

### Confidence Analysis
- Should show actual confidence scores (0-1 range)
- Distribution across High/Moderate/Low tiers
- Non-zero standard deviation

### Component Scores
- **Dosha Rule**: Should show average impact of dosha-based food selection
- **Taste-Dosha**: Should reflect rasa compatibility
- **KG Component**: Should show knowledge graph contributions
- **Nutrient Alignment**: Should show macro alignment
- **Viruddha Risk**: Should show incompatibility penalties
- **Pathya-Apathya**: Should show constitutional suitability

### Plan-Level Metrics
- **composite_avg**: Average of all selected foods' composite scores
- **kg_avg**: Average KG component
- **viruddha_safety**: Inverse of safety risk
- **cal_adequacy**: Ratio to calorie targets
- **balance_score**: Structural balance (0-1)

### Food Selection Accuracy
- % with positive scores (should be >50%)
- % classified as Pathya/wholesome (should be >70%)
- % with proper rasa match (should be >80%)

### Meal Structure
- % of meals with PRIMARY group (target: 100%)
- Item distribution across meal types
- Total items per meal

### Overall Accuracy
```
Target Ranges:
  Excellent:  > 85%
  Good:       75-85%
  Fair:       65-75%
  Poor:       < 65%
```

---

## Testing the Fix

### Run Evaluation
```bash
cd backend
python evaluate_diet_model.py
```

### Check Output
1. **Console Report** - Verify metrics are no longer 0
2. **JSON Results** - Located at `backend/diet_model_evaluation_[timestamp].json`
3. **Component Scores** - Should show actual values (±0.x range)
4. **Overall Accuracy** - Should be > 50% (typically 60-80%)

### Verify Data
Check `diet_model_evaluation_[timestamp].json`:
- `confidence` != 0.0
- `plan_metrics` has non-zero values
- `meal_analysis` shows item counts > 0
- `component_scores` is populated

---

## Files Modified

1. **`backend/app/services/diet/presenter.py`**
   - Added `plan_score` dict to response
   - Includes all 5 metric components

2. **`backend/evaluate_diet_model.py`**
   - Fixed key extraction (diet_confidence, meals, item_scores)
   - Updated data structure parsing
   - Improved robustness

---

## Next Steps

1. ✅ Run updated evaluation: `python run_model_evaluation.py`
2. 📊 Compare new results with previous (expected: huge improvement)
3. 🔍 Analyze by-component performance
4. 🎯 Identify weak areas for optimization
5. 📈 Track metrics over time as you improve

---

## Metrics to Track

After running the fixed evaluation, monitor:

| Metric | Current | Target | Status |
|--------|---------|--------|--------|
| Success Rate | 100.0% | 100% | ✅ |
| Avg Confidence | 0.000 → ? | >0.75 | 📊 |
| Composite Avg  | 0.000 → ? | >0.70 | 📊 |
| Pathya Ratio   | 0.0% → ? | >80% | 📊 |
| Primary Meals  | 0.0% → ? | 100% | 📊 |
| **Overall Accuracy** | 0.3% → ? | >70% | 📊 |

🔄 Re-run now to see real metrics!

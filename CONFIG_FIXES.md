# Configuration Fixes - COMPLETE ✅

## Issues Fixed

### 1️⃣ Duplicate Interfaces (lib/api.ts)
- **Removed:** 50 lines of duplicate code (lines 198-247)
- **Duplicates found:**
  - `AuditLogEntry` (appeared 2x)
  - `AdherencePayload` (appeared 2x)
  - `AdherenceLogEntry` (appeared 2x)
  - `DailyPlanMeal` (appeared 2x)
  - `DailyPlanResponse` (appeared 2x)
  - `DoctorPrescriptionItem` (appeared 2x)
- **Result:** File reduced from 654 → 602 lines

### 2️⃣ Incomplete Diet Weights (config.py)
**Before:** Only 4 weights defined
- DIET_WEIGHT_DOSHA_RULE: 0.35 ❌ (old value)
- DIET_WEIGHT_KG: 0.30 ❌ (old value)
- DIET_WEIGHT_NUTRIENT: 0.25 ❌ (old value)
- DIET_WEIGHT_VIRUDDHA: 0.10 ✅

**After:** All 6 weights aligned with scorer.py
- DIET_WEIGHT_DOSHA_RULE: 0.25 ✅
- DIET_WEIGHT_TASTE_DOSHA: 0.12 ✅ (NEW)
- DIET_WEIGHT_KG: 0.22 ✅ (updated)
- DIET_WEIGHT_NUTRIENT: 0.18 ✅ (updated)
- DIET_WEIGHT_VIRUDDHA: 0.10 ✅
- DIET_WEIGHT_PATHYA_APATHYA: 0.13 ✅ (NEW)

**Validation:** All weights sum to 1.0 ✓

## Files Updated
- `lib/api.ts` - Removed 50 lines of duplicate interfaces
- `backend/app/core/config.py` - Added 2 missing weights + updated 2 existing
- `backend/.env.example` - Documented all 6 weights with descriptions

## What These Weights Do
Each weight controls how much different metrics influence food selection:

| Weight | Purpose | Default |
|--------|---------|---------|
| `DIET_WEIGHT_DOSHA_RULE` | Dosha compatibility rules | 0.25 |
| `DIET_WEIGHT_TASTE_DOSHA` | Taste (rasa) based dosha compatibility | 0.12 |
| `DIET_WEIGHT_KG` | Knowledge Graph scoring | 0.22 |
| `DIET_WEIGHT_NUTRIENT` | Macronutrient alignment | 0.18 |
| `DIET_WEIGHT_VIRUDDHA` | Food incompatibility risk | 0.10 |
| `DIET_WEIGHT_PATHYA_APATHYA` | Beneficial vs harmful foods | 0.13 |

## Usage
To customize weights, update `.env`:
```bash
export DIET_WEIGHT_TASTE_DOSHA=0.15  # Increase taste importance
export DIET_WEIGHT_PATHYA_APATHYA=0.10  # Decrease pathya importance
```
(Note: Make sure all 6 weights still sum to 1.0)

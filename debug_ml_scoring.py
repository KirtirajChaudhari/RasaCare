#!/usr/bin/env python
"""Debug script to understand ML scoring issue."""
import logging
import sys
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None

logging.basicConfig(level=logging.DEBUG)

# Add to path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from backend.app.services.diet.xgboost_scorer import XGBoostFoodScorer
from pathlib import Path as PathlibPath
import glob

# Check if model exists
model_dir = PathlibPath(__file__).resolve().parent / "backend" / "models"
real_models = sorted(glob.glob(str(model_dir / "xgboost_diet_model_realdata_*.pkl")))
print(f"[DEBUG] Model dir: {model_dir}")
print(f"[DEBUG] Real models found: {len(real_models)}")
if real_models:
    print(f"[DEBUG] Latest model: {real_models[-1]}")

    # Extract timestamp
    base_name = PathlibPath(real_models[-1]).stem
    timestamp = base_name.split("_")[-2::]
    timestamp_str = "_".join(timestamp)
    scaler_path = model_dir / f"xgboost_scaler_realdata_{timestamp_str}.pkl"
    print(f"[DEBUG] Scaler path: {scaler_path}")
    print(f"[DEBUG] Scaler exists: {scaler_path.exists()}")

    # Try loading
    scorer = XGBoostFoodScorer(str(real_models[-1]), str(scaler_path))
    print(f"[DEBUG] ML Scorer initialized: {scorer.is_initialized}")

    # Test with sample food
    test_food_props = {
        "calories": 100,
        "protein": 5,
        "carbs": 20,
        "fats": 2,
        "fiber": 3,
        "water": 70,
        "rasa_sweet": 0.5,
        "rasa_sour": 0.0,
        "rasa_salty": 0.0,
        "rasa_pungent": 0.0,
        "rasa_bitter": 0.0,
        "rasa_astringent": 0.0,
        "virya_hot": 0.0,
        "virya_cold": 0.5,
        "vipaka_sweet": 0.5,
        "vipaka_sour": 0.0,
        "vipaka_pungent": 0.0,
    }

    for prakriti in ["Vata", "Pitta", "Kapha"]:
        score = scorer.score_food_for_prakriti("Rice", prakriti, **test_food_props)
        print(f"[DEBUG] Score for Rice ({prakriti}): {score}")
else:
    print("[ERROR] No XGBoost model found!")

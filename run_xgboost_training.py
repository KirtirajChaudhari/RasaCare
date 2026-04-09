#!/usr/bin/env python
"""
Runner script for XGBoost Diet Model Training
==============================================

Executes the comprehensive model training pipeline using ALL available datasets.

Usage:
    python run_xgboost_training.py

Steps:
1. Loads all datasets from Dataset/ directories
2. Engineers comprehensive features (nutritional, Ayurvedic, taste-dosha)
3. Trains XGBoost model with 500 estimators
4. Evaluates performance (R², MAE, RMSE)
5. Saves model and metadata
6. Provides integration instructions

Output:
- backend/models/xgboost_diet_model_[timestamp].pkl
- backend/models/xgboost_scaler_[timestamp].pkl
- backend/models/xgboost_metadata_[timestamp].json
"""

import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

def main():
    """Main runner."""
    print("\n" + "=" * 100)
    print("XGBoost DIET GENERATION MODEL - COMPREHENSIVE TRAINING PIPELINE")
    print("=" * 100)

    # Check Dataset directory
    dataset_path = Path("Dataset")
    if not dataset_path.exists():
        print(f"\n❌ ERROR: Dataset directory not found at {dataset_path.absolute()}")
        print("   Expected structure:")
        print("   Dataset/")
        print("   ├── USDA.csv")
        print("   ├── ABBREV_csv.csv")
        print("   ├── FoodData_Central_csv_2025-04-24/")
        print("   ├── AyurGenixAI_Dataset/")
        print("   ├── ayurvedic_food_dishes_dataset_large.csv")
        print("   ├── Prakriti200.csv")
        print("   ├── TASTEset.csv")
        print("   ├── Doshas for Vata Pitta and Kapha/")
        print("   └── by Dr. Joshi Sir/")
        sys.exit(1)

    print("\n[OK] Dataset directory found")
    print(f"     Location: {dataset_path.absolute()}\n")

    # Import and run
    try:
        from scripts.build_xgboost_diet_model import main as train_main
        train_main()
    except ImportError as e:
        print(f"\n❌ Import error: {e}")
        print("Make sure you're running from the project root directory")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    print("\n" + "=" * 100)
    print("✓ TRAINING COMPLETE - Next steps:")
    print("=" * 100)
    print("""
1. Check the trained model:
   - Look for files in: backend/models/xgboost_*

2. Test the model with evaluation:
   - python backend/evaluate_diet_model.py (re-run with hybrid scoring)

3. Integrate with your diet generator: (optional)
   - A hybrid scorer is available in: app/services/diet/xgboost_scorer.py
   - Weights: 60% ML + 40% Rules (configurable)

4. Monitor results:
   - Compare before/after accuracy
   - Check evaluations/diet_model_evaluation_*.json

Need help? See: XGBOOST_INTEGRATION.md
    """)


if __name__ == "__main__":
    main()

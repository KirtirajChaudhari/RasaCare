#!/usr/bin/env python
"""
Quick-run script for Diet Generator Model Evaluation
Usage: python run_model_evaluation.sh
"""

import subprocess
import sys
import os

def main():
    print("\n" + "=" * 80)
    print("RasaCare Diet Generator - ML Model Evaluation")
    print("=" * 80)

    # Check if backend directory exists
    if not os.path.exists("backend"):
        print("ERROR: Please run from project root directory (where 'backend' folder is)")
        sys.exit(1)

    # Check if evaluate_diet_model.py exists
    if not os.path.exists("backend/evaluate_diet_model.py"):
        print("ERROR: backend/evaluate_diet_model.py not found")
        sys.exit(1)

    # Change to backend directory for imports
    original_dir = os.getcwd()
    os.chdir("backend")

    try:
        # Check database connection
        print("\n[1/4] Checking database connection...")
        try:
            from database import SessionLocal
            db = SessionLocal()
            db.execute("SELECT 1")
            db.close()
            print("✓ Database connected")
        except Exception as e:
            print(f"✗ Database connection failed: {e}")
            print("   Make sure PostgreSQL is running and DATABASE_URL is set in .env")
            sys.exit(1)

        # Check environment setup
        print("\n[2/4] Checking environment setup...")
        try:
            from app.models.patient import Patient
            from app.services.diet.generator import DietGenerator
            print("✓ All required modules imported")
        except Exception as e:
            print(f"✗ Import failed: {e}")
            sys.exit(1)

        # Run evaluation
        print("\n[3/4] Running model evaluation (this may take 1-2 minutes)...")
        try:
            from evaluate_diet_model import ModelEvaluator
            from database import SessionLocal as GetDB

            db = GetDB()
            evaluator = ModelEvaluator(db)
            results = evaluator.run_evaluation()
            output_file = evaluator.save_results()
            db.close()

            print(f"✓ Evaluation complete")
            print(f"  Results saved to: {output_file}")
        except Exception as e:
            print(f"✗ Evaluation failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

        # Print report
        print("\n[4/4] Generating report...")
        try:
            db = GetDB()
            evaluator = ModelEvaluator(db)
            evaluator.results = results
            evaluator.print_report()
            db.close()
        except Exception as e:
            print(f"✗ Report generation failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

        print("\n✓ Evaluation completed successfully!\n")

    finally:
        os.chdir(original_dir)

if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""
Quick-run script for Diet Generator Model Evaluation (Windows & Cross-platform)
Run from project root: python run_model_evaluation.py
"""

import subprocess
import sys
import os

def main():
    print("\n" + "=" * 80)
    print("RasaCare Diet Generator - ML Model Evaluation")
    print("=" * 80)

    # Check if we're in the right directory
    if not os.path.exists("backend"):
        print("\n[ERROR] Please run from project root (where 'backend' folder exists)")
        print("   Current directory:", os.getcwd())
        sys.exit(1)

    # Show what we're doing
    print("\n[*] Running comprehensive model evaluation on 12 test patients...")
    print("[*] This will take 1-2 minutes...\n")

    # Run the evaluation
    cmd = [
        sys.executable,
        "backend/evaluate_diet_model.py"
    ]

    try:
        result = subprocess.run(cmd, cwd=os.getcwd(), capture_output=False)
        sys.exit(result.returncode)
    except KeyboardInterrupt:
        print("\n[!] Evaluation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Error running evaluation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

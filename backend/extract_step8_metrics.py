#!/usr/bin/env python3
"""Extract and report Step 8 evaluation metrics in required format."""
import json
import glob
from datetime import datetime
from pathlib import Path

def extract_metrics():
    """Extract metrics from latest evaluation JSON file."""
    
    # Find the latest evaluation JSON
    json_files = glob.glob("diet_model_evaluation_*.json")
    if not json_files:
        print("ERROR: No evaluation JSON files found")
        return
    
    # Sort by filename (timestamp) and get the latest
    latest_file = sorted(json_files)[-1]
    print(f"Reading: {latest_file}")
    
    try:
        with open(latest_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error reading JSON: {e}")
        return
    
    # Extract key metrics
    summary = data.get("summary_metrics", {})
    overall_acc = data.get("overall_accuracy", {})
    food_acc = summary.get("food_selection_accuracy", {})
    components = summary.get("average_component_scores", {})
    
    print("\n" + "=" * 80)
    print("STEP 8 - FINAL DIET MODEL EVALUATION REPORT")
    print("=" * 80)
    
    # Required metrics
    print(f"\nFoods with Positive Score: {food_acc.get('positive_score_ratio', 0):.1%}")
    print(f"Pathya (Wholesome) Foods: {food_acc.get('pathya_ratio', 0):.1%}")
    print(f"Proper Rasa Match: {food_acc.get('rasa_match_ratio', 0):.1%}")
    
    print(f"\nDOSHA_RULE Mean: {components.get('dosha_rule', {}).get('mean', 0):.3f}")
    print(f"PATHYA_APATHYA Mean: {components.get('pathya_apathya', {}).get('mean', 0):.3f}")
    print(f"KG Mean: {components.get('kg', {}).get('mean', 0):.3f}")
    
    print(f"\nOVERALL ACCURACY: {overall_acc.get('overall_accuracy_percentage', 0):.1f}%")
    
    print("\n" + "=" * 80)
    print("\nFULL COMPONENT SCORES (per food basis, -1 to +1 scale)")
    print("-" * 80)
    for comp, stats in components.items():
        print(f"  {comp.upper():20} Mean: {stats.get('mean', 0):7.3f}  "
              f"Range: [{stats.get('min', 0):7.3f}, {stats.get('max', 0):7.3f}]")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    extract_metrics()

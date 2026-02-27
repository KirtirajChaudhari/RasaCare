#!/usr/bin/env python3
"""Quick test of the new explanation output."""
import sys
sys.path.insert(0, ".")
from app.database import SessionLocal
from app.services.diet import DietGenerator

db = SessionLocal()
gen = DietGenerator(db)
plan = gen.generate_plan("34ebc3d9-5685-4831-b2e0-61142e60e81b")

print("=== BREAKFAST ===")
bk = plan["meals"]["breakfast"]
print(f"Items: {bk['items']}")
print(f"Effective Calories: {bk['effective_calories']}")
print(f"\nWhy this meal:\n{bk['why_this_meal']}")
print("\nPer-item explanations:")
for item in bk["item_scores"]:
    print(f"  {item['name']} ({item['serving_grams']}g): {item['explanation']}")

print("\n=== DAILY TOTALS ===")
daily_cal = sum(m["effective_calories"] for m in plan["meals"].values())
daily_prot = sum(m["effective_macros"]["protein"] for m in plan["meals"].values())
print(f"Total Calories: {daily_cal:.0f} kcal")
print(f"Total Protein: {daily_prot:.0f}g")
print(f"Confidence: {plan['diet_confidence']:.2f} ({plan['confidence_level']})")

db.close()

#!/usr/bin/env python3
"""
Post-enrichment observation script.

Measures four metrics:
1. Candidate pool size (foods with complete nutrition)
2. Meal diversity (unique items across breakfast/lunch/dinner)
3. Nutrient alignment stability (calorie/macro variance across meals)
4. Confidence score from diet engine

Run from backend/:
  python scripts/observe_diet_metrics.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.models.food import Food
from app.services.diet import DietGenerator

PATIENT_ID = "34ebc3d9-5685-4831-b2e0-61142e60e81b"


def observe():
    db = SessionLocal()
    try:
        # ---------- 1. Candidate pool size ----------
        all_foods = db.query(Food).all()
        total = len(all_foods)
        with_cal = sum(1 for f in all_foods if f.calories is not None)
        with_all_macros = sum(
            1
            for f in all_foods
            if f.calories is not None
            and f.protein is not None
            and f.carbs is not None
            and f.fats is not None
        )
        with_fiber = sum(1 for f in all_foods if f.fiber is not None and f.fiber > 0)

        print("=" * 60)
        print("  POST-ENRICHMENT OBSERVATION REPORT")
        print("=" * 60)

        print("\n[1] CANDIDATE POOL SIZE")
        print(f"    Total foods in DB:          {total}")
        print(f"    With calories:              {with_cal}  ({with_cal*100/total:.1f}%)")
        print(f"    With all 4 macros:          {with_all_macros}  ({with_all_macros*100/total:.1f}%)")
        print(f"    With fiber:                 {with_fiber}  ({with_fiber*100/total:.1f}%)")
        print(f"    Missing calories:           {total - with_cal}")

        # ---------- 2-4. Diet generation ----------
        gen = DietGenerator(db)
        plan = gen.generate_plan(PATIENT_ID)

        # 2. Meal diversity
        meals = plan.get("meals", {})
        all_items = []
        for meal_key in ("breakfast", "lunch", "dinner"):
            meal = meals.get(meal_key, {})
            items = meal.get("items", [])
            all_items.extend(items)

        # items are strings (food names)
        unique_names = set(all_items)

        print(f"\n[2] MEAL DIVERSITY  (patient {PATIENT_ID[:8]}...)")
        print(f"    Total items across meals:   {len(all_items)}")
        print(f"    Unique food items:          {len(unique_names)}")
        print(f"    Diversity ratio:            {len(unique_names)/max(len(all_items),1):.2f}")
        for meal_key in ("breakfast", "lunch", "dinner"):
            meal = meals.get(meal_key, {})
            items = meal.get("items", [])
            print(f"    {meal_key.title():10s}: {', '.join(items)}")

        # 3. Nutrient alignment
        print(f"\n[3] NUTRIENT ALIGNMENT")
        daily_cal = 0
        daily_prot = 0
        daily_carbs = 0
        daily_fats = 0
        for meal_key in ("breakfast", "lunch", "dinner"):
            meal = meals.get(meal_key, {})
            cal = meal.get("calories", 0) or 0
            macros = meal.get("macros", {})
            prot = macros.get("protein", 0) or 0
            carbs = macros.get("carbs", 0) or 0
            fats = macros.get("fats", 0) or 0
            daily_cal += cal
            daily_prot += prot
            daily_carbs += carbs
            daily_fats += fats
            print(f"    {meal_key.title():10s}: cal={cal:7.1f}  prot={prot:5.1f}g  carbs={carbs:5.1f}g  fats={fats:5.1f}g")
        print(f"    {'DAILY':10s}: cal={daily_cal:7.1f}  prot={daily_prot:5.1f}g  carbs={daily_carbs:5.1f}g  fats={daily_fats:5.1f}g")

        # 4. Confidence score
        confidence = plan.get("diet_confidence", 0)
        confidence_level = plan.get("confidence_level", "Unknown")

        print(f"\n[4] CONFIDENCE SCORE")
        print(f"    Diet confidence:            {confidence:.4f}")
        print(f"    Confidence level:           {confidence_level}")

        # Viruddha warnings
        viruddha = plan.get("viruddha_warnings", [])
        kg_warnings = plan.get("kg_warnings", [])
        print(f"\n[5] WARNINGS")
        print(f"    Viruddha warnings:          {len(viruddha)}")
        print(f"    KG dosha warnings:          {len(kg_warnings)}")
        if viruddha:
            for w in viruddha[:3]:
                print(f"      - {w}")
        if kg_warnings:
            for w in kg_warnings[:3]:
                print(f"      - {w.get('food','?')}: {w.get('relation','?')} {w.get('dosha','?')}")

        print("\n" + "=" * 60)

    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    observe()

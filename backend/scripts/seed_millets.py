#!/usr/bin/env python
"""
seed_millets.py
===============
Add millet varieties to the food database with Ayurvedic properties.

Source: IFCT2017 + ABBREV for nutrition, Millets Research Paper for Ayurvedic properties.

Ayurvedic Properties (from Exploring_Ayurvedic_Nutritional_Medicine_Perspective.pdf):
- Guna: Laghu (light), Ruksha (dry), Lekhaniya (therapeutic scraping)
- Dosha Effect: Reduces Kapha, May increase Vata
- Best for: Kapha disorders, obesity, diabetes, lifestyle disorders
- Avoid for: Vata disorders
- Glycemic Index: Low (generally 40-55)
- Satiety: High

Usage:
  python scripts/seed_millets.py [--dry-run]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.food import Food

# ────────────────────────────────────────────────────────────────────────────────
# MILLET DATA
# ────────────────────────────────────────────────────────────────────────────────
# Nutrition from IFCT2017 / ABBREV (per 100g, raw/dry unless noted)
# GI values are typical ranges from literature

MILLETS = [
    {
        "name": "Ragi (Finger Millet)",
        "category": "Grains",
        "calories": 321,
        "protein": 7.2,
        "carbs": 66.8,
        "fats": 1.9,
        "fiber": 11.2,
        "glycemic_index": 54,  # Low-medium GI
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders", "Underweight individuals"],
    },
    {
        "name": "Bajra (Pearl Millet)",
        "category": "Grains",
        "calories": 348,
        "protein": 11.0,
        "carbs": 61.8,
        "fats": 5.4,
        "fiber": 11.5,
        "glycemic_index": 55,  # Medium GI
        "rasa": ["Sweet"],
        "guna": ["Laghu", "Ruksha", "Ushna"],  # Light, Dry, Hot
        "virya": "Heating",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "decrease", "Pitta": "increase", "Kapha": "decrease"},
        "contraindications": ["Pitta disorders in excess", "Hyperacidity"],
    },
    {
        "name": "Jowar (Sorghum)",
        "category": "Grains",
        "calories": 334,
        "protein": 10.0,
        "carbs": 67.7,
        "fats": 1.7,
        "fiber": 10.2,
        "glycemic_index": 50,  # Low-medium GI
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders", "Constipation"],
    },
    {
        "name": "Samai (Little Millet)",
        "category": "Grains",
        "calories": 346,
        "protein": 10.1,
        "carbs": 65.5,
        "fats": 3.9,
        "fiber": 7.7,
        "glycemic_index": 52,  # Low GI
        "rasa": ["Sweet"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders"],
    },
    {
        "name": "Varagu (Kodo Millet)",
        "category": "Grains",
        "calories": 332,
        "protein": 8.9,
        "carbs": 66.2,
        "fats": 2.5,
        "fiber": 6.4,
        "glycemic_index": 50,  # Low GI
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders"],
    },
    {
        "name": "Foxtail Millet (Kangni)",
        "category": "Grains",
        "calories": 351,  # Estimated from similar millets
        "protein": 12.3,
        "carbs": 60.9,
        "fats": 4.3,
        "fiber": 8.0,
        "glycemic_index": 50,  # Low GI
        "rasa": ["Sweet"],
        "guna": ["Laghu", "Ruksha", "Lekhaniya"],  # Light, Dry, Scraping
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders", "Malnutrition"],
    },
    {
        "name": "Barnyard Millet (Sanwa)",
        "category": "Grains",
        "calories": 307,
        "protein": 6.2,
        "carbs": 65.5,
        "fats": 2.2,
        "fiber": 9.8,
        "glycemic_index": 41,  # Very low GI - diabetic friendly
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders"],
    },
    {
        "name": "Proso Millet (Barri)",
        "category": "Grains",
        "calories": 378,  # From ABBREV MILLET,RAW
        "protein": 11.0,
        "carbs": 72.8,
        "fats": 4.2,
        "fiber": 8.5,
        "glycemic_index": 56,  # Medium GI
        "rasa": ["Sweet"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
        "contraindications": ["Vata disorders"],
    },
    # Also add pseudo-cereals often grouped with millets
    {
        "name": "Quinoa",
        "category": "Grains",
        "calories": 368,
        "protein": 14.1,
        "carbs": 64.2,
        "fats": 6.1,
        "fiber": 7.0,
        "glycemic_index": 53,  # Low GI
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Snigdha"],  # Light, Slightly oily (complete protein)
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "decrease", "Pitta": "decrease", "Kapha": "neutral"},
        "contraindications": [],  # Well-tolerated by all doshas
    },
    {
        "name": "Amaranth (Rajgira)",
        "category": "Grains",
        "calories": 371,
        "protein": 13.6,
        "carbs": 65.2,
        "fats": 7.0,
        "fiber": 6.7,
        "glycemic_index": 35,  # Very low GI
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Snigdha"],  # Light, slightly unctuous
        "virya": "Cooling",
        "vipaka": "Sweet",
        "dosha_effect": {"Vata": "decrease", "Pitta": "decrease", "Kapha": "increase"},
        "contraindications": ["Kapha excess in large amounts"],
    },
    {
        "name": "Buckwheat (Kuttu)",
        "category": "Grains",
        "calories": 343,
        "protein": 13.2,
        "carbs": 71.5,
        "fats": 3.4,
        "fiber": 10.0,
        "glycemic_index": 49,  # Low GI
        "rasa": ["Sweet", "Astringent"],
        "guna": ["Laghu", "Ruksha"],  # Light, Dry
        "virya": "Heating",
        "vipaka": "Pungent",
        "dosha_effect": {"Vata": "neutral", "Pitta": "increase", "Kapha": "decrease"},
        "contraindications": ["Pitta disorders in summer"],
    },
]


def main():
    parser = argparse.ArgumentParser(description="Seed millet varieties into food database")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be added without committing")
    args = parser.parse_args()

    db: Session = SessionLocal()
    try:
        existing_names = {f.name.lower() for f in db.query(Food.name).all()}
        
        added = []
        skipped = []
        
        for millet_data in MILLETS:
            name = millet_data["name"]
            if name.lower() in existing_names:
                skipped.append(name)
                continue
            
            added.append(name)
            
            if not args.dry_run:
                food = Food(**millet_data)
                db.add(food)
        
        print(f"--- MILLET SEEDING ---")
        print(f"Millets to add: {len(added)}")
        print(f"Already exist:  {len(skipped)}")
        
        if added:
            print(f"\nAdding:")
            for name in added:
                data = next(m for m in MILLETS if m["name"] == name)
                print(f"  + {name}: {data['calories']} kcal, GI={data['glycemic_index']}, Guna={data['guna']}, Dosha={data['dosha_effect']}")
        
        if skipped:
            print(f"\nSkipped (already exist):")
            for name in skipped:
                print(f"  - {name}")
        
        if args.dry_run:
            print("\n[DRY RUN] No changes committed.")
            return
        
        if added:
            db.commit()
            print(f"\n✓ Committed {len(added)} new millets.")
        else:
            print("\nNo new millets to add.")
            
    finally:
        db.close()


if __name__ == "__main__":
    main()

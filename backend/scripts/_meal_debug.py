#!/usr/bin/env python
"""Debug meal structure to see group distribution in pools"""
import sys, logging
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO)

from app.database import SessionLocal
from app.models.food import Food
from app.models.patient import Patient
from app.services.diet import DietGenerator
from app.services.diet.optimizer import get_category_group
from app.services.dosha_rules import DoshaRulesEngine

PATIENT_ID = "34ebc3d9-5685-4831-b2e0-61142e60e81b"

db = SessionLocal()
patient = db.query(Patient).filter(Patient.id == PATIENT_ID).first()
gen = DietGenerator(db)

lines = []
prakriti = (patient.prakriti or "Vata").strip().title()
lines.append(f"Patient prakriti: {prakriti}")

# Generate the plan
plan = gen.generate_plan(PATIENT_ID)
for meal_key in ["breakfast", "lunch", "dinner"]:
    meal = plan["meals"][meal_key]
    lines.append(f"\n{meal_key.upper()}:")
    for score in meal.get("item_scores", []):
        lines.append(f"  {score['name']:30} group={score.get('category_group','?'):12} score={score['total_score']:.4f}")
    comp = meal.get("group_composition", {})
    lines.append(f"  Composition: {comp}")

# Also count how many PRIMARY foods exist in the full food list
all_foods = db.query(Food).all()
primary_foods = [f for f in all_foods if get_category_group(f.category, f.name) == "PRIMARY"]
lines.append(f"\n\nTOTAL PRIMARY FOODS IN DB: {len(primary_foods)}")

# Check how many pass the Kapha dosha filter
dosha_rules = DoshaRulesEngine()
dom = gen._dominant_doshas(prakriti)
lines.append(f"Dominant doshas: {dom}")

passed = []
for f in primary_foods:
    eff = dosha_rules.effect_for_food(f.name, dom)
    if eff != "Aggravates":
        passed.append(f)

lines.append(f"PRIMARY foods NOT aggravating: {len(passed)}")
for f in passed:
    eff = dosha_rules.effect_for_food(f.name, dom)
    lines.append(f"  {f.name:30} effect={eff}")

db.close()
outpath = ROOT / "meal_debug.txt"
outpath.write_text('\n'.join(lines), encoding='utf-8')
print(f"Written to {outpath}")

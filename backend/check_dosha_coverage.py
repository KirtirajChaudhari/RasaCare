#!/usr/bin/env python3
"""Check coverage: how many DB foods match dosha rules."""
import sys
sys.path.insert(0, '.')

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models.food import Food
from app.services.dosha_rules import DoshaRulesEngine
from app.core.config import settings

engine = DoshaRulesEngine()
db = Session(create_engine(settings.DATABASE_URL, echo=False))

total = db.query(Food).count()
foods = db.query(Food).all()

matched = 0
for food in foods:
    effect = engine.effect_for_food(food.name, ["Vata"])
    if effect:
        matched += 1

coverage = (matched / total * 100) if total > 0 else 0
print(f"Food Database Coverage:")
print(f"  Total foods: {total}")
print(f"  Foods with dosha rules: {matched}")
print(f"  Coverage: {coverage:.1f}%")
print(f"  Missing: {total - matched} foods ({100-coverage:.1f}%)")

# Check sample of no-rule foods
no_rule = [f.name for f in foods if not engine.effect_for_food(f.name, ["Vata"])][:10]
print(f"\nSample foods with NO dosha rules:")
for name in no_rule:
    print(f"  - {name}")

db.close()

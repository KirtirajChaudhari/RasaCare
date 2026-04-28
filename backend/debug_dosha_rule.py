#!/usr/bin/env python3
"""Debug: Why DOSHA_RULE scoring is zero."""
import sys
sys.path.insert(0, '.')

from app.services.dosha_rules import DoshaRulesEngine

engine = DoshaRulesEngine()

# Test foods that appeared in evaluation output
test_foods = [
    ("Rice", ["Vata"]),
    ("rice", ["Vata"]),
    ("basmati rice", ["Vata"]),
    ("Wheat", ["Vata"]),
    ("Milk", ["Vata"]),
    ("Ghee", ["Vata"]),
    ("Ginger", ["Vata"]),
    ("Turmeric", ["Vata"]),
    ("Banana", ["Vata"]),
    ("Mango", ["Vata"]),
]

print("Testing DOSHA_RULE matching:")
print("=" * 70)

for food_name, doshas in test_foods:
    effect = engine.effect_for_food(food_name, doshas)
    status = "[OK]" if effect else "[MISS]"
    print(f"{status} {food_name:<20} -> {effect or 'NO MATCH'}")

print("\n" + "=" * 70)
print(f"Total rules loaded: {len(engine.rules)}")
print(f"Sample rules:")
for i, rule in enumerate(engine.rules[:10]):
    print(f"  {rule}")

# Check what foods are in the database
print("\n[*] Checking database foods...")
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models.food import Food
from app.core.config import settings

db_engine = create_engine(settings.DATABASE_URL, echo=False)
db = Session(db_engine)

foods = db.query(Food).limit(5).all()
print(f"Sample foods from DB:")
for food in foods:
    effect = engine.effect_for_food(food.name, ["Vata"])
    print(f"  {food.name:<30} -> {effect or 'NO MATCH'}")

db.close()

#!/usr/bin/env python3
"""Debug: Check if DB integration is working in DoshaRuleEngine."""
import sys
sys.path.insert(0, '.')

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.core.config import settings
from app.services.diet.rules import DoshaRuleEngine

# Create DB session
db = Session(create_engine(settings.DATABASE_URL, echo=False))

# Create engine WITH db session
print("[*] Creating DoshaRuleEngine WITH db_session...")
engine_with_db = DoshaRuleEngine(db_session=db)

# Test foods
test_foods = [
    ("Rice", ["Vata"]),
    ("Wheat", ["Vata"]),
    ("Milk", ["Vata"]),
    ("Turmeric", ["Vata"]),
    ("Ginger", ["Vata"]),
]

print("\nDoshaRuleEngine WITH DB session:")
for food, doshas in test_foods:
    effect = engine_with_db.effect_for_food(food, doshas)
    print(f"  {food:<15} -> {effect}")

# Create engine WITHOUT db session (old way)
print("\n[*] Creating DoshaRuleEngine WITHOUT db_session...")
engine_without_db = DoshaRuleEngine()

print("\nDoshaRuleEngine WITHOUT DB session (old behavior):")
for food, doshas in test_foods:
    effect = engine_without_db.effect_for_food(food, doshas)
    print(f"  {food:<15} -> {effect}")

db.close()
print("\n[OK] Test complete")

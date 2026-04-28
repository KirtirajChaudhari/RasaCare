#!/usr/bin/env python3
"""Minimal dinner PRIMARY debug script."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import SessionLocal
from app.models.food import Food
from app.services.diet import DietGenerator

PATIENT_ID = "34ebc3d9-5685-4831-b2e0-61142e60e81b"

db = SessionLocal()
gen = DietGenerator(db)
plan = gen.generate_plan(PATIENT_ID)

meals = plan.get("meals", {})
dinner = meals.get("dinner", {})
print("DINNER ITEMS:", dinner.get("items", []))
print("DINNER CAL:", dinner.get("effective_calories"))
db.close()

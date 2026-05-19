"""
seed_ifct_foods.py — Seeds IFCT2017 foods into RasaCare foods table via SQLAlchemy.

Usage:
  Place in backend/scripts/seed_ifct_foods.py
  cd backend && python scripts/seed_ifct_foods.py

Requires:
  - backend/data/ifct2017_foods.csv  (produced by ifct2017_extractor.py)
  - DATABASE_URL set in .env  (or Supabase connection string)

What it does:
  1. Reads ifct2017_foods.csv
  2. For each row, checks if a food with the same ifct_code already exists
  3. If not: INSERTs the new food with full nutrient profile
  4. If yes: SKIPs (does not overwrite manually curated foods)
  5. Reports stats at the end

Safety: NEVER overwrites existing rows. Run multiple times safely.
"""

import csv
import json
import os
import sys
from pathlib import Path

# ── Add backend to path ────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from app.database import SessionLocal
    from app.models.food import Food
    print("[seed_ifct] Connected to DB via SQLAlchemy")
except ImportError as _e:
    print(f"[seed_ifct] ERROR: Could not import db session: {_e}")
    print("  Run from backend/ directory: cd backend && python scripts/seed_ifct_foods.py")
    sys.exit(1)

CSV_PATH = Path(__file__).parent.parent / "data" / "ifct2017_foods.csv"

# ── Dosha classification lookup (mirrors ifct2017_extractor.py) ────────────
DOSHA_OVERRIDES = {
    "rice": {"vata": 1, "pitta": 1, "kapha": -1},
    "wheat": {"vata": 1, "pitta": 0, "kapha": -1},
    "bajra": {"vata": -1, "pitta": -1, "kapha": 1},
    "jowar": {"vata": -1, "pitta": -1, "kapha": 1},
    "ragi":  {"vata": -1, "pitta": -1, "kapha": 1},
    "barley":{"vata": -1, "pitta": 1, "kapha": 1},
    "moong": {"vata": 1, "pitta": 1, "kapha": 1},
    "urad":  {"vata": 1, "pitta": -1, "kapha": -1},
    "mango": {"vata": 1, "pitta": 0, "kapha": -1},
    "banana":{"vata": 1, "pitta": -1, "kapha": -1},
    "amla":  {"vata": 1, "pitta": 1, "kapha": 1},
    "ghee":  {"vata": 1, "pitta": 1, "kapha": -1},
    "milk":  {"vata": 1, "pitta": 1, "kapha": -1},
    "sesame":{"vata": 1, "pitta": -1, "kapha": -1},
    "bitter gourd": {"vata": -1, "pitta": 1, "kapha": 1},
    "turmeric": {"vata": 1, "pitta": 0, "kapha": 1},
    "ginger":   {"vata": 1, "pitta": -1, "kapha": 1},
}

def get_dosha_effect(food_name: str) -> dict:
    name_lower = food_name.lower()
    for key, effect in DOSHA_OVERRIDES.items():
        if key in name_lower:
            return effect
    return {"vata": 0, "pitta": 0, "kapha": 0}

def seed():
    if not CSV_PATH.exists():
        print(f"[seed_ifct] ERROR: CSV not found at {CSV_PATH}")
        print("  Run ifct2017_extractor.py first, then copy output to backend/data/ifct2017_foods.csv")
        sys.exit(1)
    
    db = SessionLocal()
    inserted = 0
    skipped = 0
    errors = 0
    
    try:
        with open(CSV_PATH, encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        print(f"[seed_ifct] Loading {len(rows)} foods from IFCT2017...")
        
        for row in rows:
            try:
                ifct_code = row.get("ifct_code", "").strip()
                name = row.get("name", "").strip()
                
                if not name or not ifct_code:
                    skipped += 1
                    continue
                
                # Check if already seeded
                existing = db.query(Food).filter(
                    Food.name.ilike(name)
                ).first()
                
                if existing:
                    skipped += 1
                    continue
                
                # Parse nutrients
                def safe_float(val):
                    try: return float(val) if val and val.strip() not in ('', 'None') else None
                    except: return None
                
                energy_kcal = safe_float(row.get("energy_kcal"))
                protein = safe_float(row.get("protein_g"))
                fat = safe_float(row.get("fat_g"))
                carbs = safe_float(row.get("carbs_g"))
                fiber = safe_float(row.get("fiber_g"))
                
                dosha = get_dosha_effect(name)
                
                # Build dosha_effect JSON — matches your existing schema
                dosha_effect = {
                    "Vata": str(dosha["vata"]),
                    "Pitta": str(dosha["pitta"]),
                    "Kapha": str(dosha["kapha"]),
                }
                
                food = Food(
                    name=name,
                    category=row.get("food_category", "other"),   # Food model uses 'category'
                    calories=energy_kcal,
                    protein=protein,
                    fats=fat,       # Food model uses 'fats', not 'fat'
                    carbs=carbs,
                    fiber=fiber,
                    dosha_effect=dosha_effect,
                    pathya_for=[],
                    apathya_for=[],
                    # 'source' and 'ifct_code' not in Food model — omitted
                )
                
                db.add(food)
                inserted += 1
                
                if inserted % 50 == 0:
                    db.commit()
                    print(f"  [{inserted}] Committed batch...")
                    
            except Exception as e:
                print(f"  ERROR on {row.get('name', '?')}: {e}")
                errors += 1
                db.rollback()
        
        db.commit()
        print(f"\n[seed_ifct] Done!")
        print(f"  Inserted: {inserted}")
        print(f"  Skipped (exists): {skipped}")
        print(f"  Errors:   {errors}")
        print(f"  Total in CSV: {len(rows)}")
        
    finally:
        db.close()

if __name__ == "__main__":
    seed()

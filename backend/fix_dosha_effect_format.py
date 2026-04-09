#!/usr/bin/env python3
"""
Fix mixed dosha_effect format in database.
Some foods have numeric format, some have string format.
Normalize all to numeric for consistency.

String mappings:
- 'pacifies'/'decrease' -> -1.0 (negative, Vata/Pitta)
- 'increase'/'moderate' -> 1.0 (positive, Kapha)
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
import os
from dotenv import load_dotenv
import json

load_dotenv('backend/.env')
db_url = os.getenv('DATABASE_URL')
engine = create_engine(db_url)

def normalize_effect_value(val):
    """Convert string or numeric value to -1.0, 0.0, or 1.0"""
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        lower_val = val.lower().strip()
        if lower_val in ('pacifies', 'decrease', 'reduces', 'mitigates'):
            return -1.0
        elif lower_val in ('increase', 'aggravates', 'aggravate', 'moderate'):
            return 1.0
    return 0.0

def normalize_dosha_effect(raw_effect):
    """Convert any dosha_effect dict to numeric format"""
    if not raw_effect:
        return {}

    # Normalize all keys to title case and all values to numeric
    normalized = {}
    for key, val in raw_effect.items():
        normalized_key = key.title()  # 'vata' -> 'Vata'
        normalized_val = normalize_effect_value(val)
        normalized[normalized_key] = normalized_val

    return normalized

with Session(engine) as db:
    # Get all foods with dosha_effect
    foods = db.execute(text('''
        SELECT id, name, dosha_effect FROM foods
        WHERE dosha_effect IS NOT NULL
    ''')).fetchall()

    print(f"Processing {len(foods)} foods...")

    updated = 0
    errors = []

    for food_id, name, dosha_effect in foods:
        try:
            if isinstance(dosha_effect, str):
                effect_dict = json.loads(dosha_effect)
            else:
                effect_dict = dosha_effect

            normalized = normalize_dosha_effect(effect_dict)

            # Check if normalization changed anything
            if normalized != effect_dict:
                # Update the database
                db.execute(
                    text('UPDATE foods SET dosha_effect = :effect WHERE id = :id'),
                    {'effect': json.dumps(normalized), 'id': food_id}
                )
                updated += 1
                print(f"  [OK] {name}: {effect_dict} -> {normalized}")
        except Exception as e:
            errors.append((name, str(e)))
            print(f"  [ERR] {name}: {e}")

    db.commit()

    print(f"\nUpdated: {updated} foods")
    print(f"Errors: {len(errors)}")
    if errors:
        for name, err in errors:
            print(f"  - {name}: {err}")

    # Verify
    print("\n=== VERIFICATION ===")
    sample = db.execute(text('''
        SELECT name, dosha_effect FROM foods
        WHERE dosha_effect IS NOT NULL
        LIMIT 5
    ''')).fetchall()

    print("Sample normalized foods:")
    for name, effect in sample:
        print(f"  {name}: {effect}")

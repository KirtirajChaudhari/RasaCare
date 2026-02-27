#!/usr/bin/env python
"""
normalize_dosha_from_rasa.py
============================
Six Rasas Normalization Layer

Applies canonical Ayurvedic Rasa → Dosha-effect mappings from base paper Table 1:

| Rasa       | Effect on Doshas                        |
|------------|----------------------------------------|
| Sweet      | ↑Kapha, ↓Vata, ↓Pitta                  |
| Sour       | ↑Pitta, ↑Kapha, ↓Vata                  |
| Salty      | ↑Kapha, ↑Pitta, ↓Vata                  |
| Pungent    | ↑Pitta, ↑Vata, ↓Kapha                  |
| Bitter     | ↑Vata, ↓Pitta, ↓Kapha                  |
| Astringent | ↑Vata, ↓Kapha, ↓Pitta                  |

Logic:
  - If food has known rasa AND dosha_effect is empty/incomplete → infer from table
  - For multi-rasa foods, aggregate effects (increase wins over decrease if conflicting)

Usage:
  python scripts/normalize_dosha_from_rasa.py [--dry-run] [--force]

Flags:
  --dry-run   Show what would change without committing
  --force     Overwrite existing dosha_effect even if not empty
"""

import argparse
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.food import Food

# ────────────────────────────────────────────────────────────────────────────────
# CANONICAL SIX RASAS TABLE (from base paper Table 1)
# ────────────────────────────────────────────────────────────────────────────────
# Values: "increase" or "decrease"
SIX_RASAS_TABLE = {
    "Sweet": {"Vata": "decrease", "Pitta": "decrease", "Kapha": "increase"},
    "Sour": {"Vata": "decrease", "Pitta": "increase", "Kapha": "increase"},
    "Salty": {"Vata": "decrease", "Pitta": "increase", "Kapha": "increase"},
    "Pungent": {"Vata": "increase", "Pitta": "increase", "Kapha": "decrease"},
    "Bitter": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
    "Astringent": {"Vata": "increase", "Pitta": "decrease", "Kapha": "decrease"},
}

# Common aliases for rasa names (normalize to canonical form)
RASA_ALIASES = {
    "sweet": "Sweet",
    "sour": "Sour",
    "salty": "Salty",
    "pungent": "Pungent",
    "bitter": "Bitter",
    "astringent": "Astringent",
    # Additional variations
    "madhura": "Sweet",
    "amla": "Sour",
    "lavana": "Salty",
    "katu": "Pungent",
    "tikta": "Bitter",
    "kashaya": "Astringent",
}


def normalize_rasa(rasa_value: str) -> str | None:
    """Normalize rasa string to canonical form."""
    if not rasa_value:
        return None
    key = rasa_value.strip().lower()
    return RASA_ALIASES.get(key, rasa_value.strip().title())


def infer_dosha_effect(rasas: list[str]) -> dict[str, str]:
    """
    Infer dosha_effect from a list of rasas using Six Rasas Table.
    
    For multi-rasa foods, we aggregate:
    - If any rasa increases a dosha → "increase"
    - If all rasas decrease a dosha → "decrease"
    - If mixed (some increase, some neutral) → "increase" wins
    
    This follows the Ayurvedic principle that aggravating effects take precedence.
    """
    if not rasas:
        return {}
    
    # Track effects per dosha
    effects = {"Vata": [], "Pitta": [], "Kapha": []}
    
    for rasa_raw in rasas:
        rasa = normalize_rasa(rasa_raw)
        if rasa and rasa in SIX_RASAS_TABLE:
            for dosha, effect in SIX_RASAS_TABLE[rasa].items():
                effects[dosha].append(effect)
    
    # Aggregate: increase takes precedence over decrease
    result = {}
    for dosha, effect_list in effects.items():
        if not effect_list:
            continue
        if "increase" in effect_list:
            result[dosha] = "increase"
        else:
            result[dosha] = "decrease"
    
    return result


def is_dosha_effect_empty(dosha_effect) -> bool:
    """Check if dosha_effect is empty or None."""
    if dosha_effect is None:
        return True
    if isinstance(dosha_effect, dict):
        return len(dosha_effect) == 0
    return True


def main():
    parser = argparse.ArgumentParser(description="Normalize dosha_effect from rasa")
    parser.add_argument("--dry-run", action="store_true", help="Show changes without committing")
    parser.add_argument("--force", action="store_true", help="Overwrite existing dosha_effect")
    args = parser.parse_args()

    db: Session = SessionLocal()
    try:
        foods = db.query(Food).all()
        print(f"Total foods in database: {len(foods)}")
        
        # Stats
        stats = {
            "total": len(foods),
            "has_rasa": 0,
            "has_dosha_effect": 0,
            "empty_dosha_effect": 0,
            "candidates": 0,
            "updated": 0,
            "skipped_no_rasa": 0,
            "skipped_already_has": 0,
        }
        
        updates = []
        
        for food in foods:
            rasas = food.rasa or []
            dosha_effect = food.dosha_effect or {}
            
            # Count stats
            if rasas and len(rasas) > 0:
                stats["has_rasa"] += 1
            if not is_dosha_effect_empty(dosha_effect):
                stats["has_dosha_effect"] += 1
            else:
                stats["empty_dosha_effect"] += 1
            
            # Determine if this food is a candidate for update
            if not rasas or len(rasas) == 0:
                stats["skipped_no_rasa"] += 1
                continue
            
            if not is_dosha_effect_empty(dosha_effect) and not args.force:
                stats["skipped_already_has"] += 1
                continue
            
            # Infer dosha_effect from rasa
            inferred = infer_dosha_effect(rasas)
            if not inferred:
                continue
            
            stats["candidates"] += 1
            
            # Check if different from current
            if inferred != dosha_effect:
                updates.append({
                    "food": food,
                    "name": food.name,
                    "rasas": rasas,
                    "old_dosha_effect": dosha_effect,
                    "new_dosha_effect": inferred,
                })
        
        print(f"\n--- STATS ---")
        print(f"Foods with rasa:         {stats['has_rasa']}")
        print(f"Foods with dosha_effect: {stats['has_dosha_effect']}")
        print(f"Foods with empty dosha:  {stats['empty_dosha_effect']}")
        print(f"Skipped (no rasa):       {stats['skipped_no_rasa']}")
        print(f"Skipped (already has):   {stats['skipped_already_has']}")
        print(f"Candidates for update:   {stats['candidates']}")
        print(f"Actual updates needed:   {len(updates)}")
        
        if not updates:
            print("\nNo updates needed.")
            return
        
        print(f"\n--- UPDATES ({len(updates)}) ---")
        for u in updates[:20]:  # Show first 20
            print(f"  {u['name']}")
            print(f"    Rasa: {u['rasas']}")
            print(f"    Old:  {u['old_dosha_effect']}")
            print(f"    New:  {u['new_dosha_effect']}")
        
        if len(updates) > 20:
            print(f"  ... and {len(updates) - 20} more")
        
        if args.dry_run:
            print("\n[DRY RUN] No changes committed.")
            return
        
        # Apply updates
        print("\nApplying updates...")
        for u in updates:
            u["food"].dosha_effect = u["new_dosha_effect"]
            stats["updated"] += 1
        
        db.commit()
        print(f"✓ Committed {stats['updated']} updates.")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()

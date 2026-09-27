#!/usr/bin/env python3
"""
audit_and_fix_dosha_effect.py
==============================
Fixes foods whose dosha_effect is "aggravates all three doshas" — a sentinel
value left by USDA/early DB loading that blocks them from every filter tier.

Convention note:
  DB stores dosha_effect as numeric JSON where -1.0 = pacifies (good),
  +1.0 = aggravates (bad), 0.0 = neutral.
  The CORRECTIONS table below uses the intuitive sign (+1.0 = pacifies,
  -1.0 = aggravates) and is negated before writing to match DB convention.

Matching: for each food, any CORRECTIONS key that is a case-insensitive
substring of food.name qualifies; the longest matching key wins (most specific).

Run: cd backend && python scripts/audit_and_fix_dosha_effect.py
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from dotenv import load_dotenv
load_dotenv(BACKEND / ".env")

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Correction table: +1.0 = pacifies (good for dosha), -1.0 = aggravates (bad)
# ---------------------------------------------------------------------------
CORRECTIONS: dict[str, dict[str, float]] = {
    # CEREALS
    "rice":             {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "wheat":            {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "roti":             {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "chapati":          {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "oats":             {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "quinoa":           {"Vata":  1.0, "Pitta":  1.0, "Kapha":  0.0},
    "amaranth":         {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "semolina":         {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "suji":             {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "dalia":            {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "poha":             {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "idli":             {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "dosa":             {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},

    # PULSES
    "moong":            {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "mung":             {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "green gram":       {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "tur dal":          {"Vata":  0.0, "Pitta":  0.0, "Kapha":  1.0},
    "toor":             {"Vata":  0.0, "Pitta":  0.0, "Kapha":  1.0},
    "red gram":         {"Vata":  0.0, "Pitta":  0.0, "Kapha":  1.0},
    "urad":             {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "black gram":       {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "lentil":           {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "masoor":           {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "chana":            {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "chickpea":         {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "rajmah":           {"Vata": -1.0, "Pitta":  1.0, "Kapha": -1.0},
    "kidney":           {"Vata": -1.0, "Pitta":  1.0, "Kapha": -1.0},
    "soybean":          {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},

    # VEGETABLES
    "potato":           {"Vata": -1.0, "Pitta":  1.0, "Kapha": -1.0},
    "sweet potato":     {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "carrot":           {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "beet":             {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "pumpkin":          {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "cauliflower":      {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "broccoli":         {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "tomato":           {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "spinach":          {"Vata": -1.0, "Pitta": -1.0, "Kapha":  1.0},
    "cucumber":         {"Vata": -1.0, "Pitta":  1.0, "Kapha":  0.0},
    "okra":             {"Vata":  1.0, "Pitta":  1.0, "Kapha":  0.0},
    "ladies finger":    {"Vata":  1.0, "Pitta":  1.0, "Kapha":  0.0},
    "bitter gourd":     {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "karela":           {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "bottle gourd":     {"Vata":  1.0, "Pitta":  1.0, "Kapha":  0.0},
    "lauki":            {"Vata":  1.0, "Pitta":  1.0, "Kapha":  0.0},
    "ridge gourd":      {"Vata":  1.0, "Pitta":  1.0, "Kapha":  0.0},
    "brinjal":          {"Vata": -1.0, "Pitta": -1.0, "Kapha":  1.0},
    "eggplant":         {"Vata": -1.0, "Pitta": -1.0, "Kapha":  1.0},
    "drumstick":        {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "onion":            {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "garlic":           {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "asparagus":        {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "green beans":      {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "cluster beans":    {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},

    # FRUITS
    "mango":            {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},
    "banana":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "apple":            {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "pomegranate":      {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "grapes":           {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "papaya":           {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "guava":            {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "pineapple":        {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "dates":            {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "fig":              {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "coconut":          {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "amla":             {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "gooseberry":       {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "lemon":            {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "orange":           {"Vata":  1.0, "Pitta": -1.0, "Kapha":  0.0},
    "watermelon":       {"Vata":  0.0, "Pitta":  1.0, "Kapha": -1.0},
    "pear":             {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},

    # DAIRY
    "milk":             {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "curd":             {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "yogurt":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "paneer":           {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "butter":           {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "buttermilk":       {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "cheese":           {"Vata":  1.0, "Pitta":  0.0, "Kapha": -1.0},

    # OILS & FATS
    "sesame oil":       {"Vata":  1.0, "Pitta": -1.0, "Kapha":  0.0},
    "coconut oil":      {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "mustard oil":      {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "groundnut oil":    {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "olive oil":        {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "sunflower oil":    {"Vata":  0.0, "Pitta":  1.0, "Kapha":  1.0},

    # SPICES
    "cumin":            {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "coriander":        {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "turmeric":         {"Vata":  1.0, "Pitta":  0.0, "Kapha":  1.0},
    "cardamom":         {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "cinnamon":         {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "black pepper":     {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "asafoetida":       {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "hing":             {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "fennel":           {"Vata":  1.0, "Pitta":  1.0, "Kapha":  1.0},
    "fenugreek":        {"Vata": -1.0, "Pitta": -1.0, "Kapha":  1.0},
    "ginger":           {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "mustard seeds":    {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},
    "clove":            {"Vata":  1.0, "Pitta": -1.0, "Kapha":  1.0},

    # NUTS
    "almond":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "cashew":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "walnut":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "peanut":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "groundnut":        {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "sesame":           {"Vata":  1.0, "Pitta":  0.0, "Kapha":  1.0},
    "pumpkin seeds":    {"Vata":  0.0, "Pitta":  1.0, "Kapha":  1.0},
    "flaxseed":         {"Vata":  1.0, "Pitta": -1.0, "Kapha":  0.0},

    # SWEETENERS
    "jaggery":          {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "honey":            {"Vata":  1.0, "Pitta":  0.0, "Kapha":  1.0},
    "sugar":            {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},

    # MEAT / FISH
    "chicken":          {"Vata":  1.0, "Pitta": -1.0, "Kapha":  0.0},
    "mutton":           {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "fish":             {"Vata":  1.0, "Pitta": -1.0, "Kapha":  0.0},
    "egg":              {"Vata":  1.0, "Pitta": -1.0, "Kapha":  0.0},
}

# Sort keys longest-first so the longest (most specific) match wins
_SORTED_KEYS = sorted(CORRECTIONS.keys(), key=len, reverse=True)


def _to_db_value(correction_val: float) -> float:
    """
    Convert correction-table convention (+1.0 = pacifies) to DB convention
    (-1.0 = pacifies, +1.0 = aggravates).
    """
    return -correction_val


def _find_best_correction(food_name: str) -> dict[str, float] | None:
    """Return DB-convention dosha_effect dict for food_name, or None if no match."""
    name_lower = food_name.lower()
    for key in _SORTED_KEYS:
        if key in name_lower:
            return {dosha: _to_db_value(val) for dosha, val in CORRECTIONS[key].items()}
    return None


def _is_all_aggravating(effect: dict) -> bool:
    """True when ALL three doshas have aggravating (> 0.5) or string 'increase' values."""
    if not effect:
        return False
    count = 0
    for dosha in ("Vata", "Pitta", "Kapha"):
        val = effect.get(dosha)
        if val is None:
            return False
        if isinstance(val, str) and val.lower() in ("increase", "aggravates", "aggravate"):
            count += 1
        elif isinstance(val, (int, float)) and float(val) > 0.5:
            count += 1
    return count == 3


def main() -> None:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set — check backend/.env")
        sys.exit(1)

    engine = create_engine(db_url)

    with Session(engine) as db:
        rows = db.execute(text(
            "SELECT id, name, dosha_effect FROM foods WHERE dosha_effect IS NOT NULL"
        )).fetchall()

    logger.info("Loaded %d foods with dosha_effect", len(rows))

    # Find candidates: foods where all three doshas are aggravating
    candidates = []
    for food_id, name, raw_effect in rows:
        if isinstance(raw_effect, str):
            try:
                effect = json.loads(raw_effect)
            except Exception:
                continue
        else:
            effect = raw_effect or {}
        if _is_all_aggravating(effect):
            candidates.append((food_id, name, effect))

    logger.info(
        "Found %d foods with all-aggravating dosha_effect (the broken sentinel value)",
        len(candidates),
    )

    updated = 0
    skipped = 0

    with Session(engine) as db:
        for food_id, name, old_effect in candidates:
            correction = _find_best_correction(name)
            if correction is None:
                logger.info("  [SKIP] '%s' — no correction key matched", name)
                skipped += 1
                continue

            new_effect = json.dumps(correction)
            db.execute(
                text("UPDATE foods SET dosha_effect = :effect WHERE id = :id"),
                {"effect": new_effect, "id": food_id},
            )
            logger.info(
                "  [FIX]  '%-45s'  %s  →  %s",
                name,
                {k: v for k, v in old_effect.items() if k in ("Vata", "Pitta", "Kapha")},
                correction,
            )
            updated += 1
        db.commit()

    logger.info("")
    logger.info("Done. Updated: %d   Skipped (no match): %d   Total candidates: %d",
                updated, skipped, len(candidates))
    if skipped:
        logger.info(
            "Tip: add the skipped food names as correction keys and re-run to cover them."
        )


if __name__ == "__main__":
    main()

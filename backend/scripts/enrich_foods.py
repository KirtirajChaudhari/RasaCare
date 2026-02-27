"""
Enrich the `foods` table from curated Ayurveda + Kaggle datasets.

Priority:
  1) ayurveda_food_prototype_110.csv  — trusted, hand-curated (rasa/virya/guna/macros)
  2) ayurvedic_food_dishes_dataset_large.csv — secondary (rasa/virya/dosha recs only; macros unreliable)

Run from backend/:
  python scripts/enrich_foods.py [--dry-run]
"""

import argparse
import csv
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.models.food import Food

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger("enrich_foods")

# ──────────────────────────────────────────────────
# Sanskrit → English translation maps
# ──────────────────────────────────────────────────

RASA_MAP: Dict[str, str] = {
    "madhura": "Sweet",
    "amla": "Sour",
    "lavana": "Salty",
    "katu": "Pungent",
    "tikta": "Bitter",
    "kashaya": "Astringent",
    # Pass-through for already-English values
    "sweet": "Sweet",
    "sour": "Sour",
    "salty": "Salty",
    "pungent": "Pungent",
    "bitter": "Bitter",
    "astringent": "Astringent",
}

VIRYA_MAP: Dict[str, str] = {
    "ushna": "Hot",
    "sheeta": "Cold",
    "shita": "Cold",
    "hot": "Hot",
    "cold": "Cold",
}

GUNA_MAP: Dict[str, str] = {
    "laghu": "Light",
    "guru": "Heavy",
    "snigdha": "Oily",
    "ruksha": "Dry",
    "tikshna": "Sharp",
    "manda": "Dull",
    "sthira": "Stable",
    "sara": "Mobile",
    "mridu": "Soft",
    "kathina": "Hard",
    "mucilaginous": "Oily",
    # Pass-through
    "light": "Light",
    "heavy": "Heavy",
    "oily": "Oily",
    "dry": "Dry",
    "sharp": "Sharp",
    "medium": "Medium",
}

VIPAKA_MAP: Dict[str, str] = {
    "madhura": "Sweet",
    "amla": "Sour",
    "katu": "Pungent",
    "kashaya": "Astringent",
    "sweet": "Sweet",
    "sour": "Sour",
    "pungent": "Pungent",
    "astringent": "Astringent",
}


def _translate_list(raw: str, lookup: Dict[str, str]) -> List[str]:
    """Parse a compound field like 'Madhura/Kashaya' or 'Tikta (Bitter)' into English list."""
    if not raw or raw.strip() in ("-", ""):
        return []
    # Strip parenthetical english hints  e.g. "Tikta (Bitter)" → "Tikta"
    cleaned = re.sub(r"\([^)]*\)", "", raw).strip()
    # Split on / or ,
    parts = re.split(r"[/,]", cleaned)
    result: List[str] = []
    for part in parts:
        key = part.strip().lower()
        if key in lookup:
            val = lookup[key]
            if val not in result:
                result.append(val)
        elif key:
            log.debug("Unknown token '%s' in '%s'", key, raw)
    return result


def _translate_single(raw: str, lookup: Dict[str, str]) -> Optional[str]:
    vals = _translate_list(raw, lookup)
    return vals[0] if vals else None


# ──────────────────────────────────────────────────
# Food name normaliser + alias map
# ──────────────────────────────────────────────────

# Maps lowered CSV food names → lowered DB food names
NAME_ALIASES: Dict[str, str] = {
    "rice (white, boiled)": "rice",
    "rice (brown)": "rice",          # same DB entry (or create new)
    "wheat (whole)": "wheat",
    "barley (boiled)": "barley",
    "oats (rolled)": "oats",
    "maize (corn)": "corn",
    "banana (ripe)": "banana",
    "mango (ripe)": "mango",
    "cow milk (whole)": "milk",
    "yogurt (curd)": "yogurt",
    "buttermilk (chaas)": "buttermilk",
    "ghee (clarified butter)": "ghee",
    "paneer (cottage cheese)": "paneer",
    "egg (chicken, boiled)": "egg",
    "fish (white, cooked)": "fish",
    "mutton (cooked)": "mutton",
    "chicken (cooked)": "chicken",
    "groundnut (peanut)": "peanut",
    "green tea (brewed)": "green tea",
    "black tea (brewed)": "black tea",
    "coffee (brewed)": "coffee",
    "sugar (refined)": "sugar",
    "jaggery (gur)": "jaggery",
    "salt (table)": "salt",
    "spinach": "spinach",
    "potato": "white potato",
    "sweet potato": "sweet potato",
    "beetroot": "beets",
    "turmeric (powder)": "turmeric",
    "turmeric (powder) (var)": "turmeric",
    "lemon": "lemon",
    "strawberry (var)": "strawberry",
    "orange (var)": "orange",
    "cucumber (var)": "cucumber",
    "almond (soaked)": "almond",
    "lentils (mixed)": "lentils",
    "bottle gourd (lauki)": "bottle gourd",
    "eggplant (brinjal)": "eggplant",
    "okra (bhindi)": "okra",
    "black pepper": "black pepper",
}


def _normalise_name(name: str) -> str:
    """Lowercase, strip parenthetical suffixes, trim."""
    return name.strip().lower()


def _find_db_food(foods_by_name: Dict[str, Food], csv_name: str) -> Optional[Food]:
    """Try to match csv_name to a DB food by alias or direct name."""
    norm = _normalise_name(csv_name)
    # 1. Exact alias
    if norm in NAME_ALIASES:
        target = NAME_ALIASES[norm]
        if target in foods_by_name:
            return foods_by_name[target]
    # 2. Direct match
    if norm in foods_by_name:
        return foods_by_name[norm]
    # 3. Substring match (CSV name contains DB name or vice-versa)
    for db_name, food in foods_by_name.items():
        if db_name in norm or norm in db_name:
            return food
    return None


# ──────────────────────────────────────────────────
# Enrichment logic
# ──────────────────────────────────────────────────

def _enrich_from_prototype(db, foods_by_name: Dict[str, Food], csv_path: str, dry_run: bool) -> Tuple[int, int]:
    """Primary enrichment from ayurveda_food_prototype_110.csv."""
    updated = 0
    inserted = 0

    with open(csv_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            csv_name = row.get("Food_Name", "").strip()
            if not csv_name:
                continue

            rasa = _translate_list(row.get("Rasa", ""), RASA_MAP)
            virya = _translate_single(row.get("Virya", ""), VIRYA_MAP)
            guna = _translate_list(row.get("Guna", ""), GUNA_MAP)
            vipaka = _translate_single(row.get("Vipaka", ""), VIPAKA_MAP)
            category = row.get("Category", "").strip() or None

            calories = _safe_float(row.get("Calories_per_100g"))
            protein = _safe_float(row.get("Protein_g"))
            carbs = _safe_float(row.get("Carbs_g"))
            fats = _safe_float(row.get("Fat_g"))

            food = _find_db_food(foods_by_name, csv_name)

            if food:
                # Update existing — only fill in missing fields (don't overwrite good data)
                changed = False
                if not food.rasa and rasa:
                    food.rasa = rasa; changed = True
                if not food.virya and virya:
                    food.virya = virya; changed = True
                if not food.guna and guna:
                    food.guna = guna; changed = True
                if not food.vipaka and vipaka:
                    food.vipaka = vipaka; changed = True
                if not food.category and category:
                    food.category = category; changed = True
                if (not food.calories or food.calories == 0) and calories:
                    food.calories = calories; changed = True
                if (not food.protein or food.protein == 0) and protein:
                    food.protein = protein; changed = True
                if (not food.carbs or food.carbs == 0) and carbs:
                    food.carbs = carbs; changed = True
                if (not food.fats or food.fats == 0) and fats:
                    food.fats = fats; changed = True

                if changed:
                    updated += 1
                    log.info("  UPDATE  %-35s  → rasa=%s virya=%s guna=%s", food.name, food.rasa, food.virya, food.guna)
            else:
                # Insert new food
                new_food = Food(
                    name=csv_name,
                    category=category,
                    calories=calories,
                    protein=protein,
                    carbs=carbs,
                    fats=fats,
                    rasa=rasa or [],
                    guna=guna or [],
                    virya=virya,
                    vipaka=vipaka,
                    dosha_effect={},
                    contraindications=[],
                )
                db.add(new_food)
                foods_by_name[_normalise_name(csv_name)] = new_food
                inserted += 1
                log.info("  INSERT  %-35s  → rasa=%s virya=%s", csv_name, rasa, virya)

    return updated, inserted


def _enrich_from_kaggle(db, foods_by_name: Dict[str, Food], csv_path: str, dry_run: bool) -> Tuple[int, int]:
    """Secondary enrichment from ayurvedic_food_dishes_dataset_large.csv.
    
    Only uses: Rasa, Virya, Vipaka, Vata/Pitta/Kapha_Recommendation.
    Skips macros (data quality unreliable).
    """
    updated = 0
    inserted = 0

    with open(csv_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            csv_name = row.get("Food_Item", "").strip()
            if not csv_name:
                continue

            # Kaggle uses format "Tikta (Bitter)" — parse the English from parens
            raw_rasa = row.get("Rasa", "").strip()
            raw_virya = row.get("Virya", "").strip()
            raw_vipaka = row.get("Vipaka", "").strip()

            rasa = _parse_kaggle_ayur_field(raw_rasa, RASA_MAP)
            virya_val = _parse_kaggle_ayur_field_single(raw_virya, VIRYA_MAP)
            vipaka_val = _parse_kaggle_ayur_field_single(raw_vipaka, VIPAKA_MAP)

            # Build dosha_effect from Vata/Pitta/Kapha_Recommendation
            dosha_effect: Dict[str, str] = {}
            for dosha_col, dosha_key in [
                ("Vata_Recommendation", "Vata"),
                ("Pitta_Recommendation", "Pitta"),
                ("Kapha_Recommendation", "Kapha"),
            ]:
                rec = (row.get(dosha_col, "") or "").strip().lower()
                if rec == "favor":
                    dosha_effect[dosha_key] = "decrease"
                elif rec == "avoid":
                    dosha_effect[dosha_key] = "increase"
                elif rec == "neutral":
                    dosha_effect[dosha_key] = "moderate"

            food = _find_db_food(foods_by_name, csv_name)

            if food:
                changed = False
                if not food.rasa and rasa:
                    food.rasa = rasa; changed = True
                if not food.virya and virya_val:
                    food.virya = virya_val; changed = True
                if not food.vipaka and vipaka_val:
                    food.vipaka = vipaka_val; changed = True
                if (not food.dosha_effect or food.dosha_effect == {}) and dosha_effect:
                    food.dosha_effect = dosha_effect; changed = True

                if changed:
                    updated += 1
                    log.info("  UPDATE  %-35s  → rasa=%s virya=%s dosha=%s  (kaggle)", food.name, food.rasa, food.virya, food.dosha_effect)
            else:
                # Insert new food  (no macros from kaggle — too unreliable)
                new_food = Food(
                    name=csv_name,
                    category=row.get("Regional_Cuisine", "").strip() or None,
                    rasa=rasa or [],
                    guna=[],
                    virya=virya_val,
                    vipaka=vipaka_val,
                    dosha_effect=dosha_effect,
                    contraindications=[],
                )
                db.add(new_food)
                foods_by_name[_normalise_name(csv_name)] = new_food
                inserted += 1
                log.info("  INSERT  %-35s  → rasa=%s virya=%s dosha=%s  (kaggle)", csv_name, rasa, virya_val, dosha_effect)

    return updated, inserted


def _parse_kaggle_ayur_field(raw: str, lookup: Dict[str, str]) -> List[str]:
    """Handle Kaggle format like 'Tikta (Bitter)' or 'Madhura (Sweet)'."""
    if not raw or raw.strip() == "-":
        return []
    # Try to extract the parenthetical English value first
    match = re.search(r"\(([^)]+)\)", raw)
    if match:
        english = match.group(1).strip().lower()
        if english in lookup:
            return [lookup[english]]
    # Otherwise fall back to Sanskrit prefix
    return _translate_list(raw, lookup)


def _parse_kaggle_ayur_field_single(raw: str, lookup: Dict[str, str]) -> Optional[str]:
    vals = _parse_kaggle_ayur_field(raw, lookup)
    return vals[0] if vals else None


def _safe_float(val) -> Optional[float]:
    try:
        f = float(val)
        return f if f >= 0 else None
    except (TypeError, ValueError):
        return None


# ──────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Enrich food table from Ayurveda datasets")
    parser.add_argument("--dry-run", action="store_true", help="Print changes without committing")
    args = parser.parse_args()

    base = Path(__file__).resolve().parent.parent.parent / "Dataset"
    prototype_csv = base / "ayurveda_food_prototype_110.csv"
    kaggle_csv = base / "smtg from kaggle" / "ayurvedic_food_dishes_dataset_large.csv"

    if not prototype_csv.exists():
        log.error("Prototype CSV not found: %s", prototype_csv)
        sys.exit(1)
    if not kaggle_csv.exists():
        log.warning("Kaggle CSV not found: %s — skipping secondary enrichment", kaggle_csv)

    db = SessionLocal()
    try:
        # Build name → Food lookup
        all_foods = db.query(Food).all()
        foods_by_name: Dict[str, Food] = {_normalise_name(f.name): f for f in all_foods}
        log.info("Loaded %d foods from DB", len(foods_by_name))

        # Phase 1: Prototype (trusted — full Ayurvedic + macros)
        log.info("\n─── Phase 1: ayurveda_food_prototype_110.csv ───")
        p1_updated, p1_inserted = _enrich_from_prototype(db, foods_by_name, str(prototype_csv), args.dry_run)
        log.info("Phase 1 done: %d updated, %d inserted", p1_updated, p1_inserted)

        # Phase 2: Kaggle (secondary — rasa/virya/dosha only)
        if kaggle_csv.exists():
            log.info("\n─── Phase 2: ayurvedic_food_dishes_dataset_large.csv ───")
            p2_updated, p2_inserted = _enrich_from_kaggle(db, foods_by_name, str(kaggle_csv), args.dry_run)
            log.info("Phase 2 done: %d updated, %d inserted", p2_updated, p2_inserted)
        else:
            p2_updated = p2_inserted = 0

        # Flush so coverage counts include newly-added rows
        db.flush()

        # Summary
        all_after = db.query(Food).all()
        total_foods = len(all_after)
        with_rasa = sum(1 for f in all_after if f.rasa)
        with_virya = sum(1 for f in all_after if f.virya)
        with_guna = sum(1 for f in all_after if f.guna)
        with_cal = sum(1 for f in all_after if f.calories and f.calories > 0)

        log.info("\n─── Coverage After Enrichment ───")
        log.info("Total foods:     %d", total_foods)
        log.info("With rasa:       %d (%.0f%%)", with_rasa, 100 * with_rasa / max(total_foods, 1))
        log.info("With virya:      %d (%.0f%%)", with_virya, 100 * with_virya / max(total_foods, 1))
        log.info("With guna:       %d (%.0f%%)", with_guna, 100 * with_guna / max(total_foods, 1))
        log.info("With calories:   %d (%.0f%%)", with_cal, 100 * with_cal / max(total_foods, 1))

        if args.dry_run:
            log.info("\n⚠  DRY RUN — rolling back all changes")
            db.rollback()
        else:
            db.commit()
            log.info("\n✔  All changes committed")

    except Exception:
        db.rollback()
        log.exception("Enrichment failed — rolled back")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()

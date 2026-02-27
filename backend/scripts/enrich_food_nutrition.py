"""
Layer-1 nutrition enrichment for foods table.

Sources (priority):
1) nutrients_csvfile.csv  (compact curated nutrition table)
2) USDA.csv              (macros + micros; we only use macros/fiber)
3) ABBREV_csv.csv        (USDA ABBREV nutrient table)
4) Optional FDC subset   (user-prepared subset CSV)

This script is conservative by default:
- fills ONLY missing nutrition fields (calories/protein/carbs/fats/fiber)
- uses exact/alias matching by default
- optional fuzzy matching via --aggressive-fuzzy

Run from backend/:
  python scripts/enrich_food_nutrition.py --dry-run
  python scripts/enrich_food_nutrition.py
"""

import argparse
import csv
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.models.food import Food

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger("enrich_food_nutrition")


@dataclass
class NutritionRecord:
    name: str
    source: str
    calories: Optional[float] = None
    protein: Optional[float] = None
    carbs: Optional[float] = None
    fats: Optional[float] = None
    fiber: Optional[float] = None


SOURCE_PRIORITY = {
    "IFCT2017": 5,
    "USDA": 4,
    "ABBREV": 3,
    "fdc_subset": 2,
    "nutrients_csvfile": 1,
}

# Shared aliases for matching common variants
NAME_ALIASES: Dict[str, str] = {
    "rice (white, boiled)": "rice",
    "rice (brown)": "brown rice",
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
    "paneer (cottage cheese)": "cottage cheese",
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
    "potato": "white potato",
    "beetroot": "beets",
    "lentils (mixed)": "lentils",
    "okra (bhindi)": "okra",
    "eggplant (brinjal)": "eggplant",
    "bottle gourd (lauki)": "bottle gourd",
    "moong dal (split)": "mung beans",
    "toor dal (arhar)": "pigeon peas",
    "chana (chickpea)": "chickpeas",
    "rajma (kidney bean)": "kidney beans",
    "soybean (cooked)": "soybeans",
}


def _safe_float(value: object) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"na", "nan", "none", "t", "-"}:
        return None
    # remove commas in numeric strings
    text = text.replace(",", "")
    try:
        number = float(text)
    except ValueError:
        return None
    if number < 0:
        return None
    return number


def _normalize_name(name: str) -> str:
    text = name.lower().strip()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = text.replace("w/", "with ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _record_completeness(record: NutritionRecord) -> int:
    return sum(
        1
        for value in (record.calories, record.protein, record.carbs, record.fats, record.fiber)
        if value is not None and value > 0
    )


def _choose_better_record(existing: Optional[NutritionRecord], candidate: NutritionRecord) -> NutritionRecord:
    if existing is None:
        return candidate

    cand_score = (
        _record_completeness(candidate),
        SOURCE_PRIORITY.get(candidate.source, 0),
    )
    exist_score = (
        _record_completeness(existing),
        SOURCE_PRIORITY.get(existing.source, 0),
    )
    return candidate if cand_score > exist_score else existing


def _index_source_record(index: Dict[str, NutritionRecord], record: NutritionRecord):
    key = _normalize_name(record.name)
    if not key:
        return
    index[key] = _choose_better_record(index.get(key), record)


def _load_nutrients_csv(path: Path) -> Dict[str, NutritionRecord]:
    records: Dict[str, NutritionRecord] = {}
    if not path.exists():
        log.warning("Missing %s", path)
        return records

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            name = (row.get("Food") or "").strip()
            if not name:
                continue
            grams = _safe_float(row.get("Grams"))
            # This dataset is serving-based; normalize all nutrition fields to per-100g.
            if not grams or grams <= 0:
                continue

            calories = _safe_float(row.get("Calories"))
            protein = _safe_float(row.get("Protein"))
            carbs = _safe_float(row.get("Carbs"))
            fats = _safe_float(row.get("Fat"))
            fiber = _safe_float(row.get("Fiber"))

            def per_100g(value: Optional[float]) -> Optional[float]:
                if value is None:
                    return None
                return (value / grams) * 100.0

            rec = NutritionRecord(
                name=name,
                source="nutrients_csvfile",
                calories=per_100g(calories),
                protein=per_100g(protein),
                carbs=per_100g(carbs),
                fats=per_100g(fats),
                fiber=per_100g(fiber),
            )
            _index_source_record(records, rec)
    log.info("Loaded %d normalized records from nutrients_csvfile.csv", len(records))
    return records


def _load_usda_csv(path: Path) -> Dict[str, NutritionRecord]:
    records: Dict[str, NutritionRecord] = {}
    if not path.exists():
        log.warning("Missing %s", path)
        return records

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            name = (row.get("Description") or "").strip()
            if not name:
                continue
            rec = NutritionRecord(
                name=name,
                source="USDA",
                calories=_safe_float(row.get("Calories")),
                protein=_safe_float(row.get("Protein")),
                carbs=_safe_float(row.get("Carbohydrate")),
                fats=_safe_float(row.get("TotalFat")),
                fiber=None,
            )
            _index_source_record(records, rec)
    log.info("Loaded %d normalized records from USDA.csv", len(records))
    return records


def _load_abbrev_csv(path: Path) -> Dict[str, NutritionRecord]:
    records: Dict[str, NutritionRecord] = {}
    if not path.exists():
        log.warning("Missing %s", path)
        return records

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            name = (row.get("Shrt_Desc") or "").strip()
            if not name:
                continue
            rec = NutritionRecord(
                name=name,
                source="ABBREV",
                calories=_safe_float(row.get("Energ_Kcal")),
                protein=_safe_float(row.get("Protein_(g)")),
                carbs=_safe_float(row.get("Carbohydrt_(g)")),
                fats=_safe_float(row.get("Lipid_Tot_(g)")),
                fiber=_safe_float(row.get("Fiber_TD_(g)")),
            )
            _index_source_record(records, rec)
    log.info("Loaded %d normalized records from ABBREV_csv.csv", len(records))
    return records


def _load_optional_fdc_subset(path: Optional[Path]) -> Dict[str, NutritionRecord]:
    records: Dict[str, NutritionRecord] = {}
    if not path:
        return records
    if not path.exists():
        log.warning("FDC subset path not found: %s", path)
        return records

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        required = {"name", "calories", "protein", "carbs", "fats", "fiber"}
        if not required.issubset(set(reader.fieldnames or [])):
            log.warning("FDC subset must have columns: %s", sorted(required))
            return records

        for row in reader:
            name = (row.get("name") or "").strip()
            if not name:
                continue
            rec = NutritionRecord(
                name=name,
                source="fdc_subset",
                calories=_safe_float(row.get("calories")),
                protein=_safe_float(row.get("protein")),
                carbs=_safe_float(row.get("carbs")),
                fats=_safe_float(row.get("fats")),
                fiber=_safe_float(row.get("fiber")),
            )
            _index_source_record(records, rec)

    log.info("Loaded %d normalized records from FDC subset", len(records))
    return records


def _load_ifct_csv(path: Path) -> Dict[str, NutritionRecord]:
    """Load IFCT2017 composition table.

    Important mapping notes:
    - enerc appears to be in kJ; convert to kcal for our Food model.
    - protcnt/fatce/choavldf/fibtg are grams per 100g edible portion.
    """
    records: Dict[str, NutritionRecord] = {}
    if not path.exists():
        log.warning("Missing %s", path)
        return records

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            name = (row.get("name") or "").strip()
            if not name:
                continue

            enerc_kj = _safe_float(row.get("enerc"))
            calories = (enerc_kj / 4.184) if enerc_kj is not None else None

            rec = NutritionRecord(
                name=name,
                source="IFCT2017",
                calories=calories,
                protein=_safe_float(row.get("protcnt")),
                carbs=_safe_float(row.get("choavldf")),
                fats=_safe_float(row.get("fatce")),
                fiber=_safe_float(row.get("fibtg")),
            )
            if _record_completeness(rec) == 0:
                continue
            _index_source_record(records, rec)

    log.info("Loaded %d normalized records from IFCT2017", len(records))
    return records


def _load_curated_name_map(path: Path) -> Dict[str, Dict[str, str]]:
    """Load food_name_map.csv → {normalized_db_name: {source: synonym_name}}."""
    mapping: Dict[str, Dict[str, str]] = {}
    if not path.exists():
        log.warning("No curated name map found: %s", path)
        return mapping
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            db_name = _normalize_name(row.get("db_food_name", ""))
            if not db_name:
                continue
            entry: Dict[str, str] = {}
            ifct_syn = (row.get("ifct_synonym") or "").strip()
            usda_syn = (row.get("usda_synonym") or "").strip()
            if ifct_syn:
                entry["IFCT2017"] = _normalize_name(ifct_syn)
            if usda_syn:
                entry["USDA"] = _normalize_name(usda_syn)
                entry["ABBREV"] = _normalize_name(usda_syn)  # USDA synonym also works for ABBREV
            if entry:
                mapping[db_name] = entry
    log.info("Loaded %d curated name mappings from %s", len(mapping), path.name)
    return mapping


def _best_match(
    food_name: str,
    source_indexes: Dict[str, Dict[str, NutritionRecord]],
    aggressive_fuzzy: bool,
    curated_map: Optional[Dict[str, Dict[str, str]]] = None,
) -> Optional[NutritionRecord]:
    target = _normalize_name(food_name)
    if not target:
        return None

    target_alias = NAME_ALIASES.get(target, target)

    # 1) exact / alias exact by source priority
    ordered_sources = ["IFCT2017", "USDA", "ABBREV", "fdc_subset", "nutrients_csvfile"]
    for source in ordered_sources:
        index = source_indexes.get(source, {})
        if target in index:
            return index[target]
        if target_alias in index:
            return index[target_alias]

    # 2) curated name map lookup (safe synonym expansions from food_name_map.csv)
    if curated_map and target in curated_map:
        synonyms = curated_map[target]
        best_rec: Optional[NutritionRecord] = None
        for source in ordered_sources:
            syn = synonyms.get(source)
            if not syn:
                continue
            index = source_indexes.get(source, {})
            if syn in index:
                candidate = index[syn]
                best_rec = _choose_better_record(best_rec, candidate)
        if best_rec:
            log.debug("Curated-map hit: %s → %s [%s]", food_name, best_rec.name, best_rec.source)
            return best_rec

    # 3) optional fuzzy matching (opt-in only)
    if not aggressive_fuzzy:
        return None

    target_token_set = set(target_alias.split())
    if not target_token_set:
        return None

    best: Optional[Tuple[float, NutritionRecord]] = None
    for source in ordered_sources:
        index = source_indexes.get(source, {})
        for key, record in index.items():
            source_tokens = set(key.split())
            if not source_tokens:
                continue

            overlap = len(target_token_set & source_tokens)
            if overlap == 0:
                continue

            # Jaccard-style score + light source prior
            score = overlap / len(target_token_set | source_tokens)
            score += SOURCE_PRIORITY.get(record.source, 0) * 0.01

            if score < 0.55:
                continue

            if best is None or score > best[0]:
                best = (score, record)

    return best[1] if best else None


def _is_missing(value: Optional[float]) -> bool:
    return value is None or value == 0


def main():
    parser = argparse.ArgumentParser(description="Enrich food nutrition fields from dataset CSVs")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes and rollback")
    parser.add_argument(
        "--aggressive-fuzzy",
        action="store_true",
        help="Enable token-overlap fuzzy matching (off by default for safety)",
    )
    parser.add_argument(
        "--fdc-subset",
        type=str,
        default="",
        help="Optional path to pre-extracted FoodData Central subset CSV with columns name,calories,protein,carbs,fats,fiber",
    )
    parser.add_argument(
        "--include-serving-nutrients",
        action="store_true",
        help="Include nutrients_csvfile.csv (serving-based; normalized to per-100g)",
    )
    args = parser.parse_args()

    base = Path(__file__).resolve().parent.parent.parent / "Dataset"
    nutrients_path = base / "nutrients_csvfile.csv"
    usda_path = base / "USDA.csv"
    abbrev_path = base / "ABBREV_csv.csv"
    ifct_path = base / "smtg from kaggle" / "archive (1)" / "ifct2017_compositions.csv"
    fdc_subset_path = Path(args.fdc_subset) if args.fdc_subset else None

    curated_map_path = Path(__file__).resolve().parent.parent / "food_name_map.csv"
    curated_map = _load_curated_name_map(curated_map_path)

    source_indexes: Dict[str, Dict[str, NutritionRecord]] = {
        "IFCT2017": _load_ifct_csv(ifct_path),
        "nutrients_csvfile": _load_nutrients_csv(nutrients_path) if args.include_serving_nutrients else {},
        "USDA": _load_usda_csv(usda_path),
        "ABBREV": _load_abbrev_csv(abbrev_path),
        "fdc_subset": _load_optional_fdc_subset(fdc_subset_path),
    }

    db = SessionLocal()
    try:
        foods = db.query(Food).all()

        before_missing = {
            "calories": sum(1 for f in foods if _is_missing(f.calories)),
            "protein": sum(1 for f in foods if _is_missing(f.protein)),
            "carbs": sum(1 for f in foods if _is_missing(f.carbs)),
            "fats": sum(1 for f in foods if _is_missing(f.fats)),
            "fiber": sum(1 for f in foods if _is_missing(f.fiber)),
        }

        updated = 0
        filled_counts = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0, "fiber": 0}
        source_hits = {"IFCT2017": 0, "nutrients_csvfile": 0, "fdc_subset": 0, "USDA": 0, "ABBREV": 0, "none": 0}

        for food in foods:
            match = _best_match(food.name, source_indexes, args.aggressive_fuzzy, curated_map)
            if not match:
                source_hits["none"] += 1
                continue

            changed = False
            if _is_missing(food.calories) and match.calories is not None:
                food.calories = match.calories
                filled_counts["calories"] += 1
                changed = True
            if _is_missing(food.protein) and match.protein is not None:
                food.protein = match.protein
                filled_counts["protein"] += 1
                changed = True
            if _is_missing(food.carbs) and match.carbs is not None:
                food.carbs = match.carbs
                filled_counts["carbs"] += 1
                changed = True
            if _is_missing(food.fats) and match.fats is not None:
                food.fats = match.fats
                filled_counts["fats"] += 1
                changed = True
            if _is_missing(food.fiber) and match.fiber is not None:
                food.fiber = match.fiber
                filled_counts["fiber"] += 1
                changed = True

            if changed:
                updated += 1
                source_hits[match.source] += 1
                log.info(
                    "UPDATE  %-35s <- %-16s | cal=%s prot=%s carbs=%s fats=%s fiber=%s",
                    food.name,
                    match.source,
                    food.calories,
                    food.protein,
                    food.carbs,
                    food.fats,
                    food.fiber,
                )

        db.flush()
        all_after = db.query(Food).all()
        after_missing = {
            "calories": sum(1 for f in all_after if _is_missing(f.calories)),
            "protein": sum(1 for f in all_after if _is_missing(f.protein)),
            "carbs": sum(1 for f in all_after if _is_missing(f.carbs)),
            "fats": sum(1 for f in all_after if _is_missing(f.fats)),
            "fiber": sum(1 for f in all_after if _is_missing(f.fiber)),
        }

        log.info("\n--- Nutrition Enrichment Summary ---")
        log.info("Foods scanned: %d", len(foods))
        log.info("Foods updated: %d", updated)
        log.info("Source hits: %s", source_hits)
        log.info("Fields filled: %s", filled_counts)
        log.info("Missing before: %s", before_missing)
        log.info("Missing after:  %s", after_missing)

        if args.dry_run:
            log.info("\nDRY RUN: rolling back changes")
            db.rollback()
        else:
            db.commit()
            log.info("\nCommitted nutrition enrichment changes")

    except Exception:
        db.rollback()
        log.exception("Nutrition enrichment failed — rolled back")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()

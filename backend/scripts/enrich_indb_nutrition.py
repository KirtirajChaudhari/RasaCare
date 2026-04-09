#!/usr/bin/env python3
"""
Enrich foods with Indian Nutrient Databank (INDB) nutrition.

Reads:
  - Dataset/Indian-Nutrient-Databank-INDB--main/INDB.xlsx
    sheet: Nutrient Data
  - Dataset/Indian-Nutrient-Databank-INDB--main/recipes.xlsx

Updates matched Food rows with:
  - fiber (if null/0)
  - sodium_mg, potassium_mg, phosphorus_mg, calcium_mg, iron_mg

If the clinical nutrient columns do not exist, the script stops with a
clear message so the Alembic migration can be applied first.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
from sqlalchemy import inspect

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import SessionLocal, engine
from app.models.food import Food

INDB_DIR = PROJECT_ROOT / "Dataset" / "Indian-Nutrient-Databank-INDB--main"
INDB_XLSX = INDB_DIR / "INDB.xlsx"
RECIPES_XLSX = INDB_DIR / "recipes.xlsx"

NUMERIC_COLUMNS = ["fiber", "sodium_mg", "potassium_mg", "phosphorus_mg", "calcium_mg", "iron_mg"]
SOURCE_COLUMN_MAP = {
    "fiber": ["fibre_g", "fiber_g"],
    "sodium_mg": ["sodium_mg", "sodium"],
    "potassium_mg": ["potassium_mg", "potassium"],
    "phosphorus_mg": ["phosphorus_mg", "phosphorus"],
    "calcium_mg": ["calcium_mg", "calcium"],
    "iron_mg": ["iron_mg", "iron"],
}


def _norm(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"\s*\([^)]*\)", "", text)
    text = re.sub(r"[^a-z0-9\s\-/]", " ", text)
    return " ".join(text.split())


def _similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, _norm(left), _norm(right)).ratio()


def _best_match(name: str, candidates: list[str], threshold: float = 0.75) -> str | None:
    best_name = None
    best_score = 0.0
    for candidate in candidates:
        score = _similarity(name, candidate)
        if score > best_score:
            best_score = score
            best_name = candidate
    return best_name if best_score >= threshold else None


def _pick_value(row: pd.Series, candidates: list[str]) -> float | None:
    for col in candidates:
        if col not in row.index:
            continue
        value = pd.to_numeric(row.get(col), errors="coerce")
        if pd.notna(value):
            return float(value)
    return None


def _column_exists(column_name: str) -> bool:
    inspector = inspect(engine)
    return column_name in {column["name"] for column in inspector.get_columns("foods")}


def _find_name_column(frame: pd.DataFrame) -> str:
    for candidate in ("food_name", "Food_Name", "Food Item", "food item", "name", "Item", "item"):
        if candidate in frame.columns:
            return candidate
    raise KeyError(f"No food-name column found. Available columns: {list(frame.columns)}")


def _load_food_frame(path: Path, sheet_name: str | None = None) -> pd.DataFrame:
    if sheet_name:
        return pd.read_excel(path, sheet_name=sheet_name)
    return pd.read_excel(path)


def _load_recipe_frames(path: Path) -> list[pd.DataFrame]:
    try:
        xls = pd.ExcelFile(path)
    except Exception:
        return []

    frames: list[pd.DataFrame] = []
    for sheet_name in xls.sheet_names:
        try:
            frames.append(pd.read_excel(path, sheet_name=sheet_name))
        except Exception:
            continue
    return frames


@dataclass
class MatchStats:
    matched: int = 0
    enriched: int = 0
    not_found: int = 0


def _match_and_update(db, frame: pd.DataFrame, food_names: list[str], stats: MatchStats, source_label: str) -> None:
    name_column = _find_name_column(frame)

    for _, row in frame.iterrows():
        source_name = str(row.get(name_column, "")).strip()
        if not source_name:
            continue

        matched_name = _best_match(source_name, food_names, threshold=0.75)
        if not matched_name:
            stats.not_found += 1
            continue

        food = db.query(Food).filter(Food.name == matched_name).first()
        if not food:
            stats.not_found += 1
            continue

        changed = False
        if (food.fiber is None or food.fiber == 0) and "fiber" in NUMERIC_COLUMNS:
            fiber_val = _pick_value(row, SOURCE_COLUMN_MAP["fiber"])
            if fiber_val is not None:
                food.fiber = fiber_val
                changed = True

        for target_column in ("sodium_mg", "potassium_mg", "phosphorus_mg", "calcium_mg", "iron_mg"):
            current_value = getattr(food, target_column, None)
            if current_value not in (None, 0, 0.0):
                continue
            source_value = _pick_value(row, SOURCE_COLUMN_MAP[target_column])
            if source_value is None:
                continue
            setattr(food, target_column, source_value)
            changed = True

        if changed:
            stats.enriched += 1
            food_name_note = f"{source_label}: {source_name} -> {matched_name}"
            existing_notes = getattr(food, "enrichment_notes", None)
            if hasattr(food, "enrichment_notes"):
                notes = existing_notes or ""
                if food_name_note not in notes:
                    food.enrichment_notes = (notes + " | " + food_name_note).strip(" |") if notes else food_name_note

        stats.matched += 1


def main() -> None:
    missing = [column for column in ("sodium_mg", "potassium_mg", "phosphorus_mg", "calcium_mg", "iron_mg") if not _column_exists(column)]
    if missing:
        raise RuntimeError(
            "Missing clinical nutrient columns: " + ", ".join(missing) + ". Apply backend/alembic/versions/a1b2c3d4e5f6_add_clinical_nutrients.py first."
        )

    if not INDB_XLSX.exists():
        raise FileNotFoundError(f"Missing INDB workbook: {INDB_XLSX}")

    nutrient_df = _load_food_frame(INDB_XLSX, sheet_name="Nutrient Data")
    recipe_frames = _load_recipe_frames(RECIPES_XLSX) if RECIPES_XLSX.exists() else []

    db = SessionLocal()
    try:
        food_names = [food.name for food in db.query(Food).all() if food.name]
        stats = MatchStats()

        _match_and_update(db, nutrient_df, food_names, stats, "INDB Nutrient Data")
        for recipe_frame in recipe_frames:
            if recipe_frame.empty:
                continue
            _match_and_update(db, recipe_frame, food_names, stats, "INDB Recipes")

        db.commit()

        total_foods = len(food_names)
        print(f"Matched foods: {stats.matched}")
        print(f"Foods enriched: {stats.enriched}")
        print(f"Foods not found: {stats.not_found}")
        print(f"Coverage: {stats.enriched}/{total_foods} foods received nutrient updates")

        enriched_count = sum(1 for food in db.query(Food).all() if any(getattr(food, column, None) not in (None, 0, 0.0) for column in NUMERIC_COLUMNS))
        print(f"Foods with nutrient data after update: {enriched_count}")

    finally:
        db.close()


if __name__ == "__main__":
    main()

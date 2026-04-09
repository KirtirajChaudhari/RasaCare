#!/usr/bin/env python3
"""
Load and merge ayurvedic_food_dishes_dataset_large.csv into project knowledge stores.

Actions:
1. Fuzzy-match dataset foods against existing DB foods.
2. Update backend/data/dosha_food_rules.csv from dosha recommendation columns.
3. Update backend/data/ayurvedic_properties.csv from rasa/virya/vipaka columns.
4. Update backend/data/pathya_apathya_rules.csv from dosha recommendations.
5. Insert unmatched Indian foods with complete nutrition into DB.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import SessionLocal
from app.models.food import Food

DATASET_CSV = PROJECT_ROOT / "Dataset" / "ayurvedic_food_dishes_dataset_large.csv"
DOSHA_RULES_CSV = BACKEND_ROOT / "data" / "dosha_food_rules.csv"
AYUR_PROPS_CSV = BACKEND_ROOT / "data" / "ayurvedic_properties.csv"
PATHYA_CSV = BACKEND_ROOT / "data" / "pathya_apathya_rules.csv"


def _norm(value: str) -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"\s*\([^)]*\)", "", value)
    value = re.sub(r"[^a-z0-9\s\-]", " ", value)
    return " ".join(value.split())


ALIASES = {
    "lauki": "bottle gourd",
    "ghia": "bottle gourd",
    "dudhi": "bottle gourd",
    "padval": "snake gourd",
    "dodka": "ridge gourd",
    "karela": "bitter gourd",
    "palak": "spinach",
    "methi": "fenugreek leaves",
    "amla": "amla",
    "anar": "pomegranate",
    "dalimb": "pomegranate",
    "amrud": "guava",
    "peru": "guava",
}


def _canon(name: str) -> str:
    n = _norm(name)
    return ALIASES.get(n, n)


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, _canon(a), _canon(b)).ratio()


def _best_match(name: str, candidates: list[str], threshold: float = 0.82) -> str | None:
    best_name = None
    best_score = 0.0
    for c in candidates:
        s = _sim(name, c)
        if s > best_score:
            best_score = s
            best_name = c
    if best_score >= threshold:
        return best_name
    return None


def _parse_rasa(text: str) -> str:
    t = (text or "").strip()
    t = re.sub(r"\s*\([^)]*\)", "", t)
    t = t.replace("/", ",")
    return " ".join(t.split())


def _map_virya(text: str) -> str:
    t = _norm(text)
    if "ushna" in t or "hot" in t or "heating" in t:
        return "Heating"
    if "sheeta" in t or "cold" in t or "cooling" in t:
        return "Cooling"
    return (text or "").strip().title()


def _map_vipaka(text: str) -> str:
    t = _norm(text)
    if "madhura" in t or "sweet" in t:
        return "Sweet"
    if "amla" in t or "sour" in t:
        return "Sour"
    if "katu" in t or "pungent" in t:
        return "Pungent"
    return (text or "").strip().title()


def _load_pathya_records(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    comment_lines: list[str] = []
    records: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        lines = f.readlines()

    body_lines = []
    for ln in lines:
        if ln.startswith("#"):
            comment_lines.append(ln.rstrip("\n"))
        elif ln.strip():
            body_lines.append(ln)

    if body_lines:
        reader = csv.DictReader(body_lines)
        for row in reader:
            records.append({
                "Dosha": (row.get("Dosha") or "").strip(),
                "FoodPattern": (row.get("FoodPattern") or "").strip(),
                "Classification": (row.get("Classification") or "").strip(),
                "Reason": (row.get("Reason") or "").strip(),
            })
    return comment_lines, records


@dataclass
class Counters:
    matched: int = 0
    inserted: int = 0
    skipped: int = 0


def main() -> None:
    if not DATASET_CSV.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_CSV}")

    df = pd.read_csv(DATASET_CSV, encoding="utf-8", encoding_errors="replace")

    db = SessionLocal()
    try:
        foods = db.query(Food).all()
        by_name = {f.name: f for f in foods if f.name}
        food_names = list(by_name.keys())

        # Load existing CSV stores.
        dosha_rows = list(csv.DictReader(DOSHA_RULES_CSV.open("r", encoding="utf-8", newline="")))
        ayur_rows = list(csv.DictReader(AYUR_PROPS_CSV.open("r", encoding="utf-8", newline="")))
        pathya_comments, pathya_rows = _load_pathya_records(PATHYA_CSV)

        dosha_seen = {(r.get("Dosha", "").strip(), _norm(r.get("Item", "").strip()), r.get("Effect", "").strip()) for r in dosha_rows}
        ayur_index = {_norm(r.get("item", "")): r for r in ayur_rows}
        pathya_seen = {
            (
                r.get("Dosha", "").strip(),
                _norm(r.get("FoodPattern", "")),
                r.get("Classification", "").strip(),
            )
            for r in pathya_rows
        }

        counters = Counters()

        dosha_cols = [
            ("Vata", "Vata_Recommendation"),
            ("Pitta", "Pitta_Recommendation"),
            ("Kapha", "Kapha_Recommendation"),
        ]

        effect_map = {
            "favor": "Pacifies",
            "favour": "Pacifies",
            "avoid": "Aggravates",
            "neutral": "Neutral",
            "moderate": "Moderate",
        }

        for _, row in df.iterrows():
            raw_food_name = str(row.get("Food_Item", "")).strip()
            if not raw_food_name:
                counters.skipped += 1
                continue

            matched_name = _best_match(raw_food_name, food_names, threshold=0.82)
            target_name = matched_name or raw_food_name
            if matched_name:
                counters.matched += 1

            # Update ayurvedic properties row.
            rasa = _parse_rasa(str(row.get("Rasa", "")))
            virya = _map_virya(str(row.get("Virya", "")))
            vipaka = _map_vipaka(str(row.get("Vipaka", "")))
            key = _norm(target_name)
            if key in ayur_index:
                existing = ayur_index[key]
                if rasa and not (existing.get("rasa") or "").strip():
                    existing["rasa"] = rasa
                if virya and not (existing.get("virya") or "").strip():
                    existing["virya"] = virya
                if vipaka and not (existing.get("vipaka") or "").strip():
                    existing["vipaka"] = vipaka
            else:
                ayur_rows.append({"item": target_name, "rasa": rasa, "virya": virya, "vipaka": vipaka})
                ayur_index[key] = ayur_rows[-1]

            # Update dosha and pathya/apathya rule stores.
            for dosha, col in dosha_cols:
                rec_raw = str(row.get(col, "")).strip().lower()
                if not rec_raw:
                    continue
                effect = effect_map.get(rec_raw)
                if not effect:
                    continue

                d_key = (dosha, _norm(target_name), effect)
                if d_key not in dosha_seen:
                    dosha_rows.append({
                        "Dosha": dosha,
                        "Category": "Dish",
                        "Item": target_name,
                        "Effect": effect,
                    })
                    dosha_seen.add(d_key)

                cls = "Pathya" if effect in {"Pacifies", "Moderate", "Neutral"} else "Apathya"
                p_key = (dosha, _norm(target_name), cls)
                if p_key not in pathya_seen:
                    pathya_rows.append({
                        "Dosha": dosha,
                        "FoodPattern": target_name,
                        "Classification": cls,
                        "Reason": f"From large dishes dataset ({dosha} recommendation: {rec_raw})",
                    })
                    pathya_seen.add(p_key)

            # Insert unmatched foods into DB if Indian + complete nutrition.
            if not matched_name:
                cuisine = str(row.get("Regional_Cuisine", "")).strip().lower()
                is_indian = "indian" in cuisine
                cal = pd.to_numeric(row.get("Calories"), errors="coerce")
                prot = pd.to_numeric(row.get("Protein_g"), errors="coerce")
                carbs = pd.to_numeric(row.get("Carbs_g"), errors="coerce")
                fat = pd.to_numeric(row.get("Fat_g"), errors="coerce")
                complete_nutrition = all(pd.notna(v) for v in [cal, prot, carbs, fat])
                if is_indian and complete_nutrition:
                    f = Food(
                        name=target_name,
                        category="Dish",
                        calories=float(cal),
                        protein=float(prot),
                        carbs=float(carbs),
                        fats=float(fat),
                        rasa=[x.strip() for x in rasa.split(",") if x.strip()] if rasa else [],
                        virya=virya or None,
                        vipaka=vipaka or None,
                        dosha_effect={},
                        contraindications=[],
                    )
                    db.add(f)
                    food_names.append(target_name)
                    counters.inserted += 1
                else:
                    counters.skipped += 1

        db.commit()

        # Write merged dosha rules.
        with DOSHA_RULES_CSV.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["Dosha", "Category", "Item", "Effect"])
            writer.writeheader()
            for r in sorted(dosha_rows, key=lambda x: (x.get("Dosha", ""), x.get("Item", ""), x.get("Effect", ""))):
                writer.writerow(r)

        # Write merged ayurvedic properties.
        with AYUR_PROPS_CSV.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["item", "rasa", "virya", "vipaka"])
            writer.writeheader()
            for r in sorted(ayur_rows, key=lambda x: x.get("item", "")):
                writer.writerow(r)

        # Write merged pathya rules while preserving existing comment header block.
        with PATHYA_CSV.open("w", encoding="utf-8", newline="") as f:
            if pathya_comments:
                f.write("\n".join(pathya_comments) + "\n\n")
            writer = csv.DictWriter(f, fieldnames=["Dosha", "FoodPattern", "Classification", "Reason"])
            writer.writeheader()
            for r in sorted(pathya_rows, key=lambda x: (x.get("Dosha", ""), x.get("FoodPattern", ""), x.get("Classification", ""))):
                writer.writerow(r)

        print(f"X foods matched: {counters.matched}")
        print(f"Y foods inserted: {counters.inserted}")
        print(f"Z foods skipped: {counters.skipped}")
        print(f"dosha_food_rules.csv rows: {len(dosha_rows)}")
        print(f"ayurvedic_properties.csv rows: {len(ayur_rows)}")
        print(f"pathya_apathya_rules.csv rows: {len(pathya_rows)}")

    finally:
        db.close()


if __name__ == "__main__":
    main()

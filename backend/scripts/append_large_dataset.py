#!/usr/bin/env python3
"""
Append-only loader for ayurvedic_food_dishes_dataset_large.csv + herb.json.
Does NOT rewrite or truncate existing CSVs — only adds new rows.

Updates:
  - backend/data/ayurvedic_properties.csv  (rasa/virya/vipaka)
  - backend/data/dosha_food_rules.csv       (Pacifies/Aggravates/Neutral per dosha)
  - backend/data/pathya_apathya_rules.csv   (Pathya/Apathya per dosha)
"""

from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT    = BACKEND.parent
DATA    = BACKEND / "data"
LARGE_CSV = ROOT / "Dataset" / "ayurvedic_food_dishes_dataset_large.csv"
HERB_JSON = ROOT / "Dataset" / "herb-database-main" / "herb-database-main" / "herb.json"

RASA_MAP = {
    "tikta (bitter)": "Bitter", "madhura (sweet)": "Sweet", "amla (sour)": "Sour",
    "lavana (salty)": "Salty", "katu (pungent)": "Pungent",
    "kashaya (astringent)": "Astringent",
    "tikta": "Bitter", "madhura": "Sweet", "amla": "Sour",
    "lavana": "Salty", "katu": "Pungent", "kashaya": "Astringent",
}
VIRYA_MAP = {
    "ushna (hot)": "Hot", "sheeta (cold)": "Cold",
    "ushna": "Hot", "sheeta": "Cold", "shita": "Cold", "shita (cold)": "Cold",
}
VIPAKA_MAP = {
    "madhura (sweet)": "Sweet", "amla (sour)": "Sour", "katu (pungent)": "Pungent",
    "madhura": "Sweet", "amla": "Sour", "katu": "Pungent",
}


# ──────────────────────────────────────────────────────────────────────────────
# 1. Load large food dataset
# ──────────────────────────────────────────────────────────────────────────────

def load_large_dataset() -> list[dict]:
    raw = LARGE_CSV.read_bytes().decode("utf-8", errors="replace")
    return list(csv.DictReader(io.StringIO(raw)))


# ──────────────────────────────────────────────────────────────────────────────
# 2. ayurvedic_properties.csv
# ──────────────────────────────────────────────────────────────────────────────

def update_ayurvedic_properties(rows: list[dict]) -> None:
    path = DATA / "ayurvedic_properties.csv"
    existing = list(csv.DictReader(open(path, encoding="utf-8")))
    idx = {r["item"].strip().lower(): r for r in existing}
    added = updated = 0

    for row in rows:
        name = row.get("Food_Item", "").strip()
        if not name:
            continue
        rasa   = RASA_MAP.get(row.get("Rasa",   "").strip().lower(), row.get("Rasa",   "").strip())
        virya  = VIRYA_MAP.get(row.get("Virya",  "").strip().lower(), row.get("Virya",  "").strip())
        vipaka = VIPAKA_MAP.get(row.get("Vipaka","").strip().lower(), row.get("Vipaka","").strip())
        key = name.lower()
        if key in idx:
            old = idx[key]
            changed = False
            if rasa   and not old.get("rasa"):   old["rasa"]   = rasa;   changed = True
            if virya  and not old.get("virya"):  old["virya"]  = virya;  changed = True
            if vipaka and not old.get("vipaka"): old["vipaka"] = vipaka; changed = True
            if changed:
                updated += 1
        else:
            nr = {"item": name, "rasa": rasa, "virya": virya, "vipaka": vipaka}
            existing.append(nr)
            idx[key] = nr
            added += 1

    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item", "rasa", "virya", "vipaka"])
        w.writeheader()
        w.writerows(existing)

    print(f"  ayurvedic_properties.csv: +{added} new, {updated} updated  -> {len(existing)} total")


# ──────────────────────────────────────────────────────────────────────────────
# 3. dosha_food_rules.csv
# ──────────────────────────────────────────────────────────────────────────────

def update_dosha_rules(rows: list[dict], herb_rows: list[dict]) -> None:
    path = DATA / "dosha_food_rules.csv"
    existing = list(csv.DictReader(open(path, encoding="utf-8")))
    seen: set[tuple] = set()
    for r in existing:
        seen.add((r.get("Dosha","").strip(), r.get("Item","").strip().lower(), r.get("Effect","").strip()))

    EFFECT_MAP = {"favor": "Pacifies", "avoid": "Aggravates", "neutral": "Neutral"}
    new_rows: list[dict] = []

    # From large food dataset
    for row in rows:
        name = row.get("Food_Item", "").strip()
        if not name:
            continue
        for dosha in ("Vata", "Pitta", "Kapha"):
            rec = row.get(f"{dosha}_Recommendation", "").strip().lower()
            effect = EFFECT_MAP.get(rec)
            if not effect:
                continue
            key = (dosha, name.lower(), effect)
            if key not in seen:
                new_rows.append({"Dosha": dosha, "Category": "Indian Dish", "Item": name, "Effect": effect})
                seen.add(key)

    # From herb.json
    for herb in herb_rows:
        name = (herb.get("name") or "").strip()
        if not name:
            continue
        for dosha in ("Vata", "Pitta", "Kapha"):
            if dosha in (herb.get("pacify") or []):
                effect = "Pacifies"
            elif dosha in (herb.get("aggravate") or []):
                effect = "Aggravates"
            else:
                effect = "Neutral"
            key = (dosha, name.lower(), effect)
            if key not in seen:
                new_rows.append({"Dosha": dosha, "Category": "Herb", "Item": name, "Effect": effect})
                seen.add(key)

    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Dosha", "Category", "Item", "Effect"])
        w.writerows(new_rows)

    print(f"  dosha_food_rules.csv: +{len(new_rows)} new rows  -> {len(existing)+len(new_rows)} total")


# ──────────────────────────────────────────────────────────────────────────────
# 4. pathya_apathya_rules.csv
# ──────────────────────────────────────────────────────────────────────────────

def update_pathya_rules(rows: list[dict], herb_rows: list[dict]) -> None:
    path = DATA / "pathya_apathya_rules.csv"
    existing = list(csv.DictReader(open(path, encoding="utf-8")))
    seen: set[tuple] = set()
    for r in existing:
        seen.add((r.get("Dosha","").strip(), r.get("FoodPattern","").strip().lower(), r.get("Classification","").strip()))

    PA_MAP = {"favor": "Pathya", "avoid": "Apathya"}
    fieldnames = ["condition", "Dosha", "FoodPattern", "Classification", "Reason", "Source"]
    new_rows: list[dict] = []

    # From large food dataset (Neutral → skip, only Favor/Avoid)
    for row in rows:
        name = row.get("Food_Item", "").strip()
        if not name:
            continue
        for dosha in ("Vata", "Pitta", "Kapha"):
            rec = row.get(f"{dosha}_Recommendation", "").strip().lower()
            cls = PA_MAP.get(rec)
            if not cls:
                continue
            key = (dosha, name.lower(), cls)
            if key not in seen:
                new_rows.append({
                    "condition":       f"{dosha.upper()}_GENERAL",
                    "Dosha":           dosha,
                    "FoodPattern":     name,
                    "Classification":  cls,
                    "Reason":          f"Large dataset: {dosha} recommendation={rec.title()}",
                    "Source":          "ayurvedic_food_dishes_dataset_large.csv",
                })
                seen.add(key)

    # From herb.json
    for herb in herb_rows:
        name = (herb.get("name") or "").strip()
        if not name:
            continue
        for dosha in ("Vata", "Pitta", "Kapha"):
            if dosha in (herb.get("pacify") or []):
                cls = "Pathya"
            elif dosha in (herb.get("aggravate") or []):
                cls = "Apathya"
            else:
                continue
            key = (dosha, name.lower(), cls)
            if key not in seen:
                new_rows.append({
                    "condition":       f"{dosha.upper()}_GENERAL",
                    "Dosha":           dosha,
                    "FoodPattern":     name,
                    "Classification":  cls,
                    "Reason":          f"Herb database: {dosha} {'pacified' if cls=='Pathya' else 'aggravated'}",
                    "Source":          "herb.json",
                })
                seen.add(key)

    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writerows(new_rows)

    print(f"  pathya_apathya_rules.csv: +{len(new_rows)} new rows  -> {len(existing)+len(new_rows)} total")


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
    print("=" * 60)
    print("append_large_dataset.py")
    print("=" * 60)

    if not LARGE_CSV.exists():
        print(f"ERROR: {LARGE_CSV} not found")
        sys.exit(1)

    food_rows = load_large_dataset()
    print(f"Loaded {len(food_rows)} rows from large food dataset")

    herb_rows: list[dict] = []
    if HERB_JSON.exists():
        herb_rows = json.loads(HERB_JSON.read_text(encoding="utf-8"))
        print(f"Loaded {len(herb_rows)} herbs from herb.json")
    else:
        print("herb.json not found, skipping herbs")

    print("\nUpdating CSVs …")
    update_ayurvedic_properties(food_rows)
    update_dosha_rules(food_rows, herb_rows)
    update_pathya_rules(food_rows, herb_rows)

    print("\n" + "=" * 60)
    print("Final CSV row counts:")
    for fname in ["ayurvedic_properties.csv", "dosha_food_rules.csv", "pathya_apathya_rules.csv"]:
        p = DATA / fname
        if p.exists():
            count = sum(1 for _ in open(p)) - 1
            print(f"  {fname}: {count} rows")
    print("=" * 60)


if __name__ == "__main__":
    main()

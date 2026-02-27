#!/usr/bin/env python3
"""One-shot script: clean food_name_map.csv then delete self."""
import csv, os, sys
from pathlib import Path

MAP_PATH = Path(__file__).resolve().parent.parent / "food_name_map.csv"

# Bad matches to remove entirely
REMOVE = {
    "Agave Nectar",        # matched GUAVA NECTAR (wrong)
    "Vegetable Korma",     # matched VEGETABLE OIL (wrong)
    "Amla Juice",          # matched ACEROLA JUICE (wrong)
    "Karela Juice",        # matched PRUNE JUICE (wrong)
    "Peanut Oil",          # matched PEANUT FLOUR (wrong)
    "green beans",         # matched BEET GREENS (wrong)
    "Kidney Beans",        # matched WINGED BEAN (wrong)
    "avocado oil",         # matched avocado fruit (fruit != oil)
    "White Chocolate",     # matched DARK chocolate (wrong)
    "Eggs",                # matched scrambled frozen mixture (wrong)
    "cheese",              # matched BLUE only (too specific)
}

# Fix specific synonym fields
FIXES = {
    "mustard": {"ifct_synonym": ""},       # mustard oil != mustard condiment; keep USDA
    "Sunflower Oil": {"usda_synonym": ""},  # USDA is sunflower seed flour, not oil; keep IFCT
}

# Manual additions that fuzzy matching missed
MANUAL = [
    {"db_food_name": "Kidney Beans", "ifct_synonym": "Rajma, red", "usda_synonym": "", "confidence": "0.950", "notes": "[MANUAL]"},
    {"db_food_name": "Eggs", "ifct_synonym": "Hen egg, whole", "usda_synonym": "EGG,WHL,RAW,FRSH", "confidence": "0.950", "notes": "[MANUAL]"},
    {"db_food_name": "green beans", "ifct_synonym": "French bean, tender", "usda_synonym": "BEANS,SNAP,GRN,RAW", "confidence": "0.950", "notes": "[MANUAL]"},
    {"db_food_name": "White Chocolate", "ifct_synonym": "", "usda_synonym": "", "confidence": "0.000", "notes": "[NO-MATCH]"},
    {"db_food_name": "Peanut Oil", "ifct_synonym": "Groundnut oil", "usda_synonym": "OIL,PEANUT,SALAD OR COOKING", "confidence": "0.950", "notes": "[MANUAL]"},
    {"db_food_name": "avocado oil", "ifct_synonym": "", "usda_synonym": "OIL,AVOCADO", "confidence": "0.900", "notes": "[MANUAL]"},
    {"db_food_name": "cheese", "ifct_synonym": "Cheese, processed, cheddar", "usda_synonym": "CHEESE,CHEDDAR", "confidence": "0.900", "notes": "[MANUAL]"},
]

rows = list(csv.DictReader(MAP_PATH.open("r", encoding="utf-8")))
before = len(rows)

# Apply removals and fixes
cleaned = []
for row in rows:
    name = row["db_food_name"]
    if name in REMOVE:
        continue
    if name in FIXES:
        for k, v in FIXES[name].items():
            row[k] = v
    if not row.get("ifct_synonym") and not row.get("usda_synonym"):
        continue
    cleaned.append(row)

# Add manual entries
cleaned.extend([m for m in MANUAL if m.get("ifct_synonym") or m.get("usda_synonym")])

# Deduplicate by db_food_name (keep last = manual overrides)
seen = {}
for row in cleaned:
    seen[row["db_food_name"]] = row
cleaned = sorted(seen.values(), key=lambda r: -float(r.get("confidence", 0)))

fieldnames = ["db_food_name", "ifct_synonym", "usda_synonym", "confidence", "notes"]
with MAP_PATH.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for row in cleaned:
        writer.writerow({k: row.get(k, "") for k in fieldnames})

print(f"Before: {before}  After: {len(cleaned)}  Removed: {before - len(cleaned) + len(MANUAL)}")
for r in cleaned:
    src = "IFCT" if r.get("ifct_synonym") else "USDA"
    syn = r.get("ifct_synonym") or r.get("usda_synonym")
    print(f"  {r['db_food_name']:25s} -> {syn[:55]:55s} [{src}] {r.get('notes','')}")

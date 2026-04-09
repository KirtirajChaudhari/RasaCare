"""
fix_pathya_contradictions.py
=============================
The large Ayurvedic food dataset introduced incorrect Apathya rules
(e.g., Ghee=Apathya for Vata, Cardamom=Apathya for Vata) that directly
contradict classical Ayurvedic texts. These tie-cancel the correct Pathya
rules, leaving the engine returning None instead of Pathya.

Strategy:
  For every (Dosha, FoodPattern_lower) pair that has BOTH a Pathya and an
  Apathya rule, check if any Apathya rule's Source contains the large
  dataset. If yes, and the Pathya side has a classical/seed source, remove
  the large-dataset Apathya rule.

Also removes known impossible pairs listed explicitly below.

Run:  python backend/scripts/fix_pathya_contradictions.py
"""

import csv
import io
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "pathya_apathya_rules.csv"

# Large dataset source marker
LARGE_DS = "ayurvedic_food_dishes_dataset_large.csv"
CLASSICAL_SOURCES = {"Existing Seed", "Dr. Joshi structured rules",
                     "Vasant Lad / Charaka Samhita classical rules"}

# Hard-coded list of known incorrect rows to drop:
# (Dosha, FoodPattern_lower, Classification)  ← the WRONG row
KNOWN_BAD = {
    # Ghee is ALWAYS Pathya for Vata in classical Ayurveda
    ("Vata",  "ghee",      "Apathya"),
    # Cardamom pacifies Vata — never Apathya for Vata
    ("Vata",  "cardamom",  "Apathya"),
    # Oats are Pathya for Vata (warm, moist)
    ("Vata",  "oats",      "Apathya"),
    # Radish is Pathya for Kapha (Ruksha-Katu)
    ("Kapha", "radish",    "Apathya"),
    # Tomato is mildly Apathya for Pitta only — not Pathya
    ("Pitta", "tomato",    "Pathya"),
    # Garlic is hot/pungent — Apathya for Pitta
    ("Pitta", "garlic",    "Pathya"),
    # Ginger is Pathya for Kapha (Agni-deepana)
    ("Kapha", "ginger",    "Apathya"),
    # Cumin is warm digestive — Pathya for Vata
    ("Vata",  "cumin",     "Apathya"),
    # Turmeric is tridoshic Pathya
    ("Vata",  "turmeric",  "Apathya"),
    ("Pitta", "turmeric",  "Apathya"),
    # Coriander is tridoshic Pathya
    ("Vata",  "coriander", "Apathya"),
    ("Pitta", "coriander", "Apathya"),
    # Fennel is Pathya for Vata and Pitta
    ("Vata",  "fennel",    "Apathya"),
    ("Pitta", "fennel",    "Apathya"),
    # Pomegranate is tridoshic Pathya
    ("Vata",  "pomegranate", "Apathya"),
    ("Pitta", "pomegranate", "Apathya"),
    ("Kapha", "pomegranate", "Apathya"),
    # Amla is tridoshic Pathya
    ("Vata",  "amla",      "Apathya"),
    ("Pitta", "amla",      "Apathya"),
    # Moong dal is tridoshic Pathya
    ("Vata",  "moong dal", "Apathya"),
    ("Pitta", "moong dal", "Apathya"),
    ("Kapha", "moong dal", "Apathya"),
    # Coconut water is tridoshic Pathya
    ("Vata",  "coconut water", "Apathya"),
    ("Pitta", "coconut water", "Apathya"),
    # Buttermilk is Pathya for all doshas (diluted warm)
    ("Vata",  "buttermilk", "Apathya"),
    ("Pitta", "buttermilk", "Apathya"),
    ("Kapha", "buttermilk", "Apathya"),
    # Saffron is tridoshic Pathya
    ("Vata",  "saffron",   "Apathya"),
    ("Pitta", "saffron",   "Apathya"),
    # Sesame seeds are Pathya for Vata
    ("Vata",  "sesame seeds", "Apathya"),
    ("Vata",  "sesame",    "Apathya"),
    # Buckwheat is Pathya for Vata and Kapha
    ("Vata",  "buckwheat", "Apathya"),
    # Fenugreek is Pathya for Vata and Kapha
    ("Vata",  "fenugreek", "Apathya"),
    # Ginger is universal Agni deepana — Pathya for Vata
    ("Vata",  "ginger",    "Apathya"),
    # Bitter gourd is Kapha-Pitta Pathya
    ("Kapha", "bitter gourd", "Apathya"),
    ("Pitta", "bitter gourd", "Apathya"),
    # Bottle gourd is Pathya for all
    ("Vata",  "bottle gourd", "Apathya"),
    ("Pitta", "bottle gourd", "Apathya"),
    # Asparagus is Pathya for all
    ("Vata",  "asparagus", "Apathya"),
    ("Pitta", "asparagus", "Apathya"),
    ("Kapha", "asparagus", "Apathya"),
}


def normalize(s: str) -> str:
    return " ".join((s or "").strip().lower().split())


def main():
    with DATA_PATH.open("r", encoding="utf-8", newline="") as f:
        content = f.read()

    lines = [l for l in content.splitlines() if not l.strip().startswith("#") and l.strip()]
    reader = csv.DictReader(io.StringIO("\n".join(lines)))
    fieldnames = reader.fieldnames
    rows = list(reader)

    print(f"Rows before cleanup: {len(rows)}")

    kept = []
    removed = 0
    for row in rows:
        dosha = row.get("Dosha", "").strip()
        pattern = normalize(row.get("FoodPattern", ""))
        cls = row.get("Classification", "").strip()
        source = row.get("Source", "")

        key = (dosha, pattern, cls)

        # 1. Remove known-bad rows outright
        if key in KNOWN_BAD:
            print(f"  REMOVED (known-bad): {dosha} | {pattern} | {cls} | src={source[:50]}")
            removed += 1
            continue

        # 2. Remove large-dataset Apathya rows that create ties
        #    (only when the source is exclusively from the large dataset
        #     and not from classical/seed sources)
        if cls == "Apathya" and LARGE_DS in source:
            has_classical = any(cs in source for cs in CLASSICAL_SOURCES)
            if not has_classical:
                # Only remove if a Pathya rule for same (Dosha, pattern) exists
                # We'll do a second pass for this — for now just tag
                row["_large_ds_only"] = "1"

        kept.append(row)

    # Second pass: remove large-DS-only Apathya rows where a Pathya rule exists
    pathya_keys = {
        (r["Dosha"].strip(), normalize(r["FoodPattern"]))
        for r in kept
        if r.get("Classification", "").strip() == "Pathya"
    }

    final = []
    for row in kept:
        if row.pop("_large_ds_only", None) == "1":
            dosha = row.get("Dosha", "").strip()
            pattern = normalize(row.get("FoodPattern", ""))
            if (dosha, pattern) in pathya_keys:
                print(f"  REMOVED (large-ds conflict): {dosha} | {pattern} | src={row.get('Source','')[:50]}")
                removed += 1
                continue
        final.append(row)

    print(f"\nRows removed: {removed}")
    print(f"Rows kept:    {len(final)}")

    # Write back
    with DATA_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(final)

    print(f"Written to {DATA_PATH}")

    # Verify with engine
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
    from app.services.pathya_apathya import load_pathya_apathya_rules, PathyaApathyaEngine
    load_pathya_apathya_rules.cache_clear()
    engine = PathyaApathyaEngine()
    print(f"\nEngine reloaded: {len(engine.rules)} rules")

    test_cases = [
        ("buckwheat",    ["Vata"],   "Pathya"),
        ("Sesame Seeds", ["Vata"],   "Pathya"),
        ("ghee",         ["Vata"],   "Pathya"),
        ("cardamom",     ["Vata"],   "Pathya"),
        ("oats",         ["Vata"],   "Pathya"),
        ("ginger",       ["Vata"],   "Pathya"),
        ("cumin",        ["Vata"],   "Pathya"),
        ("Barley",       ["Kapha"],  "Pathya"),
        ("ginger",       ["Kapha"],  "Pathya"),
        ("banana",       ["Kapha"],  "Apathya"),
        ("milk",         ["Kapha"],  "Apathya"),
        ("radish",       ["Kapha"],  "Pathya"),
        ("bitter gourd", ["Kapha"],  "Pathya"),
        ("cucumber",     ["Pitta"],  "Pathya"),
        ("garlic",       ["Pitta"],  "Apathya"),
        ("tomato",       ["Pitta"],  "Apathya"),
        ("pomegranate",  ["Vata"],   "Pathya"),
        ("pomegranate",  ["Pitta"],  "Pathya"),
        ("cold drinks",  ["Vata"],   "Apathya"),
        ("moong dal",    ["Vata"],   "Pathya"),
        ("turmeric",     ["Vata"],   "Pathya"),
        ("saffron",      ["Pitta"],  "Pathya"),
    ]

    passed = 0
    for food, doshas, expected in test_cases:
        cls, _, _ = engine.classify_food(food, doshas)
        ok = "PASS" if cls == expected else "FAIL"
        if ok == "FAIL":
            print(f"  {ok}  {food} ({doshas[0]}): got={cls}, expected={expected}")
        passed += (1 if cls == expected else 0)

    print(f"\nVerification: {passed}/{len(test_cases)} passed")


if __name__ == "__main__":
    main()

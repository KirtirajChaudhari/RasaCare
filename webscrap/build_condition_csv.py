"""
build_condition_csv.py
======================
Transform scraped_caraka_raw.json into a structured CSV compatible with
the RasaCare pathya_apathya_rules.csv format.

Produces:
  - pathya_apathya_condition_rules.csv  (condition-level rules only)
  - pathya_apathya_rules_v2.csv         (merged: existing dosha + new condition rules)

Usage:
    python build_condition_csv.py
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────────────────────
SCRIPT_DIR   = Path(__file__).parent
RAW_JSON     = SCRIPT_DIR / "scraped_caraka_raw.json"
EXISTING_CSV = Path(r"d:\Engineering Masala\Sem 7\RasaCare\Dev\backend\data\pathya_apathya_rules.csv")
OUT_COND     = SCRIPT_DIR / "pathya_apathya_condition_rules.csv"
OUT_MERGED   = SCRIPT_DIR / "pathya_apathya_rules_v2.csv"

# ──────────────────────────────────────────────────────────────────────────────
# Sanskrit → English food-name mapping
# These are the most common foods found in Ayurvedic texts
# ──────────────────────────────────────────────────────────────────────────────
SANSKRIT_TO_ENGLISH: dict[str, list[str]] = {
    # Grains & Cereals
    "yava":       ["barley"],
    "godhuma":    ["wheat"],
    "shali":      ["rice"],
    "purana shali":["aged rice", "old rice"],
    "raktashali": ["red rice"],
    "kulattha":   ["horse gram"],
    "kodrava":    ["kodo millet"],
    "shyamaka":   ["barnyard millet"],
    "chanaka":    ["chickpea", "chana"],
    "mudga":      ["mung bean", "green gram", "moong"],
    "masura":     ["masoor", "red lentil"],
    "masha":      ["urad dal", "black gram"],
    "tila":       ["sesame"],
    "nishpava":   ["flat bean"],
    "rajamasha":  ["rajma", "kidney bean"],

    # Vegetables
    "patola":     ["pointed gourd", "parwal"],
    "karavellaka":["bitter gourd", "karela"],
    "nimba":      ["neem"],
    "shigru":     ["drumstick", "moringa"],
    "vastuka":    ["bathua", "chenopodium"],
    "tanduliyaka":["amaranth"],
    "methika":    ["fenugreek", "methi"],
    "palandu":    ["onion"],
    "lashuna":    ["garlic"],
    "aluka":      ["potato"],
    "surana":     ["yam", "jimikand"],
    "kanda":      ["tuber"],

    # Fruits
    "amalaki":    ["amla", "indian gooseberry"],
    "haritaki":   ["harad", "chebulic myrobalan"],
    "bibhitaki":  ["baheda", "belleric myrobalan"],
    "draksha":    ["grape", "raisin"],
    "dadima":     ["pomegranate"],
    "jambu":      ["jamun", "java plum"],
    "kapittha":   ["wood apple"],
    "bilva":      ["bael fruit", "bael"],
    "kharjura":   ["dates"],
    "narikela":   ["coconut"],
    "kadali":     ["banana"],

    # Spices & Herbs
    "shunthi":    ["dry ginger"],
    "maricha":    ["black pepper"],
    "pippali":    ["long pepper"],
    "haridra":    ["turmeric", "haldi"],
    "jiraka":     ["cumin", "jeera"],
    "dhanyaka":   ["coriander"],
    "hingu":      ["asafoetida", "hing"],
    "lavanga":    ["clove"],
    "ela":        ["cardamom", "elaichi"],
    "twak":       ["cinnamon", "dalchini"],
    "ajwain":     ["carom seeds"],
    "shatapushpa":["dill", "sowa"],
    "tulsi":      ["holy basil"],

    # Fats & Dairy
    "ghrita":     ["ghee"],
    "sarpi":      ["ghee"],
    "taila":      ["oil"],
    "tila taila": ["sesame oil"],
    "sarshapa taila": ["mustard oil"],
    "navanita":   ["butter"],
    "dadhi":      ["curd", "yogurt"],
    "dugdha":     ["milk"],
    "takra":      ["buttermilk"],
    "ksheera":    ["milk"],

    # Beverages
    "madhu":      ["honey"],
    "ushnodaka":  ["warm water"],
    "sheetodaka": ["cold water"],

    # Meats / Proteins
    "jangala mamsa": ["lean meat", "wild game"],
    "lava":       ["quail"],
    "matsya":     ["fish"],
    "anda":       ["egg"],

    # Panchkola group (5 spices used together)
    "panchkola":  ["panchkola", "pippali", "pippalimula", "chavya", "chitraka", "nagara"],

    # Triphala
    "triphala":   ["triphala", "amla", "harad", "baheda"],

    # Trikatu
    "trikatu":    ["trikatu", "dry ginger", "black pepper", "long pepper"],
}

# Reverse mapping: English → Sanskrit (for reference/enrichment)
ENGLISH_TO_SANSKRIT: dict[str, str] = {}
for skt, eng_list in SANSKRIT_TO_ENGLISH.items():
    for eng in eng_list:
        ENGLISH_TO_SANSKRIT[eng.lower()] = skt


# ──────────────────────────────────────────────────────────────────────────────
# Food extraction from raw text
# ──────────────────────────────────────────────────────────────────────────────

def extract_food_names(raw_text: str) -> list[str]:
    """
    Extract individual food names from a scraped text snippet.
    Handles:
      - Comma-separated lists
      - "and"-separated items
      - Sanskrit terms with English translations in parentheses
      - Sentences with multiple food mentions
    """
    foods: list[str] = []

    # If the text is very long (a sentence/paragraph), try to split
    # on commas, semicolons, and "and"
    text = raw_text.strip()
    if not text:
        return foods

    # Remove parenthetical botanical names but keep common English names
    # e.g., "Barley (Yava - Hordeum vulgare)" → "Barley"
    text = re.sub(r"\([^)]*\)", "", text)

    # Split on common delimiters
    parts = re.split(r"[,;]|\band\b", text)

    for part in parts:
        part = part.strip().strip(".")
        # Skip very short or very long fragments
        if len(part) < 2 or len(part) > 80:
            continue
        # Skip numbered prefixes like "1." or "2."
        part = re.sub(r"^\d+\.\s*", "", part).strip()
        if part:
            foods.append(part)

    return foods


def normalize_food_name(name: str) -> str:
    """Normalize a food name to lowercase, stripped, de-duped spaces."""
    return " ".join(name.strip().lower().split())


def try_translate_sanskrit(name: str) -> list[str]:
    """
    If name is a known Sanskrit term, return its English equivalents.
    Otherwise return the name itself.
    """
    norm = normalize_food_name(name)
    if norm in SANSKRIT_TO_ENGLISH:
        return SANSKRIT_TO_ENGLISH[norm]
    # Check if any known Sanskrit word is contained in the name
    for skt, eng_list in SANSKRIT_TO_ENGLISH.items():
        if skt in norm:
            return eng_list
    return [norm]


# ──────────────────────────────────────────────────────────────────────────────
# CSV generation
# ──────────────────────────────────────────────────────────────────────────────

FIELDNAMES = ["Dosha", "Condition", "FoodPattern", "Classification", "Reason", "Citation"]


def build_condition_rows(data: dict) -> list[dict]:
    """Build CSV rows from scraped JSON data."""
    rows: list[dict] = []
    seen: set[str] = set()  # deduplicate (condition, food, classification)

    for ayurvedic_name, info in data.items():
        condition_eng = info["condition_english"]
        citations = info.get("citations", [])
        citation_str = "; ".join(citations) if citations else ""

        # Process Pathya items
        for raw_item in info.get("pathya", []):
            food_names = extract_food_names(raw_item)
            for food in food_names:
                translated = try_translate_sanskrit(food)
                for eng_name in translated:
                    key = (ayurvedic_name, eng_name, "Pathya")
                    if key not in seen:
                        seen.add(key)
                        rows.append({
                            "Dosha": "",
                            "Condition": ayurvedic_name,
                            "FoodPattern": eng_name,
                            "Classification": "Pathya",
                            "Reason": f"Wholesome for {condition_eng} ({ayurvedic_name})",
                            "Citation": citation_str,
                        })

        # Process Apathya items
        for raw_item in info.get("apathya", []):
            food_names = extract_food_names(raw_item)
            for food in food_names:
                translated = try_translate_sanskrit(food)
                for eng_name in translated:
                    key = (ayurvedic_name, eng_name, "Apathya")
                    if key not in seen:
                        seen.add(key)
                        rows.append({
                            "Dosha": "",
                            "Condition": ayurvedic_name,
                            "FoodPattern": eng_name,
                            "Classification": "Apathya",
                            "Reason": f"Unwholesome for {condition_eng} ({ayurvedic_name})",
                            "Citation": citation_str,
                        })

    return rows


def load_existing_rules() -> list[dict]:
    """Load the existing dosha-level pathya_apathya_rules.csv."""
    if not EXISTING_CSV.exists():
        print(f"  ⚠ Existing CSV not found at {EXISTING_CSV}")
        return []

    rows: list[dict] = []
    with EXISTING_CSV.open("r", encoding="utf-8") as f:
        lines = [line for line in f if not line.strip().startswith("#") and line.strip()]

    from io import StringIO
    reader = csv.DictReader(StringIO("\n".join(lines)))
    for row in reader:
        rows.append({
            "Dosha": (row.get("Dosha") or "").strip(),
            "Condition": "",
            "FoodPattern": (row.get("FoodPattern") or "").strip(),
            "Classification": (row.get("Classification") or "").strip(),
            "Reason": (row.get("Reason") or "").strip(),
            "Citation": "",
        })
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    """Write rows to CSV."""
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(condition_rows: list[dict], merged_rows: list[dict]) -> None:
    """Print validation summary."""
    print("\n" + "=" * 70)
    print("CSV BUILD SUMMARY")
    print("=" * 70)

    # Per-condition stats
    cond_stats: dict[str, dict[str, int]] = {}
    for row in condition_rows:
        cond = row["Condition"]
        cls = row["Classification"]
        if cond not in cond_stats:
            cond_stats[cond] = {"Pathya": 0, "Apathya": 0}
        cond_stats[cond][cls] += 1

    print(f"\n{'Condition':<25} {'Pathya':>8} {'Apathya':>8} {'Total':>8}")
    print("-" * 55)
    for cond, stats in sorted(cond_stats.items()):
        total = stats["Pathya"] + stats["Apathya"]
        flag = "  ⚠ THIN" if total < 5 else ""
        print(f"{cond:<25} {stats['Pathya']:>8} {stats['Apathya']:>8} {total:>8}{flag}")

    total_p = sum(s["Pathya"] for s in cond_stats.values())
    total_a = sum(s["Apathya"] for s in cond_stats.values())
    print("-" * 55)
    print(f"{'TOTAL CONDITION RULES':<25} {total_p:>8} {total_a:>8} {total_p + total_a:>8}")

    # Merged stats
    dosha_count = sum(1 for r in merged_rows if r["Dosha"])
    cond_count = sum(1 for r in merged_rows if r["Condition"])
    print(f"\n{'Existing dosha rules:':<30} {dosha_count:>5}")
    print(f"{'New condition rules:':<30} {cond_count:>5}")
    print(f"{'Total merged rules:':<30} {len(merged_rows):>5}")

    # Quality flags
    thin = [c for c, s in cond_stats.items() if s["Pathya"] + s["Apathya"] < 5]
    if thin:
        print(f"\n⚠ CONDITIONS WITH < 5 ITEMS: {', '.join(thin)}")
        print("  → May need manual enrichment from wisdomlib.org papers")


def main() -> None:
    print("=" * 70)
    print("Pathya-Apathya CSV Builder")
    print("=" * 70)

    # Load scraped data
    if not RAW_JSON.exists():
        print(f"✗ Raw JSON not found: {RAW_JSON}")
        print("  Run scrape_caraka.py first!")
        return

    with RAW_JSON.open("r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"✓ Loaded raw data: {len(data)} conditions")

    # Build condition-level rows
    condition_rows = build_condition_rows(data)
    print(f"✓ Generated {len(condition_rows)} condition-level rules")

    # Write condition-only CSV
    write_csv(OUT_COND, condition_rows)
    print(f"✓ Saved: {OUT_COND}")

    # Load existing dosha-level rules and merge
    existing_rows = load_existing_rules()
    print(f"✓ Loaded {len(existing_rows)} existing dosha-level rules")

    merged_rows = existing_rows + condition_rows
    write_csv(OUT_MERGED, merged_rows)
    print(f"✓ Saved: {OUT_MERGED}")

    print_summary(condition_rows, merged_rows)


if __name__ == "__main__":
    main()

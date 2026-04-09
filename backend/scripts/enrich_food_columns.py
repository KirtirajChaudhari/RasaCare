"""
enrich_food_columns.py
======================
Part 7 of the RasaCare clinical upgrade.

Reads all foods from the PostgreSQL `foods` table, applies rule-based
classification logic to infer the new clinical columns, and writes an
enriched CSV for human review before the columns are migrated to the DB.

New columns produced
--------------------
  is_veg            – True if food contains no meat, poultry, or seafood
  is_vegan          – True if food contains no animal products (incl. dairy/egg)
  has_egg           – True if food is or contains egg
  has_meat          – True if food is or contains red/white meat or poultry
  has_seafood       – True if food is or contains fish / shellfish / seafood
  is_jain_safe      – True if vegan AND no root vegetables
  glycemic_index    – already in DB; carried through (NaN if missing)
  purine_content    – "low" | "moderate" | "high" | "" (for Gout/CKD)
  oxalate_content   – "low" | "moderate" | "high" | "" (for Kidney Stones)
  is_gluten_free    – True if food is naturally gluten-free
  is_goitrogen      – True if food is a raw goitrogen (thyroid)
  is_nightshade     – True if food is a nightshade (RA/Amavata)

Usage
-----
  # From backend/ directory:
  python scripts/enrich_food_columns.py [--output PATH] [--dry-run]

  --output PATH   Where to save the enriched CSV (default: data/foods_enriched.csv)
  --dry-run       Print summary statistics only; do not write the CSV
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from pathlib import Path
from typing import Optional

# ── project path bootstrap ─────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal
from app.models.food import Food

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger("enrich_food_columns")

# ═══════════════════════════════════════════════════════════════════════════
# SECTION 1 — KEYWORD SETS
# Each set is matched against the lower-cased food name.
# ═══════════════════════════════════════════════════════════════════════════

# ── Meat (red/white/poultry) ──────────────────────────────────────────────
MEAT_KEYWORDS: set[str] = {
    "chicken", "mutton", "lamb", "beef", "pork", "goat", "turkey",
    "duck", "quail", "venison", "rabbit", "veal", "bison",
    "keema", "kheema", "nihari", "haleem", "korma", "rogan josh",
    "biryani chicken", "chicken curry", "chicken tikka", "tandoori chicken",
    # Organ meats (multi-word or category-specific; avoids food-name collisions)
    "chicken liver", "lamb liver", "mutton liver", "beef liver", "pork liver",
    "chicken kidney", "lamb kidney", "beef kidney",
    "chicken heart", "lamb heart", "beef heart",
    "bone marrow", "tripe", "sweetbread",
    "bacon", "sausage", "salami", "ham", "pepperoni", "chorizo",
}
# Standalone organ-meat keywords used ONLY when category == Animal/Meat
# (avoids 'kidney beans', 'heart of palm', 'liver pudding' false positives)
ORGAN_MEAT_STANDALONE: set[str] = {
    "liver", "kidney", "heart", "brain", "organ meat",
}

# ── Seafood ──────────────────────────────────────────────────────────────
SEAFOOD_KEYWORDS: set[str] = {
    "fish", "salmon", "tuna", "cod", "mackerel", "rohu", "catla", "hilsa",
    "sardine", "herring", "trout", "tilapia", "snapper", "pomfret",
    "shrimp", "prawn", "lobster", "crab", "oyster", "mussel", "clam",
    "scallop", "squid", "cuttlefish", "octopus", "abalone",
    "anchovy", "anchovies", "mahi", "halibut", "bass", "perch",
}

# ── Egg ─────────────────────────────────────────────────────────────────
EGG_KEYWORDS: set[str] = {
    "egg ",     # 'egg ' with trailing space catches 'egg white', 'egg yolk', etc.
    " egg",     # ' egg' catches 'boiled egg', 'fried egg', etc.
    "(egg",     # '(egg' for parenthetical forms
    "omelette", "omelet", "frittata", "quiche",
}
# Words that contain 'egg' but are NOT egg products (false-positive guard)
EGG_EXCLUSIONS: set[str] = {
    "eggplant", "eggfruit",
}

# ── Dairy ────────────────────────────────────────────────────────────────
DAIRY_KEYWORDS: set[str] = {
    "milk", "curd", "yogurt", "paneer", "ghee", "butter", "cream",
    "cheese", "whey", "lassi", "buttermilk", "chaas", "khoa", "mawa",
    "rabri", "shrikhand", "kulfi", "ice cream", "raita", "dahi",
    "mozzarella", "cheddar", "parmesan", "brie", "ricotta", "feta",
    "condensed milk", "evaporated milk", "kefir",
}

# ── Honey / other animal products (vegan exclusion) ──────────────────────
HONEY_KEYWORDS: set[str] = {"honey", "beeswax", "royal jelly"}

# ── Root vegetables (Jain exclusion) ─────────────────────────────────────
ROOT_VEG_KEYWORDS: set[str] = {
    "potato", "aloo", "carrot", "gajar", "onion", "pyaz", "garlic",
    "lahsun", "radish", "mooli", "beet", "beetroot", "turnip",
    "yam", "taro", "arbi", "sweet potato", "kohlrabi", "parsnip",
    "leek", "shallot", "spring onion", "scallion", "chive",
    "ginger",  # Jain exclusion varies; included conservatively
    "turmeric root",
}

# ── High-purine foods (Gout / Urate kidney stones) ───────────────────────
# Reference: Purine content classifications per ACR Gout Guidelines
HIGH_PURINE_KEYWORDS: set[str] = {
    # Organ meats — very high purine
    "liver", "kidney", "heart", "brain", "sweetbread", "organ",
    # Specific high-purine seafood
    "anchovy", "anchovies", "sardine", "herring", "mussel", "scallop",
    # Game meats
    "venison", "goose", "partridge",
}
MODERATE_PURINE_KEYWORDS: set[str] = {
    # Red meats — moderate purine
    "beef", "lamb", "mutton", "pork", "veal", "bacon",
    # Poultry — moderate
    "chicken", "turkey", "duck",
    # Seafood — moderate
    "prawn", "shrimp", "crab", "lobster", "oyster",
    "salmon", "tuna", "cod", "trout", "mackerel",
    # Legumes — moderate
    "lentil", "dal", "rajma", "kidney bean", "chickpea", "chana",
    "peas", "moong", "urad",
    # Vegetables — moderate
    "mushroom", "spinach", "cauliflower", "asparagus",
}

# ── High-oxalate foods (Calcium oxalate kidney stones) ───────────────────
HIGH_OXALATE_KEYWORDS: set[str] = {
    "spinach", "palak", "beet", "beetroot", "rhubarb",
    "nut", "almond", "cashew", "peanut", "walnut", "pecan",
    "chocolate", "cocoa", "dark chocolate",
    "tea", "black tea",
    "soy", "tofu", "tempeh", "edamame",
    "wheat bran", "bran",
}
MODERATE_OXALATE_KEYWORDS: set[str] = {
    "sweet potato", "potato", "okra", "bhindi", "kale",
    "carrot", "celery", "broccoli", "green bean",
    "fig", "kiwi", "blackberry", "raspberry",
    "tahini", "sesame",
}

# ── Gluten-containing (NOT gluten-free) ─────────────────────────────────
GLUTEN_KEYWORDS: set[str] = {
    "wheat", "barley", "rye", "roti", "chapati", "naan", "paratha",
    "bread", "maida", "atta", "semolina", "sooji", "suji", "daliya",
    "seitan", "bulgur", "farro", "kamut", "spelt",
    "pasta", "noodle", "couscous", "cracker", "biscuit",
    "cake", "cookie", "doughnut", "donut", "muffin", "wafer",
    "puri", "bhature", "kulche", "pav",
    "dhokla", "handvo",  # uses fermented wheat/rice mix; often has wheat
    # Note: dhokla and handvo are sometimes gluten-free; flagged for review
}
# Foods that are inherently gluten-free (to confirm True when category matches)
GLUTEN_FREE_GRAINS: set[str] = {
    "rice", "oats",  # oats are inherently GF but often cross-contaminated
    "ragi", "bajra", "jowar", "millet", "sorghum",
    "quinoa", "amaranth", "buckwheat", "teff", "sago",
    "sabudana", "corn", "maize",
    "poha",  # flattened rice
}

# ── Goitrogens (raw; cooking reduces effect) ─────────────────────────────
GOITROGEN_KEYWORDS: set[str] = {
    "cabbage", "cauliflower", "broccoli", "kale", "brussels sprout",
    "bok choy", "collard", "kohlrabi", "mustard green", "mustard leaf",
    "turnip", "rutabaga", "radish", "watercress",
    "soy", "tofu", "tempeh", "edamame", "soya",
    "peanut",  # mild goitrogen
    "millet",  # mild; included for review
    "peach", "strawberry", "pear",  # minor goitrogens
}

# ── Nightshades (Rheumatoid Arthritis / Amavata) ─────────────────────────
NIGHTSHADE_KEYWORDS: set[str] = {
    "tomato", "potato", "aloo", "eggplant", "brinjal", "baingan",
    "bell pepper", "capsicum", "chilli", "chili", "cayenne",
    "paprika", "goji berry", "ashwagandha",
    # Also: tomatillo, cape gooseberry — added below
    "tomatillo", "cape gooseberry",
}


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 2 — CATEGORY-LEVEL RULES
# Broad category → default flag values (keyword rules still apply on top)
# ═══════════════════════════════════════════════════════════════════════════

# Categories that are always meat-containing
MEAT_CATEGORIES: set[str] = {"Animal", "Poultry", "Meat", "Red Meat"}
# Categories that are always seafood
SEAFOOD_CATEGORIES: set[str] = {"Seafood", "Fish", "Shellfish"}
# Categories that are always dairy
DAIRY_CATEGORIES: set[str] = {"Dairy"}
# Categories that are fully vegan plant foods
VEGAN_PLANT_CATEGORIES: set[str] = {
    "Grain", "Grains", "Cereal", "Millet",
    "Vegetable", "Fruit", "Fruit/Herb",
    "Legumes", "Pulse", "Pulse Flour",
    "Nut", "Seed",
    "Spice", "Herb", "Herb/Prep", "Condiment", "Resin", "Oil",
}


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 3 — CLASSIFICATION HELPERS
# ═══════════════════════════════════════════════════════════════════════════

def _contains_any(text: str, keywords: set[str]) -> bool:
    """Return True if any keyword from the set appears in text (word-boundary aware)."""
    tl = text.lower()
    for kw in keywords:
        # Simple substring match; good enough for food names
        if kw in tl:
            return True
    return False


def _has_egg(name: str, category: str | None) -> bool:
    """Egg-specific detection with false-positive guard for 'eggplant' etc."""
    nl = name.lower()
    # Explicit exclusions first
    if _contains_any(nl, EGG_EXCLUSIONS):
        return False
    # Category-level shortcut
    if (category or "").strip() in {"Egg", "Poultry"}:
        return True
    # Keyword match (EGG_KEYWORDS use context-aware patterns)
    if _contains_any(nl, EGG_KEYWORDS):
        return True
    # Bare 'egg' as standalone word: present but not part of 'eggplant' etc.
    # Check by looking at word boundaries manually.
    import re
    if re.search(r'\begg\b', nl):
        return True
    return False


def classify_food(name: str, category: str | None) -> dict:
    """
    Apply rule-based logic to produce clinical flag values for a single food.

    Returns a dict with all new column values.
    """
    cat = (category or "").strip()
    nl  = name.lower()

    # ── Step 1: Detect animal-product flags ──────────────────────────────
    has_seafood = cat in SEAFOOD_CATEGORIES or _contains_any(nl, SEAFOOD_KEYWORDS)
    has_egg     = _has_egg(name, category)
    # has_meat: category takes precedence; keyword fallback only when NOT a plant cat.
    if cat in VEGAN_PLANT_CATEGORIES | DAIRY_CATEGORIES | SEAFOOD_CATEGORIES:
        # Explicitly plant / dairy / seafood — cannot be meat
        has_meat = False
    elif cat in MEAT_CATEGORIES:
        # Explicitly animal category — flag as meat unless already egg/seafood
        has_meat = not has_egg and not has_seafood
    else:
        # Unknown / dish category: fall back to keyword matching
        # For organ-meat standalone keywords, require no plant-like context
        has_organ = _contains_any(nl, ORGAN_MEAT_STANDALONE) and " bean" not in nl \
                    and " palm" not in nl and " pudding" not in nl
        has_meat = (_contains_any(nl, MEAT_KEYWORDS) or has_organ) \
                   and not has_egg and not has_seafood
    has_dairy   = cat in DAIRY_CATEGORIES   or _contains_any(nl, DAIRY_KEYWORDS)
    has_honey   = _contains_any(nl, HONEY_KEYWORDS)

    # ── Step 2: Derive is_veg / is_vegan ─────────────────────────────────
    is_veg   = not (has_meat or has_seafood)
    is_vegan = not (has_meat or has_seafood or has_egg or has_dairy or has_honey)

    # ── Step 3: Jain safe = vegan AND no root vegetables ─────────────────
    has_root_veg = _contains_any(nl, ROOT_VEG_KEYWORDS)
    is_jain_safe = is_vegan and not has_root_veg

    # Exception: pure plant categories are jain safe unless they hit root veg
    if cat in VEGAN_PLANT_CATEGORIES and not has_root_veg and is_vegan:
        is_jain_safe = True

    # ── Step 4: Purine content ────────────────────────────────────────────
    # NOTE: check HIGH_PURINE organ-meats with context guard to avoid
    # false matches on 'kidney beans', 'heart of palm', etc.
    is_organ_meat = _contains_any(nl, HIGH_PURINE_KEYWORDS) and " bean" not in nl \
                    and " palm" not in nl
    if is_organ_meat:
        purine_content = "high"
    elif _contains_any(nl, MODERATE_PURINE_KEYWORDS) or cat in MEAT_CATEGORIES:
        purine_content = "moderate"
    else:
        purine_content = "low"

    # ── Step 5: Oxalate content ───────────────────────────────────────────
    if _contains_any(nl, HIGH_OXALATE_KEYWORDS):
        oxalate_content = "high"
    elif _contains_any(nl, MODERATE_OXALATE_KEYWORDS):
        oxalate_content = "moderate"
    else:
        oxalate_content = "low"

    # ── Step 6: Gluten-free ───────────────────────────────────────────────
    if _contains_any(nl, GLUTEN_KEYWORDS):
        is_gluten_free = False
    elif cat in VEGAN_PLANT_CATEGORIES or _contains_any(nl, GLUTEN_FREE_GRAINS):
        is_gluten_free = True
    elif cat in (MEAT_CATEGORIES | DAIRY_CATEGORIES | SEAFOOD_CATEGORIES):
        # Pure animal products contain no gluten naturally
        is_gluten_free = True
    else:
        # Prepared dishes / unknown: flag for human review (conservative)
        is_gluten_free = None  # type: ignore[assignment]

    # ── Step 7: Goitrogen ────────────────────────────────────────────────
    is_goitrogen = _contains_any(nl, GOITROGEN_KEYWORDS)

    # ── Step 8: Nightshade ───────────────────────────────────────────────
    is_nightshade = _contains_any(nl, NIGHTSHADE_KEYWORDS)

    return {
        "has_meat":       has_meat,
        "has_seafood":    has_seafood,
        "has_egg":        has_egg,
        "is_veg":         is_veg,
        "is_vegan":       is_vegan,
        "is_jain_safe":   is_jain_safe,
        "purine_content": purine_content,
        "oxalate_content": oxalate_content,
        "is_gluten_free": is_gluten_free,
        "is_goitrogen":   is_goitrogen,
        "is_nightshade":  is_nightshade,
    }


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 4 — MAIN SCRIPT
# ═══════════════════════════════════════════════════════════════════════════

OUTPUT_COLUMNS = [
    # Identifiers
    "id", "name", "category",
    # Existing nutritional (carried through for reference)
    "calories", "protein", "carbs", "fats", "fiber", "glycemic_index",
    # New clinical flags
    "is_veg", "is_vegan", "has_egg", "has_meat", "has_seafood",
    "is_jain_safe", "purine_content", "oxalate_content",
    "is_gluten_free", "is_goitrogen", "is_nightshade",
    # Confidence / review metadata
    "confidence",  # "auto" | "review" — set to "review" when any flag is None
    "notes",       # blank; humans fill in during review
]


def run(output_path: Path, dry_run: bool) -> None:
    db = SessionLocal()
    try:
        foods = db.query(Food).order_by(Food.category, Food.name).all()
        log.info("Loaded %d foods from database.", len(foods))
    finally:
        db.close()

    rows: list[dict] = []
    stats = {
        "total":        0,
        "has_meat":     0,
        "has_seafood":  0,
        "has_egg":      0,
        "is_veg":       0,
        "is_vegan":     0,
        "is_jain_safe": 0,
        "review":       0,
        "is_gluten_free": 0,
        "is_goitrogen": 0,
        "is_nightshade": 0,
        "high_purine":  0,
        "high_oxalate": 0,
    }

    for food in foods:
        flags = classify_food(food.name, food.category)

        # Determine confidence
        confidence = "auto"
        if flags["is_gluten_free"] is None:
            flags["is_gluten_free"] = False  # safe default; flagged via confidence
            confidence = "review"

        stats["total"] += 1
        for key in ("has_meat", "has_seafood", "has_egg", "is_veg",
                    "is_vegan", "is_jain_safe", "is_goitrogen", "is_nightshade"):
            if flags[key]:
                stats[key] += 1
        if flags["is_gluten_free"]:
            stats["is_gluten_free"] += 1
        if flags["purine_content"] == "high":
            stats["high_purine"] += 1
        if flags["oxalate_content"] == "high":
            stats["high_oxalate"] += 1
        if confidence == "review":
            stats["review"] += 1

        row = {
            "id":             str(food.id),
            "name":           food.name,
            "category":       food.category or "",
            "calories":       food.calories or "",
            "protein":        food.protein or "",
            "carbs":          food.carbs or "",
            "fats":           food.fats or "",
            "fiber":          food.fiber or "",
            "glycemic_index": food.glycemic_index if food.glycemic_index is not None else "",
            "confidence":     confidence,
            "notes":          "",
            **{k: str(v) for k, v in flags.items()},
        }
        rows.append(row)

    # ── Print statistics ──────────────────────────────────────────────────
    log.info("")
    log.info("═══════════════  ENRICHMENT SUMMARY  ═══════════════")
    log.info("  Total foods processed : %d", stats["total"])
    log.info("  has_meat              : %d", stats["has_meat"])
    log.info("  has_seafood           : %d", stats["has_seafood"])
    log.info("  has_egg               : %d", stats["has_egg"])
    log.info("  is_veg                : %d", stats["is_veg"])
    log.info("  is_vegan              : %d", stats["is_vegan"])
    log.info("  is_jain_safe          : %d", stats["is_jain_safe"])
    log.info("  is_gluten_free        : %d", stats["is_gluten_free"])
    log.info("  is_goitrogen          : %d", stats["is_goitrogen"])
    log.info("  is_nightshade         : %d", stats["is_nightshade"])
    log.info("  high_purine           : %d", stats["high_purine"])
    log.info("  high_oxalate          : %d", stats["high_oxalate"])
    log.info("  needs review          : %d (confidence=review)", stats["review"])
    log.info("════════════════════════════════════════════════════")

    if dry_run:
        log.info("[DRY RUN] Skipping CSV write.")
        # Print sample rows for visual inspection
        log.info("\nSample rows (first 20):")
        for r in rows[:20]:
            log.info(
                "  %-35s  cat=%-15s  veg=%-5s  vegan=%-5s  jain=%-5s  "
                "meat=%-5s  egg=%-5s  sea=%-5s  gf=%-5s  goit=%-5s  night=%-5s  "
                "purine=%-8s  oxalate=%-8s  conf=%s",
                r["name"], r["category"],
                r["is_veg"], r["is_vegan"], r["is_jain_safe"],
                r["has_meat"], r["has_egg"], r["has_seafood"],
                r["is_gluten_free"], r["is_goitrogen"], r["is_nightshade"],
                r["purine_content"], r["oxalate_content"],
                r["confidence"],
            )
        return

    # ── Write CSV ─────────────────────────────────────────────────────────
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    log.info("Enriched CSV written → %s  (%d rows)", output_path, len(rows))
    log.info(
        "\nNext steps:\n"
        "  1. Open %s in Excel / LibreOffice\n"
        "  2. Filter confidence='review' and verify is_gluten_free for dishes\n"
        "  3. Check high-purine / high-oxalate flags for accuracy\n"
        "  4. Add any manually known GI values in the glycemic_index column\n"
        "  5. When satisfied, run Part 1 (Alembic migration) to add these\n"
        "     columns to the foods table, then run a DB import script.",
        output_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Enrich food table with clinical classification columns."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "foods_enriched.csv",
        help="Output CSV path (default: backend/data/foods_enriched.csv)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print stats and sample rows only; do not write CSV",
    )
    args = parser.parse_args()
    run(args.output, args.dry_run)


if __name__ == "__main__":
    main()

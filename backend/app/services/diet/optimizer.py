"""
optimizer.py — Layer 3: Deterministic Meal Optimizer
======================================================
Builds meals by deterministic best-first selection — no randomness.
Call flow:
  scored_pool = [(food, score_dict), ...]   # ranked by composite_score DESC
  build = MealOptimizer(rules).build_meal(scored_pool, meal_type, doshas, used_ids)

Key design choices:
  - num_items = max_items (MEAL_STRUCTURE), never randomised
  - Phase 1: Required groups filled first (structure guarantee)
  - Phase 2: Priority-ordered groups fill remaining slots
  - Phase 3: Best unconstrained filler (respecting max_per_group limits)
  - Pairwise viruddha penalty applied at pick time
  - DOSHA_MEAL_PREFERENCES template bonus applied at pick time
"""

from __future__ import annotations

import csv
import logging
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.models.food import Food
from app.services.diet.nutrition_checks import CONDIMENT_MAX_PORTION_G
from app.services.diet.rules import ViruddhaEngine, Warning

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Category / meal-role classification
# ---------------------------------------------------------------------------

CATEGORY_GROUPS: dict[str, set[str]] = {
    "PRIMARY":   {"Grain", "Grains", "Cereal", "Millet"},
    "PROTEIN":   {"Pulse", "Dairy", "Legumes", "Pulse Flour", "Animal", "Nut", "Seed"},
    "VEGETABLE": {"Vegetable"},
    "CONDIMENT": {"Spice", "Oil", "Herb", "Herb/Prep", "Condiment", "Resin"},
    "FRUIT":     {"Fruit", "Fruit/Herb"},
    "OTHER":     {"Beverage", "Sweetener", "Fat"},
    "DISH":      {"North Indian", "South Indian", "East Indian", "West Indian", "Dish"},
}

_CATEGORY_GROUPS_CF = {g: {c.casefold() for c in cats} for g, cats in CATEGORY_GROUPS.items()}

# Keyword overrides for DISH-category foods (first match wins)
_KEYWORD_ROLE_MAP: list[tuple[set[str], str]] = [
    # Condiments / spices / seasonings / herbs
    ({"chilli", "chili", "pepper", "masala", "pickle", "chutney", "papad",
      "mustard seed", "asafoetida", "hing", "clove", "cardamom", "cinnamon",
      "cumin", "turmeric", "fenugreek", "bay leaf", "saffron", "nutmeg",
      "ajwain", "fennel seed", "poppy seed", "star anise", "mace",
      "oregano", "rosemary", "thyme", "sage", "tarragon",
      "curry leaves", "curry leaf", "giloy", "rock salt", "black salt",
      "salt", "vinegar", "parsley", "coriander leaf", "cilantro",
      "mint leaf", "basil", "dill", "aloe vera",
      "oil", "ghee", "butter"}, "CONDIMENT"),
    # Fruits
    ({"mango", "banana", "apple", "papaya", "guava", "pomegranate",
      "orange", "grape", "melon", "watermelon", "pineapple", "lychee",
      "litchi", "persimmon", "fig", "date", "plum", "pear", "peach",
      "cherry", "berry", "coconut", "jackfruit", "custard apple", "chikoo",
      "sapota", "amla", "jamun", "tamarind", "starfruit", "star fruit",
      "kiwi", "passion fruit", "dragon fruit", "mulberry", "gooseberry",
      "nectarine", "apricot", "sugarcane"}, "FRUIT"),
    # Sweets → OTHER
    ({"chocolate", "sugar", "jaggery", "honey", "maple syrup", "agave",
      "jalebi", "halwa", "ladoo", "gulab jamun", "rasgulla", "rasmalai",
      "kheer", "mysore pak", "shahi tukda", "puran poli", "barfi"}, "OTHER"),
    # Primary carbs
    ({"rice", "roti", "naan", "chapati", "paratha", "dosa", "idli", "upma",
      "poha", "khichdi", "dal", "millet", "ragi", "bajra", "jowar", "samai",
      "varagu", "foxtail", "barnyard", "proso", "quinoa", "amaranth",
      "buckwheat", "barley", "oats", "wheat", "bread", "puri", "bhakri",
      "thepla", "biryani", "pulao", "pilaf", "pasta", "couscous", "farro",
      "appam", "uttapam", "dhokla", "handvo", "fafda", "pongal",
      "rye", "corn", "bhature", "kulche", "pav", "sooji"}, "PRIMARY"),
    # Nuts / seeds → PROTEIN
    ({"almond", "walnut", "cashew", "pistachio", "peanut", "sesame",
      "flaxseed", "chia", "sunflower seed", "pumpkin seed",
      "brazil nut", "hazelnut", "macadamia", "pine nut", "pecan"}, "PROTEIN"),
    # Proteins / dairy
    ({"tofu", "paneer", "curd", "yogurt", "lassi", "raita", "egg", "chicken",
      "fish", "mutton", "shrimp", "prawn", "lentil", "chana", "rajma",
      "moong", "urad", "toor", "masoor", "soybean", "tempeh", "soya",
      "cheese", "cream", "milk", "mozzarella", "cheddar", "feta",
      "lobster", "crab", "salmon", "tuna", "cod", "pork", "lamb",
      "beef", "edamame"}, "PROTEIN"),
    # Vegetables
    ({"gourd", "spinach", "methi", "palak", "broccoli", "cabbage",
      "cauliflower", "carrot", "peas", "beans", "okra", "bhindi",
      "eggplant", "brinjal", "potato", "tomato", "onion", "radish",
      "turnip", "zucchini", "squash", "pumpkin", "artichoke", "sprout",
      "asparagus", "celery", "lettuce", "kale", "chard", "leek",
      "mushroom", "beetroot", "corn", "cucumber", "bell pepper",
      "capsicum", "drumstick", "yam", "taro", "sweet potato",
      "garlic", "bok choy", "arugula", "endive", "baingan",
      "aloo", "karela", "bharta"}, "VEGETABLE"),
]


def get_category_group(category: str | None, food_name: str | None = None) -> str:
    """Map a food to its logical meal-role group."""
    if not category:
        return "OTHER"
    # Case-insensitive: the IFCT loader stores "spice"/"cereal"/"vegetable", the tables say "Spice"/...
    cat = category.strip().casefold()
    for group_name, categories in _CATEGORY_GROUPS_CF.items():
        if group_name == "DISH":
            continue
        if cat in categories:
            return group_name
    # Regional cuisine — classify by food name keywords (whole words: "Eggplant" is not "egg")
    if cat in _CATEGORY_GROUPS_CF["DISH"] and food_name:
        name_lower = food_name.lower()
        for keywords, role in _KEYWORD_ROLE_MAP:
            if any(_has_word(name_lower, kw) for kw in keywords):
                return role
        return "PRIMARY"
    return "OTHER"


# ---------------------------------------------------------------------------
# Serving size intelligence
# ---------------------------------------------------------------------------

# NOTE: All servings are **cooked / ready-to-eat** weights.
# Foods whose stored per-100g values are for the RAW/DRY state (data/food_basis.csv)
# are compensated via _DRY_TO_COOKED_FACTOR so effective calories are realistic.
_FOOD_SERVING_GRAMS: dict[str, float] = {
    # ── Indian breads ──
    "jowar roti": 60, "roti": 60, "chapati": 60, "naan": 80,
    "thepla": 60, "puri": 40, "puri bhaji": 150, "bhakri": 60,
    "paratha": 60,
    # ── South-Indian staples ──
    "idli": 100, "masala dosa": 100, "dosa": 80, "appam": 100,
    "uttapam": 100, "pongal": 150,
    # ── Grains / cereals ──
    "ragi": 100, "bajra": 100, "jowar": 100, "rice": 150,
    "basmati rice": 150, "farro": 120, "quinoa": 120, "oats": 40,
    "barley": 120, "wheat": 100, "corn": 100,
    # ── Prepared grain dishes ──
    "poha": 150, "upma": 150, "biryani": 200, "kashmiri pulao": 150,
    "khichdi": 150, "pulao": 150, "rajma chawal": 200,
    "dal bati churma": 150, "chole kulche": 150, "chhole bhature": 150,
    # ── Dals ──
    "dal makhani": 150, "dal tadka": 150, "palak dal": 150,
    "chana dal": 150, "rasam": 150,
    # ── Curries / sabzi ──
    "aloo gobi": 120, "baingan bharta": 120, "bhindi masala": 120,
    "malai kofta": 120, "vegetable korma": 120, "dum aloo": 120,
    "avial": 120, "pav bhaji": 150, "mutton curry": 120,
    "rogan josh": 120, "chicken tikka masala": 120,
    "tandoori chicken": 120, "vindaloo": 120,
    # ── Snacks ──
    "pakora": 80, "samosa chaat": 100, "vada": 80,
    "bhel puri": 100, "sev puri": 80, "pani puri": 100,
    "dahi puri": 100, "raj kachori": 80, "misal pav": 200,
    "fafda": 80, "dhokla": 120, "handvo": 120,
    # ── Composite plates ──
    "thali": 350,
    # ── Dairy & beverages ──
    "lassi": 200, "chaas": 200, "raita": 100, "milk": 200,
    "curd": 150, "yogurt": 150, "cottage cheese": 50,
    "cheddar": 30, "mozzarella": 30, "feta": 30, "paneer": 80,
    # ── Nuts / seeds ──
    "almond": 30, "walnut": 30, "cashew": 30, "pistachio": 30,
    "peanut": 30, "brazil nut": 20, "hazelnut": 30, "macadamia": 30,
    "sesame": 15, "flaxseed": 15, "chia": 15,
    # ── Fruits ──
    "banana": 120, "apple": 150, "mango": 150, "papaya": 150,
    "watermelon": 200, "pomegranate": 150, "guava": 150, "orange": 150,
    "grape": 150, "pineapple": 150, "blueberry": 100, "cherry": 100,
    "kiwi": 100, "passion fruit": 100, "persimmon": 150, "litchi": 100,
    "fig": 50, "date": 30, "amla": 50, "coconut": 50, "citrus": 150,
    # ── Vegetables ──
    "artichoke": 120, "brussels sprouts": 150, "broccoli": 150,
    "spinach": 100, "cucumber": 100, "tomato": 100, "onion": 50,
    "carrot": 100, "potato": 150, "sweet potato": 150,
    "green beans": 100, "leafy greens": 100, "bok choy": 100,
    # ── Proteins ──
    "tofu": 100, "egg": 100, "chicken": 150, "fish": 150,
    "mutton": 150, "kidney beans": 150, "black-eyed peas": 150,
    "soya chunks": 50, "lentil": 150, "moong dal": 150,
    # ── Condiments / spices ──
    "green chilli": 5, "garlic": 10, "ginger": 10, "turmeric": 3,
    "black pepper": 2, "cumin": 3, "mustard seed": 3,
    "bay leaf": 2, "oregano": 3, "cilantro": 10, "mint": 10,
    "parsley": 10, "chutney": 30, "rock salt": 2, "black salt": 2,
    "salt (table)": 2,
    # ── Oils / fats ──
    "ghee": 10, "sunflower oil": 10, "peanut oil": 10,
    "coconut oil": 10, "olive oil": 10, "sesame oil": 10,
    # ── Sweets ──
    "gulab jamun": 60, "rasgulla": 60, "rasmalai": 60,
    "jalebi": 50, "mysore pak": 40, "kheer": 100,
    "besan ladoo": 40, "gajar ka halwa": 80, "sooji ka halwa": 80,
    "puran poli": 80, "shahi tukda": 60, "white chocolate": 30,
    # ── Juices / drinks ──
    "aloe vera juice": 100, "amla juice": 100, "karela juice": 100,
    "cold drinks": 250, "sweetened drinks": 250,
    # ── Other ──
    "honey": 15, "maple syrup": 15, "agave nectar": 15, "giloy": 10,
}

# Applied only to foods that data/food_basis.csv marks raw. A cooked_factor on the
# food's own row wins; these name keywords cover the grains that have none.
# For these, effective_calories = cal_per_100g * serving_g / 100 * factor
# factor < 1 compensates for water absorption during cooking.
_DRY_TO_COOKED_FACTOR: dict[str, float] = {
    "oats": 0.27,      # 40g dry → ~150g cooked; cal density drops ~73%
    "bajra": 0.35,
    "wheat": 0.35,
    "ragi": 0.35,
    "jowar": 0.35,
    "barley": 0.40,
    "corn": 0.40,
    "quinoa": 0.40,
    "farro": 0.40,
}


def _has_word(name_lower: str, key: str) -> bool:
    """True when *key* appears in *name_lower* as a whole word, allowing a plural s/es."""
    return re.search(rf"(?<![a-z0-9]){re.escape(key)}(?:s|es)?(?![a-z0-9])", name_lower) is not None


def _lookup_by_name(table: dict[str, float], food_name: str) -> float | None:
    """Exact name first, then a table key appearing as a whole word (optional plural).

    Raw substring matching gave "Classic club sandwich" the 200 g "lassi" serving,
    "Wheatgrass Juice" the dry-wheat factor and "Cornflakes" the dry-corn factor.
    """
    name_lower = food_name.strip().lower()
    if name_lower in table:
        return table[name_lower]
    for key, value in table.items():
        if _has_word(name_lower, key):
            return value
    return None


def _load_raw_foods() -> dict[str, float | None]:
    """Raw/dry foods and their own cooked_factor, if any. A blank basis in the file means unknown."""
    path = Path(__file__).resolve().parents[3] / "data" / "food_basis.csv"
    with path.open(encoding="utf-8", newline="") as f:
        return {
            r["name"].strip().casefold(): float(r["cooked_factor"]) if r["cooked_factor"] else None
            for r in csv.DictReader(f) if r["nutrient_basis"] == "raw"
        }


_RAW_FOODS = _load_raw_foods()


def _dry_cooked_factor(food_name: str) -> float:
    """Return calorie correction factor for dry-state nutrient data."""
    key = food_name.strip().casefold()
    if key not in _RAW_FOODS:
        return 1.0  # cooked or unknown: never scale
    return _RAW_FOODS[key] or _lookup_by_name(_DRY_TO_COOKED_FACTOR, food_name) or 1.0


_GROUP_SERVING_GRAMS: dict[str, float] = {
    "PRIMARY": 120, "PROTEIN": 120, "VEGETABLE": 120,
    "CONDIMENT": 10, "FRUIT": 150, "OTHER": 100,
}


def get_serving_grams(food_name: str, category_group: str) -> float:
    """Return typical single-meal portion in grams."""
    grams = _lookup_by_name(_FOOD_SERVING_GRAMS, food_name)
    if grams is None:
        grams = _GROUP_SERVING_GRAMS.get(category_group, 100.0)
    if category_group == "CONDIMENT":
        # A spice is a spice: "Mango ginger" must not inherit mango's 150 g fruit portion.
        grams = min(grams, CONDIMENT_MAX_PORTION_G)
    return grams


# ---------------------------------------------------------------------------
# Dosha meal template preferences
# ---------------------------------------------------------------------------

DOSHA_MEAL_PREFERENCES: dict[str, dict[str, dict[str, Any]]] = {
    "Kapha": {
        "Breakfast": {
            "boost":   ["millet", "ragi", "bajra", "jowar", "upma", "poha", "moong", "light", "barley"],
            "penalize": ["cream", "cheese", "fried", "sweet", "heavy", "rich", "butter", "halwa", "ladoo", "kheer"],
        },
        "Lunch": {
            "boost":   ["bitter", "leafy", "dal", "sprout", "steamed", "grilled", "salad", "karela"],
            "penalize": ["cream", "fried", "heavy", "rich", "sweet", "malai", "butter"],
        },
        "Dinner": {
            "boost":   ["soup", "light", "steamed", "bitter", "leafy", "dal", "moong"],
            "penalize": ["heavy", "fried", "cream", "cheese", "rich", "biryani", "pulao"],
        },
    },
    "Pitta": {
        "Breakfast": {
            "boost":   ["cooling", "sweet", "coconut", "rice", "oats", "milk", "fig", "raisin"],
            "penalize": ["spicy", "chilli", "hot", "sour", "fermented", "pickle",
                         "vindaloo", "biryani", "handvo", "masala", "achar"],
        },
        "Lunch": {
            "boost":   ["cool", "sweet", "bitter", "astringent", "coconut", "cucumber", "mint"],
            "penalize": ["spicy", "chilli", "hot", "sour", "pickle", "vinegar",
                         "vindaloo", "biryani", "handvo", "masala", "rogan josh",
                         "chole", "chhole", "bhature"],
        },
        "Dinner": {
            "boost":   ["cooling", "light", "sweet", "milk", "ghee", "basmati"],
            "penalize": ["spicy", "chilli", "hot", "sour", "fried", "fermented",
                         "vindaloo", "biryani", "handvo", "masala", "rogan josh"],
        },
    },
    "Vata": {
        "Breakfast": {
            "boost":   ["warm", "oats", "ghee", "sweet", "nut", "milk", "porridge", "banana", "date"],
            "penalize": ["raw", "cold", "dry", "bitter", "cracker"],
        },
        "Lunch": {
            "boost":   ["warm", "dal", "ghee", "oil", "soupy", "root", "sweet potato", "carrot"],
            "penalize": ["raw", "cold", "dry", "salad"],
        },
        "Dinner": {
            "boost":   ["warm", "soupy", "cooked", "root", "sweet", "stew", "khichdi"],
            "penalize": ["raw", "cold", "dry", "heavy", "fried"],
        },
    },
}


def template_bonus(food_name: str, meal_type: str, dominant_doshas: list[str]) -> float:
    """Small score bonus/penalty from dosha meal-template preferences."""
    bonus = 0.0
    name_lower = food_name.lower()
    for dosha in dominant_doshas:
        prefs = DOSHA_MEAL_PREFERENCES.get(dosha, {}).get(meal_type, {})
        if not prefs:
            continue
        for kw in prefs.get("boost", []):
            if kw in name_lower:
                bonus += 0.12
                break
        for kw in prefs.get("penalize", []):
            if kw in name_lower:
                bonus -= 0.20
                break
    return bonus


# ---------------------------------------------------------------------------
# Meal structure constraints (deterministic: use max_items)
# ---------------------------------------------------------------------------

MEAL_STRUCTURE: dict[str, dict[str, Any]] = {
    "Breakfast": {
        "max_items": 4,
        "required_groups": ["PRIMARY"],
        "slot_priority": ["PRIMARY", "PROTEIN", "FRUIT", "CONDIMENT"],
        "max_per_group": {"PRIMARY": 1, "CONDIMENT": 1, "OTHER": 0},
        "cal_budget": 500,  # kcal target for this meal
    },
    "Lunch": {
        "max_items": 5,
        "required_groups": ["PRIMARY"],
        "slot_priority": ["PRIMARY", "VEGETABLE", "PROTEIN", "CONDIMENT"],
        "max_per_group": {"PRIMARY": 1, "CONDIMENT": 2, "OTHER": 0},
        "cal_budget": 650,
    },
    "Dinner": {
        "max_items": 4,
        "required_groups": ["PRIMARY", "VEGETABLE"],
        "slot_priority": ["PRIMARY", "VEGETABLE", "PROTEIN", "CONDIMENT"],
        "max_per_group": {"PRIMARY": 1, "CONDIMENT": 1, "OTHER": 0},
        "cal_budget": 550,
    },
}


# ---------------------------------------------------------------------------
# Output types
# ---------------------------------------------------------------------------

@dataclass
class ScoredEntry:
    """A food item with all its computed scores — input to optimizer."""
    food: Food
    composite_score: float
    kg_score: float
    aggravation_penalty: float
    kg_component: float
    rule_effect: str | None
    rule_score: float
    rule_component: float
    taste_dosha_score: float
    nutrient_alignment_score: float
    viruddha_risk_penalty: float
    pathya_apathya_class: str | None
    pathya_apathya_reason: str | None
    pathya_component: float
    ml_score_raw: float = 50.0        # ML model prediction (0-100)
    ml_component: float = 0.0         # ML component (-1...+1)

    # Filled during pick
    pairwise_viruddha_penalty: float = 0.0
    template_bonus_val: float = 0.0
    quantity_scale: float = 1.0          # Fix C: portion multiplier for calorie enforcement


@dataclass
class MealBuild:
    """Result of building one meal."""
    meal_type: str
    selected: list[ScoredEntry]
    group_composition: dict[str, int]
    viruddha_warnings: list[Warning]
    why_this_meal: str


# ---------------------------------------------------------------------------
# Meal explanation helpers
# ---------------------------------------------------------------------------

def _item_explanation(
    food_name: str,
    category_group: str,
    rule_effect: str | None,
    pathya_class: str | None,
    dominant_doshas: list[str],
) -> str:
    dosha_str = "/".join(dominant_doshas) if dominant_doshas else "Tridosha"
    parts: list[str] = []
    if rule_effect == "Pacifies":
        parts.append(f"pacifies {dosha_str}")
    elif rule_effect == "Moderate":
        parts.append(f"moderately supports {dosha_str}")
    elif rule_effect == "Aggravates":
        parts.append(f"(caution: may aggravate {dosha_str})")
    if pathya_class == "Pathya":
        parts.append("wholesome (Pathya)")
    elif pathya_class == "Apathya":
        parts.append("use sparingly (Apathya)")
    role_desc = {
        "PRIMARY":   "provides foundational carbohydrates",
        "PROTEIN":   "supports tissue building (Dhatu)",
        "VEGETABLE": "adds fiber and micronutrients",
        "CONDIMENT": "enhances digestion (Agni)",
        "FRUIT":     "provides natural sweetness and vitamins",
        "OTHER":     "supplementary item",
    }
    if category_group in role_desc:
        parts.append(role_desc[category_group])
    if not parts:
        return f"{food_name}: neutral choice for {dosha_str}"
    return f"{food_name}: " + "; ".join(parts)


def _meal_explanation(
    meal_type: str,
    food_names: list[str],
    group_counts: dict[str, int],
    dominant_doshas: list[str],
) -> str:
    dosha_str = "/".join(dominant_doshas) if dominant_doshas else "Tridosha"
    prefs = (
        DOSHA_MEAL_PREFERENCES
        .get(dominant_doshas[0] if dominant_doshas else "Vata", {})
        .get(meal_type, {})
    )
    lines = [f"{meal_type} for {dosha_str} constitution:"]
    comp_parts: list[str] = []
    if group_counts.get("PRIMARY", 0):
        comp_parts.append(f"{group_counts['PRIMARY']} grain(s)")
    if group_counts.get("PROTEIN", 0):
        comp_parts.append(f"{group_counts['PROTEIN']} protein(s)")
    if group_counts.get("VEGETABLE", 0):
        comp_parts.append(f"{group_counts['VEGETABLE']} vegetable(s)")
    if comp_parts:
        lines.append("• Composition: " + ", ".join(comp_parts))
    boost = prefs.get("boost", [])[:3]
    penalize = prefs.get("penalize", [])[:3]
    if boost:
        lines.append(f"• Favors: {', '.join(boost)}")
    if penalize:
        lines.append(f"• Minimizes: {', '.join(penalize)}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# The Optimizer
# ---------------------------------------------------------------------------

class MealOptimizer:
    """
    Deterministic, structure-aware greedy meal builder.

    All inputs are pre-scored ScoredEntry objects.
    The optimizer applies pairwise viruddha penalty and template bonus
    at pick time so selection is fully reproducible.
    """

    def __init__(self, viruddha_engine: ViruddhaEngine) -> None:
        self._viruddha = viruddha_engine

    def build_meal(
        self,
        scored_pool: list[ScoredEntry],
        meal_type: str,
        dominant_doshas: list[str],
        used_food_ids: set[int],
    ) -> MealBuild:
        if not scored_pool:
            return MealBuild(
                meal_type=meal_type, selected=[], group_composition={},
                viruddha_warnings=[], why_this_meal="No candidates available.",
            )

        structure = MEAL_STRUCTURE.get(meal_type, MEAL_STRUCTURE["Lunch"])
        max_items: int = structure["max_items"]
        required_groups: list[str] = structure["required_groups"]
        slot_priority: list[str] = structure["slot_priority"]
        max_per_group: dict[str, int] = structure.get("max_per_group", {})

        # Build a candidate pool — prefer foods not used in previous meals
        pool_size = max(max_items * 6, 24)
        fresh = [e for e in scored_pool if e.food.id not in used_food_ids][:pool_size]
        if len(fresh) < max_items * 2:
            reuse = [e for e in scored_pool if e.food.id in used_food_ids][: pool_size - len(fresh)]
            fresh.extend(reuse)

        # Guarantee at least 3 candidates per required group
        existing_ids = {e.food.id for e in fresh}
        for rg in required_groups:
            in_pool = [e for e in fresh if get_category_group(e.food.category, e.food.name) == rg]
            if len(in_pool) < 3:
                extras = [
                    e for e in scored_pool
                    if e.food.id not in existing_ids
                    and e.food.id not in used_food_ids
                    and get_category_group(e.food.category, e.food.name) == rg
                ][:6]
                if not extras:
                    # Fix B3: no fresh alternatives for this required group — must reuse.
                    # Log explicitly so pool-size issues are visible in the logs.
                    reused_extras = [
                        e for e in scored_pool
                        if e.food.id not in existing_ids
                        and get_category_group(e.food.category, e.food.name) == rg
                    ][:6]
                    if reused_extras:
                        logger.warning(
                            "[Optimizer] %s: no fresh %s foods — reusing %d from "
                            "previous meals (pool too small; check food DB coverage)",
                            meal_type, rg, len(reused_extras),
                        )
                    extras = reused_extras
                fresh.extend(extras)
                existing_ids.update(e.food.id for e in extras)

        selected: list[ScoredEntry] = []
        selected_foods: list[Food] = []
        group_counts: dict[str, int] = {}
        running_cal: float = 0.0
        cal_budget: float = structure.get("cal_budget", 600)
        # Allow 15% overshoot — hard stop after that
        cal_hard_cap: float = cal_budget * 1.15

        def _est_cal(entry: ScoredEntry) -> float:
            """Estimate effective calories for a food at its serving size."""
            cg = get_category_group(entry.food.category, entry.food.name)
            sg = get_serving_grams(entry.food.name, cg)
            factor = _dry_cooked_factor(entry.food.name)
            return (float(entry.food.calories or 0) * sg / 100.0) * factor

        def _pick_group(group: str) -> ScoredEntry | None:
            candidates = [
                e for e in fresh
                if e.food.id not in {f.id for f in selected_foods}
                and get_category_group(e.food.category, e.food.name) == group
                and (running_cal + _est_cal(e)) <= cal_hard_cap
            ]
            return self._best_from_candidates(candidates, selected_foods, meal_type, dominant_doshas)

        def _pick_best() -> ScoredEntry | None:
            candidates = [
                e for e in fresh
                if e.food.id not in {f.id for f in selected_foods}
                and (running_cal + _est_cal(e)) <= cal_hard_cap
                and not (
                    get_category_group(e.food.category, e.food.name) in max_per_group
                    and group_counts.get(
                        get_category_group(e.food.category, e.food.name), 0
                    ) >= max_per_group[get_category_group(e.food.category, e.food.name)]
                )
            ]
            return self._best_from_candidates(candidates, selected_foods, meal_type, dominant_doshas)

        # Phase 1: Fill required groups
        for rg in required_groups:
            if len(selected) >= max_items:
                break
            entry = _pick_group(rg)
            if entry:
                selected.append(entry)
                selected_foods.append(entry.food)
                running_cal += _est_cal(entry)
                cg = get_category_group(entry.food.category, entry.food.name)
                group_counts[cg] = group_counts.get(cg, 0) + 1

        # Phase 2: Fill priority slots (skip groups already at cap)
        for pg in slot_priority:
            if len(selected) >= max_items or running_cal >= cal_budget:
                break
            if pg in max_per_group and group_counts.get(pg, 0) >= max_per_group[pg]:
                continue
            entry = _pick_group(pg)
            if entry:
                selected.append(entry)
                selected_foods.append(entry.food)
                running_cal += _est_cal(entry)
                cg = get_category_group(entry.food.category, entry.food.name)
                group_counts[cg] = group_counts.get(cg, 0) + 1

        # Phase 3: Fill remaining slots up to calorie budget
        while len(selected) < max_items and running_cal < cal_budget:
            entry = _pick_best()
            if not entry:
                break
            selected.append(entry)
            selected_foods.append(entry.food)
            running_cal += _est_cal(entry)
            cg = get_category_group(entry.food.category, entry.food.name)
            group_counts[cg] = group_counts.get(cg, 0) + 1

        # Register in cross-meal tracker
        for f in selected_foods:
            used_food_ids.add(f.id)

        # Check meal-level viruddha violations
        viruddha_warnings = ViruddhaEngine().check_meal(selected_foods)

        # Meal explanation
        why = _meal_explanation(
            meal_type,
            [e.food.name for e in selected],
            group_counts,
            dominant_doshas,
        )

        return MealBuild(
            meal_type=meal_type,
            selected=selected,
            group_composition=group_counts,
            viruddha_warnings=viruddha_warnings,
            why_this_meal=why,
        )

    def _best_from_candidates(
        self,
        candidates: list[ScoredEntry],
        selected_foods: list[Food],
        meal_type: str,
        dominant_doshas: list[str],
    ) -> ScoredEntry | None:
        if not candidates:
            return None
        best_entry: ScoredEntry | None = None
        best_value = -math.inf
        for entry in candidates:
            pairwise = self._viruddha.pairwise_penalty(selected_foods, entry.food)
            tb = template_bonus(entry.food.name, meal_type, dominant_doshas)
            adjusted = entry.composite_score + pairwise + tb
            if adjusted > best_value:
                best_value = adjusted
                best_entry = entry
        if best_entry is not None:
            best_entry.pairwise_viruddha_penalty = self._viruddha.pairwise_penalty(
                selected_foods, best_entry.food
            )
            best_entry.template_bonus_val = template_bonus(
                best_entry.food.name, meal_type, dominant_doshas
            )
        return best_entry

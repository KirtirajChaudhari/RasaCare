import random
import logging
import math
from sqlalchemy.orm import Session
from app.models.food import Food
from app.models.patient import Patient
from app.models.diet_plan import DietPlan, DietPlanVersion
from typing import List, Dict, Optional, Set, Tuple, Any
from app.services.dosha_rules import DoshaRulesEngine
from app.services.pathya_apathya import PathyaApathyaEngine
from app.core.config import settings

try:
    from app.services.kg_service import KGService, KGWarning, Severity
    _KG_AVAILABLE = True
except Exception:
    _KG_AVAILABLE = False

logger = logging.getLogger(__name__)

DEFAULT_SCORE_WEIGHTS = {
    "dosha_rule": 0.30,
    "kg": 0.25,
    "nutrient": 0.20,
    "viruddha": 0.10,
    "pathya_apathya": 0.15,  # Wholesome/Unwholesome classification
}

PAIR_VIRUDDHA_PENALTY = -0.8

# Minimum number of unique candidates needed for healthy meal diversity.
# If strict rasa/virya filtering yields fewer candidates, filters are relaxed.
MIN_CANDIDATE_THRESHOLD = 8

# ---------------------------------------------------------------------------
# MEAL STRUCTURE CONSTRAINTS
# ---------------------------------------------------------------------------
# Define realistic meal composition rules by food category.
# This prevents meals from being all spices or condiments.
#
# Category groups:
#   - PRIMARY: Main carb sources (grains, regional dishes)
#   - PROTEIN: Protein sources (pulses, dairy, legumes)
#   - VEGETABLE: Vegetables and greens
#   - CONDIMENT: Spices, oils, herbs (limited per meal)
#   - FRUIT: Fruits (optional)
# ---------------------------------------------------------------------------

CATEGORY_GROUPS = {
    "PRIMARY": {"Grain", "Grains", "Cereal", "Millet"},
    "PROTEIN": {"Pulse", "Dairy", "Legumes", "Pulse Flour", "Animal", "Nut", "Seed"},
    "VEGETABLE": {"Vegetable"},
    "CONDIMENT": {"Spice", "Oil", "Herb", "Herb/Prep", "Condiment", "Resin"},
    "FRUIT": {"Fruit", "Fruit/Herb"},
    "OTHER": {"Beverage", "Sweetener", "Fat"},
    "DISH": {"North Indian", "South Indian", "East Indian", "West Indian", "Dish"},
}

# Keyword rules to classify regional-cuisine foods into a meal-role.
# Checked in order; first match wins.
_KEYWORD_ROLE_MAP = [
    # Condiments / spices / seasonings / herbs
    ({"chilli", "chili", "pepper", "masala", "pickle", "chutney", "papad",
      "mustard seed", "asafoetida", "hing", "clove", "cardamom", "cinnamon",
      "cumin", "turmeric", "fenugreek", "bay leaf", "saffron", "nutmeg",
      "ajwain", "fennel seed", "poppy seed", "star anise", "mace",
      "oregano", "rosemary", "thyme", "sage", "tarragon",
      "curry leaves", "curry leaf", "giloy", "rock salt", "black salt",
      "salt", "vinegar"}, "CONDIMENT"),
    # Herbs / garnishes
    ({"parsley", "coriander leaf", "cilantro", "mint leaf", "basil", "dill",
      "curry leaf", "aloe vera"}, "CONDIMENT"),
    # Oils / fats
    ({"oil", "ghee", "butter"}, "CONDIMENT"),
    # Fruits (check before PRIMARY to avoid mis-classifying tamarind etc.)
    ({"mango", "banana", "apple", "papaya", "guava", "pomegranate",
      "orange", "grape", "melon", "watermelon", "pineapple", "lychee",
      "litchi", "persimmon", "fig", "date", "plum", "pear", "peach",
      "cherry", "berry", "coconut", "jackfruit", "custard apple", "chikoo",
      "sapota", "amla", "jamun", "tamarind", "starfruit", "star fruit",
      "kiwi", "passion fruit", "dragon fruit", "mulberry", "gooseberry",
      "nectarine", "apricot", "sugarcane"}, "FRUIT"),
    # Sweeteners / desserts / chocolates → OTHER
    ({"chocolate", "sugar", "jaggery", "honey", "maple syrup", "agave",
      "jalebi", "halwa", "ladoo", "gulab jamun", "rasgulla", "rasmalai",
      "kheer", "mysore pak", "shahi tukda", "puran poli", "barfi"}, "OTHER"),
    # Primary - grains & actual staple DISHES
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
    # Protein + dairy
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

def _get_category_group(category: str | None, food_name: str | None = None) -> str:
    """Map a food to its logical meal-role group.
    
    For explicit food-group categories (Grain, Vegetable, Spice, etc.) the mapping
    is straightforward. For regional-cuisine categories (North/South/East/West Indian)
    we fall back to keyword matching on the food name.
    """
    if not category:
        return "OTHER"
    
    # Direct match for food-group categories
    for group_name, categories in CATEGORY_GROUPS.items():
        if group_name == "DISH":
            continue  # Handle dishes separately with keyword matching
        if category in categories:
            return group_name
    
    # Regional cuisine or "Dish" — classify by food name keywords
    if category in CATEGORY_GROUPS["DISH"] and food_name:
        name_lower = food_name.lower()
        for keywords, role in _KEYWORD_ROLE_MAP:
            for kw in keywords:
                if kw in name_lower:
                    return role
        # Default: regional dishes without keyword match → treat as PRIMARY
        # (likely an actual prepared dish like Biryani, Khichdi, etc.)
        return "PRIMARY"
    
    return "OTHER"


# ---------------------------------------------------------------------------
# PORTION INTELLIGENCE
# ---------------------------------------------------------------------------
# Typical meal-portion size in grams.  Values represent what a person
# actually eats in one sitting (not the per-100 g nutrition unit).
#
# Source: NIN Hyderabad recommended dietary guidelines, ICMR-NIN 2020,
# common Indian household measures.
# ---------------------------------------------------------------------------

_FOOD_SERVING_GRAMS: Dict[str, float] = {
    # ── Indian breads (2-3 pieces per meal) ──
    "jowar roti": 120,  "roti": 120,  "chapati": 120,  "naan": 80,
    "thepla": 100,  "puri": 80,  "puri bhaji": 200,  "bhakri": 100,
    "paratha": 80,
    # ── South-Indian staples ──
    "idli": 120,  "masala dosa": 100,  "dosa": 100,  "appam": 120,
    "uttapam": 120,  "pongal": 200,
    # ── Grains / cereals (cooked portions) ──
    "ragi": 150,  "bajra": 150,  "jowar": 150,  "rice": 200,
    "basmati rice": 200,  "farro": 150,  "quinoa": 150,  "oats": 200,
    "barley": 150,  "wheat": 150,  "corn": 150,
    # ── Prepared grain dishes ──
    "poha": 200,  "upma": 200,  "biryani": 250,  "kashmiri pulao": 200,
    "khichdi": 200,  "pulao": 200,  "rajma chawal": 250,
    "dal bati churma": 200,  "chole kulche": 200,  "chhole bhature": 200,
    # ── Dals (cooked, with water) ──
    "dal makhani": 200,  "dal tadka": 200,  "palak dal": 200,
    "chana dal": 200,  "rasam": 200,
    # ── Curries / sabzi ──
    "aloo gobi": 150,  "baingan bharta": 150,  "bhindi masala": 150,
    "malai kofta": 150,  "vegetable korma": 150,  "dum aloo": 150,
    "avial": 150,  "pav bhaji": 200,  "mutton curry": 150,
    "rogan josh": 150,  "chicken tikka masala": 150,
    "tandoori chicken": 150,  "vindaloo": 150,
    # ── Snacks ──
    "pakora": 80,  "samosa chaat": 100,  "vada": 80,
    "bhel puri": 100,  "sev puri": 80,  "pani puri": 100,
    "dahi puri": 100,  "raj kachori": 80,  "misal pav": 200,
    "fafda": 80,  "dhokla": 120,  "handvo": 120,
    # ── Composite plates ──
    "thali": 350,
    # ── Dairy & beverages ──
    "lassi": 200,  "chaas": 200,  "raita": 100,  "milk": 200,
    "curd": 150,  "yogurt": 150,  "cottage cheese": 50,
    "cheddar": 30,  "mozzarella": 30,  "feta": 30,  "paneer": 80,
    # ── Nuts / seeds (small handful) ──
    "almond": 30,  "walnut": 30,  "cashew": 30,  "pistachio": 30,
    "peanut": 30,  "brazil nut": 20,  "hazelnut": 30,  "macadamia": 30,
    "sesame": 15,  "flaxseed": 15,  "chia": 15,
    # ── Fruits ──
    "banana": 120,  "apple": 150,  "mango": 150,  "papaya": 150,
    "watermelon": 200,  "pomegranate": 150,  "guava": 150,  "orange": 150,
    "grape": 150,  "pineapple": 150,  "blueberry": 100,  "cherry": 100,
    "kiwi": 100,  "passion fruit": 100,  "persimmon": 150,  "litchi": 100,
    "fig": 50,  "date": 30,  "amla": 50,  "coconut": 50,  "citrus": 150,
    # ── Vegetables ──
    "artichoke": 120,  "brussels sprouts": 150,  "broccoli": 150,
    "spinach": 100,  "cucumber": 100,  "tomato": 100,  "onion": 50,
    "carrot": 100,  "potato": 150,  "sweet potato": 150,
    "green beans": 100,  "leafy greens": 100,  "bok choy": 100,
    # ── Proteins ──
    "tofu": 100,  "egg": 100,  "chicken": 150,  "fish": 150,
    "mutton": 150,  "kidney beans": 150,  "black-eyed peas": 150,
    "soya chunks": 50,  "lentil": 150,  "moong dal": 150,
    # ── Condiments / spices (very small) ──
    "green chilli": 5,  "garlic": 10,  "ginger": 10,  "turmeric": 3,
    "black pepper": 2,  "cumin": 3,  "mustard seed": 3,
    "bay leaf": 2,  "oregano": 3,  "cilantro": 10,  "mint": 10,
    "parsley": 10,  "chutney": 30,  "rock salt": 2,  "black salt": 2,
    "salt (table)": 2,
    # ── Oils / fats ──
    "ghee": 10,  "sunflower oil": 10,  "peanut oil": 10,
    "coconut oil": 10,  "olive oil": 10,  "sesame oil": 10,
    # ── Sweets (small dessert portion) ──
    "gulab jamun": 60,  "rasgulla": 60,  "rasmalai": 60,
    "jalebi": 50,  "mysore pak": 40,  "kheer": 100,
    "besan ladoo": 40,  "gajar ka halwa": 80,  "sooji ka halwa": 80,
    "puran poli": 80,  "shahi tukda": 60,  "white chocolate": 30,
    # ── Juices / drinks ──
    "aloe vera juice": 100,  "amla juice": 100,  "karela juice": 100,
    "cold drinks": 250,  "sweetened drinks": 250,
    # ── Other ──
    "honey": 15,  "maple syrup": 15,  "agave nectar": 15,  "giloy": 10,
}

_GROUP_SERVING_GRAMS: Dict[str, float] = {
    "PRIMARY":   150,
    "PROTEIN":   150,
    "VEGETABLE": 150,
    "CONDIMENT":  10,
    "FRUIT":     150,
    "OTHER":     100,
}


def _get_serving_grams(food_name: str, category_group: str) -> float:
    """Return typical single-meal portion in grams for *food_name*."""
    name_lower = food_name.lower()
    # Exact match
    if name_lower in _FOOD_SERVING_GRAMS:
        return _FOOD_SERVING_GRAMS[name_lower]
    # Keyword match (e.g. "Kashmiri Pulao" matches "pulao")
    for key, grams in _FOOD_SERVING_GRAMS.items():
        if key in name_lower:
            return grams
    # Group fallback
    return _GROUP_SERVING_GRAMS.get(category_group, 100)


# ---------------------------------------------------------------------------
# DOSHA MEAL TEMPLATES  (Step 2 — clinical polish)
# ---------------------------------------------------------------------------
# Per-dosha, per-meal preferences that give a small score bonus/penalty
# during food selection.  This avoids odd combos like "Misal Pav +
# Brussels Sprouts + Thali" and steers toward Ayurvedically coherent meals.
# ---------------------------------------------------------------------------

DOSHA_MEAL_PREFERENCES: Dict[str, Dict[str, Dict[str, Any]]] = {
    "Kapha": {
        "Breakfast": {
            "boost_keywords":    ["millet", "ragi", "bajra", "jowar", "upma",
                                  "poha", "moong", "light", "barley"],
            "penalize_keywords": ["cream", "cheese", "fried", "sweet", "heavy",
                                  "rich", "butter", "halwa", "ladoo", "kheer"],
        },
        "Lunch": {
            "boost_keywords":    ["bitter", "leafy", "dal", "sprout", "steamed",
                                  "grilled", "salad", "karela"],
            "penalize_keywords": ["cream", "fried", "heavy", "rich", "sweet",
                                  "malai", "butter"],
        },
        "Dinner": {
            "boost_keywords":    ["soup", "light", "steamed", "bitter", "leafy",
                                  "dal", "moong"],
            "penalize_keywords": ["heavy", "fried", "cream", "cheese", "rich",
                                  "biryani", "pulao"],
        },
    },
    "Pitta": {
        "Breakfast": {
            "boost_keywords":    ["cooling", "sweet", "coconut", "rice", "oats",
                                  "milk", "fig", "raisin"],
            "penalize_keywords": ["spicy", "chilli", "hot", "sour", "fermented",
                                  "pickle", "vindaloo"],
        },
        "Lunch": {
            "boost_keywords":    ["cool", "sweet", "bitter", "astringent",
                                  "coconut", "cucumber", "mint"],
            "penalize_keywords": ["spicy", "chilli", "hot", "sour", "pickle",
                                  "vinegar"],
        },
        "Dinner": {
            "boost_keywords":    ["cooling", "light", "sweet", "milk", "ghee",
                                  "basmati"],
            "penalize_keywords": ["spicy", "chilli", "hot", "sour", "fried",
                                  "fermented"],
        },
    },
    "Vata": {
        "Breakfast": {
            "boost_keywords":    ["warm", "oats", "ghee", "sweet", "nut",
                                  "milk", "porridge", "banana", "date"],
            "penalize_keywords": ["raw", "cold", "dry", "bitter", "cracker"],
        },
        "Lunch": {
            "boost_keywords":    ["warm", "dal", "ghee", "oil", "soupy", "root",
                                  "sweet potato", "carrot"],
            "penalize_keywords": ["raw", "cold", "dry", "salad"],
        },
        "Dinner": {
            "boost_keywords":    ["warm", "soupy", "cooked", "root", "sweet",
                                  "stew", "khichdi"],
            "penalize_keywords": ["raw", "cold", "dry", "heavy", "fried"],
        },
    },
}


def _dosha_template_bonus(
    food_name: str,
    meal_type: str,
    dominant_doshas: List[str],
) -> float:
    """Small score bonus/penalty from dosha meal-template preferences."""
    bonus = 0.0
    name_lower = food_name.lower()
    for dosha in dominant_doshas:
        prefs = DOSHA_MEAL_PREFERENCES.get(dosha, {}).get(meal_type, {})
        if not prefs:
            continue
        for kw in prefs.get("boost_keywords", []):
            if kw in name_lower:
                bonus += 0.08
                break
        for kw in prefs.get("penalize_keywords", []):
            if kw in name_lower:
                bonus -= 0.10
                break
    return bonus


# ---------------------------------------------------------------------------
# CALORIE TARGETS  (used for confidence scoring)
# ---------------------------------------------------------------------------
_DAILY_CAL_TARGETS: Dict[str, Tuple[float, float]] = {
    "Kapha": (1600, 2000),
    "Pitta":  (1800, 2200),
    "Vata":   (2000, 2400),
}


# ---------------------------------------------------------------------------
# EXPLANATION GENERATORS  (Step 4 — Doctor UX)
# ---------------------------------------------------------------------------

def _generate_item_explanation(
    food_name: str,
    category_group: str,
    rule_effect: str,
    pathya_class: str,
    dominant_doshas: List[str],
) -> str:
    """Generate a concise Ayurvedic explanation for why this food was chosen."""
    dosha_str = "/".join(dominant_doshas) if dominant_doshas else "Tridosha"
    parts = []

    # Dosha effect
    if rule_effect == "Pacifies":
        parts.append(f"pacifies {dosha_str}")
    elif rule_effect == "Moderate":
        parts.append(f"moderately supports {dosha_str}")
    elif rule_effect == "Aggravates":
        parts.append(f"(caution: may aggravate {dosha_str})")

    # Pathya status
    if pathya_class == "Pathya":
        parts.append("wholesome (Pathya)")
    elif pathya_class == "Apathya":
        parts.append("use sparingly (Apathya)")

    # Meal role
    role_desc = {
        "PRIMARY": "provides foundational carbohydrates",
        "PROTEIN": "supports tissue building (Dhatu)",
        "VEGETABLE": "adds fiber and micronutrients",
        "CONDIMENT": "enhances digestion (Agni)",
        "FRUIT": "provides natural sweetness and vitamins",
        "OTHER": "supplementary item",
    }
    if category_group in role_desc:
        parts.append(role_desc[category_group])

    if not parts:
        return f"{food_name}: neutral choice for {dosha_str}"

    return f"{food_name}: " + "; ".join(parts)


def _generate_meal_explanation(
    meal_type: str,
    food_names: List[str],
    group_counts: Dict[str, int],
    dominant_doshas: List[str],
) -> str:
    """Generate a clinical summary of why this meal composition works."""
    dosha_str = "/".join(dominant_doshas) if dominant_doshas else "Tridosha"
    prefs = DOSHA_MEAL_PREFERENCES.get(dominant_doshas[0] if dominant_doshas else "Vata", {}).get(meal_type, {})

    lines = [f"{meal_type} for {dosha_str} constitution:"]

    # Composition summary
    comp_parts = []
    if group_counts.get("PRIMARY", 0):
        comp_parts.append(f"{group_counts['PRIMARY']} grain(s)")
    if group_counts.get("PROTEIN", 0):
        comp_parts.append(f"{group_counts['PROTEIN']} protein(s)")
    if group_counts.get("VEGETABLE", 0):
        comp_parts.append(f"{group_counts['VEGETABLE']} vegetable(s)")
    if comp_parts:
        lines.append("• Composition: " + ", ".join(comp_parts))

    # Dosha-specific guidance
    boost = prefs.get("boost_keywords", [])[:3]
    avoid = prefs.get("penalize_keywords", [])[:3]
    if boost:
        lines.append(f"• Favors: {', '.join(boost)}")
    if avoid:
        lines.append(f"• Minimizes: {', '.join(avoid)}")

    return "\n".join(lines)


MEAL_STRUCTURE = {
    "Breakfast": {
        "min_items": 2,
        "max_items": 4,
        "required_groups": ["PRIMARY"],
        "slot_priority": ["PRIMARY", "PROTEIN", "FRUIT", "CONDIMENT"],
        "max_per_group": {"CONDIMENT": 1, "OTHER": 0},
    },
    "Lunch": {
        "min_items": 3,
        "max_items": 5,
        "required_groups": ["PRIMARY"],
        "slot_priority": ["PRIMARY", "VEGETABLE", "PROTEIN", "CONDIMENT"],
        "max_per_group": {"CONDIMENT": 2, "OTHER": 0},
    },
    "Dinner": {
        "min_items": 2,
        "max_items": 4,
        "required_groups": ["PRIMARY", "VEGETABLE"],
        "slot_priority": ["PRIMARY", "VEGETABLE", "PROTEIN", "CONDIMENT"],
        "max_per_group": {"CONDIMENT": 1, "OTHER": 0},
    },
}


def resolve_diet_score_weights() -> Dict[str, float]:
    candidate = {
        "dosha_rule": float(getattr(settings, "DIET_WEIGHT_DOSHA_RULE", DEFAULT_SCORE_WEIGHTS["dosha_rule"])),
        "kg": float(getattr(settings, "DIET_WEIGHT_KG", DEFAULT_SCORE_WEIGHTS["kg"])),
        "nutrient": float(getattr(settings, "DIET_WEIGHT_NUTRIENT", DEFAULT_SCORE_WEIGHTS["nutrient"])),
        "viruddha": float(getattr(settings, "DIET_WEIGHT_VIRUDDHA", DEFAULT_SCORE_WEIGHTS["viruddha"])),
        "pathya_apathya": float(getattr(settings, "DIET_WEIGHT_PATHYA_APATHYA", DEFAULT_SCORE_WEIGHTS["pathya_apathya"])),
    }

    non_negative_sum = sum(max(value, 0.0) for value in candidate.values())
    if non_negative_sum <= 0:
        logger.warning("Invalid DIET_WEIGHT_* values detected. Falling back to defaults.")
        return dict(DEFAULT_SCORE_WEIGHTS)

    return {name: max(value, 0.0) / non_negative_sum for name, value in candidate.items()}

class ViruddhaAharaEngine:
    """
    Engine to check for incompatible food combinations (Viruddha Ahara).
    """
    INCOMPATIBLE_PAIRS = [
        {"milk", "fish"},
        {"milk", "salt"},
        {"milk", "sour_fruits"},
        {"honey", "ghee"},  # Equal quantity
        {"honey", "radish"},
        {"yogurt", "hot_drinks"},
        {"eggs", "milk"},
        {"nightshades", "milk"}, # Potatoes, tomatoes, eggplant, peppers -> with milk
        {"banana", "milk"},
        {"lemon", "milk"},
        {"melon", "milk"},
    ]

    @staticmethod
    def check_compatibility(foods: List[Food]) -> List[str]:
        warnings = []
        food_names = {f.name.lower() for f in foods}
        
        # 1. Check Static Incompatible Pairs
        for pair in ViruddhaAharaEngine.INCOMPATIBLE_PAIRS:
            if pair.issubset(food_names):
                warnings.append(f"Incompatible Combination: {', '.join(pair)}")

        # 2. Check Virya (Potency) Conflict
        viryas = [f.virya.lower() for f in foods if f.virya]
        if "hot" in viryas and "cold" in viryas:
            # Simple check: mixed hot and cold potency
            # Refinement: Allow if Vipaka balances, but for MVP flag it.
            warnings.append("Virya Conflict: Mixing Hot and Cold potency foods.")

        # 3. Check Honey + Heat
        if "honey" in food_names:
            # If any food is "Hot" virya or typically served hot (like Tea/Coffee if we had them)
            # For MVP, check if any 'Hot' virya item is present
            if "hot" in viryas:
                 warnings.append("Honey should not be consumed with heating foods or heated.")

        return warnings

    @staticmethod
    def get_item_flags(food_names: List[str]) -> Dict[str, List[str]]:
        """Return per-food viruddha flags based on selected meal combination."""
        lowered = [name.lower() for name in food_names]
        name_set = set(lowered)
        flags: Dict[str, List[str]] = {name: [] for name in lowered}

        for pair in ViruddhaAharaEngine.INCOMPATIBLE_PAIRS:
            if pair.issubset(name_set):
                pair_label = " + ".join(sorted(pair))
                for item in pair:
                    if item in flags:
                        flags[item].append(f"Viruddha with {pair_label}")

        return flags

class DietGenerator:
    """
    Generates Ayurvedic diet plans based on Patient Prakriti and Attributes.
    """
    def __init__(self, db: Session):
        self.db = db
        self.viruddha_engine = ViruddhaAharaEngine()
        self.dosha_rules = DoshaRulesEngine()
        self.pathya_apathya = PathyaApathyaEngine()
        self.score_weights = resolve_diet_score_weights()
        self._kg: KGService | None = None
        if _KG_AVAILABLE:
            try:
                self._kg = KGService()
            except Exception as exc:
                logger.warning("KG service unavailable (Neo4j down?): %s", exc)

    def _resolve_score_weights(self) -> Dict[str, float]:
        return resolve_diet_score_weights()

    # --- KG helpers (soft-fail, never block diet generation) ---

    def _kg_aggravating_foods(self, prakriti: str) -> Set[str]:
        """Return lowercase food names that aggravate the patient's dominant dosha(s)."""
        if not self._kg:
            return set()
        names: Set[str] = set()
        for dosha in ("Vata", "Pitta", "Kapha"):
            if dosha.lower() in prakriti.lower():
                try:
                    items = self._kg.get_foods_aggravating_dosha(dosha)
                    names.update(n.lower() for n in items)
                except Exception as exc:
                    logger.warning("KG query failed for %s: %s", dosha, exc)
        return names

    def _kg_beneficial_foods(self, prakriti: str) -> Set[str]:
        """Return lowercase food names that pacify or reduce the patient's dominant dosha(s) per KG."""
        if not self._kg:
            return set()
        names: Set[str] = set()
        for dosha in self._dominant_doshas(prakriti):
            try:
                names.update(n.lower() for n in self._kg.get_foods_pacifying_dosha(dosha))
            except Exception:
                pass
            try:
                names.update(n.lower() for n in self._kg.get_foods_reducing_dosha(dosha))
            except Exception:
                pass
        return names

    def _kg_warnings_for_foods(self, food_names: List[str], prakriti: str) -> List[Dict]:
        """Generate severity-leveled, source-cited KG warnings."""
        if not self._kg:
            return []
        try:
            kg_warnings: List[KGWarning] = self._kg.get_kg_warnings_for_foods(food_names, prakriti)
        except Exception as exc:
            logger.warning("KG warnings query failed: %s", exc)
            return []

        results: List[Dict] = []
        seen: Set[Tuple[str, str, str, str]] = set()
        for w in kg_warnings:
            key = (
                (w.food or "").strip().lower(),
                (w.relation or "").strip().lower(),
                (w.dosha or "").strip().lower(),
                (w.source or "").strip(),
            )
            if key in seen:
                continue
            seen.add(key)
            results.append({
                "food": w.food,
                "relation": w.relation,
                "dosha": w.dosha,
                "severity": w.severity.value,
                "source": w.source,
                "explanation": w.explanation,
            })
        return results

    def _kg_score_food(self, food_name: str, prakriti: str) -> float:
        """Return KG compatibility score for a food. 0.0 when KG unavailable."""
        if not self._kg:
            return 0.0
        try:
            return self._kg.score_food(food_name, prakriti)
        except Exception:
            return 0.0

    def _score_food_with_penalty(
        self,
        food: Food,
        prakriti: str,
        aggravating: Set[str],
        rule_effect: str | None,
        dominant_doshas: List[str] | None = None,
    ) -> Dict[str, float | str | None]:
        """Return weighted component scores and a composite score for ranking."""
        kg_score = self._kg_score_food(food.name, prakriti)
        penalty = -1.5 if food.name.lower() in aggravating else 0.0
        rule_score_map = {
            "Pacifies": 1.5,
            "Moderate": 0.3,
            "Neutral": 0.0,
            "Aggravates": -2.0,
            None: 0.0,
        }
        rule_score = rule_score_map.get(rule_effect, 0.0)
        nutrient_alignment = self._nutrient_alignment_score(food, prakriti)
        viruddha_risk_penalty = self._viruddha_risk_penalty(food.name)
        
        # Pathya-Apathya scoring (wholesome/unwholesome classification)
        doshas = dominant_doshas or self._dominant_doshas(prakriti)
        pathya_apathya_score = self.pathya_apathya.score_adjustment(food.name, doshas)
        classification, reason, _ = self.pathya_apathya.classify_food(food.name, doshas)

        kg_component = self._clamp((kg_score + penalty) / 3.0, -1.0, 1.0)
        rule_component = self._clamp(rule_score / 2.0, -1.0, 1.0)
        # Pathya-Apathya is already in [-0.4, 0.25] range, normalize to [-1, 1]
        pathya_component = self._clamp(pathya_apathya_score * 2.5, -1.0, 1.0)

        composite = (
            self.score_weights["dosha_rule"] * rule_component
            + self.score_weights["kg"] * kg_component
            + self.score_weights["nutrient"] * nutrient_alignment
            + self.score_weights["viruddha"] * viruddha_risk_penalty
            + self.score_weights["pathya_apathya"] * pathya_component
        )

        return {
            "composite_score": composite,
            "kg_score": kg_score,
            "aggravation_penalty": penalty,
            "kg_component": kg_component,
            "rule_effect": rule_effect,
            "rule_score": rule_score,
            "rule_component": rule_component,
            "nutrient_alignment_score": nutrient_alignment,
            "viruddha_risk_penalty": viruddha_risk_penalty,
            "pathya_apathya_class": classification,
            "pathya_apathya_reason": reason,
            "pathya_apathya_score": pathya_apathya_score,
            "pathya_component": pathya_component,
        }

    @staticmethod
    def _clamp(value: float, lower: float, upper: float) -> float:
        return max(lower, min(upper, value))

    def _prakriti_nutrient_targets(self, prakriti: str) -> Dict[str, float]:
        defaults = {
            "Vata": {"protein": 8.0, "carbs": 26.0, "fats": 6.0, "fiber": 4.0},
            "Pitta": {"protein": 7.0, "carbs": 20.0, "fats": 5.0, "fiber": 5.0},
            "Kapha": {"protein": 10.0, "carbs": 15.0, "fats": 3.0, "fiber": 6.0},
        }
        dominant = self._dominant_doshas(prakriti)
        if not dominant:
            dominant = ["Vata", "Pitta", "Kapha"]

        targets: Dict[str, float] = {}
        for metric in ("protein", "carbs", "fats", "fiber"):
            targets[metric] = sum(defaults[d][metric] for d in dominant) / len(dominant)
        return targets

    def _nutrient_alignment_score(self, food: Food, prakriti: str) -> float:
        targets = self._prakriti_nutrient_targets(prakriti)
        values = {
            "protein": float(food.protein or 0.0),
            "carbs": float(food.carbs or 0.0),
            "fats": float(food.fats or 0.0),
            "fiber": float(food.fiber or 0.0),
        }

        per_metric_scores: List[float] = []
        for metric, target in targets.items():
            baseline = max(target, 1.0)
            deviation = abs(values[metric] - target) / baseline
            closeness = max(0.0, 1.0 - min(deviation, 1.0))
            per_metric_scores.append(closeness)

        avg_closeness = sum(per_metric_scores) / len(per_metric_scores)
        return (avg_closeness * 2.0) - 1.0

    def _viruddha_risk_penalty(self, food_name: str) -> float:
        name = food_name.lower()
        pair_hits = 0
        for pair in ViruddhaAharaEngine.INCOMPATIBLE_PAIRS:
            if name in pair:
                pair_hits += 1
        return -min(pair_hits / 3.0, 1.0)

    def _pairwise_viruddha_penalty(self, selected_foods: List[Food], candidate: Food) -> float:
        if not selected_foods:
            return 0.0
        names = [f.name for f in selected_foods] + [candidate.name]
        warnings = self.viruddha_engine.check_compatibility([*selected_foods, candidate])
        return float(len(warnings)) * PAIR_VIRUDDHA_PENALTY

    def _compute_diet_confidence(
        self,
        meals: Dict[str, Dict[str, Any]],
        prakriti: str | None = None,
    ) -> Tuple[float, str]:
        """
        Deterministic confidence score in [0, 1] using:
        - selected-food composite scores (35%)
        - KG contribution (25%)
        - viruddha safety (15%)
        - calorie adequacy (15%)
        - meal balance (10%)
        """
        item_scores: List[Dict[str, Any]] = []
        for meal in meals.values():
            item_scores.extend(meal.get("item_scores", []))

        if not item_scores:
            confidence = 0.0
            logger.debug("[DietEngine] Diet confidence computed: %.2f", confidence)
            return confidence, "Low"

        composite_avg = sum(float(item.get("base_composite_score", 0.0)) for item in item_scores) / len(item_scores)
        kg_avg = sum(float(item.get("kg_component", 0.0)) for item in item_scores) / len(item_scores)

        viruddha_penalty_magnitude = sum(
            abs(min(0.0, float(item.get("viruddha_risk_penalty", 0.0))))
            + abs(min(0.0, float(item.get("pairwise_viruddha_penalty", 0.0))))
            for item in item_scores
        ) / len(item_scores)

        composite_norm = self._clamp((composite_avg + 1.0) / 2.0, 0.0, 1.0)
        kg_norm = self._clamp((kg_avg + 1.0) / 2.0, 0.0, 1.0)
        viruddha_safety = self._clamp(1.0 - (viruddha_penalty_magnitude / 2.0), 0.0, 1.0)

        # --- Calorie adequacy (Step 3) ---
        daily_eff_cal = sum(
            float(m.get("effective_calories", 0.0)) for m in meals.values()
        )
        cal_adequacy = 0.5  # default if no prakriti target
        if prakriti:
            dominant = self._dominant_doshas(prakriti)
            if dominant:
                target_range = _DAILY_CAL_TARGETS.get(dominant[0], (1800, 2200))
                low, high = target_range
                if low <= daily_eff_cal <= high:
                    cal_adequacy = 1.0
                elif daily_eff_cal < low:
                    cal_adequacy = max(0.0, daily_eff_cal / low)
                else:  # over high
                    overshoot = (daily_eff_cal - high) / high
                    cal_adequacy = max(0.0, 1.0 - overshoot)

        # --- Meal balance (Step 3): check each meal has PRIMARY ---
        balance_score = 0.0
        for meal_data in meals.values():
            gc = meal_data.get("group_composition", {})
            if gc.get("PRIMARY", 0) >= 1:
                balance_score += 0.33
            if gc.get("PROTEIN", 0) >= 1 or gc.get("VEGETABLE", 0) >= 1:
                balance_score += 0.17
        balance_norm = self._clamp(balance_score, 0.0, 1.0)

        # --- Weighted confidence ---
        confidence = self._clamp(
            (0.35 * composite_norm)
            + (0.25 * kg_norm)
            + (0.15 * viruddha_safety)
            + (0.15 * cal_adequacy)
            + (0.10 * balance_norm),
            0.0,
            1.0,
        )

        if confidence >= 0.75:
            level = "High"
        elif confidence >= 0.40:
            level = "Moderate"
        else:
            level = "Low"

        logger.debug("[DietEngine] Diet confidence computed: %.2f", confidence)
        return confidence, level

    def _dominant_doshas(self, prakriti: str) -> List[str]:
        value = (prakriti or "").lower()
        doshas = []
        for dosha in ("Vata", "Pitta", "Kapha"):
            if dosha.lower() in value:
                doshas.append(dosha)
        return doshas or ["Vata", "Pitta", "Kapha"]

    def _kg_dosha_effect_for_food(self, food_name: str, prakriti: str) -> Dict[str, List[str]]:
        effects: Dict[str, List[str]] = {}
        if not self._kg:
            return effects
        for dosha in self._dominant_doshas(prakriti):
            try:
                records = self._kg.explain_food_dosha(food_name, dosha)
            except Exception:
                records = []
            relations = sorted({str(r.get("relation", "")).strip() for r in records if r.get("relation")})
            if relations:
                effects[dosha] = relations
        return effects

    def _get_dosha_balancing_rasas(self, prakriti: str) -> List[str]:
        prakriti = prakriti.lower()
        if "vata" in prakriti:
            return ["Sweet", "Sour", "Salty"]
        elif "pitta" in prakriti:
            return ["Sweet", "Bitter", "Astringent"]
        elif "kapha" in prakriti:
            return ["Pungent", "Bitter", "Astringent"]
        # Dual doshas - simple intersection/union logic for MVP
        # Vata-Pitta -> Sweet is common. 
        if "vata" in prakriti and "pitta" in prakriti:
             return ["Sweet"] 
        return ["Sweet", "Bitter", "Pungent", "Astringent", "Sour", "Salty"]

    def _get_dosha_balancing_virya(self, prakriti: str) -> List[str]:
         prakriti = prakriti.lower()
         if "pitta" in prakriti:
             return ["Cold"]
         elif "vata" in prakriti or "kapha" in prakriti:
             return ["Hot"]
         return ["Hot", "Cold"]

    def generate_plan(self, patient_id: str) -> Dict:
        patient = self.db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise ValueError("Patient not found")

        prakriti = patient.prakriti
        if not prakriti:
            raise ValueError("Patient Prakriti is not set. Please update patient profile first.")
            
        target_rasas = self._get_dosha_balancing_rasas(prakriti)
        target_viryas = self._get_dosha_balancing_virya(prakriti)
        dominant_doshas = self._dominant_doshas(prakriti)

        # Fetch allowed foods
        # In a real app, this query would be more complex (JSON containment)
        # For MVP, we fetch all and filter in python or basic SQL
        all_foods = self.db.query(Food).all()

        # ────────────────────────────────────────────────────
        # Adaptive Filtering: STRICT → RELAXED → FALLBACK
        # ────────────────────────────────────────────────────
        # Pre-compute sets used across tiers
        allergy_set = set(patient.allergies) if patient.allergies else set()
        kg_beneficial = self._kg_beneficial_foods(prakriti)

        def _is_allergenic(food: Food) -> bool:
            return food.name in allergy_set

        def _is_aggravator(food: Food) -> bool:
            return self.dosha_rules.effect_for_food(food.name, dominant_doshas) == "Aggravates"

        # --- Tier 1: STRICT (rasa + virya + not-aggravating) ---
        tier1: List[Food] = []
        for food in all_foods:
            if _is_allergenic(food):
                continue
            food_rasas = food.rasa if food.rasa else []
            if not any(r in target_rasas for r in food_rasas):
                continue
            if food.virya and food.virya not in target_viryas:
                continue
            if _is_aggravator(food):
                continue
            tier1.append(food)

        if len(tier1) >= MIN_CANDIDATE_THRESHOLD:
            allowed_foods = tier1
            logger.info("[DietEngine] STRICT filter: %d candidates", len(tier1))
        else:
            # --- Tier 2: RELAXED (dosha_effect OR KG pacifies/reduces; no rasa gate) ---
            tier2_ids = {f.id for f in tier1}
            for food in all_foods:
                if food.id in tier2_ids or _is_allergenic(food):
                    continue
                if _is_aggravator(food):
                    continue
                # Accept if dosha_effect is favorable
                rule_eff = self.dosha_rules.effect_for_food(food.name, dominant_doshas)
                if rule_eff in ("Pacifies", "Moderate", "Neutral"):
                    tier2_ids.add(food.id)
                    tier1.append(food)
                    continue
                # Accept if KG says pacifies/reduces for this dosha
                if food.name.lower() in kg_beneficial:
                    tier2_ids.add(food.id)
                    tier1.append(food)
                    continue
                # Accept foods with no Ayurvedic metadata (rasa/virya/dosha_effect)
                # — treat missing data as neutral rather than disqualifying
                has_rasa = bool(food.rasa)
                has_dosha_effect = rule_eff is not None
                if not has_rasa and not has_dosha_effect:
                    tier2_ids.add(food.id)
                    tier1.append(food)

            if len(tier1) >= MIN_CANDIDATE_THRESHOLD:
                allowed_foods = tier1
                logger.warning(
                    "[DietEngine] Candidate pool too small after STRICT filter, "
                    "relaxed to TIER-2 (dosha_effect + KG): %d candidates",
                    len(tier1),
                )
            else:
                # --- Tier 3: FALLBACK (all non-allergenic, non-aggravating) ---
                tier3: List[Food] = [
                    f for f in all_foods
                    if not _is_allergenic(f) and not _is_aggravator(f)
                ]
                allowed_foods = tier3 if tier3 else all_foods
                logger.warning(
                    "[DietEngine] Candidate pool still insufficient, "
                    "FALLBACK to all safe foods: %d candidates",
                    len(allowed_foods),
                )

        aggravating_foods = self._kg_aggravating_foods(prakriti)

        # Composite scoring for intelligent personalization: rules + KG + nutrients + viruddha + pathya-apathya.
        scored_foods: List[Dict[str, Any]] = []
        for food in allowed_foods:
            rule_effect = self.dosha_rules.effect_for_food(food.name, dominant_doshas)
            score = self._score_food_with_penalty(
                food,
                prakriti,
                aggravating_foods,
                rule_effect,
                dominant_doshas,
            )
            scored_foods.append({"food": food, **score})

        # Rank by composite score first, then kg component, then stable food name.
        scored_foods.sort(
            key=lambda x: (
                float(x.get("composite_score", 0.0)),
                float(x.get("kg_component", 0.0)),
                str(x["food"].name).lower(),
            ),
            reverse=True,
        )

        # Compose meals from ranked candidates using pairwise viruddha-aware greedy picks.
        # Track foods used across meals to enforce cross-meal diversity.
        used_food_ids: Set[int] = set()
        breakfast = self._create_meal(scored_foods, "Breakfast", prakriti, used_food_ids)
        lunch = self._create_meal(scored_foods, "Lunch", prakriti, used_food_ids)
        dinner = self._create_meal(scored_foods, "Dinner", prakriti, used_food_ids)
        
        plan = {
            "patient_name": patient.name,
            "prakriti": prakriti,
            "dominant_doshas": dominant_doshas,
            "meals": {
                "breakfast": breakfast,
                "lunch": lunch,
                "dinner": dinner
            },
            "viruddha_warnings": [],
            "kg_warnings": [],
        }
        
        # Validate Compatibility within meals
        if breakfast['foods']:
           plan['viruddha_warnings'].extend(self.viruddha_engine.check_compatibility(breakfast['foods']))
        if lunch['foods']:
             plan['viruddha_warnings'].extend(self.viruddha_engine.check_compatibility(lunch['foods']))
        if dinner['foods']:
             plan['viruddha_warnings'].extend(self.viruddha_engine.check_compatibility(dinner['foods']))

        # KG-powered dosha-aggravation warnings (soft — never blocks generation)
        all_selected_names = (
            [f.name for f in breakfast.get('foods', [])]
            + [f.name for f in lunch.get('foods', [])]
            + [f.name for f in dinner.get('foods', [])]
        )
        plan['kg_warnings'] = self._kg_warnings_for_foods(all_selected_names, prakriti)

        diet_confidence, confidence_level = self._compute_diet_confidence(plan["meals"], prakriti)
        plan["diet_confidence"] = round(diet_confidence, 4)
        plan["confidence_level"] = confidence_level

        # Remove internal 'foods' objects before returning to API
        if 'foods' in breakfast: del breakfast['foods']
        if 'foods' in lunch: del lunch['foods']
        if 'foods' in dinner: del dinner['foods']

        return plan

    # ------------------------------------------------------------------
    # Explanation helpers (Step 4 — Doctor UX)
    # ------------------------------------------------------------------
    def _explain_item(
        self,
        food: Food,
        rule_effect: str,
        pathya_class: str,
        category_group: str,
        dominant_doshas: List[str],
    ) -> str:
        """Delegate to module-level explainer."""
        return _generate_item_explanation(
            food.name, category_group, rule_effect, pathya_class, dominant_doshas
        )

    def _explain_meal(
        self,
        meal_type: str,
        selected_foods: List[Food],
        group_counts: Dict[str, int],
        dominant_doshas: List[str],
    ) -> str:
        """Delegate to module-level explainer."""
        return _generate_meal_explanation(
            meal_type, [f.name for f in selected_foods], group_counts, dominant_doshas
        )

    def _create_meal(
        self,
        scored_foods: List[Dict[str, Any]],
        meal_type: str,
        prakriti: str,
        used_food_ids: Set[int] | None = None,
    ) -> Dict:
        """Build a meal by scoring -> ranking -> composing with category structure.

        The meal composition follows MEAL_STRUCTURE constraints:
        - Required groups must be filled first (e.g., PRIMARY for all meals)
        - Condiments/spices are limited to prevent spice-only meals
        - Slot priority guides which food groups to include
        
        ``used_food_ids`` tracks foods already assigned to earlier meals so we
        avoid repeating the same item across breakfast/lunch/dinner when
        alternatives exist.
        """
        if not scored_foods:
            return {"items": [], "foods": []}

        if used_food_ids is None:
            used_food_ids = set()

        # Get meal structure constraints
        structure = MEAL_STRUCTURE.get(meal_type, MEAL_STRUCTURE["Lunch"])
        min_items = structure["min_items"]
        max_items = structure["max_items"]
        required_groups = structure["required_groups"]
        slot_priority = structure["slot_priority"]
        max_per_group = structure.get("max_per_group", {})

        num_items = random.randint(min_items, max_items)
        pool_size = max(num_items * 6, 24)  # Larger pool for category diversity

        # Prefer foods not yet used in other meals
        fresh_pool = [e for e in scored_foods if e["food"].id not in used_food_ids][:pool_size]
        if len(fresh_pool) < num_items * 2:
            reuse_pool = [e for e in scored_foods if e["food"].id in used_food_ids][:pool_size - len(fresh_pool)]
            fresh_pool.extend(reuse_pool)
        
        # Guarantee each REQUIRED group has at least 3 candidates in the pool.
        # This prevents structure failures when the top-N global list lacks a group.
        existing_ids = {e["food"].id for e in fresh_pool}
        for rg in required_groups:
            group_in_pool = [e for e in fresh_pool if _get_category_group(e["food"].category, e["food"].name) == rg]
            if len(group_in_pool) < 3:
                # Pull best candidates for this group from full scored list,
                # excluding already-pooled AND already-used-in-other-meals
                extras = [e for e in scored_foods
                         if e["food"].id not in existing_ids
                         and e["food"].id not in used_food_ids
                         and _get_category_group(e["food"].category, e["food"].name) == rg][:6]
                if not extras:
                    # If no fresh candidates exist, allow reuse as last resort
                    extras = [e for e in scored_foods
                             if e["food"].id not in existing_ids
                             and _get_category_group(e["food"].category, e["food"].name) == rg][:6]
                fresh_pool.extend(extras)
                existing_ids.update(e["food"].id for e in extras)
        
        # Organize pool by category group
        pool_by_group: Dict[str, List[Dict[str, Any]]] = {}
        for entry in fresh_pool:
            group = _get_category_group(entry["food"].category, entry["food"].name)
            pool_by_group.setdefault(group, []).append(entry)

        selected_entries: List[Dict[str, Any]] = []
        selected_foods: List[Food] = []
        group_counts: Dict[str, int] = {}
        dominant = self._dominant_doshas(prakriti)

        def _pick_best_from_group(group: str, remaining_pool: List[Dict[str, Any]]) -> Dict[str, Any] | None:
            """Pick the best-scoring food from a group considering viruddha + template."""
            group_candidates = [e for e in remaining_pool 
                               if _get_category_group(e["food"].category, e["food"].name) == group
                               and e["food"].id not in {f.id for f in selected_foods}]
            if not group_candidates:
                return None
            
            best_entry = None
            best_value = -math.inf
            for entry in group_candidates:
                candidate_food: Food = entry["food"]
                pair_penalty = self._pairwise_viruddha_penalty(selected_foods, candidate_food)
                tmpl_bonus = _dosha_template_bonus(candidate_food.name, meal_type, dominant)
                adjusted_score = float(entry.get("composite_score", 0.0)) + pair_penalty + tmpl_bonus
                if adjusted_score > best_value:
                    best_value = adjusted_score
                    best_entry = entry
            
            if best_entry:
                base = float(best_entry.get("composite_score", 0.0))
                best_entry["pairwise_viruddha_penalty"] = best_value - base - _dosha_template_bonus(best_entry["food"].name, meal_type, dominant)
                best_entry["template_bonus"] = _dosha_template_bonus(best_entry["food"].name, meal_type, dominant)
            return best_entry

        def _pick_best_overall(remaining_pool: List[Dict[str, Any]]) -> Dict[str, Any] | None:
            """Pick the best-scoring food overall, respecting group limits + template."""
            valid_candidates = []
            for entry in remaining_pool:
                if entry["food"].id in {f.id for f in selected_foods}:
                    continue
                group = _get_category_group(entry["food"].category, entry["food"].name)
                if group in max_per_group and group_counts.get(group, 0) >= max_per_group[group]:
                    continue
                valid_candidates.append(entry)
            
            if not valid_candidates:
                return None
            
            best_entry = None
            best_value = -math.inf
            for entry in valid_candidates:
                candidate_food: Food = entry["food"]
                pair_penalty = self._pairwise_viruddha_penalty(selected_foods, candidate_food)
                tmpl_bonus = _dosha_template_bonus(candidate_food.name, meal_type, dominant)
                adjusted_score = float(entry.get("composite_score", 0.0)) + pair_penalty + tmpl_bonus
                if adjusted_score > best_value:
                    best_value = adjusted_score
                    best_entry = entry
            
            if best_entry:
                base = float(best_entry.get("composite_score", 0.0))
                best_entry["pairwise_viruddha_penalty"] = best_value - base - _dosha_template_bonus(best_entry["food"].name, meal_type, dominant)
                best_entry["template_bonus"] = _dosha_template_bonus(best_entry["food"].name, meal_type, dominant)
            return best_entry

        # Phase 1: Fill REQUIRED groups first
        for required_group in required_groups:
            if len(selected_entries) >= num_items:
                break
            picked = _pick_best_from_group(required_group, fresh_pool)
            if picked:
                selected_entries.append(picked)
                selected_foods.append(picked["food"])
                group = _get_category_group(picked["food"].category, picked["food"].name)
                group_counts[group] = group_counts.get(group, 0) + 1

        # Phase 2: Fill remaining slots according to priority
        for priority_group in slot_priority:
            if len(selected_entries) >= num_items:
                break
            # Check group limits
            if priority_group in max_per_group:
                if group_counts.get(priority_group, 0) >= max_per_group[priority_group]:
                    continue
            
            picked = _pick_best_from_group(priority_group, fresh_pool)
            if picked:
                selected_entries.append(picked)
                selected_foods.append(picked["food"])
                group = _get_category_group(picked["food"].category, picked["food"].name)
                group_counts[group] = group_counts.get(group, 0) + 1

        # Phase 3: Fill any remaining slots with best available (respecting limits)
        while len(selected_entries) < num_items:
            picked = _pick_best_overall(fresh_pool)
            if not picked:
                break
            selected_entries.append(picked)
            selected_foods.append(picked["food"])
            group = _get_category_group(picked["food"].category, picked["food"].name)
            group_counts[group] = group_counts.get(group, 0) + 1

        # Register selected foods in the cross-meal tracker
        for f in selected_foods:
            used_food_ids.add(f.id)

        selected_names = [food.name for food in selected_foods]
        viruddha_flags = self.viruddha_engine.get_item_flags(selected_names)
        dominant = self._dominant_doshas(prakriti)

        # --- Build per-item scores with serving + explanation (Steps 1 & 4) ---
        item_scores = []
        effective_cal = 0.0
        effective_prot = 0.0
        effective_carbs = 0.0
        effective_fats = 0.0
        effective_fiber = 0.0

        for entry in selected_entries:
            food = entry["food"]
            cg = _get_category_group(food.category, food.name)
            sg = _get_serving_grams(food.name, cg)
            mult = sg / 100.0
            eff_cal  = round((food.calories or 0) * mult, 1)
            eff_prot = round((food.protein  or 0) * mult, 1)
            eff_carb = round((food.carbs    or 0) * mult, 1)
            eff_fat  = round((food.fats     or 0) * mult, 1)
            eff_fib  = round((food.fiber    or 0) * mult, 1)

            effective_cal   += eff_cal
            effective_prot  += eff_prot
            effective_carbs += eff_carb
            effective_fats  += eff_fat
            effective_fiber += eff_fib

            # Per-item explanation (Step 4)
            rule_eff = entry.get("rule_effect") or "Neutral"
            pathya_cls = entry.get("pathya_apathya_class", "Unknown")
            pathya_rsn = entry.get("pathya_apathya_reason", "")
            explanation = self._explain_item(food, rule_eff, pathya_cls, cg, dominant)

            item_scores.append(
                {
                    "name": food.name,
                    "category": food.category,
                    "category_group": cg,
                    # Serving intelligence
                    "serving_grams": sg,
                    "effective_calories": eff_cal,
                    "effective_macros": {
                        "protein": eff_prot,
                        "carbs": eff_carb,
                        "fats": eff_fat,
                        "fiber": eff_fib,
                    },
                    # Scoring transparency
                    "total_score": float(entry.get("composite_score", 0.0)) + float(entry.get("pairwise_viruddha_penalty", 0.0)),
                    "base_composite_score": float(entry.get("composite_score", 0.0)),
                    "template_bonus": float(entry.get("template_bonus", 0.0)),
                    "kg_score": float(entry.get("kg_score", 0.0)),
                    "aggravation_penalty": float(entry.get("aggravation_penalty", 0.0)),
                    "kg_component": float(entry.get("kg_component", 0.0)),
                    "dosha_rule_effect": rule_eff,
                    "dosha_rule_score": float(entry.get("rule_score", 0.0)),
                    "dosha_rule_component": float(entry.get("rule_component", 0.0)),
                    "nutrient_alignment_score": float(entry.get("nutrient_alignment_score", 0.0)),
                    "viruddha_risk_penalty": float(entry.get("viruddha_risk_penalty", 0.0)),
                    "pairwise_viruddha_penalty": float(entry.get("pairwise_viruddha_penalty", 0.0)),
                    "dosha_effect": self._kg_dosha_effect_for_food(food.name, prakriti),
                    "viruddha_flags": viruddha_flags.get(food.name.lower(), []),
                    # Clinical context (Step 4)
                    "pathya_class": pathya_cls,
                    "pathya_reason": pathya_rsn,
                    "explanation": explanation,
                }
            )

        # Meal-level explanation (Step 4)
        meal_explanation = self._explain_meal(meal_type, selected_foods, group_counts, dominant)

        return {
            "type": meal_type,
            "items": [f.name for f in selected_foods],
            "foods": selected_foods,
            "item_scores": item_scores,
            "group_composition": dict(group_counts),
            # Raw per-100g sums (backward compat)
            "calories": sum(f.calories for f in selected_foods if f.calories),
            "macros": {
                "protein": sum(f.protein for f in selected_foods if f.protein),
                "carbs": sum(f.carbs for f in selected_foods if f.carbs),
                "fats": sum(f.fats for f in selected_foods if f.fats),
            },
            # Serving-adjusted effective nutrition (Step 1)
            "effective_calories": round(effective_cal, 1),
            "effective_macros": {
                "protein": round(effective_prot, 1),
                "carbs": round(effective_carbs, 1),
                "fats": round(effective_fats, 1),
                "fiber": round(effective_fiber, 1),
            },
            # Clinical explanation (Step 4)
            "why_this_meal": meal_explanation,
        }

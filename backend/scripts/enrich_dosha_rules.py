"""
Enrich dosha_food_rules.csv with data from reference datasets.

Sources:
  - ayurvedic_foods.csv:   100 base ingredients with Rasa, Virya, Vipaka, Dosha_Effect
  - ayurvedic_dataset.csv: 984 composite Indian dishes with same columns
  - new_foods.csv:         317 meal items with dosha +/-/= columns

Produces an enriched dosha_food_rules.csv (Dosha,Category,Item,Effect) and a new
ayurvedic_properties.csv (Item,Rasa,Virya,Vipaka) for rasa/virya/vipaka enrichment.
"""

import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent  # backend/
DATA = BASE / "data"
NEW_FOLDER = BASE.parent / "New folder"

EXISTING_RULES = DATA / "dosha_food_rules.csv"
AYUR_FOODS = NEW_FOLDER / "ayurvedic-diet-chart-main" / "ayurvedic-diet-chart-main" / "data" / "ayurvedic_foods.csv"
AYUR_DISHES = NEW_FOLDER / "ayurvedic-diet-chart-main" / "ayurvedic-diet-chart-main" / "data" / "ayurvedic_dataset.csv"
OJAS_FOODS = NEW_FOLDER / "Ojas.AI-main" / "Ojas.AI-main" / "backend" / "new_foods.csv"

OUT_RULES = DATA / "dosha_food_rules.csv"
OUT_PROPS = DATA / "ayurvedic_properties.csv"

# Category guessing based on keywords
CATEGORY_KEYWORDS = {
    "Grain":     ["rice", "wheat", "barley", "ragi", "jowar", "bajra", "corn", "oats",
                  "quinoa", "farro", "millet", "roti", "chapati", "naan", "bread",
                  "paratha", "dosa", "idli", "upma", "poha", "pongal", "biryani",
                  "pulao", "khichdi", "vermicelli", "semiya", "couscous"],
    "Pulse":     ["dal", "lentil", "moong", "chana", "rajma", "chickpea", "pea",
                  "soybean", "tofu", "bean", "gram", "masoor", "urad", "toor",
                  "chole", "sprout"],
    "Vegetable": ["spinach", "carrot", "cucumber", "broccoli", "cauliflower",
                  "potato", "gourd", "pumpkin", "zucchini", "eggplant", "brinjal",
                  "gobi", "bhindi", "okra", "palak", "methi", "drumstick",
                  "radish", "turnip", "beetroot", "cabbage", "capsicum",
                  "mushroom", "onion", "tomato", "tinda", "lauki", "bitter",
                  "bottle", "sabzi", "korma", "jalfrezi", "kofta"],
    "Fruit":     ["mango", "banana", "apple", "pomegranate", "papaya", "grape",
                  "fig", "date", "pear", "strawberry", "blueberry", "blackberry",
                  "watermelon", "pineapple", "coconut", "orange", "lemon", "lime",
                  "cherry", "peach", "plum", "guava", "amla"],
    "Dairy":     ["milk", "ghee", "butter", "yogurt", "curd", "paneer", "cheese",
                  "cream", "raita"],
    "Spice":     ["ginger", "turmeric", "cumin", "coriander", "cardamom", "pepper",
                  "cinnamon", "clove", "fennel", "fenugreek", "mustard", "saffron",
                  "nutmeg", "asafoetida", "basil", "mint", "curry leaf"],
    "Nut":       ["almond", "cashew", "walnut", "pistachio", "peanut", "sesame",
                  "flax", "chia", "sunflower"],
    "Meat":      ["chicken", "mutton", "fish", "egg", "prawn", "shrimp"],
    "Beverage":  ["tea", "coffee", "juice", "lassi", "buttermilk", "malt"],
    "Oil":       ["sesame oil", "coconut oil", "mustard oil", "olive oil"],
}


def guess_category(name: str) -> str:
    """Assign a broad food category based on name keywords."""
    nl = name.lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in nl:
                return cat
    return "Prepared Dish"


def parse_dosha_effect(text: str) -> list[tuple[str, str]]:
    """
    Parse a Dosha_Effect string like "Balances Vata and Pitta, Increases Kapha"
    into [(dosha, effect), ...].
    
    Returns list of (dosha, 'Pacifies'|'Aggravates'|'Neutral').
    """
    text = text.strip()
    results = []
    doshas_all = ["Vata", "Pitta", "Kapha"]

    # Split on comma/semicolon
    parts = re.split(r"[;,]", text)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        # Find doshas mentioned
        mentioned = [d for d in doshas_all if d.lower() in part.lower()]
        if not mentioned:
            # "Balances all doshas" / "Balances all three doshas"
            if "all" in part.lower():
                mentioned = doshas_all
            else:
                continue

        # Determine effect keyword
        pl = part.lower()
        if any(w in pl for w in ["balance", "reduces", "pacif", "good"]):
            effect = "Pacifies"
        elif any(w in pl for w in ["increase", "aggravate", "elevat", "excite", "rise", "energiz"]):
            effect = "Aggravates"
        elif any(w in pl for w in ["neutral", "adjust", "stabilit"]):
            effect = "Neutral"
        else:
            # If "lightly increases" or "moderately" treat as mild aggravate
            if "light" in pl or "modest" in pl or "slight" in pl:
                effect = "Neutral"
            else:
                effect = "Neutral"

        for d in mentioned:
            results.append((d, effect))
    
    return results


def parse_ojas_symbol(sym: str) -> str:
    """Convert +/-/= to Pacifies/Aggravates/Neutral."""
    sym = sym.strip()
    if sym == "-":
        return "Pacifies"
    elif sym == "+":
        return "Aggravates"
    else:
        return "Neutral"


def main():
    # 1. Load existing rules
    existing: set[tuple[str, str, str, str]] = set()
    with open(EXISTING_RULES, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing.add((row["Dosha"], row["Category"], row["Item"].lower(), row["Effect"]))
    
    print(f"[1] Existing rules: {len(existing)}")

    # 2. Parse ayurvedic_foods.csv (100 base ingredients)
    new_rules: list[tuple[str, str, str, str]] = []
    properties: list[dict] = []

    with open(AYUR_FOODS, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["Food"].strip()
            cat = guess_category(name)
            effects = parse_dosha_effect(row["Dosha_Effect"])
            for dosha, effect in effects:
                key = (dosha, cat, name.lower(), effect)
                if key not in existing:
                    new_rules.append((dosha, cat, name, effect))
                    existing.add(key)
            # Collect Ayurvedic properties
            properties.append({
                "item": name,
                "rasa": row.get("Rasa", ""),
                "virya": row.get("Virya", ""),
                "vipaka": row.get("Vipaka", ""),
            })

    print(f"[2] New rules from ayurvedic_foods.csv: {len(new_rules)}")

    # 3. Parse ayurvedic_dataset.csv (984 composite dishes)
    count_dishes = 0
    with open(AYUR_DISHES, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["Food"].strip()
            cat = guess_category(name)
            effects = parse_dosha_effect(row["Dosha_Effect"])
            for dosha, effect in effects:
                key = (dosha, cat, name.lower(), effect)
                if key not in existing:
                    new_rules.append((dosha, cat, name, effect))
                    existing.add(key)
                    count_dishes += 1
            properties.append({
                "item": name,
                "rasa": row.get("Rasa", ""),
                "virya": row.get("Virya", ""),
                "vipaka": row.get("Vipaka", ""),
            })

    print(f"[3] New rules from ayurvedic_dataset.csv: {count_dishes}")

    # 4. Parse new_foods.csv (317 Ojas.AI items)
    count_ojas = 0
    seen_ojas: set[str] = set()  # deduplicate by name
    with open(OJAS_FOODS, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["Food Name"].strip()
            if name.lower() in seen_ojas:
                continue
            seen_ojas.add(name.lower())
            cat = guess_category(name)
            for dosha_col, dosha_name in [("Vata", "Vata"), ("Pitta", "Pitta"), ("Kapha", "Kapha")]:
                effect = parse_ojas_symbol(row[dosha_col])
                key = (dosha_name, cat, name.lower(), effect)
                if key not in existing:
                    new_rules.append((dosha_name, cat, name, effect))
                    existing.add(key)
                    count_ojas += 1

    print(f"[4] New rules from new_foods.csv: {count_ojas}")

    # 5. Write enriched dosha_food_rules.csv
    # Read original file content to preserve it, then append
    original_lines = []
    with open(OUT_RULES, "r", encoding="utf-8") as f:
        original_lines = f.readlines()

    with open(OUT_RULES, "w", encoding="utf-8", newline="") as f:
        # Write original content
        for line in original_lines:
            f.write(line)
        # Append new rules
        for dosha, cat, item, effect in new_rules:
            f.write(f"{dosha},{cat},{item},{effect}\n")

    total = len(existing)
    print(f"\n[DONE] Total rules: {total} (was 112, added {len(new_rules)})")

    # 6. Write ayurvedic_properties.csv
    seen_props: set[str] = set()
    with open(OUT_PROPS, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["item", "rasa", "virya", "vipaka"])
        writer.writeheader()
        for p in properties:
            key = p["item"].lower()
            if key in seen_props:
                continue
            seen_props.add(key)
            writer.writerow(p)

    print(f"[DONE] Ayurvedic properties: {len(seen_props)} items → {OUT_PROPS.name}")


if __name__ == "__main__":
    main()

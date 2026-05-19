"""
IFCT2017 Extraction Script — RasaCare Foods Database Seeder
===========================================================
Extracts nutrient data from Indian Food Composition Tables 2017
(ICMR-NIN, Hyderabad) and seeds the RasaCare foods table.

Run: python3 ifct2017_extractor.py
Output: backend/data/ifct2017_foods.csv  (ready to seed via seed_foods.py)

Author: RasaCare Team
Source: IFCT 2017, T. Longvah et al., ICMR-NIN, Hyderabad
"""

import re
import csv
import json
from pathlib import Path

# =============================================================================
# CATEGORY MAPPING — IFCT code letter → RasaCare food_category
# =============================================================================
CATEGORY_MAP = {
    "A": ("cereal",         "Cereals & Grains"),
    "B": ("legume",         "Pulses & Legumes"),
    "C": ("vegetable",      "Green Leafy Vegetables"),
    "D": ("vegetable",      "Other Vegetables"),
    "E": ("fruit",          "Fruits"),
    "F": ("nut_seed",       "Nuts & Seeds"),
    "G": ("spice",          "Spices & Condiments"),
    "H": ("oil",            "Oils & Fats"),
    "J": ("dairy",          "Milk & Dairy Products"),
    "K": ("meat",           "Meat & Poultry"),
    "L": ("fish",           "Fish & Seafood"),
    "M": ("egg",            "Eggs"),
    "N": ("tuber",          "Roots & Tubers"),
    "P": ("processed",      "Processed & Prepared Foods"),
    "Q": ("cereal",         "Cereal Products"),
    "R": ("beverage",       "Beverages"),
    "S": ("sugar",          "Sugars & Sweeteners"),
}

# =============================================================================
# DOSHA CLASSIFICATION — Based on Vasant Lad + Joshi cross-reference
# Priority: Joshi PDF (authoritative) > Vasant Lad > Ayurvedic Institute chart
# Keys: food name fragments (lowercase) → {V, P, K} effect: +1 pacifies, -1 aggravates, 0 neutral
# =============================================================================
DOSHA_OVERRIDES = {
    # CEREALS
    "rice, basmati":    {"vata": 1,  "pitta": 1,  "kapha": -1},
    "rice, red":        {"vata": 1,  "pitta": 1,  "kapha": -1},
    "rice, raw":        {"vata": 1,  "pitta": 1,  "kapha": -1},
    "wheat":            {"vata": 1,  "pitta": 0,  "kapha": -1},
    "wheat flour":      {"vata": 1,  "pitta": 0,  "kapha": -1},
    "oats":             {"vata": 1,  "pitta": 1,  "kapha": -1},
    "barley":           {"vata": -1, "pitta": 1,  "kapha": 1},
    "maize":            {"vata": -1, "pitta": -1, "kapha": 1},
    "corn":             {"vata": -1, "pitta": -1, "kapha": 1},
    "bajra":            {"vata": -1, "pitta": -1, "kapha": 1},
    "jowar":            {"vata": -1, "pitta": -1, "kapha": 1},
    "sorghum":          {"vata": -1, "pitta": -1, "kapha": 1},
    "ragi":             {"vata": -1, "pitta": -1, "kapha": 1},
    "finger millet":    {"vata": -1, "pitta": -1, "kapha": 1},

    # PULSES & LEGUMES
    "moong":            {"vata": 1,  "pitta": 1,  "kapha": 1},
    "mung":             {"vata": 1,  "pitta": 1,  "kapha": 1},
    "green gram":       {"vata": 1,  "pitta": 1,  "kapha": 1},
    "urad":             {"vata": 1,  "pitta": -1, "kapha": -1},
    "black gram":       {"vata": 1,  "pitta": -1, "kapha": -1},
    "red gram":         {"vata": 0,  "pitta": 0,  "kapha": 1},
    "tur dal":          {"vata": 0,  "pitta": 0,  "kapha": 1},
    "chick pea":        {"vata": -1, "pitta": 1,  "kapha": 1},
    "chickpea":         {"vata": -1, "pitta": 1,  "kapha": 1},
    "bengal gram":      {"vata": -1, "pitta": 1,  "kapha": 1},
    "horse gram":       {"vata": -1, "pitta": -1, "kapha": 1},
    "kulith":           {"vata": -1, "pitta": -1, "kapha": 1},
    "lentil":           {"vata": -1, "pitta": 1,  "kapha": 1},
    "rajmah":           {"vata": -1, "pitta": 1,  "kapha": -1},
    "kidney bean":      {"vata": -1, "pitta": 1,  "kapha": -1},
    "soybean":          {"vata": -1, "pitta": 1,  "kapha": 1},

    # GREEN LEAFY VEGETABLES
    "fenugreek leaves": {"vata": -1, "pitta": 1,  "kapha": 1},
    "spinach":          {"vata": -1, "pitta": -1, "kapha": 1},
    "drumstick leaves": {"vata": 1,  "pitta": 1,  "kapha": 1},
    "colocasia leaves": {"vata": 1,  "pitta": 1,  "kapha": -1},
    "mustard leaves":   {"vata": 1,  "pitta": -1, "kapha": 1},

    # VEGETABLES
    "bitter gourd":     {"vata": -1, "pitta": 1,  "kapha": 1},
    "bitter melon":     {"vata": -1, "pitta": 1,  "kapha": 1},
    "karela":           {"vata": -1, "pitta": 1,  "kapha": 1},
    "ash gourd":        {"vata": -1, "pitta": 1,  "kapha": 1},
    "bottle gourd":     {"vata": 1,  "pitta": 1,  "kapha": 0},
    "lauki":            {"vata": 1,  "pitta": 1,  "kapha": 0},
    "ridge gourd":      {"vata": 1,  "pitta": 1,  "kapha": 0},
    "ladies finger":    {"vata": 1,  "pitta": 1,  "kapha": 0},
    "okra":             {"vata": 1,  "pitta": 1,  "kapha": 0},
    "tomato":           {"vata": 1,  "pitta": -1, "kapha": 1},
    "cucumber":         {"vata": -1, "pitta": 1,  "kapha": 0},
    "cauliflower":      {"vata": -1, "pitta": 1,  "kapha": 1},
    "cabbage":          {"vata": -1, "pitta": 1,  "kapha": 1},
    "brinjal":          {"vata": -1, "pitta": -1, "kapha": 1},
    "eggplant":         {"vata": -1, "pitta": -1, "kapha": 1},
    "potato":           {"vata": -1, "pitta": 1,  "kapha": -1},
    "sweet potato":     {"vata": 1,  "pitta": 1,  "kapha": -1},
    "carrot":           {"vata": 1,  "pitta": 1,  "kapha": 1},
    "beet":             {"vata": 1,  "pitta": -1, "kapha": 0},
    "pumpkin":          {"vata": 1,  "pitta": 1,  "kapha": -1},
    "onion":            {"vata": 1,  "pitta": -1, "kapha": 1},
    "garlic":           {"vata": 1,  "pitta": -1, "kapha": 1},
    "ginger":           {"vata": 1,  "pitta": -1, "kapha": 1},
    "drumstick":        {"vata": 1,  "pitta": 1,  "kapha": 1},
    "cluster bean":     {"vata": -1, "pitta": 1,  "kapha": 1},
    "capsicum":         {"vata": 1,  "pitta": -1, "kapha": 1},
    "peas, fresh":      {"vata": -1, "pitta": 1,  "kapha": 1},

    # FRUITS
    "mango, ripe":      {"vata": 1,  "pitta": -1, "kapha": -1},
    "mango":            {"vata": 1,  "pitta": 0,  "kapha": -1},
    "banana":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "plantain":         {"vata": 1,  "pitta": 0,  "kapha": -1},
    "apple":            {"vata": -1, "pitta": 1,  "kapha": 1},
    "pomegranate":      {"vata": 1,  "pitta": 1,  "kapha": 1},
    "grapes":           {"vata": 1,  "pitta": 1,  "kapha": -1},
    "papaya":           {"vata": 1,  "pitta": -1, "kapha": 1},
    "pineapple":        {"vata": 1,  "pitta": -1, "kapha": 1},
    "gooseberry":       {"vata": 1,  "pitta": 1,  "kapha": 1},
    "amla":             {"vata": 1,  "pitta": 1,  "kapha": 1},
    "lemon":            {"vata": 1,  "pitta": -1, "kapha": 1},
    "lime":             {"vata": 1,  "pitta": -1, "kapha": 1},
    "coconut":          {"vata": 1,  "pitta": 1,  "kapha": -1},
    "dates":            {"vata": 1,  "pitta": 1,  "kapha": -1},
    "fig":              {"vata": 1,  "pitta": 1,  "kapha": -1},
    "guava":            {"vata": -1, "pitta": 1,  "kapha": 1},
    "jackfruit":        {"vata": 1,  "pitta": -1, "kapha": -1},
    "tamarind":         {"vata": 1,  "pitta": -1, "kapha": 1},

    # DAIRY
    "milk, cow":        {"vata": 1,  "pitta": 1,  "kapha": -1},
    "ghee":             {"vata": 1,  "pitta": 1,  "kapha": -1},
    "curd":             {"vata": 1,  "pitta": -1, "kapha": -1},
    "yogurt":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "buttermilk":       {"vata": 1,  "pitta": 1,  "kapha": 1},
    "paneer":           {"vata": 1,  "pitta": 1,  "kapha": -1},
    "cottage cheese":   {"vata": 1,  "pitta": 1,  "kapha": -1},

    # OILS
    "sesame oil":       {"vata": 1,  "pitta": -1, "kapha": 0},
    "coconut oil":      {"vata": 1,  "pitta": 1,  "kapha": -1},
    "mustard oil":      {"vata": 1,  "pitta": -1, "kapha": 1},
    "groundnut oil":    {"vata": 1,  "pitta": -1, "kapha": -1},
    "olive oil":        {"vata": 1,  "pitta": 1,  "kapha": -1},

    # NUTS & SEEDS
    "almonds":          {"vata": 1,  "pitta": -1, "kapha": -1},
    "almond":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "cashew":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "walnut":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "sesame":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "groundnut":        {"vata": 1,  "pitta": -1, "kapha": -1},
    "peanut":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "sunflower seed":   {"vata": 0,  "pitta": 1,  "kapha": 1},
    "pumpkin seed":     {"vata": 0,  "pitta": 1,  "kapha": 1},
    "flaxseed":         {"vata": 1,  "pitta": -1, "kapha": 0},

    # SPICES
    "turmeric":         {"vata": 1,  "pitta": 0,  "kapha": 1},
    "cumin":            {"vata": 1,  "pitta": 1,  "kapha": 1},
    "coriander":        {"vata": 1,  "pitta": 1,  "kapha": 1},
    "cardamom":         {"vata": 1,  "pitta": 1,  "kapha": 1},
    "cinnamon":         {"vata": 1,  "pitta": -1, "kapha": 1},
    "black pepper":     {"vata": 1,  "pitta": -1, "kapha": 1},
    "fenugreek":        {"vata": -1, "pitta": -1, "kapha": 1},
    "asafoetida":       {"vata": 1,  "pitta": -1, "kapha": 1},
    "hing":             {"vata": 1,  "pitta": -1, "kapha": 1},

    # SWEETENERS
    "jaggery":          {"vata": 1,  "pitta": -1, "kapha": -1},
    "honey":            {"vata": 1,  "pitta": 0,  "kapha": 1},
    "sugar":            {"vata": 1,  "pitta": -1, "kapha": -1},

    # MEAT & FISH
    "chicken":          {"vata": 1,  "pitta": -1, "kapha": 1},
    "mutton":           {"vata": 1,  "pitta": -1, "kapha": -1},
    "fish":             {"vata": 1,  "pitta": -1, "kapha": 1},
    "egg":              {"vata": 1,  "pitta": -1, "kapha": 0},
}

def get_dosha_effect(food_name: str) -> dict:
    """Look up dosha classification for a food name."""
    name_lower = food_name.lower()
    for key, effect in DOSHA_OVERRIDES.items():
        if key in name_lower:
            return effect
    return {"vata": 0, "pitta": 0, "kapha": 0}

def parse_numeric(val: str) -> float | None:
    """Parse '22.49±0.58' → 22.49, or '22.49' → 22.49, or None."""
    if not val or val.strip() in ('', '-', 'nd', 'ND', 'tr', 'TR'):
        return None
    val = val.strip()
    # Strip ±SD part
    val = re.sub(r'±.*$', '', val)
    try:
        return float(val)
    except ValueError:
        return None

def enerc_kj_to_kcal(kj_val: float | None) -> float | None:
    """Convert KJ to kcal (÷ 4.184)."""
    if kj_val is None:
        return None
    return round(kj_val / 4.184, 1)

def extract_foods_from_ifct(pdf_path: str, page_start: int = 42, page_end: int = 280) -> list[dict]:
    """
    Extract food records from IFCT2017 Table 1 (Proximate Principles).
    
    Strategy:
    - Use pdfplumber for table extraction (handles multi-column layout)
    - Fall back to regex parsing of pdftotext -layout output
    - Parse food code, food name, nutrient values (stripping ±SD)
    """
    import subprocess
    import tempfile
    import os
    
    print(f"Extracting IFCT2017 data (pages {page_start}-{page_end})...")
    
    # Extract text using pdftotext -layout for column alignment
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        tmpfile = f.name
    
    subprocess.run([
        'pdftotext', '-layout',
        '-f', str(page_start),
        '-l', str(page_end),
        pdf_path, tmpfile
    ], check=True, capture_output=True)
    
    with open(tmpfile, 'r') as f:
        raw_text = f.read()
    os.unlink(tmpfile)
    
    foods = []
    current_category = ("unknown", "Unknown")
    seen_codes = set()
    
    # Pattern: food code (A001 format) + food name + numbers
    food_pattern = re.compile(
        r'([A-Z]\d{3})\s+'                    # food code
        r'(.+?)\s+'                            # food name
        r'(\d)\s+'                             # no. of regions
        r'([\d.]+(?:±[\d.]+)?)\s+'            # moisture
        r'([\d.]+(?:±[\d.]+)?)\s+'            # protein  
        r'([\d.]+(?:±[\d.]+)?)\s+'            # ash
        r'([\d.]+(?:±[\d.]+)?)\s+'            # fat
        r'([\d.]+(?:±[\d.]+)?)\s+'            # fiber total
        r'([\d.]+(?:±[\d.]+)?)\s+'            # fiber insoluble
        r'([\d.]+(?:±[\d.]+)?)\s+'            # fiber soluble
        r'([\d.]+(?:±[\d.]+)?)\s+'            # carbohydrate
        r'(\d{2,5}(?:±\d+)?)'                 # energy (KJ)
    )
    
    # Category detection pattern
    category_pattern = re.compile(r'^([A-Z])\s{3,}([A-Z][A-Z &/]+)$')
    
    for line in raw_text.split('\n'):
        line_stripped = line.strip()
        
        # Check for category header
        cat_m = category_pattern.match(line_stripped)
        if cat_m:
            code_letter = cat_m.group(1)
            if code_letter in CATEGORY_MAP:
                current_category = CATEGORY_MAP[code_letter]
                print(f"  Category: {code_letter} = {current_category[1]}")
        
        # Check for food data line
        food_m = food_pattern.search(line)
        if food_m:
            food_code = food_m.group(1)
            
            # Skip duplicates (same food code appears in multiple table pages)
            if food_code in seen_codes:
                continue
            seen_codes.add(food_code)
            
            # Determine category from code letter
            code_letter = food_code[0]
            cat_tuple = CATEGORY_MAP.get(code_letter, ("other", "Other"))
            
            food_name_raw = food_m.group(2).strip()
            # Clean up: remove scientific names in parentheses for display, keep for reference
            scientific = re.search(r'\(([A-Z][a-z]+ [a-z]+[^)]*)\)', food_name_raw)
            scientific_name = scientific.group(1) if scientific else ""
            common_name = re.sub(r'\s*\([^)]*\)\s*', '', food_name_raw).strip()
            
            energy_kj = parse_numeric(food_m.group(12))
            energy_kcal = enerc_kj_to_kcal(energy_kj)
            protein = parse_numeric(food_m.group(5))
            fat = parse_numeric(food_m.group(7))
            carbs = parse_numeric(food_m.group(11))
            fiber = parse_numeric(food_m.group(8))
            
            dosha_effect = get_dosha_effect(common_name)
            
            food_record = {
                "ifct_code":       food_code,
                "name":            common_name,
                "name_scientific": scientific_name,
                "food_category":   cat_tuple[0],
                "food_group":      cat_tuple[1],
                "energy_kcal":     energy_kcal,
                "protein_g":       protein,
                "fat_g":           fat,
                "carbs_g":         carbs,
                "fiber_g":         fiber,
                "moisture_g":      parse_numeric(food_m.group(4)),
                "ash_g":           parse_numeric(food_m.group(6)),
                # Dosha classification
                "dosha_vata":      dosha_effect["vata"],
                "dosha_pitta":     dosha_effect["pitta"],
                "dosha_kapha":     dosha_effect["kapha"],
                # Source metadata
                "source":          "IFCT2017",
                "regions_sampled": food_m.group(3),
                # Pathya/Apathya (populated by wiring step, not here)
                "pathya_for":      [],
                "apathya_for":     [],
            }
            
            foods.append(food_record)
    
    return foods

def write_csv(foods: list[dict], output_path: str):
    """Write extracted foods to CSV for review before DB insertion."""
    if not foods:
        print("No foods extracted!")
        return
    
    fieldnames = [
        "ifct_code", "name", "name_scientific", "food_category", "food_group",
        "energy_kcal", "protein_g", "fat_g", "carbs_g", "fiber_g",
        "moisture_g", "ash_g", "dosha_vata", "dosha_pitta", "dosha_kapha",
        "source", "regions_sampled", "pathya_for", "apathya_for"
    ]
    
    with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(foods)
    
    print(f"Written {len(foods)} food records → {output_path}")

if __name__ == "__main__":
    pdf_path = "/mnt/user-data/uploads/IFCT2017.pdf"
    output_csv = "/home/claude/ifct2017_foods.csv"
    
    foods = extract_foods_from_ifct(pdf_path, page_start=42, page_end=280)
    write_csv(foods, output_csv)
    
    # Summary
    categories = {}
    for f in foods:
        cat = f["food_category"]
        categories[cat] = categories.get(cat, 0) + 1
    
    print("\n=== EXTRACTION SUMMARY ===")
    print(f"Total foods extracted: {len(foods)}")
    for cat, count in sorted(categories.items()):
        print(f"  {cat:20s}: {count}")
    
    # Sample check
    print("\n=== SAMPLE RECORDS ===")
    for food in foods[:5]:
        print(f"{food['ifct_code']} | {food['name'][:40]:40s} | {food['energy_kcal']} kcal | V:{food['dosha_vata']} P:{food['dosha_pitta']} K:{food['dosha_kapha']}")


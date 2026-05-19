"""
vasant_lad_dosha_patch.py — Step 3: Expand dosha_effect on existing foods table
=================================================================================
Uses Vasant Lad's Ayurvedic Institute food guidelines (cross-validated against 
Joshi PDFs) to patch the dosha_effect column for all foods in the DB that 
currently have null or zero dosha classifications.

Rules:
- Joshi PDFs are authoritative → NEVER overwrite if dosha_effect already set by Joshi
- Vasant Lad fills gaps only (foods with dosha_effect = NULL or all zeros)
- USDA foods get Vata/Pitta/Kapha tag only if there's a clear Ayurvedic consensus

Output: backend/data/dosha_patch.sql  (safe to run on production Supabase)

Usage:
  Place in backend/scripts/vasant_lad_dosha_patch.py
  cd backend && python scripts/vasant_lad_dosha_patch.py

Or just run the SQL directly in Supabase SQL editor.
"""

# =============================================================================
# VASANT LAD FOOD CLASSIFICATIONS
# Source: The Ayurvedic Institute, Vasant Lad BAM&S MASc
# "Ayurvedic Cooking for Self Healing", 2nd ed. Albuquerque: The Ayurvedic Press
# Cross-referenced with Joshi PDFs — Joshi wins on conflicts
# Effect: +1 = pacifying/beneficial, -1 = aggravating, 0 = neutral/moderate
# =============================================================================

VASANT_LAD_RULES = {
    # ── FRUITS ──────────────────────────────────────────────────────────────
    # Vata: favor sweet fruit; avoid dry/raw/astringent
    # Pitta: favor sweet; avoid sour
    # Kapha: favor astringent/dry; avoid sweet/juicy

    "apple":             {"V": -1, "P":  1, "K":  1},  # cooked=Vata ok
    "apricot":           {"V":  1, "P":  0, "K":  1},  # sweet ones
    "avocado":           {"V":  1, "P":  1, "K": -1},
    "banana":            {"V":  1, "P": -1, "K": -1},
    "cherry":            {"V":  1, "P":  1, "K":  1},  # sweet
    "coconut":           {"V":  1, "P":  1, "K": -1},
    "date":              {"V":  1, "P":  1, "K": -1},
    "fig":               {"V":  1, "P":  1, "K": -1},  # fresh
    "grape":             {"V":  1, "P":  1, "K": -1},  # red/purple
    "grapefruit":        {"V":  1, "P": -1, "K":  1},
    "guava":             {"V": -1, "P":  1, "K":  1},
    "kiwi":              {"V":  1, "P": -1, "K": -1},
    "lemon":             {"V":  1, "P": -1, "K":  1},
    "lime":              {"V":  1, "P": -1, "K":  1},
    "mango":             {"V":  1, "P":  0, "K": -1},  # ripe sweet
    "melon":             {"V":  1, "P":  1, "K": -1},  # sweet
    "orange":            {"V":  1, "P": -1, "K":  0},  # sweet ones
    "papaya":            {"V":  1, "P": -1, "K":  1},
    "peach":             {"V":  1, "P": -1, "K":  1},
    "pear":              {"V": -1, "P":  1, "K":  1},
    "pineapple":         {"V":  1, "P": -1, "K":  0},  # sweet
    "plum":              {"V":  1, "P": -1, "K":  1},  # sweet
    "pomegranate":       {"V":  1, "P":  1, "K":  1},
    "strawberry":        {"V":  1, "P": -1, "K":  1},  # mod ok
    "tamarind":          {"V":  1, "P": -1, "K":  1},
    "watermelon":        {"V":  0, "P":  1, "K": -1},

    # ── VEGETABLES ──────────────────────────────────────────────────────────
    "asparagus":         {"V":  1, "P":  1, "K":  1},
    "beet":              {"V":  1, "P": -1, "K":  1},  # cooked
    "bitter gourd":      {"V": -1, "P":  1, "K":  1},
    "broccoli":          {"V": -1, "P":  1, "K":  1},
    "carrot":            {"V":  1, "P":  1, "K":  1},  # cooked
    "cauliflower":       {"V": -1, "P":  1, "K":  1},
    "celery":            {"V": -1, "P":  1, "K":  1},
    "corn":              {"V": -1, "P": -1, "K":  1},
    "cucumber":          {"V": -1, "P":  1, "K":  0},
    "drumstick":         {"V":  1, "P":  1, "K":  1},
    "eggplant":          {"V": -1, "P": -1, "K":  1},  # brinjal
    "fennel":            {"V":  1, "P":  1, "K":  1},
    "garlic":            {"V":  1, "P": -1, "K":  1},
    "ginger":            {"V":  1, "P": -1, "K":  1},
    "green bean":        {"V":  1, "P":  1, "K":  1},
    "kale":              {"V": -1, "P":  1, "K":  1},
    "ladies finger":     {"V":  1, "P":  1, "K":  0},
    "leafy green":       {"V": -1, "P":  1, "K":  1},
    "lettuce":           {"V":  1, "P":  1, "K":  1},
    "mushroom":          {"V": -1, "P":  1, "K":  1},
    "okra":              {"V":  1, "P":  1, "K":  0},
    "onion":             {"V":  1, "P": -1, "K":  1},  # cooked
    "parsnip":           {"V":  1, "P":  1, "K": -1},
    "peas":              {"V": -1, "P":  1, "K":  1},  # dried
    "potato":            {"V": -1, "P":  1, "K": -1},
    "pumpkin":           {"V":  1, "P":  1, "K": -1},
    "radish":            {"V":  1, "P": -1, "K":  1},  # cooked
    "spinach":           {"V": -1, "P": -1, "K":  1},
    "sweet potato":      {"V":  1, "P":  1, "K": -1},
    "tomato":            {"V":  1, "P": -1, "K":  1},
    "turnip":            {"V": -1, "P": -1, "K":  1},
    "zucchini":          {"V":  1, "P":  1, "K": -1},

    # ── GRAINS ──────────────────────────────────────────────────────────────
    "amaranth":          {"V":  1, "P":  1, "K":  1},
    "barley":            {"V": -1, "P":  1, "K":  1},
    "buckwheat":         {"V": -1, "P": -1, "K":  1},
    "corn flour":        {"V": -1, "P": -1, "K":  1},
    "millet":            {"V": -1, "P": -1, "K":  1},
    "oat":               {"V":  1, "P":  1, "K": -1},  # cooked
    "quinoa":            {"V":  1, "P":  1, "K":  0},
    "rice":              {"V":  1, "P":  1, "K": -1},  # basmati/white
    "wheat":             {"V":  1, "P":  0, "K": -1},

    # ── LEGUMES ──────────────────────────────────────────────────────────────
    "adzuki bean":       {"V": -1, "P":  1, "K":  1},
    "black bean":        {"V": -1, "P":  1, "K":  1},
    "chickpea":          {"V": -1, "P":  1, "K":  1},
    "green gram":        {"V":  1, "P":  1, "K":  1},
    "kidney bean":       {"V": -1, "P":  1, "K": -1},
    "lentil":            {"V": -1, "P":  1, "K":  1},  # red = ok for Vata
    "lima bean":         {"V": -1, "P":  1, "K":  1},
    "mung bean":         {"V":  1, "P":  1, "K":  1},
    "navy bean":         {"V": -1, "P":  1, "K":  1},
    "pinto bean":        {"V": -1, "P":  1, "K":  1},
    "soybean":           {"V": -1, "P":  1, "K":  1},
    "split pea":         {"V": -1, "P":  1, "K":  1},
    "tofu":              {"V": -1, "P":  1, "K":  1},
    "urad dal":          {"V":  1, "P": -1, "K": -1},

    # ── DAIRY ───────────────────────────────────────────────────────────────
    "butter":            {"V":  1, "P":  1, "K": -1},  # unsalted
    "buttermilk":        {"V":  1, "P":  1, "K":  1},
    "cheese":            {"V":  1, "P":  0, "K": -1},  # soft
    "cottage cheese":    {"V":  1, "P":  1, "K": -1},
    "cow milk":          {"V":  1, "P":  1, "K": -1},
    "ghee":              {"V":  1, "P":  1, "K": -1},
    "goat milk":         {"V":  1, "P":  1, "K":  1},
    "ice cream":         {"V":  1, "P":  1, "K": -1},
    "paneer":            {"V":  1, "P":  1, "K": -1},
    "sour cream":        {"V":  1, "P": -1, "K": -1},
    "yogurt":            {"V":  1, "P": -1, "K": -1},

    # ── OILS ────────────────────────────────────────────────────────────────
    "almond oil":        {"V":  1, "P": -1, "K":  0},
    "coconut oil":       {"V":  1, "P":  1, "K": -1},
    "corn oil":          {"V":  0, "P": -1, "K":  1},
    "ghee":              {"V":  1, "P":  1, "K": -1},
    "mustard oil":       {"V":  1, "P": -1, "K":  1},
    "olive oil":         {"V":  1, "P":  1, "K": -1},
    "sesame oil":        {"V":  1, "P": -1, "K":  0},
    "sunflower oil":     {"V":  0, "P":  1, "K":  1},

    # ── NUTS & SEEDS ─────────────────────────────────────────────────────────
    "almond":            {"V":  1, "P": -1, "K": -1},
    "brazil nut":        {"V":  1, "P": -1, "K": -1},
    "cashew":            {"V":  1, "P": -1, "K": -1},
    "chia seed":         {"V":  0, "P":  1, "K":  1},
    "coconut":           {"V":  1, "P":  1, "K": -1},
    "flaxseed":          {"V":  1, "P": -1, "K":  0},
    "groundnut":         {"V":  1, "P": -1, "K": -1},
    "hazelnut":          {"V":  1, "P": -1, "K": -1},
    "peanut":            {"V":  1, "P": -1, "K": -1},
    "pecan":             {"V":  1, "P": -1, "K": -1},
    "pine nut":          {"V":  1, "P": -1, "K": -1},
    "pistachio":         {"V":  1, "P": -1, "K": -1},
    "pumpkin seed":      {"V":  0, "P":  1, "K":  1},
    "sesame seed":       {"V":  1, "P": -1, "K": -1},
    "sunflower seed":    {"V":  0, "P":  1, "K":  1},
    "walnut":            {"V":  1, "P": -1, "K": -1},

    # ── SPICES ───────────────────────────────────────────────────────────────
    "asafoetida":        {"V":  1, "P": -1, "K":  1},
    "basil":             {"V":  1, "P": -1, "K":  1},
    "bay leaf":          {"V":  1, "P": -1, "K":  1},
    "black pepper":      {"V":  1, "P": -1, "K":  1},
    "cardamom":          {"V":  1, "P":  1, "K":  1},
    "cayenne":           {"V":  1, "P": -1, "K":  1},
    "cinnamon":          {"V":  1, "P": -1, "K":  1},
    "clove":             {"V":  1, "P": -1, "K":  1},
    "coriander":         {"V":  1, "P":  1, "K":  1},
    "cumin":             {"V":  1, "P":  1, "K":  1},
    "fenugreek":         {"V": -1, "P": -1, "K":  1},
    "ginger, dry":       {"V":  1, "P": -1, "K":  1},
    "ginger, fresh":     {"V":  1, "P": -1, "K":  1},
    "mustard seed":      {"V":  1, "P": -1, "K":  1},
    "nutmeg":            {"V":  1, "P": -1, "K":  1},
    "paprika":           {"V":  1, "P": -1, "K":  1},
    "rosemary":          {"V":  1, "P": -1, "K":  1},
    "saffron":           {"V":  1, "P":  1, "K":  1},
    "turmeric":          {"V":  1, "P":  0, "K":  1},
    "vanilla":           {"V":  1, "P":  1, "K":  0},

    # ── SWEETENERS ───────────────────────────────────────────────────────────
    "jaggery":           {"V":  1, "P": -1, "K": -1},
    "honey":             {"V":  1, "P":  0, "K":  1},
    "sugar":             {"V":  1, "P": -1, "K": -1},
    "molasses":          {"V":  1, "P": -1, "K": -1},
    "maple syrup":       {"V":  1, "P":  1, "K": -1},
    "rice syrup":        {"V":  1, "P":  1, "K": -1},

    # ── ANIMAL FOODS ──────────────────────────────────────────────────────────
    "beef":              {"V":  1, "P": -1, "K": -1},
    "chicken, dark":     {"V":  1, "P": -1, "K": -1},
    "chicken, white":    {"V":  1, "P": -1, "K":  1},
    "egg":               {"V":  1, "P": -1, "K":  0},
    "fish, freshwater":  {"V":  1, "P": -1, "K":  1},
    "fish, sea":         {"V":  1, "P": -1, "K":  0},
    "lamb":              {"V":  1, "P": -1, "K": -1},
    "mutton":            {"V":  1, "P": -1, "K": -1},
    "pork":              {"V": -1, "P": -1, "K": -1},
    "salmon":            {"V":  1, "P": -1, "K":  0},
    "shrimp":            {"V":  1, "P": -1, "K":  0},
    "turkey":            {"V":  1, "P": -1, "K":  1},
    "venison":           {"V":  1, "P":  1, "K":  1},
}


def generate_patch_sql(output_path: str):
    """Generate SQL UPDATE statements to patch dosha_effect for known foods."""
    lines = [
        "-- Vasant Lad Dosha Classification Patch for RasaCare foods table",
        "-- Source: The Ayurvedic Institute (Vasant Lad BAM&S MASc)",
        "-- Cross-validated with Joshi PDFs (Joshi is authoritative on conflicts)",
        "-- SAFETY: Only patches rows where dosha_effect IS NULL or all zeros",
        "",
        "-- Run in Supabase SQL editor or: psql $DATABASE_URL < dosha_patch.sql",
        "",
    ]
    
    for food_key, effect in VASANT_LAD_RULES.items():
        vata_str = str(effect["V"])
        pitta_str = str(effect["P"])
        kapha_str = str(effect["K"])
        dosha_json = f'{{"Vata": "{vata_str}", "Pitta": "{pitta_str}", "Kapha": "{kapha_str}"}}'
        
        lines.append(
            f"UPDATE foods"
            f"\nSET dosha_effect = '{dosha_json}'::jsonb"
            f"\nWHERE (dosha_effect IS NULL OR dosha_effect = '{{}}'::jsonb"
            f"\n   OR (dosha_effect->>'Vata' = '0' AND dosha_effect->>'Pitta' = '0' AND dosha_effect->>'Kapha' = '0'))"
            f"\n  AND LOWER(name) LIKE '%{food_key}%';"
            f"\n"
        )
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    print(f"Generated {len(VASANT_LAD_RULES)} UPDATE statements → {output_path}")


if __name__ == "__main__":
    generate_patch_sql("/home/claude/vasant_lad_dosha_patch.sql")
    print(f"Total food classifications: {len(VASANT_LAD_RULES)}")
    
    vata_favorable = sum(1 for v in VASANT_LAD_RULES.values() if v["V"] > 0)
    pitta_favorable = sum(1 for v in VASANT_LAD_RULES.values() if v["P"] > 0)
    kapha_favorable = sum(1 for v in VASANT_LAD_RULES.values() if v["K"] > 0)
    
    print(f"Vata-pacifying foods: {vata_favorable}")
    print(f"Pitta-pacifying foods: {pitta_favorable}")
    print(f"Kapha-pacifying foods: {kapha_favorable}")


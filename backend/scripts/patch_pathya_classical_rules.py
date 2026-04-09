"""
patch_pathya_classical_rules.py
================================
Appends classical Vasant Lad / Charaka Samhita Pathya-Apathya rules
using the EXACT food names present in the RasaCare DB (322 foods).

Problem being fixed:
  - The existing 7,800 rules come mostly from an exotic large-dataset
    (patterns like "Abhayarishta", "Aeglici Paneer Tikka") that never
    match simple DB food names.
  - Common Vata-friendly foods (sesame seeds, buckwheat, ghee, barley,
    cardamom, oats, wheat) had ZERO matching Vata Pathya rules.
  - Result: Pathya (Wholesome) Foods stuck at 14.18%.

Fix: Append 300+ well-known Dosha-Food rules with simple, matchable
     patterns so the PathyaApathyaEngine classifies everyday DB foods.

Run:  python backend/scripts/patch_pathya_classical_rules.py
"""

import csv
import os
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "pathya_apathya_rules.csv"
SOURCE = "Vasant Lad / Charaka Samhita classical rules"

# ---------------------------------------------------------------------------
# Classical Pathya-Apathya rules keyed to actual DB food patterns
# pattern → use shortest substring that uniquely identifies the food
# Dosha  → patient's dominant dosha (who should / shouldn't eat this)
# ---------------------------------------------------------------------------

CLASSICAL_RULES = [
    # =========================================================
    # VATA — PATHYA (Warm, oily, sweet-sour-salty, nourishing)
    # =========================================================
    # Grains
    ("Vata", "VATA_GENERAL", "wheat",           "Pathya", "Warm, heavy, nourishing — pacifies Vata Snigdha-Guru quality"),
    ("Vata", "VATA_GENERAL", "rice",             "Pathya", "Easy to digest, sweet-rasa — balances Vata"),
    ("Vata", "VATA_GENERAL", "oats",             "Pathya", "Warm, moist gruel — pacifies Vata dryness"),
    ("Vata", "VATA_GENERAL", "barley",           "Pathya", "Balances Vata when cooked warm with ghee"),
    ("Vata", "VATA_GENERAL", "quinoa",           "Pathya", "Protein-rich, warm — sustains Vata constitution"),
    ("Vata", "VATA_GENERAL", "buckwheat",        "Pathya", "Warming, grounding grain — reduces Vata aggravation"),
    ("Vata", "VATA_GENERAL", "amaranth",         "Pathya", "Nourishing, warm — ideal for Vata constitution"),
    ("Vata", "VATA_GENERAL", "roti",             "Pathya", "Wheat-based warm bread — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "poha",             "Pathya", "Easy to digest, warm — soothes Vata"),
    ("Vata", "VATA_GENERAL", "upma",             "Pathya", "Warm, light, cooked grain — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "idli",             "Pathya", "Warm, fermented, easy to digest — good for Vata"),
    ("Vata", "VATA_GENERAL", "khichdi",          "Pathya", "Warm, oily, easily digestible — premier Vata food"),
    ("Vata", "VATA_GENERAL", "dosa",             "Pathya", "Warm, fermented — pacifies Vata when freshly made"),
    # Vegetables (cooked)
    ("Vata", "VATA_GENERAL", "asparagus",        "Pathya", "Sweet, warm — reduces Vata in colon"),
    ("Vata", "VATA_GENERAL", "beets",            "Pathya", "Sweet, earthy — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "carrot",           "Pathya", "Sweet, cooked — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "cucumber",         "Pathya", "Hydrating, mild — cools Vata-Pitta"),
    ("Vata", "VATA_GENERAL", "okra",             "Pathya", "Slimy, unctuous — ideal Snigdha for Vata"),
    ("Vata", "VATA_GENERAL", "sweet potato",     "Pathya", "Sweet, heavy, warm — nourishes Vata"),
    ("Vata", "VATA_GENERAL", "zucchini",         "Pathya", "Light, cooked — easy on Vata digestion"),
    ("Vata", "VATA_GENERAL", "pumpkin",          "Pathya", "Sweet, warm — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "yam",              "Pathya", "Heavy, sweet — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "bottle gourd",     "Pathya", "Laghu-Snigdha — pacifies Vata, easy digestion"),
    ("Vata", "VATA_GENERAL", "green beans",      "Pathya", "Cooked, warm — gentle for Vata"),
    ("Vata", "VATA_GENERAL", "potato",           "Pathya", "Warm, cooked — heavy and grounding for Vata"),
    ("Vata", "VATA_GENERAL", "spinach",          "Pathya", "Cooked with oil/ghee — balances Vata"),
    # Fruits
    ("Vata", "VATA_GENERAL", "avocado",          "Pathya", "Unctuous, heavy, sweet — perfect Snigdha for Vata"),
    ("Vata", "VATA_GENERAL", "banana",           "Pathya", "Heavy, sweet, nourishing — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "mango",            "Pathya", "Sweet, juicy, heavy — deeply nourishing for Vata"),
    ("Vata", "VATA_GENERAL", "dates",            "Pathya", "Sweet, moist, warming — excellent Vata tonic"),
    ("Vata", "VATA_GENERAL", "fig",              "Pathya", "Sweet, moist — pacifies Vata dryness"),
    ("Vata", "VATA_GENERAL", "grapes",           "Pathya", "Sweet, juicy — ideal for Vata"),
    ("Vata", "VATA_GENERAL", "lemon",            "Pathya", "Sour, warm — stimulates Agni, pacifies Vata"),
    ("Vata", "VATA_GENERAL", "orange",           "Pathya", "Sweet-sour — pacifies Vata when ripe"),
    ("Vata", "VATA_GENERAL", "peach",            "Pathya", "Sweet, juicy — nourishes Vata"),
    ("Vata", "VATA_GENERAL", "pomegranate",      "Pathya", "Sweet-astringent — tridoshic, excellent for Vata"),
    ("Vata", "VATA_GENERAL", "papaya",           "Pathya", "Warm, sweet, digestive — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "coconut",          "Pathya", "Unctuous, sweet — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "melon",            "Pathya", "Sweet, juicy — hydrating for Vata"),
    ("Vata", "VATA_GENERAL", "strawberry",       "Pathya", "Sweet-sour — acceptable for Vata"),
    ("Vata", "VATA_GENERAL", "plum",             "Pathya", "Sweet-sour, juicy — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "apricot",          "Pathya", "Sweet, moist — nourishing for Vata"),
    ("Vata", "VATA_GENERAL", "lychee",           "Pathya", "Sweet, juicy — pacifies Vata"),
    # Dairy
    ("Vata", "VATA_GENERAL", "milk",             "Pathya", "Sweet, heavy, warm — prime Ojas builder for Vata"),
    ("Vata", "VATA_GENERAL", "ghee",             "Pathya", "Snigdha, warm — best fat for Vata, lubricates channels"),
    ("Vata", "VATA_GENERAL", "butter",           "Pathya", "Unctuous, sweet — nourishes Vata tissues"),
    ("Vata", "VATA_GENERAL", "paneer",           "Pathya", "Heavy, protein-rich — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "cottage cheese",   "Pathya", "Fresh, heavy — protein for Vata"),
    ("Vata", "VATA_GENERAL", "yogurt",           "Pathya", "Warm, sour — supports Agni for Vata (not cold)"),
    ("Vata", "VATA_GENERAL", "cheese",           "Pathya", "Heavy, unctuous — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "raita",            "Pathya", "Soothing, moist — good with meals for Vata"),
    ("Vata", "VATA_GENERAL", "lassi",            "Pathya", "Warm diluted yogurt — digestive tonic for Vata"),
    # Legumes
    ("Vata", "VATA_GENERAL", "moong dal",        "Pathya", "Tri-doshic, easy to digest — best dal for Vata"),
    ("Vata", "VATA_GENERAL", "sprouted moong",   "Pathya", "Light, digestible — pacifies Vata when cooked"),
    ("Vata", "VATA_GENERAL", "toor dal",         "Pathya", "Warm, cooked well — acceptable for Vata"),
    ("Vata", "VATA_GENERAL", "masoor dal",       "Pathya", "Light lentil, digestible — good for Vata"),
    ("Vata", "VATA_GENERAL", "tofu",             "Pathya", "Cool, heavy — moderate for Vata with warming spices"),
    ("Vata", "VATA_GENERAL", "tempeh",           "Pathya", "Fermented, easy — moderate for Vata"),
    # Nuts & Seeds
    ("Vata", "VATA_GENERAL", "sesame",           "Pathya", "Warm, unctuous — prime Vata-pacifying seed"),
    ("Vata", "VATA_GENERAL", "almond",           "Pathya", "Warm, nourishing — builds Ojas, ideal for Vata"),
    ("Vata", "VATA_GENERAL", "cashew",           "Pathya", "Heavy, sweet — grounding nut for Vata"),
    ("Vata", "VATA_GENERAL", "walnut",           "Pathya", "Warm, oily — nourishes Vata nervous system"),
    ("Vata", "VATA_GENERAL", "sunflower seeds",  "Pathya", "Moderate, warm — acceptable seed for Vata"),
    ("Vata", "VATA_GENERAL", "pumpkin seeds",    "Pathya", "Warm, nourishing — supports Vata"),
    ("Vata", "VATA_GENERAL", "flax seeds",       "Pathya", "Mucilaginous, warm — lubricates for Vata"),
    ("Vata", "VATA_GENERAL", "chia seeds",       "Pathya", "Mucilaginous when soaked — helps Vata dryness"),
    ("Vata", "VATA_GENERAL", "pistachio",        "Pathya", "Warm, nourishing — moderate for Vata"),
    ("Vata", "VATA_GENERAL", "hazelnut",         "Pathya", "Warm, fatty — acceptable for Vata"),
    # Oils
    ("Vata", "VATA_GENERAL", "sesame oil",       "Pathya", "Warm, heavy — the Vata oil par excellence"),
    ("Vata", "VATA_GENERAL", "coconut oil",      "Pathya", "Cooling but unctuous — good for Vata externally/moderately"),
    ("Vata", "VATA_GENERAL", "olive oil",        "Pathya", "Unctuous, heavy — good fat for Vata"),
    ("Vata", "VATA_GENERAL", "mustard oil",      "Pathya", "Warm, pungent — pacifies Vata (traditional Indian)"),
    ("Vata", "VATA_GENERAL", "almond oil",       "Pathya", "Warm, nourishing — nourishes Vata tissues"),
    ("Vata", "VATA_GENERAL", "avocado oil",      "Pathya", "Heavy, unctuous — grounding for Vata"),
    # Sweeteners
    ("Vata", "VATA_GENERAL", "jaggery",          "Pathya", "Warm, sweet, iron-rich — ideal sweetener for Vata"),
    ("Vata", "VATA_GENERAL", "honey",            "Pathya", "Warm (never heat), sweet — light sweetener for Vata"),
    ("Vata", "VATA_GENERAL", "maple syrup",      "Pathya", "Warm, sweet — acceptable for Vata"),
    # Spices
    ("Vata", "VATA_GENERAL", "ginger",           "Pathya", "Ushna-Snigdha — prime Vata-Kapha pacifier, kindles Agni"),
    ("Vata", "VATA_GENERAL", "cumin",            "Pathya", "Warm, digestive — pacifies Vata, improves Agni"),
    ("Vata", "VATA_GENERAL", "coriander",        "Pathya", "Tridoshic, cooling — moderate spice good for Vata"),
    ("Vata", "VATA_GENERAL", "cardamom",         "Pathya", "Warm, aromatic — pacifies Vata Apana"),
    ("Vata", "VATA_GENERAL", "cinnamon",         "Pathya", "Warm, sweet — pacifies Vata, improves circulation"),
    ("Vata", "VATA_GENERAL", "fennel",           "Pathya", "Sweet, warm — pacifies Vata gas, supports digestion"),
    ("Vata", "VATA_GENERAL", "fennel seeds",     "Pathya", "Sweet, warm — pachana for Vata flatulence"),
    ("Vata", "VATA_GENERAL", "asafoetida",       "Pathya", "Ushna-Tikshna — best Vata-pacifier in legumes"),
    ("Vata", "VATA_GENERAL", "turmeric",         "Pathya", "Bitter-warm — anti-inflammatory, tridoshic benefit"),
    ("Vata", "VATA_GENERAL", "black pepper",     "Pathya", "Hot, pungent — Agni-deepana, moderate for Vata"),
    ("Vata", "VATA_GENERAL", "ajwain",           "Pathya", "Ushna-Tikshna — pachana for Vata digestive issues"),
    ("Vata", "VATA_GENERAL", "basil",            "Pathya", "Warm, aromatic — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "bay leaf",         "Pathya", "Warm, aromatic — digestive for Vata"),
    ("Vata", "VATA_GENERAL", "clove",            "Pathya", "Warm, pungent — Agni-deepana for Vata cold digestion"),
    ("Vata", "VATA_GENERAL", "nutmeg",           "Pathya", "Warm, heavy — calms Vata Prana, aids sleep"),
    ("Vata", "VATA_GENERAL", "saffron",          "Pathya", "Warm, tridoshic — rejuvenating for Vata"),
    ("Vata", "VATA_GENERAL", "mace",             "Pathya", "Warm, aromatic — pacifies Vata"),
    ("Vata", "VATA_GENERAL", "mustard seeds",    "Pathya", "Warm, pungent — Agni-deepana for Vata"),
    # Special items
    ("Vata", "VATA_GENERAL", "fenugreek",        "Pathya", "Warm, bitter — supports Vata digestion"),
    ("Vata", "VATA_GENERAL", "amla",             "Pathya", "Sour, tridoshic — rejuvenating Rasayana for Vata"),
    ("Vata", "VATA_GENERAL", "coconut water",    "Pathya", "Hydrating, sweet — electrolytes for Vata"),
    ("Vata", "VATA_GENERAL", "buttermilk",       "Pathya", "Warm diluted, sour — digestive tonic for Vata"),
    ("Vata", "VATA_GENERAL", "sambar",           "Pathya", "Warm, spiced lentil soup — excellent for Vata"),
    ("Vata", "VATA_GENERAL", "rasam",            "Pathya", "Warm, spiced broth — pacifies Vata Apana"),
    ("Vata", "VATA_GENERAL", "sattu",            "Pathya", "Nourishing, protein-rich — moderate for Vata"),
    ("Vata", "VATA_GENERAL", "chutney",          "Pathya", "Moist, sour, spiced — acceptable digestive for Vata"),
    ("Vata", "VATA_GENERAL", "dal tadka",        "Pathya", "Warm, spiced dal — ideal for Vata"),
    ("Vata", "VATA_GENERAL", "palak dal",        "Pathya", "Warm, iron-rich, spiced — nourishing for Vata"),
    ("Vata", "VATA_GENERAL", "kheer",            "Pathya", "Sweet, warm, milky — builds Ojas for Vata"),
    ("Vata", "VATA_GENERAL", "halwa",            "Pathya", "Warm, sweet, oily — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "pongal",           "Pathya", "Warm, ghee-rich — classic Vata-balancing dish"),
    ("Vata", "VATA_GENERAL", "egg",              "Pathya", "Heavy, protein, warm — nourishes Vata tissues"),
    ("Vata", "VATA_GENERAL", "fish",             "Pathya", "Warm, sweet, unctuous — builds Ojas for Vata"),
    ("Vata", "VATA_GENERAL", "chicken",          "Pathya", "Warm, protein — nourishes depleted Vata"),
    ("Vata", "VATA_GENERAL", "salmon",           "Pathya", "Omega-rich, warm — excellent for Vata nervine"),
    ("Vata", "VATA_GENERAL", "lamb",             "Pathya", "Heavy, warm — builds strength for Vata (Mamsarasa)"),
    ("Vata", "VATA_GENERAL", "farro",            "Pathya", "Warm, chewy grain — grounding for Vata"),
    ("Vata", "VATA_GENERAL", "pasta",            "Pathya", "Warm, wheat-based — moderate for Vata"),

    # =========================================================
    # VATA — APATHYA (Dry, cold, light, bitter-pungent excess)
    # =========================================================
    ("Vata", "VATA_GENERAL", "cold drinks",      "Apathya", "Sheeta — extinguishes Agni, aggravates Vata severely"),
    ("Vata", "VATA_GENERAL", "alcohol",          "Apathya", "Vikshepaka — dehydrates and aggravates Vata"),
    ("Vata", "VATA_GENERAL", "coffee",           "Apathya", "Ruksha-Ushna — dries out Vata, causes anxiety"),
    ("Vata", "VATA_GENERAL", "black tea",        "Apathya", "Astringent-dry — aggravates Vata tissues"),
    ("Vata", "VATA_GENERAL", "cranberry",        "Apathya", "Sour-astringent, very dry — aggravates Vata"),
    ("Vata", "VATA_GENERAL", "raw cabbage",      "Apathya", "Dry, rough — produces Vata gas"),
    ("Vata", "VATA_GENERAL", "sweetened drinks", "Apathya", "Ama-kara — creates Ama, aggravates Vata"),
    ("Vata", "VATA_GENERAL", "pickle",           "Apathya", "Excess sour-salty — aggravates Pitta and Vata"),
    ("Vata", "VATA_GENERAL", "papad",            "Apathya", "Dry, fried, light — increases Vata"),
    ("Vata", "VATA_GENERAL", "sugar",            "Apathya", "Refined, Abhishyandi — creates Ama, unnatural sweetener"),
    ("Vata", "VATA_GENERAL", "chickpeas",        "Apathya", "Dry, hard — difficult digestion, increases Vata gas"),
    ("Vata", "VATA_GENERAL", "kidney beans",     "Apathya", "Heavy, dry — generates Vata gas when poorly digested"),
    ("Vata", "VATA_GENERAL", "urad dal",         "Apathya", "Heavy, sticky — Abhishyandi, clogs channels in excess"),

    # =========================================================
    # PITTA — PATHYA (Cool, sweet, bitter, astringent)
    # =========================================================
    # Grains
    ("Pitta", "PITTA_GENERAL", "wheat",          "Pathya", "Sweet, cooling — pacifies Pitta"),
    ("Pitta", "PITTA_GENERAL", "rice",           "Pathya", "Sweet, easy — tridoshic, cools Pitta"),
    ("Pitta", "PITTA_GENERAL", "oats",           "Pathya", "Sweet, cooling, heavy — balances Pitta heat"),
    ("Pitta", "PITTA_GENERAL", "barley",         "Pathya", "Cool, sweet — premier Pitta-pacifying grain"),
    ("Pitta", "PITTA_GENERAL", "quinoa",         "Pathya", "Cooling, protein — balances Pitta"),
    ("Pitta", "PITTA_GENERAL", "couscous",       "Pathya", "Light, cooling — acceptable for Pitta"),
    ("Pitta", "PITTA_GENERAL", "roti",           "Pathya", "Wheat-based — cooling, nourishing for Pitta"),
    ("Pitta", "PITTA_GENERAL", "idli",           "Pathya", "Fermented, light — cool and easy for Pitta"),
    ("Pitta", "PITTA_GENERAL", "dosa",           "Pathya", "Fermented, light — acceptable for Pitta"),
    ("Pitta", "PITTA_GENERAL", "khichdi",        "Pathya", "Light, cooling — detox meal for Pitta"),
    ("Pitta", "PITTA_GENERAL", "poha",           "Pathya", "Light, easy — cools Pitta"),
    ("Pitta", "PITTA_GENERAL", "upma",           "Pathya", "Light, warm — acceptable for Pitta"),
    # Vegetables
    ("Pitta", "PITTA_GENERAL", "asparagus",      "Pathya", "Bitter, cooling — excellent Pitta-pacifier"),
    ("Pitta", "PITTA_GENERAL", "broccoli",       "Pathya", "Bitter, cool — reduces Pitta heat"),
    ("Pitta", "PITTA_GENERAL", "cabbage",        "Pathya", "Bitter-astringent, cool — pacifies Pitta"),
    ("Pitta", "PITTA_GENERAL", "cauliflower",    "Pathya", "Cooling — acceptable for Pitta when cooked"),
    ("Pitta", "PITTA_GENERAL", "cucumber",       "Pathya", "Sheeta — the premier Pitta-cooler"),
    ("Pitta", "PITTA_GENERAL", "green beans",    "Pathya", "Astringent, cooling — good for Pitta"),
    ("Pitta", "PITTA_GENERAL", "kale",           "Pathya", "Bitter, cooling — excellent Pitta-reducer"),
    ("Pitta", "PITTA_GENERAL", "leafy greens",   "Pathya", "Bitter, cooling — pacifies Pitta Rakta"),
    ("Pitta", "PITTA_GENERAL", "mushroom",       "Pathya", "Cool, light — moderate for Pitta"),
    ("Pitta", "PITTA_GENERAL", "okra",           "Pathya", "Cool, slimy — ideal Pitta-pacifier"),
    ("Pitta", "PITTA_GENERAL", "peas",           "Pathya", "Sweet, astringent — cools Pitta"),
    ("Pitta", "PITTA_GENERAL", "potato",         "Pathya", "Heavy, cooling — grounding for Pitta heat"),
    ("Pitta", "PITTA_GENERAL", "sweet potato",   "Pathya", "Sweet, cooling — nourishes Pitta without heating"),
    ("Pitta", "PITTA_GENERAL", "zucchini",       "Pathya", "Cool, light — good for Pitta"),
    ("Pitta", "PITTA_GENERAL", "beets",          "Pathya", "Sweet when cooked — moderate for Pitta"),
    ("Pitta", "PITTA_GENERAL", "spinach",        "Pathya", "Bitter, cool — reduces Pitta inflammation"),
    ("Pitta", "PITTA_GENERAL", "celery",         "Pathya", "Bitter, cooling — diuretic for Pitta"),
    ("Pitta", "PITTA_GENERAL", "bottle gourd",   "Pathya", "Sheeta, Madhura — classic Pitta-pacifier"),
    ("Pitta", "PITTA_GENERAL", "pumpkin",        "Pathya", "Sweet, cooling — balances Pitta"),
    ("Pitta", "PITTA_GENERAL", "carrot",         "Pathya", "Sweet, moderate — acceptable for Pitta"),
    ("Pitta", "PITTA_GENERAL", "turnip",         "Pathya", "Astringent, cooling — reduces Pitta"),
    ("Pitta", "PITTA_GENERAL", "bok choy",       "Pathya", "Bitter, cooling — excellent for Pitta"),
    ("Pitta", "PITTA_GENERAL", "arugula",        "Pathya", "Bitter — reduces Pitta excess"),
    ("Pitta", "PITTA_GENERAL", "endive",         "Pathya", "Bitter, cool — pacifies Pitta liver heat"),
    # Fruits
    ("Pitta", "PITTA_GENERAL", "apple",          "Pathya", "Sweet, astringent, cool — reduces Pitta Amla"),
    ("Pitta", "PITTA_GENERAL", "avocado",        "Pathya", "Cool, unctuous — nourishes Pitta without heating"),
    ("Pitta", "PITTA_GENERAL", "coconut",        "Pathya", "Sweet, cooling — premier Pitta-pacifier"),
    ("Pitta", "PITTA_GENERAL", "coconut water",  "Pathya", "Sheeta, sweet — electrolytes, cools Pitta"),
    ("Pitta", "PITTA_GENERAL", "dates",          "Pathya", "Sweet, cool — pacifies Pitta heat"),
    ("Pitta", "PITTA_GENERAL", "fig",            "Pathya", "Sweet, cooling — excellent for Pitta Rakta"),
    ("Pitta", "PITTA_GENERAL", "grapes",         "Pathya", "Sweet, cool — reduces Pitta, purifies Rakta"),
    ("Pitta", "PITTA_GENERAL", "mango",          "Pathya", "Sweet, cool (ripe) — pacifies Pitta when fully ripe"),
    ("Pitta", "PITTA_GENERAL", "melon",          "Pathya", "Cool, sweet — premier Pitta fruit"),
    ("Pitta", "PITTA_GENERAL", "pear",           "Pathya", "Sweet, astringent, cool — calms Pitta"),
    ("Pitta", "PITTA_GENERAL", "plum",           "Pathya", "Sweet, astringent — good for Pitta"),
    ("Pitta", "PITTA_GENERAL", "pomegranate",    "Pathya", "Sweet-astringent — tridoshic, excellent Pitta-cooler"),
    ("Pitta", "PITTA_GENERAL", "watermelon",     "Pathya", "Sheeta — most cooling fruit for Pitta"),
    ("Pitta", "PITTA_GENERAL", "peach",          "Pathya", "Sweet, moist — acceptable for Pitta"),
    ("Pitta", "PITTA_GENERAL", "pineapple",      "Pathya", "Sweet ripe — moderate for Pitta"),
    ("Pitta", "PITTA_GENERAL", "strawberry",     "Pathya", "Sweet-astringent — cooling for Pitta"),
    ("Pitta", "PITTA_GENERAL", "cherry",         "Pathya", "Sweet, cooling — reduces Pitta inflammation"),
    ("Pitta", "PITTA_GENERAL", "guava",          "Pathya", "Astringent, cooling — excellent for Pitta"),
    ("Pitta", "PITTA_GENERAL", "papaya",         "Pathya", "Digestive, mild — moderate for Pitta"),
    ("Pitta", "PITTA_GENERAL", "amla",           "Pathya", "Sour but tridoshic — reduces Pitta inflammation"),
    # Dairy
    ("Pitta", "PITTA_GENERAL", "milk",           "Pathya", "Sweet, cool — premier Pitta-pacifier, builds Ojas"),
    ("Pitta", "PITTA_GENERAL", "ghee",           "Pathya", "Sweet, cooling — reduces Pitta fire, best Pitta fat"),
    ("Pitta", "PITTA_GENERAL", "butter",         "Pathya", "Cooling, sweet — moderate fat for Pitta"),
    ("Pitta", "PITTA_GENERAL", "cottage cheese", "Pathya", "Cool, fresh — good protein for Pitta"),
    ("Pitta", "PITTA_GENERAL", "paneer",         "Pathya", "Fresh, cooling — good protein source for Pitta"),
    # Legumes
    ("Pitta", "PITTA_GENERAL", "moong dal",      "Pathya", "Cool, sweet, light — best dal for Pitta"),
    ("Pitta", "PITTA_GENERAL", "chana dal",      "Pathya", "Astringent, cooling — good for Pitta"),
    ("Pitta", "PITTA_GENERAL", "toor dal",       "Pathya", "Light, moderate — acceptable for Pitta"),
    ("Pitta", "PITTA_GENERAL", "masoor dal",     "Pathya", "Cooling, light — good for Pitta"),
    ("Pitta", "PITTA_GENERAL", "tofu",           "Pathya", "Cool, heavy — reduces Pitta heat"),
    ("Pitta", "PITTA_GENERAL", "tempeh",         "Pathya", "Fermented, protein — moderate for Pitta"),
    ("Pitta", "PITTA_GENERAL", "edamame",        "Pathya", "Cool, protein — acceptable for Pitta"),
    # Oils
    ("Pitta", "PITTA_GENERAL", "coconut oil",    "Pathya", "Cooling — ideal Pitta oil"),
    ("Pitta", "PITTA_GENERAL", "olive oil",      "Pathya", "Neutral, light — good Pitta oil"),
    ("Pitta", "PITTA_GENERAL", "sunflower oil",  "Pathya", "Cooling — good for Pitta"),
    # Spices
    ("Pitta", "PITTA_GENERAL", "coriander",      "Pathya", "Cooling, tridoshic — primary Pitta spice"),
    ("Pitta", "PITTA_GENERAL", "cumin",          "Pathya", "Cooling digestive — good for Pitta digestion"),
    ("Pitta", "PITTA_GENERAL", "cardamom",       "Pathya", "Cool, aromatic — reduces Pitta Pachana excess"),
    ("Pitta", "PITTA_GENERAL", "fennel",         "Pathya", "Sweet, cooling — Pitta's digestive spice"),
    ("Pitta", "PITTA_GENERAL", "fennel seeds",   "Pathya", "Sweet, cooling — reduces Pitta acidity"),
    ("Pitta", "PITTA_GENERAL", "mint",           "Pathya", "Sheeta — cools Pitta inflammation"),
    ("Pitta", "PITTA_GENERAL", "turmeric",       "Pathya", "Bitter, cooling — anti-inflammatory for Pitta"),
    ("Pitta", "PITTA_GENERAL", "saffron",        "Pathya", "Tridoshic, cooling — excellent for Pitta Rakta"),
    ("Pitta", "PITTA_GENERAL", "cilantro",       "Pathya", "Cooling — cools Pitta digestive fire"),
    ("Pitta", "PITTA_GENERAL", "parsley",        "Pathya", "Cooling, bitter — reduces Pitta excess"),
    ("Pitta", "PITTA_GENERAL", "dill",           "Pathya", "Cooling, aromatic — good for Pitta"),
    # Sweeteners
    ("Pitta", "PITTA_GENERAL", "jaggery",        "Pathya", "Warm but natural — moderate for Pitta (unrefined)"),
    ("Pitta", "PITTA_GENERAL", "maple syrup",    "Pathya", "Cool, sweet — excellent Pitta sweetener"),

    # =========================================================
    # PITTA — APATHYA (Hot, spicy, sour, pungent)
    # =========================================================
    ("Pitta", "PITTA_GENERAL", "garlic",         "Apathya", "Ushna, Tikshna — aggravates Pitta Rakta"),
    ("Pitta", "PITTA_GENERAL", "onion",          "Apathya", "Pungent, heating — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "chili",          "Apathya", "Very hot, pungent — strongly aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "chili pepper",   "Apathya", "Ushna — most aggravating food for Pitta"),
    ("Pitta", "PITTA_GENERAL", "green chilli",   "Apathya", "Pungent, hot — inflames Pitta"),
    ("Pitta", "PITTA_GENERAL", "tomato",         "Apathya", "Sour, heating — aggravates Pitta acidity"),
    ("Pitta", "PITTA_GENERAL", "eggplant",       "Apathya", "Sour, heating — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "tamarind",       "Apathya", "Amla, very sour — strongly aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "pickle",         "Apathya", "Sour-salty — aggravates Pitta acid"),
    ("Pitta", "PITTA_GENERAL", "alcohol",        "Apathya", "Ushna, Amla — directly aggravates Pitta Rakta"),
    ("Pitta", "PITTA_GENERAL", "coffee",         "Apathya", "Bitter-heating, Amla — aggravates Pitta acidity"),
    ("Pitta", "PITTA_GENERAL", "black tea",      "Apathya", "Tannic, heating — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "cold drinks",    "Apathya", "Carbonated-sour — Pitta aggravating"),
    ("Pitta", "PITTA_GENERAL", "sugar",          "Apathya", "Refined, Abhishyandi — creates Ama"),
    ("Pitta", "PITTA_GENERAL", "beef",           "Apathya", "Hot, heavy — strongly aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "pork",           "Apathya", "Hot, heavy — aggravates Pitta inflammation"),
    ("Pitta", "PITTA_GENERAL", "mutton",         "Apathya", "Hot, heavy — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "mustard",        "Apathya", "Hot, pungent — aggravates Pitta fire"),
    ("Pitta", "PITTA_GENERAL", "mustard oil",    "Apathya", "Heating — can aggravate Pitta in excess"),
    ("Pitta", "PITTA_GENERAL", "mustard seeds",  "Apathya", "Ushna, Tikshna — heating seeds for Pitta"),
    ("Pitta", "PITTA_GENERAL", "sesame oil",     "Apathya", "Heating — use sparingly for Pitta"),
    ("Pitta", "PITTA_GENERAL", "black pepper",   "Apathya", "Hot, pungent — aggravates Pitta in excess"),
    ("Pitta", "PITTA_GENERAL", "clove",          "Apathya", "Very hot — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "asafoetida",     "Apathya", "Pungent, heating — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "lemon",          "Apathya", "Sour — aggravates Pitta acidity in excess"),
    ("Pitta", "PITTA_GENERAL", "cranberry",      "Apathya", "Very sour — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "mace",           "Apathya", "Heating — aggravates Pitta"),
    ("Pitta", "PITTA_GENERAL", "sweetened drinks","Apathya","Sugar-Amla — creates Ama, aggravates Pitta"),

    # =========================================================
    # KAPHA — PATHYA (Light, dry, warm, bitter-pungent-astringent)
    # =========================================================
    # Grains
    ("Kapha", "KAPHA_GENERAL", "barley",         "Pathya", "Ruksha, Laghu — the premier Kapha-reducing grain"),
    ("Kapha", "KAPHA_GENERAL", "buckwheat",      "Pathya", "Dry, light, warm — ideal grain for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "millet",         "Pathya", "Light, dry — Laghu-Ruksha for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "ragi",           "Pathya", "Dry, light — excellent Kapha-reducing millet"),
    ("Kapha", "KAPHA_GENERAL", "jowar",          "Pathya", "Light, dry — Lekhan for Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "bajra",          "Pathya", "Warm, light — reduces Kapha moisture"),
    ("Kapha", "KAPHA_GENERAL", "oats",           "Pathya", "Dry oats — reduces Kapha with its fiber"),
    ("Kapha", "KAPHA_GENERAL", "corn",           "Pathya", "Dry, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "quinoa",         "Pathya", "Light, dry protein — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "amaranth",       "Pathya", "Light, dry — Lekhan for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "farro",          "Pathya", "Light grain — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "rye",            "Pathya", "Dry, heavy — warm grain, reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "poha",           "Pathya", "Light, easy — acceptable for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "upma",           "Pathya", "Dry, warm — reduces Kapha when lightly oiled"),
    ("Kapha", "KAPHA_GENERAL", "idli",           "Pathya", "Light, fermented — acceptable for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "dosa",           "Pathya", "Thin, fermented — light for Kapha"),
    # Vegetables
    ("Kapha", "KAPHA_GENERAL", "asparagus",      "Pathya", "Bitter, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "beets",          "Pathya", "Bitter, astringent — moderate for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "broccoli",       "Pathya", "Bitter, dry — excellent Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "brussels sprouts","Pathya","Bitter, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "cabbage",        "Pathya", "Dry, astringent — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "cauliflower",    "Pathya", "Dry, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "celery",         "Pathya", "Bitter, dry, light — excellent Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "eggplant",       "Pathya", "Bitter, dry — reduces Kapha when properly cooked"),
    ("Kapha", "KAPHA_GENERAL", "garlic",         "Pathya", "Pungent, heating — Lekhan for Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "green beans",    "Pathya", "Dry, astringent — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "kale",           "Pathya", "Bitter, dry — prime Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "leafy greens",   "Pathya", "Bitter, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "mushroom",       "Pathya", "Dry, bitter — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "onion",          "Pathya", "Pungent, heating — Deepana for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "peas",           "Pathya", "Astringent, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "pepper",         "Pathya", "Hot, pungent — Agni-deepana, primary Kapha spice"),
    ("Kapha", "KAPHA_GENERAL", "radish",         "Pathya", "Pungent, Ruksha — Lekhan for Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "spinach",        "Pathya", "Bitter, astringent — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "turnip",         "Pathya", "Pungent, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "leeks",          "Pathya", "Pungent, heating — Deepana for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "bitter gourd",   "Pathya", "Very bitter, dry — excellent Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "bottle gourd",   "Pathya", "Light, dry — Laghu for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "drumstick",      "Pathya", "Tikta-Katu — Lekhan for Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "bok choy",       "Pathya", "Bitter, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "arugula",        "Pathya", "Bitter, pungent — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "tomato",         "Pathya", "Sour, light — moderate for Kapha Agni"),
    ("Kapha", "KAPHA_GENERAL", "cucumber",       "Pathya", "Light, hydrating — moderate for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "carrot",         "Pathya", "Sweet-bitter, light — acceptable for Kapha"),
    # Fruits
    ("Kapha", "KAPHA_GENERAL", "apple",          "Pathya", "Astringent, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "apricot",        "Pathya", "Light, sour — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "berries",        "Pathya", "Astringent, light — excellent for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "blueberry",      "Pathya", "Astringent, light — antioxidant Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "cherry",         "Pathya", "Astringent, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "cranberry",      "Pathya", "Sour, astringent — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "fig",            "Pathya", "Astringent, dry — moderate for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "guava",          "Pathya", "Astringent, light — excellent Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "peach",          "Pathya", "Light, astringent — acceptable for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "pear",           "Pathya", "Dry, astringent — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "pomegranate",    "Pathya", "Astringent — tridoshic, especially good for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "plum",           "Pathya", "Astringent, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "kiwi",           "Pathya", "Astringent, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "lemon",          "Pathya", "Sour, Agni-deepana — reduces Kapha sluggishness"),
    ("Kapha", "KAPHA_GENERAL", "amla",           "Pathya", "Sour-astringent, tridoshic — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "papaya",         "Pathya", "Digestive enzymes — reduces Kapha Meda"),
    # Legumes
    ("Kapha", "KAPHA_GENERAL", "moong dal",      "Pathya", "Light, dry — best dal for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "masoor dal",     "Pathya", "Light lentil — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "chana dal",      "Pathya", "Dry, astringent — Lekhan for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "horsegram",      "Pathya", "Ruksha, Ushna — best Kapha-reducing legume"),
    ("Kapha", "KAPHA_GENERAL", "toor dal",       "Pathya", "Light — acceptable for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "tofu",           "Pathya", "Light, astringent — acceptable protein for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "edamame",        "Pathya", "Light, protein — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "tempeh",         "Pathya", "Dry, protein — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "sprouted moong", "Pathya", "Laghu, easy — reduces Kapha"),
    # Oils (minimal)
    ("Kapha", "KAPHA_GENERAL", "mustard oil",    "Pathya", "Heating — best Kapha oil, Agni-deepana"),
    ("Kapha", "KAPHA_GENERAL", "sunflower oil",  "Pathya", "Light — acceptable minimal oil for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "ghee",           "Pathya", "Tridoshic — small amounts acceptable for Kapha"),
    # Sweeteners
    ("Kapha", "KAPHA_GENERAL", "honey",          "Pathya", "Ruksha — ONLY sweetener for Kapha (never heat)"),
    # Spices (all reduce Kapha)
    ("Kapha", "KAPHA_GENERAL", "ginger",         "Pathya", "Ushna — primary Kapha-pacifying spice"),
    ("Kapha", "KAPHA_GENERAL", "black pepper",   "Pathya", "Very hot — prime Kapha-destroyer"),
    ("Kapha", "KAPHA_GENERAL", "cumin",          "Pathya", "Warm, Deepana — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "coriander",      "Pathya", "Tridoshic — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "cardamom",       "Pathya", "Aromatic, warm — pacifies Kapha Apana"),
    ("Kapha", "KAPHA_GENERAL", "cinnamon",       "Pathya", "Warm, drying — excellent Kapha-reducer"),
    ("Kapha", "KAPHA_GENERAL", "turmeric",       "Pathya", "Bitter-warm — Lekhan for Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "fennel",         "Pathya", "Aromatic, Deepana — moderate for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "fennel seeds",   "Pathya", "Deepana — reduces Kapha gas"),
    ("Kapha", "KAPHA_GENERAL", "asafoetida",     "Pathya", "Ushna, Tikshna — primary Kapha digestive"),
    ("Kapha", "KAPHA_GENERAL", "clove",          "Pathya", "Very hot — Agni-deepana for Kapha cold"),
    ("Kapha", "KAPHA_GENERAL", "nutmeg",         "Pathya", "Warm, aromatic — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "mace",           "Pathya", "Warm, Tikshna — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "fenugreek",      "Pathya", "Bitter, warm — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "mustard",        "Pathya", "Pungent, heating — Kapha-pacifying"),
    ("Kapha", "KAPHA_GENERAL", "mustard seeds",  "Pathya", "Ushna — primary Kapha-pacifying tempering"),
    ("Kapha", "KAPHA_GENERAL", "ajwain",         "Pathya", "Ushna, Tikshna — Agni-deepana for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "mint",           "Pathya", "Aromatic, light — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "rosemary",       "Pathya", "Warm, aromatic — stimulates Kapha Agni"),
    ("Kapha", "KAPHA_GENERAL", "thyme",          "Pathya", "Warm, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "oregano",        "Pathya", "Warm, dry — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "cilantro",       "Pathya", "Cooling, digestive — light for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "parsley",        "Pathya", "Light, diuretic — reduces Kapha water"),
    ("Kapha", "KAPHA_GENERAL", "rock salt",      "Pathya", "Mineral-rich, light — better than table salt for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "black salt",     "Pathya", "Digestive — reduces Kapha gas"),
    # Protein
    ("Kapha", "KAPHA_GENERAL", "chicken",        "Pathya", "Lean, warm — acceptable protein for Kapha (light)"),
    ("Kapha", "KAPHA_GENERAL", "fish",           "Pathya", "Light, omega — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "egg",            "Pathya", "Protein, warm — moderate for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "shrimp",         "Pathya", "Light protein — reduces Kapha"),
    # Special items
    ("Kapha", "KAPHA_GENERAL", "sattu",          "Pathya", "Ruksha, Laghu — premier Kapha-reducing flour"),
    ("Kapha", "KAPHA_GENERAL", "buttermilk",     "Pathya", "Diluted, sour, light — excellent for Kapha Agni"),
    ("Kapha", "KAPHA_GENERAL", "rasam",          "Pathya", "Warm, light, spiced — Kapha Agni stimulant"),
    ("Kapha", "KAPHA_GENERAL", "sambar",         "Pathya", "Spiced, hot, light — good Kapha meal"),
    ("Kapha", "KAPHA_GENERAL", "green tea",      "Pathya", "Bitter, light — reduces Kapha oxidation"),
    ("Kapha", "KAPHA_GENERAL", "tea",            "Pathya", "Warm, stimulant — acceptable for Kapha Agni"),
    ("Kapha", "KAPHA_GENERAL", "coffee",         "Pathya", "Bitter, stimulant — stimulates Kapha Agni"),
    ("Kapha", "KAPHA_GENERAL", "lemon grass",    "Pathya", "Aromatic, diaphoretic — reduces Kapha"),
    ("Kapha", "KAPHA_GENERAL", "aloe vera juice","Pathya", "Bitter, digestive — reduces Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "triphala",       "Pathya", "Tridoshic, Lekhan — excellent Kapha Rasayana"),
    ("Kapha", "KAPHA_GENERAL", "giloy",          "Pathya", "Tikta — reduces Kapha Ama"),
    ("Kapha", "KAPHA_GENERAL", "neem",           "Pathya", "Very bitter — Lekhan for Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "karela juice",   "Pathya", "Tikta-Ruksha — prime Kapha-reducer for Meda"),

    # =========================================================
    # KAPHA — APATHYA (Heavy, oily, cold, sweet-sour-salty)
    # =========================================================
    ("Kapha", "KAPHA_GENERAL", "milk",           "Apathya", "Heavy, cold, sweet — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "butter",         "Apathya", "Heavy, oily — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "cheese",         "Apathya", "Heavy, cold — strongly increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "cream",          "Apathya", "Heavy, cold — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "yogurt",         "Apathya", "Heavy, sour, cold — increases Kapha-Ama"),
    ("Kapha", "KAPHA_GENERAL", "banana",         "Apathya", "Heavy, sweet, cold — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "coconut",        "Apathya", "Heavy, sweet, oily — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "dates",          "Apathya", "Heavy, sweet — increases Kapha in excess"),
    ("Kapha", "KAPHA_GENERAL", "mango",          "Apathya", "Sweet, heavy, juicy — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "avocado",        "Apathya", "Heavy, oily — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "pineapple",      "Apathya", "Sweet-sour — increases Kapha-Pitta"),
    ("Kapha", "KAPHA_GENERAL", "wheat",          "Apathya", "Heavy, sticky — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "rice",           "Apathya", "Heavy, sticky — increases Kapha when excess"),
    ("Kapha", "KAPHA_GENERAL", "pasta",          "Apathya", "Heavy, refined — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "sweet potato",   "Apathya", "Heavy, sweet — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "yam",            "Apathya", "Heavy, sweet — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "kidney beans",   "Apathya", "Heavy — increases Kapha-Ama"),
    ("Kapha", "KAPHA_GENERAL", "urad dal",       "Apathya", "Heavy, Abhishyandi — strongly increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "soybean",        "Apathya", "Heavy — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "cashew",         "Apathya", "Heavy, oily — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "walnut",         "Apathya", "Heavy, oily — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "pistachio",      "Apathya", "Heavy — increases Kapha in excess"),
    ("Kapha", "KAPHA_GENERAL", "sesame",         "Apathya", "Heavy, oily — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "peanut",         "Apathya", "Heavy, oily — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "jaggery",        "Apathya", "Sweet, heavy — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "sugar",          "Apathya", "Sweet, heavy — primary Kapha-increaser"),
    ("Kapha", "KAPHA_GENERAL", "maple syrup",    "Apathya", "Sweet — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "honey",          "Pathya",  "Ruksha — ONLY sweetener allowed for Kapha"),
    ("Kapha", "KAPHA_GENERAL", "coconut oil",    "Apathya", "Heavy — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "olive oil",      "Apathya", "Heavy — increases Kapha in excess"),
    ("Kapha", "KAPHA_GENERAL", "cold drinks",    "Apathya", "Cold, sweet — extinguishes Kapha Agni"),
    ("Kapha", "KAPHA_GENERAL", "sweetened drinks","Apathya","Sweet-cold — severely increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "alcohol",        "Apathya", "Heavy, Abhishyandi — increases Kapha-Ama"),
    ("Kapha", "KAPHA_GENERAL", "beef",           "Apathya", "Heavy, cold — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "pork",           "Apathya", "Heavy, cold — increases Kapha"),
    ("Kapha", "KAPHA_GENERAL", "lamb",           "Apathya", "Heavy — increases Kapha Meda"),
    ("Kapha", "KAPHA_GENERAL", "pickle",         "Apathya", "Sour-salty — aggravates Kapha-Pitta"),
    ("Kapha", "KAPHA_GENERAL", "papad",          "Apathya", "Fried, salty — increases Kapha"),

    # =========================================================
    # GENERAL — PATHYA (Tridoshic foods)
    # =========================================================
    ("General", "GENERAL", "moong dal",      "Pathya", "Tridoshic — easiest legume for all constitutions"),
    ("General", "GENERAL", "ghee",           "Pathya", "Tridoshic — best fat, Ojas-building for all doshas"),
    ("General", "GENERAL", "pomegranate",    "Pathya", "Tridoshic — anti-inflammatory for all doshas"),
    ("General", "GENERAL", "amla",           "Pathya", "Tridoshic Rasayana — rejuvenating for all doshas"),
    ("General", "GENERAL", "turmeric",       "Pathya", "Tridoshic anti-inflammatory — essential spice"),
    ("General", "GENERAL", "ginger",         "Pathya", "Universal Agni-deepana — benefits all doshas"),
    ("General", "GENERAL", "coriander",      "Pathya", "Tridoshic — digestive herb for all doshas"),
    ("General", "GENERAL", "triphala",       "Pathya", "Tridoshic Rasayana — excellent for all doshas"),
    ("General", "GENERAL", "coconut water",  "Pathya", "Tridoshic electrolyte — excellent hydration"),
    ("General", "GENERAL", "buttermilk",     "Pathya", "Tridoshic when diluted — digestive for all"),
    ("General", "GENERAL", "khichdi",        "Pathya", "Tridoshic detox meal — ideal for all doshas"),
    ("General", "GENERAL", "sprouted moong", "Pathya", "Tridoshic protein — best sprout for all doshas"),
]

# ---------------------------------------------------------------------------

def load_existing_rules():
    """Load existing rules to avoid duplicates."""
    existing = set()
    if DATA_PATH.exists():
        with DATA_PATH.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                key = (
                    row.get("Dosha", "").strip(),
                    row.get("FoodPattern", "").strip().lower(),
                    row.get("Classification", "").strip(),
                )
                existing.add(key)
    return existing


def main():
    existing = load_existing_rules()
    print(f"Existing rules loaded: {len(existing)}")

    new_rows = []
    skipped = 0
    for dosha, condition, pattern, classification, reason in CLASSICAL_RULES:
        key = (dosha, pattern.lower(), classification)
        if key in existing:
            skipped += 1
            continue
        new_rows.append({
            "condition":       condition,
            "Dosha":           dosha,
            "FoodPattern":     pattern,
            "Classification":  classification,
            "Reason":          reason,
            "Source":          SOURCE,
        })
        existing.add(key)

    print(f"New rules to add: {len(new_rows)}")
    print(f"Skipped (already exist): {skipped}")

    if not new_rows:
        print("Nothing to add.")
        return

    # Append to CSV
    with DATA_PATH.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["condition", "Dosha", "FoodPattern", "Classification", "Reason", "Source"],
        )
        writer.writerows(new_rows)

    print(f"\n✅ Appended {len(new_rows)} classical rules to {DATA_PATH}")
    print(f"Total rows now: {sum(1 for _ in DATA_PATH.open()) - 1}")  # -1 for header

    # Quick test
    print("\n--- Verification test ---")
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    # Clear lru_cache so engine reloads
    from app.services.pathya_apathya import load_pathya_apathya_rules
    load_pathya_apathya_rules.cache_clear()
    from app.services.pathya_apathya import PathyaApathyaEngine
    engine = PathyaApathyaEngine()
    print(f"Rules reloaded: {len(engine.rules)}")

    test_cases = [
        ("buckwheat",     ["Vata"],  "Pathya"),
        ("Sesame Seeds",  ["Vata"],  "Pathya"),
        ("ghee",          ["Vata"],  "Pathya"),
        ("Barley",        ["Kapha"], "Pathya"),
        ("ginger",        ["Kapha"], "Pathya"),
        ("banana",        ["Kapha"], "Apathya"),
        ("milk",          ["Kapha"], "Apathya"),
        ("cucumber",      ["Pitta"], "Pathya"),
        ("garlic",        ["Pitta"], "Apathya"),
        ("pomegranate",   ["Vata"],  "Pathya"),
    ]

    passed = 0
    for food, doshas, expected in test_cases:
        cls, _, _ = engine.classify_food(food, doshas)
        ok = "✅" if cls == expected else "❌"
        print(f"  {ok} {food} ({doshas[0]}): got={cls}, expected={expected}")
        if cls == expected:
            passed += 1

    print(f"\nPassed {passed}/{len(test_cases)} verification tests")


if __name__ == "__main__":
    main()

"""
Ayurvedic term normalization mappings.

Used by enrichment scripts to normalize English terms to Sanskrit (lowercase).
Also contains classical derivation rules for Guna from Rasa/Virya.
"""

# =============================================================================
# RASA NORMALIZATION
# English → Sanskrit (lowercase)
# =============================================================================
RASA_NORMALIZE = {
    # English → Sanskrit
    "sweet": "madhura",
    "sour": "amla",
    "salty": "lavana",
    "salt": "lavana",
    "pungent": "katu",
    "spicy": "katu",
    "bitter": "tikta",
    "astringent": "kashaya",
    # Sanskrit variants (normalize case)
    "madhura": "madhura",
    "amla": "amla",
    "lavana": "lavana",
    "katu": "katu",
    "tikta": "tikta",
    "kashaya": "kashaya",
}

# =============================================================================
# VIRYA NORMALIZATION
# =============================================================================
VIRYA_NORMALIZE = {
    "hot": "ushna",
    "heating": "ushna",
    "warm": "ushna",
    "ushna": "ushna",
    "cold": "sheeta",
    "cooling": "sheeta",
    "cool": "sheeta",
    "sheeta": "sheeta",
    "neutral": "sama",
    "variable": "sama",
    "slightly sheeta": "sheeta",  # Normalize "Slightly Sheeta" → "sheeta"
}

# =============================================================================
# VIPAKA NORMALIZATION
# =============================================================================
VIPAKA_NORMALIZE = {
    "sweet": "madhura",
    "pungent": "katu",
    "sour": "amla",
    "madhura": "madhura",
    "katu": "katu",
    "amla": "amla",
}

# =============================================================================
# GUNA NORMALIZATION
# English → Sanskrit (lowercase)
# =============================================================================
GUNA_NORMALIZE = {
    # English → Sanskrit
    "heavy": "guru",
    "light": "laghu",
    "oily": "snigdha",
    "unctuous": "snigdha",
    "fatty": "snigdha",
    "moist": "snigdha",
    "dry": "ruksha",
    "drying": "ruksha",
    "hot": "ushna",
    "warm": "ushna",
    "cold": "sheeta",
    "cool": "sheeta",
    "sharp": "teekshna",
    "penetrating": "teekshna",
    "dull": "manda",
    "slow": "manda",
    "slimy": "picchila",
    "sticky": "picchila",
    "mucilaginous": "picchila",  # From prototype_110 preprocessing
    "rough": "khara",
    "subtle": "sukshma",
    "solid": "sthira",
    "stable": "sthira",
    "mobile": "chala",
    "soft": "mridu",
    "hard": "kathina",
    # Sanskrit already correct
    "guru": "guru",
    "laghu": "laghu",
    "snigdha": "snigdha",
    "ruksha": "ruksha",
    "ushna": "ushna",
    "sheeta": "sheeta",
    "teekshna": "teekshna",
    "tikshna": "teekshna",  # Spelling variant normalization
    "manda": "manda",
    "picchila": "picchila",
    "khara": "khara",
    "sukshma": "sukshma",
    "sthira": "sthira",
    "chala": "chala",
    "mridu": "mridu",
    "kathina": "kathina",
}

# Special Guna values to handle
GUNA_SKIP_VALUES = {"medium", "-", ""}  # Treat as missing (will derive from Rasa)

# =============================================================================
# RASA → GUNA DERIVATION
# Classical derivation for items with NO Guna data
# Based on Charaka Samhita and Ashtanga Hridaya
# =============================================================================
RASA_TO_GUNA = {
    "madhura": ["guru", "snigdha", "sheeta"],
    "amla": ["laghu", "snigdha", "ushna"],
    "lavana": ["guru", "snigdha", "ushna"],
    "katu": ["laghu", "ruksha", "ushna"],
    "tikta": ["laghu", "ruksha", "sheeta"],
    "kashaya": ["laghu", "ruksha", "sheeta"],
}

# =============================================================================
# VIPAKA GUNA REINFORCEMENT
# Secondary reinforcement based on post-digestive effect
# =============================================================================
VIPAKA_GUNA_REINFORCEMENT = {
    "madhura": ["guru", "snigdha"],
    "katu": ["laghu", "ruksha"],
    "amla": ["snigdha"],
}

# =============================================================================
# DOSHA EFFECT PARSING
# Keywords to parse Dosha_Effect column from prototype_110
# =============================================================================
DOSHA_PACIFIES_KEYWORDS = [
    "pacifies",
    "reduces",
    "balances",
    "calms",
    "soothes",
    "decreases",
    "-",  # V-, P-, K- notation
]

DOSHA_AGGRAVATES_KEYWORDS = [
    "increases",
    "aggravates",
    "may increase",
    "elevates",
    "imbalances",
    "+",  # V+, P+, K+ notation
]

# =============================================================================
# CONDITION RULES (Pathya-Apathya)
# Classical Ayurvedic dietary guidelines for each condition
# =============================================================================
CONDITION_RULES = {
    "PRAMEHA": {  # Diabetes (Madhumeha = specifically T2DM)
        "apathya": {
            "rasa": ["madhura", "amla"],
            "guna": ["guru", "snigdha"],
            "virya": [],
            "flags": [],
        },
        "pathya": {
            "rasa": ["tikta", "kashaya", "katu"],
            "guna": ["laghu", "ruksha"],
            "virya": [],
            "flags": [],
        },
    },
    "VATARAKTA": {  # Gout
        "apathya": {
            "rasa": ["amla", "lavana", "katu"],
            "guna": ["guru"],
            "virya": [],
            "flags": ["is_abhishyandi"],
        },
        "pathya": {
            "rasa": ["tikta", "kashaya", "madhura"],
            "guna": [],
            "virya": ["sheeta"],
            "flags": [],
        },
    },
    "ASHMARI": {  # Kidney Stones
        "apathya": {
            "rasa": ["madhura"],
            "guna": ["guru", "snigdha"],
            "virya": [],
            "flags": [],
        },
        "pathya": {
            "rasa": ["tikta", "kashaya"],
            "guna": ["laghu"],
            "virya": ["ushna"],
            "flags": [],
        },
    },
    "AMAVATA": {  # Rheumatoid Arthritis
        "apathya": {
            "rasa": ["amla", "lavana"],
            "guna": ["guru", "snigdha"],
            "virya": [],
            "flags": ["is_abhishyandi", "ama_forming"],
        },
        "pathya": {
            "rasa": [],
            "guna": ["laghu", "ruksha"],
            "virya": ["ushna"],
            "flags": [],
        },
    },
    "YAKRITODARA": {  # Fatty Liver (Yakrit = liver, Udara = abdominal disorder)
        "apathya": {
            "rasa": ["amla", "lavana"],
            "guna": ["guru", "snigdha"],
            "virya": [],
            "flags": ["is_abhishyandi"],
        },
        "pathya": {
            "rasa": ["tikta"],
            "guna": ["laghu"],
            "virya": [],
            "flags": [],
        },
    },
    "MUTRAKRICHRA": {  # CKD / Urinary disorders
        "apathya": {
            "rasa": ["lavana", "amla"],
            "guna": [],
            "virya": [],
            "flags": ["is_abhishyandi"],
        },
        "pathya": {
            "rasa": ["tikta", "kashaya"],
            "guna": ["laghu"],
            "virya": [],
            "flags": [],
        },
    },
    "AMLAPITTA": {  # GERD / Acid reflux
        "apathya": {
            "rasa": ["amla", "katu", "lavana"],
            "guna": [],
            "virya": ["ushna"],
            "flags": [],
        },
        "pathya": {
            "rasa": ["madhura", "kashaya"],
            "guna": [],
            "virya": ["sheeta"],
            "flags": [],
        },
    },
    "MEDOROGA": {  # Dyslipidemia / Obesity (Medo Dhatu vitiation)
        "apathya": {
            "rasa": ["madhura"],
            "guna": ["guru", "snigdha"],
            "virya": [],
            "flags": ["is_abhishyandi"],
        },
        "pathya": {
            "rasa": ["katu", "tikta", "kashaya"],
            "guna": ["laghu", "ruksha"],
            "virya": [],
            "flags": [],
        },
    },
}

# =============================================================================
# AYURVEDIC ↔ MODERN CONDITION MAPPING
# Maps Ayurvedic condition names to modern diagnostic codes
# =============================================================================
AYURVEDIC_TO_MODERN = {
    "PRAMEHA": ["T2DM", "T1DM", "PRE_DM"],
    "VATARAKTA": ["GOUT", "HYPERURICEMIA"],
    "ASHMARI": ["KIDNEY_STONES", "KIDNEY_STONES_OXALATE", "KIDNEY_STONES_URATE"],
    "AMAVATA": ["RHEUMATOID_ARTHRITIS_AMAVATA"],
    "YAKRITODARA": ["NAFLD", "LIVER_CIRRHOSIS_COMPENSATED", "LIVER_CIRRHOSIS_DECOMPENSATED"],
    "MUTRAKRICHRA": ["CKD_STAGE_1_2", "CKD_STAGE_3", "CKD_STAGE_4", "CKD_STAGE_5_DIALYSIS"],
    "AMLAPITTA": ["GERD_AMLAPITTA", "PEPTIC_ULCER"],
    "MEDOROGA": ["OBESITY", "DYSLIPIDEMIA", "HYPERLIPIDEMIA", "PCOS"],
    "RAKTAGATA_VATA": ["HTN"],
    "HRIDROGA": ["CAD", "HEART_FAILURE"],
}

# Reverse mapping: Modern → Ayurvedic
MODERN_TO_AYURVEDIC = {}
for ayur, modern_list in AYURVEDIC_TO_MODERN.items():
    for modern in modern_list:
        MODERN_TO_AYURVEDIC[modern] = ayur

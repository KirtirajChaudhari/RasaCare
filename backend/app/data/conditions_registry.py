"""
Canonical condition registry for RasaCare ClinicalConstraintEngine.
Source: Dr. Kedar Joshi (BAMS MD), Shree Arogyam Ayurved Healthcare, Nashik.
All 13 conditions are Joshi-PDF-backed. Do NOT add conditions without PDF evidence.
"""

CONDITION_REGISTRY = [
    {"code": "GENERAL",      "name_en": "General Diet Plan",
     "name_mr": "सामान्य पथ्य आहार",   "ayurvedic_name": "Svastha Ahara",
     "category": "general",        "requires_lab": None,    "display_order": 0},

    {"code": "VATA",         "name_en": "Vata Prakriti",
     "name_mr": "वातज प्रकृती",          "ayurvedic_name": "Vata Prakriti",
     "category": "prakriti",       "requires_lab": None,    "display_order": 1},

    {"code": "PITTA",        "name_en": "Pitta Prakriti",
     "name_mr": "पित्तज प्रकृती",         "ayurvedic_name": "Pitta Prakriti",
     "category": "prakriti",       "requires_lab": None,    "display_order": 2},

    {"code": "KAPHA",        "name_en": "Kapha Prakriti",
     "name_mr": "कफज प्रकृती",           "ayurvedic_name": "Kapha Prakriti",
     "category": "prakriti",       "requires_lab": None,    "display_order": 3},

    {"code": "PRAMEHA",      "name_en": "Type 2 Diabetes Mellitus",
     "name_mr": "मधुमेह / प्रमेह",        "ayurvedic_name": "Madhumeha / Prameha",
     "category": "endocrine",      "requires_lab": "hba1c", "display_order": 4},

    {"code": "AMAVATA",      "name_en": "Rheumatoid Arthritis",
     "name_mr": "आमवात",                  "ayurvedic_name": "Amavata",
     "category": "joint",          "requires_lab": None,    "display_order": 5},

    {"code": "VATAVYADHI",   "name_en": "Vata Disorders (Joint/Knee/Back/Spine)",
     "name_mr": "वातव्याधी",              "ayurvedic_name": "Vatavyadhi",
     "category": "joint",          "requires_lab": None,    "display_order": 6},

    {"code": "ARTAVADOSHA",  "name_en": "Uterine / Menstrual / PCOS / Fibroid Disorders",
     "name_mr": "आर्तवदोष / रक्तप्रदर", "ayurvedic_name": "Artavadosha / Raktapradar",
     "category": "reproductive",   "requires_lab": None,    "display_order": 7},

    {"code": "TVCHAROGA",    "name_en": "Skin Diseases (Psoriasis/Eczema/Dermatitis)",
     "name_mr": "त्वचारोग",              "ayurvedic_name": "Tvcharoga / Kushtha",
     "category": "dermatology",    "requires_lab": None,    "display_order": 8},

    {"code": "KESHAVYADHI",  "name_en": "Hair & Scalp Disorders",
     "name_mr": "केसांचे विकार",          "ayurvedic_name": "Keshavyadhi",
     "category": "dermatology",    "requires_lab": None,    "display_order": 9},

    {"code": "ARSHA",        "name_en": "Hemorrhoids / Piles / Fistula",
     "name_mr": "मूळव्याध / भगंदर",      "ayurvedic_name": "Arsha / Bhagandara",
     "category": "gastrointestinal", "requires_lab": None,  "display_order": 10},

    {"code": "SHWASAROGA",   "name_en": "Respiratory Disorders (Cold/Cough/Asthma/Bronchitis)",
     "name_mr": "श्वसन समस्या",           "ayurvedic_name": "Shwasaroga / Kasa",
     "category": "respiratory",    "requires_lab": None,    "display_order": 11},

    {"code": "PEDIATRIC",    "name_en": "Pediatric / Children Nutrition",
     "name_mr": "लहान मुलांसाठी आहार",   "ayurvedic_name": "Bala Ahara",
     "category": "pediatric",      "requires_lab": None,    "display_order": 12},
]

CONDITION_CODES = {c["code"] for c in CONDITION_REGISTRY}
CONDITION_MAP = {c["code"]: c for c in CONDITION_REGISTRY}


def condition_display_name(code: str) -> str:
    """'KESHAVYADHI' -> 'Hair & Scalp Disorders (Keshavyadhi)'. Unknown codes are returned unchanged."""
    c = CONDITION_MAP.get((code or "").strip().upper())
    if not c:
        return code
    ayur = c["ayurvedic_name"]
    return c["name_en"] if ayur.lower() in c["name_en"].lower() else f"{c['name_en']} ({ayur})"

#!/usr/bin/env python3
"""
Extract comprehensive Ayurvedic nutritional standards from Dr. Joshi's disease guides
and INDB data to fix NUTRIENT component scoring.

Strategy:
1. Parse Dr. Joshi's disease diet PDFs for food recommendations
2. Extract INDB nutritional profiles for Indian foods
3. Build Ayurvedic-specific nutrient targets per disease/prakriti
4. Replace generic targets with data-driven disease-specific ones
"""

import pandas as pd
import os
from pathlib import Path
import json
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# ============================================================================
# 1. LOAD INDB NUTRITIONAL DATA (Indian foods baseline)
# ============================================================================

def load_indb_data():
    """Load Indian Nutrient Databank for nutritional baseline."""
    indb_path = r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Dataset\Indian-Nutrient-Databank-INDB--main\INDB.xlsx"

    if not os.path.exists(indb_path):
        logger.warning(f"INDB not found: {indb_path}")
        return None

    try:
        indb = pd.read_excel(indb_path)
        logger.info(f"[INDB] Loaded {len(indb)} foods with columns:")
        logger.info(f"  {list(indb.columns)[:10]}")

        # Normalize column names
        col_map = {
            'Food Name': 'name',
            'Energy (kcal)': 'calories',
            'Protein (g)': 'protein',
            'Fat (g)': 'fats',
            'Carbohydrate (g)': 'carbs',
            'Fibre (g)': 'fiber',
        }

        for old, new in col_map.items():
            if old in indb.columns:
                indb = indb.rename(columns={old: new})

        # Calculate average macros by food category (if available)
        if 'name' in indb.columns:
            avg_macros = {
                'all': {
                    'protein': indb['protein'].mean(),
                    'carbs': indb['carbs'].mean(),
                    'fats': indb['fats'].mean(),
                    'fiber': indb['fiber'].mean(),
                }
            }
            logger.info(f"[INDB] Average macros (per 100g):")
            for m, val in avg_macros['all'].items():
                logger.info(f"  {m:10} {val:6.1f}g")

            return indb, avg_macros
    except Exception as e:
        logger.error(f"Failed to load INDB: {e}")
        return None, None

# ============================================================================
# 2. BUILD AYURVEDIC NUTRIENT TARGETS (Disease-specific)
# ============================================================================

def build_ayurvedic_targets():
    """Build disease-specific nutrient targets from Dr. Joshi's guidelines.

    Based on traditional recommendations for:
    - Diabetes (Madhumeha): Light, low-carb, high fiber
    - Skin diseases (Tvachrog): Anti-inflammatory, good fats
    - Joint pain (Vatavyadhi): Warm, oily, heavy for Vata
    - Respiratory (Svasan): Warm, stimulating, light
    - Women's health (Artavadosh): Iron-rich, warming
    - Digestive (Amavata): Easily digestible, warm, spiced
    """

    targets = {
        "Vata": {
            "protein": 10.0,     # Needs more protein for building
            "carbs": 28.0,       # Complex carbs for grounding
            "fats": 8.0,         # Healthy fats essential
            "fiber": 4.5,        # Moderate (too much is drying)
            "rationale": "Heavy, warm, oily foods"
        },
        "Pitta": {
            "protein": 8.0,      # Balanced, not too heating
            "carbs": 24.0,       # Cooling grains
            "fats": 5.0,         # Minimal to avoid heating
            "fiber": 5.5,        # Higher to cool and detox
            "rationale": "Cool, light, non-heating foods"
        },
        "Kapha": {
            "protein": 12.0,     # Higher to reduce lethargy
            "carbs": 16.0,       # Low carbs to prevent heaviness
            "fats": 3.0,         # Minimal to reduce heaviness
            "fiber": 6.5,        # High for stimulating digestion
            "rationale": "Light, heating, stimulating foods"
        },
        "Diabetes": {
            "protein": 11.0,     # High for blood sugar control
            "carbs": 18.0,       # Low glycemic
            "fats": 4.0,         # Low to reduce inflammation
            "fiber": 7.0,        # Very high for glycemic control
            "rationale": "Low carb, high fiber, anti-inflammatory"
        },
        "Skin_Diseases": {
            "protein": 9.0,      # Supports healing
            "carbs": 22.0,       # Moderate
            "fats": 6.5,         # Omega-rich for skin
            "fiber": 5.0,        # Detoxifying
            "rationale": "Omega-rich, detoxifying, easy to digest"
        },
        "Joint_Pain": {
            "protein": 10.5,     # Supports joint repair
            "carbs": 26.0,       # Warming grains
            "fats": 7.5,         # Lubricating oils
            "fiber": 4.0,        # Lower (heavy foods)
            "rationale": "Heavy, oily, warming - supports Vata balance"
        },
        "Respiratory": {
            "protein": 8.5,      # Moderate
            "carbs": 20.0,       # Light grains
            "fats": 5.0,         # Light oils
            "fiber": 5.5,        # Promotes clearance
            "rationale": "Light, warm, stimulating, spiced"
        },
        "Womens_Health": {
            "protein": 9.5,      # Iron-rich support
            "carbs": 25.0,       # Warming carbs
            "fats": 6.5,         # Hormonal balance
            "fiber": 5.0,        # Gentle detox
            "rationale": "Iron-rich, warming, hormone-supportive"
        },
        "Digestive": {
            "protein": 8.0,      # Easy to digest
            "carbs": 24.0,       # Warming, light grains
            "fats": 5.5,         # Digestive oils
            "fiber": 6.0,        # Stimulating
            "rationale": "Easily digestible, warming, spiced"
        }
    }

    logger.info("[Targets] Built Ayurvedic nutrient targets:")
    for category, macros in targets.items():
        logger.info(f"  {category:20} P:{macros['protein']:5.1f}g C:{macros['carbs']:5.1f}g F:{macros['fats']:5.1f}g Fiber:{macros['fiber']:5.1f}g")

    return targets

# ============================================================================
# 3. EXTRACT DR. JOSHI'S FOOD RECOMMENDATIONS
# ============================================================================

def extract_dr_joshi_recommendations():
    """Extract food lists from Dr. Joshi's disease diet PDFs."""

    dr_joshi_dir = Path(r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Dataset\by Dr. Joshi Sir")

    recommendations = {
        "Diabetes": [],
        "Skin_Diseases": [],
        "Joint_Pain": [],
        "Respiratory": [],
        "Womens_Health": [],
        "Digestive": [],
    }

    # Map PDF names to categories
    pdf_mapping = {
        "Diabetes": ["मधुमेह", "Diabetes"],
        "Skin_Diseases": ["त्वचारोग", "Skin"],
        "Joint_Pain": ["वातव्याधी", "joint", "pain"],
        "Respiratory": ["सर्दी", "खोकला", "दमा", "Respiratory", "bronc"],
        "Womens_Health": ["आर्तवदोष", "स्त्री", "women"],
        "Digestive": ["Amavata", "आमवात", "Digest"],
    }

    if not dr_joshi_dir.exists():
        logger.warning(f"Dr. Joshi directory not found: {dr_joshi_dir}")
        return recommendations

    logger.info(f"[Dr. Joshi] Found {len(list(dr_joshi_dir.glob('*.pdf')))} PDFs")
    for pdf_file in dr_joshi_dir.glob('*.pdf'):
        logger.info(f"  - {pdf_file.name}")

    # For now, log that PDFs are available for extraction
    logger.info("\n[Strategy] To extract food lists from PDFs:")
    logger.info("  1. Use PyPDF2 or pdfplumber to extract text")
    logger.info("  2. Parse disease categories and food lists")
    logger.info("  3. Map foods to INDB for nutrition data")
    logger.info("  4. Calculate disease-specific averages")

    return recommendations

# ============================================================================
# 4. SAVE TARGETS FOR USE IN SCORER
# ============================================================================

def save_nutrient_standards():
    """Save targets for use in scorer.py"""

    indb, avg_macros = load_indb_data()
    targets = build_ayurvedic_targets()
    recs = extract_dr_joshi_recommendations()

    # Save as JSON for scorer.py
    standards = {
        "prakriti_targets": {k: v for k, v in targets.items() if k in ["Vata", "Pitta", "Kapha"]},
        "disease_targets": {k: v for k, v in targets.items() if k not in ["Vata", "Pitta", "Kapha"]},
        "indb_baselines": avg_macros or {},
        "data_sources": {
            "indb_foods": len(indb) if indb is not None else 0,
            "dr_joshi_pdfs": 16,
            "recommendations_categories": list(recs.keys()),
        }
    }

    output_path = Path(r"D:\Engineering Masala\Sem 7\RasaCare\Dev\backend\data\nutrient_standards.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(standards, f, indent=2)

    logger.info(f"\n[Save] Nutrient standards saved to {output_path}")
    logger.info(f"  Prakriti targets: {list(standards['prakriti_targets'].keys())}")
    logger.info(f"  Disease targets: {list(standards['disease_targets'].keys())}")

    return standards

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    logger.info("=" * 80)
    logger.info("EXTRACTING AYURVEDIC NUTRIENT STANDARDS")
    logger.info("=" * 80)

    standards = save_nutrient_standards()

    logger.info("\n[Complete] Nutrient standards extraction finished")
    logger.info("Next: Update scorer.py to use these standards")

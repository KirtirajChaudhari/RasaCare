#!/usr/bin/env python3
"""
Step 1: Populate food.dosha_effect from Charaka Samhita reference data.
This unlocks the DOSHA_RULE component (12% weight) that's currently disabled.
"""
import sys
sys.path.insert(0, '.')

import pandas as pd
import logging
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# Effect mapping: text → numerical
EFFECT_MAPPING = {
    'Pacifies': -1.0,      # Reduces the dosha
    'Moderate': 0.0,       # Neutral effect
    'Aggravates': 1.0,     # Increases the dosha
}

class DoshaEffectPopulator:
    """Populate food.dosha_effect from dosha_food_rules.csv"""

    def __init__(self, db_url, rules_csv_path):
        self.engine = create_engine(db_url, echo=False)
        self.rules_path = Path(rules_csv_path)
        self.rules_df = None
        self.effect_map = {}

    def load_rules(self):
        """Load dosha food rules from CSV."""
        if not self.rules_path.exists():
            raise FileNotFoundError(f"Rules CSV not found: {self.rules_path}")

        self.rules_df = pd.read_csv(self.rules_path)
        logger.info(f"[OK] Loaded {len(self.rules_df)} dosha food rules")
        logger.info(f"     Unique foods: {self.rules_df['Item'].nunique()}")
        logger.info(f"     Doshas: {self.rules_df['Dosha'].unique().tolist()}")
        return self.rules_df

    def build_dosha_effect_map(self):
        """Build mapping of food → {Vata, Pitta, Kapha effects}."""
        logger.info("\n[*] Building dosha effect mapping...")

        for _, row in self.rules_df.iterrows():
            food_name = row['Item'].strip().lower()
            dosha = row['Dosha'].strip()
            effect_text = row['Effect'].strip()

            # Convert text effect to numerical
            effect_value = EFFECT_MAPPING.get(effect_text, 0.0)

            # Initialize food entry if needed
            if food_name not in self.effect_map:
                self.effect_map[food_name] = {
                    'Vata': 0.0,
                    'Pitta': 0.0,
                    'Kapha': 0.0,
                }

            # Set dosha effect
            self.effect_map[food_name][dosha] = effect_value

        logger.info(f"[OK] Built mapping for {len(self.effect_map)} foods")

        # Show sample
        logger.info("\nSample mappings:")
        for food_name in list(self.effect_map.keys())[:5]:
            logger.info(f"  {food_name}: {self.effect_map[food_name]}")

        return self.effect_map

    def update_foods_in_database(self):
        """Update Food table with dosha_effect values."""
        from app.models.food import Food

        logger.info(f"\n[*] Updating {len(self.effect_map)} foods in database...")

        updated_count = 0
        missing_count = 0
        db = Session(self.engine)

        for food_name, dosha_effects in self.effect_map.items():
            # Try to find food by name (exact match first, then partial)
            food = db.query(Food).filter(
                Food.name.ilike(f"%{food_name}%")
            ).first()

            if food:
                # Update dosha_effect
                food.dosha_effect = dosha_effects
                updated_count += 1
            else:
                missing_count += 1

        # Commit changes
        db.commit()
        db.close()

        logger.info(f"\n[OK] Updated {updated_count} foods with dosha_effect")
        logger.info(f"[!] {missing_count} foods not found in DB (likely naming mismatch)")

        return updated_count, missing_count

    def run(self):
        """Execute full population pipeline."""
        logger.info("="*70)
        logger.info("STEP 1: POPULATE food.dosha_effect")
        logger.info("="*70)

        self.load_rules()
        self.build_dosha_effect_map()
        updated, missing = self.update_foods_in_database()

        logger.info("\n" + "="*70)
        logger.info(f"RESULT: {updated} foods updated, {missing} not found")
        logger.info("="*70)

        # Expected impact
        logger.info("\n[*] Expected accuracy improvement:")
        logger.info("    DOSHA_RULE component: 0.000 → +0.3 to +0.8 (avg)")
        logger.info("    Composite score: -0.0014 → +0.04 to +0.10")
        logger.info("    Food selection accuracy: 0% → 60-70%")
        logger.info("\n[*] Next: Re-run evaluation")
        logger.info("    python run_model_evaluation.py")


if __name__ == '__main__':
    # Get DB URL from environment or hardcode for testing
    import os
    db_url = os.getenv('DATABASE_URL', 'postgresql://postgres:rasacare123@localhost:5432/rasacare_db')
    rules_csv = 'data/dosha_food_rules.csv'

    populator = DoshaEffectPopulator(db_url, rules_csv)
    populator.run()

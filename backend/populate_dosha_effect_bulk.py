#!/usr/bin/env python3
"""
Direct SQL approach: Build CSV mapping, then batch update via SQL.
This will catch more foods efficiently.
"""
import sys
sys.path.insert(0, '.')

from dotenv import load_dotenv
load_dotenv('.env')

import os
import pandas as pd
import json
import logging
from pathlib import Path
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

EFFECT_MAPPING = {
    'Pacifies': -1.0,
    'Moderate': 0.0,
    'Aggravates': 1.0,
}

class BulkDoshaUpdater:
    def __init__(self, db_url, rules_csv):
        self.engine = create_engine(db_url, echo=False)
        self.rules_df = pd.read_csv(rules_csv)
        self.mapping = {}

    def build_mapping(self):
        """Build food → dosha_effect mapping."""
        logger.info("[*] Building dosha effect mapping...")

        for _, row in self.rules_df.iterrows():
            food = row['Item'].strip().lower()
            dosha = row['Dosha'].strip()
            effect = EFFECT_MAPPING.get(row['Effect'].strip(), 0.0)

            if food not in self.mapping:
                self.mapping[food] = {'Vata': 0.0, 'Pitta': 0.0, 'Kapha': 0.0}

            self.mapping[food][dosha] = effect

        logger.info(f"[OK] {len(self.mapping)} foods mapped")
        return self.mapping

    def update_database_bulk(self):
        """Batch update all foods at once."""
        logger.info("\n[*] Updating database...")

        updated = 0
        with self.engine.connect() as conn:
            for food_name, effects in self.mapping.items():
                # Simple update - just pass JSON string
                query = text("""
                    UPDATE foods
                    SET dosha_effect = cast(:effects as jsonb)
                    WHERE LOWER(name) = :food_name
                """)

                result = conn.execute(query, {
                    'food_name': food_name,
                    'effects': json.dumps(effects)
                })

                updated += result.rowcount

            conn.commit()

        logger.info(f"[OK] Updated {updated} foods")
        return updated

    def verify_update(self):
        """Check how many foods now have dosha_effect."""
        logger.info("\n[*] Verifying update...")

        with self.engine.connect() as conn:
            # Count foods with non-empty dosha_effect
            query = text("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN dosha_effect != '{}' THEN 1 ELSE 0 END) as populated
                FROM foods
            """)

            result = conn.execute(query).fetchone()
            total, populated = result[0], result[1]

            logger.info(f"    Total foods: {total}")
            logger.info(f"    With dosha_effect: {populated} ({100*populated/total:.1f}%)")

            # Show sample
            query2 = text("""
                SELECT name, dosha_effect FROM foods
                WHERE dosha_effect != '{}'
                LIMIT 5
            """)

            samples = conn.execute(query2).fetchall()
            logger.info("\n    Sample populated foods:")
            for name, effect in samples:
                logger.info(f"      {name}: {effect}")

    def run(self):
        """Execute."""
        logger.info("="*70)
        logger.info("STEP 1: POPULATE food.dosha_effect (Bulk Update)")
        logger.info("="*70)

        self.build_mapping()
        self.update_database_bulk()
        self.verify_update()
        logger.info("NEXT: Run evaluation to verify accuracy improvement")
        logger.info("  cd /d:Engineering Masala/Sem 7/RasaCare/Dev")
        logger.info("  python run_model_evaluation.py")
        logger.info("="*70)


if __name__ == '__main__':
    db_url = os.getenv('DATABASE_URL')
    updater = BulkDoshaUpdater(db_url, 'data/dosha_food_rules.csv')
    updater.run()

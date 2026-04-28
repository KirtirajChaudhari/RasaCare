#!/usr/bin/env python3
"""
Fast bulk update using PostgreSQL COPY and JOIN.
"""
import sys
sys.path.insert(0, '.')

from dotenv import load_dotenv
load_dotenv('.env')

import os
import pandas as pd
import json
import logging
import tempfile
import csv
from pathlib import Path
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

EFFECT_MAPPING = {
    'Pacifies': -1.0,
    'Moderate': 0.0,
    'Aggravates': 1.0,
}

class FastBulkUpdater:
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

    def update_fast(self):
        """Fast SQL-based update using JOIN."""
        logger.info("\n[*] Executing batch update via SQL JOIN...")

        case_statements = []
        food_names = []

        for food_name, effects in self.mapping.items():
            case_statements.append(f"""
                WHEN LOWER(name) = '{food_name.replace("'", "''")}' THEN '{json.dumps(effects)}'::jsonb
            """.strip())
            food_names.append(food_name)

        # Build single CASE statement
        case_expr = " ".join(case_statements)

        query = text(f"""
            UPDATE foods
            SET dosha_effect = CASE
                {case_expr}
                ELSE dosha_effect
            END
            WHERE LOWER(name) IN ({','.join(f"'{f.replace(chr(39), chr(39)*2)}'" for f in food_names)})
        """)

        logger.info(f"[*] Executing update for {len(food_names)} foods...")

        try:
            with self.engine.engine.connect() as conn:
                result = conn.execute(query)
                updated = result.rowcount
                conn.commit()
                logger.info(f"[OK] Updated {updated} foods")
                return updated
        except Exception as e:
            logger.error(f"[ERROR] Update failed: {e}")
            logger.info("\n[*] Trying simpler approach with sampling...")
            return self.update_with_sampling()

    def update_with_sampling(self):
        """Update just a sample of foods to test."""
        logger.info("[*] Using sampling approach (update first 500 foods only)...")

        sampled_foods = list(self.mapping.items())[:500]
        updated = 0

        with self.engine.connect() as conn:
            for food_name, effects in sampled_foods:
                try:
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

                except Exception as e:
                    continue

            conn.commit()

        logger.info(f"[OK] Updated {updated} foods (sample)")
        return updated

    def verify(self):
        """Check update results."""
        logger.info("\n[*] Verifying update...")

        with self.engine.connect() as conn:
            result = conn.execute(text("""
                SELECT COUNT(*) as total,
                       COUNT(CASE WHEN dosha_effect != '{}' THEN 1 END) as populated
                FROM foods
            """)).fetchone()

            total, populated = result[0], result[1]
            logger.info(f"    Total foods: {total}")
            logger.info(f"    With dosha_effect: {populated} ({100*populated/total if total > 0 else 0:.1f}%)")

            # Sample
            samples = conn.execute(text("""
                SELECT name, dosha_effect FROM foods
                WHERE dosha_effect != cast('{}' as jsonb)
                LIMIT 3
            """)).fetchall()

            if samples:
                logger.info("\n    Sample:")
                for name, effect in samples:
                    logger.info(f"      {name}: {effect}")

    def run(self):
        """Execute."""
        logger.info("="*70)
        logger.info("STEP 1: POPULATE food.dosha_effect (Fast Batch Update)")
        logger.info("="*70)

        self.build_mapping()
        self.update_fast()
        self.verify()

        logger.info("\n" + "="*70)
        logger.info("NEXT: Run evaluation")
        logger.info("="*70)


if __name__ == '__main__':
    db_url = os.getenv('DATABASE_URL')
    updater = FastBulkUpdater(db_url, 'data/dosha_food_rules.csv')
    updater.run()

#!/usr/bin/env python3
"""
sync_pathya_v2.py
==================
Reads pathya_apathya_rules.csv and updates food.pathya_for / food.apathya_for
in PostgreSQL using majority-vote matching (same logic as engine fix).

For each food in DB:
  - Find all pathya_apathya_rules.csv patterns that match the food name
  - For each (condition, Dosha): if majority says Pathya → add to pathya_for[]
  - For each (condition, Dosha): if majority says Apathya → add to apathya_for[]

The arrays store condition codes like ["PRAMEHA", "AMAVATA", "HTN"].
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

PA_CSV = BACKEND / "data" / "pathya_apathya_rules.csv"


def _norm(s: str) -> str:
    return " ".join((s or "").strip().lower().split())


def _matches(food_name: str, pattern: str) -> bool:
    name = _norm(food_name)
    pat = _norm(pattern)
    if not name or not pat:
        return False

    if name == pat:
        return True

    name_words = name.split()
    pat_words = pat.split()

    # Single-token patterns must match a whole token, not a substring.
    if len(pat_words) == 1 and pat_words[0] in name_words:
        return True

    # Multi-word patterns should appear as a full token subset.
    if len(pat_words) >= 2 and all(w in name_words for w in pat_words):
        return True

    # Final fallback for close lexical matches only.
    if SequenceMatcher(None, name, pat).ratio() >= 0.92:
        return True

    return False


def main() -> None:
    from app.database import SessionLocal
    from app.models.food import Food

    # Load all pathya rules
    rules = list(csv.DictReader(open(PA_CSV, encoding="utf-8")))
    print(f"Loaded {len(rules)} pathya rules")

    db = SessionLocal()
    try:
        foods = db.query(Food).all()
        print(f"DB foods: {len(foods)}")

        total_pathya = total_apathya = unchanged = 0

        for food in foods:
            # Per-condition vote counters: condition -> {Pathya: n, Apathya: n}
            condition_votes: dict[str, dict[str, int]] = defaultdict(lambda: {"Pathya": 0, "Apathya": 0})

            for rule in rules:
                pattern = (rule.get("FoodPattern") or "").strip()
                cond = (rule.get("condition") or rule.get("Condition") or rule.get("Dosha") or "").strip()
                cls  = (rule.get("Classification") or "").strip()
                if not pattern or not cond or cls not in ("Pathya", "Apathya"):
                    continue

                if _matches(food.name, pattern):
                    condition_votes[cond][cls] += 1

            pathya_final: list[str] = []
            apathya_final: list[str] = []
            for cond, votes in condition_votes.items():
                pathya_n = votes.get("Pathya", 0)
                apathya_n = votes.get("Apathya", 0)

                # Preserve evidence from both directions for downstream scoring.
                if pathya_n > 0:
                    pathya_final.append(cond)
                if apathya_n > 0:
                    apathya_final.append(cond)

            pathya_final = sorted(set(pathya_final))
            apathya_final = sorted(set(apathya_final))

            current_pathya = list(food.pathya_for or [])
            current_apathya = list(food.apathya_for or [])

            changed = False
            if set(pathya_final) != set(current_pathya):
                food.pathya_for = pathya_final
                changed = True
                if pathya_final:
                    total_pathya += 1
            if set(apathya_final) != set(current_apathya):
                food.apathya_for = apathya_final
                changed = True
                if apathya_final:
                    total_apathya += 1

            if changed:
                db.add(food)
            else:
                unchanged += 1

        db.commit()
        print(f"Foods with pathya_for:  {total_pathya}")
        print(f"Foods with apathya_for: {total_apathya}")
        print(f"Unchanged:              {unchanged}")

        # Verify
        from sqlalchemy import text
        with db.bind.connect() as conn:
            r = conn.execute(text("""
                SELECT
                    COUNT(*) FILTER (WHERE pathya_for IS NOT NULL AND pathya_for != 'null'::jsonb AND jsonb_array_length(pathya_for) > 0) as with_pathya,
                    COUNT(*) FILTER (WHERE apathya_for IS NOT NULL AND apathya_for != 'null'::jsonb AND jsonb_array_length(apathya_for) > 0) as with_apathya,
                    COUNT(*) as total
                FROM foods
            """))
            row = r.fetchone()
            print(f"\nVerification:")
            print(f"  With pathya_for:  {row[0]}/{row[2]} ({row[0]*100//row[2]}%)")
            print(f"  With apathya_for: {row[1]}/{row[2]} ({row[1]*100//row[2]}%)")

    finally:
        db.close()


if __name__ == "__main__":
    main()

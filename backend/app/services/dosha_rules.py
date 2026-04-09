from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DoshaFoodRule:
    dosha: str
    category: str
    item: str
    effect: str


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "dosha_food_rules.csv"


def _normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


@lru_cache(maxsize=1)
def load_dosha_food_rules() -> list[DoshaFoodRule]:
    if not DATA_PATH.exists():
        return []

    rules: list[DoshaFoodRule] = []
    with DATA_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dosha = (row.get("Dosha") or "").strip().title()
            category = (row.get("Category") or "").strip()
            item = _normalize(row.get("Item") or "")
            effect = (row.get("Effect") or "").strip().title()
            if not dosha or not item or effect not in {"Pacifies", "Aggravates", "Neutral", "Moderate"}:
                continue
            rules.append(DoshaFoodRule(dosha=dosha, category=category, item=item, effect=effect))
    return rules


class DoshaRulesEngine:
    """
    Checks dosha effects from two sources (in priority order):
    1. food.dosha_effect from database (if populated)
    2. dosha_food_rules.csv (fallback for coverage)
    """

    def __init__(self, db_session=None) -> None:
        self.rules = load_dosha_food_rules()
        self.db_session = db_session

    def effect_for_food(self, food_name: str, doshas: list[str]) -> str | None:
        """Get dosha effect, checking database first, then CSV rules."""
        name = _normalize(food_name)
        if not name:
            return None

        # Priority 1: Check database food.dosha_effect if DB session available
        if self.db_session:
            try:
                from app.models.food import Food
                food = self.db_session.query(Food).filter(
                    Food.name.ilike(food_name)
                ).first()

                if food and isinstance(food.dosha_effect, dict) and len(food.dosha_effect) > 0:  # Check explicitly for None + non-empty
                    # food.dosha_effect is like {"Vata": -1.0, "Pitta": 0, "Kapha": 1.0}
                    # or {"Vata": "decrease", "Pitta": "neutral", "Kapha": "increase"}
                    for dosha in doshas:
                        effect_val = food.dosha_effect.get(dosha, None)
                        if effect_val is None:
                            continue

                        # Handle both numeric and string values
                        if isinstance(effect_val, str):
                            lower_val = effect_val.lower().strip()
                            if lower_val in ('pacifies', 'decrease', 'reduces', 'mitigates'):
                                return "Pacifies"
                            elif lower_val in ('increase', 'aggravates', 'aggravate'):
                                return "Aggravates"
                            elif lower_val in ('moderate',):
                                return "Moderate"
                            elif lower_val in ('neutral', 'none', ''):
                                return "Neutral"
                        else:
                            # Numeric value
                            if effect_val < -0.5:
                                return "Pacifies"
                            elif effect_val > 0.5:
                                return "Aggravates"
                            elif abs(effect_val) > 0.1:
                                return "Moderate"
                            else:
                                return "Neutral"
            except Exception as e:
                logger.debug(f"DB lookup failed for {food_name}: {e}")

        # Priority 2: Fall back to CSV rules (majority-vote to avoid Aggravates bias)
        # Match strategy: exact match first, then prefix/suffix match, then substring
        # Prefer tighter matches to avoid false positives from substring matching
        # (e.g. "Rice" would otherwise match "Old Rice", "Brown Rice", "Fried Rice" etc.)
        exact_candidates = [r for r in self.rules if r.dosha in doshas and r.item == name]
        if exact_candidates:
            candidates = exact_candidates
        else:
            # Substring match: only include if the food name IS the full item or contains it as
            # a whole word (avoids "rice" matching "licorice" or "african jollof rice")
            word_candidates = []
            for r in self.rules:
                if r.dosha not in doshas:
                    continue
                # item is a single word that appears in the food name (e.g. "rice" in "basmati rice")
                item_words = r.item.split()
                name_words = name.split()
                if len(item_words) <= 2 and all(w in name_words for w in item_words):
                    word_candidates.append(r)
                elif r.item in name or name in r.item:
                    word_candidates.append(r)
            candidates = word_candidates

        if not candidates:
            return None

        # Majority-vote: count Pacifies vs Aggravates among candidates
        from collections import Counter
        effect_counts = Counter(c.effect for c in candidates)
        pacifies_n  = effect_counts.get("Pacifies", 0)
        aggravates_n = effect_counts.get("Aggravates", 0)
        neutral_n   = effect_counts.get("Neutral", 0)
        moderate_n  = effect_counts.get("Moderate", 0)

        if pacifies_n > aggravates_n:
            return "Pacifies"
        elif aggravates_n > pacifies_n:
            return "Aggravates"
        elif moderate_n > 0:
            return "Moderate"
        elif neutral_n > 0:
            return "Neutral"
        return None

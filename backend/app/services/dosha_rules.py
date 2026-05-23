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

# Module-level dict: normalized_food_name → dosha_effect dict (e.g. {"Vata": -1.0, ...})
# Populated from the in-memory food cache at startup — eliminates per-food DB queries.
_food_dosha_cache: dict[str, dict] = {}


def warm_dosha_cache(foods: list) -> None:
    """Build the dosha-effect lookup from the in-memory food list. Call after warm_food_cache()."""
    global _food_dosha_cache
    _food_dosha_cache = {
        _normalize(f.name): f.dosha_effect
        for f in foods
        if f.name and isinstance(getattr(f, "dosha_effect", None), dict) and f.dosha_effect
    }
    logger.info("[DoshaRules] Warmed dosha cache with %d entries", len(_food_dosha_cache))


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

    @staticmethod
    def _decode_dosha_effect(dosha_effect: dict, doshas: list[str]) -> str | None:
        """Translate a dosha_effect dict into a canonical effect string for the given doshas."""
        for dosha in doshas:
            effect_val = dosha_effect.get(dosha)
            if effect_val is None:
                continue
            if isinstance(effect_val, str):
                lower_val = effect_val.lower().strip()
                if lower_val in ("pacifies", "decrease", "reduces", "mitigates"):
                    return "Pacifies"
                if lower_val in ("increase", "aggravates", "aggravate"):
                    return "Aggravates"
                if lower_val in ("moderate",):
                    return "Moderate"
                if lower_val in ("neutral", "none", ""):
                    return "Neutral"
            else:
                if effect_val < -0.5:
                    return "Pacifies"
                if effect_val > 0.5:
                    return "Aggravates"
                if abs(effect_val) > 0.1:
                    return "Moderate"
                return "Neutral"
        return None

    def effect_for_food(self, food_name: str, doshas: list[str]) -> str | None:
        """Get dosha effect, checking in-memory cache → DB → CSV rules."""
        name = _normalize(food_name)
        if not name:
            return None

        # Priority 1a: in-memory food-dosha cache (warmed at startup — zero DB I/O)
        cached_de = _food_dosha_cache.get(name)
        if cached_de and isinstance(cached_de, dict):
            result = self._decode_dosha_effect(cached_de, doshas)
            if result is not None:
                return result

        # Priority 1b: database fallback (only if cache miss and session available)
        if self.db_session and not _food_dosha_cache:
            try:
                from app.models.food import Food
                food = self.db_session.query(Food).filter(
                    Food.name.ilike(food_name)
                ).first()
                if food and isinstance(food.dosha_effect, dict) and food.dosha_effect:
                    result = self._decode_dosha_effect(food.dosha_effect, doshas)
                    if result is not None:
                        return result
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

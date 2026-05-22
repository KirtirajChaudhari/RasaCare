"""
pathya_apathya.py
=================
Pathya-Apathya Rules Engine for Ayurvedic Diet Recommendations.

Pathya (पथ्य) = Wholesome foods that support healing and balance
Apathya (अपथ्य) = Unwholesome foods that disturb balance

Based on classical Ayurvedic texts and BHU research paper on
"Critical Review on Ayurvedic Principles of Diet & Nutrition".
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class PathyaApathyaRule:
    dosha: str              # Vata, Pitta, Kapha
    food_pattern: str       # Food name or keyword (lowercased)
    classification: str     # Pathya or Apathya
    reason: str             # Clinical reason


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "pathya_apathya_rules.csv"

# Scoring weights
PATHYA_BONUS = 0.25         # Bonus for wholesome foods
APATHYA_PENALTY = -0.40     # Penalty for unwholesome foods (stronger than bonus)


def _normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


@lru_cache(maxsize=1)
def load_pathya_apathya_rules() -> list[PathyaApathyaRule]:
    """Load Pathya-Apathya rules from CSV (Joshi format: condition_code/rule_type/food_item_en)."""
    if not DATA_PATH.exists():
        return []

    # Map prakriti condition codes to dosha names; GENERAL applies to all three.
    DOSHA_CODES: dict[str, list[str]] = {
        "VATA":    ["Vata"],
        "PITTA":   ["Pitta"],
        "KAPHA":   ["Kapha"],
        "GENERAL": ["Vata", "Pitta", "Kapha"],
    }

    rules: list[PathyaApathyaRule] = []
    with DATA_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            code  = (row.get("condition_code") or "").strip().upper()
            rtype = (row.get("rule_type") or "").strip().lower()
            food  = _normalize(row.get("food_item_en") or "")
            reason = (row.get("clinical_notes") or row.get("preparation_notes") or "").strip()

            if code not in DOSHA_CODES or not food:
                continue
            classification = "Pathya" if rtype == "pathya" else ("Apathya" if rtype == "apathya" else "")
            if not classification:
                continue

            for dosha in DOSHA_CODES[code]:
                rules.append(PathyaApathyaRule(
                    dosha=dosha,
                    food_pattern=food,
                    classification=classification,
                    reason=reason,
                ))
    return rules


class PathyaApathyaEngine:
    """
    Engine to evaluate foods based on Pathya-Apathya rules.
    
    Provides:
    - Score adjustment based on wholesome/unwholesome classification
    - Clinical reasoning for recommendations
    - Contraindication detection
    """
    
    def __init__(self) -> None:
        self.rules = load_pathya_apathya_rules()
        self._build_index()
    
    def _build_index(self) -> None:
        """Build lookup indices for fast querying."""
        self._by_dosha: dict[str, list[PathyaApathyaRule]] = {}
        for rule in self.rules:
            self._by_dosha.setdefault(rule.dosha, []).append(rule)
    
    @staticmethod
    def _base(s: str) -> str:
        """Extract base food name: strip parentheticals, de-pluralize."""
        import re as _re
        s = _re.sub(r'\s*\([^)]*\)', '', s)   # remove (...) blocks
        s = _re.sub(r'\s*-.*$', '', s)         # strip trailing dash suffix
        s = _re.sub(r'[,./].*$', '', s)        # strip after comma/dot/slash
        return s.rstrip('s').strip()

    def _matches(self, food_name: str, pattern: str) -> bool:
        """Check if food name matches the pattern using substring + normalized base matching."""
        name = _normalize(food_name)
        # Exact match
        if name == pattern:
            return True
        # Pattern is a substring of food name (e.g. "amla" in "amla (indian gooseberry)")
        if pattern in name:
            return True
        # Food name is a substring of pattern (e.g. "jowar" in "jowar roti (bhakri)")
        if name in pattern:
            return True
        # Word-level: food name as single word in pattern
        words = name.split()
        if pattern in words:
            return True
        # Normalized base match: strip parentheticals from both sides
        name_base = self._base(name)
        pat_base = self._base(pattern)
        if name_base and pat_base and (name_base in pat_base or pat_base in name_base):
            return True
        return False
    
    def classify_food(
        self,
        food_name: str,
        doshas: list[str],
    ) -> Tuple[Optional[str], Optional[str], List[str]]:
        """
        Classify a food for given doshas.
        
        Returns:
            Tuple of (classification, reason, matching_doshas)
            - classification: "Pathya", "Apathya", or None
            - reason: Clinical explanation
            - matching_doshas: Which doshas this classification applies to
        """
        name = _normalize(food_name)
        if not name or not doshas:
            return None, None, []
        
        # Collect matches per dosha
        pathya_matches: list[Tuple[str, str]] = []  # (dosha, reason)
        apathya_matches: list[Tuple[str, str]] = []
        
        for dosha in doshas:
            dosha_title = dosha.strip().title()
            for rule in self._by_dosha.get(dosha_title, []):
                if self._matches(food_name, rule.food_pattern):
                    if rule.classification == "Pathya":
                        pathya_matches.append((dosha_title, rule.reason))
                    else:
                        apathya_matches.append((dosha_title, rule.reason))
        
        # Majority-vote conflict resolution:
        # Many foods appear as both Pathya (for some conditions) and Apathya (for others).
        # Blindly applying Apathya-wins causes nearly all foods to score negatively.
        # Instead we count matches: whichever classification has MORE matches wins.
        # If equal, Apathya wins only when there are more than zero Apathya matches
        # (i.e., a genuine tie-break, not a case where one side clearly dominates).
        if not pathya_matches and not apathya_matches:
            return None, None, []

        pathya_count = len(pathya_matches)
        apathya_count = len(apathya_matches)

        if pathya_count > apathya_count:
            doshas_affected = list({d for d, _ in pathya_matches})
            reasons = list({r for _, r in pathya_matches})
            return "Pathya", "; ".join(sorted(set(reasons))[:2]), doshas_affected
        elif apathya_count > pathya_count:
            doshas_affected = list({d for d, _ in apathya_matches})
            reasons = list({r for _, r in apathya_matches})
            return "Apathya", "; ".join(sorted(set(reasons))[:2]), doshas_affected
        else:
            # True tie — return None (neutral) rather than forcing a classification.
            # This prevents spurious Apathya penalties on well-balanced foods.
            return None, None, []
    
    def score_adjustment(self, food_name: str, doshas: list[str]) -> float:
        """
        Get score adjustment for a food based on Pathya-Apathya classification.
        
        Returns:
            float: Positive bonus for Pathya, negative penalty for Apathya, 0 for neutral
        """
        classification, _, _ = self.classify_food(food_name, doshas)
        if classification == "Pathya":
            return PATHYA_BONUS
        elif classification == "Apathya":
            return APATHYA_PENALTY
        return 0.0
    
    def is_apathya(self, food_name: str, doshas: list[str]) -> bool:
        """Check if food is Apathya (unwholesome) for given doshas."""
        classification, _, _ = self.classify_food(food_name, doshas)
        return classification == "Apathya"
    
    def get_pathya_foods(self, doshas: list[str]) -> list[str]:
        """Get list of Pathya food patterns for given doshas."""
        patterns: set[str] = set()
        for dosha in doshas:
            dosha_title = dosha.strip().title()
            for rule in self._by_dosha.get(dosha_title, []):
                if rule.classification == "Pathya":
                    patterns.add(rule.food_pattern)
        return sorted(patterns)
    
    def get_apathya_foods(self, doshas: list[str]) -> list[str]:
        """Get list of Apathya food patterns for given doshas."""
        patterns: set[str] = set()
        for dosha in doshas:
            dosha_title = dosha.strip().title()
            for rule in self._by_dosha.get(dosha_title, []):
                if rule.classification == "Apathya":
                    patterns.add(rule.food_pattern)
        return sorted(patterns)
    
    def get_food_explanation(self, food_name: str, doshas: list[str]) -> Optional[dict]:
        """
        Get detailed Pathya-Apathya explanation for a food.
        
        Returns dict with classification, reason, affected_doshas, score_adjustment
        """
        classification, reason, affected_doshas = self.classify_food(food_name, doshas)
        if not classification:
            return None
        
        return {
            "food": food_name,
            "classification": classification,
            "reason": reason,
            "affected_doshas": affected_doshas,
            "score_adjustment": self.score_adjustment(food_name, doshas),
        }

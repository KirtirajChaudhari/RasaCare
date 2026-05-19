"""
pathya_loader.py
================
Loads and indexes the 912-rule Joshi Pathya/Apathya CSV into memory at startup.
Provides O(1) lookup: condition_code → {pathya: [food dicts], apathya: [food dicts]}

Source: Dr. Kedar Joshi (BAMS MD), Shree Arogyam Ayurved Healthcare, Nashik.
CSV format: condition_code | rule_type | food_item_en | food_item_mr | food_category |
            preparation_notes | quantity_notes | clinical_notes | evidence_level
"""

from __future__ import annotations

import csv
import logging
import os
from functools import lru_cache
from typing import Dict, List

logger = logging.getLogger(__name__)

DATA_PATH = os.path.join(os.path.dirname(__file__), "../../data/pathya_apathya_rules.csv")


@lru_cache(maxsize=1)
def load_rules() -> Dict[str, Dict[str, List[dict]]]:
    """
    Returns:
        {
          "PRAMEHA": {
            "pathya":  [{"food_item_en": ..., "food_item_mr": ..., "food_category": ...,
                         "preparation_notes": ..., "quantity_notes": ...,
                         "clinical_notes": ..., "ayurvedic_name": ..., "evidence_level": ...}, ...],
            "apathya": [...]
          },
          ...
        }
    """
    rules: Dict[str, Dict[str, List[dict]]] = {}
    try:
        with open(DATA_PATH, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = row["condition_code"].strip()
                rtype = row["rule_type"].strip().lower()
                if code not in rules:
                    rules[code] = {"pathya": [], "apathya": []}
                if rtype in ("pathya", "apathya"):
                    rules[code][rtype].append({
                        "food_item_en":      row.get("food_item_en", "").strip(),
                        "food_item_mr":      row.get("food_item_mr", "").strip(),
                        "food_category":     row.get("food_category", "").strip(),
                        "preparation_notes": row.get("preparation_notes", "").strip(),
                        "quantity_notes":    row.get("quantity_notes", "").strip(),
                        "clinical_notes":    row.get("clinical_notes", "").strip(),
                        "ayurvedic_name":    row.get("ayurvedic_name", "").strip(),
                        "evidence_level":    row.get("evidence_level", "").strip(),
                    })
        total = sum(len(v["pathya"]) + len(v["apathya"]) for v in rules.values())
        logger.info("[PathyaLoader] Loaded %d rules across %d conditions", total, len(rules))
    except FileNotFoundError:
        logger.error("[PathyaLoader] CSV not found at %s", DATA_PATH)
    except Exception as exc:
        logger.error("[PathyaLoader] Failed to load rules: %s", exc)
    return rules


def get_apathya_names(condition_code: str) -> List[str]:
    """Return list of apathya food names (English, lowercase) for a condition."""
    rules = load_rules()
    return [
        r["food_item_en"].lower()
        for r in rules.get(condition_code, {}).get("apathya", [])
        if r["food_item_en"]
    ]


def get_pathya_names(condition_code: str) -> List[str]:
    """Return list of pathya food names (English, lowercase) for a condition."""
    rules = load_rules()
    return [
        r["food_item_en"].lower()
        for r in rules.get(condition_code, {}).get("pathya", [])
        if r["food_item_en"]
    ]


def get_rules_for_conditions(condition_codes: List[str]) -> Dict[str, Dict[str, List[dict]]]:
    """Return merged rules for a list of conditions."""
    all_rules = load_rules()
    return {code: all_rules[code] for code in condition_codes if code in all_rules}

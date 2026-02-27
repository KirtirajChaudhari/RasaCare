#!/usr/bin/env python3
"""
Build a curated food_name_map.csv to map unmached foods to IFCT2017/USDA synonyms.

Steps:
1. Extract unmatched foods from the database (237 foods with no nutrition match)
2. Load IFCT2017 and USDA food names
3. Use fuzzy string matching to find good candidates
4. Save curated map with confidence scores for manual review
"""

import sys
import os
import csv
import asyncio
from pathlib import Path
from fuzzywuzzy import fuzz
from fuzzywuzzy import process

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import SessionLocal
from app.models.food import Food


def _normalize_name(name: str) -> str:
    """Normalize food name for comparison."""
    if not name:
        return ""
    name = str(name).lower()
    # Remove parenthetical content
    name = name.split("(")[0]
    # Remove special characters but keep spaces
    name = "".join(c if c.isalnum() or c == " " else "" for c in name)
    # Collapse multiple spaces
    name = " ".join(name.split())
    return name.strip()


def load_unmatched_foods():
    """Extract foods with missing calories (unmatched in enrichment)."""
    session = SessionLocal()
    try:
        # Foods with no calories are typically unmatched
        unmatched = session.query(Food.name).filter(Food.calories == None).all()
        foods = [food[0] for food in unmatched]
        print(f"[INFO] Found {len(foods)} unmatched foods (no calories)")
        return sorted(foods)
    finally:
        session.close()


def load_ifct_food_names(ifct_csv_path: str):
    """Load IFCT2017 food names."""
    ifct_names = []
    try:
        with open(ifct_csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)  # comma-delimited
            for row in reader:
                name = row.get('name', '').strip()
                if name:
                    ifct_names.append(name)
        print(f"[INFO] Loaded {len(ifct_names)} IFCT2017 food names")
        return ifct_names
    except Exception as e:
        print(f"[ERROR] Failed to load IFCT2017: {e}")
        return []


def load_usda_food_names(usda_csv_path: str):
    """Load USDA.csv food names."""
    usda_names = []
    try:
        with open(usda_csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row and 'Description' in row:
                    name = row.get('Description', '').strip()
                    if name:
                        usda_names.append(name)
        print(f"[INFO] Loaded {len(usda_names)} USDA food names")
        return usda_names
    except Exception as e:
        print(f"[ERROR] Failed to load USDA: {e}")
        return []


def _usda_primary_name(desc: str) -> str:
    """Extract the primary food name from a USDA description.
    
    USDA uses comma-separated segments where the first is usually the food.
    Example: 'ARTICHOKES,(GLOBE OR FRENCH),RAW' → 'artichokes'
    """
    # Take first comma-separated segment, strip qualifiers
    primary = desc.split(",")[0].strip()
    return _normalize_name(primary)


def _is_valid_match(db_norm: str, matched_norm: str) -> bool:
    """Post-filter: reject matches where the primary words don't overlap.
    
    E.g. reject 'pasta' matching 'phalsa', 'kidney beans' matching 'beef kidneys'.
    """
    db_words = set(db_norm.split())
    match_words = set(matched_norm.split())
    # At least one significant word (len >= 3) must appear in both
    overlap = db_words & match_words
    significant = [w for w in overlap if len(w) >= 3]
    if significant:
        return True
    # Fallback: check if any db word is a substring of a match word or vice-versa (for plurals etc.)
    for dw in db_words:
        if len(dw) < 3:
            continue
        for mw in match_words:
            if len(mw) < 3:
                continue
            if dw in mw or mw in dw:
                return True
    return False


# Known-bad IFCT synonyms to skip (leaf/seed variants that don't match the db food)
_IFCT_REJECT_PAIRS = {
    ("pumpkin", "pumpkin leaves"),
    ("radish", "radish leaves"),
    ("mustard", "mustard leaves"),
    ("tamarind", "tamarind leaves"),
    ("eggs", "eggs cat fish"),
    ("cranberry", "strawberry"),
    ("hazelnut", "walnut"),
    ("pasta", "phalsa"),
    ("kidney beans", "beef kidneys"),
    ("soybeans", "soyabean oil"),
    ("black salt", "black snapper"),
}


def find_best_matches(unmatched_foods: list, ifct_names: list, usda_names: list, threshold: int = 75):
    """Find best fuzzy matches for unmatched foods."""
    results = []
    
    print(f"\n[INFO] Fuzzy matching {len(unmatched_foods)} unmatched foods...")
    
    # Build norm→original dicts (preserves first occurrence)
    ifct_map: dict[str, str] = {}
    for orig in (ifct_names or []):
        n = _normalize_name(orig)
        if n and n not in ifct_map:
            ifct_map[n] = orig
    usda_map: dict[str, str] = {}
    for orig in (usda_names or []):
        # Use primary food name (first comma segment) for better matching
        n = _usda_primary_name(orig)
        if n and n not in usda_map:
            usda_map[n] = orig
    
    norm_ifct_list = list(ifct_map.keys())
    norm_usda_list = list(usda_map.keys())
    
    for idx, db_food in enumerate(unmatched_foods):
        if idx % 50 == 0:
            print(f"[PROGRESS] {idx}/{len(unmatched_foods)}")
        
        norm_db = _normalize_name(db_food)
        
        # Find top IFCT match — use token_sort_ratio (order-independent but stricter than set)
        ifct_name = None
        ifct_score = 0
        if norm_ifct_list:
            ifct_match = process.extractOne(norm_db, norm_ifct_list, scorer=fuzz.token_sort_ratio)
            if ifct_match:
                ifct_score = ifct_match[1]
                candidate = _normalize_name(ifct_match[0])
                pair = (norm_db, candidate)
                if ifct_score >= threshold and pair not in _IFCT_REJECT_PAIRS and _is_valid_match(norm_db, candidate):
                    ifct_name = ifct_map[ifct_match[0]]
                else:
                    ifct_score = 0
        
        # Find top USDA match — match against primary food name only
        usda_name = None
        usda_score = 0
        if norm_usda_list:
            usda_match = process.extractOne(norm_db, norm_usda_list, scorer=fuzz.token_sort_ratio)
            if usda_match:
                usda_score = usda_match[1]
                candidate = _normalize_name(usda_match[0])
                if usda_score >= threshold and _is_valid_match(norm_db, candidate):
                    usda_name = usda_map[usda_match[0]]
                else:
                    usda_score = 0
        
        # Only record if at least one match >= threshold
        if ifct_name or usda_name:
            best_score = max(ifct_score, usda_score)
            results.append({
                'db_food_name': db_food,
                'ifct_synonym': ifct_name or '',
                'usda_synonym': usda_name or '',
                'confidence': best_score / 100.0,
                'ifct_score': ifct_score / 100.0,
                'usda_score': usda_score / 100.0,
                'notes': ''
            })
    
    # Sort by confidence descending
    results.sort(key=lambda x: x['confidence'], reverse=True)
    
    print(f"[INFO] Found {len(results)} matches with confidence >= {threshold}")
    return results


def save_curated_map(results: list, output_path: str):
    """Save curated map to CSV."""
    if not results:
        print("[WARNING] No results to save")
        return
    
    # Filter for high-confidence (>= 0.85) and medium-confidence (>= 0.70) separately
    high_conf = [r for r in results if r['confidence'] >= 0.85]
    medium_conf = [r for r in results if 0.70 <= r['confidence'] < 0.85]
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['db_food_name', 'ifct_synonym', 'usda_synonym', 'confidence', 'notes']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        # Write high confidence (auto-accept)
        for row in high_conf:
            writer.writerow({
                'db_food_name': row['db_food_name'],
                'ifct_synonym': row['ifct_synonym'],
                'usda_synonym': row['usda_synonym'],
                'confidence': f"{row['confidence']:.3f}",
                'notes': '[AUTO-ACCEPT]'
            })
        
        # Write medium confidence (manual review)
        for row in medium_conf:
            writer.writerow({
                'db_food_name': row['db_food_name'],
                'ifct_synonym': row['ifct_synonym'],
                'usda_synonym': row['usda_synonym'],
                'confidence': f"{row['confidence']:.3f}",
                'notes': '[REVIEW]'
            })
    
    print(f"\n[SUCCESS] Saved curated map to {output_path}")
    print(f"  - High confidence (≥0.85): {len(high_conf)} foods [AUTO-ACCEPT]")
    print(f"  - Medium confidence (0.70-0.85): {len(medium_conf)} foods [REVIEW]")
    print(f"  - Total: {len(high_conf) + len(medium_conf)} foods")


def main():
    # Paths  (same base as enrich_food_nutrition.py)
    base = Path(__file__).resolve().parent.parent.parent / "Dataset"
    
    ifct_csv = base / "smtg from kaggle" / "archive (1)" / "ifct2017_compositions.csv"
    usda_csv = base / "USDA.csv"
    output_csv = Path(__file__).resolve().parent.parent / "food_name_map.csv"
    
    print("[STEP 1] Extract unmatched foods from database...")
    unmatched_foods = load_unmatched_foods()
    
    if not unmatched_foods:
        print("[WARNING] No unmatched foods found!")
        return
    
    print(f"\n[STEP 2] Load IFCT2017 and USDA food names...")
    ifct_names = load_ifct_food_names(str(ifct_csv))
    usda_names = load_usda_food_names(str(usda_csv))
    
    if not ifct_names and not usda_names:
        print("[ERROR] Failed to load any food names")
        return
    
    print(f"\n[STEP 3] Fuzzy match unmatched foods to IFCT/USDA...")
    results = find_best_matches(unmatched_foods, ifct_names, usda_names, threshold=70)
    
    print(f"\n[STEP 4] Save curated map to CSV...")
    save_curated_map(results, str(output_csv))


if __name__ == "__main__":
    main()

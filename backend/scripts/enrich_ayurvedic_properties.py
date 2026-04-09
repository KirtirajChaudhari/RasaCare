#!/usr/bin/env python3
"""
Ayurvedic properties enrichment script.

Enriches the foods table with Ayurvedic properties (Rasa, Guna, Virya, Vipaka)
from multiple data sources with fallback cascade:

1. Dataset/ayurveda_food_prototype_110.csv (HIGH confidence - has Guna, Sanskrit terms)
2. backend/data/ayurvedic_properties.csv (MEDIUM confidence - no Guna, English terms)
3. Synthetic derivation using classical Rasa→Guna rules (LOW confidence)

Usage:
    python scripts/enrich_ayurvedic_properties.py --dry-run  # Preview only (default)
    python scripts/enrich_ayurvedic_properties.py --apply    # Write to database

Target metrics:
    - ≥80% of DB foods get at least Rasa + Virya populated
    - ≥55% get actual Guna data (from prototype, not derived)
    - 100% get pathya_for/apathya_for from condition rules
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Optional

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.constants.ayurvedic_terms import (
    CONDITION_RULES,
    GUNA_NORMALIZE,
    GUNA_SKIP_VALUES,
    RASA_NORMALIZE,
    RASA_TO_GUNA,
    VIPAKA_GUNA_REINFORCEMENT,
    VIPAKA_NORMALIZE,
    VIRYA_NORMALIZE,
)

# Try to use rapidfuzz if available, else fall back to difflib
try:
    from rapidfuzz import fuzz as rf_fuzz
    USE_RAPIDFUZZ = True
except ImportError:
    USE_RAPIDFUZZ = False


# =============================================================================
# DATA CLASSES
# =============================================================================
@dataclass
class FoodProps:
    """Ayurvedic properties for a food item."""
    rasa: list[str] = field(default_factory=list)
    guna: list[str] = field(default_factory=list)
    virya: Optional[str] = None
    vipaka: Optional[str] = None
    derived_guna: list[str] = field(default_factory=list)
    dosha_effect: dict = field(default_factory=dict)
    is_abhishyandi: bool = False
    ama_forming: bool = False
    pathya_for: list[str] = field(default_factory=list)
    apathya_for: list[str] = field(default_factory=list)
    source: str = ""
    confidence: str = ""
    viruddha_notes: Optional[str] = None
    match_name: Optional[str] = None


@dataclass
class EnrichmentResult:
    """Result of enrichment for one food."""
    food_id: str
    food_name: str
    food_category: str
    props: Optional[FoodProps]
    matched: bool
    enrichment_notes: str = ""


# =============================================================================
# PREPROCESSING: prototype_110.csv
# =============================================================================
def preprocess_prototype_110(df_rows: list[dict]) -> list[dict]:
    """
    Preprocess ayurveda_food_prototype_110.csv:
    1. Deduplicate on Food_Name (keep first occurrence)
    2. Normalize non-standard Guna values
    3. Parse multi-value Rasa
    4. Parse Dosha_Effect column
    5. Parse Viruddh_Incompatible
    """
    seen_names = set()
    cleaned = []
    
    for row in df_rows:
        name = row.get("Food_Name", "").strip()
        if not name or name in seen_names:
            continue
        seen_names.add(name)
        
        # Normalize Guna
        guna_raw = row.get("Guna", "").strip()
        guna_list = _parse_guna(guna_raw)
        
        # Parse multi-value Rasa
        rasa_raw = row.get("Rasa", "").strip()
        rasa_list = _parse_rasa(rasa_raw)
        
        # Normalize Virya
        virya_raw = row.get("Virya", "").strip().lower()
        virya = VIRYA_NORMALIZE.get(virya_raw, virya_raw if virya_raw else None)
        
        # Normalize Vipaka
        vipaka_raw = row.get("Vipaka", "").strip().lower()
        vipaka = VIPAKA_NORMALIZE.get(vipaka_raw, vipaka_raw if vipaka_raw else None)
        
        # Parse Dosha_Effect
        dosha_raw = row.get("Dosha_Effect", "").strip()
        dosha_effect = _parse_dosha_effect(dosha_raw)
        
        # Parse Viruddh_Incompatible
        viruddh_raw = row.get("Viruddh_Incompatible", "").strip()
        viruddha_notes = None if viruddh_raw in ["-", ""] else viruddh_raw
        
        cleaned.append({
            "Food_Name": name,
            "Category": row.get("Category", ""),
            "rasa": rasa_list,
            "virya": virya,
            "guna": guna_list,
            "vipaka": vipaka,
            "dosha_effect": dosha_effect,
            "viruddha_notes": viruddha_notes,
        })
    
    return cleaned


def _parse_guna(guna_raw: str) -> list[str]:
    """
    Parse and normalize Guna values.
    Handles: "Medium" → null, "Mucilaginous" → "picchila", 
             "Guru/Snigdha" → ["guru", "snigdha"], "Tikshna" → "teekshna"
    """
    if not guna_raw or guna_raw.lower() in GUNA_SKIP_VALUES:
        return []
    
    result = []
    # Split on "/" or "," or ", "
    tokens = re.split(r'[/,]\s*', guna_raw)
    
    for token in tokens:
        token = token.strip().lower()
        if token in GUNA_SKIP_VALUES:
            continue
        normalized = GUNA_NORMALIZE.get(token, token)
        if normalized and normalized not in result:
            result.append(normalized)
    
    return result


def _parse_rasa(rasa_raw: str) -> list[str]:
    """
    Parse and normalize Rasa values.
    Handles: "Madhura/Kashaya" → ["madhura","kashaya"]
             "Amla (Sour)" → "amla"
             "Madhura/Astringent" → ["madhura","kashaya"]
    """
    if not rasa_raw:
        return []
    
    result = []
    # Remove parenthetical notes like "(Sour)"
    rasa_raw = re.sub(r'\s*\([^)]*\)', '', rasa_raw)
    
    # Split on "/" or "," or ", "
    tokens = re.split(r'[/,]\s*', rasa_raw)
    
    for token in tokens:
        token = token.strip().lower()
        normalized = RASA_NORMALIZE.get(token, token)
        if normalized and normalized not in result:
            result.append(normalized)
    
    return result


def _parse_dosha_effect(dosha_raw: str) -> dict:
    """
    Parse Dosha_Effect column into structured dict.
    
    Examples:
        "Pacifies Pitta; may increase Kapha" → {"pitta": "pacifies", "kapha": "aggravates"}
        "Balances Vata & Pitta" → {"vata": "balances", "pitta": "balances"}
        "Tridosha balancing" → {"vata": "balances", "pitta": "balances", "kapha": "balances"}
    """
    if not dosha_raw:
        return {}
    
    result = {}
    text = dosha_raw.lower()
    
    # Handle "tridosha" cases
    if "tridosha" in text:
        if "balancing" in text or "balance" in text:
            return {"vata": "balances", "pitta": "balances", "kapha": "balances"}
        elif "pacifies" in text or "pacify" in text:
            return {"vata": "pacifies", "pitta": "pacifies", "kapha": "pacifies"}
    
    # Handle V+/V-/P+/P-/K+/K- notation
    for dosha, short in [("vata", "v"), ("pitta", "p"), ("kapha", "k")]:
        if f"{short}-" in text or f"{short} -" in text:
            result[dosha] = "pacifies"
        elif f"{short}+" in text or f"{short} +" in text:
            result[dosha] = "aggravates"
    
    if result:
        return result
    
    # Parse natural language patterns
    pacify_patterns = [
        r"pacifies?\s+(vata|pitta|kapha)",
        r"reduces?\s+(vata|pitta|kapha)",
        r"balances?\s+(vata|pitta|kapha)",
        r"calms?\s+(vata|pitta|kapha)",
        r"good\s+for\s+(vata|pitta|kapha)",
    ]
    
    aggravate_patterns = [
        r"(?:may\s+)?increases?\s+(vata|pitta|kapha)",
        r"aggravates?\s+(vata|pitta|kapha)",
        r"elevates?\s+(vata|pitta|kapha)",
    ]
    
    for pattern in pacify_patterns:
        for match in re.finditer(pattern, text):
            dosha = match.group(1)
            if dosha not in result:
                result[dosha] = "pacifies"
    
    for pattern in aggravate_patterns:
        for match in re.finditer(pattern, text):
            dosha = match.group(1)
            result[dosha] = "aggravates"
    
    # Handle "Balances Vata & Pitta" pattern
    balance_match = re.search(r"balance[sd]?\s+(vata|pitta|kapha)(?:\s*[&,]\s*(vata|pitta|kapha))?", text)
    if balance_match:
        for i in range(1, 3):
            if balance_match.group(i):
                dosha = balance_match.group(i)
                if dosha not in result:
                    result[dosha] = "balances"
    
    return result


# =============================================================================
# PREPROCESSING: ayurvedic_properties.csv (English → Sanskrit)
# =============================================================================
def load_ayurvedic_properties(filepath: str) -> list[dict]:
    """Load and normalize ayurvedic_properties.csv (English terms → Sanskrit)."""
    rows = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("item", "").strip()
            if not name:
                continue
            
            # Parse and normalize rasa
            rasa_raw = row.get("rasa", "").strip()
            rasa_list = _parse_rasa(rasa_raw)
            
            # Normalize virya
            virya_raw = row.get("virya", "").strip().lower()
            virya = VIRYA_NORMALIZE.get(virya_raw, virya_raw if virya_raw else None)
            
            # Normalize vipaka
            vipaka_raw = row.get("vipaka", "").strip().lower()
            vipaka = VIPAKA_NORMALIZE.get(vipaka_raw, vipaka_raw if vipaka_raw else None)
            
            rows.append({
                "item": name,
                "rasa": rasa_list,
                "virya": virya,
                "vipaka": vipaka,
            })
    
    return rows


# =============================================================================
# FUZZY MATCHING
# =============================================================================
def normalize_food_name(name: str) -> str:
    """Normalize food name for matching."""
    name = name.lower().strip()
    removals = [
        r'\s*\([^)]*\)',
        r'\braw\b', r'\bcooked\b', r'\bdried\b', r'\bboiled\b',
        r'\broasted\b', r'\bfried\b', r'\bsteamed\b',
        r'\bwhole\b', r'\bsplit\b', r'\bfresh\b', r'\bground\b',
        r'\bpowder\b', r'\bpowdered\b', r'\bseeds?\b', r'\bleaves?\b',
        r'\broot\b', r'\bjuice\b',
    ]
    for pattern in removals:
        name = re.sub(pattern, '', name, flags=re.IGNORECASE)
    name = ' '.join(name.split())
    return name


def calculate_similarity(name1: str, name2: str) -> float:
    """Calculate similarity ratio between two names."""
    n1 = normalize_food_name(name1)
    n2 = normalize_food_name(name2)
    
    if n1 == n2:
        return 1.0
    
    if USE_RAPIDFUZZ:
        return rf_fuzz.token_sort_ratio(n1, n2) / 100.0
    return SequenceMatcher(None, n1, n2).ratio()


def fuzzy_match(
    name: str,
    candidates: list[dict],
    name_key: str,
    threshold: float = 0.80
) -> Optional[dict]:
    """Find best fuzzy match for a food name."""
    best_match = None
    best_score = 0.0
    
    for candidate in candidates:
        candidate_name = candidate.get(name_key, "")
        score = calculate_similarity(name, candidate_name)
        
        if score > best_score:
            best_score = score
            best_match = candidate
        
        if "/" in name:
            for part in name.split("/"):
                part_score = calculate_similarity(part.strip(), candidate_name)
                if part_score > best_score:
                    best_score = part_score
                    best_match = candidate
    
    if best_score >= threshold:
        return best_match
    return None


# =============================================================================
# GUNA DERIVATION
# =============================================================================
def derive_guna_from_rasa_virya(
    rasa_list: list[str],
    virya: Optional[str],
    vipaka: Optional[str] = None
) -> list[str]:
    """Derive Guna from Rasa and Virya using classical rules."""
    guna_set = set()
    
    for rasa in rasa_list:
        rasa_gunas = RASA_TO_GUNA.get(rasa, [])
        guna_set.update(rasa_gunas)
    
    if virya == "ushna":
        guna_set.discard("sheeta")
        guna_set.add("ushna")
    elif virya == "sheeta":
        guna_set.discard("ushna")
        guna_set.add("sheeta")
    
    if vipaka and vipaka in VIPAKA_GUNA_REINFORCEMENT:
        guna_set.update(VIPAKA_GUNA_REINFORCEMENT[vipaka])
    
    return list(guna_set)


# =============================================================================
# FLAG COMPUTATION
# =============================================================================
def compute_abhishyandi(guna_list: list[str]) -> bool:
    """Compute is_abhishyandi flag (Guru + Snigdha OR Picchila)."""
    guna_set = set(guna_list)
    return ("guru" in guna_set and "snigdha" in guna_set) or "picchila" in guna_set


def compute_ama_forming(guna_list: list[str], rasa_list: list[str]) -> bool:
    """Compute ama_forming flag."""
    guna_set = set(guna_list)
    rasa_set = set(rasa_list)
    
    is_heavy_oily = "guru" in guna_set and "snigdha" in guna_set
    is_heavy_cold_sweet = (
        "guru" in guna_set and
        "sheeta" in guna_set and
        "madhura" in rasa_set
    )
    return is_heavy_oily or is_heavy_cold_sweet


# =============================================================================
# CONDITION RULES (Pathya-Apathya)
# =============================================================================
def apply_condition_rules(
    rasa: list[str],
    guna: list[str],
    virya: Optional[str],
    is_abhishyandi: bool,
    ama_forming: bool
) -> tuple[list[str], list[str]]:
    """Apply Ayurvedic condition rules to determine pathya_for and apathya_for."""
    pathya_for = []
    apathya_for = []
    
    rasa_set = set(rasa)
    guna_set = set(guna)
    flags = {"is_abhishyandi": is_abhishyandi, "ama_forming": ama_forming}
    
    for condition, rules in CONDITION_RULES.items():
        apathya = rules.get("apathya", {})
        is_apathya = (
            any(r in rasa_set for r in apathya.get("rasa", []))
            or any(g in guna_set for g in apathya.get("guna", []))
            or any(flags.get(f) for f in apathya.get("flags", []))
            or (virya and virya in apathya.get("virya", []))
        )
        
        pathya = rules.get("pathya", {})
        is_pathya = (
            any(r in rasa_set for r in pathya.get("rasa", []))
            or any(g in guna_set for g in pathya.get("guna", []))
            or any(flags.get(f) for f in pathya.get("flags", []))
            or (virya and virya in pathya.get("virya", []))
        ) and not is_apathya
        
        if is_apathya:
            apathya_for.append(condition)
        elif is_pathya:
            pathya_for.append(condition)
    
    return pathya_for, apathya_for


# =============================================================================
# ENRICHMENT LOGIC
# =============================================================================
def enrich_food(
    food_id: str,
    food_name: str,
    food_category: str,
    proto_data: list[dict],
    props_data: list[dict],
    proto_threshold: float = 0.82,
    props_threshold: float = 0.80
) -> EnrichmentResult:
    """Enrich a single food with Ayurvedic properties."""
    notes_parts = []
    
    # Stage 1: Try prototype_110
    match = fuzzy_match(food_name, proto_data, "Food_Name", threshold=proto_threshold)
    if match:
        props = FoodProps(
            rasa=match.get("rasa", []),
            guna=match.get("guna", []),
            virya=match.get("virya"),
            vipaka=match.get("vipaka"),
            dosha_effect=match.get("dosha_effect", {}),
            viruddha_notes=match.get("viruddha_notes"),
            source="prototype_110",
            confidence="HIGH",
            match_name=match.get("Food_Name"),
        )
        
        if not props.guna and props.rasa:
            props.derived_guna = derive_guna_from_rasa_virya(
                props.rasa, props.virya, props.vipaka
            )
            props.guna = props.derived_guna
            notes_parts.append("Guna derived from Rasa/Virya")
        
        props.is_abhishyandi = compute_abhishyandi(props.guna)
        props.ama_forming = compute_ama_forming(props.guna, props.rasa)
        props.pathya_for, props.apathya_for = apply_condition_rules(
            props.rasa, props.guna, props.virya,
            props.is_abhishyandi, props.ama_forming
        )
        
        return EnrichmentResult(
            food_id=food_id, food_name=food_name, food_category=food_category,
            props=props, matched=True,
            enrichment_notes="; ".join(notes_parts) if notes_parts else "",
        )
    
    # Stage 2: Try ayurvedic_properties.csv
    match = fuzzy_match(food_name, props_data, "item", threshold=props_threshold)
    if match:
        rasa = match.get("rasa", [])
        virya = match.get("virya")
        vipaka = match.get("vipaka")
        derived = derive_guna_from_rasa_virya(rasa, virya, vipaka)
        
        props = FoodProps(
            rasa=rasa, guna=derived, derived_guna=derived,
            virya=virya, vipaka=vipaka,
            source="ayurvedic_properties", confidence="MEDIUM",
            match_name=match.get("item"),
        )
        notes_parts.append("Guna derived from Rasa/Virya (no source Guna)")
        
        props.is_abhishyandi = compute_abhishyandi(props.guna)
        props.ama_forming = compute_ama_forming(props.guna, props.rasa)
        props.pathya_for, props.apathya_for = apply_condition_rules(
            props.rasa, props.guna, props.virya,
            props.is_abhishyandi, props.ama_forming
        )
        
        return EnrichmentResult(
            food_id=food_id, food_name=food_name, food_category=food_category,
            props=props, matched=True,
            enrichment_notes="; ".join(notes_parts) if notes_parts else "",
        )
    
    # Stage 3: Unmatched
    return EnrichmentResult(
        food_id=food_id, food_name=food_name, food_category=food_category,
        props=None, matched=False, enrichment_notes="No match found in any source",
    )


# =============================================================================
# DB & CSV I/O
# =============================================================================
def load_foods_from_csv(filepath: str) -> list[dict]:
    """Load foods from foods_enriched.csv."""
    foods = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            foods.append({
                "id": row.get("id", ""),
                "name": row.get("name", ""),
                "category": row.get("category", ""),
            })
    return foods


def load_prototype_110(filepath: str) -> list[dict]:
    """Load and preprocess prototype_110.csv."""
    rows = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return preprocess_prototype_110(rows)


def save_preview_csv(results: list[EnrichmentResult], filepath: str):
    """Save enrichment preview to CSV."""
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            "food_id", "food_name", "category", "source", "confidence", "match_name",
            "rasa", "guna", "derived_guna", "virya", "vipaka",
            "dosha_effect", "is_abhishyandi", "ama_forming",
            "pathya_for", "apathya_for", "viruddha_notes", "enrichment_notes"
        ])
        
        for r in results:
            if r.props:
                writer.writerow([
                    r.food_id, r.food_name, r.food_category,
                    r.props.source, r.props.confidence, r.props.match_name or "",
                    json.dumps(r.props.rasa), json.dumps(r.props.guna),
                    json.dumps(r.props.derived_guna) if r.props.derived_guna else "",
                    r.props.virya or "", r.props.vipaka or "",
                    json.dumps(r.props.dosha_effect) if r.props.dosha_effect else "",
                    r.props.is_abhishyandi, r.props.ama_forming,
                    json.dumps(r.props.pathya_for), json.dumps(r.props.apathya_for),
                    r.props.viruddha_notes or "", r.enrichment_notes,
                ])


def save_unmatched_csv(unmatched: list[EnrichmentResult], filepath: str):
    """Save unmatched foods to CSV for manual review."""
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["food_id", "food_name", "category", "notes"])
        for r in unmatched:
            writer.writerow([r.food_id, r.food_name, r.food_category, r.enrichment_notes])


def update_database(results: list[EnrichmentResult], batch_size: int = 50):
    """Update database with enriched properties."""
    import os
    import json as json_lib
    from dotenv import load_dotenv
    import psycopg2
    from psycopg2.extras import Json
    
    # Load .env from backend directory
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(env_path)
    
    db_url = os.getenv("DATABASE_URL", "")
    if not db_url:
        raise ValueError("DATABASE_URL not found in environment or .env file")
    
    # Parse DATABASE_URL for psycopg2
    # Expected format: postgresql://user:pass@host:port/dbname
    if "+asyncpg" in db_url:
        db_url = db_url.replace("+asyncpg", "")
    
    print(f"  Connecting to database...", flush=True)
    conn = psycopg2.connect(db_url)
    cursor = conn.cursor()
    print(f"  Connection OK", flush=True)
    
    sql = """
        UPDATE foods SET
            rasa = %s::jsonb,
            guna = %s::jsonb,
            derived_guna = %s::jsonb,
            virya = %s,
            vipaka = %s,
            dosha_effect = %s::jsonb,
            is_abhishyandi = %s,
            ama_forming = %s,
            pathya_for = %s::jsonb,
            apathya_for = %s::jsonb,
            enrichment_confidence = %s,
            enrichment_notes = %s
        WHERE id = %s
    """
    
    updated = 0
    for i, result in enumerate(results):
        if not result.matched or not result.props:
            continue
        
        p = result.props
        cursor.execute(sql, (
            json_lib.dumps(p.rasa),
            json_lib.dumps(p.guna),
            json_lib.dumps(p.derived_guna or []),
            p.virya,
            p.vipaka,
            json_lib.dumps(p.dosha_effect or {}),
            p.is_abhishyandi,
            p.ama_forming,
            json_lib.dumps(p.pathya_for),
            json_lib.dumps(p.apathya_for),
            p.confidence,
            result.enrichment_notes or None,
            result.food_id,
        ))
        updated += 1
        
        if (i + 1) % batch_size == 0:
            conn.commit()
            print(f"  Committed batch {(i + 1) // batch_size} ({updated} foods)", flush=True)
    
    conn.commit()
    print(f"  Final commit complete", flush=True)
    cursor.close()
    conn.close()
    
    return updated


# =============================================================================
# SUMMARY REPORT
# =============================================================================
def print_summary(
    results: list[EnrichmentResult],
    unmatched: list[EnrichmentResult],
    total_foods: int
):
    """Print detailed summary report."""
    matched_results = [r for r in results if r.matched]
    
    high_conf = [r for r in matched_results if r.props.confidence == "HIGH"]
    medium_conf = [r for r in matched_results if r.props.confidence == "MEDIUM"]
    actual_guna = [r for r in matched_results if r.props.guna and not r.props.derived_guna]
    derived_guna = [r for r in matched_results if r.props.derived_guna]
    abhishyandi_count = sum(1 for r in matched_results if r.props.is_abhishyandi)
    ama_forming_count = sum(1 for r in matched_results if r.props.ama_forming)
    
    pathya_dist = defaultdict(int)
    apathya_dist = defaultdict(int)
    for r in matched_results:
        for cond in r.props.pathya_for:
            pathya_dist[cond] += 1
        for cond in r.props.apathya_for:
            apathya_dist[cond] += 1
    
    match_rate = len(matched_results) / total_foods * 100 if total_foods > 0 else 0
    actual_guna_rate = len(actual_guna) / total_foods * 100 if total_foods > 0 else 0
    
    print("\n" + "="*70)
    print("AYURVEDIC ENRICHMENT SUMMARY")
    print("="*70)
    
    print(f"\nMATCH STATISTICS:")
    print(f"   Total DB foods:                    {total_foods}")
    print(f"   Matched from prototype_110:        {len(high_conf):3d} (HIGH confidence)")
    print(f"   Matched from ayurvedic_properties: {len(medium_conf):3d} (MEDIUM confidence)")
    print(f"   Unmatched (needs manual review):   {len(unmatched):3d}")
    print(f"   " + "-"*41)
    print(f"   MATCH RATE:                        {match_rate:.1f}% {'[OK]' if match_rate >= 65 else '[!]'}")
    
    print(f"\nGUNA DATA QUALITY:")
    print(f"   Foods with ACTUAL Guna (not derived): {len(actual_guna):3d} ({actual_guna_rate:.1f}%)")
    print(f"   Foods with DERIVED Guna:              {len(derived_guna):3d}")
    print(f"   Target: >=55% actual Guna             {'[OK]' if actual_guna_rate >= 55 else '[!]'}")
    
    print(f"\nCLINICAL FLAGS:")
    print(f"   Abhishyandi foods: {abhishyandi_count}")
    print(f"   Ama-forming foods: {ama_forming_count}")
    
    print(f"\nPATHYA DISTRIBUTION (foods recommended FOR condition):")
    for cond in sorted(pathya_dist.keys()):
        print(f"   {cond:20s}: {pathya_dist[cond]:3d} foods")
    
    print(f"\nAPATHYA DISTRIBUTION (foods to AVOID for condition):")
    for cond in sorted(apathya_dist.keys()):
        print(f"   {cond:20s}: {apathya_dist[cond]:3d} foods")
    
    if unmatched:
        print(f"\nTOP {min(20, len(unmatched))} UNMATCHED FOODS:")
        for r in unmatched[:20]:
            print(f"   - {r.food_name} ({r.food_category})")
    
    print(f"\nOUTPUT FILES:")
    print(f"   Preview:   backend/data/foods_ayurvedic_enrichment_preview.csv")
    print(f"   Unmatched: backend/data/foods_ayurvedic_unmatched.csv")
    
    print("\n" + "="*70)
    
    return match_rate


# =============================================================================
# MAIN
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Enrich foods with Ayurvedic properties")
    parser.add_argument("--apply", action="store_true", help="Apply changes to database")
    parser.add_argument("--force", action="store_true", help="Skip confirmation prompt for low match rates")
    parser.add_argument("--proto-threshold", type=float, default=0.82)
    parser.add_argument("--props-threshold", type=float, default=0.80)
    args = parser.parse_args()
    
    script_dir = Path(__file__).parent
    backend_dir = script_dir.parent
    project_dir = backend_dir.parent
    
    foods_csv = backend_dir / "data" / "foods_enriched.csv"
    proto_csv = project_dir / "Dataset" / "ayurveda_food_prototype_110.csv"
    props_csv = backend_dir / "data" / "ayurvedic_properties.csv"
    preview_out = backend_dir / "data" / "foods_ayurvedic_enrichment_preview.csv"
    unmatched_out = backend_dir / "data" / "foods_ayurvedic_unmatched.csv"
    
    print(f"{'='*70}", flush=True)
    print(f"AYURVEDIC ENRICHMENT {'(DRY-RUN)' if not args.apply else '(APPLYING)'}", flush=True)
    print(f"{'='*70}", flush=True)
    
    print(f"\nLoading data sources...", flush=True)
    foods = load_foods_from_csv(str(foods_csv))
    print(f"   Foods from DB:             {len(foods)}", flush=True)
    
    proto_data = load_prototype_110(str(proto_csv))
    print(f"   Prototype_110 (after dedup): {len(proto_data)}", flush=True)
    
    props_data = load_ayurvedic_properties(str(props_csv))
    print(f"   Ayurvedic_properties:        {len(props_data)}", flush=True)
    
    print(f"\nEnriching foods...", flush=True)
    matched_results = []
    unmatched_results = []
    
    for i, food in enumerate(foods):
        if (i + 1) % 50 == 0:
            print(f"   Processed {i + 1}/{len(foods)} foods...", flush=True)
        result = enrich_food(
            food_id=food["id"], food_name=food["name"], food_category=food["category"],
            proto_data=proto_data, props_data=props_data,
            proto_threshold=args.proto_threshold, props_threshold=args.props_threshold,
        )
        
        if result.matched:
            matched_results.append(result)
        else:
            unmatched_results.append(result)
    
    print(f"\nSaving preview files...", flush=True)
    save_preview_csv(matched_results, str(preview_out))
    save_unmatched_csv(unmatched_results, str(unmatched_out))
    
    match_rate = print_summary(matched_results, unmatched_results, len(foods))
    
    if args.apply:
        if match_rate < 65 and not args.force:
            print(f"\nMatch rate ({match_rate:.1f}%) is below 65% threshold.", flush=True)
            print("Use --force to bypass this check.", flush=True)
            return
        
        print(f"\nApplying to database...", flush=True)
        updated = update_database(matched_results)
        print(f"   Updated {updated} foods in database", flush=True)
    else:
        print(f"\nDRY-RUN complete. Use --apply to write to database.", flush=True)
        if match_rate >= 65:
            print(f"   Match rate OK ({match_rate:.1f}% >= 65%). Safe to apply.", flush=True)


if __name__ == "__main__":
    main()

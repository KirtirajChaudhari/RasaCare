#!/usr/bin/env python3
"""
sync_dosha_rules_v2.py
=======================
Syncs dosha_food_rules.csv and ayurvedic_properties.csv to PostgreSQL.
Uses fuzzy matching to update dosha_effect, rasa, virya, vipaka on Food rows.

Run: python backend/scripts/sync_dosha_rules_v2.py
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

DATA = BACKEND / "data"
DOSHA_CSV = DATA / "dosha_food_rules.csv"
PROPS_CSV = DATA / "ayurvedic_properties.csv"

RASA_NORMALIZE = {
    "madhura": "Sweet", "sweet": "Sweet",
    "amla": "Sour", "sour": "Sour",
    "lavana": "Salty", "salty": "Salty",
    "katu": "Pungent", "pungent": "Pungent",
    "tikta": "Bitter", "bitter": "Bitter",
    "kashaya": "Astringent", "astringent": "Astringent",
}
VIRYA_NORMALIZE = {
    "ushna": "Hot", "ushna (hot)": "Hot", "hot": "Hot", "heating": "Hot",
    "sheeta": "Cold", "shita": "Cold", "sheeta (cold)": "Cold", "cold": "Cold", "cooling": "Cold",
}
VIPAKA_NORMALIZE = {
    "madhura": "Sweet", "sweet": "Sweet",
    "amla": "Sour", "sour": "Sour",
    "katu": "Pungent", "pungent": "Pungent",
}
EFFECT_MAP = {
    "Pacifies": "decrease", "Aggravates": "increase",
    "Neutral": "neutral", "Moderate": "moderate",
}


def _norm(s: str) -> str:
    return " ".join((s or "").strip().lower().split())


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, _norm(a), _norm(b)).ratio()


def _best_match(name: str, candidates: list[str], threshold: float = 0.82) -> str | None:
    name_n = _norm(name)
    best, best_score = None, 0.0
    for c in candidates:
        cn = _norm(c)
        # Exact match first
        if cn == name_n:
            return c
        s = _sim(name_n, cn)
        if s > best_score:
            best_score, best = s, c
    return best if best_score >= threshold else None


def main() -> None:
    from app.database import SessionLocal
    from app.models.food import Food

    db = SessionLocal()
    try:
        foods = db.query(Food).all()
        food_names = [f.name for f in foods if f.name]
        food_by_name = {_norm(f.name): f for f in foods if f.name}

        # ── Load dosha rules grouped by item ──────────────────────────────
        dosha_rules = list(csv.DictReader(open(DOSHA_CSV, encoding="utf-8")))
        item_effects: dict[str, dict[str, str]] = defaultdict(dict)
        for row in dosha_rules:
            item = _norm(row.get("Item", ""))
            dosha = (row.get("Dosha", "") or "").strip().title()
            effect = (row.get("Effect", "") or "").strip().title()
            if item and dosha in ("Vata", "Pitta", "Kapha") and effect in EFFECT_MAP:
                # Only set if not already set (first-seen wins per deduplicated CSV)
                if dosha not in item_effects[item]:
                    item_effects[item][dosha] = EFFECT_MAP[effect]

        # ── Load ayurvedic props ────────────────────────────────────────────
        props_rows = list(csv.DictReader(open(PROPS_CSV, encoding="utf-8")))
        props_index: dict[str, dict] = {}
        for row in props_rows:
            key = _norm(row.get("item", ""))
            if key:
                props_index[key] = row

        def _parse_rasa(rasa_str: str) -> list[str]:
            parts = [p.strip().lower().rstrip(".") for p in rasa_str.replace(",", " ").split() if p.strip()]
            result = []
            for p in parts:
                eng = RASA_NORMALIZE.get(p)
                if eng and eng not in result:
                    result.append(eng)
            return result

        # ── Update DB foods ────────────────────────────────────────────────
        dosha_updated = rasa_updated = virya_updated = vipaka_updated = 0
        skipped = 0

        for food in foods:
            changed = False
            food_key = _norm(food.name)

            # ── dosha_effect from CSV ──────────────────────────────────────
            matched_item = None
            # Exact key match first
            if food_key in item_effects:
                matched_item = food_key
            else:
                # Try fuzzy match against CSV item names
                best = _best_match(food.name, [k.title() for k in item_effects.keys()], 0.85)
                if best:
                    matched_item = _norm(best)

            if matched_item and matched_item in item_effects:
                new_effects = item_effects[matched_item]
                current = dict(food.dosha_effect or {})
                # Only update if DB currently has neutral/empty (don't override good data)
                needs_update = any(
                    str(current.get(d, "")).lower() in ("", "null", "neutral")
                    and new_effects.get(d, "neutral") != "neutral"
                    for d in ("Vata", "Pitta", "Kapha")
                )
                if needs_update or not current:
                    merged = {**current, **new_effects}
                    food.dosha_effect = merged
                    dosha_updated += 1
                    changed = True

            # ── rasa / virya / vipaka from ayurvedic_properties.csv ───────
            # Check current rasa is Sanskrit (needs normalization)
            current_rasa = food.rasa or []
            rasa_needs_norm = any(
                r.strip().lower() in RASA_NORMALIZE and RASA_NORMALIZE[r.strip().lower()] != r.strip()
                for r in current_rasa
            )

            props = props_index.get(food_key)
            if not props:
                # fuzzy match
                best_key = _best_match(food.name, [k.title() for k in props_index.keys()], 0.85)
                if best_key:
                    props = props_index.get(_norm(best_key))

            if props or rasa_needs_norm:
                # Normalize existing rasa first
                if rasa_needs_norm:
                    normed = []
                    for r in current_rasa:
                        eng = RASA_NORMALIZE.get(r.strip().lower())
                        if eng and eng not in normed:
                            normed.append(eng)
                        elif r.strip().title() in ("Sweet","Sour","Salty","Pungent","Bitter","Astringent"):
                            if r.strip().title() not in normed:
                                normed.append(r.strip().title())
                    if normed != current_rasa:
                        food.rasa = normed
                        rasa_updated += 1
                        changed = True

                if props:
                    # Update rasa if empty or not normalized
                    if not food.rasa:
                        rasa_list = _parse_rasa(props.get("rasa", ""))
                        if rasa_list:
                            food.rasa = rasa_list
                            rasa_updated += 1
                            changed = True

                    # Update virya if empty/Sanskrit
                    if not food.virya or food.virya.lower() in VIRYA_NORMALIZE:
                        virya_raw = _norm(props.get("virya", ""))
                        virya_eng = VIRYA_NORMALIZE.get(virya_raw)
                        if virya_eng and food.virya != virya_eng:
                            food.virya = virya_eng
                            virya_updated += 1
                            changed = True

                    # Update vipaka if empty
                    if not food.vipaka:
                        vipaka_raw = _norm(props.get("vipaka", ""))
                        vipaka_eng = VIPAKA_NORMALIZE.get(vipaka_raw, (props.get("vipaka") or "").strip().title() or None)
                        if vipaka_eng:
                            food.vipaka = vipaka_eng
                            vipaka_updated += 1
                            changed = True

            if changed:
                db.add(food)
            else:
                skipped += 1

        db.commit()
        total = len(foods)
        print(f"Foods in DB:    {total}")
        print(f"dosha_effect updated: {dosha_updated}")
        print(f"rasa normalized/set:  {rasa_updated}")
        print(f"virya set:            {virya_updated}")
        print(f"vipaka set:           {vipaka_updated}")
        print(f"Unchanged:            {skipped}")

        # Verify
        from sqlalchemy import text
        with db.bind.connect() as conn:
            r = conn.execute(text("""
                SELECT
                    COUNT(*) FILTER (WHERE rasa IS NOT NULL AND rasa::text != '[]') as with_rasa,
                    COUNT(*) FILTER (WHERE virya IS NOT NULL) as with_virya,
                    COUNT(*) FILTER (WHERE fiber IS NOT NULL AND fiber > 0) as with_fiber,
                    COUNT(*) as total
                FROM foods
            """))
            row = r.fetchone()
            print(f"\nPost-sync verification:")
            print(f"  With rasa:  {row[0]}/{row[3]} ({row[0]*100//row[3]}%)")
            print(f"  With virya: {row[1]}/{row[3]} ({row[1]*100//row[3]}%)")
            print(f"  With fiber: {row[2]}/{row[3]} ({row[2]*100//row[3]}%)")

    finally:
        db.close()


if __name__ == "__main__":
    main()

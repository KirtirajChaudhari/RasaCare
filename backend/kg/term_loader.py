from __future__ import annotations

from pathlib import Path
import sys


def load_terms_from_db() -> tuple[set[str], set[str]]:
    """
    Load food and herb vocab from backend Postgres via SQLAlchemy models.
    Returns lowercase normalized term sets.

    This function is intentionally soft-fail: callers should catch exceptions
    and fallback to static dictionaries.
    """
    backend_root = Path(__file__).resolve().parents[1]
    if str(backend_root) not in sys.path:
        sys.path.insert(0, str(backend_root))

    from app.database import SessionLocal
    from app.models.food import Food
    from app.models.herb import Herb

    db = SessionLocal()
    try:
        food_rows = db.query(Food.name).all()
        herb_rows = db.query(Herb.name).all()
    finally:
        db.close()

    def _norm(value: str | None) -> str:
        if not value:
            return ""
        text = value.strip().lower()
        text = " ".join(text.split())
        return text

    foods = {_norm(row[0]) for row in food_rows if _norm(row[0])}
    herbs = {_norm(row[0]) for row in herb_rows if _norm(row[0])}
    return foods, herbs


def load_structured_relations_from_db() -> list[dict[str, str]]:
    """
    Load high-quality structured relations from DB models:
      - Food.dosha_effect JSON
      - Herb.pacify / Herb.aggravate arrays
    Returns relation dicts ready to convert into Triples.
    """
    backend_root = Path(__file__).resolve().parents[1]
    if str(backend_root) not in sys.path:
        sys.path.insert(0, str(backend_root))

    from app.database import SessionLocal
    from app.models.food import Food
    from app.models.herb import Herb

    dosha_norm = {"vata": "Vata", "pitta": "Pitta", "kapha": "Kapha"}
    effect_norm = {
        "increase": "increases",
        "increases": "increases",
        "aggravate": "aggravates",
        "aggravates": "aggravates",
        "decrease": "reduces",
        "decreases": "reduces",
        "reduce": "reduces",
        "reduces": "reduces",
        "pacify": "pacifies",
        "pacifies": "pacifies",
    }

    db = SessionLocal()
    relations: list[dict[str, str]] = []
    try:
        foods = db.query(Food).all()
        herbs = db.query(Herb).all()

        for food in foods:
            name = (food.name or "").strip().lower()
            if not name:
                continue
            effects = food.dosha_effect or {}
            if isinstance(effects, dict):
                for raw_dosha, raw_effect in effects.items():
                    dosha = dosha_norm.get(str(raw_dosha).strip().lower())
                    relation = effect_norm.get(str(raw_effect).strip().lower())
                    if not dosha or not relation:
                        continue
                    relations.append(
                        {
                            "subject": name,
                            "subject_type": "Food",
                            "relation": relation,
                            "object": dosha,
                            "object_type": "Dosha",
                            "source_document": "DB:foods.dosha_effect",
                        }
                    )

        for herb in herbs:
            name = (herb.name or "").strip().lower()
            if not name:
                continue

            for d in (herb.pacify or []):
                dosha = dosha_norm.get(str(d).strip().lower())
                if dosha:
                    relations.append(
                        {
                            "subject": name,
                            "subject_type": "Herb",
                            "relation": "pacifies",
                            "object": dosha,
                            "object_type": "Dosha",
                            "source_document": "DB:herbs.pacify",
                        }
                    )

            for d in (herb.aggravate or []):
                dosha = dosha_norm.get(str(d).strip().lower())
                if dosha:
                    relations.append(
                        {
                            "subject": name,
                            "subject_type": "Herb",
                            "relation": "aggravates",
                            "object": dosha,
                            "object_type": "Dosha",
                            "source_document": "DB:herbs.aggravate",
                        }
                    )
    finally:
        db.close()

    return relations

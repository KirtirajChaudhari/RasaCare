"""
repository.py — Layer 1: Pure database access
==============================================
No scoring, no logic — only SQL queries.
All other layers receive model objects from here.
"""

from __future__ import annotations

from typing import Optional
from sqlalchemy.orm import Session

from app.models.food import Food
from app.models.patient import Patient
from app.services.dosha_rules import warm_dosha_cache

# Module-level food cache: populated at startup, invalidated on writes.
_food_cache: Optional[list[Food]] = None


def warm_food_cache(db: Session) -> None:
    """Load all foods from DB and warm dependent caches. Call once at startup."""
    global _food_cache
    _food_cache = db.query(Food).all()
    # Expunge so objects survive after the startup session closes.
    for f in _food_cache:
        db.expunge(f)
    # Build the dosha-effect lookup so DoshaRulesEngine skips per-food DB queries.
    warm_dosha_cache(_food_cache)


def invalidate_food_cache() -> None:
    """Drop the cache so the next get_all() re-hits the DB."""
    global _food_cache
    _food_cache = None


class FoodRepository:
    """Fetch food rows from the database."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_all(self) -> list[Food]:
        if _food_cache is not None:
            return _food_cache
        return self._db.query(Food).all()

    def get_by_category(self, category: str) -> list[Food]:
        if _food_cache is not None:
            return [f for f in _food_cache if f.category == category]
        return self._db.query(Food).filter(Food.category == category).all()


class PatientRepository:
    """Fetch patient rows from the database."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, patient_id: str) -> Patient | None:
        return self._db.query(Patient).filter(Patient.id == patient_id).first()

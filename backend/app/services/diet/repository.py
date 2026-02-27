"""
repository.py — Layer 1: Pure database access
==============================================
No scoring, no logic — only SQL queries.
All other layers receive model objects from here.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.food import Food
from app.models.patient import Patient


class FoodRepository:
    """Fetch food rows from the database."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_all(self) -> list[Food]:
        return self._db.query(Food).all()

    def get_by_category(self, category: str) -> list[Food]:
        return self._db.query(Food).filter(Food.category == category).all()


class PatientRepository:
    """Fetch patient rows from the database."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, patient_id: str) -> Patient | None:
        return self._db.query(Patient).filter(Patient.id == patient_id).first()

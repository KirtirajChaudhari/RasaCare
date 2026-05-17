"""Canonical entity identity infrastructure."""

from .exceptions import (
    CanonicalIDCollision,
    InvalidCanonicalIDFormat,
    InvalidEntityType,
    SequenceCorruption,
)
from .id_generator import CanonicalIDGenerator
from .models import EntityType, CanonicalIDRecord, SequenceState
from .repository import SQLiteCanonicalIDRepository, metadata_uuid_for_canonical_id

__all__ = [
    "CanonicalIDCollision",
    "CanonicalIDGenerator",
    "CanonicalIDRecord",
    "EntityType",
    "InvalidCanonicalIDFormat",
    "InvalidEntityType",
    "SQLiteCanonicalIDRepository",
    "SequenceCorruption",
    "SequenceState",
    "metadata_uuid_for_canonical_id",
]

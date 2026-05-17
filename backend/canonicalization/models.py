"""Pydantic schemas for canonical semantic identity records."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Final
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EntityType(str, Enum):
    """Ontology-supported canonical entity namespaces."""

    FOOD = "food"
    HERB = "herb"
    DISEASE = "disease"


ENTITY_TYPE_PREFIXES: Final[dict[EntityType, str]] = {
    EntityType.FOOD: "F",
    EntityType.HERB: "H",
    EntityType.DISEASE: "D",
}

MIN_SEQUENCE_WIDTH: Final[int] = 6
DEFAULT_MAX_SEQUENCE: Final[int] = 999_999_999


class CanonicalIDRecord(BaseModel):
    """Immutable record assigned to one canonical semantic entity."""

    model_config = ConfigDict(frozen=True, use_enum_values=True)

    entity_type: EntityType
    canonical_id: str
    created_at: datetime
    namespace: EntityType
    sequence_number: int = Field(ge=1)
    metadata_uuid: UUID


class CanonicalIDBatchRequest(BaseModel):
    """Typed request for atomic batch ID allocation."""

    entity_type: EntityType
    count: int = Field(gt=0)


class SequenceState(BaseModel):
    """Persistent namespace sequence state."""

    model_config = ConfigDict(frozen=True, use_enum_values=True)

    entity_type: EntityType
    namespace: EntityType
    prefix: str
    current_sequence: int = Field(ge=0)
    max_sequence: int = Field(gt=0)
    updated_at: datetime

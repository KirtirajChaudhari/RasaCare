"""Validation helpers for ontology-safe canonical IDs."""

from __future__ import annotations

import re
from typing import Final

from .exceptions import InvalidCanonicalIDFormat, InvalidEntityType, SequenceCorruption
from .models import (
    DEFAULT_MAX_SEQUENCE,
    ENTITY_TYPE_PREFIXES,
    MIN_SEQUENCE_WIDTH,
    EntityType,
)


SUPPORTED_ENTITY_TYPES: Final[frozenset[str]] = frozenset(
    entity_type.value for entity_type in EntityType
)

CANONICAL_ID_PATTERNS: Final[dict[EntityType, re.Pattern[str]]] = {
    entity_type: re.compile(rf"^{prefix}\d{{{MIN_SEQUENCE_WIDTH},}}$")
    for entity_type, prefix in ENTITY_TYPE_PREFIXES.items()
}


def normalize_entity_type(entity_type: EntityType | str) -> EntityType:
    """Return a supported entity type enum or raise an explicit error."""

    try:
        return entity_type if isinstance(entity_type, EntityType) else EntityType(entity_type)
    except ValueError as exc:
        supported = ", ".join(sorted(SUPPORTED_ENTITY_TYPES))
        raise InvalidEntityType(
            f"Unsupported entity type {entity_type!r}; supported types: {supported}"
        ) from exc


def prefix_for_entity_type(entity_type: EntityType | str) -> str:
    """Return the canonical namespace prefix for a supported entity type."""

    normalized = normalize_entity_type(entity_type)
    return ENTITY_TYPE_PREFIXES[normalized]


def format_canonical_id(entity_type: EntityType | str, sequence_number: int) -> str:
    """Format a sequence number into a stable canonical ID."""

    normalized = normalize_entity_type(entity_type)
    if sequence_number < 1:
        raise SequenceCorruption("Canonical ID sequence numbers must be positive")
    if sequence_number > DEFAULT_MAX_SEQUENCE:
        raise SequenceCorruption("Canonical ID sequence number exceeds supported range")
    return f"{ENTITY_TYPE_PREFIXES[normalized]}{sequence_number:0{MIN_SEQUENCE_WIDTH}d}"


def parse_sequence_number(entity_type: EntityType | str, canonical_id: str) -> int:
    """Extract a numeric sequence after validating the canonical ID format."""

    validate_canonical_id_format(entity_type, canonical_id)
    return int(canonical_id[1:])


def validate_canonical_id_format(
    entity_type: EntityType | str,
    canonical_id: str,
) -> None:
    """Validate that an ID belongs to the expected ontology namespace."""

    normalized = normalize_entity_type(entity_type)
    pattern = CANONICAL_ID_PATTERNS[normalized]
    if not pattern.fullmatch(canonical_id):
        expected_prefix = ENTITY_TYPE_PREFIXES[normalized]
        raise InvalidCanonicalIDFormat(
            f"Canonical ID {canonical_id!r} must match {expected_prefix}"
            f"<{MIN_SEQUENCE_WIDTH}+ digits> for {normalized.value}"
        )

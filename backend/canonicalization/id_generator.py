"""Canonical semantic ID generator service."""

from __future__ import annotations

from .models import EntityType, CanonicalIDBatchRequest, CanonicalIDRecord
from .repository import CanonicalIDRepository
from .validators import normalize_entity_type


class CanonicalIDGenerator:
    """Deterministic ID allocation service over an explicit repository."""

    def __init__(self, repository: CanonicalIDRepository) -> None:
        self._repository = repository

    def generate(self, entity_type: EntityType | str) -> CanonicalIDRecord:
        """Generate one immutable canonical ID for a supported entity type."""

        return self.generate_batch(entity_type, count=1)[0]

    def generate_batch(
        self,
        entity_type: EntityType | str,
        *,
        count: int,
    ) -> list[CanonicalIDRecord]:
        """Generate a contiguous batch of IDs in one repository transaction."""

        request = CanonicalIDBatchRequest(
            entity_type=normalize_entity_type(entity_type),
            count=count,
        )
        return self._repository.allocate_ids(request.entity_type, request.count)

    def register_existing(self, record: CanonicalIDRecord) -> CanonicalIDRecord:
        """Register an already-issued ID without recycling or renumbering."""

        return self._repository.register_existing(record)

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

import pytest

from backend.canonicalization import (
    CanonicalIDCollision,
    CanonicalIDGenerator,
    CanonicalIDRecord,
    SQLiteCanonicalIDRepository,
    SequenceCorruption,
    metadata_uuid_for_canonical_id,
)


def test_duplicate_existing_id_raises_collision(tmp_path):
    repository = SQLiteCanonicalIDRepository(tmp_path / "canonical_ids.sqlite3")
    generator = CanonicalIDGenerator(repository)
    record = CanonicalIDRecord(
        entity_type="food",
        canonical_id="F000341",
        created_at=datetime.now(timezone.utc),
        namespace="food",
        sequence_number=341,
        metadata_uuid=metadata_uuid_for_canonical_id("F000341"),
    )

    generator.register_existing(record)

    with pytest.raises(CanonicalIDCollision):
        generator.register_existing(record)


def test_sequence_corruption_fails_safely(tmp_path):
    db_path = tmp_path / "canonical_ids.sqlite3"
    repository = SQLiteCanonicalIDRepository(db_path)
    generator = CanonicalIDGenerator(repository)
    generator.generate_batch("food", count=2)

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            UPDATE canonical_id_sequences
            SET current_sequence = 1
            WHERE namespace = 'food'
            """
        )

    with pytest.raises(SequenceCorruption):
        generator.generate("food")


def test_namespace_overflow_raises_sequence_corruption(tmp_path):
    repository = SQLiteCanonicalIDRepository(
        tmp_path / "canonical_ids.sqlite3",
        max_sequence=1,
    )
    generator = CanonicalIDGenerator(repository)

    assert generator.generate("food").canonical_id == "F000001"
    with pytest.raises(SequenceCorruption):
        generator.generate("food")

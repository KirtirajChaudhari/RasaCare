from __future__ import annotations

import sqlite3

from backend.canonicalization import (
    CanonicalIDGenerator,
    SQLiteCanonicalIDRepository,
    metadata_uuid_for_canonical_id,
)
from backend.canonicalization.validators import validate_canonical_id_format


def _generator(tmp_path):
    repository = SQLiteCanonicalIDRepository(tmp_path / "canonical_ids.sqlite3")
    return CanonicalIDGenerator(repository), repository


def test_food_id_generation(tmp_path):
    generator, _ = _generator(tmp_path)

    record = generator.generate("food")

    assert record.entity_type == "food"
    assert record.namespace == "food"
    assert record.canonical_id == "F000001"
    assert record.sequence_number == 1
    assert record.metadata_uuid == metadata_uuid_for_canonical_id("F000001")


def test_herb_id_generation(tmp_path):
    generator, _ = _generator(tmp_path)

    record = generator.generate("herb")

    assert record.canonical_id == "H000001"
    assert record.sequence_number == 1


def test_disease_id_generation(tmp_path):
    generator, _ = _generator(tmp_path)

    record = generator.generate("disease")

    assert record.canonical_id == "D000001"
    assert record.sequence_number == 1


def test_deterministic_sequencing_survives_repository_restart(tmp_path):
    db_path = tmp_path / "canonical_ids.sqlite3"
    first_generator = CanonicalIDGenerator(SQLiteCanonicalIDRepository(db_path))

    assert first_generator.generate("food").canonical_id == "F000001"
    assert first_generator.generate("food").canonical_id == "F000002"

    second_generator = CanonicalIDGenerator(SQLiteCanonicalIDRepository(db_path))

    assert second_generator.generate("food").canonical_id == "F000003"


def test_regex_validation_accepts_supported_namespaces(tmp_path):
    generator, _ = _generator(tmp_path)
    food = generator.generate("food")
    herb = generator.generate("herb")
    disease = generator.generate("disease")

    validate_canonical_id_format("food", food.canonical_id)
    validate_canonical_id_format("herb", herb.canonical_id)
    validate_canonical_id_format("disease", disease.canonical_id)


def test_batch_generation_is_contiguous_and_atomic(tmp_path):
    generator, repository = _generator(tmp_path)

    records = generator.generate_batch("food", count=3)

    assert [record.canonical_id for record in records] == [
        "F000001",
        "F000002",
        "F000003",
    ]
    assert repository.get_sequence_state("food").current_sequence == 3


def test_generation_writes_audit_log(tmp_path):
    db_path = tmp_path / "canonical_ids.sqlite3"
    generator = CanonicalIDGenerator(SQLiteCanonicalIDRepository(db_path))

    generator.generate("herb")

    with sqlite3.connect(db_path) as connection:
        row = connection.execute(
            """
            SELECT action, namespace, details
            FROM canonical_id_audit_log
            WHERE namespace = 'herb'
            """
        ).fetchone()

    assert row is not None
    assert row[0] == "canonical_id.allocate_batch"
    assert row[1] == "herb"
    assert "H000001" in row[2]

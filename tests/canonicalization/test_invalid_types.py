from __future__ import annotations

import pytest

from backend.canonicalization import CanonicalIDGenerator, SQLiteCanonicalIDRepository
from backend.canonicalization.exceptions import InvalidCanonicalIDFormat, InvalidEntityType
from backend.canonicalization.validators import validate_canonical_id_format


def test_invalid_entity_type_raises_explicit_exception(tmp_path):
    generator = CanonicalIDGenerator(
        SQLiteCanonicalIDRepository(tmp_path / "canonical_ids.sqlite3")
    )

    with pytest.raises(InvalidEntityType):
        generator.generate("recipe")


def test_invalid_id_format_raises_explicit_exception():
    with pytest.raises(InvalidCanonicalIDFormat):
        validate_canonical_id_format("food", "H000001")


def test_short_id_format_is_rejected():
    with pytest.raises(InvalidCanonicalIDFormat):
        validate_canonical_id_format("disease", "D1")

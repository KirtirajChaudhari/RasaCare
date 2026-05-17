from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from backend.canonicalization import CanonicalIDGenerator, SQLiteCanonicalIDRepository


def test_parallel_generation_is_unique_and_contiguous(tmp_path):
    repository = SQLiteCanonicalIDRepository(tmp_path / "canonical_ids.sqlite3")
    generator = CanonicalIDGenerator(repository)

    with ThreadPoolExecutor(max_workers=8) as executor:
        records = list(executor.map(lambda _: generator.generate("food"), range(50)))

    canonical_ids = sorted(record.canonical_id for record in records)

    assert len(canonical_ids) == 50
    assert len(set(canonical_ids)) == 50
    assert canonical_ids[0] == "F000001"
    assert canonical_ids[-1] == "F000050"
    assert repository.get_sequence_state("food").current_sequence == 50

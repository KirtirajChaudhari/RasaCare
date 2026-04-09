from __future__ import annotations

from pathlib import Path
import tempfile

from cleaner import clean_text
from extractor import build_nlp, extract_triples
from loader import load_txt_files


def run_smoke_test() -> None:
    sample = "Curd aggravates Kapha. Ghee pacifies Vata."

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        sample_file = temp_path / "sample.txt"
        sample_file.write_text(sample, encoding="utf-8")

        loaded = load_txt_files(temp_path)
        assert len(loaded) == 1, "Loader should read exactly one .txt file"
        assert loaded[0]["source"] == "sample.txt", "Unexpected source file name"

    cleaned = clean_text(sample)
    assert cleaned, "Cleaned text should not be empty"

    nlp, _ = build_nlp()
    doc = nlp(cleaned)
    triples = extract_triples(doc, "test_source")

    assert len(triples) > 0, "At least one triple should be extracted"

    first = triples[0]
    assert hasattr(first, "subject"), "Triple missing subject"
    assert hasattr(first, "relation"), "Triple missing relation"
    assert hasattr(first, "object"), "Triple missing object"
    assert first.subject, "Subject should not be empty"
    assert first.relation, "Relation should not be empty"
    assert first.object, "Object should not be empty"

    print("Smoke test passed.")
    print("Extracted triples:")
    for triple in triples:
        print(
            {
                "subject": triple.subject,
                "relation": triple.relation,
                "object": triple.object,
                "source_document": triple.source_document,
            }
        )


if __name__ == "__main__":
    run_smoke_test()

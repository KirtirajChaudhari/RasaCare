from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path

from cleaner import clean_text
from extractor import Triple, build_nlp, extract_entities, extract_triples
from loader import load_txt_files
from neo4j_writer import ensure_neo4j_schema, get_quality_audit_report, write_to_neo4j
from term_loader import load_terms_from_db, load_structured_relations_from_db

MAX_CHUNK = 900_000  # stay safely under spaCy max_length

try:
    from tqdm import tqdm
except Exception:
    def tqdm(iterable, **kwargs):
        return iterable

try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None


def _dedupe_triples(triples: list[Triple]) -> list[Triple]:
    seen: set[tuple[str, str, str, str]] = set()
    output: list[Triple] = []
    for t in triples:
        key = (t.subject.lower(), t.relation, t.object.lower(), t.source_document)
        if key in seen:
            continue
        seen.add(key)
        output.append(t)
    return output


def run_pipeline(
    books_dir: Path,
    texts_dir: Path,
    uri: str,
    username: str,
    password: str,
    max_chunk: int,
    nlp_batch_size: int,
    neo4j_batch_size: int,
    dry_run: bool,
    audit_output: Path | None,
) -> None:
    dynamic_food_terms: set[str] | None = None
    dynamic_herb_terms: set[str] | None = None
    try:
        dynamic_food_terms, dynamic_herb_terms = load_terms_from_db()
        print(f"[INFO] Loaded dynamic vocabulary from DB: foods={len(dynamic_food_terms)}, herbs={len(dynamic_herb_terms)}")
    except Exception as exc:
        print(f"[WARN] Could not load DB vocabulary; using built-in terms only: {exc}")

    nlp, matcher = build_nlp(dynamic_food_terms, dynamic_herb_terms)

    all_records: list[dict[str, str]] = []
    for folder in (books_dir, texts_dir):
        if not folder.exists() or not folder.is_dir():
            print(f"[WARN] Skipping missing directory: {folder}")
            continue
        all_records.extend(load_txt_files(folder))

    # Build chunk stream (source, chunk_text) and process with nlp.pipe for throughput.
    chunk_sources: list[str] = []
    chunk_texts: list[str] = []

    for record in tqdm(all_records, desc="Preparing chunks"):
        cleaned = clean_text(record["text"])
        if not cleaned:
            continue
        chunks = [cleaned[i : i + max_chunk] for i in range(0, len(cleaned), max_chunk)]
        for chunk in chunks:
            chunk_sources.append(record["source"])
            chunk_texts.append(chunk)

    extracted_triples: list[Triple] = []
    for source_name, doc in tqdm(
        zip(chunk_sources, nlp.pipe(chunk_texts, batch_size=max(1, nlp_batch_size))),
        total=len(chunk_texts),
        desc="Extracting triples",
    ):
        _ = extract_entities(doc, matcher)
        triples = extract_triples(doc, source_name)
        extracted_triples.extend(triples)

    # Seed additional high-confidence triples from structured DB fields.
    structured_added = 0
    try:
        structured_rows = load_structured_relations_from_db()
        for row in structured_rows:
            extracted_triples.append(
                Triple(
                    subject=row["subject"],
                    relation=row["relation"],
                    object=row["object"],
                    source_document=row["source_document"],
                    subject_type=row["subject_type"],
                    object_type=row["object_type"],
                )
            )
        structured_added = len(structured_rows)
    except Exception as exc:
        print(f"[WARN] Could not load structured DB relations: {exc}")

    raw_triple_count = len(extracted_triples)
    extracted_triples = _dedupe_triples(extracted_triples)
    deduped_triple_count = len(extracted_triples)
    extraction_duplicate_ratio = (
        (raw_triple_count - deduped_triple_count) / raw_triple_count if raw_triple_count else 0.0
    )

    inserted = 0
    audit_report: dict | None = None
    if extracted_triples and not dry_run:
        try:
            ensure_neo4j_schema(uri, username, password)
            inserted = write_to_neo4j(
                uri,
                username,
                password,
                extracted_triples,
                batch_size=max(1, neo4j_batch_size),
            )
            audit_report = get_quality_audit_report(uri, username, password)
        except Exception as exc:
            print(f"[WARN] Neo4j write failed: {exc}")
            if "Unauthorized" in str(exc):
                print("[HINT] Neo4j authentication failed. Set NEO4J_USER/NEO4J_PASSWORD in backend/.env or pass --neo4j-user/--neo4j-password.")

    run_summary = {
        "documents": len(all_records),
        "chunks": len(chunk_texts),
        "structured_added": structured_added,
        "triples_extracted": deduped_triple_count,
        "triples_inserted": inserted,
        "extraction_duplicate_ratio": extraction_duplicate_ratio,
    }

    print("\n=== Knowledge Graph Build Summary ===")
    print(f"Total documents processed: {run_summary['documents']}")
    print(f"Total chunks processed: {run_summary['chunks']}")
    print(f"Structured DB triples added: {run_summary['structured_added']}")
    print(f"Total triples extracted: {run_summary['triples_extracted']}")
    print(f"Total triples inserted into Neo4j: {run_summary['triples_inserted']}")
    print(f"Extraction duplicate ratio: {run_summary['extraction_duplicate_ratio']:.4f}")

    if audit_report:
        print("\n=== Post-Ingestion Quality Audit ===")
        print(f"Total RELATION edges: {audit_report['total_edges']}")
        print(f"Duplicate edges: {audit_report['duplicate_edges']}")
        print(f"Duplicate ratio: {audit_report['duplicate_ratio']:.4f}")
        print(f"Noise ratio (Entity->Dosha edges): {audit_report['noise_ratio']:.4f}")

        print("\nRelation distribution:")
        for row in audit_report["relation_distribution"][:10]:
            print(f"  {row['relation']}: {row['count']}")

        print("\nTop foods:")
        for row in audit_report["top_foods"][:10]:
            print(f"  {row['name']}: {row['degree']}")

        print("\nTop herbs:")
        for row in audit_report["top_herbs"][:10]:
            print(f"  {row['name']}: {row['degree']}")

        print("\nTriples per source:")
        for row in audit_report["source_contribution"][:10]:
            print(f"  {row['source']}: {row['count']}")

        audit_path: Path | None = None
        if audit_output:
            audit_path = audit_output
            if audit_path.suffix == "":
                audit_path = audit_path / f"audit_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            audit_payload = {
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "run_summary": run_summary,
                "audit": audit_report,
            }
            audit_path.parent.mkdir(parents=True, exist_ok=True)
            audit_path.write_text(json.dumps(audit_payload, ensure_ascii=True, indent=2))
            print(f"[INFO] Audit report written to {audit_path}")

    print("Sample triples:")
    for triple in extracted_triples[:10]:
        print(
            {
                "subject": triple.subject,
                "subject_type": triple.subject_type,
                "relation": triple.relation,
                "object": triple.object,
                "object_type": triple.object_type,
                "source_document": triple.source_document,
            }
        )


def parse_args() -> argparse.Namespace:
    backend_env = Path(__file__).resolve().parents[1] / ".env"
    if load_dotenv and backend_env.exists():
        load_dotenv(backend_env)

    default_root = Path(r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Dataset\smtg from kaggle\Ayurveda Dataset")
    parser = argparse.ArgumentParser(description="Build Ayurveda Knowledge Graph (Neo4j + spaCy)")
    parser.add_argument("--dataset-root", type=Path, default=default_root)
    parser.add_argument("--neo4j-uri", default=os.getenv("NEO4J_URI", "bolt://localhost:7687"))
    parser.add_argument("--neo4j-user", default=os.getenv("NEO4J_USER", "neo4j"))
    parser.add_argument("--neo4j-password", default=os.getenv("NEO4J_PASSWORD", "password"))
    parser.add_argument("--max-chunk", type=int, default=MAX_CHUNK)
    parser.add_argument("--nlp-batch-size", type=int, default=32)
    parser.add_argument("--neo4j-batch-size", type=int, default=500)
    parser.add_argument("--audit-output", type=Path, default=None, help="Optional path (file or directory) to write audit JSON")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    books_dir = args.dataset_root / "ayurveda_books"
    texts_dir = args.dataset_root / "ayurveda_texts"
    run_pipeline(
        books_dir,
        texts_dir,
        args.neo4j_uri,
        args.neo4j_user,
        args.neo4j_password,
        max_chunk=max(100_000, args.max_chunk),
        nlp_batch_size=max(1, args.nlp_batch_size),
        neo4j_batch_size=max(1, args.neo4j_batch_size),
        dry_run=bool(args.dry_run),
        audit_output=args.audit_output,
    )


if __name__ == "__main__":
    main()

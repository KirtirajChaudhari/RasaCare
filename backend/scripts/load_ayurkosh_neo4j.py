#!/usr/bin/env python3
"""
Load the AyurKOSH workbook into Neo4j.

The workbook contains several curated relation sheets such as:
  - Disease-Herb-Symptom
  - Herb-Group relationship
  - Herb-AlternateHerb relationship
  - Herb-Quality relationship
  - Herb-Kalp relationship
  - Compound-Herb relationship
  - Compound-Treats relationship
  - Lakshan-Prakruti-Ras-Dhatu relation

The loader keeps the parsing intentionally conservative:
  - It preserves the sheet-specific relation labels from the workbook where possible.
  - It infers entity types from the sheet and cell values.
  - It supports --dry-run so the workbook can be validated even when Neo4j is not reachable.
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable
from openpyxl import load_workbook

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
KG_ROOT = BACKEND_ROOT / "kg"
if str(KG_ROOT) not in sys.path:
    sys.path.insert(0, str(KG_ROOT))

from extractor import Triple
from neo4j_writer import ensure_neo4j_schema, write_to_neo4j

DEFAULT_WORKBOOK = PROJECT_ROOT / "Dataset" / (
    "AyurKOSH Dataset_ A Machine-Readable Ayurvedic Knowledge Resource for Knowledge Graph and Computational Intelligence.xlsx"
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("load_ayurkosh_neo4j")


def _clean_text(value: object) -> str:
    text = "" if value is None else str(value)
    text = text.replace("\u200b", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _normalize_key(value: object) -> str:
    text = _clean_text(value).lower()
    text = re.sub(r"[()】【：:,./\\-]+", " ", text)
    text = re.sub(r"[^\w\s]+", " ", text)
    return " ".join(text.split())


def _infer_entity_type(value: str) -> str:
    lowered = value.lower().strip()
    if not lowered:
        return "Entity"
    if lowered in {"vata", "pitta", "kapha"}:
        return "Dosha"
    if any(token in lowered for token in ("दोष", "dosha")):
        return "Dosha"
    if any(token in lowered for token in ("व्याध", "disease", "roga", "vyadhi")):
        return "Disease"
    if any(token in lowered for token in ("लक्षण", "symptom", "lakshan")):
        return "Symptom"
    if any(token in lowered for token in ("गण", "group", "family")):
        return "Group"
    if any(token in lowered for token in ("कल्प", "compound", "formulation")):
        return "Compound"
    if any(token in lowered for token in ("गुण", "quality")):
        return "Quality"
    if any(token in lowered for token in ("रस", "taste")):
        return "Rasa"
    if any(token in lowered for token in ("धातु", "dhatu")):
        return "Dhatu"
    if any(token in lowered for token in ("prakriti", "prakruti")):
        return "Prakruti"
    return "Entity"


def _infer_object_type(sheet_name: str, row: list[object], object_value: str) -> str:
    category_text = " ".join(_clean_text(cell) for cell in row).lower()
    if sheet_name == "Compound-Treats relationship":
        if "लक्षण" in category_text or "symptom" in category_text:
            return "Symptom"
        if "व्याध" in category_text or "disease" in category_text:
            return "Disease"
    if sheet_name == "Disease-Herb-Symptom":
        if "लक्षण" in category_text or "symptom" in category_text:
            return "Symptom"
        return "Herb"
    return _infer_entity_type(object_value)


def _sheet_relation(sheet_name: str, relation_value: str | None) -> str:
    relation = _clean_text(relation_value).lower()
    if relation:
        return relation

    mapping = {
        "Herb-Group relationship": "belongs_to_group",
        "Herb-AlternateHerb relationship": "alternate_of",
        "Herb-Quality relationship": "has_quality",
        "Herb-Kalp relationship": "used_in_compound",
        "Compound-Herb relationship": "contains_herb",
        "Compound-Treats relationship": "treats",
        "Disease-Herb-Symptom": "treated_by",
        "Lakshan-Prakruti-Ras-Dhatu relation": "associated_with",
    }
    return mapping.get(sheet_name, "related_to")


def _pick(row: list[object], index: int) -> str:
    if index >= len(row):
        return ""
    return _clean_text(row[index])


@dataclass
class SheetStats:
    sheet: str
    rows_seen: int = 0
    triples: int = 0
    skipped: int = 0


def _make_triple(subject: str, relation: str, obj: str, source: str, subject_type: str, object_type: str) -> Triple:
    return Triple(
        subject=subject,
        relation=relation,
        object=obj,
        source_document=source,
        subject_type=subject_type,
        object_type=object_type,
    )


def _load_sheet_triples(sheet_name: str, rows: list[list[object]]) -> tuple[list[Triple], SheetStats]:
    stats = SheetStats(sheet=sheet_name)
    triples: list[Triple] = []

    for row in rows[1:]:
        stats.rows_seen += 1
        cleaned = [_clean_text(cell) for cell in row]
        if not any(cleaned):
            stats.skipped += 1
            continue

        source = sheet_name

        if sheet_name == "Disease-Herb-Symptom":
            disease = _pick(cleaned, 0)
            relation = _sheet_relation(sheet_name, _pick(cleaned, 1))
            obj = _pick(cleaned, 2)
            if not disease or not obj:
                stats.skipped += 1
                continue
            triples.append(_make_triple(disease, relation, obj, source, "Disease", _infer_object_type(sheet_name, cleaned, obj)))
            stats.triples += 1
            continue

        if sheet_name == "Herb-Group relationship":
            herb = _pick(cleaned, 0)
            group = _pick(cleaned, 3)
            if not herb or not group:
                stats.skipped += 1
                continue
            triples.append(_make_triple(herb, "belongs_to_group", group, source, "Herb", "Group"))
            stats.triples += 1
            continue

        if sheet_name == "Herb-AlternateHerb relationship":
            herb = _pick(cleaned, 0)
            alternate = _pick(cleaned, 1)
            if not herb or not alternate:
                stats.skipped += 1
                continue
            triples.append(_make_triple(herb, "alternate_of", alternate, source, "Herb", "Herb"))
            stats.triples += 1
            continue

        if sheet_name == "Herb-Quality relationship":
            herb = _pick(cleaned, 0)
            quality = _pick(cleaned, 1)
            if not herb or not quality:
                stats.skipped += 1
                continue
            triples.append(_make_triple(herb, "has_quality", quality, source, "Herb", "Quality"))
            stats.triples += 1
            continue

        if sheet_name == "Herb-Kalp relationship":
            herb = _pick(cleaned, 0)
            compound = _pick(cleaned, 1)
            if not herb or not compound:
                stats.skipped += 1
                continue
            triples.append(_make_triple(herb, "used_in_compound", compound, source, "Herb", "Compound"))
            stats.triples += 1
            continue

        if sheet_name == "Compound-Herb relationship":
            compound = _pick(cleaned, 1)
            herb = _pick(cleaned, 2)
            if not compound or not herb:
                stats.skipped += 1
                continue
            triples.append(_make_triple(compound, "contains_herb", herb, source, "Compound", "Herb"))
            stats.triples += 1
            continue

        if sheet_name == "Compound-Treats relationship":
            compound = _pick(cleaned, 0)
            target = _pick(cleaned, 1)
            target_type = _infer_object_type(sheet_name, cleaned, target)
            if not compound or not target:
                stats.skipped += 1
                continue
            triples.append(_make_triple(compound, "treats", target, source, "Compound", target_type))
            stats.triples += 1
            continue

        if sheet_name == "Lakshan-Prakruti-Ras-Dhatu relation":
            subject = _pick(cleaned, 2)
            parameter = _pick(cleaned, 3)
            lakshan = _pick(cleaned, 6)
            if not subject or not lakshan:
                stats.skipped += 1
                continue
            relation = f"has_{_normalize_key(parameter).replace(' ', '_') or 'property'}"
            subject_type = _infer_entity_type(parameter)
            triples.append(_make_triple(subject, relation, lakshan, source, subject_type, "Property"))
            stats.triples += 1
            continue

        non_empty = [value for value in cleaned if value]
        if len(non_empty) < 2:
            stats.skipped += 1
            continue
        subject, obj = non_empty[0], non_empty[1]
        relation = _sheet_relation(sheet_name, None)
        triples.append(
            _make_triple(
                subject,
                relation,
                obj,
                source,
                _infer_entity_type(subject),
                _infer_entity_type(obj),
            )
        )
        stats.triples += 1

    return triples, stats


def _load_workbook_triples(workbook_path: Path) -> tuple[list[Triple], list[SheetStats]]:
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    all_triples: list[Triple] = []
    all_stats: list[SheetStats] = []

    for sheet_name in workbook.sheetnames:
        worksheet = workbook[sheet_name]
        rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
        if not rows:
            continue
        sheet_triples, stats = _load_sheet_triples(sheet_name, rows)
        all_triples.extend(sheet_triples)
        all_stats.append(stats)

    return all_triples, all_stats


def _print_summary(stats: list[SheetStats], triple_count: int, inserted: int | None) -> None:
    print("\nAyurKOSH load summary")
    for stat in stats:
        print(f"  {stat.sheet}: rows={stat.rows_seen} triples={stat.triples} skipped={stat.skipped}")
    print(f"  Total triples parsed: {triple_count}")
    if inserted is not None:
        print(f"  Total triples inserted: {inserted}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the AyurKOSH workbook into Neo4j")
    parser.add_argument("--workbook", type=Path, default=DEFAULT_WORKBOOK, help="Path to the AyurKOSH Excel workbook")
    parser.add_argument("--uri", default="bolt://localhost:7687", help="Neo4j Bolt URI")
    parser.add_argument("--user", default="neo4j", help="Neo4j username")
    parser.add_argument("--password", default="rasacare", help="Neo4j password")
    parser.add_argument("--batch-size", type=int, default=250, help="Neo4j insert batch size")
    parser.add_argument("--dry-run", action="store_true", help="Parse workbook without writing to Neo4j")
    parser.add_argument("--clear", action="store_true", help="Clear the database before loading")
    args = parser.parse_args()

    if not args.workbook.exists():
        raise FileNotFoundError(f"AyurKOSH workbook not found: {args.workbook}")

    triples, stats = _load_workbook_triples(args.workbook)
    if not triples:
        _print_summary(stats, 0, 0 if not args.dry_run else None)
        print("No triples were parsed from the workbook.")
        return

    if args.dry_run:
        _print_summary(stats, len(triples), None)
        print("Dry run requested; nothing was written to Neo4j.")
        return

    driver = GraphDatabase.driver(args.uri, auth=(args.user, args.password), connection_timeout=10)
    try:
        driver.verify_connectivity()
    except ServiceUnavailable as exc:
        _print_summary(stats, len(triples), None)
        raise SystemExit(f"Failed to connect to Neo4j at {args.uri}: {exc}")

    try:
        ensure_neo4j_schema(args.uri, args.user, args.password)
        if args.clear:
            with driver.session() as session:
                session.run("MATCH (n) DETACH DELETE n")

        inserted = write_to_neo4j(args.uri, args.user, args.password, triples, batch_size=max(1, args.batch_size))
        _print_summary(stats, len(triples), inserted)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
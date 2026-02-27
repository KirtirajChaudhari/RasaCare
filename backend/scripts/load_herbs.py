import argparse
import asyncio
import json
import logging
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import func, select

from app.database_async import AsyncSessionLocal
from app.models.herb import Herb


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("load_herbs")


def to_text_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if isinstance(item, str) and item.strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def to_optional_string(value) -> str | None:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned or None
    return None


def to_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


def parse_herb_payload(record: dict) -> dict | None:
    name = to_optional_string(record.get("name"))
    if not name:
        return None

    return {
        "name": name,
        "link": to_optional_string(record.get("link")),
        "preview": to_optional_string(record.get("preview")),
        "pacify": to_text_list(record.get("pacify")),
        "aggravate": to_text_list(record.get("aggravate")),
        "tridosha": to_bool(record.get("tridosha")),
        "rasa": to_text_list(record.get("rasa")),
        "guna": to_text_list(record.get("guna")),
        "virya": to_optional_string(record.get("virya")),
        "vipaka": to_optional_string(record.get("vipaka")),
        "prabhav": to_text_list(record.get("prabhav")),
    }


BATCH_SIZE = 25


async def load_herbs(json_path: Path) -> None:
    if not json_path.exists():
        raise FileNotFoundError(f"Herbs JSON file not found: {json_path}")

    with json_path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("Expected herb JSON to contain a top-level list")

    inserted = 0
    skipped = 0
    failed = 0

    async with AsyncSessionLocal() as session:
        existing_names_result = await session.execute(select(func.lower(Herb.name)))
        existing_names = {name for name in existing_names_result.scalars().all() if name}

        seen_in_file: set[str] = set()
        batch: list[Herb] = []
        total = len(records)

        for index, record in enumerate(records, start=1):
            payload = parse_herb_payload(record)
            if not payload:
                failed += 1
                logger.error("[%s/%s] Missing/invalid herb name. Record skipped.", index, total)
                continue

            normalized_name = payload["name"].lower()
            if normalized_name in existing_names or normalized_name in seen_in_file:
                skipped += 1
                continue

            batch.append(Herb(**payload))
            seen_in_file.add(normalized_name)

            if len(batch) >= BATCH_SIZE or index == total:
                try:
                    session.add_all(batch)
                    await session.commit()
                    inserted += len(batch)
                    existing_names.update(h.name.lower() for h in batch)
                except Exception as exc:
                    await session.rollback()
                    failed += len(batch)
                    logger.error("Batch commit failed near record %s: %s", index, exc)
                batch = []

                logger.info("[%s/%s] Progress: inserted=%s skipped=%s failed=%s",
                            index, total, inserted, skipped, failed)

        # flush any remaining records in the last partial batch
        if batch:
            try:
                session.add_all(batch)
                await session.commit()
                inserted += len(batch)
            except Exception as exc:
                await session.rollback()
                failed += len(batch)
                logger.error("Final batch commit failed: %s", exc)

    print("Herbs load summary")
    print(f"inserted: {inserted}")
    print(f"skipped: {skipped}")
    print(f"failed: {failed}")


def default_herbs_json_path() -> Path:
    """Prefer merged herbs dump if present, otherwise fall back to the bundled base list."""
    root = Path(__file__).resolve().parents[2]
    candidates = [
        Path(__file__).resolve().parents[1] / "data" / "herbs_merged.json",
        root / "herb-database-main" / "herb.json",
        root / "Dataset" / "herb-database-main" / "herb-database-main" / "herb.json",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[1]


async def run() -> None:
    parser = argparse.ArgumentParser(description="Load herbs into Supabase PostgreSQL")
    parser.add_argument("--file", type=str, default=str(default_herbs_json_path()), help="Path to herbs JSON file")
    args = parser.parse_args()
    await load_herbs(Path(args.file))


if __name__ == "__main__":
    asyncio.run(run())
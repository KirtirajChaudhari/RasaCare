import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Iterable

BASE_FIELDS = {
    "name": None,
    "link": None,
    "preview": None,
    "pacify": [],
    "aggravate": [],
    "tridosha": False,
    "rasa": [],
    "guna": [],
    "virya": None,
    "vipaka": None,
    "prabhav": [],
}

STOPWORDS = {
    "about",
    "action",
    "actions",
    "adjust",
    "adults",
    "ayurveda",
    "ayurvedic",
    "best",
    "benefits",
    "blog",
    "category",
    "details",
    "for",
    "guide",
    "health",
    "herb",
    "herbs",
    "info",
    "in",
    "of",
    "overview",
    "page",
    "product",
    "products",
    "results",
    "sleep",
    "supplements",
    "tag",
    "the",
    "top",
    "web",
    "with",
}

BLOCKLIST = {
    "2 tsp",
    "tsp",
    "tsp.",
    "sleep apnea",
    "sleep apnea symptoms",
    "adaptogenic",
    "adaptogens",
    "adaptogenic herbs of ayurveda",
    "adaptogens natural tonic nervine",
}


def normalize_name(raw: str) -> str:
    cleaned = raw.replace("_", " ").replace("-", " ")
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.strip(" ,.;:()[]{}\"'\n\t")
    if not cleaned:
        return ""
    return cleaned.title()


def ensure_fields(record: dict) -> dict:
    merged = {**BASE_FIELDS}
    merged.update(record)
    merged["pacify"] = list(record.get("pacify", []) or [])
    merged["aggravate"] = list(record.get("aggravate", []) or [])
    merged["rasa"] = list(record.get("rasa", []) or [])
    merged["guna"] = list(record.get("guna", []) or [])
    merged["prabhav"] = list(record.get("prabhav", []) or [])
    return merged


def load_primary_sources(paths: Iterable[Path]) -> dict[str, dict]:
    records: dict[str, dict] = {}
    for path in paths:
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # pragma: no cover - defensive
            print(f"Skipping {path}: {exc}")
            continue
        if not isinstance(data, list):
            continue
        for item in data:
            if not isinstance(item, dict):
                continue
            name = normalize_name(str(item.get("name", "")))
            if not name:
                continue
            key = name.lower()
            if key in records:
                continue
            records[key] = ensure_fields({**item, "name": name})
    return records


def add_name(records: dict[str, dict], name: str) -> bool:
    normalized = normalize_name(name)
    if not normalized:
        return False
    lowered = normalized.lower()
    if lowered in STOPWORDS or lowered in BLOCKLIST:
        return False
    if any(char.isdigit() for char in normalized):
        return False
    key = normalized.lower()
    if key in records:
        return False
    records[key] = ensure_fields({"name": normalized})
    return True


def split_candidates(value: str) -> list[str]:
    parts = re.split(r"[,/]| and |;|\|", value)
    return [normalize_name(p) for p in parts if normalize_name(p)]


def gather_from_ayurgenix(records: dict[str, dict], base_dir: Path) -> int:
    csv_path = base_dir / "Dataset" / "AyurGenixAI_Dataset" / "AyurGenixAI_Dataset_2_csv.csv"
    if not csv_path.exists():
        return 0
    inserted = 0
    with csv_path.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            for column in ("Ayurvedic Herbs", "Herbal/Alternative Remedies", "Formulation"):
                raw = row.get(column)
                if not raw:
                    continue
                for candidate in split_candidates(raw):
                    if add_name(records, candidate):
                        inserted += 1
    return inserted


def gather_from_filenames(records: dict[str, dict], base_dir: Path) -> int:
    inserted = 0
    for path in base_dir.rglob("*herb*.*"):
        stem = path.stem
        hyphenated = re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)+", stem)
        tokens = re.split(r"[^A-Za-z]+", stem)
        candidates = set()
        for chunk in hyphenated:
            candidate = normalize_name(chunk)
            if candidate.lower() in STOPWORDS or candidate.lower() in BLOCKLIST:
                continue
            if any(char.isdigit() for char in candidate):
                continue
            candidates.add(candidate)
        for token in tokens:
            if len(token) < 3:
                continue
            lowered = token.lower()
            if lowered in STOPWORDS:
                continue
            if lowered in BLOCKLIST:
                continue
            candidates.add(normalize_name(token))
        for candidate in candidates:
            if add_name(records, candidate):
                inserted += 1
    return inserted


def write_output(records: dict[str, dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sorted_records = sorted(records.values(), key=lambda r: r["name"].lower())
    output_path.write_text(json.dumps(sorted_records, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_all(output_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    primary_paths = [
        root / "herb-database-main" / "herb.json",
        root / "Dataset" / "herb-database-main" / "herb-database-main" / "herb.json",
    ]
    records = load_primary_sources(primary_paths)
    base_count = len(records)

    added_from_csv = gather_from_ayurgenix(records, root)
    added_from_files = gather_from_filenames(records, root / "Dataset")

    write_output(records, output_path)

    print("Herb merge summary")
    print(f"base records: {base_count}")
    print(f"added from AyurGenix dataset: {added_from_csv}")
    print(f"added from file names: {added_from_files}")
    print(f"total unique herbs: {len(records)}")
    print(f"output: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge herbs across datasets into one JSON list")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "herbs_merged.json",
        help="Output JSON path",
    )
    args = parser.parse_args()
    merge_all(args.output)


if __name__ == "__main__":
    main()

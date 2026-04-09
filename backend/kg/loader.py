from __future__ import annotations

from pathlib import Path


def load_txt_files(directory_path: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for file_path in sorted(directory_path.rglob("*.txt")):
        try:
            text = file_path.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            print(f"[WARN] Could not read {file_path}: {exc}")
            continue
        records.append({"source": file_path.name, "text": text})
    return records

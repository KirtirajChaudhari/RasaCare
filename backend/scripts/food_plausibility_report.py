"""List every implausible row in the seed files that feed the `foods` table (AUDIT.md D3).

Usage:  python backend/scripts/food_plausibility_report.py
Writes: docs/talk-audit/food_plausibility_failures.csv
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.services.diet.nutrition_checks import row_failures  # noqa: E402

# (label, path, column map). Column map: our key -> CSV column.
SOURCES = [
    ("IFCT2017", BACKEND / "data" / "ifct2017_foods.csv",
     dict(name="name", category="food_category", kcal="energy_kcal", protein="protein_g", carbs="carbs_g", fat="fat_g")),
    ("INDB", BACKEND / "data" / "INDB.csv",
     dict(name="food_name", category=None, kcal="energy_kcal", protein="protein_g", carbs="carb_g", fat="fat_g")),
    ("foods_enriched", BACKEND / "data" / "foods_enriched.csv",
     dict(name="name", category="category", kcal="calories", protein="protein", carbs="carbs", fat="fats")),
    ("ayurvedic_food_dishes_dataset_large", ROOT / "Dataset" / "ayurvedic_food_dishes_dataset_large.csv",
     dict(name="Food_Item", category=None, kcal="Calories", protein="Protein_g", carbs="Carbs_g", fat="Fat_g")),
]


def _num(v: str | None) -> float:
    try:
        return float(v) if v not in (None, "") else 0.0
    except ValueError:
        return 0.0


def load_seed_rows() -> list[dict]:
    rows: list[dict] = []
    for label, path, cols in SOURCES:
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as fh:
            for line_no, r in enumerate(csv.DictReader(fh), start=2):
                rows.append({
                    "source": label,
                    "line": line_no,
                    "name": (r.get(cols["name"]) or "").strip(),
                    "category": r.get(cols["category"]) if cols["category"] else None,
                    **{k: _num(r.get(cols[k])) for k in ("kcal", "protein", "carbs", "fat")},
                })
    return rows


def failing_rows(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        reasons = row_failures(r)
        if reasons:
            out.append({**r, "reasons": "; ".join(reasons)})
    return out


def main() -> None:
    rows = load_seed_rows()
    bad = failing_rows(rows)
    dest = ROOT / "docs" / "talk-audit" / "food_plausibility_failures.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["source", "line", "name", "category", "kcal", "protein", "carbs", "fat", "reasons"])
        w.writeheader()
        w.writerows(bad)
    by_source: dict[str, list[int]] = {}
    for r in rows:
        by_source.setdefault(r["source"], [0, 0])[0] += 1
    for r in bad:
        by_source[r["source"]][1] += 1
    for src, (total, failed) in by_source.items():
        print(f"{src:40s} {failed:5d} / {total:5d} rows fail")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()

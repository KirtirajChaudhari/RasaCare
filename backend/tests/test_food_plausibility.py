"""D3: plausibility of food nutrient rows (Atwater ±15 %, kcal/100 g bounds, protein ≤ 100 g/100 g,
condiment portions). Failing seed rows are listed in docs/talk-audit/food_plausibility_failures.csv."""
import importlib.util
from pathlib import Path

import pytest

from app.services.diet.nutrition_checks import CONDIMENT_MAX_PORTION_G, atwater_ok, row_failures
from app.services.diet.optimizer import get_category_group, get_serving_grams

_spec = importlib.util.spec_from_file_location(
    "food_plausibility_report", Path(__file__).resolve().parents[1] / "scripts" / "food_plausibility_report.py"
)
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)


def test_atwater_check():
    assert atwater_ok(356.4, 7.94, 78.24, 0.52)          # IFCT A015 rice, raw, milled
    assert not atwater_ok(327, 33.73, 78.83, 18.64)       # synthetic "Beetroot" row: 327 stated vs 618
    assert atwater_ok(313, 9.36, 27.77, 21.92)            # synthetic "Jeera Rice" is self-consistent but
    assert atwater_ok(0, 0, 0, 0)                         # 313 kcal/100 g is ~2.4x cooked rice


def test_screenshot_rows_are_flagged():
    beetroot = {"name": "Beetroot", "category": "vegetable", "kcal": 327, "protein": 33.73, "carbs": 78.83, "fat": 18.64}
    reasons = row_failures(beetroot)
    assert any(r.startswith("atwater") for r in reasons)
    assert any("outside" in r for r in reasons)
    assert row_failures({"name": "x", "category": None, "kcal": 400, "protein": 120, "carbs": 0, "fat": 0})


def test_seed_scan_finds_the_synthetic_dataset():
    rows = report.load_seed_rows()
    bad = report.failing_rows(rows)
    synthetic = [r for r in rows if r["source"] == "ayurvedic_food_dishes_dataset_large"]
    synthetic_bad = [r for r in bad if r["source"] == "ayurvedic_food_dishes_dataset_large"]
    assert synthetic, "synthetic dataset present in repo"
    assert len(synthetic_bad) / len(synthetic) > 0.5
    assert any(r["name"] == "Beetroot" and r["kcal"] == 327 for r in synthetic_bad)


def test_condiments_are_portioned_small():
    rows = report.load_seed_rows()
    spices = [r for r in rows if r["name"] and r["category"] and any(k in r["category"].lower() for k in ("spice", "condiment"))]
    portions = {(r["source"], r["name"]): get_serving_grams(r["name"], get_category_group(r["category"], r["name"])) for r in spices}
    too_big = {k: g for k, g in portions.items() if g > CONDIMENT_MAX_PORTION_G}
    assert too_big == {}
    assert get_category_group("spice", "Cardamom, black") == "CONDIMENT"   # IFCT's lowercase category


def _live_foods():
    try:
        from sqlalchemy import create_engine, text
        from app.core.config import settings

        engine = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 5})
        with engine.connect() as conn:
            return [dict(r._mapping) for r in conn.execute(
                text("SELECT name, category, calories AS kcal, protein, carbs, fats AS fat FROM foods")
            )]
    except Exception as exc:  # paused project, no network, no credentials
        pytest.skip(f"foods table unreachable: {exc.__class__.__name__}")


@pytest.mark.live
def test_live_foods_table_is_plausible():
    failures = [(r["name"], row_failures(r)) for r in _live_foods()]
    failures = [f for f in failures if f[1]]
    assert failures == [], "\n".join(f"{n}: {'; '.join(rs)}" for n, rs in failures)

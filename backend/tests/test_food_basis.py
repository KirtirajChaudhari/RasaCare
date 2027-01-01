"""The dry-to-cooked calorie factor applies only to foods data/food_basis.csv marks raw."""
import csv
from pathlib import Path

import pytest

from app.services.diet.optimizer import _dry_cooked_factor, get_serving_grams

with (Path(__file__).resolve().parents[1] / "data" / "food_basis.csv").open(encoding="utf-8", newline="") as f:
    ROWS = list(csv.DictReader(f))


def test_file_is_well_formed():
    names = [r["name"].strip().casefold() for r in ROWS]
    assert len(names) == len(set(names))
    assert {r["nutrient_basis"] for r in ROWS} == {"raw", "cooked", ""}
    assert all(r["evidence"] for r in ROWS if r["nutrient_basis"])


def test_cooked_and_unknown_rows_are_never_scaled():
    assert [r["name"] for r in ROWS if r["nutrient_basis"] != "raw" and _dry_cooked_factor(r["name"]) != 1.0] == []


@pytest.mark.parametrize("name, kcal_per_100g, serving_kcal", [
    ("Jowar Roti", 290, 174),
    ("barley", 123, 148),
    ("quinoa", 120, 144),
])
def test_cooked_grain_prints_its_stored_calories(name, kcal_per_100g, serving_kcal):
    assert round(kcal_per_100g * get_serving_grams(name, "PRIMARY") / 100 * _dry_cooked_factor(name)) == serving_kcal


@pytest.mark.parametrize("name, factor", [
    ("wheat", 0.35), ("oats", 0.27), ("corn", 0.40), ("Jowar (Sorghum)", 0.35), ("Bajra", 0.35), ("Farro", 0.40),
])
def test_raw_grain_keeps_its_factor(name, factor):
    assert _dry_cooked_factor(name) == factor


@pytest.mark.parametrize("name, kcal_per_100g, serving_kcal", [
    ("Chickpeas", 378, 204),          # was 453
    ("Moong Dal (Split)", 105, 158),  # cooked: 150 g serving, unscaled
    ("Green Gram (Whole)", 347, 125),
    ("basmati rice", 348, 188),
    ("Foxtail Millet (Kangni)", 351, 131),
    ("buckwheat", 343, 111),
    ("Amaranth (Rajgira)", 371, 120),
    ("Couscous", 376, 135),
])
def test_pulses_rice_and_grains(name, kcal_per_100g, serving_kcal):
    assert round(kcal_per_100g * get_serving_grams(name, "PROTEIN") / 100 * _dry_cooked_factor(name)) == serving_kcal


def test_factors_are_on_raw_rows_and_cited():
    for r in ROWS:
        if r["cooked_factor"]:
            assert r["nutrient_basis"] == "raw" and 0 < float(r["cooked_factor"]) < 1, r["name"]
            assert "factor: USDA SR" in r["evidence"], r["name"]


def test_name_not_in_file_is_unknown_so_not_scaled():
    assert _dry_cooked_factor("Wheat Halwa") == 1.0

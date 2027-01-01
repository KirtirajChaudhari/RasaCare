"""D1: food-name lookups match whole words, not substrings.

Substring matching gave "Classic club sandwich" the 200 g lassi serving, "Wheatgrass Juice" the dry-wheat
calorie factor, "Cornflakes" the dry-corn factor and put "Eggplant" in the PROTEIN group via "egg".
"""
from app.services.diet.optimizer import (
    _DRY_TO_COOKED_FACTOR,
    _FOOD_SERVING_GRAMS,
    _GROUP_SERVING_GRAMS,
    _dry_cooked_factor,
    _lookup_by_name,
    get_category_group,
    get_serving_grams,
)

DISH = "Dish"


def test_substring_collisions_no_longer_match():
    assert get_serving_grams("Classic club sandwich", "OTHER") == _GROUP_SERVING_GRAMS.get("OTHER", 100.0)
    assert _dry_cooked_factor("Wheatgrass Juice") == 1.0
    assert _dry_cooked_factor("Cornflakes") == 1.0
    assert get_category_group(DISH, "Eggplant Curry") == "VEGETABLE"


def test_whole_words_and_plurals_still_match():
    assert get_serving_grams("Lassi", "PROTEIN") == _FOOD_SERVING_GRAMS["lassi"]
    assert get_serving_grams("Sweet Lassi", "PROTEIN") == _FOOD_SERVING_GRAMS["lassi"]
    if "wheat" in _DRY_TO_COOKED_FACTOR:
        assert _lookup_by_name(_DRY_TO_COOKED_FACTOR, "Whole Wheat") == _DRY_TO_COOKED_FACTOR["wheat"]
    assert get_category_group(DISH, "Boiled Eggs") == "PROTEIN"
    assert get_category_group(DISH, "Jeera Rice") == "PRIMARY"

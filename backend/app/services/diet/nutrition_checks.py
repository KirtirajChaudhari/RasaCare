"""Plausibility checks for food nutrient rows and plan totals (AUDIT.md D2, D3).

Display and data-quality only: nothing here changes which foods are selected or how they score.
"""

from __future__ import annotations

ATWATER_TOLERANCE = 0.15  # ±15 % of stated kcal
CONDIMENT_MAX_PORTION_G = 15.0

# kcal per 100 g. Keyed by lowercase keywords found in a row's category; first match wins.
# ponytail: keyword buckets, not a food ontology; tighten per category when a clean category field exists.
_KCAL_BOUNDS: list[tuple[tuple[str, ...], tuple[float, float]]] = [
    (("oil", "fat", "ghee", "butter"), (500, 900)),
    (("nut", "seed"), (20, 720)),          # IFCT files beetroot under nut_seed; widen the floor
    (("spice", "condiment", "herb"), (20, 650)),
    (("vegetable", "leafy", "green"), (5, 150)),
    (("fruit",), (10, 350)),               # includes dried fruit
    (("cereal", "grain", "millet"), (50, 420)),
    (("legume", "pulse", "dal"), (50, 420)),
    (("dairy", "milk"), (20, 450)),
    (("sugar", "sweet"), (100, 600)),
]
_DEFAULT_BOUNDS = (0.0, 900.0)


def atwater_kcal(protein: float, carbs: float, fat: float) -> float:
    return 4.0 * protein + 4.0 * carbs + 9.0 * fat


def atwater_ok(kcal: float, protein: float, carbs: float, fat: float, tol: float = ATWATER_TOLERANCE) -> bool:
    """Stated kcal agrees with 4P + 4C + 9F within ±tol of the stated value."""
    predicted = atwater_kcal(protein, carbs, fat)
    if kcal <= 0:
        return predicted <= 1.0
    return abs(predicted - kcal) <= tol * kcal


def kcal_bounds(category: str | None) -> tuple[float, float]:
    c = (category or "").lower()
    for keywords, bounds in _KCAL_BOUNDS:
        if any(k in c for k in keywords):
            return bounds
    return _DEFAULT_BOUNDS


def row_failures(row: dict) -> list[str]:
    """Reasons a per-100 g food row is implausible. Empty list = plausible."""
    kcal = float(row.get("kcal") or 0)
    p, c, f = (float(row.get(k) or 0) for k in ("protein", "carbs", "fat"))
    reasons: list[str] = []
    if not atwater_ok(kcal, p, c, f):
        reasons.append(f"atwater: stated {kcal:.0f} vs 4P+4C+9F {atwater_kcal(p, c, f):.0f}")
    lo, hi = kcal_bounds(row.get("category"))
    if not lo <= kcal <= hi:
        reasons.append(f"kcal/100g {kcal:.0f} outside {lo:.0f}-{hi:.0f} for '{row.get('category')}'")
    if p > 100:
        reasons.append(f"protein {p:.1f} g/100 g > 100")
    if p + c + f > 105:
        reasons.append(f"macros sum {p + c + f:.0f} g/100 g > 100")
    return reasons


def annotate_atwater(entity: dict, kcal_key: str, macros_key: str) -> dict:
    """Attach an Atwater check to an item/meal/day dict carrying kcal and a macros dict."""
    m = entity.get(macros_key) or {}
    kcal = float(entity.get(kcal_key) or 0)
    p, c, f = (float(m.get(k) or 0) for k in ("protein", "carbs", "fats"))
    entity["atwater_kcal"] = round(atwater_kcal(p, c, f), 1)
    entity["atwater_ok"] = atwater_ok(kcal, p, c, f)
    return entity

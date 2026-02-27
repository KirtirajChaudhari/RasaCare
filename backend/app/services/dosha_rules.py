from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class DoshaFoodRule:
    dosha: str
    category: str
    item: str
    effect: str


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "dosha_food_rules.csv"


def _normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


@lru_cache(maxsize=1)
def load_dosha_food_rules() -> list[DoshaFoodRule]:
    if not DATA_PATH.exists():
        return []

    rules: list[DoshaFoodRule] = []
    with DATA_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dosha = (row.get("Dosha") or "").strip().title()
            category = (row.get("Category") or "").strip()
            item = _normalize(row.get("Item") or "")
            effect = (row.get("Effect") or "").strip().title()
            if not dosha or not item or effect not in {"Pacifies", "Aggravates", "Neutral", "Moderate"}:
                continue
            rules.append(DoshaFoodRule(dosha=dosha, category=category, item=item, effect=effect))
    return rules


class DoshaRulesEngine:
    def __init__(self) -> None:
        self.rules = load_dosha_food_rules()

    def effect_for_food(self, food_name: str, doshas: list[str]) -> str | None:
        name = _normalize(food_name)
        if not name:
            return None

        candidates = [r for r in self.rules if r.dosha in doshas and (r.item == name or r.item in name or name in r.item)]
        if not candidates:
            return None

        # Priority keeps safety first.
        for effect in ("Aggravates", "Pacifies", "Moderate", "Neutral"):
            if any(c.effect == effect for c in candidates):
                return effect
        return None

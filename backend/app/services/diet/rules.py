"""
rules.py — Layer 2: Rule Engines
==================================
All rule engines return ConstraintResult objects.
Structured warnings replace silent relaxations.

Engines:
  - DoshaRuleEngine   — wraps DoshaRulesEngine (CSV-backed)
  - ViruddhaEngine    — Viruddha Ahara (incompatible food pairs)
  - PathyaEngine      — wraps PathyaApathyaEngine (wholesome/unwholesome)
  - KGRuleEngine      — wraps KGService (Neo4j, soft-fail)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.models.food import Food
from app.services.dosha_rules import DoshaRulesEngine
from app.services.pathya_apathya import PathyaApathyaEngine

logger = logging.getLogger(__name__)

# Optional KG import — never blocks generation
try:
    from app.services.kg_service import KGService, KGWarning
    _KG_AVAILABLE = True
except Exception:
    _KG_AVAILABLE = False


# ---------------------------------------------------------------------------
# Shared value objects
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Warning:
    """Structured constraint/compatibility warning — never silently swallowed."""
    type: str        # e.g. "viruddha_pair", "dosha_aggravation", "kg_conflict"
    severity: str    # "low" | "medium" | "high" | "critical"
    message: str
    food: str | None = None


# KG soft-fail is surfaced instead of silently scoring the KG signal as 0.
KG_UNAVAILABLE_WARNING = Warning(
    type="kg_unavailable",
    severity="low",
    message="KG unavailable — signal skipped",
)


@dataclass
class ConstraintResult:
    """Result from a single rule engine check on one food item."""
    score_delta: float          # Signed score modifier in range roughly [-2, +2]
    hard_violation: bool        # True → consider excluding from meal
    warning: Warning | None = None


# ---------------------------------------------------------------------------
# Dosha Rule Engine
# ---------------------------------------------------------------------------

class DoshaRuleEngine:
    """
    Wraps DoshaRulesEngine (CSV-backed + Database).
    Returns effect strings AND ConstraintResult for composable scoring.
    """

    EFFECT_DELTA: dict[str, float] = {
        "Pacifies":   1.5,
        "Moderate":   0.3,
        "Neutral":    0.0,
        "Aggravates": -2.0,
    }

    def __init__(self, db_session=None) -> None:
        self._engine = DoshaRulesEngine(db_session=db_session)

    def effect_for_food(self, food_name: str, doshas: list[str]) -> str | None:
        return self._engine.effect_for_food(food_name, doshas)

    def check(self, food: Food, doshas: list[str]) -> ConstraintResult:
        effect = self._engine.effect_for_food(food.name, doshas)
        delta = self.EFFECT_DELTA.get(effect or "Neutral", 0.0)
        is_violation = effect == "Aggravates"
        warning = None
        if is_violation:
            warning = Warning(
                type="dosha_aggravation",
                severity="high",
                message=(
                    f"'{food.name}' aggravates {'/'.join(doshas)}. "
                    "Included only if no alternatives meet structural constraints."
                ),
                food=food.name,
            )
        return ConstraintResult(score_delta=delta, hard_violation=is_violation, warning=warning)


# ---------------------------------------------------------------------------
# Viruddha Ahara Engine
# ---------------------------------------------------------------------------

class ViruddhaEngine:
    """
    Detects Viruddha Ahara (incompatible food combinations).
    Single-food intrinsic risk + pairwise meal-level checks.
    """

    INCOMPATIBLE_PAIRS: list[frozenset[str]] = [
        frozenset({"milk", "fish"}),
        frozenset({"milk", "salt"}),
        frozenset({"milk", "sour_fruits"}),
        frozenset({"honey", "ghee"}),
        frozenset({"honey", "radish"}),
        frozenset({"yogurt", "hot_drinks"}),
        frozenset({"eggs", "milk"}),
        frozenset({"nightshades", "milk"}),
        frozenset({"banana", "milk"}),
        frozenset({"lemon", "milk"}),
        frozenset({"melon", "milk"}),
    ]

    def intrinsic_risk_penalty(self, food_name: str) -> float:
        """
        How many incompatible pairs involve this food?
        More pair memberships → higher intrinsic risk.
        Returns a value in [-1, 0].
        """
        name = food_name.lower()
        hits = sum(1 for pair in self.INCOMPATIBLE_PAIRS if name in pair)
        return -min(hits / 3.0, 1.0)

    def pairwise_penalty(self, existing: list[Food], candidate: Food) -> float:
        """
        Check if adding *candidate* creates new incompatible pairs with *existing*.
        Returns total penalty from new violations.
        """
        if not existing:
            return 0.0
        names = {f.name.lower() for f in existing} | {candidate.name.lower()}
        violations = sum(1 for pair in self.INCOMPATIBLE_PAIRS if pair.issubset(names))
        return float(violations) * -0.8

    def check_meal(self, foods: list[Food]) -> list[Warning]:
        """Return structural warnings for all viruddha violations in a composed meal."""
        names = {f.name.lower() for f in foods}
        warnings: list[Warning] = []
        for pair in self.INCOMPATIBLE_PAIRS:
            if pair.issubset(names):
                pair_str = " + ".join(sorted(pair))
                warnings.append(Warning(
                    type="viruddha_pair",
                    severity="high",
                    message=f"Incompatible combination: {pair_str}",
                ))
        # Virya (potency) conflict
        viryas = [f.virya.lower() for f in foods if f.virya]
        if "hot" in viryas and "cold" in viryas:
            hot = ", ".join(f.name for f in foods if (f.virya or "").lower() == "hot")
            cold = ", ".join(f.name for f in foods if (f.virya or "").lower() == "cold")
            warnings.append(Warning(
                type="virya_conflict",
                severity="medium",
                message=f"Opposing potency in one meal: Hot virya ({hot}) with Cold virya ({cold}).",
            ))
        if "honey" in names:
            if "hot" in viryas:
                warnings.append(Warning(
                    type="honey_heat",
                    severity="high",
                    message="Honey should not be combined with heating foods.",
                    food="honey",
                ))
        return warnings

    def get_item_flags(self, food_names: list[str]) -> dict[str, list[str]]:
        """Return per-food viruddha flags for a composed meal."""
        lower_names = [n.lower() for n in food_names]
        name_set = set(lower_names)
        flags: dict[str, list[str]] = {n: [] for n in lower_names}
        for pair in self.INCOMPATIBLE_PAIRS:
            if pair.issubset(name_set):
                label = " + ".join(sorted(pair))
                for item in pair:
                    if item in flags:
                        flags[item].append(f"Viruddha with {label}")
        return flags


# ---------------------------------------------------------------------------
# Pathya-Apathya Engine
# ---------------------------------------------------------------------------

class PathyaEngine:
    """Wraps PathyaApathyaEngine — wholesome/unwholesome classification."""

    DELTA_MAP: dict[str, float] = {
        "Pathya":  0.25,
        "Apathya": -0.40,
    }

    def __init__(self) -> None:
        self._engine = PathyaApathyaEngine()

    def classify(self, food_name: str, doshas: list[str]) -> tuple[str | None, str | None]:
        cls, reason, _ = self._engine.classify_food(food_name, doshas)
        return cls, reason

    def check(self, food: Food, doshas: list[str]) -> ConstraintResult:
        cls, reason = self.classify(food.name, doshas)
        delta = self.DELTA_MAP.get(cls or "", 0.0)
        warning = None
        if cls == "Apathya":
            warning = Warning(
                type="apathya_food",
                severity="medium",
                message=(
                    f"'{food.name}' is Apathya (unwholesome) for "
                    f"{'/'.join(doshas)}: {reason or 'classical contraindication'}"
                ),
                food=food.name,
            )
        return ConstraintResult(
            score_delta=delta,
            hard_violation=False,   # Apathya is advisory, not strictly excluded
            warning=warning,
        )

    def score_adjustment(self, food_name: str, doshas: list[str]) -> float:
        return self._engine.score_adjustment(food_name, doshas)


# ---------------------------------------------------------------------------
# KG Rule Engine (soft-fail)
# ---------------------------------------------------------------------------

class KGRuleEngine:
    """
    Wraps KGService (Neo4j).  Never raises — KG unavailability returns
    zero contribution so generation continues unhindered.
    """

    def __init__(self) -> None:
        self._kg: KGService | None = None
        if _KG_AVAILABLE:
            try:
                self._kg = KGService()
            except Exception as exc:
                logger.warning("KG service unavailable: %s", exc)

    @property
    def available(self) -> bool:
        return self._kg is not None

    def score_food(self, food_name: str, prakriti: str) -> float:
        if not self._kg:
            return 0.0
        try:
            return self._kg.score_food(food_name, prakriti)
        except Exception:
            return 0.0

    def beneficial_foods(self, prakriti: str) -> set[str]:
        """Lowercase names of foods that pacify/reduce dominant doshas."""
        if not self._kg:
            return set()
        names: set[str] = set()
        for dosha in _dosha_list(prakriti):
            for method in ("get_foods_pacifying_dosha", "get_foods_reducing_dosha"):
                try:
                    items = getattr(self._kg, method)(dosha)
                    names.update(n.lower() for n in items)
                except Exception:
                    pass
        return names

    def aggravating_foods(self, prakriti: str) -> set[str]:
        """Lowercase names of foods that aggravate dominant doshas."""
        if not self._kg:
            return set()
        names: set[str] = set()
        for dosha in _dosha_list(prakriti):
            try:
                items = self._kg.get_foods_aggravating_dosha(dosha)
                names.update(n.lower() for n in items)
            except Exception:
                pass
        return names

    def get_warnings(self, food_names: list[str], prakriti: str) -> list[Warning]:
        """Return structured warnings for a composed meal from the KG."""
        if not self._kg:
            return [KG_UNAVAILABLE_WARNING]
        try:
            raw: list[KGWarning] = self._kg.get_kg_warnings_for_foods(food_names, prakriti)
        except Exception as exc:
            logger.warning("KG warnings query failed: %s", exc)
            return [KG_UNAVAILABLE_WARNING]

        seen: set[tuple[str, str, str]] = set()
        warnings: list[Warning] = []
        for w in raw:
            key = (
                (w.food or "").lower(),
                (w.relation or "").lower(),
                (w.dosha or "").lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            severity_map = {
                "aggravates": "high",
                "increases": "medium",
                "pacifies": "low",
                "reduces": "low",
            }
            warnings.append(Warning(
                type="kg_conflict" if w.relation in ("aggravates", "increases") else "kg_info",
                severity=severity_map.get(w.relation or "", "low"),
                message=w.explanation,
                food=w.food,
            ))
        return warnings

    def explain_food_dosha(self, food_name: str, prakriti: str) -> dict[str, list[str]]:
        """Return per-dosha relation lists for a food."""
        if not self._kg:
            return {}
        effects: dict[str, list[str]] = {}
        for dosha in _dosha_list(prakriti):
            try:
                records = self._kg.explain_food_dosha(food_name, dosha)
            except Exception:
                records = []
            relations = sorted({str(r.get("relation", "")).strip() for r in records if r.get("relation")})
            if relations:
                effects[dosha] = relations
        return effects


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _dosha_list(prakriti: str) -> list[str]:
    """Extract dominant doshas from prakriti string."""
    value = (prakriti or "").lower()
    return [d for d in ("Vata", "Pitta", "Kapha") if d.lower() in value] or ["Vata", "Pitta", "Kapha"]

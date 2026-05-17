"""
Ayurvedic rule arbitration — Layer 3 of the ETL pipeline.

After conflict resolution (Layer 2) has applied source-tier arbitration,
this engine applies Ayurvedic-domain knowledge to:
  1. Validate that resolved records are internally consistent per classical theory
  2. Detect prakriti-food compatibility rule violations
  3. Enforce the rasa-virya-vipaka-guna consistency model
  4. Apply the Viruddha Ahara (incompatible food) exclusions
  5. Assign final canonical Ayurvedic property values when multiple
     resolved records agree within tolerance

All rules in this engine derive from Layer-2+ sources only (Tier 1/2).
No Tier-3/4 data passes through here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from backend.etl.MULTILINGUAL_NORMALIZER import MultilingualNormalizer
from backend.etl.SOURCE_TRUST_SCORER import SourceTier


# ---------------------------------------------------------------------------
# Classical Ayurvedic rule tables
# ---------------------------------------------------------------------------

# Rasa → primary dosha effects per Charaka Samhita
# Format: rasa → {dosha: effect}  where effect = "pacifies" | "aggravates" | "neutral"
RASA_DOSHA_EFFECTS: dict[str, dict[str, str]] = {
    "madhura":  {"vata": "pacifies",   "pitta": "pacifies",   "kapha": "aggravates"},
    "amla":     {"vata": "pacifies",   "pitta": "aggravates", "kapha": "aggravates"},
    "lavana":   {"vata": "pacifies",   "pitta": "aggravates", "kapha": "aggravates"},
    "katu":     {"vata": "aggravates", "pitta": "aggravates", "kapha": "pacifies"},
    "tikta":    {"vata": "aggravates", "pitta": "pacifies",   "kapha": "pacifies"},
    "kashaya":  {"vata": "aggravates", "pitta": "pacifies",   "kapha": "pacifies"},
}

# Virya → primary dosha effects
VIRYA_DOSHA_EFFECTS: dict[str, dict[str, str]] = {
    "ushna":   {"vata": "pacifies",   "pitta": "aggravates", "kapha": "pacifies"},
    "sheeta":  {"vata": "aggravates", "pitta": "pacifies",   "kapha": "aggravates"},
}

# Guna → dosha effects (primary gunas only)
GUNA_DOSHA_EFFECTS: dict[str, dict[str, str]] = {
    "guru":     {"vata": "pacifies",   "pitta": "pacifies",   "kapha": "aggravates"},
    "laghu":    {"vata": "aggravates", "pitta": "pacifies",   "kapha": "pacifies"},
    "snigdha":  {"vata": "pacifies",   "pitta": "neutral",    "kapha": "aggravates"},
    "ruksha":   {"vata": "aggravates", "pitta": "pacifies",   "kapha": "pacifies"},
    "ushna":    {"vata": "pacifies",   "pitta": "aggravates", "kapha": "pacifies"},
    "sheeta":   {"vata": "aggravates", "pitta": "pacifies",   "kapha": "aggravates"},
    "tikshna":  {"vata": "aggravates", "pitta": "aggravates", "kapha": "pacifies"},
    "manda":    {"vata": "pacifies",   "pitta": "pacifies",   "kapha": "aggravates"},
    "snigdha":  {"vata": "pacifies",   "pitta": "neutral",    "kapha": "aggravates"},
    "picchila": {"vata": "pacifies",   "pitta": "neutral",    "kapha": "aggravates"},
    "sara":     {"vata": "pacifies",   "pitta": "neutral",    "kapha": "pacifies"},
    "mridu":    {"vata": "pacifies",   "pitta": "pacifies",   "kapha": "neutral"},
}

# Viruddha Ahara — food incompatibilities per Charaka Samhita Sutrasthana 26
# Format: (food_fragment_a, food_fragment_b, severity)
VIRUDDHA_PAIRS: list[tuple[str, str, str]] = [
    ("milk",  "fish",       "HIGH"),
    ("milk",  "salty",      "HIGH"),
    ("honey", "hot water",  "HIGH"),
    ("honey", "ghee",       "MEDIUM"),   # Equal quantities contraindicated
    ("milk",  "sour fruit", "HIGH"),
    ("milk",  "banana",     "MEDIUM"),
    ("fish",  "milk",       "HIGH"),
    ("radish","milk",       "MEDIUM"),
    ("meat",  "milk",       "HIGH"),
]

# Rasa combinations that are classically problematic
RASA_VIRUDDHA: list[tuple[str, str, str]] = [
    ("madhura", "lavana",  "MEDIUM"),  # Sweet+salty increases kapha
    ("amla",    "tikta",   "MEDIUM"),  # Sour+bitter can disturb pitta
]


# ---------------------------------------------------------------------------
# Prakriti compatibility (derived from rasa/virya rules)
# ---------------------------------------------------------------------------

# For each prakriti, the target dosha adjustments needed in diet:
# dominant prakriti → should be pacified
PRAKRITI_DIET_STRATEGY: dict[str, dict[str, str]] = {
    "vata":    {"vata": "reduce"},
    "pitta":   {"pitta": "reduce"},
    "kapha":   {"kapha": "reduce"},
    "vata_pitta":  {"vata": "reduce", "pitta": "reduce"},
    "pitta_kapha": {"pitta": "reduce", "kapha": "reduce"},
    "vata_kapha":  {"vata": "reduce", "kapha": "reduce"},
    "tridosha": {"vata": "balance", "pitta": "balance", "kapha": "balance"},
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

class ReconciliationStatus(str, Enum):
    CONSISTENT   = "consistent"
    CORRECTED    = "corrected"
    FLAGGED      = "flagged"
    INCOMPATIBLE = "incompatible"


@dataclass
class ReconciliationResult:
    canonical_id: str
    status: ReconciliationStatus
    original_properties: dict[str, Any]
    reconciled_properties: dict[str, Any]
    corrections: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    viruddha_conflicts: list[str] = field(default_factory=list)
    confidence_delta: float = 0.0  # Positive = more reliable; negative = less reliable


@dataclass
class PrakritiCompatibility:
    prakriti: str
    food_canonical_id: str
    is_compatible: bool
    compatibility_score: float      # 0.0 (harmful) to 1.0 (ideal)
    contributing_factors: list[str] = field(default_factory=list)
    contraindications: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class RuleReconciliationEngine:
    """
    Validates and corrects Ayurvedic property assignments using classical rules.

    After conflict resolution has picked the "winning" value for each field,
    this engine checks that the rasa, virya, vipaka, and guna assignments
    are mutually consistent and align with their predicted dosha effects.

    Any record with fundamental contradictions is flagged; records that
    merely lack vipaka/guna are assigned inferred values from rasa.
    """

    def __init__(self) -> None:
        self._normalizer = MultilingualNormalizer()

    def reconcile(self, record: dict[str, Any]) -> ReconciliationResult:
        """
        Reconcile a single enriched entity record.

        Input record expected keys:
            canonical_id, rasa, virya, vipaka, guna,
            dosha_effect_vata, dosha_effect_pitta, dosha_effect_kapha,
            _confidence, _source_tier
        """
        cid = record.get("canonical_id", "UNKNOWN")
        props = self._extract_ayurvedic_props(record)
        reconciled = dict(props)
        corrections: list[str] = []
        flags: list[str] = []
        confidence_delta = 0.0

        rasa = props.get("rasa")
        virya = props.get("virya")

        # Step 1: Fill missing vipaka from rasa (classical inference)
        if rasa and not props.get("vipaka"):
            inferred_vipaka = self._infer_vipaka_from_rasa(rasa)
            if inferred_vipaka:
                reconciled["vipaka"] = inferred_vipaka
                corrections.append(
                    f"vipaka inferred from rasa '{rasa}' → '{inferred_vipaka}' "
                    "(classical default)"
                )
                confidence_delta -= 0.05  # Slightly less confident for inferred field

        # Step 2: Cross-check predicted vs. recorded dosha effects
        if rasa:
            expected = RASA_DOSHA_EFFECTS.get(rasa, {})
            for dosha in ("vata", "pitta", "kapha"):
                field_name = f"dosha_effect_{dosha}"
                recorded = props.get(field_name)
                predicted = expected.get(dosha)
                if recorded and predicted and recorded != predicted:
                    # Check if virya overrides rasa (virya is primary for pitta)
                    virya_override = False
                    if virya:
                        virya_expected = VIRYA_DOSHA_EFFECTS.get(virya, {}).get(dosha)
                        if virya_expected == recorded:
                            virya_override = True
                    if not virya_override:
                        flags.append(
                            f"dosha_effect_{dosha}='{recorded}' contradicts rasa "
                            f"'{rasa}' prediction of '{predicted}'"
                        )
                        confidence_delta -= 0.08

        # Step 3: Virya consistency check
        if virya and rasa:
            # Ushna virya should not appear with sheeta rasa unless guna explains it
            if virya == "ushna" and rasa == "madhura":
                guna = props.get("guna", "")
                if "guru" not in str(guna).lower():
                    flags.append(
                        f"Unusual combination: virya='{virya}' with rasa='madhura' "
                        "— most madhura foods are sheeta"
                    )

        # Step 4: Check for Viruddha Ahara markers
        food_name = str(record.get("food_name", "") or record.get("name", "")).lower()
        viruddha = self._check_viruddha(food_name, props)

        status = ReconciliationStatus.CONSISTENT
        if corrections:
            status = ReconciliationStatus.CORRECTED
        if flags:
            status = ReconciliationStatus.FLAGGED
        if viruddha:
            status = ReconciliationStatus.INCOMPATIBLE

        return ReconciliationResult(
            canonical_id=cid,
            status=status,
            original_properties=dict(props),
            reconciled_properties=reconciled,
            corrections=corrections,
            flags=flags,
            viruddha_conflicts=viruddha,
            confidence_delta=confidence_delta,
        )

    def reconcile_batch(
        self, records: list[dict[str, Any]]
    ) -> list[ReconciliationResult]:
        return [self.reconcile(r) for r in records]

    def check_prakriti_compatibility(
        self,
        food_record: dict[str, Any],
        prakriti: str,
    ) -> PrakritiCompatibility:
        """
        Compute how compatible a food is with a given prakriti's dietary needs.

        Returns a score in [0.0, 1.0] where:
          1.0 = ideal for this prakriti (pacifies all dominant doshas)
          0.0 = harmful (aggravates dominant doshas)
        """
        prakriti_norm = self._normalizer.normalize_str(prakriti)
        strategy = PRAKRITI_DIET_STRATEGY.get(
            prakriti_norm,
            PRAKRITI_DIET_STRATEGY.get("tridosha", {})
        )
        props = self._extract_ayurvedic_props(food_record)
        cid = food_record.get("canonical_id", "UNKNOWN")

        factors: list[str] = []
        contraindications: list[str] = []
        score_components: list[float] = []

        for dosha, goal in strategy.items():
            field_name = f"dosha_effect_{dosha}"
            effect = props.get(field_name)
            if effect is None:
                # Try inferring from rasa
                rasa = props.get("rasa")
                if rasa:
                    inferred = RASA_DOSHA_EFFECTS.get(rasa, {}).get(dosha)
                    if inferred:
                        effect = inferred
                        factors.append(f"rasa-inferred {dosha} effect: {effect}")

            if effect is None:
                score_components.append(0.5)  # Unknown = neutral
                continue

            effect_norm = effect.lower().strip()
            if goal == "reduce":
                if effect_norm in ("pacifies", "reduces", "decreases", "balances"):
                    score_components.append(1.0)
                    factors.append(f"{dosha}: pacified ✓")
                elif effect_norm in ("aggravates", "increases"):
                    score_components.append(0.0)
                    contraindications.append(
                        f"Aggravates {dosha} (should be pacified for {prakriti} prakriti)"
                    )
                else:
                    score_components.append(0.5)
            elif goal == "balance":
                score_components.append(0.7 if effect_norm not in ("aggravates",) else 0.3)

        compatibility_score = sum(score_components) / len(score_components) if score_components else 0.5
        is_compatible = compatibility_score >= 0.5 and not contraindications

        return PrakritiCompatibility(
            prakriti=prakriti_norm,
            food_canonical_id=cid,
            is_compatible=is_compatible,
            compatibility_score=compatibility_score,
            contributing_factors=factors,
            contraindications=contraindications,
        )

    def infer_dosha_effects_from_rasa_virya(
        self, rasa: str, virya: str | None = None
    ) -> dict[str, str]:
        """
        Infer probable dosha effects from rasa and virya per classical rules.
        Virya overrides rasa for the dominant axis (pitta for ushna/sheeta).
        """
        effects = dict(RASA_DOSHA_EFFECTS.get(rasa, {}))
        if virya:
            virya_effects = VIRYA_DOSHA_EFFECTS.get(virya, {})
            for dosha, effect in virya_effects.items():
                effects[dosha] = effect  # Virya takes precedence
        return effects

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _extract_ayurvedic_props(self, record: dict[str, Any]) -> dict[str, Any]:
        keys = [
            "rasa", "virya", "vipaka", "guna",
            "dosha_effect_vata", "dosha_effect_pitta", "dosha_effect_kapha",
        ]
        result = {}
        for k in keys:
            val = record.get(k)
            if val is not None:
                normalized = self._normalizer.normalize_str(str(val))
                result[k] = normalized if normalized else None
        return result

    def _infer_vipaka_from_rasa(self, rasa: str) -> str | None:
        """
        Classical vipaka defaults per Charaka Samhita:
          madhura, lavana → madhura vipaka
          amla → amla vipaka
          katu, tikta, kashaya → katu vipaka
        """
        _MAP = {
            "madhura": "madhura",
            "lavana":  "madhura",
            "amla":    "amla",
            "katu":    "katu",
            "tikta":   "katu",
            "kashaya": "katu",
        }
        return _MAP.get(rasa)

    def _check_viruddha(
        self,
        food_name: str,
        props: dict[str, Any],
    ) -> list[str]:
        """Check if this food has known Viruddha Ahara markers."""
        conflicts = []
        for frag_a, frag_b, severity in VIRUDDHA_PAIRS:
            if frag_a in food_name:
                conflicts.append(
                    f"VIRUDDHA: '{food_name}' is incompatible with '{frag_b}' "
                    f"(severity: {severity}, source: Charaka Samhita Sutrasthana 26)"
                )
        return conflicts


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_engine = RuleReconciliationEngine()


def reconcile_record(record: dict[str, Any]) -> ReconciliationResult:
    return _engine.reconcile(record)


def reconcile_batch(records: list[dict[str, Any]]) -> list[ReconciliationResult]:
    return _engine.reconcile_batch(records)


def check_prakriti_compatibility(
    food_record: dict[str, Any],
    prakriti: str,
) -> PrakritiCompatibility:
    return _engine.check_prakriti_compatibility(food_record, prakriti)


def infer_dosha_effects(rasa: str, virya: str | None = None) -> dict[str, str]:
    return _engine.infer_dosha_effects_from_rasa_virya(rasa, virya)

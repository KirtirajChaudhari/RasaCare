"""
Tier-based source trust scoring for canonical ETL pipeline.

Implements the 4-tier trust hierarchy from DATASET_TRUST_HIERARCHY.md.
Every record entering the pipeline must carry a TrustScore before
any downstream processing. Layer 0 — no upstream ETL dependencies.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Final


# ---------------------------------------------------------------------------
# Tier classification
# ---------------------------------------------------------------------------

class SourceTier(IntEnum):
    """
    Trust tier per DATASET_TRUST_HIERARCHY.md.

    1 = Highest trust (peer-reviewed / USDA / ICMR)
    4 = Quarantined (fabricated / unreliable — blocked from production)
    """
    TIER_1 = 1  # Peer-reviewed, government nutrient databases
    TIER_2 = 2  # Classical Ayurvedic texts, expert clinical PDFs
    TIER_3 = 3  # Community-curated, cross-referenced secondary
    TIER_4 = 4  # Quarantined — must never reach production scoring


# Base confidence per tier before adjustments
_TIER_BASE_CONFIDENCE: Final[dict[int, float]] = {
    1: 0.90,
    2: 0.75,
    3: 0.55,
    4: 0.00,  # Tier 4 is always blocked
}

# Controlled-vocab extraction methods → confidence modifier
_EXTRACTION_METHOD_DELTA: Final[dict[str, float]] = {
    "dataset_lookup":   +0.05,   # Structured DB lookup — most reliable
    "classical_text":   +0.00,   # Transcription from Sanskrit texts
    "peer_reviewed":    +0.05,   # Published journal paper
    "expert_clinical":  +0.00,   # Expert clinical annotation
    "llm_extraction":   -0.10,   # LLM extraction from unstructured text
    "heuristic":        -0.15,   # Rule-based inference
    "user_input":       -0.20,   # Unvalidated user-supplied data
    "unknown":          -0.25,   # No extraction method recorded
}

# Well-known source registry — maps canonical source names to their tier
_KNOWN_SOURCE_TIERS: Final[dict[str, int]] = {
    # Tier 1 — peer-reviewed / government databases
    "USDA FoodData Central":              1,
    "USDA FoodData Central 2025":         1,
    "INDB":                               1,
    "Indian Nutrient Data Bank":          1,
    "ICMR-NIN":                           1,
    "ifct2017":                           1,

    # Tier 2 — classical texts & expert clinical
    "Charaka Samhita":                    2,
    "Sushruta Samhita":                   2,
    "Ashtanga Hridayam":                  2,
    "AyurKOSH":                           2,
    "ayurkosh":                           2,
    "Dr. Joshi SHREEAROGYAM":             2,
    "SHREEAROGYAM":                       2,
    "joshi_pathya_apathya":               2,

    # Tier 3 — secondary / community-curated
    "AyurGenixAI":                        3,
    "ayurgenixai_food_properties":        3,
    "dosha_food_rules":                   3,
    "dosha_food_rules_v2":                2,  # resolved version is Tier 2

    # Tier 4 — quarantined
    "ayurvedic_food_dishes_dataset_large": 4,
    "TASTEset":                            4,
    "epi_r":                               4,
    "real_ayurvedic_training_data":        4,  # numpy.random labels
}

# Datasets that are hard-blocked — never enter any pipeline stage
QUARANTINED_SOURCE_NAMES: Final[frozenset[str]] = frozenset({
    "ayurvedic_food_dishes_dataset_large",
    "TASTEset",
    "epi_r",
    "real_ayurvedic_training_data",
})

# Per-field confidence caps by evidence level (field name → max allowed confidence)
# Fields with physiological impact get stricter caps for low-tier sources.
_FIELD_TIER_CAPS: Final[dict[str, dict[int, float]]] = {
    "energy_kcal":   {1: 0.95, 2: 0.80, 3: 0.55, 4: 0.00},
    "protein_g":     {1: 0.95, 2: 0.80, 3: 0.55, 4: 0.00},
    "fat_g":         {1: 0.95, 2: 0.80, 3: 0.55, 4: 0.00},
    "carbs_g":       {1: 0.95, 2: 0.80, 3: 0.55, 4: 0.00},
    "dosha_effect":  {1: 0.85, 2: 0.90, 3: 0.50, 4: 0.00},  # classical > USDA for dosha
    "rasa":          {1: 0.70, 2: 0.95, 3: 0.55, 4: 0.00},
    "virya":         {1: 0.70, 2: 0.95, 3: 0.55, 4: 0.00},
    "vipaka":        {1: 0.70, 2: 0.95, 3: 0.55, 4: 0.00},
    "guna":          {1: 0.70, 2: 0.90, 3: 0.50, 4: 0.00},
}

_DEFAULT_FIELD_CAPS: Final[dict[int, float]] = {1: 0.90, 2: 0.75, 3: 0.55, 4: 0.00}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TrustScore:
    """Immutable trust score attached to a record or field."""
    tier: int                           # 1-4
    base_confidence: float              # From tier table
    extraction_delta: float             # From extraction method
    clinician_verified_delta: float     # +0.10 if clinician verified
    final_score: float                  # Clamped 0.0-1.0
    source_name: str
    extraction_method: str
    is_quarantined: bool
    warnings: list[str] = field(default_factory=list)

    @property
    def is_usable(self) -> bool:
        """Returns False for any Tier-4 or quarantined source."""
        return not self.is_quarantined and self.tier < 4 and self.final_score > 0.0


@dataclass
class FieldTrustScore:
    """Trust score for a specific field value within a record."""
    field_name: str
    record_trust: TrustScore
    field_cap: float
    final_field_score: float

    @property
    def is_usable(self) -> bool:
        return self.record_trust.is_usable and self.final_field_score > 0.0


# ---------------------------------------------------------------------------
# Scorer
# ---------------------------------------------------------------------------

class SourceTrustScorer:
    """
    Assigns trust scores to data sources and individual fields.

    Usage:
        scorer = SourceTrustScorer()
        ts = scorer.score_source("Charaka Samhita", extraction_method="classical_text")
        assert ts.tier == 2
        assert ts.final_score == pytest.approx(0.75)

        fs = scorer.score_field("rasa", ts)
        assert fs.final_field_score == pytest.approx(0.75)  # min(0.75, cap=0.95)
    """

    def score_source(
        self,
        source_name: str,
        extraction_method: str = "unknown",
        clinician_verified: bool = False,
        declared_tier: int | None = None,
    ) -> TrustScore:
        """
        Compute a TrustScore for a source.

        Args:
            source_name: Canonical source identifier (matches _KNOWN_SOURCE_TIERS keys)
            extraction_method: One of the controlled-vocab extraction methods
            clinician_verified: Whether a clinician has verified this source's output
            declared_tier: Override auto-detected tier (use only when source is new)
        """
        warnings: list[str] = []
        is_quarantined = source_name in QUARANTINED_SOURCE_NAMES

        # Determine tier
        tier = declared_tier
        if tier is None:
            tier = _KNOWN_SOURCE_TIERS.get(source_name)
        if tier is None:
            tier = 3  # Unknown sources default to Tier 3 (conservative)
            warnings.append(
                f"Unknown source '{source_name}' — defaulting to Tier 3. "
                "Register in _KNOWN_SOURCE_TIERS."
            )

        if is_quarantined or tier == 4:
            return TrustScore(
                tier=4,
                base_confidence=0.0,
                extraction_delta=0.0,
                clinician_verified_delta=0.0,
                final_score=0.0,
                source_name=source_name,
                extraction_method=extraction_method,
                is_quarantined=True,
                warnings=[f"QUARANTINED source '{source_name}' — blocked from pipeline"],
            )

        base = _TIER_BASE_CONFIDENCE[tier]
        extraction_delta = _EXTRACTION_METHOD_DELTA.get(extraction_method, -0.25)
        if extraction_method not in _EXTRACTION_METHOD_DELTA:
            warnings.append(
                f"Unrecognized extraction_method '{extraction_method}' — "
                "applying unknown penalty (-0.25)"
            )

        clinician_delta = 0.10 if clinician_verified else 0.0

        raw = base + extraction_delta + clinician_delta
        final = _clamp(raw, 0.0, 1.0)

        return TrustScore(
            tier=tier,
            base_confidence=base,
            extraction_delta=extraction_delta,
            clinician_verified_delta=clinician_delta,
            final_score=final,
            source_name=source_name,
            extraction_method=extraction_method,
            is_quarantined=False,
            warnings=warnings,
        )

    def score_field(
        self,
        field_name: str,
        record_trust: TrustScore,
    ) -> FieldTrustScore:
        """
        Apply field-level confidence cap to a record's trust score.

        Ayurvedic properties (rasa, virya, dosha_effect) have a higher cap
        for Tier-2 classical sources than for Tier-1 nutrient databases,
        because classical texts are authoritative on Ayurvedic properties.
        """
        caps = _FIELD_TIER_CAPS.get(field_name, _DEFAULT_FIELD_CAPS)
        cap = caps.get(record_trust.tier, 0.0)
        final_field_score = min(record_trust.final_score, cap)
        return FieldTrustScore(
            field_name=field_name,
            record_trust=record_trust,
            field_cap=cap,
            final_field_score=final_field_score,
        )

    def score_row(
        self,
        row: dict,
        source_name: str,
        extraction_method: str = "unknown",
        clinician_verified: bool = False,
        declared_tier: int | None = None,
    ) -> tuple[TrustScore, dict[str, FieldTrustScore]]:
        """
        Score an entire data row.

        Returns (record_trust, {field_name: FieldTrustScore for each field in row}).
        Only fields present in _FIELD_TIER_CAPS are given individual scores;
        all other fields inherit the record trust score.
        """
        record_trust = self.score_source(
            source_name=source_name,
            extraction_method=extraction_method,
            clinician_verified=clinician_verified,
            declared_tier=declared_tier,
        )
        field_scores: dict[str, FieldTrustScore] = {}
        for field_name in row:
            if field_name in _FIELD_TIER_CAPS:
                field_scores[field_name] = self.score_field(field_name, record_trust)
        return record_trust, field_scores

    def is_source_allowed(self, source_name: str, declared_tier: int | None = None) -> bool:
        """Quick check — returns False if this source is quarantined or Tier 4."""
        if source_name in QUARANTINED_SOURCE_NAMES:
            return False
        tier = declared_tier or _KNOWN_SOURCE_TIERS.get(source_name, 3)
        return tier < 4

    def get_tier(self, source_name: str, declared_tier: int | None = None) -> int:
        """Resolve the trust tier for a source name."""
        if declared_tier is not None:
            return declared_tier
        return _KNOWN_SOURCE_TIERS.get(source_name, 3)

    def indb_energy_confidence(self) -> FieldTrustScore:
        """
        Special-case: INDB energy field requires unit conversion (kJ → kcal).
        Until the conversion is applied, confidence is capped at 0.0 to prevent
        incorrect kcal values from entering the pipeline.
        Returns a FieldTrustScore representing the pre-conversion blocked state.
        """
        indb_trust = self.score_source("INDB", extraction_method="dataset_lookup")
        return FieldTrustScore(
            field_name="energy_kcal",
            record_trust=indb_trust,
            field_cap=0.0,
            final_field_score=0.0,
        )


# ---------------------------------------------------------------------------
# Confidence formula helpers
# ---------------------------------------------------------------------------

def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def propagate_hop_confidence(edge_confidences: list[float]) -> float:
    """
    Multi-hop confidence propagation per RELATION_CONFIDENCE_MODEL.md:
        path_confidence = min(c₁..cₙ) × (0.9 ^ (hop_count - 1))
    """
    if not edge_confidences:
        return 0.0
    n = len(edge_confidences)
    return min(edge_confidences) * (0.9 ** (n - 1))


def combine_evidence_confidences(confidences: list[float]) -> float:
    """
    Combine multiple independent evidence confidences using noisy-OR:
        combined = 1 - Π(1 - cᵢ)
    Clamped to [0, 1].
    """
    if not confidences:
        return 0.0
    product = math.prod(1.0 - c for c in confidences)
    return _clamp(1.0 - product, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_scorer = SourceTrustScorer()


def score_source(
    source_name: str,
    extraction_method: str = "unknown",
    clinician_verified: bool = False,
    declared_tier: int | None = None,
) -> TrustScore:
    return _scorer.score_source(
        source_name=source_name,
        extraction_method=extraction_method,
        clinician_verified=clinician_verified,
        declared_tier=declared_tier,
    )


def score_field(field_name: str, record_trust: TrustScore) -> FieldTrustScore:
    return _scorer.score_field(field_name, record_trust)


def is_source_allowed(source_name: str, declared_tier: int | None = None) -> bool:
    return _scorer.is_source_allowed(source_name, declared_tier)

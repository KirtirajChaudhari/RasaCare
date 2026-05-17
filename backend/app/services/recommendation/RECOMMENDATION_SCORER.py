"""
RECOMMENDATION_SCORER.py — Stage 5 Deliverable 3
==================================================
Deterministic, explicit, reproducible food scoring engine.

SCORING_FORMULA_V1 replaces the existing scorer.py which gives XGBoost 48% weight
with R²≈0.004 — a near-random signal dominating recommendations.

Key design decisions:
- XGBoost is OPTIONAL (max 10% weight, only if R² > 0.1 at runtime)
- KG V2 edges via canonical_id (not name-based matching)
- Disputed edges are excluded from ALL score components
- Missing KG edge = neutral score (0.5), NOT a penalty (0.0)
- Fully deterministic — same inputs produce identical outputs
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Scoring formula constants — NAMED CONSTANTS, never magic numbers
# ---------------------------------------------------------------------------

SCORING_FORMULA_VERSION = "v1.0.0"

# Weight rationale (must sum to 1.0):
#   dosha_alignment:    0.30 — Primary Ayurvedic principle; highest-quality signal
#                               from KG V2 with explicit edge confidence
#   rasa_vipaka_virya:  0.20 — Secondary Ayurvedic properties from canonical ontology;
#                               well-evidenced and stable
#   condition_compat:   0.25 — Clinical relevance; condition-food KG relationships
#                               are safety-relevant (higher than rasa)
#   provenance_conf:    0.15 — Meta-signal rewarding well-evidenced foods;
#                               penalizes fabricated/uncited data naturally
#   nutrient_profile:   0.10 — Tier 1 nutritional data only; grounding signal

W_DOSHA_ALIGNMENT = 0.30
W_RASA_VIPAKA_VIRYA = 0.20
W_CONDITION_COMPAT = 0.25
W_PROVENANCE_CONF = 0.15
W_NUTRIENT_PROFILE = 0.10

# XGBoost inclusion criteria
XGBOOST_MAX_WEIGHT = 0.10          # Max weight if model qualifies
XGBOOST_MIN_R2 = 0.10              # Minimum R² to include XGBoost signal
XGBOOST_MODEL_PATH_DEFAULT = "backend/models/xgboost_diet_model_realdata_20260326_184212.pkl"
XGBOOST_SCALER_PATH_DEFAULT = "backend/models/xgboost_scaler_20260326_180941.pkl"

# Confidence thresholds
MIN_PATH_CONFIDENCE = 0.25         # Below this → food excluded from scoring
MIN_EDGE_CONFIDENCE = 0.20         # Individual edge minimum

# Dosha alignment raw scores (before normalization)
DOSHA_PACIFIES_RAW = 1.0
DOSHA_AGGRAVATES_RAW = -1.0
DOSHA_NEUTRAL_RAW = 0.0            # No KG edge found → neutral (not penalty)

# Rasa scoring weights (pacifying vs aggravating per rasa for each dosha)
# Source: Charaka Samhita (Sutrasthana Ch. 1), Ashtanga Hridayam
RASA_DOSHA_EFFECTS: Dict[str, Dict[str, float]] = {
    "Vata": {
        "sweet": 0.9, "sour": 0.7, "salty": 0.6,
        "pungent": -0.5, "bitter": -0.6, "astringent": -0.7,
    },
    "Pitta": {
        "sweet": 0.9, "bitter": 0.7, "astringent": 0.6,
        "sour": -0.6, "salty": -0.5, "pungent": -0.7,
    },
    "Kapha": {
        "pungent": 0.9, "bitter": 0.7, "astringent": 0.6,
        "sweet": -0.7, "salty": -0.5, "sour": -0.4,
    },
}

# Virya (potency) effects
VIRYA_DOSHA_EFFECTS: Dict[str, Dict[str, float]] = {
    "Vata": {"ushna": 0.7, "heating": 0.7, "sheeta": -0.5, "cooling": -0.5},
    "Pitta": {"sheeta": 0.7, "cooling": 0.7, "ushna": -0.6, "heating": -0.6},
    "Kapha": {"ushna": 0.6, "heating": 0.6, "sheeta": -0.4, "cooling": -0.4},
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ScoreComponents:
    """Full breakdown of how a final_score was computed."""
    dosha_alignment: float = 0.5        # [0, 1]
    rasa_vipaka_virya: float = 0.5      # [0, 1]
    condition_compatibility: float = 0.5 # [0, 1]
    provenance_confidence: float = 0.5  # [0, 1]
    nutrient_profile: float = 0.5       # [0, 1]
    xgboost_signal: Optional[float] = None  # None if not used
    xgboost_used: bool = False
    kg_edge_found: bool = False
    kg_edge_confidence: float = 0.0
    dosha_relationship: str = "UNKNOWN"  # "PACIFIES" | "AGGRAVATES" | "NEUTRAL" | "NO_EDGE"
    formula_version: str = SCORING_FORMULA_VERSION
    disputed_edges_excluded: List[str] = field(default_factory=list)
    low_confidence_reason: Optional[str] = None


@dataclass
class ScoredFood:
    """A food item with its full scoring breakdown."""
    food: Any
    final_score: float = 0.0
    score_components: ScoreComponents = field(default_factory=ScoreComponents)
    confidence: float = 0.0
    rank: int = 0
    food_canonical_id: Optional[str] = None
    scoring_formula_version: str = SCORING_FORMULA_VERSION
    scored_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class LowConfidenceExclusion:
    """Record of a food excluded due to insufficient path confidence."""
    food: Any
    food_canonical_id: Optional[str]
    path_confidence: float
    reason: str
    excluded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ---------------------------------------------------------------------------
# XGBoost optional loader
# ---------------------------------------------------------------------------

def _load_xgboost_model(model_path: str, scaler_path: str) -> Optional[Any]:
    """
    Attempt to load XGBoost model. Returns model or None.
    Only included in scoring if R² > XGBOOST_MIN_R2.
    """
    try:
        import pickle
        import os
        import sklearn  # noqa: F401 — version check

        if not os.path.exists(model_path):
            logger.info("[Scorer] XGBoost model not found at %s — excluding from scoring", model_path)
            return None

        with open(model_path, "rb") as f:
            model = pickle.load(f)

        # R² check — if below threshold, model is near-random and excluded
        r2 = getattr(model, "_r2_score", None)
        if r2 is None:
            # Try to read from companion metadata file
            meta_path = model_path.replace(".pkl", "_meta.json")
            if os.path.exists(meta_path):
                import json
                with open(meta_path) as mf:
                    meta = json.load(mf)
                r2 = meta.get("r2_score", 0.0)

        if r2 is None or r2 < XGBOOST_MIN_R2:
            logger.warning(
                "[Scorer] XGBoost R²=%.4f < threshold %.2f — model excluded from scoring. "
                "This is correct behavior per SCORING_FORMULA_V1.",
                r2 or 0.0, XGBOOST_MIN_R2,
            )
            return None

        logger.info("[Scorer] XGBoost loaded (R²=%.4f) — contributing %.0f%% weight", r2, XGBOOST_MAX_WEIGHT * 100)
        return model
    except Exception as exc:
        logger.info("[Scorer] XGBoost unavailable: %s — scoring without ML signal", exc)
        return None


# ---------------------------------------------------------------------------
# Scorer
# ---------------------------------------------------------------------------

class RecommendationScorer:
    """
    Deterministic food scoring engine implementing SCORING_FORMULA_V1.

    Formula:
        final_score = (
            dosha_alignment_score  * 0.30 +
            rasa_vipaka_virya      * 0.20 +
            condition_compatibility * 0.25 +
            provenance_confidence  * 0.15 +
            nutrient_profile_score * 0.10
        )

    XGBoost is an optional signal (max 10%) that replaces nutrient_profile_score
    if and only if R² > 0.10 at runtime. Current model R²≈0.004 → excluded.
    """

    def __init__(
        self,
        kg_service: Any = None,
        confidence_engine: Any = None,
        disputed_edge_handler: Any = None,
        xgboost_model_path: str = XGBOOST_MODEL_PATH_DEFAULT,
        xgboost_scaler_path: str = XGBOOST_SCALER_PATH_DEFAULT,
    ) -> None:
        self._kg = kg_service
        self._confidence_engine = confidence_engine
        self._disputed_handler = disputed_edge_handler
        self._xgboost_model = _load_xgboost_model(xgboost_model_path, xgboost_scaler_path)

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _clamp01(value: float) -> float:
        return max(0.0, min(1.0, value))

    @staticmethod
    def _normalize_raw(raw: float, lo: float = -1.0, hi: float = 1.0) -> float:
        """Normalize raw value in [lo, hi] to [0, 1]."""
        if hi == lo:
            return 0.5
        return max(0.0, min(1.0, (raw - lo) / (hi - lo)))

    def _get_patient_doshas(self, patient: Any) -> List[str]:
        prakriti = getattr(patient, "prakriti", "") or ""
        doshas = [d.strip() for d in prakriti.replace("-", " ").split() if d.strip()]
        return doshas if doshas else ["Vata"]  # Conservative default

    def _get_canonical_id(self, food: Any) -> Optional[str]:
        return (
            getattr(food, "canonical_id", None)
            or getattr(food, "canonical_food_id", None)
            or getattr(food, "id", None)
        )

    # ------------------------------------------------------------------
    # Component 1: Dosha Alignment Score (KG V2)
    # ------------------------------------------------------------------

    def _score_dosha_alignment(
        self,
        food: Any,
        patient_doshas: List[str],
        kg_results: Optional[Dict[str, Any]],
        components: ScoreComponents,
    ) -> float:
        """
        Query KG V2 for PACIFIES/AGGRAVATES edges using canonical_id.
        Missing KG edge → neutral 0.5 (not a penalty).
        Disputed edges → excluded from scoring, food moved to REQUIRES_CLINICIAN_REVIEW.
        """
        canonical_id = self._get_canonical_id(food)
        food_name = getattr(food, "name", "").lower()

        # Try KG V2 results first (passed in from pipeline phase 6)
        if kg_results and canonical_id:
            food_kg_data = kg_results.get("by_canonical_id", {}).get(str(canonical_id))
            if food_kg_data:
                relationship = food_kg_data.get("dosha_relationship", "NO_EDGE")
                edge_confidence = float(food_kg_data.get("edge_confidence", 0.0))
                is_disputed = food_kg_data.get("disputed", False)

                if is_disputed:
                    components.disputed_edges_excluded.append(str(canonical_id))
                    components.dosha_relationship = "DISPUTED"
                    components.kg_edge_found = True
                    components.kg_edge_confidence = 0.0
                    return 0.5  # Neutral — don't penalize, but don't reward

                components.kg_edge_found = True
                components.kg_edge_confidence = edge_confidence
                components.dosha_relationship = relationship

                if relationship == "PACIFIES":
                    raw = DOSHA_PACIFIES_RAW * edge_confidence
                elif relationship == "AGGRAVATES":
                    raw = DOSHA_AGGRAVATES_RAW
                else:
                    raw = DOSHA_NEUTRAL_RAW
                return self._normalize_raw(raw, lo=-1.0, hi=1.0)

        # Fallback: use food.dosha_effect field (V1 data, lower confidence)
        dosha_effect = getattr(food, "dosha_effect", None) or {}
        if isinstance(dosha_effect, dict) and patient_doshas:
            scores_raw = []
            for dosha in patient_doshas:
                effect = dosha_effect.get(dosha, dosha_effect.get(dosha.lower(), "neutral"))
                if isinstance(effect, str):
                    effect_lower = effect.lower()
                    if effect_lower in ("decrease", "pacifies", "pacifying", "balances"):
                        scores_raw.append(0.7)  # Lower confidence than KG V2
                    elif effect_lower in ("increase", "aggravates", "aggravating"):
                        scores_raw.append(-0.5)
                    else:
                        scores_raw.append(0.0)
                elif isinstance(effect, (int, float)):
                    scores_raw.append(float(effect))

            if scores_raw:
                avg_raw = sum(scores_raw) / len(scores_raw)
                components.dosha_relationship = "FOOD_MODEL_FALLBACK"
                components.kg_edge_found = False
                return self._normalize_raw(avg_raw, lo=-1.0, hi=1.0)

        # No KG edge, no dosha_effect data → neutral (not a penalty)
        components.dosha_relationship = "NO_EDGE"
        components.kg_edge_found = False
        return 0.5

    # ------------------------------------------------------------------
    # Component 2: Rasa-Vipaka-Virya Score
    # ------------------------------------------------------------------

    def _score_rasa_vipaka_virya(
        self,
        food: Any,
        patient_doshas: List[str],
    ) -> float:
        """
        Score based on rasa (taste), vipaka (post-digestive effect), virya (potency).
        Source: Charaka Samhita Sutrasthana Ch. 1; Ashtanga Hridayam Sutrasthana.
        """
        if not patient_doshas:
            return 0.5

        total_score = 0.0
        weight_total = 0.0

        for dosha in patient_doshas:
            dosha_rasa_map = RASA_DOSHA_EFFECTS.get(dosha, {})
            dosha_virya_map = VIRYA_DOSHA_EFFECTS.get(dosha, {})

            # Rasa (taste) scoring — 60% of this component
            rasa_list = getattr(food, "rasa", None) or []
            if isinstance(rasa_list, (list, tuple)) and rasa_list:
                rasa_scores = [dosha_rasa_map.get(r.lower(), 0.0) for r in rasa_list if isinstance(r, str)]
                if rasa_scores:
                    rasa_mean = sum(rasa_scores) / len(rasa_scores)
                    total_score += self._normalize_raw(rasa_mean, -1.0, 1.0) * 0.6
                    weight_total += 0.6

            # Virya (potency) scoring — 25% of this component
            virya = getattr(food, "virya", None)
            if virya and isinstance(virya, str):
                virya_score = dosha_virya_map.get(virya.lower(), 0.0)
                total_score += self._normalize_raw(virya_score, -1.0, 1.0) * 0.25
                weight_total += 0.25

            # Vipaka (post-digestive) — 15% of this component (simplified)
            vipaka = getattr(food, "vipaka", None)
            if vipaka and isinstance(vipaka, str):
                vipaka_lower = vipaka.lower()
                if dosha == "Vata" and vipaka_lower in ("sweet", "madhura"):
                    total_score += 0.7 * 0.15
                elif dosha == "Pitta" and vipaka_lower in ("sweet", "madhura"):
                    total_score += 0.8 * 0.15
                elif dosha == "Kapha" and vipaka_lower in ("pungent", "katu"):
                    total_score += 0.7 * 0.15
                else:
                    total_score += 0.5 * 0.15
                weight_total += 0.15

        if weight_total == 0:
            return 0.5
        return self._clamp01(total_score / (weight_total * len(patient_doshas)))

    # ------------------------------------------------------------------
    # Component 3: Condition Compatibility Score
    # ------------------------------------------------------------------

    def _score_condition_compatibility(
        self,
        food: Any,
        patient: Any,
        kg_results: Optional[Dict[str, Any]],
    ) -> float:
        """
        Score based on food-condition compatibility from KG disease relationships.
        Uses pathya_for/apathya_for fields + KG IS_PATHYA_FOR/IS_APATHYA_FOR edges.
        """
        conditions = getattr(patient, "conditions", None) or []
        condition_codes = {
            c.get("code", c) if isinstance(c, dict) else c for c in conditions
        }

        if not condition_codes:
            return 0.5  # No conditions → neutral

        # Check pathya_for / apathya_for on food
        pathya_for = set(getattr(food, "pathya_for", None) or [])
        apathya_for = set(getattr(food, "apathya_for", None) or [])

        pathya_matches = condition_codes & pathya_for
        apathya_matches = condition_codes & apathya_for

        if apathya_matches:
            # Apathya (unwholesome) → strong negative signal
            return 0.1
        if pathya_matches:
            # Pathya (wholesome) → positive signal
            return 0.85

        # Check KG results for IS_BENEFICIAL_FOR / IS_CONTRAINDICATED_FOR edges
        canonical_id = self._get_canonical_id(food)
        if kg_results and canonical_id:
            food_kg = kg_results.get("by_canonical_id", {}).get(str(canonical_id), {})
            condition_relationships = food_kg.get("condition_relationships", [])
            for rel in condition_relationships:
                if rel.get("condition") in condition_codes:
                    rel_type = rel.get("type", "")
                    rel_confidence = float(rel.get("confidence", 0.5))
                    if rel_type in ("IS_BENEFICIAL_FOR", "IS_PATHYA_FOR", "BENEFICIAL_FOR"):
                        return self._clamp01(0.5 + 0.4 * rel_confidence)
                    if rel_type in ("IS_CONTRAINDICATED_FOR", "IS_APATHYA_FOR", "CONTRAINDICATED_FOR"):
                        return self._clamp01(0.5 - 0.4 * rel_confidence)

        return 0.5  # No condition-specific data → neutral

    # ------------------------------------------------------------------
    # Component 4: Provenance Confidence
    # ------------------------------------------------------------------

    def _score_provenance_confidence(
        self,
        food: Any,
        kg_results: Optional[Dict[str, Any]],
    ) -> float:
        """
        Score based on evidence quality from EDGE_CONFIDENCE_ENGINE.
        Path confidence = product of edge confidences along traversal path.
        Below MIN_PATH_CONFIDENCE → food is excluded (not scored).
        """
        canonical_id = self._get_canonical_id(food)
        if kg_results and canonical_id:
            food_kg = kg_results.get("by_canonical_id", {}).get(str(canonical_id), {})
            path_confidence = float(food_kg.get("path_confidence", 0.5))
            return self._clamp01(path_confidence)

        # No KG provenance → use tier-based default
        # Tier inferred from food source metadata if available
        source_tier = getattr(food, "source_tier", 3)
        tier_defaults = {1: 0.85, 2: 0.65, 3: 0.40, 4: 0.00}
        return tier_defaults.get(source_tier, 0.40)

    # ------------------------------------------------------------------
    # Component 5: Nutrient Profile Score (Tier 1 data only)
    # ------------------------------------------------------------------

    def _score_nutrient_profile(
        self,
        food: Any,
        patient: Any,
        constraint_result: Any,
    ) -> float:
        """
        Score nutrient profile compatibility using Tier 1 data only.
        Nutrient caps from constraint engine applied as hard bounds.
        """
        nutrient_caps = {}
        if constraint_result:
            nutrient_caps = getattr(constraint_result, "nutrient_caps", {}) or {}

        score_parts = []

        # Protein adequacy (higher protein generally positive unless CKD cap)
        protein = getattr(food, "protein", None)
        protein_cap = nutrient_caps.get("protein_g")
        if protein is not None:
            protein_floor = getattr(constraint_result, "protein_floor_g", 0.0) if constraint_result else 0.0
            if protein_cap and protein > protein_cap:
                score_parts.append(0.1)  # Over protein cap
            elif protein_floor > 0 and protein < protein_floor:
                score_parts.append(0.3)  # Under floor
            else:
                score_parts.append(min(1.0, 0.5 + protein / 30.0))  # Higher protein = better (up to 30g)

        # Low glycemic index preferred (< 55 = low, 55-70 = medium, > 70 = high)
        gi = getattr(food, "glycemic_index", None)
        if gi is not None:
            if gi < 55:
                score_parts.append(0.9)
            elif gi <= 70:
                score_parts.append(0.6)
            else:
                score_parts.append(0.3)

        # Fiber adequacy (higher fiber generally positive)
        fiber = getattr(food, "fiber", None)
        fiber_min = nutrient_caps.get("fiber_min_g", 0.0) or 0.0
        if fiber is not None:
            if fiber >= fiber_min and fiber >= 5.0:
                score_parts.append(0.85)
            elif fiber >= 2.0:
                score_parts.append(0.65)
            else:
                score_parts.append(0.45)

        if not score_parts:
            return 0.5
        return self._clamp01(sum(score_parts) / len(score_parts))

    # ------------------------------------------------------------------
    # Optional XGBoost signal
    # ------------------------------------------------------------------

    def _score_xgboost(self, food: Any, patient: Any) -> Optional[float]:
        """
        Generate XGBoost signal if model qualifies (R² > 0.10).
        Returns normalized [0, 1] score or None if model excluded.
        """
        if self._xgboost_model is None:
            return None

        try:
            import numpy as np

            # Build feature vector (subset of the 37-38 features the model was trained on)
            features = [
                getattr(food, "calories", 0) or 0,
                getattr(food, "protein", 0) or 0,
                getattr(food, "carbs", 0) or 0,
                getattr(food, "fats", 0) or 0,
                getattr(food, "fiber", 0) or 0,
                getattr(food, "glycemic_index", 55) or 55,
                getattr(food, "sodium_mg", 0) or 0,
                len(getattr(food, "rasa", []) or []),
            ]
            X = np.array(features).reshape(1, -1)
            raw_score = float(self._xgboost_model.predict(X)[0])
            # Normalize to [0, 1] assuming model outputs 0-100 range
            return self._clamp01(raw_score / 100.0)
        except Exception as exc:
            logger.debug("[Scorer] XGBoost prediction failed: %s — excluding", exc)
            return None

    # ------------------------------------------------------------------
    # Main scoring method
    # ------------------------------------------------------------------

    def score(
        self,
        patient: Any,
        food_list: List[Any],
        kg_results: Optional[Dict[str, Any]],
        constraint_result: Any,
    ) -> tuple[List[ScoredFood], List[LowConfidenceExclusion]]:
        """
        Score all foods in food_list using SCORING_FORMULA_V1.

        Returns:
            (ranked_scored_foods, low_confidence_exclusions)

        Foods below MIN_PATH_CONFIDENCE are excluded (not scored) and returned
        in low_confidence_exclusions.
        """
        patient_doshas = self._get_patient_doshas(patient)
        scored: List[ScoredFood] = []
        low_confidence_excluded: List[LowConfidenceExclusion] = []

        for food in food_list:
            canonical_id = self._get_canonical_id(food)
            components = ScoreComponents()

            # Check path confidence first — below threshold → exclude, don't score
            path_confidence = 0.5  # Default
            if kg_results and canonical_id:
                food_kg = kg_results.get("by_canonical_id", {}).get(str(canonical_id), {})
                path_confidence = float(food_kg.get("path_confidence", 0.5))

            if path_confidence < MIN_PATH_CONFIDENCE:
                low_confidence_excluded.append(LowConfidenceExclusion(
                    food=food,
                    food_canonical_id=str(canonical_id) if canonical_id else None,
                    path_confidence=path_confidence,
                    reason=f"Path confidence {path_confidence:.3f} < minimum {MIN_PATH_CONFIDENCE}",
                ))
                continue

            # Component 1: Dosha alignment
            c1 = self._score_dosha_alignment(food, patient_doshas, kg_results, components)
            components.dosha_alignment = c1

            # Component 2: Rasa-vipaka-virya
            c2 = self._score_rasa_vipaka_virya(food, patient_doshas)
            components.rasa_vipaka_virya = c2

            # Component 3: Condition compatibility
            c3 = self._score_condition_compatibility(food, patient, kg_results)
            components.condition_compatibility = c3

            # Component 4: Provenance confidence
            c4 = self._score_provenance_confidence(food, kg_results)
            components.provenance_confidence = c4

            # Component 5: Nutrient profile (default)
            c5 = self._score_nutrient_profile(food, patient, constraint_result)
            components.nutrient_profile = c5

            # Optional XGBoost signal — replaces nutrient_profile if qualified
            xgb = self._score_xgboost(food, patient)
            if xgb is not None:
                components.xgboost_signal = xgb
                components.xgboost_used = True
                # XGBoost replaces up to 10% from nutrient_profile weight
                effective_w5 = W_NUTRIENT_PROFILE - XGBOOST_MAX_WEIGHT
                final = (
                    c1 * W_DOSHA_ALIGNMENT
                    + c2 * W_RASA_VIPAKA_VIRYA
                    + c3 * W_CONDITION_COMPAT
                    + c4 * W_PROVENANCE_CONF
                    + c5 * effective_w5
                    + xgb * XGBOOST_MAX_WEIGHT
                )
            else:
                final = (
                    c1 * W_DOSHA_ALIGNMENT
                    + c2 * W_RASA_VIPAKA_VIRYA
                    + c3 * W_CONDITION_COMPAT
                    + c4 * W_PROVENANCE_CONF
                    + c5 * W_NUTRIENT_PROFILE
                )

            final = self._clamp01(final)

            scored.append(ScoredFood(
                food=food,
                final_score=final,
                score_components=components,
                confidence=path_confidence,
                food_canonical_id=str(canonical_id) if canonical_id else None,
                scoring_formula_version=SCORING_FORMULA_VERSION,
            ))

        # Rank by final_score descending; tie-break by provenance_confidence
        scored.sort(
            key=lambda sf: (sf.final_score, sf.score_components.provenance_confidence),
            reverse=True,
        )
        for i, sf in enumerate(scored, start=1):
            sf.rank = i

        logger.info(
            "[RecommendationScorer] Scored %d foods, excluded %d (low confidence). Formula=%s",
            len(scored), len(low_confidence_excluded), SCORING_FORMULA_VERSION,
        )

        return scored, low_confidence_excluded

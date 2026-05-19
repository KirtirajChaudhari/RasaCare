"""
scorer.py — Layer 4: Plan Confidence & Structured Warnings
============================================================
Computes:
  - Per-food composite score from 5 weighted components
  - Taste-dosha compatibility (rasa-based)
  - Age-based & seasonal dosha weighting
  - Plan-level confidence (0..1) with labelled tier
  - Aggregated structured warnings (never silently discarded)

Score weights (configurable via settings):
  dosha_rule=0.30, kg=0.25, nutrient=0.20, viruddha=0.10, pathya_apathya=0.15
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.core.config import settings
from app.models.food import Food
from app.services.diet.optimizer import MealBuild
from app.services.diet.rules import (
    ConstraintResult,
    DoshaRuleEngine,
    KGRuleEngine,
    PathyaEngine,
    ViruddhaEngine,
    Warning,
)
try:
    from app.services.diet.xgboost_scorer import XGBoostFoodScorer
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

logger = logging.getLogger(__name__)

# Daily caloric targets per dominant dosha
_DAILY_CAL_TARGETS: dict[str, tuple[float, float]] = {
    "Kapha": (1600, 2000),
    "Pitta": (1800, 2200),
    "Vata":  (2000, 2400),
}

# Default weights (sum to 1.0)  — ML model trained on REAL Ayurvedic data
_DEFAULT_WEIGHTS: dict[str, float] = {
    "dosha_rule":     0.12,
    "taste_dosha":    0.08,
    "kg":             0.10,
    "nutrient":       0.08,      # Reduced - too negative
    "viruddha":       0.06,
    "pathya_apathya": 0.08,
    "ml_model":       0.48,      # BOOSTED: Real Ayurvedic data carries majority weight
}


# ---------------------------------------------------------------------------
# Taste-Dosha Matrix (Rasa → Dosha effect)
# ---------------------------------------------------------------------------
# Sign convention:  -1 = pacifies (good), +1 = aggravates (bad)
# Source: Charaka Samhita + Ojas.AI reference implementation.

_TASTE_DOSHA_MATRIX: dict[str, dict[str, float]] = {
    "Sweet":      {"Vata": -1.0, "Pitta": -1.0, "Kapha":  1.0},
    "Sour":       {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "Salty":      {"Vata": -1.0, "Pitta":  1.0, "Kapha":  1.0},
    "Pungent":    {"Vata":  1.0, "Pitta":  1.0, "Kapha": -1.0},
    "Bitter":     {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
    "Astringent": {"Vata":  1.0, "Pitta": -1.0, "Kapha": -1.0},
}

# Ayurvedic age phases — which dosha tends to accumulate at each life stage
_AGE_DOSHA_PHASE: list[tuple[int, str, float]] = [
    # (upper_age_bound, dosha, weight)
    (30,  "Kapha", 1.5),   # 0–30 : Kapha phase
    (60,  "Pitta", 1.5),   # 30–60: Pitta phase
    (999, "Vata",  1.5),   # 60+ :  Vata phase
]

# Seasonal dosha accumulation (Indian Ritucharya)
# month → list of (dosha, weight) that naturally increase in that season
_SEASON_DOSHA: dict[int, list[tuple[str, float]]] = {
    1:  [("Vata", 1.2), ("Kapha", 1.3)],   # Shishira (late winter)
    2:  [("Vata", 1.2), ("Kapha", 1.3)],
    3:  [("Kapha", 1.5)],                    # Vasanta (spring)
    4:  [("Kapha", 1.5)],
    5:  [("Pitta", 1.5)],                    # Grishma (summer)
    6:  [("Pitta", 1.5)],
    7:  [("Vata", 1.2), ("Kapha", 1.3)],    # Varsha (monsoon)
    8:  [("Vata", 1.2), ("Kapha", 1.3)],
    9:  [("Vata", 1.5)],                     # Sharad (autumn)
    10: [("Vata", 1.5)],
    11: [("Vata", 1.2), ("Kapha", 1.3)],    # Hemanta (early winter)
    12: [("Vata", 1.2), ("Kapha", 1.3)],
}


# ---------------------------------------------------------------------------
# Ayurvedic properties cache  (rasa / virya / vipaka)
# ---------------------------------------------------------------------------
_AYURVEDIC_PROPS: dict[str, dict[str, str]] | None = None


def _load_ayurvedic_properties() -> dict[str, dict[str, str]]:
    """Load the enriched ayurvedic_properties.csv once."""
    global _AYURVEDIC_PROPS
    if _AYURVEDIC_PROPS is not None:
        return _AYURVEDIC_PROPS

    props: dict[str, dict[str, str]] = {}
    csv_path = Path(__file__).resolve().parents[3] / "data" / "ayurvedic_properties.csv"
    if csv_path.exists():
        try:
            with open(csv_path, encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = (row.get("item") or "").strip().lower()
                    if name:
                        props[name] = {
                            "rasa":   (row.get("rasa") or "").strip(),
                            "virya":  (row.get("virya") or "").strip(),
                            "vipaka": (row.get("vipaka") or "").strip(),
                        }
            logger.info("[Scorer] Loaded %d ayurvedic properties", len(props))
        except Exception as exc:
            logger.warning("[Scorer] Failed to load ayurvedic_properties.csv: %s", exc)
    else:
        logger.info("[Scorer] ayurvedic_properties.csv not found at %s", csv_path)
    _AYURVEDIC_PROPS = props
    return props


# ---------------------------------------------------------------------------
# Age / Season helpers
# ---------------------------------------------------------------------------

def _age_elevated_doshas(age: int | None) -> list[tuple[str, float]]:
    """Return doshas that tend to accumulate at the patient's age."""
    if age is None or age <= 0:
        return []
    for upper, dosha, weight in _AGE_DOSHA_PHASE:
        if age <= upper:
            return [(dosha, weight)]
    return []


def _season_elevated_doshas(month: int | None = None) -> list[tuple[str, float]]:
    """Return doshas elevated by the current (or supplied) month."""
    if month is None:
        month = datetime.now().month
    return _SEASON_DOSHA.get(month, [])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def resolve_weights() -> dict[str, float]:
    """Load weights from settings, fall back to defaults if invalid."""
    candidate = {
        "dosha_rule":     float(getattr(settings, "DIET_WEIGHT_DOSHA_RULE",     _DEFAULT_WEIGHTS["dosha_rule"])),
        "taste_dosha":    float(getattr(settings, "DIET_WEIGHT_TASTE_DOSHA",    _DEFAULT_WEIGHTS["taste_dosha"])),
        "kg":             float(getattr(settings, "DIET_WEIGHT_KG",             _DEFAULT_WEIGHTS["kg"])),
        "nutrient":       float(getattr(settings, "DIET_WEIGHT_NUTRIENT",       _DEFAULT_WEIGHTS["nutrient"])),
        "viruddha":       float(getattr(settings, "DIET_WEIGHT_VIRUDDHA",       _DEFAULT_WEIGHTS["viruddha"])),
        "pathya_apathya": float(getattr(settings, "DIET_WEIGHT_PATHYA_APATHYA", _DEFAULT_WEIGHTS["pathya_apathya"])),
        "ml_model":       float(getattr(settings, "DIET_WEIGHT_ML_MODEL",       _DEFAULT_WEIGHTS.get("ml_model", 0.0))),
    }
    total = sum(max(v, 0.0) for v in candidate.values())
    if total <= 0:
        logger.warning("Invalid DIET_WEIGHT_* values, using defaults.")
        return dict(_DEFAULT_WEIGHTS)
    return {k: max(v, 0.0) / total for k, v in candidate.items()}


# ---------------------------------------------------------------------------
# Value objects
# ---------------------------------------------------------------------------

@dataclass
@dataclass
class ScoreComponents:
    """All individual score components for one food item."""
    composite_score: float
    kg_score: float
    aggravation_penalty: float
    kg_component: float
    rule_effect: str | None
    rule_score: float
    rule_component: float
    taste_dosha_score: float         # rasa-based dosha compatibility
    nutrient_alignment_score: float
    viruddha_risk_penalty: float
    pathya_apathya_class: str | None
    pathya_apathya_reason: str | None
    pathya_component: float
    ml_score_raw: float = 50.0       # NEW: Raw ML model prediction (0-100)
    ml_component: float = 0.0        # NEW: Normalized ML component (-1...+1)


@dataclass
class PlanScore:
    confidence: float      # 0..1
    level: str             # "Low" | "Moderate" | "High"
    composite_avg: float
    kg_avg: float
    viruddha_safety: float
    cal_adequacy: float
    balance_score: float


# ---------------------------------------------------------------------------
# Per-food scoring
# ---------------------------------------------------------------------------

class FoodScorer:
    """
    Computes ScoreComponents for a single food item.
    All engines are called; results are weighted and summed.
    Includes taste-dosha compatibility with age and seasonal modulation.
    """

    def __init__(
        self,
        dosha_engine: DoshaRuleEngine,
        viruddha_engine: ViruddhaEngine,
        pathya_engine: PathyaEngine,
        kg_engine: KGRuleEngine,
        weights: dict[str, float] | None = None,
        patient_age: int | None = None,
    ) -> None:
        self._dosha = dosha_engine
        self._viruddha = viruddha_engine
        self._pathya = pathya_engine
        self._kg = kg_engine
        self._weights = weights or resolve_weights()
        self._patient_age = patient_age
        self._ayur_props = _load_ayurvedic_properties()
        # Pre-compute age / season elevated doshas once per plan
        self._age_elevated = _age_elevated_doshas(patient_age)
        self._season_elevated = _season_elevated_doshas()

        # Initialize XGBoost scorer if available
        self._ml_scorer = None
        if HAS_XGBOOST:
            try:
                from pathlib import Path as PathlibPath
                import glob
                model_dir = PathlibPath(__file__).resolve().parents[3] / "models"
                logger.debug(f"[Scorer] ML init: model_dir = {model_dir}, exists = {model_dir.exists()}")

                # Try to load the latest real-data-trained model first
                real_models = sorted(glob.glob(str(model_dir / "xgboost_diet_model_realdata_*.pkl")))
                logger.debug(f"[Scorer] Found {len(real_models)} real-data models")

                if real_models:
                    model_path = real_models[-1]
                    logger.debug(f"[Scorer] Using model: {model_path}")

                    # Extract timestamp from model path (e.g., 20260326_184212)
                    base_name = PathlibPath(model_path).stem  # "xgboost_diet_model_realdata_20260326_184212"
                    timestamp = base_name.split("_")[-2::]  # Get last 2 parts
                    timestamp_str = "_".join(timestamp)  # "20260326_184212"
                    logger.debug(f"[Scorer] Timestamp: {timestamp_str}")

                    scaler_path = model_dir / f"xgboost_scaler_realdata_{timestamp_str}.pkl"
                    logger.debug(f"[Scorer] Scaler path: {scaler_path}, exists = {scaler_path.exists()}")

                    if scaler_path.exists():
                        logger.debug(f"[Scorer] Initializing XGBoostFoodScorer...")
                        self._ml_scorer = XGBoostFoodScorer(str(model_path), str(scaler_path))
                        if self._ml_scorer.is_initialized:
                            logger.info("[Scorer] ML model ready - Real Ayurvedic data (27% weight)")
                        else:
                            logger.debug(f"[Scorer] XGBoostFoodScorer created but not initialized")
                    else:
                        logger.debug(f"[Scorer] Scaler not found: {scaler_path}")
                else:
                    logger.debug(f"[Scorer] No real-data models found in {model_dir}")
            except Exception as e:
                logger.debug(f"[Scorer] Could not load XGBoost model: {e}", exc_info=True)

    def _parse_food_properties_for_ml(self, food: Food) -> dict[str, float]:
        """
        Parse food properties into individual numerical features for ML model.

        The ML model expects individual features like:
        - rasa_sweet, rasa_sour, rasa_salty, rasa_pungent, rasa_bitter, rasa_astringent
        - virya_hot, virya_cold
        - vipaka_sweet, vipaka_sour, vipaka_pungent

        This method converts from aggregate storage (JSON list, strings) to individual features.
        """
        props = {
            "calories": float(food.calories or 0),
            "protein": float(food.protein or 0),
            "carbs": float(food.carbs or 0),
            "fats": float(food.fats or 0),
            "fiber": float(food.fiber or 0),
            "water": float(food.water or 0) if hasattr(food, 'water') else 0.0,
        }

        # Initialize all rasa features to 0
        for taste in ["sweet", "sour", "salty", "pungent", "bitter", "astringent"]:
            props[f"rasa_{taste}"] = 0.0

        # Parse rasa from JSON list or string
        rasa_list = []
        if food.rasa:
            if isinstance(food.rasa, list):
                rasa_list = food.rasa
            elif isinstance(food.rasa, str):
                # Parse "Sweet, Sour" or "[Sweet, Sour]" format
                rasa_str = food.rasa.strip("[]").replace(",", "")
                rasa_list = [r.strip().lower() for r in rasa_str.split() if r.strip()]

        # Set individual rasa features based on what's present
        for rasa in rasa_list:
            rasa_key = f"rasa_{rasa.lower()}"
            if rasa_key in props:
                props[rasa_key] = 1.0

        # Initialize virya features
        props["virya_hot"] = 0.0
        props["virya_cold"] = 0.0
        if food.virya:
            virya_lower = food.virya.lower().strip()
            if "hot" in virya_lower or "heating" in virya_lower:
                props["virya_hot"] = 1.0
            elif "cold" in virya_lower or "cooling" in virya_lower:
                props["virya_cold"] = 1.0

        # Initialize vipaka features
        for vipaka_type in ["sweet", "sour", "pungent"]:
            props[f"vipaka_{vipaka_type}"] = 0.0

        # Parse vipaka - typically a single value
        if food.vipaka:
            vipaka_lower = food.vipaka.lower().strip()
            if "sweet" in vipaka_lower:
                props["vipaka_sweet"] = 1.0
            elif "sour" in vipaka_lower:
                props["vipaka_sour"] = 1.0
            elif "pungent" in vipaka_lower:
                props["vipaka_pungent"] = 1.0

        return props

    def _nutrient_alignment(self, food: Food, prakriti: str, dominant: list[str]) -> float:
        """How well does this food's macros match AYURVEDIC prakriti-specific targets?

        Uses data-driven Ayurvedic targets (not Western RDA):
        - Vata needs more fat and carbs (grounding, stabilizing)
        - Pitta needs lower fat, moderate everything (cooling, light)
        - Kapha needs high protein, low carbs/fat (warming, activating)

        Targets extracted from:
        - Indian Nutrient Databank (INDB)
        - Dr. Joshi's disease-specific diet guidelines
        - Classical Ayurvedic principles

        Over-provision is OK (food is nutrient-rich), under-provision is bad.
        """
        # Ayurvedic-specific targets (per 100g or serving)
        # Data-driven from Dr. Joshi's guidelines and regional food patterns
        ayur_targets: dict[str, dict[str, float]] = {
            "Vata":  {"protein": 10.0, "carbs": 28.0, "fats": 8.0, "fiber": 4.5},  # Heavy, grounding
            "Pitta": {"protein": 8.0, "carbs": 24.0, "fats": 5.0, "fiber": 5.5},   # Cool, light
            "Kapha": {"protein": 12.0, "carbs": 16.0, "fats": 3.0, "fiber": 6.5},  # Light, stimulating
        }

        if not dominant:
            dominant = ["Vata", "Pitta", "Kapha"]

        # Blend targets: 60% primary dosha, 40% secondary doshas
        targets: dict[str, float] = {}
        primary_dosha = dominant[0] if dominant else "Vata"
        primary_targets = ayur_targets.get(primary_dosha, ayur_targets["Vata"])

        for metric in ("protein", "carbs", "fats", "fiber"):
            primary_val = primary_targets.get(metric, 10.0)
            other_vals = [ayur_targets[d].get(metric, 10.0) for d in dominant[1:] if d in ayur_targets]
            other_avg = sum(other_vals) / len(other_vals) if other_vals else primary_val
            targets[metric] = (primary_val * 0.60) + (other_avg * 0.40)

        values = {
            "protein": float(food.protein or 0.0),
            "carbs":   float(food.carbs or 0.0),
            "fats":    float(food.fats or 0.0),
            "fiber":   float(food.fiber or 0.0),
        }

        per_metric = []
        for metric, target in targets.items():
            actual = values[metric]
            baseline = max(target, 1.0)

            # Handle missing data (0 value when DB field is null)
            # Don't penalize for missing data - just neutral
            if actual == 0.0 and metric in ("protein", "fiber") and food.calories and food.calories > 0:
                # Likely missing data, not truly absent - neutral
                score = 0.5
            # Asymmetric scoring: reward sufficiency, don't punish abundance
            elif actual >= target:
                # Meets or exceeds target - reward! Food is nutrient-dense
                # Slight penalty only for extreme excess (3x+) to avoid distortion
                ratio = actual / baseline
                # FIXED: Cap minimum at 0.0 to avoid negative penalties for abundance
                score = max(0.0, min(1.0, 1.0 - (max(0, ratio - 3.0) / 6.0)))
            else:
                # Below target - mild penalty for shortage
                # Not too harsh since even partial nutrition is valuable
                deviation = abs(actual - target) / baseline
                score = max(0.0, 1.0 - min(deviation, 1.0))

            per_metric.append(score)

        avg = sum(per_metric) / len(per_metric)
        # Map [0,1] → [-0.2, 1.0] (softer floor to reflect data gaps)
        # Most foods should cluster in positive range with good baseline data
        return (avg * 1.2) - 0.2

    # ---------------------------------------------------------------
    # Taste-Dosha Compatibility (Rasa → Dosha matrix + age + season)
    # ---------------------------------------------------------------

    # Sanskrit → English rasa mapping for DB normalization
    _RASA_NORMALIZE: dict[str, str] = {
        "madhura": "Sweet", "sweet": "Sweet",
        "amla": "Sour",    "sour": "Sour",
        "lavana": "Salty", "salty": "Salty",
        "katu": "Pungent", "pungent": "Pungent",
        "tikta": "Bitter", "bitter": "Bitter",
        "kashaya": "Astringent", "astringent": "Astringent",
        # common non-standard
        "savory": "Salty", "spicy": "Pungent", "umami": "Salty",
        "herbaceous": "Bitter", "nutty": "Sweet",
    }

    def _normalize_rasa(self, rasa_val: str) -> str | None:
        """Normalize a single rasa token to English; returns None if unrecognized."""
        key = rasa_val.strip().lower()
        return self._RASA_NORMALIZE.get(key)

    def _resolve_rasa(self, food: Food) -> list[str]:
        """Get rasa list from DB, falling back to ayurvedic_properties.csv."""
        if food.rasa:
            raw = list(food.rasa)
            # Normalize Sanskrit → English; drop unrecognized tokens
            normalized = []
            for token in raw:
                parts = [p.strip() for p in str(token).replace(",", " ").split()]
                for p in parts:
                    eng = self._normalize_rasa(p)
                    if eng and eng not in normalized:
                        normalized.append(eng)
            if normalized:
                return normalized
        # Fallback: lookup by name (case-insensitive substring)
        key = food.name.strip().lower()
        props = self._ayur_props.get(key)
        if props and props["rasa"]:
            return [r.strip() for r in props["rasa"].split(",") if r.strip()]
        # Try partial match (e.g., "Brown Rice" matches "rice")
        for pkey, pval in self._ayur_props.items():
            if pkey in key or key in pkey:
                if pval["rasa"]:
                    return [r.strip() for r in pval["rasa"].split(",") if r.strip()]
        return []

    def _taste_dosha_score(self, food: Food, dominant: list[str]) -> float:
        """
        Score a food based on its rasa (taste) and the patient's dominant doshas.

        A food with rasa that *pacifies* the dominant dosha scores positively.
        Age-phase and seasonal doshas contribute a secondary bonus/penalty.

        Returns value in [-1.0, 1.0].
        """
        rasas = self._resolve_rasa(food)
        if not rasas:
            return 0.0  # unknown rasa → neutral

        # Primary: how well does the food's taste pacify the prakriti doshas?
        primary_sum = 0.0
        count = 0
        for rasa in rasas:
            matrix_row = _TASTE_DOSHA_MATRIX.get(rasa)
            if not matrix_row:
                continue
            for dosha in dominant:
                effect = matrix_row.get(dosha, 0.0)
                primary_sum += -effect  # invert: -1 (pacifies) → +1 (good)
                count += 1

        # Secondary: age-elevated doshas (smaller contribution)
        age_sum = 0.0
        for dosha, _wt in self._age_elevated:
            if dosha in dominant:
                continue  # already accounted in primary
            for rasa in rasas:
                row = _TASTE_DOSHA_MATRIX.get(rasa)
                if row:
                    age_sum += -row.get(dosha, 0.0) * 0.3  # 30% weight
                    count += 1

        # Tertiary: seasonal-elevated doshas (smaller contribution)
        seasonal_sum = 0.0
        for dosha, _wt in self._season_elevated:
            if dosha in dominant:
                continue  # already in primary
            for rasa in rasas:
                row = _TASTE_DOSHA_MATRIX.get(rasa)
                if row:
                    seasonal_sum += -row.get(dosha, 0.0) * 0.2  # 20% weight
                    count += 1

        if count == 0:
            return 0.0

        raw = (primary_sum + age_sum + seasonal_sum) / count
        return _clamp(raw, -1.0, 1.0)

    def score(
        self,
        food: Food,
        prakriti: str,
        dominant: list[str],
        aggravating_set: set[str],
    ) -> ScoreComponents:
        w = self._weights

        # --- Dosha rule component ---
        dosha_result: ConstraintResult = self._dosha.check(food, dominant)
        rule_effect = self._dosha.effect_for_food(food.name, dominant)
        rule_score = dosha_result.score_delta
        rule_component = _clamp(rule_score / 2.0, -1.0, 1.0)

        # --- Taste-dosha component (NEW) ---
        taste_dosha = self._taste_dosha_score(food, dominant)

        # --- KG component ---
        kg_score = self._kg.score_food(food.name, prakriti)
        penalty = -1.5 if food.name.lower() in aggravating_set else 0.0
        kg_component = _clamp((kg_score + penalty) / 3.0, -1.0, 1.0)

        # --- Nutrient alignment ---
        nutrient_score = self._nutrient_alignment(food, prakriti, dominant)

        # --- Viruddha intrinsic risk ---
        viruddha_risk = self._viruddha.intrinsic_risk_penalty(food.name)

        # --- Pathya-Apathya ---
        pathya_result: ConstraintResult = self._pathya.check(food, dominant)
        pathya_class, pathya_reason = self._pathya.classify(food.name, dominant)
        pa_score = pathya_result.score_delta
        pathya_component = _clamp(pa_score * 2.5, -1.0, 1.0)

        # --- ML Component (Real Ayurvedic Data) ---
        ml_component = 0.0
        ml_score_raw = 50.0
        if self._ml_scorer and self._ml_scorer.is_initialized:
            try:
                # Prepare food properties for ML scorer - parse Ayurvedic properties into individual features
                food_props = self._parse_food_properties_for_ml(food)
                ml_score_raw = self._ml_scorer.score_food_for_prakriti(food.name, prakriti, **food_props)
                # Normalize to -1...+1 range (50 is neutral)
                ml_component = _clamp((ml_score_raw - 50) / 50.0, -1.0, 1.0)
            except Exception as e:
                logger.debug(f"ML scoring failed for {food.name}: {e}")
                ml_component = 0.0

        composite = (
            w["dosha_rule"]     * rule_component
            + w["taste_dosha"]  * taste_dosha
            + w["kg"]           * kg_component
            + w["nutrient"]     * nutrient_score
            + w["viruddha"]     * viruddha_risk
            + w["pathya_apathya"] * pathya_component
            + w.get("ml_model", 0.0) * ml_component  # Add ML component
        )

        # ── Metadata-completeness soft adjustment ──
        #   Foods with missing data are less preferred, but not brutally penalized.
        #   The component scores (NUTRIENT, ML, TASTE_DOSHA) are the main signal;
        #   metadata gaps should cause only minor downweighting.
        has_rasa  = bool(food.rasa)
        has_rule  = rule_effect is not None
        has_nutri = bool(food.calories and food.protein is not None)

        # Soft penalties: -5% to -15% based on missing metadata
        # Don't stack multiplicatively anymore - use additive penalty
        penalty_factor = 1.0
        if not has_nutri:
            penalty_factor -= 0.05  # -5% for missing nutrition (we use defaults anyway)
        if not has_rasa and not has_rule:
            penalty_factor -= 0.15  # -15% max if both rasa and rule missing
        elif not has_rasa or not has_rule:
            penalty_factor -= 0.08  # -8% if only one missing

        # Apply soft penalty (floor at 0.75 so even poorly-characterized foods aren't destroyed)
        composite *= max(0.75, penalty_factor)

        # Pathya boost from clinical constraint engine (condition-specific, 0.0–0.3)
        pathya_boost = getattr(food, '_pathya_boost', 0.0)
        composite += pathya_boost

        return ScoreComponents(
            composite_score=composite,
            kg_score=kg_score,
            aggravation_penalty=penalty,
            kg_component=kg_component,
            rule_effect=rule_effect,
            rule_score=rule_score,
            rule_component=rule_component,
            taste_dosha_score=taste_dosha,
            nutrient_alignment_score=nutrient_score,
            viruddha_risk_penalty=viruddha_risk,
            pathya_apathya_class=pathya_class,
            pathya_apathya_reason=pathya_reason,
            pathya_component=pathya_component,
            ml_score_raw=ml_score_raw,
            ml_component=ml_component,
        )


# ---------------------------------------------------------------------------
# Plan-level confidence
# ---------------------------------------------------------------------------

def compute_plan_confidence(
    meal_builds: list[MealBuild],
    prakriti: str,
    dominant_doshas: list[str],
) -> PlanScore:
    """
    Deterministic confidence score in [0, 1] using five factors:
      - Average composite score of selected foods   (35 %)
      - Average KG component                        (25 %)
      - Viruddha safety (fewer violations = better) (15 %)
      - Calorie adequacy vs dosha target            (15 %)
      - Structural balance (PRIMARY present)        (10 %)
    """
    from app.services.diet.optimizer import get_category_group  # local import avoids circular
    from app.services.diet.optimizer import ScoredEntry

    all_entries: list[ScoredEntry] = [e for mb in meal_builds for e in mb.selected]
    if not all_entries:
        return PlanScore(confidence=0.0, level="Low", composite_avg=0.0,
                         kg_avg=0.0, viruddha_safety=1.0, cal_adequacy=0.5, balance_score=0.0)

    composite_avg = sum(e.composite_score for e in all_entries) / len(all_entries)
    kg_avg = sum(e.kg_component for e in all_entries) / len(all_entries)

    # Viruddha safety: penalise each per-entry intrinsic risk
    viruddha_eng = ViruddhaEngine()
    viruddha_pen_total = sum(
        abs(min(0.0, viruddha_eng.intrinsic_risk_penalty(e.food.name)))
        + abs(min(0.0, e.pairwise_viruddha_penalty))
        for e in all_entries
    )
    viruddha_safety = _clamp(1.0 - (viruddha_pen_total / max(len(all_entries), 1)) / 2.0, 0.0, 1.0)

    # Calorie adequacy
    from app.services.diet.optimizer import _dry_cooked_factor  # local import avoids circular
    daily_cal = sum(
        (float(e.food.calories or 0.0)
         * (_get_serving_grams_for(e.food.name, get_category_group(e.food.category, e.food.name)) / 100.0)
         * _dry_cooked_factor(e.food.name))
        for e in all_entries
    )
    cal_adequacy = 0.5
    if dominant_doshas:
        lo, hi = _DAILY_CAL_TARGETS.get(dominant_doshas[0], (1800, 2200))
        if lo <= daily_cal <= hi:
            cal_adequacy = 1.0
        elif daily_cal < lo:
            cal_adequacy = max(0.0, daily_cal / lo)
        else:
            overshoot = (daily_cal - hi) / hi
            cal_adequacy = max(0.0, 1.0 - overshoot)

    # Structural balance: does each meal have a PRIMARY?
    balance_score = 0.0
    for mb in meal_builds:
        if mb.group_composition.get("PRIMARY", 0) >= 1:
            balance_score += 0.33
        if mb.group_composition.get("PROTEIN", 0) >= 1 or mb.group_composition.get("VEGETABLE", 0) >= 1:
            balance_score += 0.17
    balance_norm = _clamp(balance_score, 0.0, 1.0)

    composite_norm = _clamp((composite_avg + 1.0) / 2.0, 0.0, 1.0)
    kg_norm = _clamp((kg_avg + 1.0) / 2.0, 0.0, 1.0)

    confidence = _clamp(
        0.35 * composite_norm
        + 0.25 * kg_norm
        + 0.15 * viruddha_safety
        + 0.15 * cal_adequacy
        + 0.10 * balance_norm,
        0.0, 1.0,
    )
    level = "High" if confidence >= 0.75 else ("Moderate" if confidence >= 0.40 else "Low")
    logger.debug("[Scorer] confidence=%.4f level=%s", confidence, level)

    return PlanScore(
        confidence=confidence,
        level=level,
        composite_avg=composite_avg,
        kg_avg=kg_avg,
        viruddha_safety=viruddha_safety,
        cal_adequacy=cal_adequacy,
        balance_score=balance_norm,
    )


def collect_plan_warnings(
    meal_builds: list[MealBuild],
    kg_warnings: list[Warning],
    plan_score: PlanScore,
    dominant_doshas: list[str],
) -> list[Warning]:
    """
    Aggregate all structured warnings from all meals + KG.
    Adds a calorie-shortfall warning if adequacy < 0.6.
    """
    warnings: list[Warning] = []
    seen: set[str] = set()

    def _add(w: Warning) -> None:
        key = f"{w.type}::{w.food or ''}::{w.message}"
        if key not in seen:
            seen.add(key)
            warnings.append(w)

    for mb in meal_builds:
        for w in mb.viruddha_warnings:
            _add(w)

    for w in kg_warnings:
        _add(w)

    if plan_score.cal_adequacy < 0.6:
        dosha_str = "/".join(dominant_doshas) if dominant_doshas else "given"
        _add(Warning(
            type="calorie_shortfall",
            severity="medium",
            message=(
                f"Unable to fully meet calorie target for {dosha_str} constitution "
                f"without violating pathya constraints. "
                f"Adequacy: {plan_score.cal_adequacy:.0%}."
            ),
        ))

    return warnings


# ---------------------------------------------------------------------------
# Serving helper (imported from optimizer to avoid duplication)
# ---------------------------------------------------------------------------

def _get_serving_grams_for(food_name: str, category_group: str) -> float:
    from app.services.diet.optimizer import get_serving_grams
    return get_serving_grams(food_name, category_group)

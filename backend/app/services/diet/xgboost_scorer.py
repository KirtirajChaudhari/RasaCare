"""
XGBoost Integration Layer for Diet Generation
==============================================

Integrates the trained XGBoost model into the existing diet generation pipeline.
Replaces/augments the traditional scoring system with ML-driven food selection.

Usage:
    from app.services.diet.xgboost_scorer import XGBoostFoodScorer
    scorer = XGBoostFoodScorer()
    score = scorer.score_food_for_prakriti(food, prakriti)
"""

import pickle
import json
import logging
import numpy as np
from pathlib import Path
from typing import Optional, Dict
import xgboost as xgb
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


class XGBoostFoodScorer:
    """Uses trained XGBoost model to score foods for patient constitution."""

    def __init__(self, model_path: Optional[str] = None, scaler_path: Optional[str] = None):
        """Initialize with pre-trained model."""
        self.model = None
        self.scaler = None
        self.feature_names = []
        self.is_initialized = False

        if model_path and scaler_path:
            self._load_model(model_path, scaler_path)

    def _load_model(self, model_path: str, scaler_path: str):
        """Load XGBoost model and scaler from disk."""
        try:
            with open(model_path, "rb") as f:
                self.model = pickle.load(f)

            with open(scaler_path, "rb") as f:
                self.scaler = pickle.load(f)

            self.is_initialized = True
            logger.info(f"✓ Loaded XGBoost model from {model_path}")
        except Exception as e:
            logger.warning(f"Failed to load XGBoost model: {e}")
            self.is_initialized = False

    def score_food_for_prakriti(
        self,
        food_name: str,
        prakriti: str,
        **food_properties: Dict,
    ) -> float:
        """
        Score a food for patient's prakriti using XGBoost.

        Args:
            food_name: Name of food
            prakriti: Patient's prakriti (Vata/Pitta/Kapha)
            **food_properties: Extracted food features (rasa, virya, nutrients, etc.)

        Returns:
            Score 0-100
        """
        if not self.is_initialized:
            logger.warning("XGBoost model not initialized, returning neutral score")
            return 50.0

        try:
            # Build feature vector
            features = self._build_feature_vector(prakriti, food_properties)

            # Scale
            features_scaled = self.scaler.transform([features])

            # Predict
            score = self.model.predict(features_scaled)[0]

            # Clamp to 0-100
            return float(np.clip(score, 0, 100))

        except Exception as e:
            logger.warning(f"XGBoost scoring failed for {food_name}: {e}")
            return 50.0

    def _build_feature_vector(self, prakriti: str, food_properties: Dict) -> np.ndarray:
        """Build feature vector matching training features (20 exactly)."""
        features = []

        # 1. Disease encoding (1 feature) - use 0 for unknown disease
        # Will be set during diet generation time
        features.append(0)

        # 2. Prakriti encoding (1 feature) - single int: Vata=1, Pitta=2, Kapha=3
        prakriti_map = {"Vata": 1, "Pitta": 2, "Kapha": 3}
        prakriti_code = float(prakriti_map.get(prakriti, 0))
        features.append(prakriti_code)

        # 3-8. Nutritional features (6)
        cal = float(food_properties.get("calories", 0))
        prot = float(food_properties.get("protein", 0))
        carbs = float(food_properties.get("carbs", 0))
        fats = float(food_properties.get("fats", 0))
        fiber = float(food_properties.get("fiber", 0))
        water = float(food_properties.get("water", 0))
        features.extend([cal, prot, carbs, fats, fiber, water])

        # 9-14. Rasa features (6)
        for taste in ["sweet", "sour", "salty", "pungent", "bitter", "astringent"]:
            features.append(float(food_properties.get(f"rasa_{taste}", 0)))

        # 15-16. Virya features (2)
        features.append(float(food_properties.get("virya_hot", 0)))
        features.append(float(food_properties.get("virya_cold", 0)))

        # 17-19. Vipaka features (3)
        for vipaka in ["sweet", "sour", "pungent"]:
            features.append(float(food_properties.get(f"vipaka_{vipaka}", 0)))

        # 20. Digestibility (1)
        features.append(0.5)  # Default neutral digestibility

        assert len(features) == 20, f"Feature count mismatch: got {len(features)}, expected 20"
        return np.array(features, dtype=np.float32)


class HybridFoodScorer:
    """
    Combines traditional rule-based scoring with XGBoost ML scoring.
    Uses weighted ensemble for best of both worlds.
    """

    def __init__(self, xgboost_weight: float = 0.6, rules_weight: float = 0.4):
        """
        Initialize hybrid scorer.

        Args:
            xgboost_weight: Weight for ML model (0-1)
            rules_weight: Weight for rules-based (0-1)
        """
        self.xgboost_scorer = XGBoostFoodScorer()
        self.xgboost_weight = xgboost_weight
        self.rules_weight = rules_weight

        # Verify weights sum to 1
        total = xgboost_weight + rules_weight
        self.xgboost_weight /= total
        self.rules_weight /= total

    def score_hybrid(
        self,
        food_name: str,
        prakriti: str,
        rules_score: float,  # from traditional rules engine
        food_properties: Dict,
    ) -> Dict:
        """
        Calculate hybrid score using both methods.

        Returns:
            {
                "hybrid_score": float,
                "xgboost_score": float,
                "rules_score": float,
                "weights": {"xgboost": float, "rules": float}
            }
        """
        # Get XGBoost score
        xgb_score = self.xgboost_scorer.score_food_for_prakriti(food_name, prakriti, **food_properties)

        # Normalize rules score to 0-100 if needed
        if rules_score < 0:
            rules_score_norm = (rules_score + 1) / 2 * 100  # -1 to 1 -> 0 to 100
        else:
            rules_score_norm = rules_score

        # Weighted combination
        hybrid_score = (
            self.xgboost_weight * xgb_score +
            self.rules_weight * rules_score_norm
        )

        return {
            "hybrid_score": float(hybrid_score),
            "xgboost_score": float(xgb_score),
            "rules_score": float(rules_score_norm),
            "ml_contribution": float(self.xgboost_weight * 100),
            "rules_contribution": float(self.rules_weight * 100),
        }

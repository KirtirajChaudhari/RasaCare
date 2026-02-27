"""
diet/ — Refactored Ayurvedic Diet Generator
=============================================
Layer 1: repository  — pure DB access (FoodRepository, PatientRepository)
Layer 2: rules       — rule engines (DoshaRuleEngine, ViruddhaEngine, PathyaEngine, KGEngine)
Layer 3: optimizer   — deterministic meal builder (no randomness)
Layer 4: scorer      — structured confidence + warnings
Layer 5: presenter   — output formatting
Layer 6: generator   — thin orchestrator (public API: DietGenerator)
"""

from .generator import DietGenerator

__all__ = ["DietGenerator"]

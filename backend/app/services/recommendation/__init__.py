"""
RasaCare Recommendation Engine — Stage 5
=========================================
Stage 5 dependencies (must be built and available):
  - backend/canonicalization/ (Stage 2)
  - backend/kg/v2/ (Stage 4)
  - backend/app/services/diet/clinical_constraints.py (Stage 1 find, Stage 5 activation)

Execution layer dependency order:
  ContraindicationEngine → ClinicalConstraintEngine → RecommendationScorer
  → ExplainabilityEngine → RecommendationTraceEngine
  ClinicianOverrideSystem (independent governance layer)
  RecommendationPipeline (orchestrates all above)
  SafetyTestSuite (validates all above)

PRINCIPLE 1 — CONSTRAINT-FIRST: Unsafe entities never reach the scorer.
PRINCIPLE 2 — BIOMEDICAL OVERRIDES AYURVEDIC: Encoded in ContraindicationEngine.
PRINCIPLE 3 — LLMs NEVER AUTHORITATIVE: No LLM in core pipeline.
PRINCIPLE 4 — CONSERVATIVE FAILURE MODE: Abstain, never hallucinate certainty.
PRINCIPLE 5 — DRUG-FOOD STUB: Medications → PHARMACIST_REVIEW_REQUIRED, never fabricated rules.
"""

from .CONTRAINDICATION_ENGINE import ContraindicationEngine, ContraindicationResult
from .CLINICAL_CONSTRAINT_ENGINE import ClinicalConstraintEngine, ClinicalConstraintResult
from .RECOMMENDATION_SCORER import RecommendationScorer, ScoredFood, SCORING_FORMULA_VERSION
from .EXPLAINABILITY_ENGINE import ExplainabilityEngine, Explanation, RECOMMENDATION_DISCLAIMER
from .RECOMMENDATION_TRACE_ENGINE import RecommendationTraceEngine, RecommendationTrace
from .CLINICIAN_OVERRIDE_SYSTEM import ClinicianOverrideSystem, OverrideRecord, OverrideType
from .RECOMMENDATION_PIPELINE import RecommendationPipeline, RecommendationResult, PipelineError

__all__ = [
    "ContraindicationEngine",
    "ContraindicationResult",
    "ClinicalConstraintEngine",
    "ClinicalConstraintResult",
    "RecommendationScorer",
    "ScoredFood",
    "SCORING_FORMULA_VERSION",
    "ExplainabilityEngine",
    "Explanation",
    "RECOMMENDATION_DISCLAIMER",
    "RecommendationTraceEngine",
    "RecommendationTrace",
    "ClinicianOverrideSystem",
    "OverrideRecord",
    "OverrideType",
    "RecommendationPipeline",
    "RecommendationResult",
    "PipelineError",
]

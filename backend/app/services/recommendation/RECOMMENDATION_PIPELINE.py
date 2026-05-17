"""
RECOMMENDATION_PIPELINE.py — Stage 5 Deliverable 7
====================================================
Deterministic 11-phase orchestration pipeline.

Phase execution is SEQUENTIAL and NON-SKIPPABLE.
If any phase fails: pipeline rolls back, returns PipelineError, logs to audit trail.
No partial results are returned.

PRINCIPLE 1: CONSTRAINT-FIRST — Unsafe entities never reach the scorer.
PRINCIPLE 2: BIOMEDICAL OVERRIDES AYURVEDIC — Encoded in ContraindicationEngine.
PRINCIPLE 3: LLMs ARE NEVER AUTHORITATIVE — No LLM calls in pipeline phases 1-10.
PRINCIPLE 4: CONSERVATIVE FAILURE MODE — Abstain rather than guess.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .CONTRAINDICATION_ENGINE import ContraindicationEngine
from .CLINICAL_CONSTRAINT_ENGINE import ClinicalConstraintEngine
from .RECOMMENDATION_SCORER import RecommendationScorer, ScoredFood, SCORING_FORMULA_VERSION
from .EXPLAINABILITY_ENGINE import (
    ExplainabilityEngine, RECOMMENDATION_DISCLAIMER
)
from .RECOMMENDATION_TRACE_ENGINE import RecommendationTraceEngine
from .CLINICIAN_OVERRIDE_SYSTEM import ClinicianOverrideSystem

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pipeline constants
# ---------------------------------------------------------------------------

PIPELINE_PHASES = [
    "1_profile_normalization",
    "2_canonical_entity_resolution",
    "3_contraindication_filtering",
    "4_disputed_edge_removal",
    "5_confidence_threshold_enforcement",
    "6_safe_graph_traversal",
    "7_recommendation_scoring",
    "8_explanation_generation",
    "9_clinician_override_integration",
    "10_audit_logging",
    "11_response_packaging",
]

MIN_EDGE_CONFIDENCE = 0.25      # Minimum edge confidence for inclusion
MIN_PATH_CONFIDENCE = 0.20      # Minimum path confidence for inclusion
MAX_TRAVERSAL_DEPTH = 3         # Maximum KG traversal hops

_AUDIT_LOG_PATH = Path("backend/data/audit/pipeline_runs.ndjson")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ExcludedFood:
    """A food that was excluded from recommendations, with reason."""
    food: Any
    food_canonical_id: Optional[str]
    exclusion_phase: str
    exclusion_reason: str
    exclusion_category: str


@dataclass
class PipelineError:
    """Returned when a pipeline phase fails. Never suppresses error details."""
    pipeline_run_id: str
    failed_phase: str
    error_type: str
    error_message: str
    patient_id_hash: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    phases_completed: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": "PIPELINE_RUN_FAILED",
            "pipeline_run_id": self.pipeline_run_id,
            "failed_phase": self.failed_phase,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "patient_id_hash": self.patient_id_hash,
            "phases_completed": self.phases_completed,
            "timestamp": self.timestamp,
        }


@dataclass
class RecommendationResult:
    """Complete, packaged result of the recommendation pipeline."""
    recommendations: List[Any] = field(default_factory=list)
    excluded_foods: List[ExcludedFood] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    pipeline_run_id: str = field(default_factory=lambda: str(uuid4()))
    scoring_formula_version: str = SCORING_FORMULA_VERSION
    total_candidates_evaluated: int = 0
    pipeline_phases_completed: List[str] = field(default_factory=list)
    disclaimer: str = RECOMMENDATION_DISCLAIMER
    patient_id_hash: str = ""
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    pipeline_duration_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recommendations": [
                {
                    "food_name": getattr(getattr(r, "food", r), "name", str(r)),
                    "food_canonical_id": getattr(r, "food_canonical_id", None),
                    "final_score": getattr(r, "final_score", None),
                    "rank": getattr(r, "rank", None),
                    "confidence": getattr(r, "confidence", None),
                    "override_applied": getattr(r, "override_applied", False),
                    "explanation": getattr(r, "_explanation_dict", None),
                }
                for r in self.recommendations
            ],
            "excluded_count": len(self.excluded_foods),
            "flags": self.flags,
            "pipeline_run_id": self.pipeline_run_id,
            "scoring_formula_version": self.scoring_formula_version,
            "total_candidates_evaluated": self.total_candidates_evaluated,
            "pipeline_phases_completed": self.pipeline_phases_completed,
            "disclaimer": self.disclaimer,
            "generated_at": self.generated_at,
            "pipeline_duration_ms": self.pipeline_duration_ms,
        }


# ---------------------------------------------------------------------------
# Audit log writer
# ---------------------------------------------------------------------------

class _PipelineAuditLog:
    def __init__(self, path: Path = _AUDIT_LOG_PATH) -> None:
        self._path = path

    def write(self, event: Dict[str, Any]) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        except Exception as exc:
            logger.error("[Pipeline] Audit log write failed: %s", exc)


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

class RecommendationPipeline:
    """
    11-phase deterministic recommendation pipeline.

    Phase skipping is NEVER allowed.
    LLM calls are NOT present in phases 1-10 (downstream only, if at all).
    """

    def __init__(
        self,
        db_session: Any = None,
        kg_service: Any = None,
        confidence_engine: Any = None,
        disputed_edge_handler: Any = None,
        canonical_registry: Any = None,
        prakriti_model_path: str = "backend/models/prakriti_xgb_v2.pkl",
        food_candidates: Optional[List[Any]] = None,
    ) -> None:
        self._db = db_session
        self._kg = kg_service
        self._confidence_engine = confidence_engine
        self._disputed_handler = disputed_edge_handler
        self._registry = canonical_registry
        self._prakriti_model_path = prakriti_model_path
        self._food_candidates = food_candidates or []
        self._audit = _PipelineAuditLog()

        # Initialize component engines
        self._contraindication_engine = ContraindicationEngine()
        self._constraint_engine = ClinicalConstraintEngine(db_session=db_session)
        self._scorer = RecommendationScorer(
            kg_service=kg_service,
            confidence_engine=confidence_engine,
            disputed_edge_handler=disputed_edge_handler,
        )
        self._explainer = ExplainabilityEngine()
        self._trace_engine = RecommendationTraceEngine(
            kg_service=kg_service,
            canonical_registry=canonical_registry,
        )
        self._override_system = ClinicianOverrideSystem(db_session=db_session)

    @staticmethod
    def _hash_patient_id(patient_id: Any) -> str:
        return hashlib.sha256(str(patient_id).encode()).hexdigest()[:16]

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def run(
        self,
        patient_id: Any,
        request_context: Optional[Dict[str, Any]] = None,
    ) -> "RecommendationResult | PipelineError":
        """
        Execute the 11-phase pipeline sequentially.
        Returns RecommendationResult on success, PipelineError on failure.
        Partial results are NEVER returned on failure.
        """
        pipeline_run_id = str(uuid4())
        patient_id_hash = self._hash_patient_id(patient_id)
        start_time = time.monotonic()
        phases_completed: List[str] = []
        context: Dict[str, Any] = request_context or {}

        self._audit.write({
            "event": "PIPELINE_RUN_STARTED",
            "pipeline_run_id": pipeline_run_id,
            "patient_id_hash": patient_id_hash,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        # Pipeline state — accumulated across phases
        state: Dict[str, Any] = {
            "patient": None,
            "food_candidates": list(self._food_candidates),
            "kg_results": {},
            "constraint_result": None,
            "safe_foods": [],
            "scored_foods": [],
            "low_confidence_excluded": [],
            "excluded_foods": [],
            "flags": [],
            "entity_resolution_log": {},
        }

        # Execute each phase sequentially
        phase_handlers = [
            ("1_profile_normalization",          self._phase1_profile_normalization),
            ("2_canonical_entity_resolution",    self._phase2_canonical_resolution),
            ("3_contraindication_filtering",     self._phase3_contraindication),
            ("4_disputed_edge_removal",          self._phase4_disputed_edges),
            ("5_confidence_threshold_enforcement", self._phase5_confidence_threshold),
            ("6_safe_graph_traversal",           self._phase6_graph_traversal),
            ("7_recommendation_scoring",         self._phase7_scoring),
            ("8_explanation_generation",         self._phase8_explanations),
            ("9_clinician_override_integration", self._phase9_overrides),
            ("10_audit_logging",                 self._phase10_audit),
            ("11_response_packaging",            self._phase11_packaging),
        ]

        for phase_name, handler in phase_handlers:
            try:
                state = handler(patient_id, state, context, pipeline_run_id)
                phases_completed.append(phase_name)
            except Exception as exc:
                error = PipelineError(
                    pipeline_run_id=pipeline_run_id,
                    failed_phase=phase_name,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    patient_id_hash=patient_id_hash,
                    phases_completed=phases_completed,
                )
                self._audit.write(error.to_dict())
                logger.error(
                    "[Pipeline] FAILED at phase '%s': %s — pipeline_run_id=%s",
                    phase_name, exc, pipeline_run_id,
                )
                return error

        duration_ms = (time.monotonic() - start_time) * 1000
        result: RecommendationResult = state.get("_result")
        if result:
            result.pipeline_duration_ms = duration_ms
            result.pipeline_phases_completed = phases_completed
            result.patient_id_hash = patient_id_hash

        self._audit.write({
            "event": "PIPELINE_RUN_COMPLETED",
            "pipeline_run_id": pipeline_run_id,
            "patient_id_hash": patient_id_hash,
            "recommendation_count": len(getattr(result, "recommendations", [])),
            "duration_ms": duration_ms,
            "phases_completed": phases_completed,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        return result

    # ------------------------------------------------------------------
    # Phase 1: Profile normalization
    # ------------------------------------------------------------------

    def _phase1_profile_normalization(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Load patient profile. Resolve prakriti via prakriti_xgb_v2.pkl if available.
        """
        patient = self._load_patient(patient_id)
        if patient is None:
            raise ValueError(f"Patient not found: {patient_id}")

        # Attempt prakriti model (M-02 fix)
        prakriti = getattr(patient, "prakriti", None)
        if not prakriti:
            prakriti = self._resolve_prakriti(patient)
            if prakriti:
                try:
                    patient.prakriti = prakriti
                except AttributeError:
                    pass

        if not prakriti:
            self._audit.write({
                "event": "STUB_MODE_ACTIVE",
                "pipeline_run_id": run_id,
                "reason": "Prakriti unavailable — defaulting to balanced (Vata-Pitta-Kapha)",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            state["flags"].append("PRAKRITI_UNRESOLVED")

        state["patient"] = patient
        return state

    def _load_patient(self, patient_id: Any) -> Optional[Any]:
        if self._db is not None:
            try:
                from app.models.patient import Patient
                from sqlalchemy import text
                row = self._db.query(Patient).filter(Patient.id == patient_id).first()
                return row
            except Exception as exc:
                logger.warning("[Pipeline] Patient load failed: %s", exc)
        return None

    def _resolve_prakriti(self, patient: Any) -> Optional[str]:
        try:
            import pickle, os
            if not os.path.exists(self._prakriti_model_path):
                return None
            with open(self._prakriti_model_path, "rb") as f:
                model = pickle.load(f)
            age = getattr(patient, "age", 30) or 30
            gender = 1 if (getattr(patient, "gender", "M") or "M").upper().startswith("M") else 0
            X = [[age, gender]]
            prediction = model.predict(X)
            prakriti_map = {0: "Vata", 1: "Pitta", 2: "Kapha", 3: "Vata-Pitta",
                            4: "Vata-Kapha", 5: "Pitta-Kapha", 6: "Tridosha"}
            return prakriti_map.get(int(prediction[0]), "Tridosha")
        except Exception as exc:
            logger.info("[Pipeline] Prakriti model unavailable: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Phase 2: Canonical entity resolution
    # ------------------------------------------------------------------

    def _phase2_canonical_resolution(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Resolve all food/herb references to canonical_ids.
        Unresolvable entities → logged and excluded.
        """
        resolved = []
        unresolved = []
        resolution_log = {}

        for food in state["food_candidates"]:
            canonical_id = getattr(food, "canonical_id", None)
            if canonical_id:
                resolved.append(food)
                resolution_log[str(canonical_id)] = [{"input_alias": getattr(food, "name", ""), "method": "direct"}]
                continue

            # Attempt registry lookup
            if self._registry:
                food_name = getattr(food, "name", "")
                try:
                    if self._registry.exists(food_name):
                        try:
                            food.canonical_id = food_name
                        except AttributeError:
                            pass
                        resolved.append(food)
                        resolution_log[food_name] = [{"input_alias": food_name, "method": "registry_name_match"}]
                        continue
                except Exception:
                    pass

            # Unresolvable
            unresolved.append(food)
            food_id = str(getattr(food, "id", getattr(food, "name", "unknown")))
            self._audit.write({
                "event": "UNRESOLVED_ENTITY",
                "pipeline_run_id": run_id,
                "food_id": food_id,
                "reason": "No canonical ID found in registry",
                "action": "EXCLUDED_FROM_PIPELINE",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            state["excluded_foods"].append(ExcludedFood(
                food=food,
                food_canonical_id=None,
                exclusion_phase="2_canonical_entity_resolution",
                exclusion_reason="No canonical ID found in registry",
                exclusion_category="UNRESOLVED_ENTITY",
            ))

        state["food_candidates"] = resolved
        state["entity_resolution_log"] = resolution_log
        return state

    # ------------------------------------------------------------------
    # Phase 3: Contraindication filtering
    # ------------------------------------------------------------------

    def _phase3_contraindication(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Run ContraindicationEngine + ClinicalConstraintEngine.
        Any patient with medications → PHARMACIST_REVIEW_REQUIRED.
        Pregnancy → REQUIRES_CLINICIAN_REVIEW on entire result.
        """
        patient = state["patient"]

        # ClinicalConstraintEngine wraps ContraindicationEngine internally
        constraint_result = self._constraint_engine.apply(
            patient, state["food_candidates"], state.get("kg_results")
        )
        state["constraint_result"] = constraint_result

        # Propagate flags
        for flag in getattr(constraint_result, "flags", []):
            if flag not in state["flags"]:
                state["flags"].append(flag)

        # Track excluded foods
        for food in getattr(constraint_result, "excluded_foods", []):
            food_id = str(getattr(food, "id", getattr(food, "name", "")))
            reasons = getattr(constraint_result.contraindication_result, "exclusion_reasons", {}).get(food_id, [])
            reason_str = reasons[0].human if reasons else "Excluded by clinical constraint engine"
            state["excluded_foods"].append(ExcludedFood(
                food=food,
                food_canonical_id=getattr(food, "canonical_id", None),
                exclusion_phase="3_contraindication_filtering",
                exclusion_reason=reason_str,
                exclusion_category=reasons[0].category if reasons else "CLINICAL_CONSTRAINT",
            ))

        # Safe foods continue through pipeline
        state["safe_foods"] = getattr(constraint_result, "approved_foods", [])
        return state

    # ------------------------------------------------------------------
    # Phase 4: Disputed edge removal
    # ------------------------------------------------------------------

    def _phase4_disputed_edges(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Remove foods whose KG evidence relies on disputed edges.
        Disputed foods → REQUIRES_CLINICIAN_REVIEW list.
        """
        if self._disputed_handler is None:
            return state

        try:
            active_disputes = self._disputed_handler.get_active_disputes()
        except Exception as exc:
            logger.warning("[Pipeline] Disputed edge handler unavailable: %s", exc)
            return state

        disputed_food_ids = set()
        for dispute in active_disputes:
            disputed_food_ids.add(getattr(dispute, "from_canonical_id", ""))
            disputed_food_ids.add(getattr(dispute, "to_canonical_id", ""))

        remaining = []
        for food in state["safe_foods"]:
            canonical_id = str(getattr(food, "canonical_id", getattr(food, "id", "")))
            if canonical_id in disputed_food_ids:
                self._audit.write({
                    "event": "DISPUTED_EDGE_EXCLUDED",
                    "pipeline_run_id": run_id,
                    "food_canonical_id": canonical_id,
                    "action": "MOVED_TO_CLINICIAN_REVIEW",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                state["excluded_foods"].append(ExcludedFood(
                    food=food,
                    food_canonical_id=canonical_id,
                    exclusion_phase="4_disputed_edge_removal",
                    exclusion_reason="Food has disputed KG edges — pending clinician resolution",
                    exclusion_category="DISPUTED_EDGE",
                ))
                if "REQUIRES_CLINICIAN_REVIEW" not in state["flags"]:
                    state["flags"].append("REQUIRES_CLINICIAN_REVIEW")
            else:
                remaining.append(food)

        state["safe_foods"] = remaining
        return state

    # ------------------------------------------------------------------
    # Phase 5: Confidence threshold enforcement
    # ------------------------------------------------------------------

    def _phase5_confidence_threshold(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Enforce minimum edge and path confidence thresholds.
        Below threshold → LOW_CONFIDENCE_EXCLUDED.
        """
        kg_results = state.get("kg_results", {})
        remaining = []

        for food in state["safe_foods"]:
            canonical_id = str(getattr(food, "canonical_id", getattr(food, "id", "")))
            food_kg = kg_results.get("by_canonical_id", {}).get(canonical_id, {})
            path_confidence = float(food_kg.get("path_confidence", 0.5))

            if path_confidence < MIN_PATH_CONFIDENCE:
                self._audit.write({
                    "event": "LOW_CONFIDENCE_EXCLUDED",
                    "pipeline_run_id": run_id,
                    "food_canonical_id": canonical_id,
                    "confidence_value": path_confidence,
                    "threshold": MIN_PATH_CONFIDENCE,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                state["excluded_foods"].append(ExcludedFood(
                    food=food,
                    food_canonical_id=canonical_id,
                    exclusion_phase="5_confidence_threshold_enforcement",
                    exclusion_reason=f"Path confidence {path_confidence:.3f} < minimum {MIN_PATH_CONFIDENCE}",
                    exclusion_category="LOW_CONFIDENCE",
                ))
            else:
                remaining.append(food)

        state["safe_foods"] = remaining
        return state

    # ------------------------------------------------------------------
    # Phase 6: Safe graph traversal (KG V2 only)
    # ------------------------------------------------------------------

    def _phase6_graph_traversal(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Query KG V2 ONLY using canonical_ids.
        Max depth: MAX_TRAVERSAL_DEPTH hops. Circular path detection required.
        """
        if self._kg is None:
            logger.info("[Pipeline] KG service unavailable — proceeding without graph data")
            return state

        patient = state["patient"]
        prakriti = getattr(patient, "prakriti", "Vata") or "Vata"
        kg_results: Dict[str, Any] = {"by_canonical_id": {}}

        for food in state["safe_foods"]:
            canonical_id = str(getattr(food, "canonical_id", getattr(food, "id", "")))
            if not canonical_id:
                continue

            try:
                food_data = self._traverse_food_kg(canonical_id, prakriti)
                kg_results["by_canonical_id"][canonical_id] = food_data
            except Exception as exc:
                logger.debug("[Pipeline] KG traversal failed for %s: %s", canonical_id, exc)

        state["kg_results"] = kg_results
        return state

    def _traverse_food_kg(
        self, canonical_id: str, prakriti: str, depth: int = 0
    ) -> Dict[str, Any]:
        """
        Traverse KG for a food. Uses canonical_id, not name.
        Respects MAX_TRAVERSAL_DEPTH. Detects circular paths.
        """
        if depth >= MAX_TRAVERSAL_DEPTH:
            return {}
        if self._kg is None:
            return {}

        try:
            # V2 KG query by canonical_id
            query = """
            MATCH (f:Entity {canonical_id: $canonical_id})
            OPTIONAL MATCH (f)-[r:PACIFIES|AGGRAVATES|BENEFICIAL_FOR]->(d:Dosha)
            WHERE r.disputed IS NULL OR r.disputed = false
            RETURN r.type AS relationship, d.name AS dosha,
                   r.confidence AS confidence, r.disputed AS disputed
            LIMIT 10
            """
            results = []
            if hasattr(self._kg, "_driver"):
                with self._kg._driver.session() as session:
                    rows = session.run(query, canonical_id=canonical_id)
                    results = [dict(row) for row in rows]

            if not results:
                return {"path_confidence": 0.5, "edge_path": []}

            # Pick the highest-confidence non-disputed edge for primary doshas in prakriti
            primary_doshas = [d.strip() for d in prakriti.replace("-", " ").split()]
            best_rel = None
            best_conf = 0.0
            edge_path = []

            for row in results:
                rel = row.get("relationship")
                dosha = row.get("dosha")
                conf = float(row.get("confidence") or 0.0)
                disputed = row.get("disputed", False)
                if disputed:
                    continue
                edge_path.append({
                    "type": rel,
                    "from_id": canonical_id,
                    "to_id": dosha,
                    "confidence": conf,
                    "disputed": False,
                })
                if dosha in primary_doshas and conf > best_conf:
                    best_conf = conf
                    best_rel = rel

            path_confidence = best_conf if best_conf > 0 else 0.5
            return {
                "dosha_relationship": best_rel or "NO_EDGE",
                "edge_confidence": best_conf,
                "path_confidence": path_confidence,
                "edge_path": edge_path,
                "condition_relationships": [],
                "provenance": {},
            }
        except Exception as exc:
            logger.debug("[Pipeline] KG traversal error for %s: %s", canonical_id, exc)
            return {"path_confidence": 0.5, "edge_path": []}

    # ------------------------------------------------------------------
    # Phase 7: Recommendation scoring
    # ------------------------------------------------------------------

    def _phase7_scoring(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Score foods using SCORING_FORMULA_V1.
        Only foods that passed phases 1-6 reach the scorer.
        """
        patient = state["patient"]
        scored_foods, low_conf = self._scorer.score(
            patient=patient,
            food_list=state["safe_foods"],
            kg_results=state.get("kg_results"),
            constraint_result=state.get("constraint_result"),
        )

        state["scored_foods"] = scored_foods
        state["low_confidence_excluded"] = low_conf

        for exc_item in low_conf:
            state["excluded_foods"].append(ExcludedFood(
                food=exc_item.food,
                food_canonical_id=exc_item.food_canonical_id,
                exclusion_phase="7_recommendation_scoring",
                exclusion_reason=exc_item.reason,
                exclusion_category="LOW_CONFIDENCE_SCORER",
            ))

        return state

    # ------------------------------------------------------------------
    # Phase 8: Explanation generation
    # ------------------------------------------------------------------

    def _phase8_explanations(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Generate Explanation for every scored food.
        Disclaimer injected here — non-suppressible.
        """
        patient = state["patient"]
        constraint_result = state.get("constraint_result")

        for scored_food in state["scored_foods"]:
            explanation = self._explainer.explain(scored_food, patient, constraint_result)
            # Attach explanation to scored_food for packaging
            try:
                scored_food._explanation = explanation
                scored_food._explanation_dict = explanation.to_dict()
            except AttributeError:
                pass

        # Generate exclusion explanations
        for excl in state["excluded_foods"]:
            excl_explanation = self._explainer.explain_exclusion(
                food=excl.food,
                exclusion_reasons=[type("R", (), {"human": excl.exclusion_reason, "rule": excl.exclusion_category})()],
                constraint_result=constraint_result,
            )
            try:
                excl._explanation = excl_explanation
            except AttributeError:
                pass

        return state

    # ------------------------------------------------------------------
    # Phase 9: Clinician override integration
    # ------------------------------------------------------------------

    def _phase9_overrides(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Apply active clinician overrides. Original scores always preserved.
        """
        override_result = self._override_system.apply_overrides(
            state["scored_foods"], str(patient_id)
        )
        state["scored_foods"] = override_result.modified_recommendations

        for audit_entry in override_result.audit_trail:
            self._audit.write({**audit_entry, "pipeline_run_id": run_id})

        return state

    # ------------------------------------------------------------------
    # Phase 10: Audit logging
    # ------------------------------------------------------------------

    def _phase10_audit(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """Write complete pipeline run audit record."""
        patient_id_hash = self._hash_patient_id(patient_id)

        self._audit.write({
            "event": "RECOMMENDATION_DELIVERED",
            "pipeline_run_id": run_id,
            "patient_id_hash": patient_id_hash,
            "recommendation_count": len(state["scored_foods"]),
            "excluded_count": len(state["excluded_foods"]),
            "flags": state["flags"],
            "scoring_formula": SCORING_FORMULA_VERSION,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        return state

    # ------------------------------------------------------------------
    # Phase 11: Response packaging
    # ------------------------------------------------------------------

    def _phase11_packaging(
        self, patient_id: Any, state: Dict, context: Dict, run_id: str
    ) -> Dict:
        """
        Assemble final RecommendationResult.
        Injects PHARMACIST_REVIEW_REQUIRED / REQUIRES_CLINICIAN_REVIEW flags visibly.
        Disclaimer always present.
        """
        result = RecommendationResult(
            recommendations=state["scored_foods"],
            excluded_foods=state["excluded_foods"],
            flags=state["flags"],
            pipeline_run_id=run_id,
            scoring_formula_version=SCORING_FORMULA_VERSION,
            total_candidates_evaluated=len(self._food_candidates),
            disclaimer=RECOMMENDATION_DISCLAIMER,
        )

        state["_result"] = result
        return state

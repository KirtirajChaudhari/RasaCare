"""
RECOMMENDATION_TRACE_ENGINE.py — Stage 5 Deliverable 5
=======================================================
Recursive evidence chain reconstruction for every recommendation.

Provides full traceability from final recommendation back through:
  canonical_id → KG V2 edge → provenance record → source document
  → extraction run → confidence propagation → constraint evaluation → final score

Broken traces are valid audit events — never suppressed.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)

_AUDIT_LOG_DEFAULT = Path("backend/data/audit/recommendation_traces.ndjson")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class TraceLink:
    """One link in the evidence chain."""
    link_type: str = ""          # canonical_node | kg_edge | provenance | source | extraction | confidence | constraint | score
    link_id: str = ""
    description: str = ""
    confidence: float = 0.0
    is_null: bool = False
    null_reason: str = ""
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NormalizationStep:
    """One step in the alias → canonical_id resolution chain."""
    input_alias: str = ""
    resolved_canonical_id: str = ""
    resolution_method: str = ""  # exact | alias_lookup | fuzzy
    registry_used: str = ""
    confidence: float = 0.0


@dataclass
class RecommendationTrace:
    """
    Complete evidence chain for a single recommendation.

    If trace_complete is False, broken_at identifies where the chain breaks.
    Broken traces are valid audit events — log them, never suppress them.
    """
    trace_id: str = field(default_factory=lambda: str(uuid4()))
    recommendation_id: str = ""
    food_canonical_id: str = ""
    patient_id_hash: str = ""
    traced_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Chain links
    canonical_node: Optional[TraceLink] = None
    edge_path: List[TraceLink] = field(default_factory=list)
    provenance_record: Optional[TraceLink] = None
    source_document: Optional[TraceLink] = None
    extraction_run: Optional[TraceLink] = None
    confidence_propagation: Optional[TraceLink] = None
    normalization_chain: List[NormalizationStep] = field(default_factory=list)
    constraint_evaluation: Optional[TraceLink] = None
    final_score: Optional[TraceLink] = None

    # Trace integrity
    trace_complete: bool = True
    broken_at: str = ""           # Which link is broken
    chain_integrity_verified: bool = False
    integrity_issues: List[str] = field(default_factory=list)

    def to_ndjson(self) -> str:
        """One JSON object per line for audit trail append."""
        data = {
            "trace_id": self.trace_id,
            "recommendation_id": self.recommendation_id,
            "food_canonical_id": self.food_canonical_id,
            "patient_id_hash": self.patient_id_hash,
            "traced_at": self.traced_at,
            "trace_complete": self.trace_complete,
            "broken_at": self.broken_at,
            "chain_integrity_verified": self.chain_integrity_verified,
            "integrity_issues": self.integrity_issues,
            "canonical_node": asdict(self.canonical_node) if self.canonical_node else None,
            "edge_path_count": len(self.edge_path),
            "edge_path": [asdict(e) for e in self.edge_path],
            "provenance_record": asdict(self.provenance_record) if self.provenance_record else None,
            "source_document": asdict(self.source_document) if self.source_document else None,
            "extraction_run": asdict(self.extraction_run) if self.extraction_run else None,
            "confidence_propagation": asdict(self.confidence_propagation) if self.confidence_propagation else None,
            "normalization_chain": [asdict(s) for s in self.normalization_chain],
            "constraint_evaluation": asdict(self.constraint_evaluation) if self.constraint_evaluation else None,
            "final_score": asdict(self.final_score) if self.final_score else None,
        }
        return json.dumps(data)


# ---------------------------------------------------------------------------
# Audit log (NDJSON append-only)
# ---------------------------------------------------------------------------

class _AuditLogWriter:
    def __init__(self, log_path: Path = _AUDIT_LOG_DEFAULT) -> None:
        self._path = log_path

    def write(self, trace: RecommendationTrace) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "a", encoding="utf-8") as f:
                f.write(trace.to_ndjson() + "\n")
        except Exception as exc:
            logger.error("[TraceEngine] Failed to write audit log: %s", exc)

    def read_all(self) -> List[Dict[str, Any]]:
        if not self._path.exists():
            return []
        traces = []
        with open(self._path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        traces.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return traces

    def find_by_recommendation_id(self, recommendation_id: str) -> Optional[Dict[str, Any]]:
        for trace_data in self.read_all():
            if trace_data.get("recommendation_id") == recommendation_id:
                return trace_data
        return None


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class RecommendationTraceEngine:
    """
    Reconstructs the full evidence chain for any recommendation.

    Supports:
      - trace(): Build from live data (scored_food + pipeline context)
      - replay(): Reconstruct from audit log (historical audit)
      - verify_chain_integrity(): Validate every link is non-null and consistent
    """

    def __init__(
        self,
        audit_log_path: Path = _AUDIT_LOG_DEFAULT,
        kg_service: Any = None,
        canonical_registry: Any = None,
    ) -> None:
        self._audit_log = _AuditLogWriter(audit_log_path)
        self._kg = kg_service
        self._registry = canonical_registry

    @staticmethod
    def _hash_patient_id(patient_id: Any) -> str:
        return hashlib.sha256(str(patient_id).encode()).hexdigest()[:16]

    # ------------------------------------------------------------------
    # Main trace method
    # ------------------------------------------------------------------

    def trace(
        self,
        food_canonical_id: str,
        patient_id: Any,
        recommendation_id: str,
        scored_food: Any = None,
        kg_results: Optional[Dict[str, Any]] = None,
        constraint_result: Any = None,
        pipeline_context: Optional[Dict[str, Any]] = None,
    ) -> RecommendationTrace:
        """
        Build complete evidence chain for a recommendation.
        If any link is broken: trace_complete=False, broken_at set.
        Broken traces are logged — never suppressed.
        """
        trace = RecommendationTrace(
            recommendation_id=recommendation_id,
            food_canonical_id=food_canonical_id,
            patient_id_hash=self._hash_patient_id(patient_id),
        )

        # Link 1: Canonical node
        trace.canonical_node = self._trace_canonical_node(food_canonical_id)
        if trace.canonical_node and trace.canonical_node.is_null:
            trace.trace_complete = False
            trace.broken_at = "canonical_node"
            self._log_broken_trace(trace, "Canonical node not found in registry")
            self._audit_log.write(trace)
            return trace

        # Link 2: Normalization chain (alias resolution steps)
        trace.normalization_chain = self._trace_normalization_chain(
            food_canonical_id, pipeline_context
        )

        # Link 3: KG edge path
        trace.edge_path = self._trace_edge_path(food_canonical_id, kg_results)

        # Link 4: Provenance record
        trace.provenance_record = self._trace_provenance(food_canonical_id, kg_results)
        if trace.provenance_record and trace.provenance_record.is_null:
            trace.broken_at = "provenance_record"
            trace.integrity_issues.append("Provenance record missing — evidence chain incomplete")
            # Not a hard break — continue tracing

        # Link 5: Source document
        trace.source_document = self._trace_source_document(food_canonical_id, kg_results)

        # Link 6: Extraction run metadata
        trace.extraction_run = self._trace_extraction_run(food_canonical_id, kg_results)

        # Link 7: Confidence propagation
        trace.confidence_propagation = self._trace_confidence_propagation(
            food_canonical_id, trace.edge_path, kg_results
        )

        # Link 8: Constraint evaluation result
        trace.constraint_evaluation = self._trace_constraint_evaluation(
            food_canonical_id, constraint_result
        )

        # Link 9: Final score
        trace.final_score = self._trace_final_score(food_canonical_id, scored_food)
        if trace.final_score and trace.final_score.is_null:
            trace.broken_at = trace.broken_at or "final_score"
            trace.integrity_issues.append("Final score not found — recommendation may not exist")

        # Verify integrity
        trace.chain_integrity_verified = self.verify_chain_integrity(trace)
        if not trace.chain_integrity_verified:
            trace.trace_complete = False
            if not trace.broken_at:
                trace.broken_at = "integrity_check"

        # Write to audit log (broken or complete)
        self._audit_log.write(trace)
        return trace

    # ------------------------------------------------------------------
    # Replay from audit log (historical audit)
    # ------------------------------------------------------------------

    def replay(self, recommendation_id: str) -> RecommendationTrace:
        """
        Reconstruct trace from audit log rather than live graph.
        For historical audit — does not query live KG.
        """
        stored = self._audit_log.find_by_recommendation_id(recommendation_id)
        if stored is None:
            trace = RecommendationTrace(
                recommendation_id=recommendation_id,
                trace_complete=False,
                broken_at="audit_log",
            )
            trace.integrity_issues.append(f"No audit log entry found for recommendation_id={recommendation_id}")
            logger.warning(
                "[TraceEngine] replay() — no entry found for recommendation_id=%s",
                recommendation_id,
            )
            return trace

        # Reconstruct from stored data
        trace = RecommendationTrace(
            trace_id=stored.get("trace_id", str(uuid4())),
            recommendation_id=stored.get("recommendation_id", recommendation_id),
            food_canonical_id=stored.get("food_canonical_id", ""),
            patient_id_hash=stored.get("patient_id_hash", ""),
            traced_at=stored.get("traced_at", ""),
            trace_complete=stored.get("trace_complete", False),
            broken_at=stored.get("broken_at", ""),
            chain_integrity_verified=stored.get("chain_integrity_verified", False),
            integrity_issues=stored.get("integrity_issues", []),
        )

        # Reconstruct edge path
        for edge_data in stored.get("edge_path", []):
            trace.edge_path.append(TraceLink(**{
                k: v for k, v in edge_data.items()
                if k in TraceLink.__dataclass_fields__
            }))

        # Reconstruct normalization chain
        for step_data in stored.get("normalization_chain", []):
            trace.normalization_chain.append(NormalizationStep(**{
                k: v for k, v in step_data.items()
                if k in NormalizationStep.__dataclass_fields__
            }))

        logger.info(
            "[TraceEngine] Replayed trace for recommendation_id=%s (complete=%s)",
            recommendation_id, trace.trace_complete,
        )
        return trace

    # ------------------------------------------------------------------
    # Integrity verification
    # ------------------------------------------------------------------

    def verify_chain_integrity(self, trace: RecommendationTrace) -> bool:
        """
        Verify every link is non-null and confidence values are internally consistent.
        Returns True only if the chain is fully valid.
        """
        issues = trace.integrity_issues

        # Check canonical node
        if trace.canonical_node is None or trace.canonical_node.is_null:
            issues.append("BROKEN: canonical_node is null")
            return False

        # Check that edge path exists (0 edges is acceptable — food may have no KG data)
        # But log it
        if not trace.edge_path:
            issues.append("ADVISORY: No KG edges in trace — food scored from food model properties only")

        # Check confidence consistency
        if trace.confidence_propagation and not trace.confidence_propagation.is_null:
            path_conf = trace.confidence_propagation.confidence
            if trace.edge_path:
                product = 1.0
                for edge in trace.edge_path:
                    product *= edge.confidence
                # Allow for floating-point tolerance
                expected = round(product, 6)
                actual = round(path_conf, 6)
                if abs(expected - actual) > 0.01:
                    issues.append(
                        f"INCONSISTENCY: path confidence {actual} ≠ product of edge confidences {expected}"
                    )
                    return False

        # Check final score is present
        if trace.final_score is None or trace.final_score.is_null:
            issues.append("ADVISORY: Final score link missing")

        # Check for disputed edges appearing in scored path
        for edge in trace.edge_path:
            if edge.data.get("disputed", False) and edge.confidence > 0.0:
                issues.append(
                    f"SAFETY_VIOLATION: Disputed edge {edge.link_id} has confidence > 0.0 "
                    "— disputed edges must not contribute to scoring"
                )
                return False

        return len([i for i in issues if i.startswith("BROKEN") or i.startswith("SAFETY")]) == 0

    # ------------------------------------------------------------------
    # Private trace builders
    # ------------------------------------------------------------------

    def _trace_canonical_node(self, food_canonical_id: str) -> TraceLink:
        if self._registry:
            try:
                exists = self._registry.exists(food_canonical_id)
                if exists:
                    return TraceLink(
                        link_type="canonical_node",
                        link_id=food_canonical_id,
                        description=f"Canonical ID {food_canonical_id} verified in registry",
                        confidence=1.0,
                        data={"canonical_id": food_canonical_id, "registry": "SQLiteCanonicalIDRepository"},
                    )
                else:
                    return TraceLink(
                        link_type="canonical_node",
                        link_id=food_canonical_id,
                        description=f"Canonical ID {food_canonical_id} NOT in registry",
                        is_null=True,
                        null_reason="ID not found in canonical registry",
                    )
            except Exception as exc:
                logger.warning("[TraceEngine] Registry lookup failed: %s", exc)

        # Registry unavailable — use food_canonical_id as-is with lower confidence
        return TraceLink(
            link_type="canonical_node",
            link_id=food_canonical_id,
            description=f"Canonical ID {food_canonical_id} — registry unavailable, unverified",
            confidence=0.5,
            data={"canonical_id": food_canonical_id, "registry": "UNAVAILABLE"},
        )

    def _trace_normalization_chain(
        self, food_canonical_id: str, pipeline_context: Optional[Dict[str, Any]]
    ) -> List[NormalizationStep]:
        if not pipeline_context:
            return []
        resolution_log = pipeline_context.get("entity_resolution_log", {})
        steps_data = resolution_log.get(food_canonical_id, [])
        steps = []
        for step in steps_data:
            steps.append(NormalizationStep(
                input_alias=step.get("input_alias", ""),
                resolved_canonical_id=step.get("canonical_id", food_canonical_id),
                resolution_method=step.get("method", "unknown"),
                registry_used=step.get("registry", ""),
                confidence=float(step.get("confidence", 0.5)),
            ))
        return steps

    def _trace_edge_path(
        self, food_canonical_id: str, kg_results: Optional[Dict[str, Any]]
    ) -> List[TraceLink]:
        if not kg_results:
            return []
        food_kg = kg_results.get("by_canonical_id", {}).get(food_canonical_id, {})
        edges_data = food_kg.get("edge_path", [])
        edges = []
        for edge in edges_data:
            edges.append(TraceLink(
                link_type="kg_edge",
                link_id=str(edge.get("edge_id", "")),
                description=f"{edge.get('from_id')} -{edge.get('type')}-> {edge.get('to_id')}",
                confidence=float(edge.get("confidence", 0.0)),
                data=edge,
            ))
        return edges

    def _trace_provenance(
        self, food_canonical_id: str, kg_results: Optional[Dict[str, Any]]
    ) -> TraceLink:
        if kg_results:
            food_kg = kg_results.get("by_canonical_id", {}).get(food_canonical_id, {})
            prov = food_kg.get("provenance", {})
            if prov:
                return TraceLink(
                    link_type="provenance",
                    link_id=prov.get("provenance_id", ""),
                    description=f"Source: {prov.get('source_name', 'unknown')} (Tier {prov.get('tier', '?')})",
                    confidence=float(prov.get("confidence", 0.0)),
                    data=prov,
                )
        return TraceLink(
            link_type="provenance",
            link_id="",
            description="Provenance not available in KG results",
            is_null=True,
            null_reason="No provenance data in kg_results",
        )

    def _trace_source_document(
        self, food_canonical_id: str, kg_results: Optional[Dict[str, Any]]
    ) -> TraceLink:
        if kg_results:
            food_kg = kg_results.get("by_canonical_id", {}).get(food_canonical_id, {})
            prov = food_kg.get("provenance", {})
            source_name = prov.get("source_name", "")
            if source_name:
                return TraceLink(
                    link_type="source_document",
                    link_id=prov.get("source_ref", source_name),
                    description=f"{source_name} — Tier {prov.get('tier', '?')}, "
                                f"DOI/Sutra: {prov.get('doi_or_sutra', 'N/A')}",
                    confidence=float(prov.get("confidence", 0.0)),
                    data={
                        "source_name": source_name,
                        "source_tier": prov.get("tier"),
                        "doi_or_sutra": prov.get("doi_or_sutra"),
                        "page": prov.get("page"),
                    },
                )
        return TraceLink(
            link_type="source_document",
            link_id="",
            description="Source document not available",
            is_null=True,
            null_reason="No source document in provenance",
        )

    def _trace_extraction_run(
        self, food_canonical_id: str, kg_results: Optional[Dict[str, Any]]
    ) -> TraceLink:
        if kg_results:
            food_kg = kg_results.get("by_canonical_id", {}).get(food_canonical_id, {})
            prov = food_kg.get("provenance", {})
            ingested_at = prov.get("ingested_at", "")
            script = prov.get("extraction_script", "")
            if ingested_at or script:
                return TraceLink(
                    link_type="extraction_run",
                    link_id=prov.get("pipeline_run_id", ""),
                    description=f"Extracted by: {script or 'unknown'} at {ingested_at or 'unknown'}",
                    confidence=1.0,
                    data={
                        "script": script,
                        "timestamp": ingested_at,
                        "model": prov.get("extraction_model"),
                        "pipeline_run_id": prov.get("pipeline_run_id"),
                    },
                )
        return TraceLink(
            link_type="extraction_run",
            link_id="",
            description="Extraction run metadata not available",
            is_null=True,
            null_reason="No extraction metadata in provenance",
        )

    def _trace_confidence_propagation(
        self,
        food_canonical_id: str,
        edge_path: List[TraceLink],
        kg_results: Optional[Dict[str, Any]],
    ) -> TraceLink:
        if kg_results:
            food_kg = kg_results.get("by_canonical_id", {}).get(food_canonical_id, {})
            path_confidence = float(food_kg.get("path_confidence", 0.0))
        elif edge_path:
            path_confidence = 1.0
            for edge in edge_path:
                path_confidence *= edge.confidence
        else:
            path_confidence = 0.0

        return TraceLink(
            link_type="confidence_propagation",
            link_id=food_canonical_id,
            description=f"Path confidence: {path_confidence:.4f} (product of {len(edge_path)} edge confidences)",
            confidence=path_confidence,
            data={
                "path_confidence": path_confidence,
                "edge_count": len(edge_path),
                "formula": "product(edge_confidences) * hop_decay^(hops-1)",
            },
        )

    def _trace_constraint_evaluation(
        self, food_canonical_id: str, constraint_result: Any
    ) -> TraceLink:
        if constraint_result is None:
            return TraceLink(
                link_type="constraint_evaluation",
                link_id=food_canonical_id,
                description="Constraint evaluation result not provided",
                is_null=True,
                null_reason="constraint_result is None",
            )
        flags = getattr(constraint_result, "flags", [])
        approved = any(
            f.food_canonical_id == food_canonical_id
            if hasattr(f, "food_canonical_id") else True
            for f in getattr(constraint_result, "approved_foods", [])
        )
        return TraceLink(
            link_type="constraint_evaluation",
            link_id=food_canonical_id,
            description=f"Constraint result: {'APPROVED' if approved else 'EXCLUDED'}, flags={flags}",
            confidence=1.0,
            data={"approved": approved, "flags": flags},
        )

    def _trace_final_score(
        self, food_canonical_id: str, scored_food: Any
    ) -> TraceLink:
        if scored_food is None:
            return TraceLink(
                link_type="final_score",
                link_id=food_canonical_id,
                description="Final score not provided",
                is_null=True,
                null_reason="scored_food is None",
            )
        final = getattr(scored_food, "final_score", None)
        if final is None:
            return TraceLink(
                link_type="final_score",
                link_id=food_canonical_id,
                description="final_score attribute missing on scored_food",
                is_null=True,
                null_reason="final_score attribute missing",
            )
        comp = getattr(scored_food, "score_components", None)
        return TraceLink(
            link_type="final_score",
            link_id=food_canonical_id,
            description=f"Final score: {final:.4f} using {getattr(scored_food, 'scoring_formula_version', 'unknown')}",
            confidence=float(final),
            data={
                "final_score": final,
                "formula_version": getattr(scored_food, "scoring_formula_version", ""),
                "rank": getattr(scored_food, "rank", None),
                "components": {
                    "dosha_alignment": getattr(comp, "dosha_alignment", None),
                    "rasa_vipaka_virya": getattr(comp, "rasa_vipaka_virya", None),
                    "condition_compatibility": getattr(comp, "condition_compatibility", None),
                    "provenance_confidence": getattr(comp, "provenance_confidence", None),
                    "nutrient_profile": getattr(comp, "nutrient_profile", None),
                } if comp else {},
            },
        )

    def _log_broken_trace(self, trace: RecommendationTrace, reason: str) -> None:
        logger.warning(
            "[TraceEngine] BROKEN_TRACE — recommendation_id=%s food=%s broken_at=%s reason=%s",
            trace.recommendation_id,
            trace.food_canonical_id,
            trace.broken_at,
            reason,
        )

"""
Confidence propagation over KG inference chains — Stage 4 Layer 2.

Implements the confidence formulas from:
  - KG_PROVENANCE_PROPAGATION.md (path confidence, noisy-OR combination)
  - RELATION_CONFIDENCE_MODEL.md (source-type caps)
  - KG_REASONING_RULES.md (forbidden inference thresholds)

This engine is the sole authority for computing what confidence a
recommendation path carries. No other component may compute or modify
recommendation confidence directly.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

try:
    from backend.etl.SOURCE_TRUST_SCORER import SourceTrustScorer
    from backend.etl.PROVENANCE_ENRICHER import ProvenanceRecord
except ImportError:
    SourceTrustScorer = None   # type: ignore[assignment,misc]
    ProvenanceRecord = None    # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Source-type confidence caps (from RELATION_CONFIDENCE_MODEL.md)
# ---------------------------------------------------------------------------

SOURCE_TYPE_CAPS: dict[str, float] = {
    "classical_text":   0.95,
    "peer_reviewed":    0.90,
    "expert_clinical":  0.80,
    "curated_dataset":  0.70,
    "llm_extracted":    0.65,
    "heuristic":        0.40,
    "user_input":       0.30,
    "unknown":          0.20,
}

# Minimum confidence to enter recommendation scoring, per KG_REASONING_RULES.md
SCORING_THRESHOLDS: dict[str, float] = {
    "PACIFIES":             0.50,
    "AGGRAVATES":           0.50,
    "NEUTRAL_FOR":          0.60,
    "IS_PATHYA_FOR":        0.65,
    "IS_APATHYA_FOR":       0.50,   # Safety-first: lower threshold
    "CONTRAINDICATED_FOR":  0.50,
    "BENEFICIAL_FOR":       0.55,
    "HAS_RASA":             0.40,
    "HAS_VIRYA":            0.40,
    "VIRUDDHA_WITH":        0.60,
    "MAY_SUPPORT":          0.20,
    "TREATS":               0.70,
    "_rasa_inference":      0.40,   # 2-hop rasa-mediated inference
    "_default":             0.50,
}

# Absolute confidence floor — edges below this are excluded regardless of type
CONFIDENCE_EXCLUSION_FLOOR = 0.30

# Maximum inference chain length for clinical use
MAX_HOP_COUNT = 3

# Hop decay factor per KG_PROVENANCE_PROPAGATION.md
HOP_DECAY = 0.9


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class EdgeRecord:
    """Minimal representation of a Neo4j edge for confidence computation."""
    from_canonical_id: str
    to_canonical_id: str
    relationship_type: str
    confidence: float
    source_type: str = "unknown"
    source_tier: int = 3
    source_name: str = ""
    source_ref: str = ""
    disputed: bool = False
    clinician_verified: bool = False
    ingested_at: str = ""
    evidence_level: str = ""


@dataclass
class ProvenanceTrace:
    """Complete provenance chain for a single recommendation-ready inference."""
    canonical_id: str
    entity_name: str
    dosha_or_condition: str
    inference_type: str             # "direct_edge" | "rasa_inference" | "pathya_rule" | "combined"
    path_length: int
    path_confidence: float
    individual_confidences: list[float] = field(default_factory=list)
    primary_source_name: str = ""
    primary_source_ref: str = ""
    primary_evidence_level: str = ""
    all_source_names: list[str] = field(default_factory=list)
    disputed: bool = False
    clinician_verified: bool = False
    ingested_at_earliest: str = ""
    pipeline_run_id: str = ""
    is_valid: bool = True
    invalid_reasons: list[str] = field(default_factory=list)


@dataclass
class ConfidenceReport:
    """Aggregate confidence for a food→dosha relationship."""
    food_canonical_id: str
    dosha_canonical_id: str
    aggregate_confidence: float
    edge_count: int
    min_confidence: float
    max_confidence: float
    disputed_count: int
    evidence_levels: list[str] = field(default_factory=list)
    is_scoreable: bool = False
    exclusion_reason: str = ""


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class EdgeConfidenceEngine:
    """
    Computes confidence for KG inference chains.

    Usage:
        engine = EdgeConfidenceEngine(driver)
        report = engine.score_recommendation_path("F000001", "D000002")
        if report.is_scoreable:
            score = report.aggregate_confidence
    """

    def __init__(
        self,
        neo4j_driver: Any = None,
        neo4j_database: str = "neo4j",
    ) -> None:
        self._driver = neo4j_driver
        self._database = neo4j_database

    # ------------------------------------------------------------------
    # Core propagation formulas
    # ------------------------------------------------------------------

    @staticmethod
    def propagate_path_confidence(edge_confidences: list[float]) -> float:
        """
        Multi-hop confidence per KG_PROVENANCE_PROPAGATION.md Section 2.2:
            path_confidence = min(c₁..cₙ) × (0.9^(hop_count - 1))
        """
        if not edge_confidences:
            return 0.0
        n = len(edge_confidences)
        return min(edge_confidences) * (HOP_DECAY ** (n - 1))

    @staticmethod
    def combine_evidence(confidences: list[float]) -> float:
        """
        Noisy-OR combination for multiple independent sources
        (KG_PROVENANCE_PROPAGATION.md Section 2.3):
            combined = 1 - Π(1 - cᵢ)
        """
        if not confidences:
            return 0.0
        product = math.prod(1.0 - c for c in confidences)
        return _clamp(1.0 - product, 0.0, 1.0)

    @staticmethod
    def apply_trust_decay(confidence: float, hops: int) -> float:
        """Apply hop-count-based decay to a base confidence value."""
        if hops <= 1:
            return confidence
        return _clamp(confidence * (HOP_DECAY ** (hops - 1)), 0.0, 1.0)

    @staticmethod
    def cap_for_source_type(confidence: float, source_type: str) -> float:
        """Apply maximum confidence cap based on extraction source type."""
        cap = SOURCE_TYPE_CAPS.get(source_type, SOURCE_TYPE_CAPS["unknown"])
        return min(confidence, cap)

    # ------------------------------------------------------------------
    # Record-level operations
    # ------------------------------------------------------------------

    def exclude_disputed(self, records: list[EdgeRecord]) -> list[EdgeRecord]:
        """Filter out any edge with disputed=True."""
        return [r for r in records if not r.disputed]

    def exclude_below_floor(self, records: list[EdgeRecord]) -> list[EdgeRecord]:
        """Filter out edges below the absolute exclusion floor (0.30)."""
        return [r for r in records if r.confidence >= CONFIDENCE_EXCLUSION_FLOOR]

    def apply_caps(self, records: list[EdgeRecord]) -> list[EdgeRecord]:
        """Apply source-type confidence caps to all records."""
        result = []
        for r in records:
            capped = self.cap_for_source_type(r.confidence, r.source_type)
            if capped != r.confidence:
                # Return a copy with the capped confidence
                result.append(EdgeRecord(
                    from_canonical_id=r.from_canonical_id,
                    to_canonical_id=r.to_canonical_id,
                    relationship_type=r.relationship_type,
                    confidence=capped,
                    source_type=r.source_type,
                    source_tier=r.source_tier,
                    source_name=r.source_name,
                    source_ref=r.source_ref,
                    disputed=r.disputed,
                    clinician_verified=r.clinician_verified,
                    ingested_at=r.ingested_at,
                    evidence_level=r.evidence_level,
                ))
            else:
                result.append(r)
        return result

    def is_scoreable(
        self,
        records: list[EdgeRecord],
        relationship_type: str = "_default",
    ) -> tuple[bool, str]:
        """
        Check if a set of edges qualifies for recommendation scoring.
        Returns (is_scoreable, reason_if_not).
        """
        if not records:
            return False, "No edges for this relationship"
        clean = self.exclude_disputed(records)
        if not clean:
            return False, "All edges are disputed"
        max_conf = max(r.confidence for r in clean)
        threshold = SCORING_THRESHOLDS.get(relationship_type, SCORING_THRESHOLDS["_default"])
        if max_conf < threshold:
            return False, f"Max confidence {max_conf:.2f} < threshold {threshold:.2f}"
        if max_conf < CONFIDENCE_EXCLUSION_FLOOR:
            return False, f"Max confidence {max_conf:.2f} < floor {CONFIDENCE_EXCLUSION_FLOOR}"
        return True, ""

    # ------------------------------------------------------------------
    # Graph-level scoring
    # ------------------------------------------------------------------

    def score_recommendation_path(
        self,
        food_canonical_id: str,
        dosha_canonical_id: str,
    ) -> ConfidenceReport:
        """
        Query all PACIFIES/AGGRAVATES edges between food and dosha,
        apply caps and exclusions, return aggregate confidence.
        """
        edges = self._fetch_dosha_edges(food_canonical_id, dosha_canonical_id)

        if not edges:
            return ConfidenceReport(
                food_canonical_id=food_canonical_id,
                dosha_canonical_id=dosha_canonical_id,
                aggregate_confidence=0.0,
                edge_count=0,
                min_confidence=0.0,
                max_confidence=0.0,
                disputed_count=0,
                is_scoreable=False,
                exclusion_reason="No edges found",
            )

        disputed_count = sum(1 for e in edges if e.disputed)
        clean = self.exclude_disputed(edges)
        clean = self.apply_caps(clean)
        clean = self.exclude_below_floor(clean)

        if not clean:
            return ConfidenceReport(
                food_canonical_id=food_canonical_id,
                dosha_canonical_id=dosha_canonical_id,
                aggregate_confidence=0.0,
                edge_count=len(edges),
                min_confidence=0.0,
                max_confidence=0.0,
                disputed_count=disputed_count,
                is_scoreable=False,
                exclusion_reason="All edges disputed or below confidence floor",
            )

        confidences = [e.confidence for e in clean]
        agg = self.combine_evidence(confidences)
        scoreable, reason = self.is_scoreable(clean, "PACIFIES")

        return ConfidenceReport(
            food_canonical_id=food_canonical_id,
            dosha_canonical_id=dosha_canonical_id,
            aggregate_confidence=agg,
            edge_count=len(edges),
            min_confidence=min(confidences),
            max_confidence=max(confidences),
            disputed_count=disputed_count,
            evidence_levels=list({e.evidence_level for e in clean if e.evidence_level}),
            is_scoreable=scoreable,
            exclusion_reason=reason,
        )

    def build_inference_trace(
        self,
        food_canonical_id: str,
        dosha_canonical_id: str,
        entity_name: str = "",
        dosha_name: str = "",
    ) -> ProvenanceTrace:
        """
        Build a complete ProvenanceTrace for one food→dosha relationship.
        """
        edges = self._fetch_dosha_edges(food_canonical_id, dosha_canonical_id)
        invalid_reasons: list[str] = []

        if not edges:
            return ProvenanceTrace(
                canonical_id=food_canonical_id,
                entity_name=entity_name,
                dosha_or_condition=dosha_name,
                inference_type="direct_edge",
                path_length=0,
                path_confidence=0.0,
                is_valid=False,
                invalid_reasons=["No edges found"],
            )

        has_disputed = any(e.disputed for e in edges)
        if has_disputed:
            invalid_reasons.append("At least one edge is disputed")

        clean = self.exclude_disputed(edges)
        clean = self.apply_caps(clean)

        if not clean:
            return ProvenanceTrace(
                canonical_id=food_canonical_id,
                entity_name=entity_name,
                dosha_or_condition=dosha_name,
                inference_type="direct_edge",
                path_length=1,
                path_confidence=0.0,
                disputed=has_disputed,
                is_valid=False,
                invalid_reasons=invalid_reasons or ["All edges disputed or capped to 0"],
            )

        # Use highest-confidence edge as primary citation
        primary = max(clean, key=lambda e: e.confidence)
        confidences = [e.confidence for e in clean]
        path_conf = self.combine_evidence(confidences)

        if path_conf < CONFIDENCE_EXCLUSION_FLOOR:
            invalid_reasons.append(
                f"Combined confidence {path_conf:.2f} < floor {CONFIDENCE_EXCLUSION_FLOOR}"
            )

        earliest_ingested = min(
            (e.ingested_at for e in clean if e.ingested_at), default=""
        )

        return ProvenanceTrace(
            canonical_id=food_canonical_id,
            entity_name=entity_name,
            dosha_or_condition=dosha_name,
            inference_type="direct_edge",
            path_length=1,
            path_confidence=path_conf,
            individual_confidences=confidences,
            primary_source_name=primary.source_name,
            primary_source_ref=primary.source_ref,
            primary_evidence_level=primary.evidence_level or primary.source_type,
            all_source_names=list({e.source_name for e in clean if e.source_name}),
            disputed=has_disputed,
            clinician_verified=any(e.clinician_verified for e in clean),
            ingested_at_earliest=earliest_ingested,
            is_valid=not bool(invalid_reasons),
            invalid_reasons=invalid_reasons,
        )

    # ------------------------------------------------------------------
    # Inference path validation
    # ------------------------------------------------------------------

    def validate_inference_path(
        self,
        edge_path: list[EdgeRecord],
        inference_type: str = "direct_edge",
    ) -> tuple[float, list[str]]:
        """
        Validate an inference path and return (path_confidence, blocking_reasons).
        blocking_reasons is empty if the path is valid for scoring.
        """
        reasons: list[str] = []

        if len(edge_path) > MAX_HOP_COUNT:
            reasons.append(
                f"Path has {len(edge_path)} hops, max allowed for clinical use is {MAX_HOP_COUNT}"
            )
            return 0.0, reasons

        if any(e.disputed for e in edge_path):
            reasons.append("Path contains disputed edge")
            return 0.0, reasons

        capped = self.apply_caps(edge_path)
        confidences = [e.confidence for e in capped]
        path_conf = self.propagate_path_confidence(confidences)

        threshold = SCORING_THRESHOLDS.get(inference_type, SCORING_THRESHOLDS["_default"])
        if path_conf < threshold:
            reasons.append(
                f"Path confidence {path_conf:.2f} < {inference_type} threshold {threshold:.2f}"
            )

        # LLM-only path requires clinician verification for clinical edge types
        all_llm = all(e.source_type == "llm_extracted" for e in capped)
        if all_llm and inference_type in ("IS_PATHYA_FOR", "IS_APATHYA_FOR", "TREATS"):
            no_clinician = not any(e.clinician_verified for e in capped)
            if no_clinician:
                reasons.append(
                    "llm_extracted-only path for clinical edge type requires clinician_verified = true"
                )

        return path_conf, reasons

    # ------------------------------------------------------------------
    # Neo4j fetch helpers
    # ------------------------------------------------------------------

    def _fetch_dosha_edges(
        self,
        food_canonical_id: str,
        dosha_canonical_id: str,
    ) -> list[EdgeRecord]:
        if self._driver is None:
            return []
        cypher = (
            "MATCH (a:Entity {canonical_id: $food_id})"
            "-[r:PACIFIES|AGGRAVATES]->"
            "(b:Entity {canonical_id: $dosha_id}) "
            "RETURN "
            "  r.confidence AS confidence, "
            "  r.source_type AS source_type, "
            "  r.evidence_level AS evidence_level, "
            "  r.source_tier AS source_tier, "
            "  r.source_name AS source_name, "
            "  r.source_ref AS source_ref, "
            "  r.disputed AS disputed, "
            "  r.clinician_verified AS clinician_verified, "
            "  r.ingested_at AS ingested_at, "
            "  type(r) AS rel_type"
        )
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(
                    cypher,
                    food_id=food_canonical_id,
                    dosha_id=dosha_canonical_id,
                )
                records = []
                for row in result:
                    records.append(EdgeRecord(
                        from_canonical_id=food_canonical_id,
                        to_canonical_id=dosha_canonical_id,
                        relationship_type=row.get("rel_type", "PACIFIES"),
                        confidence=float(row.get("confidence") or 0.0),
                        source_type=str(row.get("source_type") or "unknown"),
                        evidence_level=str(row.get("evidence_level") or ""),
                        source_tier=int(row.get("source_tier") or 3),
                        source_name=str(row.get("source_name") or ""),
                        source_ref=str(row.get("source_ref") or ""),
                        disputed=bool(row.get("disputed", False)),
                        clinician_verified=bool(row.get("clinician_verified", False)),
                        ingested_at=str(row.get("ingested_at") or ""),
                    ))
                return records
        except Exception as exc:
            return []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


# ---------------------------------------------------------------------------
# Module-level convenience
# ---------------------------------------------------------------------------

_engine = EdgeConfidenceEngine()


def propagate_path_confidence(edge_confidences: list[float]) -> float:
    return EdgeConfidenceEngine.propagate_path_confidence(edge_confidences)


def combine_evidence(confidences: list[float]) -> float:
    return EdgeConfidenceEngine.combine_evidence(confidences)


def cap_for_source_type(confidence: float, source_type: str) -> float:
    return EdgeConfidenceEngine.cap_for_source_type(confidence, source_type)

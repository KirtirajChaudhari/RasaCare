"""
Disputed edge lifecycle management — Stage 4.

Manages the full lifecycle of conflicting KG edges:
  1. Mark edges as disputed (confidence=0.0, disputed=True)
  2. Query the dispute queue
  3. Resolve disputes (re-instate confidence or delete losing edge)
  4. Exclude disputed edges from any scoring context
  5. Generate audit reports for clinician review queue

Disputed edges are NEVER deleted — they remain in the graph with
disputed=True and confidence=0.0. This preserves the audit trail.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    from backend.etl.CONFLICT_RESOLVER import (
        ConflictResolver,
        ConflictRecord,
        ResolutionResult,
        ResolutionStatus,
        ResolutionStrategy,
    )
except ImportError:
    ConflictResolver = None   # type: ignore[assignment,misc]
    ResolutionResult = None   # type: ignore[assignment]

_AUDIT_LOG = Path(__file__).parent.parent.parent / "data" / "audit" / "disputed_edge_resolutions.ndjson"


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class DisputedEdge:
    from_canonical_id: str
    to_canonical_id: str
    relationship_type: str
    disputed_reason: str
    source_names: list[str] = field(default_factory=list)
    source_tiers: list[int] = field(default_factory=list)
    confidence: float = 0.0
    requires_clinician_review: bool = False
    conflict_id: str = ""
    marked_at: str = field(default_factory=lambda: _utcnow())

    def to_audit_entry(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DisputeResolutionResult:
    from_id: str
    to_id: str
    rel_type: str
    conflict_id: str
    resolution_strategy: str
    status: str             # "resolved" | "still_disputed" | "clinician_queued"
    winning_value: Any
    winning_confidence: float
    reasoning: str
    resolved_at: str = field(default_factory=lambda: _utcnow())


@dataclass
class DisputedAuditReport:
    generated_at: str
    total_disputed: int
    requires_clinician_review: int
    auto_resolvable: int
    by_relationship_type: dict[str, int] = field(default_factory=dict)
    top_disputed_foods: list[str] = field(default_factory=list)
    resolution_queue: list[DisputedEdge] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------

class DisputedEdgeHandler:
    """
    Manages disputed edge state in Neo4j.

    Disputed edges are written by CONFLICT_RESOLVER when no clear winner
    can be determined between contradicting sources. This handler provides:
      - A query interface for the dispute queue
      - A resolution interface (apply resolution, update Neo4j)
      - An exclusion filter for recommendation scoring
      - Audit trail via NDJSON log
    """

    def __init__(
        self,
        neo4j_driver: Any = None,
        neo4j_database: str = "neo4j",
        audit_log_path: Path = _AUDIT_LOG,
    ) -> None:
        self._driver = neo4j_driver
        self._database = neo4j_database
        self._audit_log = audit_log_path
        self._conflict_resolver = ConflictResolver() if ConflictResolver else None

    # ------------------------------------------------------------------
    # Mark as disputed
    # ------------------------------------------------------------------

    def mark_disputed(
        self,
        from_canonical_id: str,
        to_canonical_id: str,
        relationship_type: str,
        reason: str,
        source_names: list[str] | None = None,
        source_tiers: list[int] | None = None,
        conflict_id: str = "",
    ) -> bool:
        """
        Mark a specific edge as disputed: sets disputed=True, confidence=0.0.
        Returns True if the edge was found and updated.
        """
        cypher = (
            "MATCH (a:Entity {canonical_id: $from_id})"
            f"-[r:{relationship_type}]->"
            "(b:Entity {canonical_id: $to_id}) "
            "SET r.disputed = true, "
            "    r.confidence = 0.0, "
            "    r.disputed_reason = $reason, "
            "    r.requires_clinician_review = false, "
            "    r.dispute_marked_at = datetime($ts) "
            "RETURN count(r) AS updated"
        )
        updated = self._run_write(
            cypher,
            from_id=from_canonical_id,
            to_id=to_canonical_id,
            reason=reason,
            ts=_utcnow(),
        )
        if updated > 0:
            disputed = DisputedEdge(
                from_canonical_id=from_canonical_id,
                to_canonical_id=to_canonical_id,
                relationship_type=relationship_type,
                disputed_reason=reason,
                source_names=source_names or [],
                source_tiers=source_tiers or [],
                conflict_id=conflict_id,
            )
            self._write_audit(disputed.to_audit_entry(), "MARKED_DISPUTED")
        return updated > 0

    def mark_disputed_batch(
        self,
        disputes: list[tuple[str, str, str, str]],  # (from_id, to_id, rel_type, reason)
    ) -> int:
        """Mark multiple edges as disputed. Returns count successfully marked."""
        count = 0
        for from_id, to_id, rel_type, reason in disputes:
            if self.mark_disputed(from_id, to_id, rel_type, reason):
                count += 1
        return count

    # ------------------------------------------------------------------
    # Query dispute queue
    # ------------------------------------------------------------------

    def get_all_disputed(self) -> list[DisputedEdge]:
        """Return all edges currently marked as disputed."""
        cypher = (
            "MATCH (a:Entity)-[r {disputed: true}]->(b:Entity) "
            "RETURN "
            "  a.canonical_id AS from_id, "
            "  b.canonical_id AS to_id, "
            "  type(r) AS rel_type, "
            "  r.disputed_reason AS reason, "
            "  r.requires_clinician_review AS needs_review, "
            "  r.confidence AS confidence, "
            "  r.dispute_conflict_id AS conflict_id "
            "ORDER BY r.dispute_marked_at DESC"
        )
        rows = self._run_read(cypher)
        return [
            DisputedEdge(
                from_canonical_id=str(r.get("from_id", "")),
                to_canonical_id=str(r.get("to_id", "")),
                relationship_type=str(r.get("rel_type", "")),
                disputed_reason=str(r.get("reason") or ""),
                requires_clinician_review=bool(r.get("needs_review", False)),
                confidence=float(r.get("confidence") or 0.0),
                conflict_id=str(r.get("conflict_id") or ""),
            )
            for r in rows
        ]

    def get_clinician_review_queue(self) -> list[DisputedEdge]:
        """Return disputed edges requiring clinician review."""
        cypher = (
            "MATCH (a:Entity)-[r {disputed: true, requires_clinician_review: true}]->(b:Entity) "
            "RETURN a.canonical_id AS from_id, b.canonical_id AS to_id, "
            "type(r) AS rel_type, r.disputed_reason AS reason, "
            "r.confidence AS confidence"
        )
        rows = self._run_read(cypher)
        return [
            DisputedEdge(
                from_canonical_id=str(r.get("from_id", "")),
                to_canonical_id=str(r.get("to_id", "")),
                relationship_type=str(r.get("rel_type", "")),
                disputed_reason=str(r.get("reason") or ""),
                requires_clinician_review=True,
                confidence=0.0,
            )
            for r in rows
        ]

    def count_disputed(self) -> int:
        """Return total count of disputed edges."""
        cypher = "MATCH ()-[r {disputed: true}]->() RETURN count(r) AS n"
        rows = self._run_read(cypher)
        return int(rows[0].get("n", 0)) if rows else 0

    # ------------------------------------------------------------------
    # Resolve disputes
    # ------------------------------------------------------------------

    def resolve_dispute(
        self,
        from_canonical_id: str,
        to_canonical_id: str,
        relationship_type: str,
        resolution: ResolutionResult | None,
        winning_confidence: float | None = None,
        clinician_override: bool = False,
    ) -> DisputeResolutionResult:
        """
        Apply a resolution to a disputed edge.

        If resolution is RESOLVED:
          - Set disputed=False on the winning edge
          - Set confidence = resolution.winning_confidence
          - Record resolution in audit log

        If resolution is DISPUTED (no winner):
          - Set requires_clinician_review = True
          - Keep disputed=True, confidence=0.0
        """
        if resolution is not None and resolution.status == ResolutionStatus.RESOLVED:
            conf = winning_confidence or resolution.winning_confidence
            cypher = (
                "MATCH (a:Entity {canonical_id: $from_id})"
                f"-[r:{relationship_type}]->"
                "(b:Entity {canonical_id: $to_id}) "
                "SET r.disputed = false, "
                "    r.confidence = $conf, "
                "    r.dispute_resolved_at = datetime($ts), "
                "    r.dispute_resolution_strategy = $strategy "
                "RETURN count(r) AS n"
            )
            self._run_write(
                cypher,
                from_id=from_canonical_id,
                to_id=to_canonical_id,
                conf=conf,
                ts=_utcnow(),
                strategy=resolution.strategy.value,
            )
            result = DisputeResolutionResult(
                from_id=from_canonical_id,
                to_id=to_canonical_id,
                rel_type=relationship_type,
                conflict_id=resolution.conflict.conflict_id if resolution else "",
                resolution_strategy=resolution.strategy.value if resolution else "MANUAL",
                status="resolved",
                winning_value=resolution.winning_value if resolution else None,
                winning_confidence=conf,
                reasoning=resolution.resolution_reasoning if resolution else "Clinician override",
            )
        elif clinician_override and winning_confidence is not None:
            cypher = (
                "MATCH (a:Entity {canonical_id: $from_id})"
                f"-[r:{relationship_type}]->"
                "(b:Entity {canonical_id: $to_id}) "
                "SET r.disputed = false, "
                "    r.confidence = $conf, "
                "    r.clinician_verified = true, "
                "    r.dispute_resolved_at = datetime($ts), "
                "    r.dispute_resolution_strategy = 'CLINICIAN_OVERRIDE' "
                "RETURN count(r) AS n"
            )
            self._run_write(
                cypher,
                from_id=from_canonical_id,
                to_id=to_canonical_id,
                conf=winning_confidence,
                ts=_utcnow(),
            )
            result = DisputeResolutionResult(
                from_id=from_canonical_id,
                to_id=to_canonical_id,
                rel_type=relationship_type,
                conflict_id="",
                resolution_strategy="CLINICIAN_OVERRIDE",
                status="resolved",
                winning_value=None,
                winning_confidence=winning_confidence,
                reasoning="Clinician override",
            )
        else:
            # No resolution possible — queue for clinician review
            cypher = (
                "MATCH (a:Entity {canonical_id: $from_id})"
                f"-[r:{relationship_type}]->"
                "(b:Entity {canonical_id: $to_id}) "
                "SET r.requires_clinician_review = true "
                "RETURN count(r) AS n"
            )
            self._run_write(cypher, from_id=from_canonical_id, to_id=to_canonical_id)
            result = DisputeResolutionResult(
                from_id=from_canonical_id,
                to_id=to_canonical_id,
                rel_type=relationship_type,
                conflict_id=resolution.conflict.conflict_id if resolution else "",
                resolution_strategy="MARK_DISPUTED",
                status="clinician_queued",
                winning_value=None,
                winning_confidence=0.0,
                reasoning="No resolution possible; queued for clinician review",
            )

        self._write_audit(asdict(result), "DISPUTE_RESOLVED")
        return result

    # ------------------------------------------------------------------
    # Scoring exclusion
    # ------------------------------------------------------------------

    def exclude_from_scoring(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Filter records for recommendation scoring.
        Removes any record where _disputed=True or confidence=0.0.
        """
        return [
            r for r in records
            if not r.get("_disputed", False)
            and float(r.get("_confidence", 1.0)) > 0.0
            and not r.get("disputed", False)
        ]

    # ------------------------------------------------------------------
    # Audit report
    # ------------------------------------------------------------------

    def generate_dispute_report(self) -> DisputedAuditReport:
        """Generate a structured audit report of all disputed edges."""
        all_disputed = self.get_all_disputed()
        by_type: dict[str, int] = {}
        for edge in all_disputed:
            by_type[edge.relationship_type] = by_type.get(edge.relationship_type, 0) + 1

        # Find most disputed foods
        food_counts: dict[str, int] = {}
        for edge in all_disputed:
            food_counts[edge.from_canonical_id] = food_counts.get(edge.from_canonical_id, 0) + 1
        top_foods = sorted(food_counts, key=lambda k: -food_counts[k])[:10]

        clinician_queue = [e for e in all_disputed if e.requires_clinician_review]
        auto_resolvable = len(all_disputed) - len(clinician_queue)

        return DisputedAuditReport(
            generated_at=_utcnow(),
            total_disputed=len(all_disputed),
            requires_clinician_review=len(clinician_queue),
            auto_resolvable=auto_resolvable,
            by_relationship_type=by_type,
            top_disputed_foods=top_foods,
            resolution_queue=clinician_queue[:20],
        )

    def generate_dispute_markdown(self) -> str:
        """Generate a markdown summary of the dispute queue."""
        report = self.generate_dispute_report()
        lines = [
            f"# Disputed Edge Report — {report.generated_at}",
            f"\n**Total disputed:** {report.total_disputed}",
            f"**Requires clinician review:** {report.requires_clinician_review}",
            f"**Auto-resolvable:** {report.auto_resolvable}",
            "\n## By Relationship Type",
        ]
        for rel_type, count in sorted(report.by_relationship_type.items(), key=lambda x: -x[1]):
            lines.append(f"- `{rel_type}`: {count}")
        lines.append("\n## Clinician Review Queue (Top 20)")
        for edge in report.resolution_queue:
            lines.append(
                f"- `{edge.from_canonical_id}` → `{edge.relationship_type}` → "
                f"`{edge.to_canonical_id}`: {edge.disputed_reason}"
            )
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Neo4j helpers
    # ------------------------------------------------------------------

    def _run_read(self, cypher: str, **params: Any) -> list[dict]:
        if self._driver is None:
            return []
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(cypher, **params)
                return [dict(r) for r in result]
        except Exception as exc:
            logger.warning(f"Read query failed: {exc}")
            return []

    def _run_write(self, cypher: str, **params: Any) -> int:
        if self._driver is None:
            return 0
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(cypher, **params)
                summary = result.consume()
                return summary.counters.properties_set
        except Exception as exc:
            logger.warning(f"Write query failed: {exc}")
            return 0

    def _write_audit(self, record: dict[str, Any], event_type: str) -> None:
        self._audit_log.parent.mkdir(parents=True, exist_ok=True)
        entry = {"event_type": event_type, "recorded_at": _utcnow(), **record}
        with open(self._audit_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")

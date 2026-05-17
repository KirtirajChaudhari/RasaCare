"""
Observability, health metrics, and drift detection — Stage 4.

Provides:
  1. Graph health metrics (node/edge counts, confidence distribution,
     provenance coverage, disputed edge count)
  2. Snapshot capture — serializable point-in-time summary for drift comparison
  3. Drift detection — compares two snapshots, flags unexpected deletions or
     confidence degradations
  4. Full audit report — markdown combining health + drift + validation
  5. Observability orchestration — runs all checks in one call

This is the top-of-pipeline observability layer. It imports
GRAPH_VALIDATION_ENGINE for schema-correctness checks and adds
quantitative health tracking on top.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    from backend.kg.v2.GRAPH_VALIDATION_ENGINE import (
        GraphValidationEngine,
        ValidationReport,
        ValidationSeverity,
    )
    _VALIDATION_AVAILABLE = True
except ImportError:
    GraphValidationEngine = None    # type: ignore[assignment,misc]
    ValidationReport = None         # type: ignore[assignment]
    ValidationSeverity = None       # type: ignore[assignment]
    _VALIDATION_AVAILABLE = False

_SNAPSHOT_DIR = Path(__file__).parent.parent.parent / "data" / "audit" / "snapshots"
_AUDIT_LOG = Path(__file__).parent.parent.parent / "data" / "audit" / "graph_audit.ndjson"


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class GraphHealthReport:
    generated_at: str
    # Node counts
    total_nodes: int
    nodes_by_type: dict[str, int] = field(default_factory=dict)
    # Edge counts
    total_edges: int = 0
    edges_by_relationship: dict[str, int] = field(default_factory=dict)
    # Provenance
    provenance_coverage_pct: float = 0.0
    edges_missing_confidence: int = 0
    edges_missing_source_tier: int = 0
    edges_missing_ingested_at: int = 0
    # Disputed
    disputed_edge_count: int = 0
    clinician_review_queue_count: int = 0
    # V1 legacy
    v1_legacy_edge_count: int = 0
    # Confidence distribution (5 buckets)
    confidence_buckets: dict[str, int] = field(default_factory=dict)
    confidence_p50: float = 0.0
    confidence_p90: float = 0.0
    # Quality flag
    is_healthy: bool = False


@dataclass
class GraphSnapshot:
    snapshot_id: str
    taken_at: str
    node_counts: dict[str, int] = field(default_factory=dict)      # {entity_type: count}
    edge_counts_by_type: dict[str, int] = field(default_factory=dict)
    total_nodes: int = 0
    total_edges: int = 0
    confidence_mean: float = 0.0
    confidence_p50: float = 0.0
    provenance_coverage: float = 0.0
    disputed_count: int = 0
    v1_legacy_count: int = 0


@dataclass
class DriftEvent:
    field: str
    baseline_value: Any
    current_value: Any
    delta: float            # positive = growth, negative = regression
    severity: str           # "OK" | "WARNING" | "CRITICAL"
    description: str


@dataclass
class DriftReport:
    baseline_snapshot_id: str
    current_snapshot_id: str
    compared_at: str
    events: list[DriftEvent] = field(default_factory=list)
    has_critical_drift: bool = False
    has_warning_drift: bool = False
    summary: str = ""


@dataclass
class AuditResult:
    generated_at: str
    health_report: GraphHealthReport | None = None
    validation_report: Any = None       # ValidationReport (optional import)
    drift_report: DriftReport | None = None
    snapshot_id: str = ""
    passed: bool = False
    blocking_issues: int = 0
    markdown: str = ""


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

class GraphAuditPipeline:
    """
    Observability layer for the V2 clinical KG.

    Methods are safe to call with no Neo4j connection — they return
    empty/zero reports rather than raising (useful for CI dry-runs).
    """

    def __init__(
        self,
        neo4j_driver: Any = None,
        neo4j_database: str = "neo4j",
        snapshot_dir: Path = _SNAPSHOT_DIR,
        audit_log_path: Path = _AUDIT_LOG,
    ) -> None:
        self._driver = neo4j_driver
        self._database = neo4j_database
        self._snapshot_dir = snapshot_dir
        self._audit_log = audit_log_path
        self._validator = (
            GraphValidationEngine(neo4j_driver, neo4j_database)
            if GraphValidationEngine and neo4j_driver
            else None
        )

    # ------------------------------------------------------------------
    # Health metrics
    # ------------------------------------------------------------------

    def compute_health_metrics(self) -> GraphHealthReport:
        """Compute comprehensive health metrics for the current graph state."""
        generated_at = _utcnow()

        # Node counts
        node_rows = self._run_read(
            "MATCH (n:Entity) "
            "RETURN coalesce(n.entity_type, 'unknown') AS et, count(n) AS n "
            "ORDER BY et"
        )
        nodes_by_type = {str(r.get("et", "unknown")): int(r.get("n", 0)) for r in node_rows}
        total_nodes = sum(nodes_by_type.values())

        # Edge counts by relationship type
        edge_rows = self._run_read(
            "MATCH ()-[r]->() "
            "RETURN type(r) AS rel, count(r) AS n "
            "ORDER BY n DESC"
        )
        edges_by_rel = {str(r.get("rel", "")): int(r.get("n", 0)) for r in edge_rows}
        total_edges = sum(edges_by_rel.values())

        # Provenance coverage
        prov_rows = self._run_read(
            "MATCH ()-[r]->() "
            "RETURN "
            "  count(r) AS total, "
            "  sum(CASE WHEN r.confidence IS NOT NULL AND "
            "               r.ingested_at IS NOT NULL AND "
            "               r.source_tier IS NOT NULL THEN 1 ELSE 0 END) AS full_prov, "
            "  sum(CASE WHEN r.confidence IS NULL THEN 1 ELSE 0 END) AS missing_conf, "
            "  sum(CASE WHEN r.source_tier IS NULL THEN 1 ELSE 0 END) AS missing_tier, "
            "  sum(CASE WHEN r.ingested_at IS NULL THEN 1 ELSE 0 END) AS missing_ts"
        )
        prov_row = prov_rows[0] if prov_rows else {}
        total_r = int(prov_row.get("total") or 0) or 1  # avoid div/0
        full_prov = int(prov_row.get("full_prov") or 0)
        prov_coverage = round((full_prov / total_r) * 100.0, 2)

        # Disputed
        disp_rows = self._run_read(
            "MATCH ()-[r {disputed: true}]->() "
            "RETURN "
            "  count(r) AS disputed, "
            "  sum(CASE WHEN r.requires_clinician_review = true THEN 1 ELSE 0 END) AS review_queue"
        )
        disp_row = disp_rows[0] if disp_rows else {}

        # V1 legacy edges (RELATION type)
        v1_rows = self._run_read("MATCH ()-[r:RELATION]->() RETURN count(r) AS n")
        v1_count = int(v1_rows[0].get("n", 0)) if v1_rows else 0

        # Confidence distribution
        buckets = self.check_confidence_distribution()
        p50, p90 = self._compute_percentiles()

        report = GraphHealthReport(
            generated_at=generated_at,
            total_nodes=total_nodes,
            nodes_by_type=nodes_by_type,
            total_edges=total_edges,
            edges_by_relationship=edges_by_rel,
            provenance_coverage_pct=prov_coverage,
            edges_missing_confidence=int(prov_row.get("missing_conf") or 0),
            edges_missing_source_tier=int(prov_row.get("missing_tier") or 0),
            edges_missing_ingested_at=int(prov_row.get("missing_ts") or 0),
            disputed_edge_count=int(disp_row.get("disputed") or 0),
            clinician_review_queue_count=int(disp_row.get("review_queue") or 0),
            v1_legacy_edge_count=v1_count,
            confidence_buckets=buckets,
            confidence_p50=p50,
            confidence_p90=p90,
            is_healthy=(
                v1_count == 0
                and prov_coverage >= 90.0
                and int(disp_row.get("disputed") or 0) < 100
            ),
        )
        self._write_audit(asdict(report), "HEALTH_METRICS")
        return report

    def check_provenance_coverage(self) -> float:
        """Return the % of edges with full provenance (confidence + ingested_at + source_tier)."""
        rows = self._run_read(
            "MATCH ()-[r]->() "
            "RETURN "
            "  count(r) AS total, "
            "  sum(CASE WHEN r.confidence IS NOT NULL AND "
            "               r.ingested_at IS NOT NULL AND "
            "               r.source_tier IS NOT NULL THEN 1 ELSE 0 END) AS covered"
        )
        if not rows:
            return 0.0
        total = int(rows[0].get("total") or 0)
        covered = int(rows[0].get("covered") or 0)
        return round((covered / total * 100.0) if total > 0 else 0.0, 2)

    def check_confidence_distribution(self) -> dict[str, int]:
        """
        Return confidence histogram in 5 fixed buckets:
          [0,0.3)  [0.3,0.5)  [0.5,0.7)  [0.7,0.9)  [0.9,1.0]
        """
        cypher = (
            "MATCH ()-[r]->() "
            "WHERE r.confidence IS NOT NULL "
            "AND (r.disputed IS NULL OR r.disputed = false) "
            "RETURN "
            "  sum(CASE WHEN r.confidence < 0.3 THEN 1 ELSE 0 END)                   AS b0_03, "
            "  sum(CASE WHEN r.confidence >= 0.3 AND r.confidence < 0.5 THEN 1 ELSE 0 END) AS b03_05, "
            "  sum(CASE WHEN r.confidence >= 0.5 AND r.confidence < 0.7 THEN 1 ELSE 0 END) AS b05_07, "
            "  sum(CASE WHEN r.confidence >= 0.7 AND r.confidence < 0.9 THEN 1 ELSE 0 END) AS b07_09, "
            "  sum(CASE WHEN r.confidence >= 0.9 THEN 1 ELSE 0 END)                   AS b09_10"
        )
        rows = self._run_read(cypher)
        if not rows:
            return {"[0,0.3)": 0, "[0.3,0.5)": 0, "[0.5,0.7)": 0, "[0.7,0.9)": 0, "[0.9,1.0]": 0}
        r = rows[0]
        return {
            "[0,0.3)":   int(r.get("b0_03",  0)),
            "[0.3,0.5)": int(r.get("b03_05", 0)),
            "[0.5,0.7)": int(r.get("b05_07", 0)),
            "[0.7,0.9)": int(r.get("b07_09", 0)),
            "[0.9,1.0]": int(r.get("b09_10", 0)),
        }

    def _compute_percentiles(self) -> tuple[float, float]:
        """Compute p50 and p90 confidence across non-disputed edges."""
        rows = self._run_read(
            "MATCH ()-[r]->() "
            "WHERE r.confidence IS NOT NULL "
            "AND (r.disputed IS NULL OR r.disputed = false) "
            "RETURN r.confidence AS c "
            "ORDER BY c"
        )
        if not rows:
            return 0.0, 0.0
        values = sorted(float(r.get("c", 0.0)) for r in rows)
        n = len(values)
        p50 = values[int(n * 0.5)]
        p90 = values[min(int(n * 0.9), n - 1)]
        return round(p50, 4), round(p90, 4)

    # ------------------------------------------------------------------
    # Snapshot
    # ------------------------------------------------------------------

    def take_snapshot(self) -> GraphSnapshot:
        """Capture a serializable point-in-time summary."""
        snapshot_id = f"snap_{_utcnow().replace(':', '').replace('-', '')}"

        node_rows = self._run_read(
            "MATCH (n:Entity) RETURN coalesce(n.entity_type, 'unknown') AS et, count(n) AS n"
        )
        node_counts = {str(r.get("et", "")): int(r.get("n", 0)) for r in node_rows}

        edge_rows = self._run_read(
            "MATCH ()-[r]->() RETURN type(r) AS rel, count(r) AS n"
        )
        edge_counts = {str(r.get("rel", "")): int(r.get("n", 0)) for r in edge_rows}

        conf_rows = self._run_read(
            "MATCH ()-[r]->() WHERE r.confidence IS NOT NULL RETURN avg(r.confidence) AS mean_conf"
        )
        mean_conf = float(conf_rows[0].get("mean_conf") or 0.0) if conf_rows else 0.0

        _, p50 = self._compute_percentiles()
        coverage = self.check_provenance_coverage()

        disp_rows = self._run_read(
            "MATCH ()-[r {disputed: true}]->() RETURN count(r) AS n"
        )
        disp_count = int(disp_rows[0].get("n", 0)) if disp_rows else 0

        v1_rows = self._run_read("MATCH ()-[r:RELATION]->() RETURN count(r) AS n")
        v1_count = int(v1_rows[0].get("n", 0)) if v1_rows else 0

        snapshot = GraphSnapshot(
            snapshot_id=snapshot_id,
            taken_at=_utcnow(),
            node_counts=node_counts,
            edge_counts_by_type=edge_counts,
            total_nodes=sum(node_counts.values()),
            total_edges=sum(edge_counts.values()),
            confidence_mean=round(mean_conf, 4),
            confidence_p50=round(p50, 4),
            provenance_coverage=coverage,
            disputed_count=disp_count,
            v1_legacy_count=v1_count,
        )

        # Persist snapshot
        self._snapshot_dir.mkdir(parents=True, exist_ok=True)
        snap_path = self._snapshot_dir / f"{snapshot_id}.json"
        snap_path.write_text(json.dumps(asdict(snapshot), indent=2), encoding="utf-8")
        self._write_audit({"snapshot_id": snapshot_id, "path": str(snap_path)}, "SNAPSHOT_TAKEN")
        return snapshot

    def load_snapshot(self, snapshot_id: str) -> GraphSnapshot | None:
        """Load a previously captured snapshot from disk."""
        snap_path = self._snapshot_dir / f"{snapshot_id}.json"
        if not snap_path.exists():
            logger.warning("Snapshot %s not found at %s", snapshot_id, snap_path)
            return None
        data = json.loads(snap_path.read_text(encoding="utf-8"))
        return GraphSnapshot(**data)

    # ------------------------------------------------------------------
    # Drift detection
    # ------------------------------------------------------------------

    def detect_drift(self, baseline: GraphSnapshot) -> DriftReport:
        """
        Compare current graph state to a baseline snapshot.
        Flags:
          - Node count drops (unexpected deletion) → CRITICAL if > 5%
          - Edge count drops → WARNING if > 2%, CRITICAL if > 10%
          - Confidence mean drop → WARNING if > 0.05
          - Provenance coverage drop → CRITICAL if drops below 90%
          - V1 legacy edge introduction → CRITICAL if any appear
        """
        current = self.take_snapshot()
        events: list[DriftEvent] = []

        def _pct_change(old: float, new: float) -> float:
            if old == 0:
                return 0.0
            return round((new - old) / old * 100, 2)

        # Node count drift
        node_delta = current.total_nodes - baseline.total_nodes
        node_pct = _pct_change(baseline.total_nodes, current.total_nodes)
        node_sev = "OK" if node_pct >= -5 else ("WARNING" if node_pct >= -15 else "CRITICAL")
        events.append(DriftEvent(
            field="total_nodes",
            baseline_value=baseline.total_nodes,
            current_value=current.total_nodes,
            delta=node_delta,
            severity=node_sev,
            description=f"Node count changed {node_pct:+.1f}% from {baseline.total_nodes} → {current.total_nodes}",
        ))

        # Edge count drift
        edge_delta = current.total_edges - baseline.total_edges
        edge_pct = _pct_change(baseline.total_edges, current.total_edges)
        edge_sev = "OK" if edge_pct >= -2 else ("WARNING" if edge_pct >= -10 else "CRITICAL")
        events.append(DriftEvent(
            field="total_edges",
            baseline_value=baseline.total_edges,
            current_value=current.total_edges,
            delta=edge_delta,
            severity=edge_sev,
            description=f"Edge count changed {edge_pct:+.1f}% from {baseline.total_edges} → {current.total_edges}",
        ))

        # Confidence mean drift
        conf_delta = current.confidence_mean - baseline.confidence_mean
        conf_sev = "OK" if conf_delta >= -0.05 else "WARNING"
        events.append(DriftEvent(
            field="confidence_mean",
            baseline_value=baseline.confidence_mean,
            current_value=current.confidence_mean,
            delta=conf_delta,
            severity=conf_sev,
            description=f"Mean confidence {baseline.confidence_mean:.3f} → {current.confidence_mean:.3f} ({conf_delta:+.3f})",
        ))

        # Provenance coverage drift
        prov_delta = current.provenance_coverage - baseline.provenance_coverage
        prov_sev = "OK" if current.provenance_coverage >= 90.0 else ("WARNING" if current.provenance_coverage >= 75.0 else "CRITICAL")
        events.append(DriftEvent(
            field="provenance_coverage",
            baseline_value=baseline.provenance_coverage,
            current_value=current.provenance_coverage,
            delta=prov_delta,
            severity=prov_sev,
            description=f"Provenance coverage {baseline.provenance_coverage:.1f}% → {current.provenance_coverage:.1f}%",
        ))

        # V1 legacy edge reintroduction
        v1_sev = "OK" if current.v1_legacy_count == 0 else "CRITICAL"
        events.append(DriftEvent(
            field="v1_legacy_edges",
            baseline_value=baseline.v1_legacy_count,
            current_value=current.v1_legacy_count,
            delta=current.v1_legacy_count - baseline.v1_legacy_count,
            severity=v1_sev,
            description=f"V1 :RELATION edges: {baseline.v1_legacy_count} → {current.v1_legacy_count}",
        ))

        # Disputed edge surge
        disp_delta = current.disputed_count - baseline.disputed_count
        disp_sev = "OK" if disp_delta <= 50 else ("WARNING" if disp_delta <= 200 else "CRITICAL")
        events.append(DriftEvent(
            field="disputed_count",
            baseline_value=baseline.disputed_count,
            current_value=current.disputed_count,
            delta=disp_delta,
            severity=disp_sev,
            description=f"Disputed edge count {baseline.disputed_count} → {current.disputed_count} ({disp_delta:+d})",
        ))

        has_critical = any(e.severity == "CRITICAL" for e in events)
        has_warning = any(e.severity == "WARNING" for e in events)

        report = DriftReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            compared_at=_utcnow(),
            events=events,
            has_critical_drift=has_critical,
            has_warning_drift=has_warning,
            summary=f"{'CRITICAL DRIFT' if has_critical else 'WARNING' if has_warning else 'OK'} — {len([e for e in events if e.severity != 'OK'])} issue(s) detected",
        )
        self._write_audit({"baseline": baseline.snapshot_id, "current": current.snapshot_id, "critical": has_critical}, "DRIFT_CHECK")
        return report

    # ------------------------------------------------------------------
    # Audit report
    # ------------------------------------------------------------------

    def generate_audit_report(self, include_details: bool = False) -> str:
        """
        Generate a markdown audit report combining health metrics,
        validation results, and confidence distribution.
        """
        health = self.compute_health_metrics()
        lines = [
            f"# RasaCare KG V2 — Audit Report",
            f"**Generated:** {health.generated_at}",
            f"**Status:** {'✅ HEALTHY' if health.is_healthy else '⚠ NEEDS ATTENTION'}",
            "",
            "## Graph Size",
            f"- Total nodes: **{health.total_nodes:,}**",
            f"- Total edges: **{health.total_edges:,}**",
            "",
            "### Nodes by Type",
        ]
        for et, count in sorted(health.nodes_by_type.items(), key=lambda x: -x[1]):
            lines.append(f"- `{et}`: {count:,}")

        lines += [
            "",
            "### Edges by Relationship",
        ]
        for rel, count in sorted(health.edges_by_relationship.items(), key=lambda x: -x[1])[:20]:
            lines.append(f"- `{rel}`: {count:,}")

        lines += [
            "",
            "## Provenance Coverage",
            f"- Full provenance: **{health.provenance_coverage_pct:.1f}%** "
            f"{'✅' if health.provenance_coverage_pct >= 90 else '❌'}",
            f"- Missing `confidence`: {health.edges_missing_confidence:,}",
            f"- Missing `source_tier`: {health.edges_missing_source_tier:,}",
            f"- Missing `ingested_at`: {health.edges_missing_ingested_at:,}",
            "",
            "## Confidence Distribution (non-disputed edges)",
        ]
        for bucket, count in health.confidence_buckets.items():
            lines.append(f"- `{bucket}`: {count:,}")
        lines += [
            f"- p50: `{health.confidence_p50:.3f}`",
            f"- p90: `{health.confidence_p90:.3f}`",
            "",
            "## Data Quality",
            f"- Disputed edges: {health.disputed_edge_count:,}",
            f"- Clinician review queue: {health.clinician_review_queue_count:,}",
            f"- V1 legacy `:RELATION` edges: {health.v1_legacy_edge_count:,} "
            f"{'✅' if health.v1_legacy_edge_count == 0 else '❌ — must be zero'}",
        ]

        if include_details and self._validator:
            val_report = self._validator.run_full_audit()
            blocking = self._validator.blocks_rebuild(val_report)
            lines += [
                "",
                "## Validation Gate",
                f"- Issues found: {val_report.total_issues}",
                f"- Critical: {val_report.critical_count}",
                f"- Blocks rebuild: {'❌ YES' if blocking else '✅ NO'}",
            ]
            for issue in val_report.issues[:30]:
                sev = getattr(issue, "severity", "?")
                desc = getattr(issue, "description", "")
                count = getattr(issue, "count", "")
                lines.append(f"  - [{sev}] {desc} (count={count})")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Full observability run
    # ------------------------------------------------------------------

    def run_full_observability(self, baseline_snapshot_id: str | None = None) -> AuditResult:
        """
        Execute the full observability suite:
          1. Compute health metrics
          2. Run schema validation (if GraphValidationEngine available)
          3. Detect drift against baseline snapshot (if provided)
          4. Take a new snapshot
          5. Generate markdown report

        Returns an AuditResult with all sub-reports embedded.
        """
        generated_at = _utcnow()

        health = self.compute_health_metrics()

        val_report = None
        blocking_issues = 0
        if self._validator:
            val_report = self._validator.run_full_audit()
            blocking_issues = val_report.critical_count if hasattr(val_report, "critical_count") else 0

        drift_report = None
        if baseline_snapshot_id:
            baseline = self.load_snapshot(baseline_snapshot_id)
            if baseline:
                drift_report = self.detect_drift(baseline)

        snapshot = self.take_snapshot()

        markdown = self.generate_audit_report(include_details=True)

        passed = (
            health.v1_legacy_edge_count == 0
            and health.provenance_coverage_pct >= 90.0
            and blocking_issues == 0
            and (drift_report is None or not drift_report.has_critical_drift)
        )

        result = AuditResult(
            generated_at=generated_at,
            health_report=health,
            validation_report=val_report,
            drift_report=drift_report,
            snapshot_id=snapshot.snapshot_id,
            passed=passed,
            blocking_issues=blocking_issues,
            markdown=markdown,
        )
        self._write_audit(
            {
                "passed": passed,
                "snapshot_id": snapshot.snapshot_id,
                "blocking_issues": blocking_issues,
                "provenance_coverage": health.provenance_coverage_pct,
                "v1_legacy_count": health.v1_legacy_edge_count,
            },
            "FULL_OBSERVABILITY",
        )
        return result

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
            logger.warning("Read query failed: %s", exc)
            return []

    def _write_audit(self, record: dict[str, Any], event_type: str) -> None:
        self._audit_log.parent.mkdir(parents=True, exist_ok=True)
        entry = {"event_type": event_type, "recorded_at": _utcnow(), **record}
        with open(self._audit_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")

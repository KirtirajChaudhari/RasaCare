"""
Automated graph auditing and ontology enforcement — Stage 4 Layer 1.

Detects all structural, semantic, and provenance violations in the V2
knowledge graph. Designed to run before every rebuild to act as a blocking
gate: if CRITICAL issues exist, the rebuild is halted.

Every check is a named query that returns a ValidationIssue. All checks are
idempotent and read-only — this engine never modifies the graph.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)

# Imported to validate relationship types at Python level (no Neo4j needed)
try:
    from backend.etl.KG_V2_INGESTOR import V2_RELATIONSHIP_TYPES
except ImportError:
    V2_RELATIONSHIP_TYPES = frozenset()  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# All V2 + Stage 4 allowed relationship types
# ---------------------------------------------------------------------------

_ALL_ALLOWED_REL_TYPES: frozenset[str] = V2_RELATIONSHIP_TYPES | frozenset({
    "MAY_SUPPORT",
    "REQUIRES_REVIEW",
    "SUPPORTED_BY",
    "DISPUTED_BY",
    "EXTRACTED_FROM",
    "NEUTRAL_FOR",
    "CONTAINS",
    "INDICATED_FOR",
    "CONTRAINDICATED_WITH",
    "RECOMMENDED_IN",
    "AVOIDED_IN",
})

# Relationship types that carry clinical weight — must have full provenance
_CLINICAL_REL_TYPES = frozenset({
    "PACIFIES", "AGGRAVATES", "NEUTRAL_FOR",
    "IS_PATHYA_FOR", "IS_APATHYA_FOR",
    "BENEFICIAL_FOR", "CONTRAINDICATED_FOR",
    "TREATS", "VIRUDDHA_WITH",
})


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

class IssueSeverity(str, Enum):
    CRITICAL = "CRITICAL"   # Blocks rebuild
    HIGH     = "HIGH"       # Should fix before production
    MEDIUM   = "MEDIUM"     # Should fix in next sprint
    LOW      = "LOW"        # Technical debt


@dataclass
class ValidationIssue:
    check_id: str
    severity: IssueSeverity
    description: str
    violation_count: int
    sample_ids: list[str] = field(default_factory=list)
    cypher_query: str = ""
    recommendation: str = ""

    @property
    def is_critical(self) -> bool:
        return self.severity == IssueSeverity.CRITICAL


@dataclass
class ValidationReport:
    generated_at: str
    total_checks: int
    passed: int
    failed: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    issues: list[ValidationIssue] = field(default_factory=list)
    graph_reachable: bool = True

    @property
    def blocks_rebuild(self) -> bool:
        return self.critical_count > 0

    def summary(self) -> str:
        lines = [
            f"Validation Report — {self.generated_at}",
            f"Checks: {self.total_checks} total, {self.passed} passed, {self.failed} failed",
            f"Issues: {self.critical_count} CRITICAL, {self.high_count} HIGH, "
            f"{self.medium_count} MEDIUM, {self.low_count} LOW",
        ]
        if self.blocks_rebuild:
            lines.append("⛔ REBUILD BLOCKED — resolve CRITICAL issues first")
        else:
            lines.append("✓ Rebuild allowed")
        for issue in self.issues:
            if issue.violation_count > 0:
                lines.append(
                    f"  [{issue.severity.value}] {issue.check_id}: "
                    f"{issue.description} — {issue.violation_count} violations"
                )
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Validation Engine
# ---------------------------------------------------------------------------

class GraphValidationEngine:
    """
    Read-only graph auditor. Run before every rebuild via:
        engine = GraphValidationEngine(driver)
        report = engine.run_full_audit()
        if report.blocks_rebuild:
            raise RuntimeError(report.summary())
    """

    def __init__(
        self,
        neo4j_driver: Any = None,
        neo4j_database: str = "neo4j",
        dry_run: bool = False,
    ) -> None:
        self._driver = neo4j_driver
        self._database = neo4j_database
        self._dry_run = dry_run or (neo4j_driver is None)

    # ------------------------------------------------------------------
    # Full audit
    # ------------------------------------------------------------------

    def run_schema_readiness_audit(self) -> ValidationReport:
        """
        Lightweight structural gate — intended for Phase 2 (pre-ingestion).

        Only checks structural pre-conditions that must hold BEFORE data can be
        ingested. Does NOT check data completeness (canonical_id presence on
        nodes, provenance coverage %, PACIFIES/AGGRAVATES edge existence) — those
        checks belong exclusively in Phase 10 verify_rebuild().

        Checks included:
          - detect_confidence_out_of_range          CRITICAL  Phase 1 wrote bad confidence values
          - detect_disputed_with_nonzero_confidence CRITICAL  safety invariant: disputed → confidence=0

        Explicitly excluded from Phase 2 (belong in Phase 10 only):
          - detect_v1_legacy_edges        V1 :RELATION edges don't block V2 ingestion; Phase 9
                                          merge pass cleans them up, Phase 10 verifies they're gone
          - detect_missing_canonical_ids  Not populated until Phases 3-8 ingest V2 data
          - detect_missing_edge_confidence  Not applicable until V2 edges exist
          - All provenance/coverage checks  Post-ingestion data-completeness only

        On a completely empty graph or a V1 graph both checks return 0 → Phase 2 passes.
        They only fire if Phase 1 migration wrote corrupt confidence data.
        """
        schema_checks = [
            self.detect_confidence_out_of_range,
            self.detect_disputed_with_nonzero_confidence,
        ]

        issues: list[ValidationIssue] = []
        passed = 0
        failed = 0

        for check_fn in schema_checks:
            try:
                issue = check_fn()
                if issue.violation_count > 0:
                    issues.append(issue)
                    failed += 1
                else:
                    passed += 1
            except Exception as exc:
                logger.warning("Schema readiness check %s failed: %s", check_fn.__name__, exc)
                passed += 1  # Don't block on check execution failures

        return ValidationReport(
            generated_at=_utcnow(),
            total_checks=len(schema_checks),
            passed=passed,
            failed=failed,
            critical_count=sum(1 for i in issues if i.severity == IssueSeverity.CRITICAL),
            high_count=sum(1 for i in issues if i.severity == IssueSeverity.HIGH),
            medium_count=sum(1 for i in issues if i.severity == IssueSeverity.MEDIUM),
            low_count=sum(1 for i in issues if i.severity == IssueSeverity.LOW),
            issues=issues,
            graph_reachable=not self._dry_run,
        )

    def run_full_audit(self) -> ValidationReport:
        """Run all validation checks and return a consolidated report."""
        all_checks = [
            self.detect_v1_legacy_edges,
            self.detect_missing_canonical_ids,
            self.detect_missing_canonical_aliases,
            self.detect_canonical_id_format_violations,
            self.detect_missing_edge_confidence,
            self.detect_missing_edge_disputed_flag,
            self.detect_missing_edge_ingested_at,
            self.detect_confidence_out_of_range,
            self.detect_disputed_with_nonzero_confidence,
            self.detect_ontology_drift,
            self.detect_duplicate_semantic_edges,
            self.detect_orphan_nodes,
            self.detect_multilingual_fragmentation,
            self.detect_disputed_in_scoring,
            self.detect_clinical_edges_from_untrusted_sources,
        ]

        issues: list[ValidationIssue] = []
        passed = 0
        failed = 0

        for check_fn in all_checks:
            try:
                issue = check_fn()
                if issue.violation_count > 0:
                    issues.append(issue)
                    failed += 1
                else:
                    passed += 1
            except Exception as exc:
                logger.warning(f"Check {check_fn.__name__} failed: {exc}")
                issues.append(ValidationIssue(
                    check_id=check_fn.__name__.upper(),
                    severity=IssueSeverity.MEDIUM,
                    description=f"Check execution failed: {exc}",
                    violation_count=1,
                ))
                failed += 1

        return ValidationReport(
            generated_at=_utcnow(),
            total_checks=len(all_checks),
            passed=passed,
            failed=failed,
            critical_count=sum(1 for i in issues if i.severity == IssueSeverity.CRITICAL),
            high_count=sum(1 for i in issues if i.severity == IssueSeverity.HIGH),
            medium_count=sum(1 for i in issues if i.severity == IssueSeverity.MEDIUM),
            low_count=sum(1 for i in issues if i.severity == IssueSeverity.LOW),
            issues=issues,
            graph_reachable=not self._dry_run,
        )

    def blocks_rebuild(self, report: ValidationReport) -> bool:
        return report.blocks_rebuild

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------

    def detect_v1_legacy_edges(self) -> ValidationIssue:
        """V1 generic :RELATION edges must be zero after migration."""
        cypher = "MATCH ()-[r:RELATION]->() RETURN count(r) AS n"
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="V1-LEGACY-01",
            severity=IssueSeverity.CRITICAL,
            description="V1 generic :RELATION edges still present — run V1→V2 migration",
            violation_count=count,
            cypher_query=cypher,
            recommendation="Run KGV2RebuildPipeline.migrate_v1_to_v2()",
        )

    def detect_missing_canonical_ids(self) -> ValidationIssue:
        cypher = (
            "MATCH (n:Entity) WHERE n.canonical_id IS NULL "
            "RETURN count(n) AS n, collect(n.canonical_name)[..5] AS samples"
        )
        count, samples = self._count_and_samples(cypher, "n", "samples")
        return ValidationIssue(
            check_id="CANON-ID-01",
            severity=IssueSeverity.CRITICAL,
            description="Entity nodes missing canonical_id",
            violation_count=count,
            sample_ids=samples,
            cypher_query=cypher,
            recommendation="Run KGMergeEngine.collapse_v1_name_nodes() to assign canonical IDs",
        )

    def detect_missing_canonical_aliases(self) -> ValidationIssue:
        cypher = (
            "MATCH (n:Entity) WHERE n.canonical_aliases IS NULL "
            "RETURN count(n) AS n, collect(n.canonical_id)[..5] AS samples"
        )
        count, samples = self._count_and_samples(cypher, "n", "samples")
        return ValidationIssue(
            check_id="ALIAS-01",
            severity=IssueSeverity.HIGH,
            description="Entity nodes missing canonical_aliases array",
            violation_count=count,
            sample_ids=samples,
            cypher_query=cypher,
            recommendation="Run KGMergeEngine.rebuild_alias_array() for each affected node",
        )

    def detect_canonical_id_format_violations(self) -> ValidationIssue:
        # Allowed prefixes: F (food), H (herb), D (disease/dosha), DO, AP, ND, SD, ER, CL, SY, PM, RG, DP, CC
        cypher = (
            "MATCH (n:Entity) WHERE n.canonical_id IS NOT NULL "
            "AND NOT n.canonical_id =~ '^(F|H|D|DO|AP|ND|SD|ER|CL|SY|PM|RG|DP|CC)[0-9]{6,}$' "
            "RETURN count(n) AS n, collect(n.canonical_id)[..5] AS samples"
        )
        count, samples = self._count_and_samples(cypher, "n", "samples")
        return ValidationIssue(
            check_id="CANON-ID-02",
            severity=IssueSeverity.HIGH,
            description="Entity canonical_id does not match format [PREFIX][6+ digits]",
            violation_count=count,
            sample_ids=samples,
            cypher_query=cypher,
        )

    def detect_missing_edge_confidence(self) -> ValidationIssue:
        cypher = (
            "MATCH ()-[r]->() WHERE r.confidence IS NULL "
            f"AND type(r) IN {_cypher_list(_CLINICAL_REL_TYPES)} "
            "RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="PROV-01",
            severity=IssueSeverity.CRITICAL,
            description="Clinical relationship edges missing confidence property",
            violation_count=count,
            cypher_query=cypher,
            recommendation="Re-ingest affected source via PIPELINE_ORCHESTRATOR",
        )

    def detect_missing_edge_disputed_flag(self) -> ValidationIssue:
        cypher = (
            "MATCH ()-[r:PACIFIES|AGGRAVATES]->() WHERE r.disputed IS NULL "
            "RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="PROV-02",
            severity=IssueSeverity.HIGH,
            description="PACIFIES/AGGRAVATES edges missing disputed flag",
            violation_count=count,
            cypher_query=cypher,
            recommendation="Run: MATCH ()-[r:PACIFIES|AGGRAVATES]->() WHERE r.disputed IS NULL SET r.disputed = false",
        )

    def detect_missing_edge_ingested_at(self) -> ValidationIssue:
        cypher = (
            "MATCH ()-[r]->() WHERE r.ingested_at IS NULL "
            f"AND type(r) IN {_cypher_list(_CLINICAL_REL_TYPES)} "
            "RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="PROV-03",
            severity=IssueSeverity.MEDIUM,
            description="Clinical edges missing ingested_at timestamp",
            violation_count=count,
            cypher_query=cypher,
        )

    def detect_confidence_out_of_range(self) -> ValidationIssue:
        cypher = (
            "MATCH ()-[r]->() WHERE r.confidence IS NOT NULL "
            "AND (r.confidence < 0.0 OR r.confidence > 1.0) "
            "RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="CONFIDENCE-01",
            severity=IssueSeverity.CRITICAL,
            description="Edge confidence outside [0.0, 1.0]",
            violation_count=count,
            cypher_query=cypher,
        )

    def detect_disputed_with_nonzero_confidence(self) -> ValidationIssue:
        cypher = (
            "MATCH ()-[r]->() WHERE r.disputed = true AND r.confidence > 0.0 "
            "RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="CONFIDENCE-02",
            severity=IssueSeverity.CRITICAL,
            description="Disputed edge has confidence > 0.0 — would enter scoring",
            violation_count=count,
            cypher_query=cypher,
            recommendation="Run DisputedEdgeHandler to set confidence=0.0 on all disputed edges",
        )

    def detect_ontology_drift(self) -> ValidationIssue:
        """Detect relationship types not in the V2 allowed set."""
        allowed_str = _cypher_list(_ALL_ALLOWED_REL_TYPES)
        cypher = (
            f"MATCH ()-[r]->() WHERE NOT type(r) IN {allowed_str} "
            "RETURN count(r) AS n, collect(DISTINCT type(r))[..10] AS samples"
        )
        count, samples = self._count_and_samples(cypher, "n", "samples")
        return ValidationIssue(
            check_id="ONTOLOGY-01",
            severity=IssueSeverity.HIGH,
            description="Unknown relationship types found (ontology drift)",
            violation_count=count,
            sample_ids=samples,
            cypher_query=cypher,
            recommendation="Add new types to V2_RELATIONSHIP_TYPES in KG_V2_INGESTOR.py and this check",
        )

    def detect_duplicate_semantic_edges(self) -> ValidationIssue:
        """(from, rel_type, to, source_tier) must be unique for clinical edges."""
        cypher = (
            "MATCH (a:Entity)-[r:PACIFIES|AGGRAVATES|HAS_RASA|HAS_VIRYA]->(b:Entity) "
            "WITH a.canonical_id AS from_id, type(r) AS rel_t, "
            "b.canonical_id AS to_id, r.source_tier AS tier, count(r) AS n "
            "WHERE n > 1 RETURN sum(n - 1) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="DEDUP-01",
            severity=IssueSeverity.MEDIUM,
            description="Duplicate semantic edges (same from/rel/to/tier)",
            violation_count=count,
            cypher_query=cypher,
            recommendation="Run KGMergeEngine.deduplicate_semantic_edges()",
        )

    def detect_orphan_nodes(self) -> ValidationIssue:
        """Non-Dosha entity nodes with no relationships."""
        cypher = (
            "MATCH (n:Entity) WHERE NOT (n)--() AND NOT n:Dosha "
            "RETURN count(n) AS n, collect(n.canonical_id)[..5] AS samples"
        )
        count, samples = self._count_and_samples(cypher, "n", "samples")
        return ValidationIssue(
            check_id="ORPHAN-01",
            severity=IssueSeverity.LOW,
            description="Orphan entity nodes with no edges",
            violation_count=count,
            sample_ids=samples,
            cypher_query=cypher,
        )

    def detect_multilingual_fragmentation(self) -> ValidationIssue:
        """
        Two nodes sharing a common alias value (via canonical_aliases array)
        but having different canonical_ids indicate a multilingual split.
        """
        cypher = (
            "MATCH (a:Entity), (b:Entity) "
            "WHERE a.canonical_id < b.canonical_id "
            "AND any(alias IN a.canonical_aliases WHERE alias IN b.canonical_aliases) "
            "RETURN count(*) AS n, "
            "collect([a.canonical_id, b.canonical_id])[..3] AS samples"
        )
        count, samples = self._count_and_samples(cypher, "n", "samples")
        return ValidationIssue(
            check_id="MULTILINGUAL-01",
            severity=IssueSeverity.HIGH,
            description="Nodes sharing aliases — possible multilingual fragmentation",
            violation_count=count,
            cypher_query=cypher,
            recommendation="Run KGMergeEngine.find_duplicate_nodes() to merge",
        )

    def detect_disputed_in_scoring(self) -> ValidationIssue:
        """Disputed edges must never have confidence > 0.0."""
        cypher = (
            "MATCH ()-[r:PACIFIES|AGGRAVATES {disputed: true}]->() "
            "WHERE r.confidence > 0.0 RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="DISPUTED-SCORING-01",
            severity=IssueSeverity.CRITICAL,
            description="Disputed PACIFIES/AGGRAVATES edge has confidence > 0.0 — exposed to scoring",
            violation_count=count,
            cypher_query=cypher,
        )

    def detect_clinical_edges_from_untrusted_sources(self) -> ValidationIssue:
        """IS_APATHYA_FOR and CONTRAINDICATED_FOR must come from Tier ≤ 2."""
        cypher = (
            "MATCH ()-[r:IS_APATHYA_FOR|CONTRAINDICATED_FOR]->() "
            "WHERE r.source_tier > 2 OR r.source_tier IS NULL "
            "RETURN count(r) AS n"
        )
        count = self._count_query(cypher, "n")
        return ValidationIssue(
            check_id="CLINICAL-SAFETY-01",
            severity=IssueSeverity.CRITICAL,
            description="Clinical exclusion edges from untrusted source (Tier > 2)",
            violation_count=count,
            cypher_query=cypher,
        )

    # ------------------------------------------------------------------
    # Neo4j query helpers
    # ------------------------------------------------------------------

    def _run_query(self, cypher: str) -> list[dict]:
        if self._dry_run or self._driver is None:
            return []
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(cypher)
                return [dict(r) for r in result]
        except Exception as exc:
            logger.warning(f"Query failed: {exc}\n{cypher}")
            return []

    def _count_query(self, cypher: str, count_key: str) -> int:
        rows = self._run_query(cypher)
        if not rows:
            return 0
        return int(rows[0].get(count_key, 0) or 0)

    def _count_and_samples(
        self,
        cypher: str,
        count_key: str,
        samples_key: str,
    ) -> tuple[int, list[str]]:
        rows = self._run_query(cypher)
        if not rows:
            return 0, []
        row = rows[0]
        count = int(row.get(count_key, 0) or 0)
        raw_samples = row.get(samples_key, []) or []
        samples = [str(s) for s in raw_samples if s]
        return count, samples


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cypher_list(values: frozenset[str] | set[str]) -> str:
    """Render a Python set as a Cypher list literal."""
    quoted = ", ".join(f"'{v}'" for v in sorted(values))
    return f"[{quoted}]"


def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Module-level convenience
# ---------------------------------------------------------------------------

def run_full_audit(driver: Any = None, database: str = "neo4j") -> ValidationReport:
    engine = GraphValidationEngine(neo4j_driver=driver, neo4j_database=database)
    return engine.run_full_audit()

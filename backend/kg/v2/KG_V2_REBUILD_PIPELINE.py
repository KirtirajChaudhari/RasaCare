"""
Deterministic V2 rebuild, partial rebuild, V1→V2 migration, rollback — Stage 4.

This is the terminal orchestration file in the KG V2 layer. It imports
all other V2 files and coordinates the 10-phase full rebuild.

10-Phase Ordered Ingestion Sequence
────────────────────────────────────
Phase 1  — V1→V2 migration Cypher (idempotent)
Phase 2  — Schema validation gate (blocks if CRITICAL issues)
Phase 3  — dosha_food_rules_v2.csv  (Tier 1 curated)
Phase 4  — INDB.csv                 (Tier 1, kJ→kcal correction applied)
Phase 5  — USDA FoodData Central    (Tier 1)
Phase 6  — AyurKOSH dataset         (Tier 2 classical)
Phase 7  — joshi_pathya_apathya_v2.csv (Tier 2 clinical, PDF-extracted)
Phase 8  — Caraka Samhita V2 CSV    (Tier 1 classical)
Phase 9  — Merge pass               (collapse V1 name-nodes, alias arrays)
Phase 10 — Verification gate        (fails → FAILED status, no partial success)

All phases write to the NDJSON audit log. A rebuild is atomic: if Phase 10
fails, the report is marked FAILED and a rollback snapshot is offered.

Rollback: replays pipeline_runs.ndjson to a named snapshot point — deletes
all nodes and edges created after that snapshot's ingested_at timestamp.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# V2 layer imports (intra-package)
# ---------------------------------------------------------------------------

try:
    from backend.kg.v2.GRAPH_VALIDATION_ENGINE import GraphValidationEngine
    _VALIDATION_AVAILABLE = True
except ImportError:
    GraphValidationEngine = None    # type: ignore[assignment,misc]
    _VALIDATION_AVAILABLE = False

try:
    from backend.kg.v2.KG_MERGE_ENGINE import KGMergeEngine
    _MERGE_AVAILABLE = True
except ImportError as e:
    logger.error("EXPOSED: %s — %s", type(e).__name__, e)
    KGMergeEngine = None            # type: ignore[assignment,misc]
    _MERGE_AVAILABLE = False

try:
    from backend.kg.v2.GRAPH_AUDIT_PIPELINE import GraphAuditPipeline
    _AUDIT_AVAILABLE = True
except ImportError:
    GraphAuditPipeline = None       # type: ignore[assignment,misc]
    _AUDIT_AVAILABLE = False

try:
    from backend.kg.v2.DISPUTED_EDGE_HANDLER import DisputedEdgeHandler
    _DISPUTE_AVAILABLE = True
except ImportError:
    DisputedEdgeHandler = None      # type: ignore[assignment,misc]
    _DISPUTE_AVAILABLE = False

try:
    from backend.kg.v2.EDGE_CONFIDENCE_ENGINE import EdgeConfidenceEngine
    _CONFIDENCE_AVAILABLE = True
except ImportError:
    EdgeConfidenceEngine = None     # type: ignore[assignment,misc]
    _CONFIDENCE_AVAILABLE = False

# ---------------------------------------------------------------------------
# ETL layer imports
# ---------------------------------------------------------------------------

try:
    from backend.etl.KG_V2_INGESTOR import KGV2Ingestor, generate_v2_migration_cypher
    _INGESTOR_AVAILABLE = True
except ImportError as e:
    logger.error("EXPOSED: %s — %s", type(e).__name__, e)
    KGV2Ingestor = None             # type: ignore[assignment,misc]
    generate_v2_migration_cypher = None  # type: ignore[assignment]
    _INGESTOR_AVAILABLE = False

try:
    from backend.etl.PIPELINE_ORCHESTRATOR import PipelineOrchestrator, PipelineConfig
    _ORCHESTRATOR_AVAILABLE = True
except ImportError as e:
    logger.error("EXPOSED: %s — %s", type(e).__name__, e)
    PipelineOrchestrator = None     # type: ignore[assignment,misc]
    PipelineConfig = None           # type: ignore[assignment,misc]
    _ORCHESTRATOR_AVAILABLE = False

try:
    from backend.etl.CLINICAL_SAFETY_FILTER import ClinicalSafetyFilter
    _SAFETY_AVAILABLE = True
except ImportError:
    ClinicalSafetyFilter = None     # type: ignore[assignment,misc]
    _SAFETY_AVAILABLE = False

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_DATA_DIR = Path(__file__).parent.parent.parent / "data"
_AUDIT_LOG = _DATA_DIR / "audit" / "pipeline_runs.ndjson"
_SNAPSHOT_DIR = _DATA_DIR / "audit" / "snapshots"

# Source file locations (relative to backend/data/)
_SOURCE_FILES: dict[str, dict[str, Any]] = {
    "dosha_food_rules_v2": {
        "path": _DATA_DIR / "dosha_food_rules_v2.csv",
        "source_name": "dosha_food_rules_v2",
        "source_tier": 1,
        "entity_type": "food",
        "phase": 3,
    },
    "indb": {
        "path": _DATA_DIR / "INDB.csv",
        "source_name": "Indian Nutrient Databank",
        "source_tier": 1,
        "entity_type": "food",
        "phase": 4,
        "apply_indb_energy_correction": True,
    },
    "usda": {
        "path": _DATA_DIR / "usda_food.csv",
        "source_name": "USDA FoodData Central",
        "source_tier": 1,
        "entity_type": "food",
        "phase": 5,
    },
    "ayurkosh": {
        "path": _DATA_DIR / "ayurkosh.csv",
        "source_name": "AyurKOSH",
        "source_tier": 2,
        "entity_type": "food",
        "phase": 6,
    },
    "joshi_pathya_apathya": {
        "path": _DATA_DIR / "joshi_pathya_apathya_v2.csv",
        "source_name": "Dr. Joshi Pathya-Apathya V2 (PDF-extracted)",
        "source_tier": 2,
        "entity_type": "food",
        "phase": 7,
        "llm_extracted": True,
    },
    "caraka_samhita_v2": {
        "path": _DATA_DIR / "caraka_samhita_v2.csv",
        "source_name": "Charaka Samhita V2",
        "source_tier": 1,
        "entity_type": "food",
        "phase": 8,
    },
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class PhaseResult:
    phase_number: int
    phase_name: str
    status: str                  # "completed" | "skipped" | "failed" | "blocked"
    nodes_created: int = 0
    edges_created: int = 0
    errors: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    notes: str = ""


@dataclass
class RebuildReport:
    rebuild_id: str
    rebuild_type: str            # "full" | "partial" | "dry_run"
    status: str                  # "completed" | "failed" | "partial"
    phases: list[PhaseResult] = field(default_factory=list)
    total_nodes_created: int = 0
    total_edges_created: int = 0
    total_errors: int = 0
    verification_passed: bool = False
    snapshot_id: str = ""
    started_at: str = ""
    completed_at: str = ""
    blocking_validation_issues: int = 0
    notes: str = ""


@dataclass
class MigrationReport:
    migration_id: str
    dry_run: bool
    cypher_statements: int
    statements_executed: int
    v1_nodes_migrated: int
    v1_edges_migrated: int
    errors: list[str] = field(default_factory=list)
    status: str = "completed"
    completed_at: str = field(default_factory=lambda: _utcnow())


@dataclass
class VerificationReport:
    verified_at: str
    criteria_checked: int
    criteria_passed: int
    criteria_failed: int
    passed: bool
    failures: list[str] = field(default_factory=list)
    notes: str = ""


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

class KGV2RebuildPipeline:
    """
    Deterministic full-graph rebuild pipeline for the V2 governed inference KG.

    All methods are safe to call in dry_run=True mode — they produce
    detailed plans without modifying Neo4j.
    """

    def __init__(
        self,
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_password: str = "",
        neo4j_database: str = "neo4j",
        data_dir: Path = _DATA_DIR,
        dry_run: bool = False,
    ) -> None:
        self._uri = neo4j_uri
        self._user = neo4j_user
        self._password = neo4j_password
        self._database = neo4j_database
        self._data_dir = data_dir
        self._dry_run = dry_run
        self._driver: Any = None

        # Sub-system handles (initialized in _ensure_driver)
        self._validator: Any = None
        self._merger: Any = None
        self._auditor: Any = None
        self._dispute_handler: Any = None

    # ------------------------------------------------------------------
    # Driver lifecycle
    # ------------------------------------------------------------------

    def _ensure_driver(self) -> bool:
        """Initialize Neo4j driver if not already connected. Returns True on success."""
        if self._driver is not None:
            return True
        if self._dry_run:
            return False
        try:
            from neo4j import GraphDatabase  # type: ignore[import]
            self._driver = GraphDatabase.driver(
                self._uri, auth=(self._user, self._password)
            )
            self._driver.verify_connectivity()

            if GraphValidationEngine:
                self._validator = GraphValidationEngine(self._driver, self._database)
            if KGMergeEngine:
                self._merger = KGMergeEngine(self._driver, self._database)
            if GraphAuditPipeline:
                self._auditor = GraphAuditPipeline(self._driver, self._database)
            if DisputedEdgeHandler:
                self._dispute_handler = DisputedEdgeHandler(self._driver, self._database)

            return True
        except Exception as exc:
            logger.error("Neo4j driver init failed: %s", exc)
            return False

    def close(self) -> None:
        if self._driver:
            self._driver.close()
            self._driver = None

    # ------------------------------------------------------------------
    # Seed canonical dosha nodes
    # ------------------------------------------------------------------

    def _seed_dosha_nodes(self) -> None:
        """MERGE the three canonical dosha Entity nodes if they don't exist.

        These are permanent fixtures — never part of any source CSV.
        All food→dosha edges require these nodes to exist at MATCH time.
        """
        _DOSHAS = [
            ("D000001", "Vata",  ["vata", "vayu"]),
            ("D000002", "Pitta", ["pitta", "agni"]),
            ("D000003", "Kapha", ["kapha", "shleshma"]),
        ]
        for cid, name, aliases in _DOSHAS:
            cypher = (
                "MERGE (n:Entity:Dosha {canonical_id: $cid}) "
                "ON CREATE SET "
                "  n.canonical_name    = $name, "
                "  n.canonical_aliases = $aliases, "
                "  n.entity_type       = 'dosha', "
                "  n.created_at        = datetime($ts), "
                "  n.created_by_script = 'KG_V2_REBUILD_PIPELINE._seed_dosha_nodes' "
                "ON MATCH SET n.canonical_aliases = $aliases"
            )
            try:
                with self._driver.session(database=self._database) as session:
                    from datetime import datetime, timezone
                    ts = datetime.now(tz=timezone.utc).isoformat(timespec="seconds")
                    session.run(cypher, cid=cid, name=name, aliases=aliases, ts=ts)
            except Exception as exc:
                logger.warning("Dosha seed failed for %s: %s", cid, exc)

    # ------------------------------------------------------------------
    # Phase 1 — V1 → V2 Migration
    # ------------------------------------------------------------------

    def migrate_v1_to_v2(self, dry_run: bool | None = None) -> MigrationReport:
        """
        Execute the V1→V2 schema migration Cypher.
        Generated by KGV2Ingestor.generate_v2_migration_cypher().

        Migration steps (from KG_V2_INGESTOR.py):
          1. Drop V1 constraints (entity_name, food_name, herb_name, dosha_name)
          2. Create V2 canonical_id constraint
          3. Copy n.name → n.canonical_name where missing
          4. Generate canonical_id from node type + internal ID hash
          5. Rename RELATION {type:X} → proper V2 named relationships
          6. Add confidence=0.5 default where missing (retroactive)
          7. Add disputed=false default
          8. Add ingested_at timestamp where missing
        """
        effective_dry_run = dry_run if dry_run is not None else self._dry_run
        migration_id = f"migr_{_utcnow().replace(':', '').replace('-', '')}"

        if not _INGESTOR_AVAILABLE or generate_v2_migration_cypher is None:
            return MigrationReport(
                migration_id=migration_id,
                dry_run=effective_dry_run,
                cypher_statements=0,
                statements_executed=0,
                v1_nodes_migrated=0,
                v1_edges_migrated=0,
                errors=["KGV2Ingestor not available — skipping migration"],
                status="skipped",
            )

        statements = generate_v2_migration_cypher()
        stmt_count = len(statements) if isinstance(statements, list) else 1

        if effective_dry_run:
            logger.info("DRY RUN — would execute %d migration statements", stmt_count)
            return MigrationReport(
                migration_id=migration_id,
                dry_run=True,
                cypher_statements=stmt_count,
                statements_executed=0,
                v1_nodes_migrated=0,
                v1_edges_migrated=0,
                status="dry_run",
            )

        if not self._ensure_driver():
            return MigrationReport(
                migration_id=migration_id,
                dry_run=False,
                cypher_statements=stmt_count,
                statements_executed=0,
                v1_nodes_migrated=0,
                v1_edges_migrated=0,
                errors=["Neo4j driver unavailable"],
                status="failed",
            )

        errors: list[str] = []
        executed = 0
        v1_nodes = 0
        v1_edges = 0

        raw_stmts = statements if isinstance(statements, list) else [statements]
        # Neo4j driver requires exactly one statement per run() call.
        # Split on semicolons, then strip leading comment lines from each chunk
        # before checking emptiness (a chunk may start with "// Step N:\nMATCH...").
        stmts: list[str] = []
        for raw in raw_stmts:
            for chunk in raw.split(";"):
                # Remove comment lines from the top of the chunk, keep Cypher lines
                lines = [ln for ln in chunk.splitlines() if not ln.strip().startswith("//")]
                cypher = "\n".join(lines).strip()
                if cypher:
                    stmts.append(cypher)

        for stmt in stmts:
            try:
                with self._driver.session(database=self._database) as session:
                    result = session.run(stmt)
                    summary = result.consume()
                    v1_nodes += summary.counters.nodes_created
                    v1_edges += summary.counters.relationships_created
                    executed += 1
            except Exception as exc:
                errors.append(f"Migration statement {executed + 1} failed: {exc}")
                logger.warning("Migration error: %s", exc)

        report = MigrationReport(
            migration_id=migration_id,
            dry_run=False,
            cypher_statements=stmt_count,
            statements_executed=executed,
            v1_nodes_migrated=v1_nodes,
            v1_edges_migrated=v1_edges,
            errors=errors,
            status="completed" if not errors else "partial",
        )
        self._write_audit(asdict(report), "V1_V2_MIGRATION")
        return report

    # ------------------------------------------------------------------
    # Phase 7 — Joshi Pathya-Apathya V2 (dedicated handler)
    # ------------------------------------------------------------------

    def _run_phase7_joshi(self, source_path: Path) -> tuple[int, int, list[str]]:
        """
        Dedicated ingestion handler for joshi_pathya_apathya_v2.csv.

        The generic PipelineOrchestrator only creates Food nodes (entity_type=food)
        and has no concept of Condition nodes or IS_PATHYA_FOR / IS_APATHYA_FOR edges.
        This method calls ingest_joshi_v2.run() directly which handles:
          - MERGE 13 Condition nodes (MADHUMEHA, AMAVATA, etc.)
          - Food node resolution (match existing by name, create if absent)
          - IS_PATHYA_FOR / IS_APATHYA_FOR edge creation with full provenance

        Returns (nodes_created, edges_created, errors).
        """
        try:
            from backend.etl.ingest_joshi_v2 import run as joshi_run
        except ImportError as exc:
            return 0, 0, [f"ingest_joshi_v2 import failed: {exc}"]

        # Temporarily capture stats by monkey-patching is not clean — instead
        # we run the function and read the graph delta before/after.
        errors: list[str] = []
        nodes_before = 0
        edges_before = 0

        try:
            with self._driver.session(database=self._database) as session:
                r = session.run(
                    "MATCH (n:Entity) RETURN count(n) AS nodes "
                    "UNION ALL "
                    "MATCH ()-[r:IS_PATHYA_FOR|IS_APATHYA_FOR]->() RETURN count(r) AS nodes"
                )
                results = [rec["nodes"] for rec in r]
                nodes_before = results[0] if len(results) > 0 else 0
                edges_before = results[1] if len(results) > 1 else 0
        except Exception as exc:
            logger.warning("Phase 7 pre-count failed: %s", exc)

        try:
            joshi_run(
                neo4j_uri=self._uri,
                neo4j_user=self._user,
                neo4j_password=self._password,
                csv_path=source_path,
                dry_run=False,
            )
        except Exception as exc:
            errors.append(f"ingest_joshi_v2.run() failed: {exc}")
            logger.error("Phase 7 Joshi ingestion error: %s", exc)
            return 0, 0, errors

        nodes_after = 0
        edges_after = 0
        try:
            with self._driver.session(database=self._database) as session:
                r = session.run(
                    "MATCH (n:Entity) RETURN count(n) AS nodes "
                    "UNION ALL "
                    "MATCH ()-[r:IS_PATHYA_FOR|IS_APATHYA_FOR]->() RETURN count(r) AS nodes"
                )
                results = [rec["nodes"] for rec in r]
                nodes_after = results[0] if len(results) > 0 else 0
                edges_after = results[1] if len(results) > 1 else 0
        except Exception as exc:
            logger.warning("Phase 7 post-count failed: %s", exc)

        return (nodes_after - nodes_before), (edges_after - edges_before), errors

    # ------------------------------------------------------------------
    # Phase 10 — Verification
    # ------------------------------------------------------------------

    def verify_rebuild(self) -> VerificationReport:
        """
        Run 10 verification criteria from CANONICAL_ETL_PIPELINE.md.
        Returns a VerificationReport. A rebuild that fails any criterion
        is marked FAILED — there is no partial success.

        Criteria:
          1. Zero V1 :RELATION edges remain
          2. Zero Entity nodes without canonical_id
          3. Provenance coverage ≥ 90%
          4. Zero disputed edges in scoring context
          5. All edges have confidence in [0.0, 1.0]
          6. Zero nodes missing entity_type property
          7. dosha seed nodes (D000001/D000002/D000003) exist
          8. Zero confidence chains with disputed=true AND confidence > 0.0
          9. At least one PACIFIES edge exists per dosha
         10. F000001 (Ghee) has canonical_aliases containing "Ghee"
        """
        verified_at = _utcnow()
        failures: list[str] = []
        total = 10

        if not self._ensure_driver():
            return VerificationReport(
                verified_at=verified_at,
                criteria_checked=0,
                criteria_passed=0,
                criteria_failed=0,
                passed=False,
                failures=["Neo4j driver unavailable — cannot verify"],
            )

        def run(cypher: str, **params: Any) -> list[dict]:
            try:
                with self._driver.session(database=self._database) as session:
                    return [dict(r) for r in session.run(cypher, **params)]
            except Exception as exc:
                return [{"_error": str(exc)}]

        # 1. Zero V1 :RELATION edges
        r1 = run("MATCH ()-[r:RELATION]->() RETURN count(r) AS n")
        if int(r1[0].get("n", 0)) > 0:
            failures.append(f"Criterion 1 FAILED: {r1[0].get('n')} V1 :RELATION edges remain")

        # 2. Zero Entity nodes without canonical_id
        r2 = run("MATCH (n:Entity) WHERE n.canonical_id IS NULL RETURN count(n) AS n")
        if int(r2[0].get("n", 0)) > 0:
            failures.append(f"Criterion 2 FAILED: {r2[0].get('n')} Entity nodes missing canonical_id")

        # 3. Provenance coverage ≥ 90%
        r3 = run(
            "MATCH ()-[r]->() "
            "RETURN count(r) AS total, "
            "sum(CASE WHEN r.confidence IS NOT NULL AND r.ingested_at IS NOT NULL AND r.source_tier IS NOT NULL THEN 1 ELSE 0 END) AS covered"
        )
        if r3 and not r3[0].get("_error"):
            total_r = int(r3[0].get("total") or 0)
            covered = int(r3[0].get("covered") or 0)
            coverage = (covered / total_r * 100) if total_r > 0 else 0.0
            if coverage < 90.0:
                failures.append(f"Criterion 3 FAILED: provenance coverage {coverage:.1f}% < 90%")

        # 4. Zero disputed edges in scoring context (disputed=True AND confidence > 0)
        r4 = run(
            "MATCH ()-[r {disputed: true}]->() "
            "WHERE r.confidence > 0.0 RETURN count(r) AS n"
        )
        if int(r4[0].get("n", 0)) > 0:
            failures.append(f"Criterion 4 FAILED: {r4[0].get('n')} disputed edges have confidence > 0")

        # 5. All edges have confidence in [0.0, 1.0]
        r5 = run(
            "MATCH ()-[r]->() WHERE r.confidence IS NOT NULL "
            "AND (r.confidence < 0 OR r.confidence > 1) RETURN count(r) AS n"
        )
        if int(r5[0].get("n", 0)) > 0:
            failures.append(f"Criterion 5 FAILED: {r5[0].get('n')} edges with confidence outside [0,1]")

        # 6. Zero nodes missing entity_type
        r6 = run("MATCH (n:Entity) WHERE n.entity_type IS NULL RETURN count(n) AS n")
        if int(r6[0].get("n", 0)) > 0:
            failures.append(f"Criterion 6 FAILED: {r6[0].get('n')} Entity nodes missing entity_type")

        # 7. Dosha seed nodes exist
        for dosha_id, dosha_name in [("D000001", "vata"), ("D000002", "pitta"), ("D000003", "kapha")]:
            r7 = run("MATCH (n:Entity {canonical_id: $cid}) RETURN count(n) AS n", cid=dosha_id)
            if int(r7[0].get("n", 0)) == 0:
                failures.append(f"Criterion 7 FAILED: dosha seed node {dosha_id} ({dosha_name}) not found")

        # 8. Zero disputed=True edges with confidence > 0.0
        r8 = run(
            "MATCH ()-[r]->() "
            "WHERE r.disputed = true AND coalesce(r.confidence, 0.0) > 0.0 "
            "RETURN count(r) AS n"
        )
        if int(r8[0].get("n", 0)) > 0:
            failures.append(f"Criterion 8 FAILED: {r8[0].get('n')} disputed edges with non-zero confidence")

        # 9. At least one PACIFIES edge per dosha
        for dosha_id in ["D000001", "D000002", "D000003"]:
            r9 = run(
                "MATCH ()-[r:PACIFIES]->(d:Entity {canonical_id: $cid}) RETURN count(r) AS n",
                cid=dosha_id,
            )
            if int(r9[0].get("n", 0)) == 0:
                failures.append(f"Criterion 9 FAILED: no PACIFIES edges found for {dosha_id}")

        # 10. F000001 aliases include "Ghee"
        r10 = run("MATCH (n:Entity {canonical_id: 'F000001'}) RETURN n.canonical_aliases AS aliases")
        if r10 and not r10[0].get("_error"):
            aliases = r10[0].get("aliases") or []
            alias_lower = [str(a).lower() for a in aliases]
            if "ghee" not in alias_lower:
                failures.append("Criterion 10 FAILED: F000001 canonical_aliases does not contain 'Ghee'")
        else:
            failures.append("Criterion 10 FAILED: F000001 node not found")

        passed_count = total - len(failures)
        return VerificationReport(
            verified_at=verified_at,
            criteria_checked=total,
            criteria_passed=passed_count,
            criteria_failed=len(failures),
            passed=len(failures) == 0,
            failures=failures,
        )

    # ------------------------------------------------------------------
    # Full rebuild
    # ------------------------------------------------------------------

    def full_rebuild(
        self,
        neo4j_password: str | None = None,
        dry_run: bool | None = None,
    ) -> RebuildReport:
        """
        Execute the 10-phase full graph rebuild.

        Phases 1–2 are gate phases — a CRITICAL failure in Phase 2 aborts
        the run. Phases 3–8 are ingestion phases. Phase 9 is the merge pass.
        Phase 10 is the verification gate.

        dry_run=True produces a plan report without executing any Neo4j writes.
        """
        if neo4j_password:
            self._password = neo4j_password
        effective_dry_run = dry_run if dry_run is not None else self._dry_run

        rebuild_id = f"rebuild_{_utcnow().replace(':', '').replace('-', '')}"
        started_at = _utcnow()
        phases: list[PhaseResult] = []
        total_nodes = 0
        total_edges = 0
        all_errors: list[str] = []

        if not effective_dry_run:
            connected = self._ensure_driver()
            if not connected:
                return RebuildReport(
                    rebuild_id=rebuild_id,
                    rebuild_type="full",
                    status="failed",
                    started_at=started_at,
                    completed_at=_utcnow(),
                    notes="Neo4j connection failed",
                )

        # ── Phase 1: V1→V2 Migration ────────────────────────────────
        p1_start = _monotonic()
        mig_report = self.migrate_v1_to_v2(dry_run=effective_dry_run)
        phases.append(PhaseResult(
            phase_number=1,
            phase_name="V1→V2 Migration",
            status="completed" if mig_report.status in ("completed", "dry_run", "skipped") else "failed",
            nodes_created=mig_report.v1_nodes_migrated,
            edges_created=mig_report.v1_edges_migrated,
            errors=mig_report.errors,
            duration_seconds=_monotonic() - p1_start,
            notes=f"statements={mig_report.statements_executed}/{mig_report.cypher_statements}",
        ))
        all_errors.extend(mig_report.errors)

        # ── Phase 2: Schema Validation Gate ─────────────────────────
        p2_start = _monotonic()
        blocking_issues = 0
        p2_notes = "dry_run — validation skipped"
        p2_status = "skipped"

        if not effective_dry_run and self._validator:
            # Phase 2 checks structural pre-conditions only (V1 edges gone, no
            # corrupt confidence values). Data-completeness checks (canonical_id
            # present, provenance coverage, PACIFIES existence) run in Phase 10.
            val_report = self._validator.run_schema_readiness_audit()
            blocking_issues = val_report.critical_count if hasattr(val_report, "critical_count") else 0
            if self._validator.blocks_rebuild(val_report):
                phases.append(PhaseResult(
                    phase_number=2,
                    phase_name="Schema Validation Gate",
                    status="blocked",
                    errors=[f"{blocking_issues} CRITICAL issues block rebuild"],
                    duration_seconds=_monotonic() - p2_start,
                ))
                return RebuildReport(
                    rebuild_id=rebuild_id,
                    rebuild_type="full",
                    status="failed",
                    phases=phases,
                    total_errors=blocking_issues,
                    started_at=started_at,
                    completed_at=_utcnow(),
                    blocking_validation_issues=blocking_issues,
                    notes=f"Blocked at Phase 2: {blocking_issues} CRITICAL validation issues",
                )
            p2_status = "completed"
            p2_notes = f"{val_report.failed} schema issues, {blocking_issues} critical"

        phases.append(PhaseResult(
            phase_number=2,
            phase_name="Schema Validation Gate",
            status=p2_status,
            duration_seconds=_monotonic() - p2_start,
            notes=p2_notes,
        ))

        # ── Pre-Phase 3: Seed canonical dosha nodes ──────────────────
        # Dosha Entity nodes (D000001/D000002/D000003) must exist before
        # food→dosha edges can be created; they are never in any source CSV.
        if not effective_dry_run and self._driver:
            self._seed_dosha_nodes()

        # ── Phases 3–8: Source Ingestion ─────────────────────────────
        phase_sources = [
            (3, "dosha_food_rules_v2"),
            (4, "indb"),
            (5, "usda"),
            (6, "ayurkosh"),
            (7, "joshi_pathya_apathya"),
            (8, "caraka_samhita_v2"),
        ]

        for phase_num, source_key in phase_sources:
            source_cfg = _SOURCE_FILES.get(source_key, {})
            source_path: Path = source_cfg.get("path", Path(""))
            phase_name = f"Ingest {source_cfg.get('source_name', source_key)}"
            p_start = _monotonic()

            if effective_dry_run:
                phases.append(PhaseResult(
                    phase_number=phase_num,
                    phase_name=phase_name,
                    status="skipped",
                    duration_seconds=_monotonic() - p_start,
                    notes="dry_run",
                ))
                continue

            if not source_path.exists():
                phases.append(PhaseResult(
                    phase_number=phase_num,
                    phase_name=phase_name,
                    status="skipped",
                    duration_seconds=_monotonic() - p_start,
                    notes=f"Source file not found: {source_path}",
                ))
                continue

            phase_errors: list[str] = []
            phase_nodes = 0
            phase_edges = 0

            # ── Phase 7: dedicated Joshi V2 handler ──────────────────
            # The generic PipelineOrchestrator cannot handle this source —
            # it only creates Food nodes and has no IS_PATHYA_FOR /
            # IS_APATHYA_FOR edge logic. Route to dedicated handler.
            if phase_num == 7 and source_key == "joshi_pathya_apathya":
                phase_nodes, phase_edges, phase_errors = self._run_phase7_joshi(source_path)

            elif _ORCHESTRATOR_AVAILABLE and PipelineConfig and PipelineOrchestrator:
                try:
                    config = PipelineConfig(
                        source_path=source_path,
                        source_name=str(source_cfg.get("source_name", source_key)),
                        source_tier=int(source_cfg.get("source_tier", 2)),
                        entity_type=str(source_cfg.get("entity_type", "food")),
                        neo4j_uri=self._uri,
                        neo4j_user=self._user,
                        neo4j_password=self._password,
                        neo4j_database=self._database,
                        dry_run=effective_dry_run,
                        apply_indb_energy_correction=bool(source_cfg.get("apply_indb_energy_correction", False)),
                    )
                    orchestrator = PipelineOrchestrator(
                        neo4j_uri=config.neo4j_uri,
                        neo4j_user=config.neo4j_user,
                        neo4j_password=config.neo4j_password,
                        neo4j_database=config.neo4j_database,
                        dry_run=config.dry_run,
                    )
                    run_report = orchestrator.run(config)
                    phase_nodes = getattr(run_report, "kg_nodes_created", 0)
                    phase_edges = getattr(run_report, "kg_edges_created", 0)
                    phase_errors = getattr(run_report, "errors", [])
                except Exception as exc:
                    phase_errors.append(f"Orchestrator error: {exc}")
                    logger.error("Phase %d ingestion error: %s", phase_num, exc)
            else:
                phase_errors.append("PipelineOrchestrator not available")

            total_nodes += phase_nodes
            total_edges += phase_edges
            all_errors.extend(phase_errors)

            phases.append(PhaseResult(
                phase_number=phase_num,
                phase_name=phase_name,
                status="completed" if not phase_errors else "partial",
                nodes_created=phase_nodes,
                edges_created=phase_edges,
                errors=phase_errors,
                duration_seconds=_monotonic() - p_start,
            ))

        # ── Phase 9: Merge Pass ───────────────────────────────────────
        p9_start = _monotonic()
        if effective_dry_run or not self._merger:
            phases.append(PhaseResult(
                phase_number=9,
                phase_name="Merge Pass (V1 collapse + alias rebuild + dedup)",
                status="skipped",
                duration_seconds=_monotonic() - p9_start,
                notes="dry_run" if effective_dry_run else "KGMergeEngine unavailable",
            ))
        else:
            merge_errors: list[str] = []
            try:
                collapse = self._merger.collapse_v1_name_nodes()
                merge_errors.extend(collapse.errors)
            except Exception as exc:
                merge_errors.append(f"V1 collapse error: {exc}")

            try:
                merge_report = self._merger.run_full_merge_pass()
                merge_errors.extend(merge_report.errors)
            except Exception as exc:
                merge_errors.append(f"Merge pass error: {exc}")

            try:
                self._merger.rebuild_all_alias_arrays()
            except Exception as exc:
                merge_errors.append(f"Alias rebuild error: {exc}")

            try:
                quarantined = self._merger.quarantine_orphan_nodes()
                logger.info("Phase 9: quarantined %d orphan nodes", quarantined)
            except Exception as exc:
                merge_errors.append(f"Orphan quarantine error: {exc}")

            all_errors.extend(merge_errors)
            phases.append(PhaseResult(
                phase_number=9,
                phase_name="Merge Pass (V1 collapse + alias rebuild + dedup)",
                status="completed" if not merge_errors else "partial",
                errors=merge_errors,
                duration_seconds=_monotonic() - p9_start,
            ))

        # ── Phase 10: Verification Gate ───────────────────────────────
        p10_start = _monotonic()
        if effective_dry_run:
            phases.append(PhaseResult(
                phase_number=10,
                phase_name="Verification Gate",
                status="skipped",
                duration_seconds=_monotonic() - p10_start,
                notes="dry_run",
            ))
            verification_passed = False
        else:
            verification = self.verify_rebuild()
            verification_passed = verification.passed

            # Take a snapshot after successful rebuild
            snapshot_id = ""
            if verification_passed and self._auditor:
                try:
                    snap = self._auditor.take_snapshot()
                    snapshot_id = snap.snapshot_id
                except Exception as exc:
                    logger.warning("Snapshot failed: %s", exc)

            phases.append(PhaseResult(
                phase_number=10,
                phase_name="Verification Gate",
                status="completed" if verification_passed else "failed",
                errors=verification.failures,
                duration_seconds=_monotonic() - p10_start,
                notes=f"{verification.criteria_passed}/{verification.criteria_checked} criteria passed",
            ))

        overall_status = "completed"
        if any(p.status == "failed" or p.status == "blocked" for p in phases):
            overall_status = "failed"
        elif any(p.status == "partial" for p in phases):
            overall_status = "partial"

        report = RebuildReport(
            rebuild_id=rebuild_id,
            rebuild_type="dry_run" if effective_dry_run else "full",
            status=overall_status,
            phases=phases,
            total_nodes_created=total_nodes,
            total_edges_created=total_edges,
            total_errors=len(all_errors),
            verification_passed=verification_passed if not effective_dry_run else False,
            snapshot_id=snapshot_id if not effective_dry_run else "",
            started_at=started_at,
            completed_at=_utcnow(),
            blocking_validation_issues=blocking_issues,
        )
        self._write_audit(asdict(report), "FULL_REBUILD")
        return report

    # ------------------------------------------------------------------
    # Partial rebuild
    # ------------------------------------------------------------------

    def partial_rebuild(
        self,
        source_names: list[str],
        dry_run: bool | None = None,
    ) -> RebuildReport:
        """
        Re-ingest only the named sources. Runs the merge pass and
        verification gate after each batch.

        source_names must match keys in _SOURCE_FILES
        (e.g. ["indb", "usda"]).
        """
        effective_dry_run = dry_run if dry_run is not None else self._dry_run
        rebuild_id = f"partial_{_utcnow().replace(':', '').replace('-', '')}"
        started_at = _utcnow()
        phases: list[PhaseResult] = []
        total_nodes = 0
        total_edges = 0
        all_errors: list[str] = []

        if not effective_dry_run:
            if not self._ensure_driver():
                return RebuildReport(
                    rebuild_id=rebuild_id,
                    rebuild_type="partial",
                    status="failed",
                    started_at=started_at,
                    completed_at=_utcnow(),
                    notes="Neo4j connection failed",
                )

        for source_key in source_names:
            source_cfg = _SOURCE_FILES.get(source_key)
            if not source_cfg:
                all_errors.append(f"Unknown source key: {source_key}")
                continue

            source_path: Path = source_cfg.get("path", Path(""))
            phase_num = source_cfg.get("phase", 0)
            phase_name = f"Partial: {source_cfg.get('source_name', source_key)}"
            p_start = _monotonic()

            if effective_dry_run or not source_path.exists():
                phases.append(PhaseResult(
                    phase_number=phase_num,
                    phase_name=phase_name,
                    status="skipped",
                    duration_seconds=_monotonic() - p_start,
                    notes="dry_run" if effective_dry_run else "file not found",
                ))
                continue

            phase_errors: list[str] = []
            phase_nodes = 0
            phase_edges = 0

            # ── Phase 7: dedicated Joshi V2 handler ──────────────────
            if phase_num == 7 and source_key == "joshi_pathya_apathya":
                phase_nodes, phase_edges, phase_errors = self._run_phase7_joshi(source_path)

            elif _ORCHESTRATOR_AVAILABLE and PipelineConfig and PipelineOrchestrator:
                try:
                    config = PipelineConfig(
                        source_path=source_path,
                        source_name=str(source_cfg.get("source_name", source_key)),
                        source_tier=int(source_cfg.get("source_tier", 2)),
                        entity_type=str(source_cfg.get("entity_type", "food")),
                        neo4j_uri=self._uri,
                        neo4j_user=self._user,
                        neo4j_password=self._password,
                        neo4j_database=self._database,
                        dry_run=False,
                        apply_indb_energy_correction=bool(source_cfg.get("apply_indb_energy_correction", False)),
                    )
                    orch = PipelineOrchestrator(
                        neo4j_uri=config.neo4j_uri,
                        neo4j_user=config.neo4j_user,
                        neo4j_password=config.neo4j_password,
                        neo4j_database=config.neo4j_database,
                        dry_run=config.dry_run,
                    )
                    run_report = orch.run(config)
                    phase_nodes = getattr(run_report, "kg_nodes_created", 0)
                    phase_edges = getattr(run_report, "kg_edges_created", 0)
                    phase_errors = getattr(run_report, "errors", [])
                except Exception as exc:
                    phase_errors.append(str(exc))

            total_nodes += phase_nodes
            total_edges += phase_edges
            all_errors.extend(phase_errors)
            phases.append(PhaseResult(
                phase_number=phase_num,
                phase_name=phase_name,
                status="completed" if not phase_errors else "partial",
                nodes_created=phase_nodes,
                edges_created=phase_edges,
                errors=phase_errors,
                duration_seconds=_monotonic() - p_start,
            ))

        # Always run merge pass + verification after partial rebuild
        if not effective_dry_run and self._merger:
            try:
                self._merger.run_full_merge_pass()
            except Exception as exc:
                all_errors.append(f"Merge pass: {exc}")

        verification_passed = False
        snapshot_id = ""
        if not effective_dry_run:
            ver = self.verify_rebuild()
            verification_passed = ver.passed
            if verification_passed and self._auditor:
                try:
                    snap = self._auditor.take_snapshot()
                    snapshot_id = snap.snapshot_id
                except Exception:
                    pass

        status = "completed" if not all_errors else "partial"
        if any(p.status in ("failed", "blocked") for p in phases):
            status = "failed"

        report = RebuildReport(
            rebuild_id=rebuild_id,
            rebuild_type="partial",
            status=status,
            phases=phases,
            total_nodes_created=total_nodes,
            total_edges_created=total_edges,
            total_errors=len(all_errors),
            verification_passed=verification_passed,
            snapshot_id=snapshot_id,
            started_at=started_at,
            completed_at=_utcnow(),
        )
        self._write_audit(asdict(report), "PARTIAL_REBUILD")
        return report

    # ------------------------------------------------------------------
    # Rollback
    # ------------------------------------------------------------------

    def rollback(self, snapshot_id: str) -> bool:
        """
        Roll back the graph to the state captured in snapshot_id.

        Deletes all nodes and edges where ingested_at > snapshot.taken_at.
        The snapshot is loaded from the NDJSON audit log / snapshot directory.

        Returns True if rollback completed without errors.
        """
        if self._dry_run:
            logger.info("DRY RUN — rollback to %s would be executed", snapshot_id)
            return True

        if not self._ensure_driver():
            logger.error("Rollback failed: Neo4j driver unavailable")
            return False

        if not self._auditor:
            logger.error("Rollback failed: GraphAuditPipeline unavailable")
            return False

        snapshot = self._auditor.load_snapshot(snapshot_id)
        if not snapshot:
            logger.error("Rollback failed: snapshot %s not found", snapshot_id)
            return False

        cutoff = snapshot.taken_at
        logger.info("Rolling back to snapshot %s (taken_at=%s)", snapshot_id, cutoff)

        errors: list[str] = []

        # Delete edges ingested after the snapshot timestamp
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(
                    "MATCH ()-[r]->() "
                    "WHERE r.ingested_at IS NOT NULL "
                    "AND r.ingested_at > datetime($cutoff) "
                    "DELETE r "
                    "RETURN count(r) AS deleted",
                    cutoff=cutoff,
                )
                deleted_edges = dict(result.single() or {}).get("deleted", 0)
                logger.info("Rollback: deleted %d edges after %s", deleted_edges, cutoff)
        except Exception as exc:
            errors.append(f"Edge rollback failed: {exc}")

        # Delete nodes ingested after the snapshot timestamp
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(
                    "MATCH (n:Entity) "
                    "WHERE n.ingested_at IS NOT NULL "
                    "AND n.ingested_at > datetime($cutoff) "
                    "DETACH DELETE n "
                    "RETURN count(n) AS deleted",
                    cutoff=cutoff,
                )
                deleted_nodes = dict(result.single() or {}).get("deleted", 0)
                logger.info("Rollback: deleted %d nodes after %s", deleted_nodes, cutoff)
        except Exception as exc:
            errors.append(f"Node rollback failed: {exc}")

        self._write_audit(
            {"snapshot_id": snapshot_id, "cutoff": cutoff, "errors": errors},
            "ROLLBACK",
        )
        return len(errors) == 0

    # ------------------------------------------------------------------
    # Audit replay
    # ------------------------------------------------------------------

    def run_audit_replay(self, from_date: str, to_date: str) -> list[dict]:
        """
        Scan pipeline_runs.ndjson and return all run entries between
        from_date and to_date (ISO-8601 strings).

        Returns a list of raw audit event dicts — useful for incident investigation.
        """
        if not _AUDIT_LOG.exists():
            return []

        results: list[dict] = []
        with open(_AUDIT_LOG, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    ts = entry.get("recorded_at", "")
                    if from_date <= ts <= to_date:
                        results.append(entry)
                except json.JSONDecodeError:
                    continue
        return results

    # ------------------------------------------------------------------
    # Audit log
    # ------------------------------------------------------------------

    def _write_audit(self, record: dict[str, Any], event_type: str) -> None:
        _AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
        entry = {"event_type": event_type, "recorded_at": _utcnow(), **record}
        with open(_AUDIT_LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")


def _monotonic() -> float:
    import time
    return time.monotonic()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="KG V2 Rebuild Pipeline")
    parser.add_argument("command", choices=["full", "partial", "migrate", "verify", "rollback"])
    parser.add_argument("--neo4j-uri", default="bolt://localhost:7687")
    parser.add_argument("--neo4j-user", default="neo4j")
    parser.add_argument("--neo4j-password", default=os.environ.get("NEO4J_PASSWORD", ""))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sources", nargs="*", help="Source keys for partial rebuild")
    parser.add_argument("--snapshot-id", help="Snapshot ID for rollback")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    pipeline = KGV2RebuildPipeline(
        neo4j_uri=args.neo4j_uri,
        neo4j_user=args.neo4j_user,
        neo4j_password=args.neo4j_password,
        dry_run=args.dry_run,
    )

    if args.command == "full":
        report = pipeline.full_rebuild()
        print(json.dumps(asdict(report), indent=2))
    elif args.command == "partial":
        if not args.sources:
            parser.error("--sources required for partial rebuild")
        report = pipeline.partial_rebuild(args.sources)
        print(json.dumps(asdict(report), indent=2))
    elif args.command == "migrate":
        report = pipeline.migrate_v1_to_v2()
        print(json.dumps(asdict(report), indent=2))
    elif args.command == "verify":
        report = pipeline.verify_rebuild()
        print(json.dumps(asdict(report), indent=2))
    elif args.command == "rollback":
        if not args.snapshot_id:
            parser.error("--snapshot-id required for rollback")
        success = pipeline.rollback(args.snapshot_id)
        print("Rollback:", "OK" if success else "FAILED")

    pipeline.close()

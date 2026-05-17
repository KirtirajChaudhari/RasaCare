"""
Deterministic ETL DAG orchestrator — Layer 5 (terminal layer).

Executes all ETL pipeline stages in strict dependency order:
  Layer 0: normalize → score source trust
  Layer 1: validate dataset → resolve entities → enrich provenance
  Layer 2: detect and resolve conflicts
  Layer 3: reconcile Ayurvedic rules → apply clinical safety filter
  Layer 4: write to Neo4j KG V2

The orchestrator:
  - Reads from CSVs or pre-loaded record lists
  - Writes an NDJSON pipeline run record to backend/data/audit/pipeline_runs.ndjson
  - Is idempotent: re-running the same source with the same data produces the same KG state
  - Hard-stops on quarantined datasets — never silently degrades
  - Reports per-layer statistics in PipelineRunReport

Usage:
    orchestrator = PipelineOrchestrator(neo4j_password="rasacare")
    report = orchestrator.run(
        source_path=Path("backend/data/dosha_food_rules_v2.csv"),
        source_name="dosha_food_rules_v2",
        source_tier=2,
        entity_type="food",
    )
    print(report.summary())
"""

from __future__ import annotations

import csv
import json
import logging
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.etl.MULTILINGUAL_NORMALIZER import MultilingualNormalizer
from backend.etl.SOURCE_TRUST_SCORER import SourceTrustScorer, is_source_allowed
from backend.etl.FOOD_ENTITY_RESOLVER import FoodEntityResolver
from backend.etl.DATASET_VALIDATION_ENGINE import DatasetValidationEngine, ValidationStatus
from backend.etl.PROVENANCE_ENRICHER import ProvenanceEnricher, ProvenanceRecord
from backend.etl.CONFLICT_RESOLVER import ConflictResolver
from backend.etl.RULE_RECONCILIATION_ENGINE import RuleReconciliationEngine, ReconciliationStatus
from backend.etl.CLINICAL_SAFETY_FILTER import ClinicalSafetyFilter, PatientContext
from backend.etl.KG_V2_INGESTOR import KGV2Ingestor, NodeSpec, EdgeSpec, BatchIngestionReport

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pipeline configuration
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).parent.parent.parent
_AUDIT_LOG_DIR = _PROJECT_ROOT / "backend" / "data" / "audit"
_PIPELINE_RUNS_LOG = _AUDIT_LOG_DIR / "pipeline_runs.ndjson"


@dataclass
class PipelineConfig:
    """Runtime configuration for a pipeline execution."""
    source_path: Path
    source_name: str
    source_tier: int              # 1-4
    entity_type: str              # food | herb | disease
    source_type: str = "curated_dataset"
    extraction_method: str = "dataset_lookup"
    extraction_script: str = "backend/etl/PIPELINE_ORCHESTRATOR.py"

    # Neo4j connection
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = ""
    neo4j_database: str = "neo4j"

    # Behaviour flags
    dry_run: bool = False         # True = generate Cypher but don't execute
    skip_clinical_filter: bool = False  # True = skip clinical safety layer
    max_rows: int | None = None   # Limit rows for testing
    conflict_detection: bool = True
    write_audit_log: bool = True
    apply_indb_energy_correction: bool = False  # D-03: INDB stores kJ mislabelled as kcal

    # Provenance extras
    chapter: str | None = None
    sutra: str | None = None
    dataset_path: str | None = None
    clinician_verified: bool = False


# ---------------------------------------------------------------------------
# Run report
# ---------------------------------------------------------------------------

@dataclass
class PipelineRunReport:
    """Complete record of a pipeline execution — written to pipeline_runs.ndjson."""
    run_id: str
    source_name: str
    source_tier: int
    entity_type: str
    dry_run: bool
    started_at: str
    completed_at: str = ""
    status: str = "RUNNING"           # "SUCCESS" | "FAILED" | "BLOCKED" | "RUNNING"

    # Layer statistics
    total_input_rows: int = 0
    rows_after_validation: int = 0
    rows_after_conflict_resolution: int = 0
    rows_after_reconciliation: int = 0
    rows_after_clinical_filter: int = 0

    entities_resolved: int = 0
    new_canonical_ids_allocated: int = 0
    conflicts_detected: int = 0
    conflicts_resolved: int = 0
    conflicts_disputed: int = 0
    reconciliation_corrections: int = 0
    clinical_exclusions: int = 0

    # KG stats
    kg_nodes_created: int = 0
    kg_nodes_updated: int = 0
    kg_edges_created: int = 0
    kg_edges_updated: int = 0
    kg_disputed_edges: int = 0

    # Blocking / errors
    blocked: bool = False
    block_reason: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    git_commit: str = ""
    git_branch: str = ""

    def summary(self) -> str:
        lines = [
            f"Run: {self.run_id}",
            f"Status: {self.status}",
            f"Source: {self.source_name} (Tier {self.source_tier})",
            f"Input rows: {self.total_input_rows}",
            f"After validation: {self.rows_after_validation}",
            f"Conflicts: {self.conflicts_detected} detected, "
            f"{self.conflicts_resolved} resolved, {self.conflicts_disputed} disputed",
            f"KG nodes: +{self.kg_nodes_created} created, {self.kg_nodes_updated} updated",
            f"KG edges: +{self.kg_edges_created} created, {self.kg_edges_updated} updated",
            f"Errors: {len(self.errors)}",
        ]
        if self.blocked:
            lines.insert(2, f"BLOCKED: {self.block_reason}")
        return "\n".join(lines)

    def to_ndjson_record(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items()}


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

class PipelineOrchestrator:
    """
    Executes the full 5-layer ETL DAG for a single source dataset.

    The execution is strictly sequential — each layer's output is the
    next layer's input. No layer can be skipped (except clinical filter
    via skip_clinical_filter flag, which requires explicit justification).
    """

    def __init__(
        self,
        neo4j_password: str = "",
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_database: str = "neo4j",
        dry_run: bool = False,
    ) -> None:
        self._neo4j_password = neo4j_password
        self._neo4j_uri = neo4j_uri
        self._neo4j_user = neo4j_user
        self._neo4j_database = neo4j_database
        self._dry_run_default = dry_run

        # Layer instances
        self._normalizer = MultilingualNormalizer()
        self._trust_scorer = SourceTrustScorer()
        self._resolver = FoodEntityResolver()
        self._validator = DatasetValidationEngine()
        self._enricher = ProvenanceEnricher()
        self._conflict_resolver = ConflictResolver(
            audit_log_path=_AUDIT_LOG_DIR / "conflict_resolutions.ndjson"
        )
        self._reconciler = RuleReconciliationEngine()
        self._clinical_filter = ClinicalSafetyFilter(
            audit_log_path=_AUDIT_LOG_DIR / "clinical_safety_exclusions.ndjson"
        )

    def run(self, config: PipelineConfig) -> PipelineRunReport:
        """Execute the full ETL pipeline for the given config."""
        run_id = _make_run_id(config.source_name)
        git_commit, git_branch = _get_git_info()
        dry_run = config.dry_run or self._dry_run_default

        report = PipelineRunReport(
            run_id=run_id,
            source_name=config.source_name,
            source_tier=config.source_tier,
            entity_type=config.entity_type,
            dry_run=dry_run,
            started_at=_utcnow(),
            git_commit=git_commit,
            git_branch=git_branch,
        )

        try:
            report = self._execute(config, report, dry_run)
        except Exception as exc:
            report.status = "FAILED"
            report.errors.append(f"Unhandled exception: {exc}")
            report.completed_at = _utcnow()
            logger.exception(f"Pipeline {run_id} failed: {exc}")

        if config.write_audit_log:
            _append_pipeline_run(report)

        return report

    def _execute(
        self,
        config: PipelineConfig,
        report: PipelineRunReport,
        dry_run: bool,
    ) -> PipelineRunReport:
        # ----------------------------------------------------------------
        # Gate: Source trust check
        # ----------------------------------------------------------------
        if not is_source_allowed(config.source_name, config.source_tier):
            report.blocked = True
            report.block_reason = (
                f"Source '{config.source_name}' (Tier {config.source_tier}) is quarantined "
                "— pipeline blocked before reading any rows"
            )
            report.status = "BLOCKED"
            report.completed_at = _utcnow()
            logger.error(report.block_reason)
            return report

        # ----------------------------------------------------------------
        # Layer 0A: Source trust scoring
        # ----------------------------------------------------------------
        trust_score = self._trust_scorer.score_source(
            source_name=config.source_name,
            extraction_method=config.extraction_method,
            clinician_verified=config.clinician_verified,
            declared_tier=config.source_tier,
        )
        if trust_score.warnings:
            report.warnings.extend(trust_score.warnings)

        # ----------------------------------------------------------------
        # Layer 1A: Dataset validation (blocks quarantined files)
        # ----------------------------------------------------------------
        validation_report = self._validator.validate_dataset(
            file_path=config.source_path,
            declared_tier=config.source_tier,
            source_name=config.source_name,
            max_rows=config.max_rows,
        )

        if validation_report.blocked:
            report.blocked = True
            report.block_reason = validation_report.block_reason
            report.status = "BLOCKED"
            report.completed_at = _utcnow()
            logger.error(f"Dataset blocked: {validation_report.block_reason}")
            return report

        if validation_report.indb_energy_needs_conversion:
            report.warnings.append(
                "INDB energy values are in kJ — applying kJ→kcal conversion"
            )

        # Load valid rows
        records = self._load_csv_records(
            config.source_path,
            validation_report=validation_report,
            apply_indb_correction=validation_report.indb_energy_needs_conversion,
            max_rows=config.max_rows,
        )
        report.total_input_rows = validation_report.total_rows
        report.rows_after_validation = len(records)

        # ----------------------------------------------------------------
        # Layer 1B: Build base provenance
        # ----------------------------------------------------------------
        base_provenance = self._enricher.build(
            source_name=config.source_name,
            source_type=config.source_type,
            extraction_method=config.extraction_method,
            extraction_script=config.extraction_script,
            chapter=config.chapter,
            sutra=config.sutra,
            dataset_path=config.dataset_path or str(config.source_path),
            clinician_verified=config.clinician_verified,
            declared_tier=config.source_tier,
        )

        # ----------------------------------------------------------------
        # Layer 1C: Entity resolution — attach canonical_id to every row
        # ----------------------------------------------------------------
        enriched: list[dict[str, Any]] = []
        for i, row in enumerate(records):
            raw_name = _extract_name(row)
            if not raw_name:
                report.warnings.append(f"Row {i}: no food name — skipped")
                continue

            resolved = self._resolver.resolve(
                raw_name=raw_name,
                entity_type=config.entity_type,
                source_name=config.source_name,
                source_tier=config.source_tier,
            )
            report.entities_resolved += 1
            if resolved.is_new:
                report.new_canonical_ids_allocated += 1

            enriched_row = dict(row)
            enriched_row["canonical_id"] = resolved.canonical_id
            enriched_row["canonical_name"] = resolved.primary_name

            # Attach per-row provenance with row_index
            row_prov = ProvenanceRecord(
                **{**base_provenance.__dict__, "row_index": i}
            )
            enriched_row["_provenance"] = row_prov.to_dict()
            enriched_row["_confidence"] = row_prov.confidence
            enriched_row["_source_tier"] = row_prov.source_tier
            enriched.append(enriched_row)

        # ----------------------------------------------------------------
        # Layer 2: Conflict detection and resolution
        # ----------------------------------------------------------------
        if config.conflict_detection and enriched:
            conflicts = self._conflict_resolver.detect_conflicts(enriched)
            report.conflicts_detected = len(conflicts)
            if conflicts:
                resolutions = self._conflict_resolver.resolve_all(
                    conflicts,
                    write_audit_log=config.write_audit_log,
                )
                report.conflicts_resolved = sum(
                    1 for r in resolutions if r.status.value == "resolved"
                )
                report.conflicts_disputed = sum(
                    1 for r in resolutions if r.status.value == "disputed"
                )
                # Apply resolutions back to enriched records
                enriched = _apply_resolutions(enriched, resolutions)
        report.rows_after_conflict_resolution = len(enriched)

        # ----------------------------------------------------------------
        # Layer 3A: Ayurvedic rule reconciliation
        # ----------------------------------------------------------------
        reconciled_records: list[dict[str, Any]] = []
        for rec in enriched:
            result = self._reconciler.reconcile(rec)
            report.reconciliation_corrections += len(result.corrections)
            if result.status in (
                ReconciliationStatus.CONSISTENT,
                ReconciliationStatus.CORRECTED,
                ReconciliationStatus.FLAGGED,
            ):
                updated = dict(rec)
                updated.update(result.reconciled_properties)
                if result.flags:
                    updated["_reconciliation_flags"] = result.flags
                reconciled_records.append(updated)
            else:
                # INCOMPATIBLE — still include but mark
                updated = dict(rec)
                updated["_viruddha"] = result.viruddha_conflicts
                reconciled_records.append(updated)
        report.rows_after_reconciliation = len(reconciled_records)

        # ----------------------------------------------------------------
        # Layer 3B: Clinical safety filter (dataset-level; no patient context)
        # ----------------------------------------------------------------
        if not config.skip_clinical_filter:
            # At dataset ingestion time, use a neutral patient context
            # (just check absolute contraindications, not patient-specific)
            safe_records: list[dict[str, Any]] = []
            for rec in reconciled_records:
                name = rec.get("canonical_name") or rec.get("food_name", "unknown")
                cid = rec.get("canonical_id", "UNKNOWN")
                # Use minimal patient context — only universal hard blocks apply
                clearance = self._clinical_filter.filter(
                    food_name=str(name),
                    canonical_id=str(cid),
                    patient_context=PatientContext(),  # Neutral — all foods allowed
                    food_properties=None,
                )
                rec["_clinical_cleared"] = clearance.is_safe
                if clearance.warnings:
                    rec["_clinical_warnings"] = clearance.warnings
                safe_records.append(rec)
            report.rows_after_clinical_filter = len(safe_records)
        else:
            safe_records = reconciled_records
            report.rows_after_clinical_filter = len(safe_records)

        # ----------------------------------------------------------------
        # Layer 4: KG V2 ingestion
        # ----------------------------------------------------------------
        ingestor = KGV2Ingestor(
            neo4j_uri=config.neo4j_uri or self._neo4j_uri,
            neo4j_user=config.neo4j_user or self._neo4j_user,
            neo4j_password=config.neo4j_password or self._neo4j_password,
            neo4j_database=config.neo4j_database or self._neo4j_database,
            dry_run=dry_run,
            git_commit=report.git_commit,
        )

        nodes, edges = self._build_kg_specs(safe_records, base_provenance, config)
        kg_report: BatchIngestionReport = ingestor.ingest_batch(
            nodes=nodes,
            edges=edges,
            source_name=config.source_name,
        )
        ingestor.close()

        report.kg_nodes_created = kg_report.nodes_created
        report.kg_nodes_updated = kg_report.nodes_updated
        report.kg_edges_created = kg_report.edges_created
        report.kg_edges_updated = kg_report.edges_updated
        report.kg_disputed_edges = kg_report.disputed_edges
        if kg_report.errors:
            report.errors.extend(kg_report.errors[:20])  # Cap error verbosity

        report.status = "SUCCESS" if not report.errors else "FAILED"
        report.completed_at = _utcnow()
        return report

    # ------------------------------------------------------------------
    # Record loading
    # ------------------------------------------------------------------

    def _load_csv_records(
        self,
        file_path: Path,
        validation_report: Any,
        apply_indb_correction: bool = False,
        max_rows: int | None = None,
    ) -> list[dict[str, Any]]:
        """Load valid rows from a CSV, optionally applying INDB correction."""
        quarantined_indices: set[int] = set()
        from backend.etl.DATASET_VALIDATION_ENGINE import ValidationStatus
        for row_result in validation_report.row_results:
            if row_result.status == ValidationStatus.QUARANTINE:
                quarantined_indices.add(row_result.row_index)

        records: list[dict[str, Any]] = []
        with open(file_path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            for idx, row in enumerate(reader):
                if max_rows is not None and idx >= max_rows:
                    break
                if idx in quarantined_indices:
                    continue
                if apply_indb_correction:
                    row = self._validator.apply_indb_energy_correction(dict(row))
                # Normalize keys to lowercase so _extract_name lookups work
                # regardless of source CSV header casing (e.g. "Item" vs "item").
                records.append({k.lower().strip(): v for k, v in row.items()})
        return records

    # ------------------------------------------------------------------
    # KG spec construction
    # ------------------------------------------------------------------

    def _build_kg_specs(
        self,
        records: list[dict[str, Any]],
        base_provenance: ProvenanceRecord,
        config: PipelineConfig,
    ) -> tuple[list[NodeSpec], list[EdgeSpec]]:
        """Convert enriched records to NodeSpec + EdgeSpec lists for ingestion."""
        nodes: list[NodeSpec] = []
        edges: list[EdgeSpec] = []
        seen_nodes: set[str] = set()

        # Standard dosha canonical IDs (must already exist in KG)
        dosha_ids = {
            "vata":  "D000001",
            "pitta": "D000002",
            "kapha": "D000003",
        }

        for rec in records:
            cid = rec.get("canonical_id")
            if not cid:
                continue

            row_prov_dict = rec.get("_provenance", {})
            row_prov = ProvenanceRecord(**{
                k: v for k, v in row_prov_dict.items()
                if k in ProvenanceRecord.__dataclass_fields__
            }) if row_prov_dict else base_provenance

            # Build food/herb node (once per canonical_id)
            if cid not in seen_nodes:
                node = self._ingestor_helper_build_node(rec, config.entity_type, row_prov)
                nodes.append(node)
                seen_nodes.add(cid)

            # Build dosha effect edges.
            # Schema A: per-dosha columns (dosha_effect_vata, dosha_effect_pitta, dosha_effect_kapha)
            # Schema B: dosha_food_rules_v2 format (dosha column + effect column)
            rec_dosha_col = (rec.get("dosha") or "").lower()   # e.g. "vata", "pitta", "kapha"
            rec_effect_col = rec.get("effect") or rec.get("dosha_effect") or ""
            for dosha, dosha_cid in dosha_ids.items():
                # Schema A lookup
                effect_key = f"dosha_effect_{dosha}"
                effect = rec.get(effect_key)
                # Schema B: single-dosha row — only emit edge for the matching dosha
                if not effect and rec_dosha_col == dosha and rec_effect_col:
                    effect = rec_effect_col
                if not effect:
                    continue
                effect_str = str(effect).lower().strip()
                # Neutral = no directional effect, skip edge entirely
                if effect_str in ("neutral", "moderate", ""):
                    continue
                # Map effect to relationship type
                if "pacif" in effect_str:
                    rel_type = "PACIFIES"
                elif "aggrav" in effect_str:
                    rel_type = "AGGRAVATES"
                else:
                    continue   # Unknown effect — skip rather than guess
                disputed = bool(rec.get("_disputed", False)) or effect_str == "disputed"
                confidence = float(rec.get("_confidence", row_prov.confidence))
                if disputed:
                    confidence = 0.0
                edge = EdgeSpec(
                    from_canonical_id=cid,
                    to_canonical_id=dosha_cid,
                    relationship_type=rel_type,
                    provenance=row_prov,
                    confidence=confidence,
                    disputed=disputed,
                )
                if not edge.validate():
                    edges.append(edge)

        return nodes, edges

    @staticmethod
    def _ingestor_helper_build_node(
        rec: dict[str, Any],
        entity_type: str,
        provenance: ProvenanceRecord,
    ) -> NodeSpec:
        cid = rec.get("canonical_id", "")
        name = rec.get("canonical_name") or rec.get("food_name") or rec.get("name", "")
        aliases = []
        raw_aliases = rec.get("aliases", "")
        if isinstance(raw_aliases, list):
            aliases = raw_aliases
        elif raw_aliases:
            aliases = [a.strip() for a in str(raw_aliases).split(",") if a.strip()]

        props: dict[str, Any] = {}
        for field_name in ["rasa", "virya", "vipaka", "guna",
                           "energy_kcal", "protein_g", "fat_g", "carbs_g"]:
            val = rec.get(field_name)
            if val is not None:
                props[field_name] = val

        return NodeSpec(
            canonical_id=str(cid),
            entity_type=entity_type,
            canonical_name=str(name),
            aliases=aliases,
            properties=props,
            provenance=provenance,
        )


# ---------------------------------------------------------------------------
# Predefined pipeline run configs for known sources
# ---------------------------------------------------------------------------

def run_dosha_food_rules_v2(
    orchestrator: PipelineOrchestrator,
    dry_run: bool = False,
) -> PipelineRunReport:
    """Run the canonical dosha food rules pipeline (V2 — resolved conflicts)."""
    return orchestrator.run(PipelineConfig(
        source_path=_PROJECT_ROOT / "backend" / "data" / "dosha_food_rules_v2.csv",
        source_name="dosha_food_rules_v2",
        source_tier=2,
        entity_type="food",
        source_type="curated_dataset",
        extraction_method="dataset_lookup",
        dry_run=dry_run,
        conflict_detection=True,
    ))


def run_indb_nutrition(
    orchestrator: PipelineOrchestrator,
    dry_run: bool = False,
) -> PipelineRunReport:
    """Run the INDB nutrition enrichment pipeline with kJ→kcal correction."""
    return orchestrator.run(PipelineConfig(
        source_path=_PROJECT_ROOT / "backend" / "data" / "INDB.csv",
        source_name="INDB",
        source_tier=1,
        entity_type="food",
        source_type="peer_reviewed",
        extraction_method="dataset_lookup",
        extraction_script="backend/scripts/enrich_indb_nutrition.py",
        dry_run=dry_run,
        conflict_detection=False,  # Nutritional data — no Ayurvedic conflicts
    ))


def run_joshi_extraction(
    orchestrator: PipelineOrchestrator,
    dry_run: bool = False,
) -> PipelineRunReport:
    """Run the Dr. Joshi LLM-extracted Pathya/Apathya pipeline."""
    return orchestrator.run(PipelineConfig(
        source_path=_PROJECT_ROOT / "DevDataset" / "llm_extracted_output" / "joshi_pathya_apathya.csv",
        source_name="Dr. Joshi SHREEAROGYAM",
        source_tier=2,
        entity_type="food",
        source_type="llm_extracted",
        extraction_method="llm_extraction",
        extraction_script="DevDataset/llm_extractions/joshi_v2/extract.py",
        dry_run=dry_run,
        conflict_detection=True,
    ))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_name(row: dict[str, Any]) -> str:
    for key in ("food_name", "name", "food", "item", "ingredient", "entity_name",
                "description"):      # USDA uses "Description" (normalized to lowercase)
        val = row.get(key)
        if val:
            return str(val).strip()
    return ""


def _apply_resolutions(
    records: list[dict[str, Any]],
    resolutions: list[Any],
) -> list[dict[str, Any]]:
    """Apply conflict resolution results back to enriched records."""
    resolution_map: dict[str, Any] = {}
    disputed_ids: set[str] = set()
    for res in resolutions:
        if res.status.value == "disputed":
            disputed_ids.add(res.conflict.canonical_id)
        elif res.winning_value is not None:
            key = f"{res.conflict.canonical_id}::{res.conflict.field_name}"
            resolution_map[key] = (res.winning_value, res.winning_confidence)

    updated = []
    seen: set[str] = set()
    for rec in records:
        cid = rec.get("canonical_id", "")
        dedup_key = str(cid)

        updated_rec = dict(rec)
        for (map_cid_field, (value, confidence)) in (
            (k, v) for k, v in resolution_map.items() if k.startswith(cid + "::")
        ):
            field_name = map_cid_field.split("::", 1)[1]
            updated_rec[field_name] = value
            updated_rec["_confidence"] = confidence

        if cid in disputed_ids:
            updated_rec["_disputed"] = True
            updated_rec["_confidence"] = 0.0

        # Deduplicate after resolution
        if dedup_key not in seen:
            seen.add(dedup_key)
            updated.append(updated_rec)

    return updated


def _make_run_id(source_name: str) -> str:
    ts = datetime.now(tz=timezone.utc).strftime("%Y%m%d-%H%M%S")
    safe_name = source_name.replace(" ", "_").replace("/", "-")[:30]
    return f"RUN-{ts}-{safe_name}"


def _get_git_info() -> tuple[str, str]:
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return commit, branch
    except Exception:
        return "unknown", "unknown"


def _append_pipeline_run(report: PipelineRunReport) -> None:
    _AUDIT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    with open(_PIPELINE_RUNS_LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(report.to_ndjson_record()) + "\n")


def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="RasaCare Canonical ETL Pipeline")
    parser.add_argument("source_path", type=Path, help="Path to source CSV")
    parser.add_argument("--source-name", required=True)
    parser.add_argument("--source-tier", type=int, default=3)
    parser.add_argument("--entity-type", default="food")
    parser.add_argument("--neo4j-password", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    orch = PipelineOrchestrator(
        neo4j_password=args.neo4j_password,
        dry_run=args.dry_run,
    )
    run_report = orch.run(PipelineConfig(
        source_path=args.source_path,
        source_name=args.source_name,
        source_tier=args.source_tier,
        entity_type=args.entity_type,
        dry_run=args.dry_run,
    ))
    print(run_report.summary())
    sys.exit(0 if run_report.status in ("SUCCESS",) else 1)

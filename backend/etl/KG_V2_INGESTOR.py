"""
Neo4j canonical writer using KG V2 schema — Layer 4 of the ETL pipeline.

Implements the KG V2 ingestion spec from KG_V2_ONTOLOGY.md:
  - Named relationship types replace generic :RELATION {type:...}
  - Every node has canonical_id and canonical_aliases array
  - Every edge carries full provenance properties
  - Idempotent MERGE-based writes (safe to re-run)
  - DISPUTED edges are written with disputed=True and excluded from recommendations

Dependency: Requires Neo4j 5.x driver. Only runs if Neo4j connection is available.
Falls back to dry_run mode (produces Cypher statements without executing) if unavailable.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from backend.etl.PROVENANCE_ENRICHER import ProvenanceRecord

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# V2 Relationship type registry (from KG_V2_ONTOLOGY.md Section 3)
# ---------------------------------------------------------------------------

# Maps (source_entity_type, target_entity_type, effect) → V2 relationship name
_DOSHA_EFFECT_RELATIONSHIP: dict[tuple[str, str], str] = {
    ("food",    "vata",  "pacifies"):   "PACIFIES",
    ("food",    "vata",  "aggravates"): "AGGRAVATES",
    ("food",    "pitta", "pacifies"):   "PACIFIES",
    ("food",    "pitta", "aggravates"): "AGGRAVATES",
    ("food",    "kapha", "pacifies"):   "PACIFIES",
    ("food",    "kapha", "aggravates"): "AGGRAVATES",
    ("herb",    "vata",  "pacifies"):   "PACIFIES",
    ("herb",    "pitta", "pacifies"):   "PACIFIES",
    ("herb",    "kapha", "pacifies"):   "PACIFIES",
}

V2_RELATIONSHIP_TYPES: frozenset[str] = frozenset({
    "PACIFIES",
    "AGGRAVATES",
    "HAS_RASA",
    "HAS_VIRYA",
    "HAS_VIPAKA",
    "HAS_GUNA",
    "CONTAINS_NUTRIENT",
    "BENEFICIAL_FOR",
    "CONTRAINDICATED_FOR",
    "IS_PATHYA_FOR",
    "IS_APATHYA_FOR",
    "ALIAS_OF",
    "DERIVED_FROM",
    "HAS_PRAKRITI_AFFINITY",
    "TREATS",
    "AGGRAVATES_DISEASE",
    "SOURCED_FROM",
    "PART_OF",
    "CONTRADICTS",
    "SAME_AS",
    "VIRUDDHA_WITH",
    "COMPATIBLE_WITH",
})

# V1 → V2 relationship migration map
V1_TO_V2_RELATIONSHIP: dict[str, str] = {
    "PACIFIES_VATA":    "PACIFIES",
    "PACIFIES_PITTA":   "PACIFIES",
    "PACIFIES_KAPHA":   "PACIFIES",
    "AGGRAVATES_VATA":  "AGGRAVATES",
    "AGGRAVATES_PITTA": "AGGRAVATES",
    "AGGRAVATES_KAPHA": "AGGRAVATES",
    "RELATION":         "HAS_RELATION",  # Generic fallback
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class NodeSpec:
    """Specification for a node to be MERGE'd into Neo4j."""
    canonical_id: str
    entity_type: str            # food | herb | disease | dosha | rasa | virya | guna
    canonical_name: str
    aliases: list[str] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)
    labels: list[str] = field(default_factory=list)
    provenance: ProvenanceRecord | None = None

    @property
    def neo4j_labels(self) -> list[str]:
        base = ["Entity", self.entity_type.capitalize()]
        return list(set(base + self.labels))


@dataclass
class EdgeSpec:
    """Specification for a relationship to be MERGE'd into Neo4j."""
    from_canonical_id: str
    to_canonical_id: str
    relationship_type: str      # Must be in V2_RELATIONSHIP_TYPES
    properties: dict[str, Any] = field(default_factory=dict)
    provenance: ProvenanceRecord | None = None
    confidence: float = 0.0
    disputed: bool = False

    def validate(self) -> list[str]:
        issues = []
        if self.relationship_type not in V2_RELATIONSHIP_TYPES:
            issues.append(
                f"Relationship type '{self.relationship_type}' not in V2_RELATIONSHIP_TYPES. "
                f"Use one of: {sorted(V2_RELATIONSHIP_TYPES)}"
            )
        if self.confidence < 0.0 or self.confidence > 1.0:
            issues.append(f"confidence={self.confidence} outside [0.0, 1.0]")
        return issues


@dataclass
class IngestionResult:
    """Result of a single NodeSpec or EdgeSpec ingestion operation."""
    operation: str              # "MERGE_NODE" | "MERGE_EDGE"
    canonical_id: str
    success: bool
    was_created: bool           # True = new node/edge; False = already existed
    cypher: str
    error: str = ""


@dataclass
class BatchIngestionReport:
    """Aggregate result for a batch ingestion run."""
    source_name: str
    total_nodes: int
    total_edges: int
    nodes_created: int
    nodes_updated: int
    edges_created: int
    edges_updated: int
    errors: list[str] = field(default_factory=list)
    disputed_edges: int = 0
    started_at: str = field(default_factory=lambda: _utcnow())
    completed_at: str = ""


# ---------------------------------------------------------------------------
# Cypher generators
# ---------------------------------------------------------------------------

def _node_merge_cypher(node: NodeSpec, git_commit: str = "unknown") -> str:
    """
    Generate idempotent MERGE Cypher for a node.
    Uses canonical_id as the unique identifier (never name matching).
    """
    labels = ":".join(node.neo4j_labels)
    aliases_expr = json_repr(node.aliases)
    created_at = _utcnow()
    extra_props = ""
    if node.properties:
        props_parts = [f"n.{k} = {_cypher_value(v)}" for k, v in node.properties.items()]
        extra_props = "\nSET " + ",\n    ".join(props_parts)

    prov_props = ""
    if node.provenance:
        prov = node.provenance.to_neo4j_props()
        prov_parts = [f"n.{k} = {_cypher_value(v)}" for k, v in prov.items()]
        prov_props = ",\n    ".join(prov_parts)
        prov_props = "\nSET " + prov_props if prov_parts else ""

    return f"""
MERGE (n:{labels} {{canonical_id: {_cypher_value(node.canonical_id)}}})
ON CREATE SET
    n.canonical_name     = {_cypher_value(node.canonical_name)},
    n.entity_type        = {_cypher_value(node.entity_type)},
    n.canonical_aliases  = {aliases_expr},
    n.created_at         = datetime("{created_at}"),
    n.created_by_script  = "backend/etl/KG_V2_INGESTOR.py",
    n.created_at_git_commit = {_cypher_value(git_commit)},
    n.ingested_at        = datetime("{created_at}")
ON MATCH SET
    n.entity_type        = {_cypher_value(node.entity_type)},
    n.canonical_aliases  = {aliases_expr},
    n.updated_at         = datetime("{created_at}"){extra_props}{prov_props}
""".strip()


def _edge_merge_cypher(edge: EdgeSpec, git_commit: str = "unknown") -> str:
    """
    Generate idempotent MERGE Cypher for a relationship.
    Validates the relationship type is in V2_RELATIONSHIP_TYPES.
    """
    if edge.relationship_type not in V2_RELATIONSHIP_TYPES:
        raise ValueError(
            f"Cannot generate Cypher for unknown relationship type: '{edge.relationship_type}'"
        )

    prov_props: dict[str, Any] = {}
    if edge.provenance:
        prov_props = edge.provenance.to_neo4j_props()

    all_props = {
        **prov_props,
        **edge.properties,
        "confidence":         edge.confidence,
        "disputed":           edge.disputed,
        "ingested_at":        _utcnow(),
        "created_by_script":  "backend/etl/KG_V2_INGESTOR.py",
    }
    props_cypher = ", ".join(
        f"r.{k} = {_cypher_value(v)}" for k, v in all_props.items()
    )

    return f"""
MATCH (a:Entity {{canonical_id: {_cypher_value(edge.from_canonical_id)}}})
MATCH (b:Entity {{canonical_id: {_cypher_value(edge.to_canonical_id)}}})
MERGE (a)-[r:{edge.relationship_type}]->(b)
ON CREATE SET {props_cypher}
ON MATCH SET
    r.confidence    = {_cypher_value(edge.confidence)},
    r.disputed      = {_cypher_value(edge.disputed)},
    r.updated_at    = datetime("{_utcnow()}")
""".strip()


# ---------------------------------------------------------------------------
# Ingestor
# ---------------------------------------------------------------------------

class KGV2Ingestor:
    """
    Canonical Neo4j writer for the KG V2 schema.

    Usage (with live Neo4j):
        ingestor = KGV2Ingestor(neo4j_uri="bolt://localhost:7687", ...)
        result = ingestor.ingest_node(node_spec)
        result = ingestor.ingest_edge(edge_spec)

    Usage (dry-run — produces Cypher without executing):
        ingestor = KGV2Ingestor(dry_run=True)
        cypher = ingestor.preview_node(node_spec)
    """

    def __init__(
        self,
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_password: str = "",
        neo4j_database: str = "neo4j",
        dry_run: bool = False,
        git_commit: str = "unknown",
    ) -> None:
        self._uri = neo4j_uri
        self._user = neo4j_user
        self._password = neo4j_password
        self._database = neo4j_database
        self._dry_run = dry_run
        self._git_commit = git_commit
        self._driver = None
        if not dry_run:
            self._driver = self._connect()

    def _connect(self) -> Any:
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(
                self._uri, auth=(self._user, self._password)
            )
            driver.verify_connectivity()
            return driver
        except ImportError:
            logger.warning("neo4j Python driver not installed — running in dry_run mode")
            self._dry_run = True
            return None
        except Exception as exc:
            logger.warning(f"Neo4j connection failed: {exc} — running in dry_run mode")
            self._dry_run = True
            return None

    def close(self) -> None:
        if self._driver:
            self._driver.close()

    # ------------------------------------------------------------------
    # Node ingestion
    # ------------------------------------------------------------------

    def ingest_node(self, node: NodeSpec) -> IngestionResult:
        """MERGE a single node into Neo4j."""
        issues = []
        if not node.canonical_id:
            issues.append("canonical_id is required")
        if not node.canonical_name:
            issues.append("canonical_name is required")
        if issues:
            return IngestionResult(
                operation="MERGE_NODE",
                canonical_id=node.canonical_id,
                success=False,
                was_created=False,
                cypher="",
                error="; ".join(issues),
            )

        cypher = _node_merge_cypher(node, git_commit=self._git_commit)

        if self._dry_run:
            return IngestionResult(
                operation="MERGE_NODE",
                canonical_id=node.canonical_id,
                success=True,
                was_created=True,
                cypher=cypher,
            )

        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(cypher)
                summary = result.consume()
                was_created = summary.counters.nodes_created > 0
            return IngestionResult(
                operation="MERGE_NODE",
                canonical_id=node.canonical_id,
                success=True,
                was_created=was_created,
                cypher=cypher,
            )
        except Exception as exc:
            return IngestionResult(
                operation="MERGE_NODE",
                canonical_id=node.canonical_id,
                success=False,
                was_created=False,
                cypher=cypher,
                error=str(exc),
            )

    # ------------------------------------------------------------------
    # Edge ingestion
    # ------------------------------------------------------------------

    def ingest_edge(self, edge: EdgeSpec) -> IngestionResult:
        """MERGE a single relationship into Neo4j."""
        issues = edge.validate()
        if issues:
            return IngestionResult(
                operation="MERGE_EDGE",
                canonical_id=f"{edge.from_canonical_id}->{edge.to_canonical_id}",
                success=False,
                was_created=False,
                cypher="",
                error="; ".join(issues),
            )

        try:
            cypher = _edge_merge_cypher(edge, git_commit=self._git_commit)
        except ValueError as exc:
            return IngestionResult(
                operation="MERGE_EDGE",
                canonical_id=f"{edge.from_canonical_id}->{edge.to_canonical_id}",
                success=False,
                was_created=False,
                cypher="",
                error=str(exc),
            )

        if self._dry_run:
            return IngestionResult(
                operation="MERGE_EDGE",
                canonical_id=f"{edge.from_canonical_id}->{edge.to_canonical_id}",
                success=True,
                was_created=True,
                cypher=cypher,
            )

        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(cypher)
                summary = result.consume()
                was_created = summary.counters.relationships_created > 0
            return IngestionResult(
                operation="MERGE_EDGE",
                canonical_id=f"{edge.from_canonical_id}->{edge.to_canonical_id}",
                success=True,
                was_created=was_created,
                cypher=cypher,
            )
        except Exception as exc:
            return IngestionResult(
                operation="MERGE_EDGE",
                canonical_id=f"{edge.from_canonical_id}->{edge.to_canonical_id}",
                success=False,
                was_created=False,
                cypher=cypher,
                error=str(exc),
            )

    # ------------------------------------------------------------------
    # Batch ingestion
    # ------------------------------------------------------------------

    def ingest_batch(
        self,
        nodes: list[NodeSpec],
        edges: list[EdgeSpec],
        source_name: str = "unknown",
    ) -> BatchIngestionReport:
        """
        Ingest a batch of nodes then edges.
        Nodes must be written before their edges (enforced by ordering).
        """
        report = BatchIngestionReport(
            source_name=source_name,
            total_nodes=len(nodes),
            total_edges=len(edges),
            nodes_created=0,
            nodes_updated=0,
            edges_created=0,
            edges_updated=0,
        )

        for node in nodes:
            result = self.ingest_node(node)
            if result.success:
                if result.was_created:
                    report.nodes_created += 1
                else:
                    report.nodes_updated += 1
            else:
                report.errors.append(f"NODE {node.canonical_id}: {result.error}")

        for edge in edges:
            result = self.ingest_edge(edge)
            if result.success:
                if result.was_created:
                    report.edges_created += 1
                else:
                    report.edges_updated += 1
                if edge.disputed:
                    report.disputed_edges += 1
            else:
                report.errors.append(
                    f"EDGE {edge.from_canonical_id}->{edge.to_canonical_id}: {result.error}"
                )

        report.completed_at = _utcnow()
        return report

    # ------------------------------------------------------------------
    # Convenience builders from enriched records
    # ------------------------------------------------------------------

    def build_food_node(
        self,
        record: dict[str, Any],
        provenance: ProvenanceRecord,
    ) -> NodeSpec:
        """Build a NodeSpec from an enriched food record."""
        cid = record.get("canonical_id", "")
        name = record.get("canonical_name") or record.get("food_name") or record.get("name", "")
        aliases = record.get("aliases", [])
        if isinstance(aliases, str):
            aliases = [a.strip() for a in aliases.split(",") if a.strip()]

        props = {}
        ayurvedic_fields = ["rasa", "virya", "vipaka", "guna",
                            "dosha_effect_vata", "dosha_effect_pitta", "dosha_effect_kapha"]
        nutritional_fields = ["energy_kcal", "protein_g", "fat_g", "carbs_g",
                               "fiber_g", "water_g"]
        for f in ayurvedic_fields + nutritional_fields:
            val = record.get(f)
            if val is not None:
                props[f] = val

        return NodeSpec(
            canonical_id=cid,
            entity_type="food",
            canonical_name=str(name),
            aliases=aliases,
            properties=props,
            provenance=provenance,
        )

    def build_dosha_effect_edge(
        self,
        food_canonical_id: str,
        dosha_canonical_id: str,
        effect: str,
        provenance: ProvenanceRecord,
        confidence: float = 0.75,
        disputed: bool = False,
    ) -> EdgeSpec:
        """Build an EdgeSpec for a PACIFIES or AGGRAVATES relationship."""
        effect_norm = effect.lower().strip()
        if effect_norm in ("pacifies", "reduces", "decreases", "balances", "-1"):
            rel_type = "PACIFIES"
        elif effect_norm in ("aggravates", "increases", "vitiate", "+1"):
            rel_type = "AGGRAVATES"
        else:
            rel_type = "COMPATIBLE_WITH"

        return EdgeSpec(
            from_canonical_id=food_canonical_id,
            to_canonical_id=dosha_canonical_id,
            relationship_type=rel_type,
            provenance=provenance,
            confidence=confidence,
            disputed=disputed,
        )

    def preview_node(self, node: NodeSpec) -> str:
        """Return the Cypher that would be executed (without running it)."""
        return _node_merge_cypher(node, git_commit=self._git_commit)

    def preview_edge(self, edge: EdgeSpec) -> str:
        """Return the Cypher that would be executed (without running it)."""
        return _edge_merge_cypher(edge, git_commit=self._git_commit)


# ---------------------------------------------------------------------------
# V1 → V2 migration helper
# ---------------------------------------------------------------------------

def generate_v2_migration_cypher(git_commit: str = "unknown") -> str:
    """
    Generate the 8-step V1→V2 migration Cypher from KG_V2_ONTOLOGY.md Section 5.
    Run this once on an existing V1 Neo4j instance.
    """
    now = _utcnow()
    return f"""
// Step 1: Add :Entity base label to all nodes that lack it
MATCH (n) WHERE NOT n:Entity
SET n:Entity;

// Step 2: Rename node type properties to canonical labels
MATCH (n:Entity) WHERE n.type = 'food' SET n:Food;
MATCH (n:Entity) WHERE n.type = 'herb' SET n:Herb;
MATCH (n:Entity) WHERE n.type = 'disease' SET n:Disease;
MATCH (n:Entity) WHERE n.type = 'dosha' SET n:Dosha;

// Step 3: Initialize canonical_aliases arrays from existing name fields
MATCH (n:Entity) WHERE n.canonical_aliases IS NULL
SET n.canonical_aliases = [toLower(coalesce(n.name, n.canonical_name, ''))];

// Step 3b: Assign legacy canonical_id to V1 nodes that lack one.
// Uses elementId-based hash so it's deterministic across re-runs.
MATCH (n:Entity) WHERE n.canonical_id IS NULL
SET n.canonical_id = 'V1_' + replace(elementId(n), ':', '_'),
    n.v1_legacy = true;

// Step 3c: Backfill entity_type property from node labels for all nodes that lack it.
MATCH (n:Food)    WHERE n.entity_type IS NULL SET n.entity_type = 'food';
MATCH (n:Herb)    WHERE n.entity_type IS NULL SET n.entity_type = 'herb';
MATCH (n:Disease) WHERE n.entity_type IS NULL SET n.entity_type = 'disease';
MATCH (n:Dosha)   WHERE n.entity_type IS NULL SET n.entity_type = 'dosha';
MATCH (n:Entity)  WHERE n.entity_type IS NULL SET n.entity_type = 'unknown';

// Step 4: Migrate RELATION {{type: 'PACIFIES'}} → :PACIFIES (case variants)
MATCH (a)-[r:RELATION]->(b) WHERE toLower(r.type) IN ['pacifies', 'reduces', 'reduces dosha']
MERGE (a)-[r2:PACIFIES]->(b)
ON CREATE SET r2 = properties(r), r2.migrated_from_v1 = true,
              r2.migrated_at = datetime("{now}")
DELETE r;

// Step 5: Migrate RELATION {{type: 'AGGRAVATES'}} → :AGGRAVATES (case variants)
MATCH (a)-[r:RELATION]->(b) WHERE toLower(r.type) IN ['aggravates', 'increases', 'increases dosha']
MERGE (a)-[r2:AGGRAVATES]->(b)
ON CREATE SET r2 = properties(r), r2.migrated_from_v1 = true,
              r2.migrated_at = datetime("{now}")
DELETE r;

// Step 6: Set provenance_retroactive flag on all nodes without ingestion script
MATCH (n:Entity) WHERE n.extraction_script IS NULL
SET n.extraction_script = 'backend/scripts/init_kg.py',
    n.provenance_retroactive = true,
    n.ingested_at = coalesce(n.ingested_at, datetime("2026-03-26T00:00:00Z"));

// Step 7: Set source_tier = 2 on all edges without tier (conservative default)
MATCH ()-[r]->() WHERE r.source_tier IS NULL
SET r.source_tier = 2, r.provenance_retroactive = true;

// Step 8: Set disputed = false on all edges that lack the flag
MATCH ()-[r]->() WHERE r.disputed IS NULL
SET r.disputed = false;

// Step 9: Purge remaining unmappable V1 :RELATION edges.
// These are non-dietary relationships (treated_by, has_lakshan, alternate_of, etc.)
// that have no V2 named-type equivalent and are not used by the recommendation engine.
// The V2 ETL layer has ingested all food-dosha relationships from source CSVs.
MATCH ()-[r:RELATION]->() DELETE r;
""".strip()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cypher_value(value: Any) -> str:
    """Render a Python value as a Cypher literal."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_cypher_value(v) for v in value) + "]"
    # String — escape single quotes
    escaped = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def json_repr(value: Any) -> str:
    """Render a Python list as a Cypher list literal."""
    if isinstance(value, list):
        return "[" + ", ".join(f"'{str(v)}'" for v in value) + "]"
    return f"['{value}']"


def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")

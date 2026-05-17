"""
Canonical merge, dedup, alias collapse — Stage 4.

Handles all graph-level identity reconciliation:
  1. Detect duplicate Entity nodes (overlapping canonical_aliases)
  2. Merge duplicates — keep earliest-allocated canonical_id, rewire all edges
  3. Collapse V1 name-only nodes (MERGE on {name:...}) → canonical_id nodes
  4. Deduplicate semantic edges — keep highest-confidence per (from, rel_type, to)
  5. Rebuild canonical_aliases arrays from CANONICAL_ALIAS_REGISTRY.db
  6. Quarantine dangling orphan nodes (_quarantined=True)

Key invariant: merge arbitration ALWAYS keeps the node with the lowest
canonical_id sequence number (earliest allocated = most authoritative).
e.g.  F000001 wins over F000042 — the ID that was registered first is kept.

V1 name nodes are detected by:
  MATCH (n) WHERE n.name IS NOT NULL AND n.canonical_id IS NULL
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    from backend.etl.FOOD_ENTITY_RESOLVER import FoodEntityResolver, AliasRegistry
    from backend.etl.KG_V2_INGESTOR import KGV2Ingestor
except ImportError:
    FoodEntityResolver = None   # type: ignore[assignment,misc]
    AliasRegistry = None        # type: ignore[assignment,misc]
    KGV2Ingestor = None         # type: ignore[assignment,misc]

_REGISTRY_DB = Path(__file__).parent.parent.parent / "etl" / "CANONICAL_ALIAS_REGISTRY.db"
_AUDIT_LOG = Path(__file__).parent.parent.parent / "data" / "audit" / "merge_operations.ndjson"

# Regex: canonical_id prefix + 6-digit sequence number
_CANONICAL_ID_RE = re.compile(r"^([A-Z]+)(\d{6})$")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class DuplicateGroup:
    representative_canonical_id: str    # lowest sequence number — keep this one
    duplicate_canonical_ids: list[str]  # absorb these
    shared_aliases: list[str]
    entity_type: str


@dataclass
class MergeResult:
    kept_id: str
    absorbed_ids: list[str]
    edges_rewired: int
    aliases_merged: int
    success: bool
    errors: list[str] = field(default_factory=list)


@dataclass
class MergeReport:
    total_groups_found: int
    total_nodes_merged: int
    total_edges_rewired: int
    total_aliases_merged: int
    errors: list[str] = field(default_factory=list)
    completed_at: str = field(default_factory=lambda: _utcnow())


@dataclass
class CollapseReport:
    v1_nodes_found: int
    v1_nodes_resolved: int
    v1_nodes_unresolvable: int
    edges_rewired: int
    nodes_deleted: int
    errors: list[str] = field(default_factory=list)
    completed_at: str = field(default_factory=lambda: _utcnow())


@dataclass
class DeduplicationReport:
    triplets_inspected: int
    duplicates_found: int
    edges_superseded: int
    errors: list[str] = field(default_factory=list)
    completed_at: str = field(default_factory=lambda: _utcnow())


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class KGMergeEngine:
    """
    Canonical graph merge, deduplication, and alias collapse.

    Resolves all forms of identity fragmentation in the Neo4j graph:
      - Two :Entity nodes that share a canonical_alias should be one
      - V1-era nodes with only a {name:...} property have no canonical_id
      - Multiple edges between the same (from, rel_type, to) triplet
        should collapse to the one with the highest confidence

    All merge operations are idempotent and append to the NDJSON audit log.
    """

    def __init__(
        self,
        neo4j_driver: Any = None,
        neo4j_database: str = "neo4j",
        registry_db_path: Path = _REGISTRY_DB,
        audit_log_path: Path = _AUDIT_LOG,
    ) -> None:
        self._driver = neo4j_driver
        self._database = neo4j_database
        self._registry_db = registry_db_path
        self._audit_log = audit_log_path
        self._resolver = FoodEntityResolver() if FoodEntityResolver else None
        self._alias_registry = AliasRegistry(registry_db_path) if AliasRegistry else None

    # ------------------------------------------------------------------
    # 1. Find duplicate nodes
    # ------------------------------------------------------------------

    def find_duplicate_nodes(self, entity_type: str | None = None) -> list[DuplicateGroup]:
        """
        Detect Entity nodes with overlapping canonical_aliases.
        Returns groups sorted by representative_canonical_id (lowest first).

        If entity_type is given, restricts scan to that type (food|herb|disease|dosha).
        """
        # Pull all entities with their aliases into Python — Neo4j APOC-free approach
        if entity_type:
            cypher = (
                "MATCH (n:Entity) "
                "WHERE n.entity_type = $et "
                "AND n.canonical_id IS NOT NULL "
                "AND n.canonical_aliases IS NOT NULL "
                "RETURN n.canonical_id AS cid, "
                "       n.canonical_aliases AS aliases, "
                "       n.entity_type AS et"
            )
            rows = self._run_read(cypher, et=entity_type)
        else:
            cypher = (
                "MATCH (n:Entity) "
                "WHERE n.canonical_id IS NOT NULL "
                "AND n.canonical_aliases IS NOT NULL "
                "RETURN n.canonical_id AS cid, "
                "       n.canonical_aliases AS aliases, "
                "       n.entity_type AS et"
            )
            rows = self._run_read(cypher)

        # Build alias → [canonical_ids] index
        alias_to_cids: dict[str, list[str]] = {}
        cid_to_et: dict[str, str] = {}
        cid_to_aliases: dict[str, list[str]] = {}

        for row in rows:
            cid = str(row.get("cid", ""))
            aliases = row.get("aliases") or []
            et = str(row.get("et", ""))
            cid_to_et[cid] = et
            cid_to_aliases[cid] = [str(a) for a in aliases]
            for alias in aliases:
                key = str(alias).lower().strip()
                alias_to_cids.setdefault(key, []).append(cid)

        # Find alias keys that map to multiple canonical_ids
        overlap_aliases: dict[str, list[str]] = {
            k: v for k, v in alias_to_cids.items() if len(v) > 1
        }

        # Union-Find: group canonical_ids that share any alias
        parent: dict[str, str] = {cid: cid for cid in cid_to_et}

        def find(x: str) -> str:
            while parent.get(x, x) != x:
                parent[x] = parent.get(parent.get(x, x), x)
                x = parent.get(x, x)
            return x

        def union(a: str, b: str) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                # Keep lowest canonical_id sequence as root
                winner = _pick_lower_canonical_id(ra, rb)
                loser = rb if winner == ra else ra
                parent[loser] = winner

        for cids in overlap_aliases.values():
            for i in range(1, len(cids)):
                union(cids[0], cids[i])

        # Group by root
        groups: dict[str, list[str]] = {}
        for cid in cid_to_et:
            root = find(cid)
            groups.setdefault(root, []).append(cid)

        result: list[DuplicateGroup] = []
        for root, members in groups.items():
            if len(members) <= 1:
                continue
            others = [m for m in members if m != root]
            shared = [
                k for k, v in alias_to_cids.items()
                if any(m in v for m in members) and len(v) > 1
            ]
            result.append(
                DuplicateGroup(
                    representative_canonical_id=root,
                    duplicate_canonical_ids=others,
                    shared_aliases=sorted(set(shared)),
                    entity_type=cid_to_et.get(root, ""),
                )
            )

        return sorted(result, key=lambda g: g.representative_canonical_id)

    # ------------------------------------------------------------------
    # 2. Merge duplicate nodes
    # ------------------------------------------------------------------

    def merge_nodes(
        self,
        canonical_id_keep: str,
        canonical_ids_absorb: list[str],
    ) -> MergeResult:
        """
        Merge duplicate nodes into canonical_id_keep.

        For each absorbed node:
          1. Rewire all outgoing relationships to originate from canonical_id_keep
          2. Rewire all incoming relationships to target canonical_id_keep
          3. Merge canonical_aliases arrays onto canonical_id_keep
          4. Delete the absorbed node

        The absorbed nodes are deleted only after all edges are rewired.
        canonical_id_keep MUST be the lowest sequence number of the group.
        """
        total_rewired = 0
        total_aliases = 0
        errors: list[str] = []

        for absorb_id in canonical_ids_absorb:
            # Step 1: Collect aliases from absorbed node
            alias_rows = self._run_read(
                "MATCH (n:Entity {canonical_id: $cid}) RETURN n.canonical_aliases AS aliases",
                cid=absorb_id,
            )
            absorbed_aliases: list[str] = []
            for row in alias_rows:
                aliases = row.get("aliases") or []
                absorbed_aliases.extend(str(a) for a in aliases)

            # Step 2: Rewire outgoing edges — must loop per rel-type since
            # Cypher requires a literal type in CREATE (no dynamic types without APOC).
            out_type_rows = self._run_read(
                "MATCH (n:Entity {canonical_id: $cid})-[r]->() RETURN DISTINCT type(r) AS t",
                cid=absorb_id,
            )
            for trow in out_type_rows:
                rt = trow.get("t") or ""
                if not rt:
                    continue
                rt_safe = f"`{rt}`"
                q = (
                    f"MATCH (absorbed:Entity {{canonical_id: $absorb_id}})-[r:{rt_safe}]->(target) "
                    f"MATCH (keeper:Entity {{canonical_id: $keep_id}}) "
                    f"WHERE absorbed <> keeper "
                    f"CREATE (keeper)-[r2:{rt_safe}]->(target) "
                    f"SET r2 = properties(r) "
                    f"SET r2._merge_rewired_from = $absorb_id, "
                    f"    r2._merge_rewired_at = datetime($ts) "
                    f"DELETE r "
                    f"RETURN count(r2) AS n"
                )
                try:
                    rows = self._run_read(q, absorb_id=absorb_id, keep_id=canonical_id_keep, ts=_utcnow())
                    total_rewired += int((rows[0].get("n") or 0)) if rows else 0
                except Exception as exc:
                    errors.append(f"Rewire-out({rt}) failed for {absorb_id}: {exc}")

            # Step 3: Rewire incoming edges (same per-type pattern)
            in_type_rows = self._run_read(
                "MATCH ()-[r]->(n:Entity {canonical_id: $cid}) RETURN DISTINCT type(r) AS t",
                cid=absorb_id,
            )
            for trow in in_type_rows:
                rt = trow.get("t") or ""
                if not rt:
                    continue
                rt_safe = f"`{rt}`"
                q = (
                    f"MATCH (source)-[r:{rt_safe}]->(absorbed:Entity {{canonical_id: $absorb_id}}) "
                    f"MATCH (keeper:Entity {{canonical_id: $keep_id}}) "
                    f"WHERE absorbed <> keeper "
                    f"CREATE (source)-[r2:{rt_safe}]->(keeper) "
                    f"SET r2 = properties(r) "
                    f"SET r2._merge_rewired_from = $absorb_id, "
                    f"    r2._merge_rewired_at = datetime($ts) "
                    f"DELETE r "
                    f"RETURN count(r2) AS n"
                )
                try:
                    rows = self._run_read(q, absorb_id=absorb_id, keep_id=canonical_id_keep, ts=_utcnow())
                    total_rewired += int((rows[0].get("n") or 0)) if rows else 0
                except Exception as exc:
                    errors.append(f"Rewire-in({rt}) failed for {absorb_id}: {exc}")

            # Step 4: Merge aliases onto keeper
            if absorbed_aliases:
                try:
                    self._run_write(
                        "MATCH (n:Entity {canonical_id: $keep_id}) "
                        "SET n.canonical_aliases = "
                        "    [x IN (coalesce(n.canonical_aliases, []) + $new_aliases) | x] "
                        "RETURN count(n) AS n",
                        keep_id=canonical_id_keep,
                        new_aliases=absorbed_aliases,
                    )
                    total_aliases += len(absorbed_aliases)
                except Exception as exc:
                    errors.append(f"Alias merge failed for {absorb_id}: {exc}")

            # Step 5: Delete absorbed node (all edges should already be gone)
            try:
                self._run_write(
                    "MATCH (n:Entity {canonical_id: $absorb_id}) DETACH DELETE n",
                    absorb_id=absorb_id,
                )
            except Exception as exc:
                errors.append(f"Delete absorbed node failed for {absorb_id}: {exc}")

        result = MergeResult(
            kept_id=canonical_id_keep,
            absorbed_ids=canonical_ids_absorb,
            edges_rewired=total_rewired,
            aliases_merged=total_aliases,
            success=len(errors) == 0,
            errors=errors,
        )
        self._write_audit(asdict(result), "NODE_MERGE")
        return result

    # ------------------------------------------------------------------
    # 3. Collapse V1 name-only nodes
    # ------------------------------------------------------------------

    def collapse_v1_name_nodes(self) -> CollapseReport:
        """
        Find V1-era nodes with {name: ...} but no canonical_id.
        For each, resolve via FoodEntityResolver and rewire all edges
        to the resolved canonical Entity node.

        V1 nodes are identified by:
          MATCH (n) WHERE n.name IS NOT NULL AND n.canonical_id IS NULL
        """
        rows = self._run_read(
            "MATCH (n) "
            "WHERE n.name IS NOT NULL AND n.canonical_id IS NULL "
            "RETURN n.name AS name, labels(n) AS lbls, id(n) AS neo4j_id "
            "ORDER BY n.name"
        )

        found = len(rows)
        resolved_count = 0
        unresolvable_count = 0
        edges_rewired = 0
        nodes_deleted = 0
        errors: list[str] = []

        for row in rows:
            v1_name = str(row.get("name", ""))
            neo4j_id = row.get("neo4j_id")

            if not v1_name or neo4j_id is None:
                unresolvable_count += 1
                continue

            # Attempt resolution
            canonical_id: str | None = None
            if self._resolver:
                try:
                    resolved = self._resolver.resolve(v1_name, source_name="V1_MIGRATION")
                    if resolved and resolved.canonical_id:
                        canonical_id = resolved.canonical_id
                except Exception as exc:
                    errors.append(f"Resolver error for '{v1_name}': {exc}")

            if not canonical_id:
                unresolvable_count += 1
                logger.debug("V1 node '%s' (neo4j_id=%s) unresolvable — skipping", v1_name, neo4j_id)
                continue

            # Check canonical Entity node exists
            keeper_rows = self._run_read(
                "MATCH (k:Entity {canonical_id: $cid}) RETURN count(k) AS n",
                cid=canonical_id,
            )
            if not keeper_rows or int(keeper_rows[0].get("n", 0)) == 0:
                unresolvable_count += 1
                errors.append(f"Canonical node {canonical_id} not found for V1 '{v1_name}'")
                continue

            # Rewire outgoing edges from V1 node — loop per rel-type (Cypher
            # requires a literal type in CREATE; no dynamic types without APOC).
            out_type_rows = self._run_read(
                "MATCH (v1)-[r]->() WHERE id(v1) = $nid RETURN DISTINCT type(r) AS t",
                nid=neo4j_id,
            )
            for trow in out_type_rows:
                rt = trow.get("t") or ""
                if not rt:
                    continue
                rt_safe = f"`{rt}`"
                q = (
                    f"MATCH (v1) WHERE id(v1) = $nid "
                    f"MATCH (keeper:Entity {{canonical_id: $cid}}) "
                    f"MATCH (v1)-[r:{rt_safe}]->(target) "
                    f"WHERE target <> keeper "
                    f"CREATE (keeper)-[r2:{rt_safe}]->(target) "
                    f"SET r2 = properties(r) "
                    f"SET r2._v1_migration = true "
                    f"DELETE r "
                    f"RETURN count(r2) AS n"
                )
                try:
                    rows = self._run_read(q, nid=neo4j_id, cid=canonical_id)
                    edges_rewired += int((rows[0].get("n") or 0)) if rows else 0
                except Exception as exc:
                    errors.append(f"V1 rewire-out({rt}) failed for '{v1_name}': {exc}")

            # Rewire incoming edges (same per-type pattern)
            in_type_rows = self._run_read(
                "MATCH ()-[r]->(v1) WHERE id(v1) = $nid RETURN DISTINCT type(r) AS t",
                nid=neo4j_id,
            )
            for trow in in_type_rows:
                rt = trow.get("t") or ""
                if not rt:
                    continue
                rt_safe = f"`{rt}`"
                q = (
                    f"MATCH (v1) WHERE id(v1) = $nid "
                    f"MATCH (keeper:Entity {{canonical_id: $cid}}) "
                    f"MATCH (source)-[r:{rt_safe}]->(v1) "
                    f"WHERE source <> keeper "
                    f"CREATE (source)-[r2:{rt_safe}]->(keeper) "
                    f"SET r2 = properties(r) "
                    f"SET r2._v1_migration = true "
                    f"DELETE r "
                    f"RETURN count(r2) AS n"
                )
                try:
                    rows = self._run_read(q, nid=neo4j_id, cid=canonical_id)
                    edges_rewired += int((rows[0].get("n") or 0)) if rows else 0
                except Exception as exc:
                    errors.append(f"V1 rewire-in({rt}) failed for '{v1_name}': {exc}")

            # Add V1 name as alias on canonical node (preserves the name for future lookups)
            try:
                self._run_write(
                    "MATCH (k:Entity {canonical_id: $cid}) "
                    "SET k.canonical_aliases = "
                    "    [x IN (coalesce(k.canonical_aliases, []) + [$v1name]) "
                    "     WHERE x IS NOT NULL | x]",
                    cid=canonical_id,
                    v1name=v1_name,
                )
            except Exception as exc:
                errors.append(f"Alias update failed for V1 '{v1_name}': {exc}")

            # Delete V1 node (all edges should now be gone)
            try:
                self._run_write("MATCH (v1) WHERE id(v1) = $nid DETACH DELETE v1", nid=neo4j_id)
                nodes_deleted += 1
                resolved_count += 1
            except Exception as exc:
                errors.append(f"V1 node delete failed for '{v1_name}' (id={neo4j_id}): {exc}")

        report = CollapseReport(
            v1_nodes_found=found,
            v1_nodes_resolved=resolved_count,
            v1_nodes_unresolvable=unresolvable_count,
            edges_rewired=edges_rewired,
            nodes_deleted=nodes_deleted,
            errors=errors,
        )
        self._write_audit(asdict(report), "V1_COLLAPSE")
        return report

    # ------------------------------------------------------------------
    # 4. Deduplicate semantic edges
    # ------------------------------------------------------------------

    def deduplicate_semantic_edges(
        self,
        entity_type_filter: str | None = None,
    ) -> DeduplicationReport:
        """
        For each (from_id, rel_type, to_id) triplet with more than one edge,
        keep the edge with the highest confidence and mark all others
        _superseded=True, _superseded_by=<winning edge id>.

        Disputed edges are never marked superseded — they stay quarantined.
        """
        if entity_type_filter:
            cypher = (
                "MATCH (a:Entity)-[r]->(b:Entity) "
                "WHERE a.entity_type = $et "
                "AND r.disputed IS NULL OR r.disputed = false "
                "WITH a.canonical_id AS from_id, "
                "     type(r) AS rel, "
                "     b.canonical_id AS to_id, "
                "     collect({eid: id(r), conf: coalesce(r.confidence, 0.0)}) AS edges "
                "WHERE size(edges) > 1 "
                "RETURN from_id, rel, to_id, edges"
            )
            rows = self._run_read(cypher, et=entity_type_filter)
        else:
            cypher = (
                "MATCH (a:Entity)-[r]->(b:Entity) "
                "WHERE r.disputed IS NULL OR r.disputed = false "
                "WITH a.canonical_id AS from_id, "
                "     type(r) AS rel, "
                "     b.canonical_id AS to_id, "
                "     collect({eid: id(r), conf: coalesce(r.confidence, 0.0)}) AS edges "
                "WHERE size(edges) > 1 "
                "RETURN from_id, rel, to_id, edges"
            )
            rows = self._run_read(cypher)

        triplets = len(rows)
        duplicates = 0
        superseded = 0
        errors: list[str] = []

        for row in rows:
            edges: list[dict] = row.get("edges") or []
            if len(edges) <= 1:
                continue

            # Pick highest confidence as winner
            winner = max(edges, key=lambda e: float(e.get("conf") or 0.0))
            losers = [e for e in edges if e.get("eid") != winner.get("eid")]

            duplicates += 1
            for loser in losers:
                eid = loser.get("eid")
                try:
                    self._run_write(
                        "MATCH ()-[r]->() WHERE id(r) = $eid "
                        "SET r._superseded = true, "
                        "    r._superseded_by = $winner_eid, "
                        "    r._superseded_at = datetime($ts)",
                        eid=eid,
                        winner_eid=winner.get("eid"),
                        ts=_utcnow(),
                    )
                    superseded += 1
                except Exception as exc:
                    errors.append(f"Supersede failed for edge id={eid}: {exc}")

        report = DeduplicationReport(
            triplets_inspected=triplets,
            duplicates_found=duplicates,
            edges_superseded=superseded,
            errors=errors,
        )
        self._write_audit(asdict(report), "EDGE_DEDUP")
        return report

    # ------------------------------------------------------------------
    # 5. Rebuild alias array from SQLite registry
    # ------------------------------------------------------------------

    def rebuild_alias_array(self, canonical_id: str) -> list[str]:
        """
        Query CANONICAL_ALIAS_REGISTRY.db for all raw_alias values
        registered for canonical_id, then write them to Neo4j
        canonical_aliases array.

        Returns the updated alias list (empty list if canonical_id unknown).
        """
        if not self._registry_db.exists():
            logger.warning("Alias registry not found at %s", self._registry_db)
            return []

        try:
            conn = sqlite3.connect(str(self._registry_db))
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT raw_alias FROM canonical_aliases WHERE canonical_id = ? ORDER BY is_primary DESC, registered_at ASC",
                (canonical_id,),
            ).fetchall()
            conn.close()
        except Exception as exc:
            logger.warning("Alias registry query failed for %s: %s", canonical_id, exc)
            return []

        aliases = [row["raw_alias"] for row in rows]
        if not aliases:
            return []

        self._run_write(
            "MATCH (n:Entity {canonical_id: $cid}) "
            "SET n.canonical_aliases = $aliases",
            cid=canonical_id,
            aliases=aliases,
        )
        return aliases

    def rebuild_all_alias_arrays(self) -> dict[str, int]:
        """
        Rebuild canonical_aliases for ALL Entity nodes.
        Returns {canonical_id: alias_count} for every node updated.
        """
        if not self._registry_db.exists():
            return {}

        conn = sqlite3.connect(str(self._registry_db))
        conn.row_factory = sqlite3.Row
        cids = [
            row["canonical_id"]
            for row in conn.execute(
                "SELECT DISTINCT canonical_id FROM canonical_aliases"
            ).fetchall()
        ]
        conn.close()

        updated: dict[str, int] = {}
        for cid in cids:
            aliases = self.rebuild_alias_array(cid)
            if aliases:
                updated[cid] = len(aliases)
        return updated

    # ------------------------------------------------------------------
    # 6. Quarantine orphan nodes
    # ------------------------------------------------------------------

    def quarantine_orphan_nodes(self) -> int:
        """
        Find Entity nodes with no relationships and mark _quarantined=True.
        Returns the count of nodes quarantined.

        Quarantined nodes are excluded from audit reports and scoring
        but are NOT deleted — they remain for human review.
        """
        cypher = (
            "MATCH (n:Entity) "
            "WHERE NOT (n)--() "
            "AND (n._quarantined IS NULL OR n._quarantined = false) "
            "SET n._quarantined = true, "
            "    n._quarantined_at = datetime($ts) "
            "RETURN count(n) AS quarantined"
        )
        rows = self._run_read(cypher, ts=_utcnow())
        count = int(rows[0].get("quarantined", 0)) if rows else 0
        if count > 0:
            self._write_audit({"count": count}, "ORPHAN_QUARANTINE")
        return count

    # ------------------------------------------------------------------
    # Orchestrated full merge pass
    # ------------------------------------------------------------------

    def run_full_merge_pass(self, entity_type: str | None = None) -> MergeReport:
        """
        Execute a full merge pass in the correct order:
          1. Find duplicate groups
          2. Merge each group (keep lowest canonical_id)
          3. Rebuild alias arrays
          4. Quarantine orphans
        Returns an aggregate MergeReport.
        """
        groups = self.find_duplicate_nodes(entity_type=entity_type)
        total_merged = 0
        total_rewired = 0
        total_aliases = 0
        all_errors: list[str] = []

        for group in groups:
            if not group.duplicate_canonical_ids:
                continue
            result = self.merge_nodes(
                canonical_id_keep=group.representative_canonical_id,
                canonical_ids_absorb=group.duplicate_canonical_ids,
            )
            total_merged += len(group.duplicate_canonical_ids)
            total_rewired += result.edges_rewired
            total_aliases += result.aliases_merged
            all_errors.extend(result.errors)

        return MergeReport(
            total_groups_found=len(groups),
            total_nodes_merged=total_merged,
            total_edges_rewired=total_rewired,
            total_aliases_merged=total_aliases,
            errors=all_errors,
        )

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

    def _run_write(self, cypher: str, **params: Any) -> int:
        if self._driver is None:
            return 0
        try:
            with self._driver.session(database=self._database) as session:
                result = session.run(cypher, **params)
                summary = result.consume()
                return summary.counters.properties_set
        except Exception as exc:
            logger.warning("Write query failed: %s", exc)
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


def _canonical_id_seq(canonical_id: str) -> int:
    """Extract the numeric sequence from a canonical_id (e.g. F000042 → 42)."""
    m = _CANONICAL_ID_RE.match(canonical_id)
    if m:
        return int(m.group(2))
    return 999_999  # unknown format → treat as high (deprioritize)


def _pick_lower_canonical_id(a: str, b: str) -> str:
    """Return whichever canonical_id has the lower sequence number."""
    return a if _canonical_id_seq(a) <= _canonical_id_seq(b) else b

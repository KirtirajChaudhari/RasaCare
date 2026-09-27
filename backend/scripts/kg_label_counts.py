"""READ-ONLY knowledge-graph census (AUDIT.md Phase 0). Compares live counts with the paper.

Usage:  python backend/scripts/kg_label_counts.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

PAPER_TOTAL_NODES = 23756
PAPER_BREAKDOWN = {"Food": 10483, "Herb": 12543, "Condition": 13, "ConditionTemplate": 9, "Taste": 6, "Dosha": 3}
PAPER_RELATIONSHIPS = 4882


def main() -> None:
    user = os.environ.get("NEO4J_USERNAME") or os.environ.get("NEO4J_USER") or "neo4j"
    driver = GraphDatabase.driver(os.environ["NEO4J_URI"], auth=(user, os.environ["NEO4J_PASSWORD"]), connection_timeout=15)
    try:
        with driver.session(default_access_mode="READ") as s:
            total = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            combos = s.run("MATCH (n) RETURN labels(n) AS l, count(*) AS c ORDER BY c DESC").data()
            rels = s.run("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS c ORDER BY c DESC").data()
            by_source = s.run(
                "MATCH (n) WHERE n.source IS NOT NULL OR n.source_document IS NOT NULL "
                "RETURN labels(n) AS l, coalesce(n.source, n.source_document) AS src, count(*) AS c ORDER BY c DESC LIMIT 40"
            ).data()
    finally:
        driver.close()

    print(f"nodes: {total}  (paper {PAPER_TOTAL_NODES}; paper breakdown sums to {sum(PAPER_BREAKDOWN.values())})")
    print("\nlabel combinations:")
    for row in combos:
        print(f"  {':'.join(row['l']) or '(none)':45s} {row['c']}")
    print(f"\nrelationships: {sum(r['c'] for r in rels)}  (paper {PAPER_RELATIONSHIPS})")
    for row in rels:
        print(f"  {row['t']:30s} {row['c']}")
    print("\nnodes by provenance (look for the 699-node herb-library population, source 'DB:herbs.*'):")
    for row in by_source:
        print(f"  {':'.join(row['l']):30s} {str(row['src'])[:40]:40s} {row['c']}")


if __name__ == "__main__":
    sys.exit(main())

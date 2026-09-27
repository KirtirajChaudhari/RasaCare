"""How many of the 23,756 nodes are orphaned (no relationship of any direction)?"""
import os
from pathlib import Path
from neo4j import GraphDatabase

env_path = Path(__file__).parent / "backend" / ".env"
for line in env_path.read_text().splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip())

driver = GraphDatabase.driver(
    os.environ["NEO4J_URI"],
    auth=("3e7eba3f", os.environ["NEO4J_PASSWORD"]),
    connection_timeout=15,
)

with driver.session() as s:
    total = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
    orphans = s.run("MATCH (n) WHERE NOT (n)--() RETURN count(n) AS c").single()["c"]
    connected = total - orphans
    print(f"Total nodes:     {total}")
    print(f"Connected nodes: {connected}")
    print(f"Orphaned nodes:  {orphans}  ({100*orphans/total:.1f}%)")
    print()
    print("Connected by label:")
    by_label = s.run(
        "MATCH (n) WHERE (n)--() "
        "UNWIND labels(n) AS l "
        "RETURN l AS label, count(DISTINCT n) AS c ORDER BY c DESC"
    ).data()
    for row in by_label:
        print(f"  {row['label']:30} {row['c']}")
    print()
    print("Orphans by label:")
    orphan_by_label = s.run(
        "MATCH (n) WHERE NOT (n)--() "
        "UNWIND labels(n) AS l "
        "RETURN l AS label, count(DISTINCT n) AS c ORDER BY c DESC"
    ).data()
    for row in orphan_by_label:
        print(f"  {row['label']:30} {row['c']}")

driver.close()

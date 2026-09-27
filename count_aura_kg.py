"""One-shot Aura KG counter — locks the figure for Chapter 1."""
import os
from pathlib import Path
from neo4j import GraphDatabase

env_path = Path(__file__).parent / "backend" / ".env"
for line in env_path.read_text().splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip())

uri = os.environ["NEO4J_URI"]
pwd = os.environ["NEO4J_PASSWORD"]

for user in ("neo4j", os.environ.get("NEO4J_USERNAME", "neo4j")):
    try:
        driver = GraphDatabase.driver(uri, auth=(user, pwd), connection_timeout=15)
        driver.verify_connectivity()
        print(f"Connected as user='{user}' to {uri}")
        with driver.session() as s:
            nodes = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            rels = s.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
            labels = s.run(
                "MATCH (n) UNWIND labels(n) AS l "
                "RETURN l AS label, count(*) AS c ORDER BY c DESC"
            ).data()
            rel_types = s.run(
                "MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS c ORDER BY c DESC"
            ).data()
        print(f"\n=== AuraDB KG counts ===")
        print(f"Nodes:         {nodes}")
        print(f"Relationships: {rels}")
        print(f"\nNode labels:")
        for row in labels:
            print(f"  {row['label']:30} {row['c']}")
        print(f"\nRelationship types:")
        for row in rel_types:
            print(f"  {row['t']:30} {row['c']}")
        driver.close()
        break
    except Exception as e:
        print(f"user='{user}' failed: {type(e).__name__}: {e}")
        try:
            driver.close()
        except Exception:
            pass

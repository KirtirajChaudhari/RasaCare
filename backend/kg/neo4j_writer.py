from __future__ import annotations

from typing import Iterable

from neo4j import GraphDatabase

from extractor import Triple


def ensure_neo4j_schema(uri: str, username: str, password: str) -> None:
    driver = GraphDatabase.driver(uri, auth=(username, password))
    try:
        with driver.session() as session:
            session.run(
                """
                CREATE CONSTRAINT entity_name IF NOT EXISTS
                FOR (e:Entity)
                REQUIRE e.name IS UNIQUE
                """
            )
            session.run(
                """
                CREATE INDEX food_name IF NOT EXISTS
                FOR (f:Food)
                ON (f.name)
                """
            )
            session.run(
                """
                CREATE INDEX herb_name IF NOT EXISTS
                FOR (h:Herb)
                ON (h.name)
                """
            )
            session.run(
                """
                CREATE INDEX dosha_name IF NOT EXISTS
                FOR (d:Dosha)
                ON (d.name)
                """
            )
    finally:
        driver.close()


def cleanup_duplicate_edges(uri: str, username: str, password: str) -> int:
    """Delete duplicate RELATION edges, keeping one per (s,type,o,source)."""
    driver = GraphDatabase.driver(uri, auth=(username, password))
    try:
        with driver.session() as session:
            result = session.run(
                """
                MATCH (a)-[r:RELATION]->(b)
                WITH a, b, r.type AS type, r.source AS source, collect(r) AS rels
                WHERE size(rels) > 1
                UNWIND tail(rels) AS dup
                DELETE dup
                RETURN count(*) AS deleted
                """
            ).single()
            return result["deleted"] if result else 0
    finally:
        driver.close()


def get_quality_audit_report(uri: str, username: str, password: str) -> dict:
    driver = GraphDatabase.driver(uri, auth=(username, password))
    try:
        with driver.session() as session:
            relation_distribution = [
                {"relation": r["relation"], "count": r["count"]}
                for r in session.run(
                    """
                    MATCH ()-[r:RELATION]->()
                    RETURN r.type AS relation, count(*) AS count
                    ORDER BY count DESC
                    """
                )
            ]

            top_entities = [
                {"name": r["name"], "degree": r["degree"]}
                for r in session.run(
                    """
                    MATCH (e)-[r:RELATION]->()
                    RETURN e.name AS name, count(r) AS degree
                    ORDER BY degree DESC
                    LIMIT 15
                    """
                )
            ]

            top_foods = [
                {"name": r["name"], "degree": r["degree"]}
                for r in session.run(
                    """
                    MATCH (f:Food)-[r:RELATION]->()
                    RETURN f.name AS name, count(r) AS degree
                    ORDER BY degree DESC
                    LIMIT 10
                    """
                )
            ]

            top_herbs = [
                {"name": r["name"], "degree": r["degree"]}
                for r in session.run(
                    """
                    MATCH (h:Herb)-[r:RELATION]->()
                    RETURN h.name AS name, count(r) AS degree
                    ORDER BY degree DESC
                    LIMIT 10
                    """
                )
            ]

            source_contribution = [
                {"source": r["source"], "count": r["count"]}
                for r in session.run(
                    """
                    MATCH ()-[r:RELATION]->()
                    RETURN r.source AS source, count(*) AS count
                    ORDER BY count DESC
                    LIMIT 20
                    """
                )
            ]

            duplicate_total = session.run(
                """
                MATCH (a)-[r:RELATION]->(b)
                WITH a.name AS a_name, r.type AS rel, b.name AS b_name, count(*) AS c
                WHERE c > 1
                RETURN coalesce(sum(c - 1), 0) AS duplicate_edges
                """
            ).single()["duplicate_edges"]

            total_edges = session.run(
                "MATCH ()-[r:RELATION]->() RETURN count(r) AS total"
            ).single()["total"]

            entity_subject_edges = session.run(
                """
                MATCH (s)-[r:RELATION]->(:Dosha)
                WHERE s.entity_type = 'Entity'
                RETURN count(r) AS c
                """
            ).single()["c"]

            duplicate_ratio = (duplicate_total / total_edges) if total_edges else 0.0
            noise_ratio = (entity_subject_edges / total_edges) if total_edges else 0.0

            return {
                "relation_distribution": relation_distribution,
                "top_entities": top_entities,
                "top_foods": top_foods,
                "top_herbs": top_herbs,
                "source_contribution": source_contribution,
                "duplicate_edges": duplicate_total,
                "total_edges": total_edges,
                "duplicate_ratio": duplicate_ratio,
                "noise_ratio": noise_ratio,
            }
    finally:
        driver.close()


def insert_triple(
    tx,
    subject: str,
    relation: str,
    obj: str,
    source: str,
    subject_type: str,
    object_type: str,
) -> None:
    query = """
    MERGE (s:Entity {name: $subject})
    SET s.entity_type = $subject_type
    FOREACH (_ IN CASE WHEN $subject_type = 'Food' THEN [1] ELSE [] END | SET s:Food)
    FOREACH (_ IN CASE WHEN $subject_type = 'Herb' THEN [1] ELSE [] END | SET s:Herb)
    FOREACH (_ IN CASE WHEN $subject_type = 'Dosha' THEN [1] ELSE [] END | SET s:Dosha)
    MERGE (o:Entity {name: $object})
    SET o.entity_type = $object_type
    FOREACH (_ IN CASE WHEN $object_type = 'Food' THEN [1] ELSE [] END | SET o:Food)
    FOREACH (_ IN CASE WHEN $object_type = 'Herb' THEN [1] ELSE [] END | SET o:Herb)
    FOREACH (_ IN CASE WHEN $object_type = 'Dosha' THEN [1] ELSE [] END | SET o:Dosha)
    MERGE (s)-[r:RELATION {type: $relation, source: $source}]->(o)
    """
    tx.run(
        query,
        subject=subject,
        object=obj,
        relation=relation,
        source=source,
        subject_type=subject_type,
        object_type=object_type,
    )


def _write_batch(tx, rows: list[dict]) -> None:
    query = """
    UNWIND $rows AS row
    MERGE (s:Entity {name: row.subject})
    SET s.entity_type = row.subject_type
    FOREACH (_ IN CASE WHEN row.subject_type = 'Food' THEN [1] ELSE [] END | SET s:Food)
    FOREACH (_ IN CASE WHEN row.subject_type = 'Herb' THEN [1] ELSE [] END | SET s:Herb)
    FOREACH (_ IN CASE WHEN row.subject_type = 'Dosha' THEN [1] ELSE [] END | SET s:Dosha)

    MERGE (o:Entity {name: row.object})
    SET o.entity_type = row.object_type
    FOREACH (_ IN CASE WHEN row.object_type = 'Food' THEN [1] ELSE [] END | SET o:Food)
    FOREACH (_ IN CASE WHEN row.object_type = 'Herb' THEN [1] ELSE [] END | SET o:Herb)
    FOREACH (_ IN CASE WHEN row.object_type = 'Dosha' THEN [1] ELSE [] END | SET o:Dosha)

    MERGE (s)-[r:RELATION {type: row.relation, source: row.source}]->(o)
    """
    tx.run(query, rows=rows)


def write_to_neo4j(uri: str, username: str, password: str, triples: Iterable[Triple], batch_size: int = 500) -> int:
    rows = [
        {
            "subject": t.subject,
            "relation": t.relation,
            "object": t.object,
            "source": t.source_document,
            "subject_type": t.subject_type,
            "object_type": t.object_type,
        }
        for t in triples
    ]
    count = len(rows)
    driver = GraphDatabase.driver(uri, auth=(username, password))
    try:
        with driver.session() as session:
            for i in range(0, count, max(1, batch_size)):
                batch = rows[i : i + max(1, batch_size)]
                session.execute_write(_write_batch, batch)
    finally:
        driver.close()
    return count

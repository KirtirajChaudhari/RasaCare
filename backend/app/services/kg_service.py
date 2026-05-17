from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List

from neo4j import GraphDatabase

from app.core.config import settings


# ---------------------------------------------------------------------------
# Severity levels for clinical warnings
# ---------------------------------------------------------------------------

class Severity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class KGWarning:
    food: str
    relation: str
    dosha: str
    severity: Severity
    source: str
    explanation: str


SEVERITY_MAP: dict[str, Severity] = {
    "aggravates": Severity.WARNING,
    "increases": Severity.WARNING,
    "pacifies": Severity.INFO,
    "reduces": Severity.INFO,
}

# Maps V1 relation strings to V2 named relationship types
_V1_TO_V2_REL: dict[str, str] = {
    "pacifies":  "PACIFIES",
    "reduces":   "PACIFIES",
    "aggravates": "AGGRAVATES",
    "increases":  "AGGRAVATES",
}

# V2 → V1 normalisation for SEVERITY_MAP / get_kg_warnings_for_foods callers
_V2_TO_V1_REL: dict[str, str] = {
    "PACIFIES":       "pacifies",
    "AGGRAVATES":     "aggravates",
    "BENEFICIAL_FOR": "pacifies",
    "IS_PATHYA_FOR":  "pacifies",
    "IS_APATHYA_FOR": "aggravates",
}


# ---------------------------------------------------------------------------
# KG Service
# ---------------------------------------------------------------------------

class KGService:
    def __init__(self) -> None:
        self._driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            connection_timeout=3,       # fail fast if Neo4j is down
            max_connection_lifetime=300,
        )
        # Verify connectivity immediately so callers know if KG is reachable
        self._driver.verify_connectivity()

    def close(self) -> None:
        self._driver.close()

    # --- low-level helpers ------------------------------------------------

    def _run_list_query(self, query: str, **params) -> list[str]:
        with self._driver.session() as session:
            result = session.run(query, **params)
            return [record["name"] for record in result]

    def _run_record_query(self, query: str, **params) -> list[dict]:
        with self._driver.session() as session:
            result = session.run(query, **params)
            return [dict(record) for record in result]

    # --- Food queries (all 4 relation types) ------------------------------

    def _foods_by_relation(self, relation: str, dosha: str) -> list[str]:
        v2_rel = _V1_TO_V2_REL.get(relation.lower())
        if v2_rel:
            v2_query = f"""
            MATCH (f:Entity)-[:{v2_rel}]->(d:Entity)
            WHERE (d:Dosha)
              AND toLower(coalesce(d.canonical_name, d.name)) = toLower($dosha)
              AND (f.disputed IS NULL OR f.disputed = false)
            RETURN DISTINCT coalesce(f.canonical_name, f.name) AS name
            ORDER BY name
            """
            results = self._run_list_query(v2_query, dosha=dosha)
            if results:
                return results
        v1_query = """
        MATCH (f:Food)-[r:RELATION]->(d:Dosha)
        WHERE r.type = $relation AND toLower(d.name) = toLower($dosha)
        RETURN DISTINCT f.name AS name
        ORDER BY name
        """
        return self._run_list_query(v1_query, relation=relation, dosha=dosha)

    def get_foods_aggravating_dosha(self, dosha: str) -> list[str]:
        return self._foods_by_relation("aggravates", dosha)

    def get_foods_pacifying_dosha(self, dosha: str) -> list[str]:
        return self._foods_by_relation("pacifies", dosha)

    def get_foods_increasing_dosha(self, dosha: str) -> list[str]:
        return self._foods_by_relation("increases", dosha)

    def get_foods_reducing_dosha(self, dosha: str) -> list[str]:
        return self._foods_by_relation("reduces", dosha)

    # --- Herb queries (all 4 relation types) ------------------------------

    def _herbs_by_relation(self, relation: str, dosha: str) -> list[str]:
        v2_rel = _V1_TO_V2_REL.get(relation.lower())
        if v2_rel:
            v2_query = f"""
            MATCH (h:Entity)-[:{v2_rel}]->(d:Entity)
            WHERE (h:Herb OR h.entity_type = 'herb')
              AND (d:Dosha)
              AND toLower(coalesce(d.canonical_name, d.name)) = toLower($dosha)
              AND (h.disputed IS NULL OR h.disputed = false)
            RETURN DISTINCT coalesce(h.canonical_name, h.name) AS name
            ORDER BY name
            """
            results = self._run_list_query(v2_query, dosha=dosha)
            if results:
                return results
        v1_query = """
        MATCH (h:Herb)-[r:RELATION]->(d:Dosha)
        WHERE r.type = $relation AND toLower(d.name) = toLower($dosha)
        RETURN DISTINCT h.name AS name
        ORDER BY name
        """
        return self._run_list_query(v1_query, relation=relation, dosha=dosha)

    def get_herbs_pacifying_dosha(self, dosha: str) -> list[str]:
        return self._herbs_by_relation("pacifies", dosha)

    def get_herbs_aggravating_dosha(self, dosha: str) -> list[str]:
        return self._herbs_by_relation("aggravates", dosha)

    def get_herbs_increasing_dosha(self, dosha: str) -> list[str]:
        return self._herbs_by_relation("increases", dosha)

    def get_herbs_reducing_dosha(self, dosha: str) -> list[str]:
        return self._herbs_by_relation("reduces", dosha)

    # --- Explanation engine (source-aware) --------------------------------

    def explain_food_dosha(self, food: str, dosha: str) -> list[dict]:
        """Return all known relations between a food/herb and a dosha with source."""
        v2_query = """
        MATCH (f:Entity)-[r]->(d:Entity)
        WHERE (d:Dosha)
          AND (
            toLower(coalesce(f.canonical_name, f.name)) = toLower($food)
            OR toLower($food) IN [x IN coalesce(f.canonical_aliases, []) | toLower(x)]
          )
          AND toLower(coalesce(d.canonical_name, d.name)) = toLower($dosha)
          AND type(r) IN ['PACIFIES', 'AGGRAVATES', 'BENEFICIAL_FOR',
                          'IS_PATHYA_FOR', 'IS_APATHYA_FOR']
          AND (r.disputed IS NULL OR r.disputed = false)
        RETURN coalesce(f.canonical_name, f.name) AS food,
               type(r) AS relation,
               coalesce(d.canonical_name, d.name) AS dosha,
               coalesce(r.source_name, 'Knowledge Graph V2') AS source
        """
        results = self._run_record_query(v2_query, food=food, dosha=dosha)
        if results:
            for rec in results:
                rec["relation"] = _V2_TO_V1_REL.get(rec.get("relation", ""), rec.get("relation", ""))
            return results
        v1_query = """
        MATCH (f:Entity)-[r:RELATION]->(d:Dosha)
        WHERE toLower(f.name) = toLower($food) AND toLower(d.name) = toLower($dosha)
        RETURN f.name AS food, r.type AS relation, d.name AS dosha, r.source AS source
        """
        return self._run_record_query(v1_query, food=food, dosha=dosha)

    def get_kg_warnings_for_foods(
        self, food_names: list[str], prakriti: str
    ) -> list[KGWarning]:
        """Generate severity-leveled, source-cited warnings for a list of foods."""
        doshas = [d for d in ("Vata", "Pitta", "Kapha") if d.lower() in prakriti.lower()]
        warnings: list[KGWarning] = []

        for food_name in food_names:
            for dosha in doshas:
                records = self.explain_food_dosha(food_name, dosha)
                for rec in records:
                    relation = rec.get("relation", "")
                    source = rec.get("source", "Knowledge Graph")
                    severity = SEVERITY_MAP.get(relation, Severity.INFO)

                    if relation in ("aggravates", "increases"):
                        explanation = (
                            f"Avoid '{food_name}' because it {relation} {dosha} "
                            f"(source: {source})"
                        )
                    else:
                        explanation = (
                            f"'{food_name}' {relation} {dosha} "
                            f"(source: {source})"
                        )

                    warnings.append(
                        KGWarning(
                            food=food_name,
                            relation=relation,
                            dosha=dosha,
                            severity=severity,
                            source=source,
                            explanation=explanation,
                        )
                    )
        return warnings

    # --- Food scoring helper ----------------------------------------------

    def score_food(self, food_name: str, prakriti: str) -> float:
        """
        Return a KG compatibility score for a food given prakriti.
        Positive = beneficial, negative = harmful. Zero = unknown.
        """
        doshas = [d for d in ("Vata", "Pitta", "Kapha") if d.lower() in prakriti.lower()]
        score = 0.0
        for dosha in doshas:
            records = self.explain_food_dosha(food_name, dosha)
            for rec in records:
                rel = rec.get("relation", "")
                if rel in ("pacifies", "reduces"):
                    score += 1.0
                elif rel in ("aggravates", "increases"):
                    score -= 1.0
        return score

    # --- Graph statistics -------------------------------------------------

    def graph_stats(self) -> dict:
        with self._driver.session() as session:
            nodes = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            rels = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
        return {"nodes": nodes, "relationships": rels}


def normalize_dosha(dosha: str) -> str:
    value = (dosha or "").strip().lower()
    mapping = {"vata": "Vata", "pitta": "Pitta", "kapha": "Kapha"}
    if value not in mapping:
        raise ValueError("Invalid dosha. Use Vata, Pitta, or Kapha.")
    return mapping[value]

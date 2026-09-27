from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from neo4j import GraphDatabase


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.database import SessionLocal
from app.models.food import Food


DATA_DIR = BACKEND_ROOT / "data"
FOOD_RULES_CSV = DATA_DIR / "dosha_food_rules.csv"
TASTE_RULES_CSV = DATA_DIR / "dosha_taste_rules.csv"
TEMPLATE_RULES_CSV = DATA_DIR / "dosha_diet_templates.csv"
SOURCE_FOOD = "CSV:dosha_food_rules"
SOURCE_TASTE = "CSV:dosha_taste_rules"
SOURCE_TEMPLATE = "CSV:dosha_diet_templates"


@dataclass(frozen=True)
class FoodRule:
    dosha: str
    category: str
    item: str
    effect: str


def _normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


def _load_food_rules() -> list[FoodRule]:
    if not FOOD_RULES_CSV.exists():
        raise FileNotFoundError(f"Missing required file: {FOOD_RULES_CSV}")

    rules: list[FoodRule] = []
    with FOOD_RULES_CSV.open("r", encoding="utf-8", newline="") as file_obj:
        reader = csv.DictReader(file_obj)
        for row in reader:
            dosha = (row.get("Dosha") or "").strip().title()
            category = (row.get("Category") or "").strip().title()
            item = _normalize(row.get("Item") or "")
            effect = (row.get("Effect") or "").strip().title()
            if not dosha or not item or effect not in {"Pacifies", "Aggravates", "Neutral", "Moderate"}:
                continue
            rules.append(FoodRule(dosha=dosha, category=category, item=item, effect=effect))
    return rules


def _effect_to_db_value(effect: str) -> str:
    mapping = {
        "Pacifies": "decrease",
        "Aggravates": "increase",
        "Neutral": "neutral",
        "Moderate": "moderate",
    }
    return mapping.get(effect, "neutral")


def sync_food_rules_to_db(dry_run: bool, upsert_missing_foods: bool, unmatched_preview_limit: int) -> dict[str, int | str]:
    rules = _load_food_rules()
    db = SessionLocal()
    try:
        foods = db.query(Food).all()
        food_by_name = {_normalize(food.name): food for food in foods if food.name}

        rules_by_item: dict[str, list[FoodRule]] = {}
        for rule in rules:
            rules_by_item.setdefault(rule.item, []).append(rule)

        matched = 0
        unmatched_rule_rows_before_upsert = 0
        unmatched_rule_rows_after_processing = 0
        updated_food_records = 0
        created_food_records = 0
        unmatched_items_before_upsert: list[str] = []
        unmatched_items_after_processing: list[str] = []

        for item_name, item_rules in rules_by_item.items():
            food = food_by_name.get(item_name)

            if not food:
                unmatched_rule_rows_before_upsert += len(item_rules)
                unmatched_items_before_upsert.append(item_name)

                if upsert_missing_foods:
                    new_food = Food(
                        name=item_name,
                        category=next((rule.category for rule in item_rules if rule.category), None),
                        dosha_effect={},
                    )
                    food = new_food
                    created_food_records += 1
                    if not dry_run:
                        db.add(new_food)
                        db.flush()
                    food_by_name[item_name] = food
                else:
                    unmatched_rule_rows_after_processing += len(item_rules)
                    unmatched_items_after_processing.append(item_name)
                    continue

            matched += len(item_rules)
            current_effects = dict(food.dosha_effect or {})
            changed = False

            for rule in item_rules:
                next_value = _effect_to_db_value(rule.effect)
                previous_value = str(current_effects.get(rule.dosha, "")).strip().lower()
                if previous_value == next_value:
                    continue

                current_effects[rule.dosha] = next_value
                changed = True

            if not changed:
                continue

            if not dry_run:
                food.dosha_effect = current_effects
                db.add(food)
            updated_food_records += 1

        if not dry_run:
            db.commit()

        unmatched_before_sorted = sorted(set(unmatched_items_before_upsert))
        unmatched_after_sorted = sorted(set(unmatched_items_after_processing))
        preview_before = unmatched_before_sorted[:max(unmatched_preview_limit, 0)]
        preview_after = unmatched_after_sorted[:max(unmatched_preview_limit, 0)]

        return {
            "total_rules": len(rules),
            "matched_food_rules": matched,
            "unmatched_food_rules_before_upsert": unmatched_rule_rows_before_upsert,
            "unmatched_food_rules_after_processing": unmatched_rule_rows_after_processing,
            "unique_food_items_in_rules": len(rules_by_item),
            "created_food_records": created_food_records,
            "updated_food_records": updated_food_records,
            "unmatched_unique_items_before_upsert": len(unmatched_before_sorted),
            "unmatched_unique_items_after_processing": len(unmatched_after_sorted),
            "unmatched_items_preview_before_upsert": ", ".join(preview_before) if preview_before else "None",
            "unmatched_items_preview_after_processing": ", ".join(preview_after) if preview_after else "None",
        }
    finally:
        db.close()


def _effect_to_relation(effect: str) -> str:
    mapping = {
        "Pacifies": "pacifies",
        "Aggravates": "aggravates",
        "Neutral": "neutral_for",
        "Moderate": "moderates",
    }
    return mapping.get(effect, "neutral_for")


def _load_rows(csv_path: Path) -> list[dict[str, str]]:
    if not csv_path.exists():
        return []
    with csv_path.open("r", encoding="utf-8", newline="") as file_obj:
        return [dict(row) for row in csv.DictReader(file_obj)]


def sync_rules_to_neo4j(dry_run: bool) -> dict[str, int]:
    food_rules = _load_food_rules()
    taste_rows = _load_rows(TASTE_RULES_CSV)
    template_rows = _load_rows(TEMPLATE_RULES_CSV)

    if dry_run:
        return {
            "food_relations_prepared": len(food_rules),
            "taste_rules_prepared": len(taste_rows),
            "templates_prepared": len(template_rows),
        }

    driver = GraphDatabase.driver(settings.NEO4J_URI, auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD))
    try:
        with driver.session() as session:
            session.run(
                """
                CREATE CONSTRAINT entity_name IF NOT EXISTS
                FOR (e:Entity)
                REQUIRE e.name IS UNIQUE
                """
            )

            food_payload = [
                {
                    "subject": rule.item,
                    "relation": _effect_to_relation(rule.effect),
                    "object": rule.dosha,
                    "source": SOURCE_FOOD,
                    "category": rule.category,
                }
                for rule in food_rules
            ]

            session.run(
                """
                UNWIND $rows AS row
                MERGE (f:Entity {name: row.subject})
                SET f:Food, f.entity_type = coalesce(f.entity_type, 'Food'), f.category = row.category
                MERGE (d:Dosha {name: row.object})
                SET d.entity_type = 'Dosha'
                MERGE (f)-[r:RELATION {type: row.relation, source: row.source}]->(d)
                """,
                rows=food_payload,
            )

            session.run(
                """
                UNWIND $rows AS row
                MERGE (d:Dosha {name: row.Dosha})
                SET d.entity_type = 'Dosha'
                MERGE (t:Entity {name: toLower(trim(row.Taste))})
                SET t:Taste, t.entity_type = coalesce(t.entity_type, 'Taste')
                MERGE (d)-[r:TASTE_RULE {source: $source}]->(t)
                SET r.effect = row.Effect
                """,
                rows=taste_rows,
                source=SOURCE_TASTE,
            )

            session.run(
                """
                UNWIND $rows AS row
                MERGE (d:Dosha {name: row.Dosha})
                SET d.entity_type = 'Dosha'
                MERGE (tpl:DietTemplate {name: row.TemplateName, dosha: row.Dosha, meal_type: row.MealType})
                SET tpl.items = row.Items, tpl.source = $source
                MERGE (d)-[:HAS_TEMPLATE]->(tpl)
                """,
                rows=template_rows,
                source=SOURCE_TEMPLATE,
            )

        return {
            "food_relations_synced": len(food_rules),
            "taste_rules_synced": len(taste_rows),
            "templates_synced": len(template_rows),
        }
    finally:
        driver.close()


def run_post_sync_audit(top_limit: int = 10) -> dict[str, int | float | dict[str, int] | list[dict[str, int | str]]]:
    driver = GraphDatabase.driver(settings.NEO4J_URI, auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD))
    try:
        with driver.session() as session:
            total_nodes = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]

            label_counts_record = session.run(
                """
                MATCH (n)
                RETURN
                    sum(CASE WHEN n:Food THEN 1 ELSE 0 END) AS Food,
                    sum(CASE WHEN n:Dosha THEN 1 ELSE 0 END) AS Dosha,
                    sum(CASE WHEN n:Taste THEN 1 ELSE 0 END) AS Taste,
                    sum(CASE WHEN n:Entity THEN 1 ELSE 0 END) AS Entity
                """
            ).single()

            total_relationships = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]

            relationships_by_type_rows = session.run(
                """
                MATCH ()-[r]->()
                RETURN type(r) AS relation_type, count(r) AS relation_count
                ORDER BY relation_count DESC, relation_type ASC
                """
            )
            relationships_by_type = {row["relation_type"]: row["relation_count"] for row in relationships_by_type_rows}

            duplicate_record = session.run(
                """
                MATCH ()-[r:RELATION]->()
                WITH startNode(r) AS s, endNode(r) AS o, r.type AS rel_type, r.source AS src, count(r) AS c
                RETURN coalesce(sum(c - 1), 0) AS duplicate_edges, coalesce(sum(c), 0) AS total_relation_edges
                """
            ).single()
            duplicate_edges = int(duplicate_record["duplicate_edges"])
            total_relation_edges = int(duplicate_record["total_relation_edges"])
            duplicate_edge_ratio = (duplicate_edges / total_relation_edges) if total_relation_edges else 0.0

            top_entities_rows = session.run(
                """
                MATCH (e:Entity)
                OPTIONAL MATCH (e)-[r]-()
                WITH e.name AS name, count(r) AS relation_count
                WHERE relation_count > 0
                RETURN name, relation_count
                ORDER BY relation_count DESC, name ASC
                LIMIT $top_limit
                """,
                top_limit=max(top_limit, 1),
            )
            top_entities = [
                {"name": row["name"], "relation_count": int(row["relation_count"])}
                for row in top_entities_rows
            ]

            noise_record = session.run(
                """
                MATCH ()-[r:RELATION]->()
                WITH count(r) AS total_rel
                OPTIONAL MATCH (:Entity)-[re:RELATION]->(:Dosha)
                RETURN total_rel, count(re) AS entity_to_dosha_rel
                """
            ).single()
            total_rel_edges = int(noise_record["total_rel"])
            entity_to_dosha_rel = int(noise_record["entity_to_dosha_rel"])
            noise_ratio = (entity_to_dosha_rel / total_rel_edges) if total_rel_edges else 0.0

            return {
                "total_nodes": int(total_nodes),
                "nodes_by_label": {
                    "Food": int(label_counts_record["Food"]),
                    "Dosha": int(label_counts_record["Dosha"]),
                    "Taste": int(label_counts_record["Taste"]),
                    "Entity": int(label_counts_record["Entity"]),
                },
                "total_relationships": int(total_relationships),
                "relationships_by_type": {k: int(v) for k, v in relationships_by_type.items()},
                "duplicate_edges": duplicate_edges,
                "duplicate_edge_ratio": duplicate_edge_ratio,
                "top_entities_by_relation_count": top_entities,
                "entity_to_dosha_rel": entity_to_dosha_rel,
                "noise_ratio_entity_to_dosha": noise_ratio,
            }
    finally:
        driver.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sync dosha CSV rules into SQL + Neo4j")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    parser.add_argument("--skip-db", action="store_true", help="Skip SQL sync")
    parser.add_argument("--skip-kg", action="store_true", help="Skip Neo4j sync")
    parser.add_argument(
        "--upsert-missing-foods",
        action="store_true",
        help="Create missing foods from CSV before applying dosha_effect updates",
    )
    parser.add_argument(
        "--unmatched-preview-limit",
        type=int,
        default=20,
        help="How many unmatched unique item names to print in summary",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("=== Dosha Rules Sync ===")
    print(f"Dry run: {bool(args.dry_run)}")

    if not args.skip_db:
        db_summary = sync_food_rules_to_db(
            dry_run=bool(args.dry_run),
            upsert_missing_foods=bool(args.upsert_missing_foods),
            unmatched_preview_limit=int(args.unmatched_preview_limit),
        )
        print("\n[DB] Food rules sync summary")
        for key, value in db_summary.items():
            print(f"- {key}: {value}")
    else:
        print("\n[DB] Skipped")

    if not args.skip_kg:
        kg_summary = sync_rules_to_neo4j(dry_run=bool(args.dry_run))
        print("\n[Neo4j] Rules sync summary")
        for key, value in kg_summary.items():
            print(f"- {key}: {value}")

        if not args.dry_run:
            audit = run_post_sync_audit()
            print("\n=== Post-Sync Audit ===")
            print("[Counts]")
            print(f"- total_nodes: {audit['total_nodes']}")
            print(f"- nodes_by_label: {audit['nodes_by_label']}")
            print(f"- total_relationships: {audit['total_relationships']}")
            print(f"- relationships_by_type: {audit['relationships_by_type']}")

            print("[Quality]")
            print(f"- duplicate_edge_ratio: {audit['duplicate_edge_ratio']:.4f}")
            print(f"- noise_ratio_entity_to_dosha: {audit['noise_ratio_entity_to_dosha']:.4f}")
            print("- top_entities_by_relation_count:")
            for item in audit["top_entities_by_relation_count"]:
                name = item['name'].encode('ascii', errors='replace').decode('ascii')
                print(f"  - {name}: {item['relation_count']}")
    else:
        print("\n[Neo4j] Skipped")

    print("\nSync complete.")


if __name__ == "__main__":
    main()

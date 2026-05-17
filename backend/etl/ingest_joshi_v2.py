"""
ingest_joshi_v2.py
------------------
Standalone ingestion of joshi_pathya_apathya_v2.csv into the RasaCare KG.

What it does:
  1. MERGEs a Condition node for each unique condition_code
  2. MERGEs a Food node for each food (matched by canonical_id if present,
     otherwise by name — english then marathi)
  3. Creates IS_PATHYA_FOR / IS_APATHYA_FOR edges with full provenance

Run from project root:
  python backend/etl/ingest_joshi_v2.py
  python backend/etl/ingest_joshi_v2.py --dry-run
  python backend/etl/ingest_joshi_v2.py --neo4j-uri bolt://localhost:7687
"""

import argparse
import csv
import sys
import os
from datetime import datetime, timezone
from pathlib import Path

# ── allow running from project root ──────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = ROOT / "backend" / "data" / "joshi_pathya_apathya_v2.csv"

def ts() -> str:
    return datetime.now(timezone.utc).isoformat()

# ── condition metadata ────────────────────────────────────────────────────────
CONDITION_META = {
    "MADHUMEHA"            : {"name_en": "Diabetes Mellitus Type 2",              "name_mr": "मधुमेह/प्रमेह"},
    "AMAVATA"              : {"name_en": "Amavata (Rheumatoid Arthritis)",          "name_mr": "आमवात"},
    "VATAVYADHI"           : {"name_en": "Vatavyadhi (Joint & Back Pain)",          "name_mr": "वातव्याधी"},
    "TVCHAROGA"            : {"name_en": "Skin Diseases",                           "name_mr": "त्वचारोग"},
    "ARTAVADOSHA"          : {"name_en": "Uterine/Menstrual Disorders",             "name_mr": "आर्तवदोष"},
    "BALROGA"              : {"name_en": "Pediatric Diet & Lifestyle",              "name_mr": "लहान मुलांसाठी"},
    "SHWASAROGA"           : {"name_en": "Respiratory Diseases (Cold/Cough/Asthma)","name_mr": "सर्दी/खोकला/दमा"},
    "YAKRUTROGA"           : {"name_en": "Liver Diseases (Fatty Liver/NAFLD)",      "name_mr": "यकृत रोग"},
    "MUTRAPINDVIKAR"       : {"name_en": "Kidney Diseases (CKD/Kidney Stone/UTI)",  "name_mr": "मूत्रपिंड विकार"},
    "SHREEAROGYAM_VATAJ"   : {"name_en": "Vataj Diet (Vata Dosha Balance)",         "name_mr": "वातज पथ्य आहार"},
    "SHREEAROGYAM_PITTAJ"  : {"name_en": "Pittaj Diet (Pitta Dosha Balance)",       "name_mr": "पित्तज पथ्य आहार"},
    "SHREEAROGYAM_KAPHAJ"  : {"name_en": "Kaphaj Diet (Kapha Dosha Balance)",       "name_mr": "कफज पथ्य आहार"},
    "SHREEAROGYAM_COMMON"  : {"name_en": "General Ayurvedic Diet (Common)",         "name_mr": "सामान्य पथ्य आहार"},
}

# ── Cypher templates ──────────────────────────────────────────────────────────

MERGE_CONDITION = """
MERGE (c:Entity:Condition {canonical_id: $canonical_id})
ON CREATE SET
    c.canonical_name   = $name_en,
    c.name_en          = $name_en,
    c.name_mr          = $name_mr,
    c.entity_type      = 'condition',
    c.source_name      = 'joshi_pathya_apathya_v2',
    c.source_tier      = 2,
    c.created_at       = $now,
    c.updated_at       = $now,
    c.ingested_at      = $now,
    c.extraction_script= 'backend/etl/ingest_joshi_v2.py'
ON MATCH SET
    c.updated_at       = $now,
    c.name_en          = $name_en,
    c.name_mr          = $name_mr
RETURN c.canonical_id AS cid
"""

# Try canonical_id match first, then english name, then marathi name
FIND_FOOD = """
OPTIONAL MATCH (f1:Food {canonical_id: $canonical_id})
WITH f1
OPTIONAL MATCH (f2:Food)
  WHERE f2.canonical_name = $name_en
     OR $name_en IN f2.canonical_aliases
WITH coalesce(f1, f2) AS f
OPTIONAL MATCH (f3:Food)
  WHERE f IS NULL
    AND (f3.canonical_name = $name_mr OR $name_mr IN f3.canonical_aliases)
RETURN coalesce(f, f3) AS food
"""

# Create food node if not found
MERGE_FOOD = """
MERGE (f:Entity:Food {canonical_id: $canonical_id})
ON CREATE SET
    f.canonical_name    = $name_en,
    f.name_en           = $name_en,
    f.name_mr           = $name_mr,
    f.entity_type       = 'food',
    f.source_name       = 'joshi_pathya_apathya_v2',
    f.source_tier       = 2,
    f.confidence        = $confidence,
    f.canonical_aliases = [$name_en, $name_mr],
    f.created_at        = $now,
    f.updated_at        = $now,
    f.ingested_at       = $now,
    f.extraction_script = 'backend/etl/ingest_joshi_v2.py'
ON MATCH SET
    f.updated_at        = $now
RETURN f.canonical_id AS fid
"""

CREATE_EDGE = """
MATCH (c:Condition {canonical_id: $condition_id})
MATCH (f:Food {canonical_id: $food_id})
MERGE (f)-[r:{rel_type}]->(c)
ON CREATE SET
    r.rule_id           = $rule_id,
    r.source_doc        = $source_doc,
    r.source_page       = $source_page,
    r.rule_strength     = $rule_strength,
    r.condition_qualifier = $condition_qualifier,
    r.meal_timing       = $meal_timing,
    r.preparation_method= $preparation_method,
    r.dosha_effect      = $dosha_effect,
    r.guna_rationale    = $guna_rationale,
    r.confidence        = $confidence,
    r.source_tier       = 2,
    r.evidence_level    = 'expert_clinical',
    r.disputed          = false,
    r.created_at        = $now,
    r.extraction_script = 'backend/etl/ingest_joshi_v2.py'
ON MATCH SET
    r.confidence        = $confidence,
    r.updated_at        = $now
RETURN type(r) AS created
"""

def run(neo4j_uri: str, neo4j_user: str, neo4j_password: str,
        csv_path: Path, dry_run: bool = False):

    try:
        from neo4j import GraphDatabase
    except ImportError:
        print("ERROR: neo4j driver not installed. Run: pip install neo4j")
        sys.exit(1)

    if not csv_path.exists():
        print(f"ERROR: CSV not found: {csv_path}")
        sys.exit(1)

    # ── load CSV ──────────────────────────────────────────────────────────────
    rows = []
    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    print(f"Loaded {len(rows)} rules from {csv_path.name}")

    # ── collect unique conditions ─────────────────────────────────────────────
    conditions = {}
    for row in rows:
        code = row["condition_code"].strip()
        if code not in conditions:
            conditions[code] = {
                "name_en": row["condition_en"].strip(),
                "name_mr": row["condition_mr"].strip(),
            }

    print(f"Unique conditions: {len(conditions)}")

    if dry_run:
        print("\n[DRY RUN] Would create/merge:")
        print(f"  {len(conditions)} Condition nodes")
        for code, meta in conditions.items():
            p = sum(1 for r in rows if r["condition_code"]==code and r["pathya_class"]=="pathya")
            a = sum(1 for r in rows if r["condition_code"]==code and r["pathya_class"]=="apathya")
            print(f"    {code:<32} pathya={p:3d}  apathya={a:3d}")
        print(f"  {len(rows)} IS_PATHYA_FOR / IS_APATHYA_FOR edges (+ food nodes as needed)")
        return

    # ── connect ───────────────────────────────────────────────────────────────
    driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
    now = ts()

    stats = {
        "conditions_created": 0, "conditions_merged": 0,
        "foods_found": 0, "foods_created": 0,
        "edges_created": 0, "edges_merged": 0,
        "errors": [],
    }

    with driver.session() as session:

        # ── Step 1: MERGE condition nodes ─────────────────────────────────────
        print("\nStep 1: Merging condition nodes...")
        for code, meta in conditions.items():
            m = CONDITION_META.get(code, meta)
            try:
                result = session.run(MERGE_CONDITION, {
                    "canonical_id": code,
                    "name_en": m["name_en"],
                    "name_mr": m["name_mr"],
                    "now": now,
                })
                result.single()
                print(f"  ✓ MERGE Condition: {code}")
                stats["conditions_merged"] += 1
            except Exception as e:
                stats["errors"].append(f"Condition {code}: {e}")
                print(f"  ✗ ERROR Condition {code}: {e}")

        # ── Step 2: Process each rule row ─────────────────────────────────────
        print(f"\nStep 2: Ingesting {len(rows)} rules...")

        food_id_cache = {}   # food_item_en -> canonical_id in graph

        for i, row in enumerate(rows):
            rule_id     = row["rule_id"].strip()
            cond_code   = row["condition_code"].strip()
            food_en     = row["food_item_en"].strip()
            food_mr     = row["food_item_mr"].strip()
            pathya_cls  = row["pathya_class"].strip()
            canonical_id= (row.get("canonical_food_id") or "").strip()
            confidence  = float(row.get("confidence") or 0.85)

            rel_type = "IS_PATHYA_FOR" if pathya_cls == "pathya" else "IS_APATHYA_FOR"

            # ── find or create food node ──────────────────────────────────────
            cache_key = food_en.lower()

            if cache_key not in food_id_cache:
                try:
                    result = session.run(FIND_FOOD, {
                        "canonical_id": canonical_id or "NOID",
                        "name_en": food_en,
                        "name_mr": food_mr,
                    })
                    record = result.single()
                    food_node = record["food"] if record else None
                except Exception as e:
                    food_node = None

                if food_node:
                    food_id_cache[cache_key] = food_node["canonical_id"]
                    stats["foods_found"] += 1
                else:
                    # Create new food node with a generated canonical_id
                    import hashlib
                    gen_id = "JOSHI_" + hashlib.md5(food_en.lower().encode()).hexdigest()[:8].upper()
                    try:
                        session.run(MERGE_FOOD, {
                            "canonical_id": gen_id,
                            "name_en": food_en,
                            "name_mr": food_mr,
                            "confidence": confidence,
                            "now": now,
                        }).single()
                        food_id_cache[cache_key] = gen_id
                        stats["foods_created"] += 1
                    except Exception as e:
                        stats["errors"].append(f"Food {food_en}: {e}")
                        print(f"  ✗ ERROR Food {food_en}: {e}")
                        continue

            food_id = food_id_cache[cache_key]

            # ── create edge ───────────────────────────────────────────────────
            edge_cypher = CREATE_EDGE.replace("{rel_type}", rel_type)
            try:
                result = session.run(edge_cypher, {
                    "condition_id"       : cond_code,
                    "food_id"            : food_id,
                    "rule_id"            : rule_id,
                    "source_doc"         : row.get("source_doc", ""),
                    "source_page"        : int(row.get("source_page") or 0),
                    "rule_strength"      : row.get("rule_strength", "absolute"),
                    "condition_qualifier": row.get("condition_qualifier") or "",
                    "meal_timing"        : row.get("meal_timing") or "any",
                    "preparation_method" : row.get("preparation_method") or "",
                    "dosha_effect"       : row.get("dosha_effect") or "unknown",
                    "guna_rationale"     : row.get("guna_rationale") or "",
                    "confidence"         : confidence,
                    "now"                : now,
                })
                result.single()
                stats["edges_created"] += 1
            except Exception as e:
                stats["errors"].append(f"Edge {rule_id}: {e}")
                print(f"  ✗ ERROR Edge {rule_id}: {e}")

            if (i + 1) % 50 == 0:
                print(f"  ... processed {i+1}/{len(rows)}")

    driver.close()

    # ── summary ───────────────────────────────────────────────────────────────
    print("\n" + "═"*60)
    print("INGESTION COMPLETE")
    print(f"  Condition nodes merged : {stats['conditions_merged']}")
    print(f"  Food nodes found       : {stats['foods_found']}")
    print(f"  Food nodes created     : {stats['foods_created']}")
    print(f"  Edges created/merged   : {stats['edges_created']}")
    print(f"  Errors                 : {len(stats['errors'])}")
    if stats["errors"]:
        print("\nErrors:")
        for e in stats["errors"][:20]:
            print(f"  {e}")
    print("═"*60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--neo4j-uri",      default="bolt://localhost:7687")
    parser.add_argument("--neo4j-user",     default="neo4j")
    parser.add_argument("--neo4j-password", default="rasacare")
    parser.add_argument("--csv",            default=str(CSV_PATH))
    parser.add_argument("--dry-run",        action="store_true")
    args = parser.parse_args()

    run(
        neo4j_uri=args.neo4j_uri,
        neo4j_user=args.neo4j_user,
        neo4j_password=args.neo4j_password,
        csv_path=Path(args.csv),
        dry_run=args.dry_run,
    )

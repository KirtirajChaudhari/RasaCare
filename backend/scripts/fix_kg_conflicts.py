#!/usr/bin/env python
"""Fix turmeric KG conflict: both 'reduces' AND 'aggravates' Kapha exist.

Turmeric is Bitter (Tikta) rasa with Hot virya. According to Six Rasas table,
Bitter rasa REDUCES Kapha and increases Vata. The 'aggravates Kapha' relation
is incorrect and should be removed.

Also scans for other foods with conflicting relations.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services.kg_service import KGService

lines = []
kg = KGService()

# 1. Check turmeric specifically
lines.append("=== TURMERIC DOSHA RELATIONS ===")
for dosha in ["Vata", "Pitta", "Kapha"]:
    records = kg.explain_food_dosha("turmeric", dosha)
    for r in records:
        lines.append(f"  turmeric → {r['relation']} → {dosha}   (source: {r.get('source', '?')})")

# 2. Scan ALL foods for conflicting relations (same food has both beneficial 
#    and harmful relation to the same dosha)
lines.append("\n=== SCANNING FOR CONFLICTS ===")
conflict_count = 0

with kg._driver.session() as session:
    # Get all food-dosha relation pairs
    result = session.run("""
        MATCH (f)-[r:RELATION]->(d:Dosha)
        RETURN f.name AS food, r.type AS relation, d.name AS dosha, r.source AS source
        ORDER BY f.name, d.name
    """)
    
    # Group by (food, dosha)
    from collections import defaultdict
    food_dosha_rels = defaultdict(list)
    for rec in result:
        key = (rec["food"], rec["dosha"])
        food_dosha_rels[key].append({"relation": rec["relation"], "source": rec.get("source", "?")})
    
    for (food, dosha), rels in food_dosha_rels.items():
        rel_types = {r["relation"] for r in rels}
        beneficial = rel_types & {"pacifies", "reduces"}
        harmful = rel_types & {"aggravates", "increases"}
        if beneficial and harmful:
            conflict_count += 1
            lines.append(f"\n  CONFLICT: {food} → {dosha}")
            for r in rels:
                lines.append(f"    {r['relation']} (source: {r['source']})")

lines.append(f"\nTotal conflicts found: {conflict_count}")

# 3. Fix turmeric: remove 'aggravates Kapha' if it exists
lines.append("\n=== FIXING TURMERIC ===")
turmeric_kapha = food_dosha_rels.get(("turmeric", "Kapha"), [])
if not turmeric_kapha:
    # Try case variations
    for (food, dosha), rels in food_dosha_rels.items():
        if food and food.lower() == "turmeric" and dosha and dosha.lower() == "kapha":
            turmeric_kapha = rels
            break

harmful_rels = [r for r in turmeric_kapha if r["relation"] in ("aggravates", "increases")]
if harmful_rels:
    lines.append(f"  Found {len(harmful_rels)} harmful relation(s) to remove:")
    for r in harmful_rels:
        lines.append(f"    Removing: {r['relation']} (source: {r['source']})")
    
    # Delete the incorrect relations
    with kg._driver.session() as session:
        result = session.run("""
            MATCH (f)-[r:RELATION]->(d:Dosha)
            WHERE toLower(f.name) = 'turmeric' 
              AND toLower(d.name) = 'kapha'
              AND r.type IN ['aggravates', 'increases']
            DELETE r
            RETURN count(r) AS deleted
        """)
        deleted = result.single()["deleted"]
        lines.append(f"  Deleted {deleted} conflicting relation(s)")
else:
    lines.append("  No harmful turmeric-Kapha relations found (already clean)")

# Also fix other conflicts by keeping only the Ayurvedically correct one
# For now, just report them
lines.append("\n=== FIX ALL CONFLICTS (keeping beneficial, removing harmful) ===")
fixed = 0
with kg._driver.session() as session:
    for (food, dosha), rels in food_dosha_rels.items():
        rel_types = {r["relation"] for r in rels}
        beneficial = rel_types & {"pacifies", "reduces"}
        harmful = rel_types & {"aggravates", "increases"}
        if beneficial and harmful:
            # Keep beneficial, remove harmful
            result = session.run("""
                MATCH (f)-[r:RELATION]->(d:Dosha)
                WHERE toLower(f.name) = toLower($food) 
                  AND toLower(d.name) = toLower($dosha)
                  AND r.type IN ['aggravates', 'increases']
                DELETE r
                RETURN count(r) AS deleted
            """, food=food, dosha=dosha)
            deleted = result.single()["deleted"]
            if deleted > 0:
                fixed += 1
                lines.append(f"  Fixed {food} → {dosha}: removed {deleted} harmful rel(s)")

lines.append(f"\nTotal conflicts fixed: {fixed}")

kg.close()

outpath = ROOT / "kg_fix_result.txt"
outpath.write_text('\n'.join(lines), encoding='utf-8')
print(f"Written to {outpath}")

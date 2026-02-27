"""Temporary script to list foods missing calories."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.models.food import Food
from sqlalchemy import or_

db = SessionLocal()
foods = db.query(Food).filter(or_(Food.calories == None, Food.calories == 0)).order_by(Food.category, Food.name).all()

total_all = db.query(Food).count()
print(f"Total foods in DB: {total_all}")
print(f"Foods missing calories: {len(foods)}")
print()

# Category breakdown
from collections import Counter
cat_counts = Counter(f.category or "N/A" for f in foods)
print("=== MISSING-CALORIES BY CATEGORY ===")
for cat, cnt in cat_counts.most_common():
    print(f"  {cat:<25} {cnt}")
print()

print(f"{'Name':<35} {'Category':<25} {'Dosha':<15}")
print("-" * 75)
for f in foods:
    dosha = str(f.dosha_effect) if f.dosha_effect else 'N/A'
    print(f"{f.name:<35} {(f.category or 'N/A'):<25} {dosha:<15}")

db.close()

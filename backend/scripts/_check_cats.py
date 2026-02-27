#!/usr/bin/env python
"""Check category assignments for meal foods"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal
from app.models.food import Food

lines = []
db = SessionLocal()
test_foods = ['Ragi', 'Parsley', 'Artichoke', 'Tofu', 'brussels sprouts',
              'Walnut', 'Green Chilli', 'garlic', 'Persimmon']

for name in test_foods:
    f = db.query(Food).filter(Food.name == name).first()
    if not f:
        f = db.query(Food).filter(Food.name.ilike(f'%{name}%')).first()
    if f:
        lines.append(f'  {f.name:25} -> category={f.category}')
    else:
        lines.append(f'  {name:25} -> NOT FOUND')

from app.services.diet.optimizer import get_category_group, CATEGORY_GROUPS
all_foods = db.query(Food).all()
group_counts = {}
for f in all_foods:
    g = get_category_group(f.category, f.name)
    group_counts[g] = group_counts.get(g, 0) + 1

lines.append('\n=== GROUP DISTRIBUTION ===')
for group, count in sorted(group_counts.items(), key=lambda x: -x[1]):
    lines.append(f'  {group:15} {count:3}')
db.close()

outpath = ROOT / "cat_check_result.txt"
outpath.write_text('\n'.join(lines), encoding='utf-8')
print(f'Written to {outpath}')

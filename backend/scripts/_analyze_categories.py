#!/usr/bin/env python
"""Analyze food categories for meal structure design"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from collections import Counter
from app.database import SessionLocal
from app.models.food import Food

db = SessionLocal()
foods = db.query(Food).all()
categories = Counter(f.category for f in foods if f.category)

print('=== FOOD CATEGORIES ===')
for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
    print(f'{cat:25} {count:3}')
print(f'\nTotal: {len(foods)} foods, {len(categories)} categories')

# Show sample foods per category
print('\n=== SAMPLES BY CATEGORY ===')
by_cat = {}
for f in foods:
    if f.category:
        by_cat.setdefault(f.category, []).append(f.name)

for cat in ['Grains', 'Vegetables', 'Fruits', 'Dairy', 'Proteins', 'Legumes', 'Spices', 'Oils', 'Nuts']:
    if cat in by_cat:
        samples = by_cat[cat][:5]
        print(f'{cat}: {", ".join(samples)}')

db.close()

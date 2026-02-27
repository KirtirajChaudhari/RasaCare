#!/usr/bin/env python
"""Check turmeric KG conflict"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal
from app.models.food import Food

db = SessionLocal()
lines = []

# Check turmeric in DB
turmerics = db.query(Food).filter(Food.name.ilike('%turmeric%')).all()
for f in turmerics:
    lines.append(f"Food: {f.name}")
    lines.append(f"  dosha_effect: {f.dosha_effect}")
    lines.append(f"  rasa: {f.rasa}")
    lines.append(f"  virya: {f.virya}")
    lines.append(f"  vipaka: {f.vipaka}")
    lines.append(f"  category: {f.category}")

# Check KG service
try:
    from app.services.kg_service import KGService
    kg = KGService()
    for dosha in ["Vata", "Pitta", "Kapha"]:
        effect = kg.get_dosha_effect("turmeric", dosha)
        lines.append(f"\nKG effect for turmeric on {dosha}: {effect}")
        effect2 = kg.get_dosha_effect("Turmeric", dosha)
        lines.append(f"KG effect for Turmeric on {dosha}: {effect2}")
except Exception as e:
    lines.append(f"\nKG error: {e}")

# Check dosha rules
from app.services.dosha_rules import DoshaRulesEngine
rules = DoshaRulesEngine()
for dosha in ["Vata", "Pitta", "Kapha"]:
    eff = rules.effect_for_food("turmeric", [dosha])
    lines.append(f"Dosha rule for turmeric + {dosha}: {eff}")

db.close()
outpath = ROOT / "turmeric_debug.txt"
outpath.write_text('\n'.join(lines), encoding='utf-8')
print(f"Written to {outpath}")

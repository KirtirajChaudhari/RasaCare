"""
verify_fixes.py — Post-fix verification: Tier 1 candidates, meal scores, confidence.
"""
import sys
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Show only diet-engine INFO logs (suppress Neo4j noise at WARNING level)
logging.basicConfig(level=logging.WARNING)
logging.getLogger("app.services.diet").setLevel(logging.INFO)

from app.database import SessionLocal
from app.models.patient import Patient
from app.services.diet import DietGenerator
from app.services.diet.generator import _balancing_rasas, _balancing_viryas
from app.services.diet.rules import _dosha_list

PATIENT_ID = "34ebc3d9-5685-4831-b2e0-61142e60e81b"

lines = []

def p(text=""):
    lines.append(text)
    print(text)

db = SessionLocal()
patient = db.query(Patient).filter(Patient.id == PATIENT_ID).first()
prakriti = (patient.prakriti or "Vata").strip().title()

p("=" * 65)
p("  POST-FIX VERIFICATION REPORT")
p("=" * 65)
p(f"  Prakriti : {prakriti}")
dominant_doshas = _dosha_list(prakriti)
p(f"  Dominant : {dominant_doshas}")
p()

# Confirm Sanskrit rasa/virya values
target_rasas = _balancing_rasas(prakriti)
target_viryas = _balancing_viryas(prakriti)
p(f"[0] RASA/VIRYA TARGETS (should be Sanskrit, lowercase)")
p(f"    Target Rasas  : {target_rasas}")
p(f"    Target Viryas : {target_viryas}")
p()

gen = DietGenerator(db)
plan = gen.generate_plan(PATIENT_ID)

for meal_key in ["breakfast", "lunch", "dinner"]:
    meal_data = plan["meals"].get(meal_key, {})
    meal_type = meal_data.get("meal_type", meal_key.title())
    p(f"{meal_type.upper()}:")
    for sc in meal_data.get("item_scores", []):
        name = sc["name"]
        group = sc.get("category_group", "?")
        total = sc["total_score"]
        rasa_flag = sc.get("taste_dosha_score", 0)
        rasa_status = "has_rasa" if rasa_flag != 0.0 else "null_rasa"
        p(f"  {name:30} group={group:12} score={total:+.4f}  ({rasa_status})")
    comp = meal_data.get("group_composition", {})
    p(f"  Composition: {comp}")
    p()

conf = plan.get("diet_confidence", 0)
level = plan.get("confidence_level", "?")
p(f"CONFIDENCE  : {conf:.4f}  level={level}")
p()

# Check for banned composite dishes (should be absent from list)
banned = {"thali", "rogan josh", "puri bhaji"}
all_names = set()
for meal_key in ("breakfast", "lunch", "dinner"):
    meal_data = plan["meals"].get(meal_key, {})
    for sc in meal_data.get("item_scores", []):
        all_names.add(sc["name"].lower())
found_banned = banned.intersection(all_names)
p(f"BANNED DISHES still present: {found_banned or 'NONE — PASS'}")

db.close()

out = ROOT / "verify_fixes_output.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print(f"\nWritten to {out}")

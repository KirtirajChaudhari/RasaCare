"""READ-ONLY: for each food in a saved plan, print its dosha-rule effect, Pathya-Apathya class and the signal
values behind its score (AUDIT.md H1).

Usage:  python backend/scripts/explain_plan_foods.py <diet_plan_id>
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

SIGNALS = ["ml_component", "dosha_rule_component", "kg_component", "taste_dosha_score",
           "nutrient_alignment_score", "pathya_component", "viruddha_risk_penalty"]


def main(plan_id: str) -> None:
    from app.database import SessionLocal
    from app.models.diet_plan import DietPlanVersion

    db = SessionLocal()
    try:
        version = (db.query(DietPlanVersion).filter(DietPlanVersion.diet_plan_id == plan_id)
                   .order_by(DietPlanVersion.created_at.asc()).first())
        if version is None:
            sys.exit(f"no versions for plan {plan_id}")
        plan = version.meal_plan or {}
        print(f"prakriti={plan.get('prakriti')} dominant={plan.get('dominant_doshas')}")
        header = ["meal", "food", "rule", "pathya", "total"] + SIGNALS
        print("\t".join(header))
        for meal, data in (plan.get("meals") or {}).items():
            for s in data.get("item_scores") or []:
                row = [meal, s.get("name"), s.get("dosha_rule_effect"), s.get("pathya_class") or "unclassified",
                       f"{s.get('total_score', 0):.3f}"] + [f"{s.get(k, 0):+.3f}" for k in SIGNALS]
                print("\t".join(str(x) for x in row))
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

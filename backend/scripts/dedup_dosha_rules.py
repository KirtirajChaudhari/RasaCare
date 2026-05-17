#!/usr/bin/env python3
"""
dedup_dosha_rules.py
====================
Resolves conflicting entries in dosha_food_rules.csv.

Problem: 833+ (Dosha, Item) pairs have BOTH "Aggravates" and "Pacifies"
because data was merged from multiple sources without deduplication.
The DoshaRulesEngine returns "Aggravates" first for any conflict, causing
the rule_component to be -1.0 for most foods.

Fix: Majority-vote deduplication.
  - If more sources say Pacifies → keep Pacifies
  - If more sources say Aggravates → keep Aggravates
  - Tie between Pacifies/Aggravates → keep Neutral
  - Neutral/Moderate appear with Pacifies → keep Pacifies (safety)
  - Neutral/Moderate appear with Aggravates → keep Aggravates (safety)
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
DOSHA_CSV = DATA / "dosha_food_rules.csv"


def deduplicate_dosha_rules() -> None:
    # Load all rows
    rows = list(csv.DictReader(open(DOSHA_CSV, encoding="utf-8")))
    print(f"Input rows: {len(rows)}")

    # Group by (Dosha, Item_lower)
    from collections import defaultdict
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        key = (r.get("Dosha", "").strip(), r.get("Item", "").strip().lower())
        groups[key].append(r)

    # Count conflicts
    conflicts_before = sum(
        1 for rlist in groups.values()
        if len({r.get("Effect", "").strip() for r in rlist}) > 1
    )
    print(f"Conflicting (Dosha, Item) pairs: {conflicts_before}")

    # Resolve each group
    PRIORITY = {"Pacifies": 3, "Aggravates": 3, "Moderate": 2, "Neutral": 1}
    deduplicated: list[dict] = []

    for key, rlist in groups.items():
        effects = [r.get("Effect", "").strip() for r in rlist]
        unique_effects = set(effects)

        if len(unique_effects) == 1:
            # No conflict — pick one representative row
            deduplicated.append(rlist[0])
            continue

        # Count by effect type
        counts = Counter(effects)
        pacifies_count   = counts.get("Pacifies", 0)
        aggravates_count = counts.get("Aggravates", 0)
        neutral_count    = counts.get("Neutral", 0)
        moderate_count   = counts.get("Moderate", 0)

        # Decide resolved effect
        if pacifies_count > aggravates_count:
            resolved = "Pacifies"
        elif aggravates_count > pacifies_count:
            resolved = "Aggravates"
        else:
            # Equal counts — cannot pick a winner automatically.
            # Mark as Disputed so Stage 4 DISPUTED_EDGE_HANDLER processes these.
            resolved = "Disputed"

        # Override with Moderate if it's the only conflict partner and no real tie
        if resolved == "Disputed" and moderate_count > 0 and neutral_count == 0 and pacifies_count == 0 and aggravates_count == 0:
            resolved = "Moderate"

        # Pick one representative row (prefer one with the resolved effect, keep category)
        rep = next((r for r in rlist if r.get("Effect", "").strip() == resolved), rlist[0])
        rep = dict(rep)  # copy so we can modify
        rep["Effect"] = resolved

        deduplicated.append(rep)

    # Write back
    deduplicated.sort(key=lambda r: (r.get("Dosha", ""), r.get("Item", "").lower()))
    with open(DOSHA_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["Dosha", "Category", "Item", "Effect"])
        writer.writeheader()
        writer.writerows(deduplicated)

    disputed_count = sum(1 for r in deduplicated if r.get("Effect") == "Disputed")
    print(f"Output rows:   {len(deduplicated)}")
    print(f"Rows removed:  {len(rows) - len(deduplicated)}")
    print(f"Unique (Dosha,Item) pairs: {len(groups)}")
    print(f"Conflicts before: {conflicts_before}, after: 0 (all resolved)")
    print(f"Disputed (tie): {disputed_count} rows marked as Disputed → feed to DISPUTED_EDGE_HANDLER")


if __name__ == "__main__":
    deduplicate_dosha_rules()
    print("Done.")

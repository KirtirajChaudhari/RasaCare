#!/usr/bin/env python
"""Quick search for millets in datasets"""
import pandas as pd
from pathlib import Path

base = Path(__file__).resolve().parent.parent.parent / "Dataset"

print("=== ABBREV Search ===")
abbrev = pd.read_csv(base / "ABBREV_csv.csv", low_memory=False)
print(f"ABBREV shape: {abbrev.shape}")
print(f"Cols: {list(abbrev.columns)[:8]}")

for term in ['millet', 'sorghum', 'quinoa', 'amaranth', 'buckwheat', 'teff', 'ragi', 'finger']:
    mask = abbrev['Shrt_Desc'].str.contains(term, case=False, na=False)
    matches = abbrev[mask]
    if len(matches) > 0:
        print(f"\n--- {term} ({len(matches)}) ---")
        for _, r in matches.head(5).iterrows():
            kcal = r.get('Energ_Kcal', 0)
            prot = r.get('Protein_(g)', 0)
            carb = r.get('Carbohydrt_(g)', 0)
            fat = r.get('Lipid_Tot_(g)', 0)
            fiber = r.get('Fiber_TD_(g)', 0)
            print(f"  {r['Shrt_Desc']}: {kcal:.0f} kcal, P:{prot:.1f}g, C:{carb:.1f}g, F:{fat:.1f}g, Fib:{fiber:.1f}g")

print("\n=== IFCT Search ===")
ifct_path = base / "smtg from kaggle" / "archive (1)" / "ifct2017_compositions.csv"
if ifct_path.exists():
    ifct = pd.read_csv(ifct_path, low_memory=False)
    print(f"IFCT shape: {ifct.shape}")
    for term in ['millet', 'bajra', 'ragi', 'jowar', 'nachni', 'kangni', 'korra', 'sama', 'kodo', 'varagu', 'naachni']:
        mask = ifct['name'].str.contains(term, case=False, na=False)
        matches = ifct[mask]
        if len(matches) > 0:
            print(f"\n--- {term} ({len(matches)}) ---")
            for _, r in matches.head(5).iterrows():
                enerc = r.get('enerc', 0)  # in kJ
                kcal = enerc / 4.184 if enerc else 0
                prot = r.get('protcnt', 0)
                carb = r.get('choavldf', 0)
                fat = r.get('fatce', 0)
                fiber = r.get('fibtg', 0)
                print(f"  {r['name']}: {kcal:.0f} kcal, P:{prot:.1f}g, C:{carb:.1f}g, F:{fat:.1f}g, Fib:{fiber:.1f}g")
else:
    print(f"IFCT not found at {ifct_path}")

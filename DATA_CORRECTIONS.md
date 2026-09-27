# Data corrections log

Branch: `fix/paper-ui-reconciliation` · 2026-09-27

**No food row has been changed.** The Supabase project was paused for the whole session, so the
live `foods` table could not be read or written. This file lists (1) the code fixes that change how
rows are used, and (2) the row corrections that are proposed, each with its source. Apply (2) only
after a human checks each value against the printed source.

## 1. Code fixes (applied)

| Commit | Change | Rows affected |
|---|---|---|
| `f5bcff4` (D1) | Whole-word name matching in `get_serving_grams`, `_dry_cooked_factor`, `get_category_group` | Any food whose name contained a table key as a substring ("Classic club sandwich"→lassi 200 g, "Wheatgrass Juice"→wheat ×0.35, "Cornflakes"→corn ×0.40, "Eggplant"→PROTEIN) |
| `23f3654` (D3) | Case-insensitive category grouping; CONDIMENT portions capped at 15 g | Every IFCT spice (stored as lowercase `spice`) was grouped OTHER and portioned 100 g; "Mango ginger" got 150 g |

## 2. Root cause of the screenshot values

The values reproduce exactly from rows of `Dataset/ayurvedic_food_dishes_dataset_large.csv`, loaded
into `foods` by `backend/scripts/load_large_food_dataset.py`. That file is **synthetic**: 2,000
rows for 271 names, each repeat with unrelated nutrients and random rasa/virya; 1,655 of 2,000
rows fail the plausibility checks (`docs/talk-audit/food_plausibility_failures.csv`).

| Screen | Source row (per 100 g) | Serving | Result |
|---|---|---|---|
| Beetroot 120 g → 392 kcal, P 40.5, C 94.5, F 22.4 | `Beetroot,327,33.73,78.83,18.64` (line 56) | 120 g | 327×1.2 = 392.4 |
| Jeera Rice 150 g → 469 kcal | `Jeera Rice,313,9.36,27.77,21.92` (line 904) | 150 g | 313×1.5 = 469.5 |
| Black Cardamom 10 g at breakfast | `Black Cardamom,331,25.09,23.33,17.69` (line 40; 7 more variants 274–555 kcal) | 10 g | portion correct; row wrong, and it was selected as a meal item |

The same file also fed `backend/data/dosha_food_rules.csv`, `ayurvedic_properties.csv` and
`pathya_apathya_rules.csv` (see H1 in AUDIT.md). Quarantining it is Decision D-11.

## 3. Proposed row corrections (not applied)

Source priority per brief: IFCT 2017 first, USDA FoodData Central second. Values below are as
transcribed in the repo (`backend/data/ifct2017_foods.csv`, `backend/data/INDB.csv`). **The repo's
IFCT transcription has broken rows** (e.g. `Egg, poultry, whole, boiled` = 3.1 kcal;
`Chicken, poultry, leg, skinless` filed under category `tuber`; oilseeds under `oil`; several blank
names — all listed in the failures CSV). Verify each value against the printed IFCT 2017 tables
before applying.

| Food (as in `foods`) | Current (synthetic) | Proposed per 100 g | Source |
|---|---|---|---|
| Beetroot | 327 / 394 / 74 / 268 kcal, P 4–34 g | 35.6 kcal, P 1.95, F 0.14, C 6.18, fibre 3.31 | IFCT 2017 F001 "Beet root" (repo file lists category `nut_seed` — wrong; IFCT group is roots & tubers) |
| Black Cardamom | 274–555 kcal, P 4–37 g | 270.6 kcal, P 6.69, F 2.8, C 52.53, fibre 23.46 | IFCT 2017 G021 "Cardamom, black" |
| Jeera Rice | 313 / 592 kcal | 135.2 kcal, P 2.47, F 3.20, C 23.61 | **Neither IFCT nor USDA.** INDB BFP134 "Cumin pulao (Jeera/Zeera pulao)" — a recipe calculation on IFCT 2017. No IFCT or USDA row for a cooked jeera-rice dish exists in the repo. Needs decision |
| Naan | 528 / 318 / 160 / 244 kcal | 286.4 kcal, P 8.05, F 4.99, C 51.75 | **Neither IFCT nor USDA.** INDB ASC142 "Naan". Needs decision |
| Rice (synthetic: 152 kcal, P 32.3, F 27.4) | — | Cannot be corrected: the row does not say raw or cooked. IFCT A015 "Rice, raw, milled" = 356.4 kcal, P 7.94, F 0.52, C 78.24; INDB ASC113 "Boiled rice" = 117.2 kcal | Needs decision on which food the row means |
| Dal Bati Churma | 148 / 281 / 454 / 446 kcal | No IFCT, USDA or INDB row in the repo | No correction possible |

## 4. Fibre

The synthetic dataset has no fibre column, so its rows carry `fiber = NULL`, which is why a day of
those foods shows ~11 g fibre. Not correctable per row without a source for each dish.

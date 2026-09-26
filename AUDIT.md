# Paper ↔ UI Reconciliation Audit

Branch: `fix/paper-ui-reconciliation` · Date: 2026-09-26

The research paper is the source of truth for every claim shown to users. The code is the
source of truth for what the system actually does. This document records, per issue, what the
code does, the root cause of each discrepancy, and the fix (or why no fix was made).

---

## Phase 0 — Recon

### Repository map

| Area | Location | Notes |
|---|---|---|
| Frontend (live) | `frontend/` (Next.js 16) | Has `vercel.json`; all recent commits land here. |
| Frontend (stale duplicate) | repo root `app/`, `components/`, `lib/` | Older copy of the frontend. Not touched by recent commits. Still contains `25k+` and `20 MCQ` copy. See Decisions needed. |
| Landing page | `frontend/app/page.tsx` | All five hardcoded stats. |
| Prakriti questionnaire | `backend/app/ml/questionnaire.py` (`QUESTIONNAIRE_SPEC`), UI `frontend/components/PrakritiQuestionnaire.tsx`, `frontend/components/features/PatientProfile.tsx` | |
| Prakriti model | `backend/models/prakriti_xgb.pkl`, `backend/app/ml/preprocessing.py`, metrics `backend/models/prakriti_metrics.json` | |
| Diet planner UI | `frontend/components/features/DietGenerator.tsx` | |
| Diet API | `POST /diet/generate/{patient_id}` → background job → `GET /diet/jobs/{id}` (`backend/app/routers/diet.py`) | Result = presenter output + ids. |
| Diet engine | `backend/app/services/diet/` — `generator.py` → `repository.py` → `rules.py` → `scorer.py` → `optimizer.py` → `presenter.py` | |
| Clinical Constraint Engine (22+6) | `backend/app/services/diet/clinical_constraints.py`, wrapper `backend/app/services/recommendation/CLINICAL_CONSTRAINT_ENGINE.py` | See Issue 6: **not called** by the live generation path. |
| Food / nutrient data | Postgres `foods` table (Supabase). Seeds: `backend/data/foods_enriched.csv`, `backend/data/ifct2017_foods.csv`, `backend/data/INDB.csv`, `backend/data/usda_food.csv`, and `Dataset/ayurvedic_food_dishes_dataset_large.csv` (loaded by `backend/scripts/load_large_food_dataset.py`). | |
| Conditions screen | `frontend/components/features/MedicalConditionsStep.tsx` ← `GET /clinical/conditions` ← `backend/app/data/conditions_registry.py` | Joshi Pathya–Apathya protocol list. |
| Safety tests (23) | `backend/app/services/recommendation/SAFETY_TEST_SUITE.py` | Baseline: 23 passed. |

### Environment limits found during recon

- **Supabase project `RasaCare` is paused (status `INACTIVE`).** The pooler returns
  `tenant/user … not found`. No live query of the `foods` table, herb count, or patients was
  possible. Restoring the project is an external action and was not done without approval.
- Because of this, the app could not be run end-to-end, so no plan could be generated for a
  demo patient.

### Paper cross-check

The research paper that the pinned facts come from is **not in the repo**. The only paper
document found is `Ref for review/paper/Review data.docx` (a review paper,
"RasaCare: A Review of AI-Driven Ayurvedic Diet Management Systems"). Its RasaCare section
contradicts several pinned facts:

| Pinned fact | Review paper says | Code says |
|---|---|---|
| Prakriti 85.6% holdout, 86.74% 5-fold CV | "87.9% accuracy (CV mean: 86.7%)" | `prakriti_metrics.json`: accuracy 0.856, CV mean 0.8674 — **matches pinned** |
| 25-item questionnaire | "20-question clinical questionnaire" (rule-based scorer); 25 categorical model features | 20 questions in `QUESTIONNAIRE_SPEC`; model takes 25 raw features |
| 7 signals: ML 0.48, Dosha 0.12, KG 0.10, Taste 0.08, Nutrient 0.08, Pathya 0.08, Viruddha 0.06 | 6 signals: Dosha 0.25, Taste 0.12, KG 0.22, Nutrient 0.18, Viruddha 0.10, Pathya 0.13 (no ML) | `scorer._DEFAULT_WEIGHTS` and `config.py` defaults — **match pinned** |
| KG: 6 relation types, 4,882 relationships | "four relation types — aggravates, pacifies, increases, and reduces" | not checked live (Neo4j/Aura not queried) |

The paper was not edited.

### Repo-wide grep for stale statistics

Search terms: `89.1`, `clinical accuracy`, `700`, `25k`, `25,000`, `10 clinical`, `20 MCQ`,
`20 questions`, plus other statistics in UI copy.

| Hit | File | Status |
|---|---|---|
| `89.1%` ×6, `Overall Clinical Accuracy`, `700` herbs ×3, `741` recipes ×3, `10` conditions ×3, `25k+` KG triples | `frontend/app/page.tsx` | Fixed (Issue 1) |
| `Prakriti Assessment (20 MCQs)` | `frontend/components/features/PatientProfile.tsx:237` | Left as is — matches code (Issue 2) |
| `All 20 questions answered.` | `frontend/components/PrakritiQuestionnaire.tsx:94` | Left as is — matches code (Issue 2) |
| `25k+` and `20 MCQs` | root `app/page.tsx`, root `components/…` (stale duplicate) | Not touched — Decisions needed |
| `700.0` | `clinical_constraints.py:616`, `CONTRAINDICATION_ENGINE.py:484` | Phosphorus caps (mg), not a UI statistic |
| `700` | CSS `font-weight: 700`, `width: 700` | Not statistics |

---

## Issue 1 — Landing page contradicts the paper

**Code:** `frontend/app/page.tsx` hardcoded `89.1% Overall Clinical Accuracy`, `700 Herbs`,
`741 Ayurvedic Recipes`, `10 Clinical Conditions`, `25k+ Knowledge Graph Triples`, and repeated
them in four body-copy strings.

**Fix:** new module `frontend/lib/paperFacts.ts` holds the pinned facts and the formatted
labels. The landing page imports from it. The claims now read:
"87.88% diet-plan agreement (internal evaluation)", "12,543 herbs",
"22 medical + 6 surgical constraint handlers", "4,882 knowledge-graph relationships".
The "741 recipes" claim is not a paper fact, so it was removed rather than kept as a hardcoded
number. The phrase "clinical accuracy" no longer appears.

**Live-count comparison:** not possible — Supabase is paused and Neo4j was not reachable from
this session. Logged under Decisions needed.

**Test:** `frontend/tests/paperFacts.test.ts` — pins the constant values and scans
`frontend/app`, `frontend/components`, `frontend/lib` for the banned strings.

## Issue 2 — "20 MCQs" vs paper's 25 items

**Code facts:**
- `QUESTIONNAIRE_SPEC` defines **20** questions.
- The model (`prakriti_xgb.pkl`) takes **25** raw categorical features (`MODEL_FEATURES`),
  + 4 engineered = **29**, one-hot → **79** transformed features. So `25 → 29 → 79` is correct.
- The 20 questions set only 17 of the 25 model features via `feature_overrides`. The other 8
  (`dreams`, `memory`, `mood`, `nails`, `nature`, `pace_of_performing_work`,
  `size_and_color_of_the_teeth`, `social_relations`) are imputed.

**Decision:** code has 20, so no copy or code was changed. "25 items" in the paper can only be
true of the model's feature count, not of the questionnaire the user answers. Logged.

## Issue 3 — Diet-planner screen contradicts itself

### 3a — Viruddha warning shown, but "violations 0" and "Viruddha Safety 100%"

**Root cause:** `presenter.py` builds the rendered list `viruddha_warnings` from three warning
types (`viruddha_pair`, `virya_conflict`, `honey_heat`), but the counter
`warning_summary.viruddha_violations` counted only `viruddha_pair`. A Hot+Cold virya conflict
(`virya_conflict`, severity `medium`) was therefore rendered but not counted.

`Viruddha Safety` is a different quantity: a Diet Confidence factor computed only from
incompatible-pair penalties (`intrinsic_risk_penalty` + `pairwise_viruddha_penalty`). Virya
conflicts never enter it. It is a score, not a count, and it is not changed.

**Fix:** one constant, `VIRUDDHA_WARNING_TYPES`, now drives both the rendered list and the
counter. The summary also reports the count per severity, and the UI shows
e.g. "0 high · 1 medium" instead of a flat 0. "Viruddha Safety" is relabelled
"Viruddha pair safety" with a tooltip saying it scores incompatible pairs only.

### 3b — KG warning renders "Jeera Rice —" with empty body while "KG conflicts 0"

**Root cause (two parts):**
1. Field mismatch. The UI rendered `{w.food} — {w.relation} {w.dosha}` and `{w.explanation}`.
   The presenter's warning dict has only `type, severity, message, food, is_overrideable`, so
   `relation`, `dosha` and `explanation` were always `undefined`. The backend message
   (`"'Jeera Rice' pacifies Vata (source: …)"`) was never displayed. The severity icon also
   compared against `"CRITICAL"`/`"WARNING"`, but severities are lowercase `high/medium/low`.
2. Counter mismatch. `kg_warnings` contains both `kg_conflict` (aggravates/increases) and
   `kg_info` (pacifies/reduces). The counter counted only `kg_conflict`, so informational KG
   items rendered as warnings while the summary said 0.

KG soft-fail was silent: when Neo4j is unreachable, `KGRuleEngine.get_warnings` returned `[]`
and the KG signal contributed 0 with no indication.

**Fix:** the UI renders `message` (always set at source). The summary reports
`kg_conflicts` and `kg_info` from the same filter as the list. `KGRuleEngine.get_warnings`
now returns one `kg_unavailable` warning ("KG unavailable — signal skipped") when the KG is down
or the query fails. `_warning_to_dict` guarantees a non-empty message.

### 3c — Diet Confidence 79% vs Composite Avg 47%

These measure different things. Neither number was changed.

**Per-food composite** (`scorer.FoodScorer.score`), range ≈ −1…+1 plus boost:

```
composite = ( 0.12·dosha_rule + 0.08·taste_dosha + 0.10·kg + 0.08·nutrient
            + 0.06·viruddha   + 0.08·pathya      + 0.48·ml )
            × max(0.75, metadata_penalty_factor)
            + pathya_boost
```

**Composite Avg** (`compute_plan_confidence`): arithmetic mean of `composite` over the
selected foods, raw (not normalised). The UI multiplied it by 100 and printed "47%", which
made a raw score look like a percentage.

**Diet Confidence** (`compute_plan_confidence`):

```
confidence = clamp( 0.35·(composite_avg + 1)/2
                  + 0.25·(kg_avg + 1)/2
                  + 0.15·viruddha_safety
                  + 0.15·calorie_adequacy
                  + 0.10·balance , 0, 1 )
```

then capped at 0.49 if the calorie gate fails (`generator.py`). The UI additionally scales it
by (current items / generated items) after the doctor removes items (`liveConfidence`).

So Composite Avg 0.47 contributes 0.35 × 0.735 = 0.257; the other four factors supply the rest.

**Fix:** labels and tooltips only. Composite Avg is shown as a raw score ("0.47 on −1…+1"),
Diet Confidence keeps its %, and each has a one-line definition tooltip.

## Issue 4 — Implausible nutrient values

**Root cause: bad source data, not a scaling bug.** The three examples are rows loaded from
`Dataset/ayurvedic_food_dishes_dataset_large.csv` by `backend/scripts/load_large_food_dataset.py`:

| Screen | Source row (per 100 g) | Serving | Reproduces |
|---|---|---|---|
| Beetroot 120 g → 392 kcal, 40.5 g protein | `Beetroot,327,33.73,78.83,18.64` | VEGETABLE 120 g | 327×1.2 = 392.4; 33.73×1.2 = 40.5 ✓ |
| Jeera Rice 150 g → 469 kcal | `Jeera Rice,313,9.36,27.77,21.92` | `"rice"` 150 g | 313×1.5 = 469.5 ✓ |

That CSV is not a real food composition table: 2,000 rows for only 271 distinct names, the
same food repeated with unrelated values (Beetroot appears as 327, 394, 74 and 268 kcal, and
with 30–34 g protein), random rasa/virya per row, and **1,581 of 2,000 rows (79%) fail the
Atwater ±15% check**. It also fed `dosha_food_rules.csv`, `ayurvedic_properties.csv` and
`pathya_apathya_rules.csv`.

Checks against the other suspected causes:
- Portion scaling applied twice: no. `effective = per100g × serving_g/100 × dry_factor × quantity_scale`, applied once in `presenter._build_item_score_dict`.
- kJ stored as kcal: no — INDB loader reads `energy_kcal`.
- Raw vs cooked: the rice row is dish-level synthetic data, not a raw-grain row.
- **Spice/garnish scaled like staples: yes, a real bug, separate from the three examples.**
  `get_serving_grams` and `_dry_cooked_factor` used raw substring matching, so
  `"Classic club sandwich"` matched `lassi` (200 g), `"Cucumber raita (Kheere ka raita)"`
  matched `kheer`, `"Wheatgrass Juice"` got wheat's 0.35 dry factor, `"Cornflakes"` got corn's
  0.40, `"Eggplant"` matched `egg`.

**Fix:** word-boundary matching (optional plural `s`/`es`) in both lookups. Data rows were **not**
changed in the DB — the DB is paused. Proposed corrections with IFCT 2017 citations are in
`DATA_CORRECTIONS.md`; the rest need a decision.

**Tests:** `backend/tests/test_food_plausibility.py` — Atwater ±15%, per-category kcal/100 g
bounds, protein ≤ 100 g/100 g. Runs over the live `foods` table when the DB is reachable
(skipped while paused), and over the seed CSV offline (strict `xfail` that prints every failing
row). Plus tests for the serving-size collision fix.

## Issue 5 — Per-signal explanation

**Code:** the presenter already returns the raw value of all 7 signals per food
(`dosha_rule_component`, `taste_dosha_score`, `kg_component`, `nutrient_alignment_score`,
`viruddha_risk_penalty`, `pathya_component`, `ml_component`) and `base_composite_score`.
It does not return the weights.

**Contradiction with the paper (stopped here):** the paper says composite = the 7 weighted
signals, with age and season modulation applied afterwards. The code differs in three ways:
1. After the weighted sum, the code multiplies by a metadata-completeness factor
   (`max(0.75, 1 − 0.05/0.08/0.15)`) that is not in Table II.
2. It then adds `pathya_boost` (0–0.3) from the clinical Pathya engine, not in Table II.
3. Age and season modulation are not applied afterwards. They are applied **inside** the
   taste–dosha signal (`_taste_dosha_score`, 30% age / 20% season sub-weights).

So a breakdown whose 7 contributions sum to the displayed composite cannot be built without
either hiding these terms or showing terms the paper does not describe. Per the rules, no
breakdown was built. Logged under Decisions needed.

**Fix done:** the five-item summary is renamed "Plan checks (Diet Confidence factors)" so it
cannot be read as Table II.

## Issue 6 — Clinical-constraint engine not visible

**Code:**
- Handler counts match the paper: 22 medical handlers (`_h_*`) mapped from 33 condition codes,
  6 surgical handlers (`_s_*`) mapped from 8 surgery codes (`clinical_constraints.py`).
- **The live generation path does not run this engine.** `DietGenerator.generate_plan` uses
  the wrapper only for `get_patient_conditions`, `is_food_apathya` (Joshi CSV rules) and
  `get_pathya_boost`. `ClinicalConstraintEngine.apply()` / legacy `evaluate()` — which applies
  the CKD protein cap, allergen and restriction exclusions — is only called inside
  `RecommendationPipeline`, which the `/diet/generate` endpoint does not use. The 23 safety
  tests exercise `RecommendationPipeline`, not the path the UI calls.
- Allergy exclusion in the live path is `f.name in allergy_set`: exact, case-sensitive,
  no aliases. An allergy entered as "peanut" does not exclude "Peanut" or "Peanut Oil".
  Tier-3 fallback can return all foods with "allergies overridden".
- The response reports only counts (`apathya_blocked_by_filter`, `kg_vetoed`), not which foods
  were excluded or why.

This contradicts the paper fact "the Clinical Constraint Engine is a pre-filter that runs before
scoring". Per the rules, no engine wiring was added. Logged under Decisions needed.

**Fix done:** Conditions screen relabelled "Pathya–Apathya protocols" with a note that these are
the Joshi protocol conditions, not the medical constraint engine's condition codes.

**Not built:** "Excluded by clinical constraints" panel (the response carries no per-food
reasons). Demo patient fixture with CKD + allergy added at
`backend/tests/fixtures/demo_patient_ckd_peanut.json` and used in a test that shows the engine
itself excludes and caps correctly when called — but it cannot be shown in the UI until the
engine is wired into `/diet/generate`.

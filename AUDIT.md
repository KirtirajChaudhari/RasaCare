# Paper ↔ UI Reconciliation Audit (conference-talk pass)

Branch: `fix/paper-ui-reconciliation` · Audit date: 2026-09-27

- **Paper (source of truth for claims):** "RasaCare: A Neuro-Symbolic Clinical Decision-Support
  System for Constitution-Aware Ayurvedic Diet Recommendation", IEEE ICCCMLA 2026 camera-ready.
  `docs/talk-audit/` did not exist; the accepted PDF was copied from
  `PAPERS (Review & Research)/…/FINALLYYYYYYY ACCEPTED AND SUBMITTED/RasaCare_IEEE-ICCCMLA-2026.pdf`
  to `docs/talk-audit/paper.pdf`.
- **Screenshots PDF:** not found anywhere on disk. Every issue below was traced from its
  description in the brief plus the code, not from the images.
- **Code (source of truth for behaviour):** live frontend is `frontend/` (has `vercel.json`).
  The repo-root `app/ components/ lib/` tree is a stale May-2026 duplicate that still says
  `25k+` and `20 MCQs`; it is not deployed and was not edited (Decision D-1).

Earlier commits on this branch (`070a842`, `beaf389`, `79b400d`) used ad-hoc IDs (#1, #3).
This document supersedes that version and uses the brief's IDs. Their changes are mapped below.

## Environment limits (affect every "live" item)

| Resource | State on 2026-09-27 | Effect |
|---|---|---|
| Supabase project `RasaCare` (`ldndwwxvosazvejqiufw`) | `INACTIVE` (paused); SQL returns connection timeout | No live food/herb/recipe/patient queries, no seed run, no local end-to-end run |
| Neo4j Aura `3e7eba3f.databases.neo4j.io` | DNS does not resolve (instance paused or deleted) | No Cypher counts; KG breakdown not verified live |

Restoring either is an outward-facing action on the owner's cloud accounts; it was not done.
Everything that needs them is written so it runs as soon as they are back (see "How to finish").

## Phase 0 — code map

| Area | Files |
|---|---|
| Landing page | `frontend/app/page.tsx`, facts `frontend/lib/paperFacts.ts` |
| Auth screens | `frontend/app/(auth)/login/page.tsx`, `frontend/app/(auth)/register/page.tsx`, `frontend/contexts/AuthContext.tsx`, `backend/app/routers/auth.py` |
| Prakriti flow | UI `frontend/components/features/PatientProfile.tsx`, `frontend/components/PrakritiQuestionnaire.tsx`, `frontend/utils/doshaScoring.ts`; API `POST /ml/prakriti-predict-questionnaire` → `backend/app/services/prakriti_service.py` → `backend/app/ml/questionnaire.py`, `backend/app/ml/inference.py` |
| Conditions step | `frontend/components/features/MedicalConditionsStep.tsx` ← `GET /clinical/conditions` ← `backend/app/data/conditions_registry.py` |
| Diet planner | `frontend/components/features/DietGenerator.tsx`, `frontend/lib/warnings.ts`; API `POST /diet/generate/{id}` → job → `GET /diet/jobs/{id}` (`backend/app/routers/diet.py`) |
| Diet engine | `backend/app/services/diet/{generator,repository,rules,scorer,optimizer,presenter}.py` |
| 22+6 constraint engine | `backend/app/services/diet/clinical_constraints.py`, `backend/app/services/recommendation/{CLINICAL_CONSTRAINT_ENGINE,RECOMMENDATION_PIPELINE}.py` |
| PDF | `backend/app/services/pdf_service.py`, `POST /diet/utils/generate-pdf` |
| Patient portal | `frontend/components/patient/{DietChartPage,MyPrescriptions}.tsx` |
| Herbs & recipes | `frontend/components/features/HerbsExplorer.tsx`, `backend/app/models/{herb,recipe}.py`, `backend/scripts/{load_herbs,seed_recipes}.py` |
| Audit logs | `frontend/app/doctor/audit/page.tsx`, `backend/app/services/audit_service.py` |
| Patients list | `frontend/components/features/PatientList.tsx`, `backend/app/routers/patients.py` |
| Response schema | `backend/app/services/diet/presenter.py` (`build_plan_response`) + `disclaimer`, ids added in `routers/diet.py::_run_diet_generation` |

### Grep for stale claims

Terms: `89.1 | clinical accuracy | 700 | 25k | triples | "10" near condition | 20 MCQ | End-to-end | fully based on | Your practitioner`.

| Hit | File | Disposition |
|---|---|---|
| `89.1%`, `Overall Clinical Accuracy`, `700`, `741`, `10 Clinical Conditions`, `25k+` | `frontend/app/page.tsx` | Removed in `beaf389`; relabelled again in A1 |
| `End-to-end encrypted` | `frontend/app/(auth)/login/page.tsx:183`, `register/page.tsx:276` | A2 |
| `fully based on stored patient prakriti and KG clinical rules` | `DietGenerator.tsx:569` | A4 |
| `Prakriti Assessment (20 MCQs)`, `All 20 questions answered.` | `PatientProfile.tsx:171`, `PrakritiQuestionnaire.tsx:94` | B1 — true to code, kept; logged |
| `Your practitioner` | `frontend/components/patient/DietChartPage.tsx:111,287` | F2 (line 287 is an empty-state sentence, not a name slot — kept) |
| `25k+`, `20 MCQs` | repo-root `app/page.tsx`, `components/…` | stale duplicate, D-1 |
| `triples` | `backend/scripts/load_ayurkosh_neo4j.py` variable names | not UI |
| `700` | `clinical_constraints.py:616` phosphorus cap (mg); Tailwind `-700` classes | not statistics |
| `End-to-end` | `e2e_test.py`, `backend/test_diet_api.py` docstrings | not UI |

### Knowledge graph counts

Live Cypher could not run (Aura unreachable). The read-only script is committed as
`backend/scripts/kg_label_counts.py` (READ session, counts per label and per relationship type,
and the label-sum vs total check). Offline evidence for the 699-node gap:

- Paper breakdown 10,483 + 12,543 + 13 + 9 + 6 + 3 = **23,057**; paper total 23,756; gap **699**.
- The herb library (`herb-database-main/herb.json`) has 704 rows and **699 unique names**, i.e. the
  Postgres `herbs` table the Herbs tab lists.
- `backend/kg/term_loader.py` reads that `herbs` table and emits `subject_type="Herb"` triples
  (`source_document="DB:herbs.pacify"/"DB:herbs.aggravate"`), which `backend/kg/neo4j_writer.py`
  writes as `Entity` nodes. The 12,543 "herbs" come from the AyurKosh loader
  (`backend/scripts/load_ayurkosh_neo4j.py`).
- **Most likely:** the 699 library herbs exist as a second herb population that the paper's
  breakdown omits. **Not confirmed** — run `kg_label_counts.py` when Aura is back.
- The paper's "9 condition-specific templates" are `DietTemplate` nodes built from
  `backend/data/dosha_diet_templates.csv`: 9 rows = 3 doshas × 3 meals (`HAS_TEMPLATE` from
  `Dosha`, `backend/scripts/sync_dosha_rules.py`). They are dosha-meal templates, not condition
  templates (erratum E-6).

---

## A. Claims and copy

### A1 — Landing page statistics
- **Code before:** hardcoded `89.1% Overall Clinical Accuracy`, `700`, `741`, `10`, `25k+`.
  `beaf389` moved figures into `lib/paperFacts.ts` but its labels still drifted: "12,543 Herbs in
  Corpus" (that is the KG herb-node count, not the library), "plan agreement" (the paper says
  accuracy), and "screened by 22 medical + 6 surgical constraint handlers" (false in the live
  path, see E2). "12,543-herb knowledge base … generates the personalised plan" is also false —
  the planner scores foods, not herbs.
- **Root cause:** no rule for where a number may come from; copy was edited by hand.
- **Fix:** `paperFacts.ts` holds paper figures and the only formatted labels. Live counts
  (herbs, recipes) come from new public `GET /stats/counts` and show "—" until loaded — no
  fallback number. Labels follow the brief, including "22 + 6 constraint handlers" (true: the
  handlers exist). The false "screened by 22+6 handlers" sentence is removed (D-4). README's 88%,
  "~87%", "~98%", "2,238 triples" and "23K+" were corrected to paper figures. Below-the-fold
  sections checked: Signals, Platform, Stack, Capabilities, Process (`#workflow`), Portals,
  Evidence, Trust. "15-minute inactivity timeout" verified (`AuthContext.tsx`: 14 min + 1 min
  warning). "after the practitioner has approved the plan" and "suitable for review before
  patients receive the final chart" are false (D-6) and were reworded to what the code does.
- **Test:** `frontend/tests/paperFacts.test.ts` scans `app/ components/ lib/` for banned strings and
  for any numeric statistic outside `paperFacts.ts`.

### A2 — Auth screens
- **Code:** both portals print "End-to-end encrypted". Transport is TLS (HTTPS REST, Bolt+s);
  there is no end-to-end encryption. hCaptcha: `register/page.tsx` renders `<HCaptcha>` and
  passes `captcha_token` to `supabase.auth.signUp`. `login/page.tsx` calls
  `signInWithPassword` with **no captcha token** and renders no widget. The paper says hCaptcha
  gates "registration and login".
- **Fix:** "Encrypted in transit (TLS) · HIPAA-aligned" on both. "Supabase RLS" removed from the
  register footer (not verifiable while the DB is paused — D-3). Login captcha **not added**
  (D-2). Whether Supabase enforces the register token server-side is a dashboard setting that
  could not be checked.
- **Test:** banned-string scan includes `End-to-end encrypted`.

### A3 — Doctor registration copy
- **Real behaviour:** doctors self-register on `/register` (Supabase `signUp` with
  `role: "doctor"` in user metadata). `POST /auth/login/supabase` upserts the user with the role
  taken from the request body or token metadata. There is **no approval state** anywhere
  (`User` has no status/approved column; no admin route). Sign-in works as soon as Supabase
  returns a session.
- **Security note (D-5):** the role is client-asserted, so any registrant can obtain a DOCTOR
  token. Reported, not changed.
- **Fix:** every doctor message — login hint, both "How it works — Doctor" panels, register
  hints — now says doctors register themselves and there is no admin approval step.
- **Test:** `frontend/tests/authCopy.test.ts` bans "onboarded by the clinic admin",
  "Admin onboards", "may review new doctor accounts".

### A4 — Diet-planner pipeline sentence
- **Fix:** "Generation runs from the stored Prakriti: Pathya–Apathya pre-filter → dosha,
  Viruddha, Pathya and KG rule engines → 7-signal composite score (ML 48%) → meal assembly."
  The sentence names the Pathya–Apathya filter, not the 22+6 engine, because that is what the
  live path runs (E2).

### A5 — Conditions step
- **What the 9 are:** `conditions_registry.py` has 13 codes (paper's "13 conditions"):
  GENERAL, VATA, PITTA, KAPHA, PRAMEHA, AMAVATA, VATAVYADHI, ARTAVADOSHA, TVCHAROGA,
  KESHAVYADHI, ARSHA, SHWASAROGA, PEDIATRIC. The step hides GENERAL (auto-applied) and the
  `prakriti` category, leaving **9**: the 8 Joshi disease protocols + PEDIATRIC. They are
  Pathya–Apathya protocol codes, not the 33 medical codes, and not the KG's 9 templates.
- **Fix:** titled "Pathya–Apathya protocols" with a note saying so.

### A6 — Herbs Library
- `herbs` table (`backend/app/models/herb.py`) has **no category field** (name, rasa, guna, virya,
  vipaka, pacify, aggravate, tridosha, prabhav). Recipes have `recipe_type`, herbs do not.
- **Fix:** no category invented. Tab renamed "Herbs & Formulations" with a note that entries are
  not categorised in the source data. Nothing deleted.

## B. Prakriti flow

### B1 — 20 vs 25 questions
- `QUESTIONNAIRE_SPEC` defines **20** questions; the UI asks 20.
- The endpoint receives 20 answers. `questionnaire_to_model_features` maps them onto the model's
  **25** raw features: answers set 17 features; the other **8** are filled with **fixed
  constants**, not missing values — `nails="Pinkish"`, `size_and_color_of_the_teeth=
  "Medium,Yellowish"`, `pace_of_performing_work="Medium"`, `memory="Good Memory"`,
  `mood="Changes Slowly"`, `nature="Forgiving,Grateful"`, `dreams="Water"`,
  `social_relations="Ambivert"` (and `color_of_hair="Brown"` when Q5 does not set it).
  `body_temperature` is left missing when Q7 option 1 is chosen and is filled by the pipeline's
  `SimpleImputer(most_frequent)`. Pinned by `backend/tests/test_questionnaire_mapping.py`.
- **Decision:** copy left at 20 (it is true). Logged (D-7, erratum E-2).

### B2 — Live tally vs model output
- The VATA/PITTA/KAPHA SCORE boxes are `computeDoshaScores` in `utils/doshaScoring.ts`: a
  frontend count of answers per dosha. **Heuristic, not model output.**
- Submission does call XGBoost (`inference.predict_prakriti`, calibrated `predict_proba`,
  secondary class when p₂ ≥ 0.30 and gap ≤ 0.20). **But** `prakriti_service._reconcile`
  overrides the model whenever one dosha has ≥ 55% of the tally votes, and then returns the
  **tally share** as `confidence_score`. The results step printed that as "confidence N%".
- The API does return `probabilities` (calibrated, per class) and `ml_raw_prediction`.
- **Fix (display only):** tally relabelled "Questionnaire tally (not model output)". Results step
  shows the model's calibrated probability per dosha, the model's own top class, the secondary
  (Dvandvaja) class when returned, which source decided, and labels the headline number as
  "tally share" when the rule tally decided. The override itself is clinical/model logic — not
  changed (D-8).
- **Test:** `frontend/tests/prakritiDisplay.test.ts`.

## C. Diet planner consistency

### C1 — Viruddha counters
- **Root cause (fixed in `79b400d`):** list used 3 warning types, counter used 1.
- **Remaining here:** the virya-conflict message did not name the foods
  ("Meal contains foods with opposing potency (Hot + Cold virya)"). Now names them:
  "… Hot: A, B; Cold: C". Severity: no blocking/advisory concept exists in the engine (nothing
  blocks a plan), so the counter shows real severities ("0 high · 1 medium").
- "Viruddha Safety 100%" is a pair-penalty score, relabelled "Viruddha pair safety" with a
  tooltip (`79b400d`).
- **Test:** `backend/tests/test_plan_warnings.py::test_virya_conflict_names_foods`.

### C2 — Empty "Jeera Rice —" KG warning
- **Root cause (fixed in `79b400d`):** UI read `relation/dosha/explanation`, which the presenter
  never sends; `message` was dropped.
- **Remaining here:** info items (`kg_info`, "pacifies") were still rendered in an orange
  warning box with an override checkbox, and repeated under "Clinical Observations". Now:
  conflicts (with override + rationale), info (neutral, no override) and "KG unavailable" are
  separate; Clinical Observations lists only types not rendered elsewhere.
- **Provenance:** the text comes from Neo4j (`KGService.explain_food_dosha`); "source:
  dosha_food_rules_v2" is the edge's `source` property — the edge was loaded into Neo4j from
  `backend/data/dosha_food_rules_v2.csv`. It is KG at runtime, CSV by provenance. UI now reads
  "KG edge · source: dosha_food_rules_v2".
- **Test:** `frontend/tests/warnings.test.ts` (routing), backend empty-message test (`79b400d`).

### C3 — Diet Confidence 79% vs Composite Avg 47%
- **Implemented Diet Confidence** (`scorer.compute_plan_confidence`):
  `0.35·(composite_avg+1)/2 + 0.25·(kg_avg+1)/2 + 0.15·viruddha_safety + 0.15·calorie_adequacy
  + 0.10·balance`, clamped 0–1, capped 0.49 if the calorie gate fails, and scaled in the UI by
  remaining/generated items.
- **Paper Eq. 4:** `C(meal) = (1/|M|) Σ S(f)·α(age)·β(month)`.
- **Mismatch:** there is no per-meal confidence; α and β are not multipliers. Age and season
  enter only inside the taste–dosha signal (`_taste_dosha_score`) as 0.3/0.2 sub-weights for
  the phase/season dosha when it is not already dominant. The numeric 1.5/1.2/1.3 weights in
  `_AGE_DOSHA_PHASE` / `_SEASON_DOSHA` are **never read**. For a 47-year-old in June: age phase
  Pitta (30–60), season Grishma → Pitta; if Pitta is already dominant, both contribute 0.
- **Decision:** no formula changed (D-9, erratum E-3). Tooltips carry both definitions.

### C4 — "KG Score 5%"
- It is `kg_avg`: the mean KG signal value of the selected foods, raw −1…+1
  (`kg_component = clamp((kg_score + aggravation_penalty)/3)`), shown ×100 as a percentage.
  When the KG is down every value is 0 → the old UI showed "50%" bar / "0%".
- **Fix:** "KG signal mean (raw −1…+1)" and "unavailable — signal skipped" when
  `warning_summary.kg_unavailable` is true.

### C5 — Seven-signal decomposition
- API returns all 7 raw signals per food (`dosha_rule_component`, `taste_dosha_score`,
  `kg_component`, `nutrient_alignment_score`, `viruddha_risk_penalty`, `pathya_component`,
  `ml_component`) but **not** the weights, the metadata-completeness factor, or `pathya_boost`.
- The code's composite is `(Σ wᵢSᵢ) × max(0.75, metadata_factor) + pathya_boost`; the displayed
  per-food "score" additionally adds `template_bonus + pairwise_viruddha_penalty`. Paper Eq. 3
  has only Σ wᵢSᵢ, with α/β afterwards.
- A breakdown that sums to the displayed score needs terms the paper does not have. Per rule 2,
  **no decomposition view was built** (D-10). The 5-item block is renamed "Plan checks".

## D. Nutrient data

### D1 — Root cause
| Suspected cause | Result |
|---|---|
| per-100 g × grams applied twice | No. `presenter._build_item_score_dict`: `per100g × serving_g/100 × dry_factor × quantity_scale`, once |
| raw vs cooked | Not the cause for these rows — they are dish-level rows, not raw grain |
| composite dish rows by name | **Yes, but the rows themselves are fake.** `Dataset/ayurvedic_food_dishes_dataset_large.csv` (loaded by `backend/scripts/load_large_food_dataset.py`) has 2,000 rows for 271 names with unrelated values per repeat: Beetroot 327/394/74/268 kcal with 4–34 g protein; Rice 152 kcal with 32 g protein and 27 g fat; Naan "Tikta, Shita". 120 g × 327 = 392 kcal, P 40.5 reproduces the screen |
| condiment portioned like a staple | **Yes, a code bug.** The IFCT loader stores lowercase categories (`spice`); `CATEGORY_GROUPS` compared case-sensitively (`Spice`), so every IFCT spice fell to OTHER at 100 g. "Mango ginger" matched `mango` → 150 g. Black Cardamom in the screenshot (synthetic row, keyword-grouped as CONDIMENT) was already 10 g; its row is wrong (331 kcal, 25 g protein vs IFCT 270.6 / 6.69) and it was selected as a meal item (optimizer selection — out of scope) |
| kJ stored as kcal | No — loaders read `energy_kcal` |
| **substring name matching** | **Yes, a code bug.** `get_serving_grams` / `_dry_cooked_factor` matched substrings: "Classic club sandwich" → `lassi` 200 g, "Cucumber raita (Kheere ka raita)" → `kheer`, "Wheatgrass Juice" → wheat dry factor 0.35, "Cornflakes" → corn 0.40 |
- **Fix:** whole-word matching for serving, dry-factor and role lookups (`f5bcff4`);
  case-insensitive category grouping and a 15 g CONDIMENT cap (`23f3654`). Data rows: see
  DATA_CORRECTIONS.md (DB paused, nothing written). The repo's IFCT transcription itself has broken
  rows (boiled egg 3.1 kcal, chicken filed as `tuber`) — D-13.
- **Test:** `backend/tests/test_serving_lookup.py`.

### D2 — Totals
- Aggregation is correct: meal `effective_calories` = Σ item `effective_calories`; day =
  Σ meals (`presenter._format_meal`, `_nutritional_summary`). The Atwater gap (503 vs ≈562,
  1,838 vs ≈2,247) comes from **item rows whose kcal disagrees with their own macros** (D1).
  Fibre 11 g/day: the synthetic dataset has no fibre column → `fiber` is NULL for those rows.
- **Fix:** none to aggregation (it is right). Each item and total now carries an Atwater check
  in the response (`atwater_kcal`, `atwater_ok`) and the planner flags rows outside ±15% —
  display only. **Test:** `backend/tests/test_plan_totals.py`.

### D3 — Plausibility test
- `backend/tests/test_food_plausibility.py`: Atwater ±15%, per-category kcal/100 g bounds,
  protein ≤ 100 g/100 g, condiments ≤ 15 g portion. Runs on every seed file that feeds `foods`
  (IFCT 2017, INDB, `foods_enriched.csv`, the synthetic dataset); live `foods` table when
  reachable. Failing rows: `docs/talk-audit/food_plausibility_failures.csv` (regenerate with
  `python backend/scripts/food_plausibility_report.py`).

## E. Clinical workflow

### E1 — Onboarding (two paths)
1. **Patient self-registers** (`/register`, patient role) → gets an RC code → doctor links it
   (`CreatePatientModal.tsx` "Link patient via RC code", button label "Add Patient").
2. There is **no doctor-side "register a new patient" form**: "Add Patient" opens the RC-code
   link modal. `POST /patients` marks `user_id` optional in its schema, but `patients.user_id` is
   NOT NULL, so a patient without an account cannot be created.
- The paper's "a physician registers a patient" does not match (erratum E-4).

### E2 — Clinical-constraint inputs (most important finding)
- **The live `/diet/generate` path never runs the 22+6 engine.** `DietGenerator.generate_plan`
  uses `CLINICAL_CONSTRAINT_ENGINE` only for `get_patient_conditions`, `is_food_apathya` (Joshi
  Pathya–Apathya CSV) and `get_pathya_boost`. `ClinicalConstraintEngine.apply()` (CKD protein
  cap, HbA1c carb cap, cholecystectomy fat cap, alias-aware allergy, pregnancy → review) is only
  reached through `RecommendationPipeline`, which no endpoint the UI calls uses. The 23 safety
  tests test that pipeline, not the UI path.
- Live allergy handling: `f.name in allergy_set` (exact, case-sensitive, no aliases), and the
  tier-3 fallback returns all foods "allergies overridden".
- **UI inputs:** `allergies`, `ckd_stage`, `pregnancy_status`, `is_lactating`,
  `medications`, `food_restrictions` columns exist on `patients` but **no UI writes them**. HbA1c
  is entered on the conditions step. `MedicalHistoryPanel` (33 medical codes + labs incl. eGFR)
  and `SurgicalHistoryPanel` (surgical states) exist but were **imported nowhere**.
- **Fix:** both panels mounted on the patient profile (they post to existing
  `/patients/{id}/medical-history` and `/surgical-history` routes). Medical-history codes do feed
  the live Pathya–Apathya mapping; they do not reach the 22+6 handlers until D-4 is decided.
  Allergy/CKD/pregnancy form: **not built** — without the engine wired it would collect inputs
  nothing reads (D-4).

### E3 — Override rationale
- **Before:** checkbox sent `reason: "Doctor override"` (fixed string). `WarningOverrideItem.reason`
  optional; audit log recorded counts only.
- **Fix:** each override reveals a required rationale field; Save/Prescribe are disabled while
  any override lacks one. Backend rejects `overridden=true` without a non-blank reason (422).
  `diet_plan_edited` audit details now include each override's warning text and rationale.
- **Test:** `backend/tests/test_override_rationale.py`.

### E4 — Disclaimer
- Backend `CLINICAL_DISCLAIMER` (= `RECOMMENDATION_DISCLAIMER`) is in every job result and
  save response, but the planner never rendered it, the patient Diet Chart had none, and the
  PDF printed a different sentence ("Follow this diet plan as directed by your physician.").
- **Fix:** planner renders `result.disclaimer`; Diet Chart renders the stored plan's
  `disclaimer`; PDF footer prints `RECOMMENDATION_DISCLAIMER`. **Test:**
  `backend/tests/test_pdf_fields.py::test_pdf_has_disclaimer`.

### E5 — Demo patient with CKD + milk allergy
- The live engine cannot show a CKD protein cap or ghee-as-dairy exclusion (E2). Seeding the
  patient would show neither. The response carries no per-food exclusion reasons (only
  counts `apathya_blocked_by_filter`, `kg_vetoed`).
- **Done:** `backend/scripts/seed_demo_patients.py` seeds the CKD-5 + milk-allergy demo
  patient (G1). The CKD handler reads a `CKD_5` **medical-history row** (eGFR), not
  `patients.ckd_stage`, so the seed writes one.
- **Found:** importing `CLINICAL_CONSTRAINT_ENGINE` before `app.services.diet` hits a circular
  import and the wrapper silently falls back to CONTRAINDICATION_ONLY (no CKD/HbA1c/fat
  handlers). `app.main` imports in the safe order; the safety suite also runs with handlers
  active. Reported as D-14, not changed. The planner shows an "Excluded by clinical constraints" panel when a response
  contains `excluded_foods` — it will stay hidden until the engine emits them (D-4).
  `backend/tests/test_demo_ckd_patient.py` proves the **engine itself** caps protein and
  excludes ghee for that patient.

## F. PDF, patient portal, formatting

### F1 — PDF
- Gender "—": `routers/diet.py::generate_pdf` built `patient_info` without `gender`.
- Conditions raw: joined raw codes. Now mapped through `CONDITION_MAP` →
  "Hair & Scalp Disorders (Keshavyadhi)".
- "Dr. Dummy / MH-2019-12345": these are values typed into the doctor profile form; the
  registration number is the form's own placeholder (`DoctorProfileForm.tsx:384`). PDF now
  stamps "DEMO — not a real registration" when the registration number equals that placeholder
  or the doctor's email is on the seed domain `demo.rasacare.invalid`.
- **Test:** `backend/tests/test_pdf_fields.py`.

### F2 — "Prescribed by Your practitioner"
- `GET /patients/{id}/diet` (the Diet Chart's source) did not send the doctor's name. Now includes
  `doctor_name` from `DoctorProfile.name` (fallback `User.email` local part is **not** used — no
  guessing); the Diet Chart shows it, or "Prescribing doctor not on record".

### F3 — Dates
- Three formats (`toLocaleString()`, `en-IN` variants, raw ISO in Patients list). Backend
  `DateTime` columns are naive UTC; JS parses a zone-less ISO string as **local** time.
- **Fix:** `frontend/lib/formatDate.ts` — one formatter, `Asia/Kolkata`, treats zone-less
  strings as UTC. Used in Patients list, profile, prescriptions, version history, audit logs,
  Diet Chart.
- **27 May vs 21 Jun:** both screens read the same column `patients.last_visit`. It is bumped by
  **any** profile PATCH (`patients.py:136`, e.g. saving vikriti or conditions) and by plan
  generation (`diet.py:145`). The list is fetched once on mount and shows the raw value, the
  profile re-fetches after each edit — a list opened before an edit shows the older value. Label
  changed to "Last updated" (it is not a visit date).

### F4 — Audit log details
- **Fix:** Details column shows patient code/ID, plan ID, version, override counts; raw JSON
  behind a "raw" expander.

## G. Demo data
### G1
- `backend/scripts/seed_demo_patients.py`: 3 fictional patients (names prefixed "Demo",
  phones `+91 90000 0000X`, emails `@demo.rasacare.invalid`), prescriptions generated through
  `DietGenerator.generate_plan`. Insert-only, idempotent on `patient_code`; never updates or
  deletes. **Not run** (DB paused).

## H. Report only
### H1 — Kapha plan vs its guidance
Offline evidence (DB rows may differ; re-run `backend/scripts/explain_plan_foods.py <plan_id>`
when the DB is back):

| Food | `dosha_food_rules_v2.csv` (Kapha) | Pathya–Apathya | `ayurvedic_properties.csv` | Note |
|---|---|---|---|---|
| Naan | **Disputed** (also Disputed for Vata, Pitta) | no rule | Tikta (bitter), Shita (cold) | rasa/virya come from the synthetic dataset; naan is not bitter |
| Dal Bati Churma | **Disputed** (all three) | no rule | Madhura, Shita | ghee + sugar dish |
| Jeera Rice | Pacifies (Kapha, "Grain"); Aggravates Vata/Pitta ("Dish") | no rule | "Salty, Earthy", Cooling | two categories for one food |

- Why they score high: with rule = Disputed and no Pathya rule, the dosha and Pathya signals
  are ~0; the composite is dominated by the ML signal (0.48), which the paper itself says echoes
  the rule base (Model B labels are synthesised). Rationale lines like "Naan: pacifies Kapha"
  come from `_item_explanation` templates, not from a rule entry.
- The guidance panel text (`presenter._DIETARY_GUIDANCE["Kapha"]`) is static and is never used
  to filter or score.

### H2 — Biomedical-condition recipes
`seed_recipes.py::load_ayurgenixai_recipes` creates one `Formulation` per row of
`Dataset/AyurGenixAI_Dataset/AyurGenixAI_Dataset_2_csv.csv` (441 formulations, e.g. Acute Kidney
Injury, Acromegaly, Addison's disease, Adrenal insufficiency). Full list:
`docs/talk-audit/recipes_for_clinician_review.csv`. Label "For clinician reference only" added to
recipes with `source == "AyurGenixAI"` or a non-empty `disease_context`. Nothing edited or
deleted.

### H3 — Paper errata
See PAPER_ERRATA.md.

---

## Decisions needed

| ID | Decision |
|---|---|
| D-1 | Delete or archive the stale repo-root frontend copy (`app/`, `components/`, `lib/`)? |
| D-2 | Add hCaptcha to login (paper says it is there; code has it on register only)? |
| D-3 | "Supabase RLS" was claimed on the register page; confirm RLS policies exist before restoring the claim. |
| D-4 | Wire `ClinicalConstraintEngine.apply()` into `/diet/generate` (and return per-food exclusion reasons)? Until then: no 22+6 claim on the landing page, no allergy/CKD/pregnancy form, E5 panel stays empty. Changes constraint behaviour → needs clinical sign-off. |
| D-5 | Role is client-asserted at `/auth/login/supabase`; anyone can register as DOCTOR. Add approval or server-side role assignment? |
| D-6 | Plans are saved as `PRESCRIBED` at generation, before the doctor reviews them; the paper describes review then release. Save as DRAFT until "Prescribe"? |
| D-7 | Questionnaire has 20 items, paper says 25. Change the paper, or add 5 questions (and remove the 8 constant defaults)? |
| D-8 | The rule tally overrides XGBoost at ≥55% dominance; the paper describes an XGBoost assessment. Keep, remove, or state in the paper? |
| D-9 | Diet Confidence ≠ Eq. 4. Change code or paper? α/β weights defined but unused. |
| D-10 | Composite has metadata factor + pathya_boost (+ template bonus, pairwise penalty in the shown score) beyond Eq. 3. Build the per-signal view showing those extra terms, or change the scorer? |
| D-11 | Quarantine `Dataset/ayurvedic_food_dishes_dataset_large.csv` rows in `foods` (and the dosha/properties/pathya CSVs derived from it)? It is synthetic. |
| D-12 | Restore Supabase and Aura to run live counts, seeds and the end-to-end check. |
| D-13 | `backend/data/ifct2017_foods.csv` has mis-parsed rows (see failures CSV, source IFCT2017). Re-transcribe from the printed IFCT 2017 before using it to correct anything. |
| D-14 | Fix the circular import between `recommendation/CLINICAL_CONSTRAINT_ENGINE.py` and `services/diet/__init__.py` so the 22+6 handlers cannot be silently disabled by import order. |
| D-15 | The 9 KG "condition templates" (dosha × meal) and README code-derived counts (routers, endpoints, 322 foods, 31 conditions) need a live check before any slide uses them. |

## Issue → commit map

| Issue | Commits | Status |
|---|---|---|
| A1 | `beaf389` (earlier), `c91ae0f`, `1d99ebb` (README), `a4e2224` | Fixed |
| A2 | `5fd753c` | Fixed (login captcha: D-2) |
| A3 | `c21d9b7` | Fixed (role gap: D-5) |
| A4 | `bb05ee2` | Fixed |
| A5 | `f3a6939` | Fixed |
| A6 | `0c33f66` | Fixed (no category field exists) |
| B1 | `5cbe122` (test only) | Needs decision D-7 |
| B2 | `0cbc408` | Fixed display; override logic D-8 |
| C1 | `79b400d` (earlier), `4a6f259` | Fixed |
| C2 | `79b400d` (earlier), `a92e193` | Fixed |
| C3 | — (tooltips from `79b400d`) | Needs decision D-9 |
| C4 | `dbd0846` | Fixed |
| C5 | `5d32d68` (rename only) | Needs decision D-10 |
| D1 | `f5bcff4`, `d7f160c` | Code fixed; rows need decision D-11 |
| D2 | `8612341` | Fixed (aggregation was correct; flags added) |
| D3 | `23f3654` | Fixed |
| E1 | — | Report only (erratum E-7) |
| E2 | `d46ca79` | Partly fixed; D-4 |
| E3 | `65b696d` | Fixed |
| E4 | `1425ce9` | Fixed |
| E5 | `3cf4998` | Engine proven by test; UI shows nothing until D-4 |
| F1 | `61b357b` | Fixed |
| F2 | `2496b25` | Fixed |
| F3 | `d39f5df` | Fixed |
| F4 | `e2c6610` | Fixed |
| G1 | `e5e4185` | Script ready; not run (DB paused) |
| H1 | `65cfdc6` (scripts) | Report only |
| H2 | `c7ba356` | Label added; content untouched |
| H3 | `736723b` | Report only |

## How to finish once Supabase and Aura are back
1. `python backend/scripts/kg_label_counts.py` → fill the KG table above.
2. `python backend/scripts/seed_demo_patients.py` → G1/E5.
3. `pytest backend/tests -k live` → plausibility over the live `foods` table.
4. Run the app, generate for "Demo Patient — CKD", walk the verification list.

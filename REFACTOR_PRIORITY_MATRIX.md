# REFACTOR PRIORITY MATRIX — RasaCare Stage 1 Audit
**Audit Date:** 2026-05-16  
**Status:** Stage 1 Complete — No Code Changes Made  
**Source Reports:** SYSTEM_ARCHITECTURE_REPORT.md, DATASET_FORENSICS_REPORT.md, KG_AUDIT_REPORT.md, EXTRACTION_LINEAGE_REPORT.md, CLINICAL_SAFETY_REPORT.md, TECHNICAL_DEBT_REPORT.md

---

## Priority Legend

| Priority | Definition |
|---|---|
| **P0-SECURITY** | Exploitable now; blocks production deployment |
| **P0-CLINICAL** | Patient safety risk active in production |
| **P1** | High impact; should be in next sprint |
| **P2** | Medium impact; should be in next quarter |
| **P3** | Low impact; cleanup/hygiene |

---

## P0-SECURITY — Must Fix Before Any Deployment

| ID | Finding | Effort | Files |
|---|---|---|---|
| S-01 | `POST /users` is unauthenticated — anyone can create doctor/admin accounts | **Low** | `backend/app/routers/users.py:26-49` |
| S-02 | `SECRET_KEY` defaults to `"unsafe-secret-key"` — JWTs forgeable if env var absent | **Low** | `backend/app/core/config.py:45` |
| S-03 | `GET /users` missing role check — any patient enumerates all users | **Low** | `backend/app/routers/users.py:13-23` |
| S-04 | `GET /audit/logs` missing role check — any patient reads all audit logs | **Low** | `backend/app/routers/audit.py:48-66` |
| S-05 | `deps.get_current_active_user` is a pass-through placeholder (`# MVP: All users are active`) | **Low** | `backend/app/api/deps.py:44` |
| S-06 | OAuth login allows self-assignment of DOCTOR/ADMIN role via `user_metadata.role` | **Medium** | `backend/app/routers/auth.py:82-88` |
| S-07 | `backend/vercel.json` is a stub — no valid Vercel deployment config | **Medium** | `backend/vercel.json` |
| S-08 | `DATABASE_URL`, `SECRET_KEY`, `SUPABASE_URL`, `SUPABASE_KEY` absent from all `.env.example` files | **Low** | `.env.example` (root and backend) |
| S-09 | No rate limiting on auth endpoints (brute-force vector) | **Medium** | `backend/app/main.py`, `routers/auth.py` |
| S-10 | No server-side route protection — Next.js middleware is a pass-through no-op | **Medium** | `middleware.ts:4-15` |

---

## P0-CLINICAL — Active Patient Safety Risks

| ID | Finding | Effort | Files |
|---|---|---|---|
| C-01 | `ClinicalConstraintEngine` (1,229 lines) never imported or called — zero clinical constraints active for 22 conditions | **High** | `backend/app/services/diet/generator.py`, `clinical_constraints.py` |
| C-02 | 14+ Food model fields required by clinical engine missing (`is_gluten_free`, `purine_content`, etc.) | **High** | `backend/app/models/food.py`, Supabase migration needed |
| C-03 | Patient model missing `dietary_preference`, `food_restrictions`, `medications`, `pregnancy_status` | **Medium** | `backend/app/models/patient.py`, `schemas/patient.py` |
| C-04 | Allergy check uses exact string match — `"milk"` does not protect from `"Whole Milk"` | **Medium** | `backend/app/services/diet/generator.py` |
| C-05 | No drug-food interaction checking (no `medications` field; no interaction DB) | **High** | `backend/app/models/patient.py` |
| C-06 | No disclaimer on any API response or PDF output | **Low** | `backend/app/routers/diet.py`, `services/pdf_service.py` |
| C-07 | No safeguard for pregnant, lactating, or pediatric patients | **Medium** | `backend/app/models/patient.py`, `generator.py` |

---

## P1 — High Impact, Next Sprint

### P1-DATA: Dataset Quality

| ID | Finding | Effort | Files |
|---|---|---|---|
| D-01 | `dosha_food_rules.csv` has 833+ contradictory Aggravates+Pacifies rows — run `dedup_dosha_rules.py` and validate output | **Medium** | `backend/data/dosha_food_rules.csv`, `backend/scripts/dedup_dosha_rules.py` |
| D-02 | `ayurvedic_food_dishes_dataset_large.csv` fabricated macros (Ghee 163 kcal vs 884 actual) — remove from all pipelines | **Medium** | All scripts that import this file |
| D-03 | INDB energy in kJ not converted to kcal — add 0.239 conversion factor in enrichment | **Low** | `backend/scripts/enrich_indb_nutrition.py` |
| D-04 | Connect 2,036-row LLM-extracted Joshi CSVs to pathya_apathya pipeline | **Medium** | `DevDataset/.../llm_extracted_output/`, `backend/data/pathya_apathya_rules.csv` |
| D-05 | Promote `webscrap/pathya_apathya_rules_v2.csv` to `backend/data/` | **Low** | `webscrap/pathya_apathya_rules_v2.csv`, `backend/data/pathya_apathya_rules.csv` |

### P1-ML: Model Fixes

| ID | Finding | Effort | Files |
|---|---|---|---|
| M-01 | sklearn version mismatch — retrain/repackage XGBoost diet model with sklearn 1.8.0 | **Low** | `backend/models/xgboost_diet_model_realdata_*.pkl`, `backend/scripts/build_xgboost_with_real_data.py` |
| M-02 | Activate `prakriti_xgb_v2.pkl` (CV 84.3%) instead of v1 in `backend/app/ml/inference.py` | **Low** | `backend/app/ml/inference.py`, `backend/models/prakriti_xgb_v2.pkl` |
| M-03 | XGBoost at 48% weight with R²≈0.004 — reduce weight or replace with rule-based score until better model trained | **Medium** | `backend/app/services/diet/scorer.py:57` |

### P1-KG: Knowledge Graph

| ID | Finding | Effort | Files |
|---|---|---|---|
| K-01 | Fix naming mismatch — KG uses "Ghee" but diet generator passes "ghee, clarified butter" — add fuzzy alias matching in `KGService.score_food()` | **Medium** | `backend/app/services/kg_service.py:122`, `backend/scripts/init_kg.py` |
| K-02 | Dual uniqueness constraint system — consolidate `init_kg.py` to use `:Entity` base label consistent with other loaders | **Medium** | `backend/scripts/init_kg.py:91-93`, `backend/kg/neo4j_writer.py:13-17` |
| K-03 | Conflicts re-introduced on re-ingestion — run `fix_kg_conflicts.py` AFTER every ingestion pipeline | **Low** | `backend/scripts/fix_kg_conflicts.py` |
| K-04 | AyurKOSH Disease/Compound/Symptom nodes unused — extend `KGService` queries to include disease relationships | **High** | `backend/app/services/kg_service.py`, `backend/scripts/load_ayurkosh_neo4j.py` |

### P1-ARCH: Architecture

| ID | Finding | Effort | Files |
|---|---|---|---|
| A-01 | PDF upload returns mock URL silently when Supabase unconfigured — raise error instead | **Low** | `backend/app/services/pdf_service.py:50` |
| A-02 | `GET /diet/prescriptions` has no pagination — add `skip`/`limit` | **Low** | `backend/app/routers/diet.py:375` |
| A-03 | Role check in foods router uses string `"admin"` not `UserRole.ADMIN` enum | **Low** | `backend/app/routers/foods.py:40` |
| A-04 | No rate limiting on diet generation endpoint (computationally expensive) | **Medium** | `backend/app/main.py`, `routers/diet.py` |

---

## P2 — Medium Impact, Next Quarter

### P2-ARCHITECTURE

| ID | Finding | Effort | Files |
|---|---|---|---|
| A2-01 | Consolidate two diverged frontend trees into one canonical codebase | **High** | `frontend/` vs root `app/` |
| A2-02 | Fix role assignment via `email.includes("doc")` heuristic | **Low** | `contexts/AuthContext.tsx:145` |
| A2-03 | Dual sync/async DB pools — implement connection pool manager or pick one | **Medium** | `backend/app/database.py`, `database_async.py` |
| A2-04 | Create Supabase Storage `prescriptions` bucket initialization script | **Low** | `backend/app/services/pdf_service.py` |
| A2-05 | `require()` in ESM context in `lib/api.ts:375` (demo mode diet generation) | **Low** | `lib/api.ts:375` |

### P2-KG

| ID | Finding | Effort | Files |
|---|---|---|---|
| K2-01 | Connect canonicalization system to Neo4j ingestion pipelines | **High** | `backend/canonicalization/`, all KG loader scripts |
| K2-02 | Implement named edge types (`PACIFIES`, `AGGRAVATES`) matching ONTOLOGY_SPEC.md | **High** | `backend/kg/neo4j_writer.py`, all loader scripts |
| K2-03 | Add NLP FOOD_TERMS from production DB (16 hardcoded terms is too few) | **Medium** | `backend/kg/extractor.py:15-32` |
| K2-04 | Add alias normalization to AyurKOSH herb loader (Ashwagandha/ashvagandha/Aswagandha) | **Medium** | `backend/scripts/load_ayurkosh_neo4j.py` |

### P2-DATA

| ID | Finding | Effort | Files |
|---|---|---|---|
| D2-01 | Add provenance column to `dosha_food_rules.csv` | **Medium** | `backend/data/dosha_food_rules.csv`, `backend/scripts/enrich_dosha_rules.py` |
| D2-02 | Integrate Sanskrit Samhita corpus (`Dataset/byt5-purvashraya/`) into KG pipeline | **High** | `backend/kg/loader.py`, `Dataset/byt5-purvashraya/` |
| D2-03 | Build cross-dataset food ID mapping to replace fuzzy string joins | **High** | All enrichment scripts |
| D2-04 | Add Rasa/Virya normalization at dataset intake (Sanskrit ↔ English mapping) | **Medium** | `backend/app/constants/ayurvedic_terms.py` |

### P2-CLINICAL

| ID | Finding | Effort | Files |
|---|---|---|---|
| C2-01 | Add source citations to all hardcoded medical thresholds in `clinical_constraints.py` | **Medium** | `backend/app/services/diet/clinical_constraints.py` |
| C2-02 | Expand Viruddha pairs from 11 to full classical list (60+ pairs) with actual food matching | **High** | `backend/app/services/diet/rules.py:106-118` |
| C2-03 | Complete IBS/Gastritis/Anemia/Osteoporosis handlers (advisory-only currently) | **High** | `backend/app/services/diet/clinical_constraints.py:889-1062` |
| C2-04 | Surface prakriti stub mode warning to clinician in frontend | **Low** | `backend/app/ml/prakriti_model.py`, frontend ML pages |

---

## P3 — Low Impact / Cleanup

| ID | Finding | Effort | Files |
|---|---|---|---|
| P3-01 | Remove `backend/app/services/diet_engine_legacy.py` (dead code) | **Low** | `backend/app/services/diet_engine_legacy.py` |
| P3-02 | Move step*_output.txt and eval*_output.txt to `logs/` directory | **Low** | Root-level output files |
| P3-03 | Remove duplicate/deprecated ML artifacts (old XGBoost pkl, scaler) | **Low** | `backend/models/xgboost_diet_model_20260326_180941.pkl` etc. |
| P3-04 | Fix `datetime.utcnow` deprecation (Python 3.12+) | **Low** | `backend/app/models/patient.py:28`, `medical_history.py:73` |
| P3-05 | Remove `TASTEset.csv`, `epi_r.csv`, `RAW_recipes.csv` (never used, ~3GB) | **Low** | `Dataset/` |
| P3-06 | Archive or remove `New folder/` reference projects | **Low** | `New folder/` |
| P3-07 | Fix duplicate `doctor_profile` relationship on User model | **Low** | `backend/app/models/user.py:25,33` |
| P3-08 | Add FK to `audit_logs.user_id` | **Low** | `backend/app/models/audit_logger.py:11` |
| P3-09 | Update `middleware.ts` comment (still references Firebase) | **Low** | `middleware.ts:7` |
| P3-10 | Fix hardcoded absolute Windows path in `kg_builder.py` | **Low** | `backend/kg/kg_builder.py:210` |
| P3-11 | Pin Wayback Machine snapshot URLs in `webscrap/scrape_caraka.py` | **Low** | `webscrap/scrape_caraka.py` |
| P3-12 | Add KG connection pooling — instantiate `KGService` once, not per request | **Medium** | `backend/app/routers/kg.py` |
| P3-13 | Fix XGBoost digestibility feature hardcoded to 0.5 | **Low** | `backend/app/services/diet/xgboost_scorer.py:127` |
| P3-14 | Remove duplicate dataset files (AyurKOSH x2, Prakriti200 x2, ABBREV x2, large CSV x2) | **Low** | `Dataset/` |

---

## Effort/Impact Matrix

```
HIGH IMPACT
     │
     │  [C-01] Wire Clinical Engine       [D-03] INDB kJ fix
     │  [S-01] Fix unauthenticated users  [K-01] KG naming mismatch
     │  [S-02] Fix SECRET_KEY default     [D-01] Dedup dosha rules
     │  [C-06] Add disclaimers            [M-02] Activate prakriti v2
     │
     │──────────────────────────────────────────────────────────────
     │  [D-04] Connect Joshi LLM data     [A2-01] Consolidate frontends
     │  [C-02] Add Food model fields      [K2-01] Canonicalization
     │  [C-05] Drug-food interactions     [D2-03] Cross-dataset IDs
     │
LOW  │  [P3-01 to P3-14 cleanup items]
IMPACT
     └────────────────────────────────────────────────────────────►
          LOW EFFORT                                     HIGH EFFORT
```

---

## Summary Count

| Priority | Items | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|---|
| P0-SECURITY | 10 | 5 | 5 | — | — |
| P0-CLINICAL | 7 | 3 | 4 | — | — |
| P1 | 17 | — | 17 | — | — |
| P2 | 15 | — | — | 15 | — |
| P3 | 14 | — | — | — | 14 |
| **Total** | **63** | **8** | **26** | **15** | **14** |

---

## Recommended Execution Order

**Week 1 (Security Blockers — all Low effort):**
S-01, S-02, S-03, S-04, S-05, S-08, C-06, A-03

**Week 2 (Clinical Safety Foundations):**
C-01 (wire the engine), C-03 (add patient fields), C-04 (allergy fix), S-06, S-10

**Week 3 (Data Quality):**
D-01 (dedup dosha rules), D-03 (INDB kJ fix), D-05 (promote Caraka v2 CSV), M-01 (retrain sklearn 1.8.0), M-02 (activate prakriti v2)

**Week 4 (KG + ML):**
K-01 (naming mismatch), K-02 (constraint consolidation), K-03 (post-ingest conflict fix), M-03 (reduce XGBoost weight), D-04 (connect Joshi LLM data)

**Month 2 (P2 items by subsystem)**

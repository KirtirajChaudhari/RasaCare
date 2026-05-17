# RasaCare — Ayurvedic Clinical Diet & Nutrition Portal

## Overview

RasaCare is a full-stack Ayurvedic diet and nutrition portal connecting **doctors** and **patients**. It generates personalized diet plans grounded in Prakriti analysis, a Knowledge Graph of Ayurvedic food–dosha relationships, a calibrated XGBoost ML model trained on real Ayurvedic clinical data, and classical rule engines (Viruddha Ahara, Pathya-Apathya, taste–dosha matrix).

## Architecture

```
┌───────────────────────────────────────────────────────────┐
│  Frontend — Next.js 14 (App Router) + TailwindCSS        │
│  Auth: Supabase Auth ↔ FastAPI JWT                        │
│  18 pages · demo-mode toggle · responsive                 │
├───────────────────────────────────────────────────────────┤
│  Backend — FastAPI + Uvicorn                              │
│  12 routers · ~45 endpoints · Argon2 + JWT HS256          │
│  PostgreSQL (Supabase) — sync + async · Alembic           │
├────────────────┬────────────────┬─────────────────────────┤
│  Diet Engine   │  ML Pipeline   │  Knowledge Graph        │
│  7-layer arch  │  XGBoost 87.9% │  Neo4j (AyurKOSH)       │
│  7 weighted    │  20-Q prakriti │  30,562 RDF triples      │
│  scoring       │  dual-dosha    │  Food/Herb ↔ Dosha       │
│  signals       │  detection     │  11 KG endpoints         │
└────────────────┴────────────────┴─────────────────────────┘
```

## Features

### Doctor Portal
| Feature | Description |
|---------|-------------|
| **Dashboard** | Patient list with search & filtering |
| **Create Patient** | Modal form with Ayurvedic fields (prakriti, vikriti, agni, allergies) |
| **Patient Profile** | Full clinical view with diet history |
| **Diet Generator** | 7-layer Ayurvedic diet engine with real-time confidence scoring, taste-dosha matrix, age/season modulation, calorie budgets, and per-item score decomposition |
| **Diet Versioning** | Compare successive versions of a diet plan; clinician can override KG warnings with audit trail |
| **Prescriptions** | View all prescribed diet plans, generate PDF (WeasyPrint) |
| **Herbs Explorer** | Searchable herb database (dosha, rasa, virya, guna filtering) |
| **Audit Log** | Immutable action log (diet saves, overrides, logins) |
| **Doctor Profile** | Self-service profile management |

### Patient Portal
| Feature | Description |
|---------|-------------|
| **Daily Plan** | Today's meal checklist derived from latest prescribed diet |
| **Adherence Log** | Daily wellness tracker (water, bowel, mood, sleep 1–10, notes) |
| **My Prescriptions** | View diet plan history |
| **Profile** | View Ayurvedic attributes (prakriti, dosha scores) |

### Shared
- Supabase Email/Password authentication with role-based access (doctor/patient/admin)
- Demo Mode toggle (mock data, no backend required)
- Responsive mobile/desktop UI
- Contact page

## Diet Engine — 6-Layer Architecture

```
Repository → Rules → Scorer → Optimizer → Presenter → Generator
```

| Layer | File | Responsibility |
|-------|------|----------------|
| 1 — Repository | `repository.py` | Pure DB access (foods, patients) |
| 2 — Rules | `rules.py` | DoshaRuleEngine (7,480 CSV rules), ViruddhaEngine (incompatible pairs), PathyaEngine (7,800 consolidated rules), KGRuleEngine (Neo4j soft-fail) |
| 3 — Optimizer | `optimizer.py` | Deterministic meal builder with calorie budgets (500/650/550 per meal), PRIMARY cap = 1, dry-to-cooked factor, dosha-specific template bonuses, category groups (PRIMARY · PROTEIN · VEGETABLE · FRUIT · CONDIMENT) |
| 4 — Scorer | `scorer.py` | 7-signal composite scoring with XGBoost ML at 48% weight; age-based dosha weighting, seasonal dosha modulation (Ritucharya), asymmetric nutrient scoring, additive penalty discounts |
| 5 — Presenter | `presenter.py` | Output formatting with per-item score decomposition, effective serving-adjusted nutrition, dietary guidance per prakriti type, ml_score_raw and ml_component fields |
| 6 — Generator | `generator.py` | Thin orchestrator — 3-tier adaptive filtering → score → build meals × 3 → KG warnings → confidence → warnings → present |

### Scoring Signals (configurable via `.env`)

| Signal | Weight | Source |
|--------|--------|--------|
| **ML Model** | **48%** | XGBoost trained on 581 real food-condition pairs (Dr. Joshi Ayurvedic guidelines) |
| Dosha Rule | 12% | 7,480 CSV rules (enriched from large Ayurvedic dataset) |
| Knowledge Graph | 10% | Neo4j — 30,562 AyurKOSH RDF triples |
| Taste-Dosha | 8% | 6×3 rasa–dosha matrix (Charaka Samhita) + age phase + seasonal modulation |
| Nutrient Alignment | 8% | Prakriti-specific Ayurvedic nutrient targets (asymmetric scoring — rewards over-provision, mild shortage penalty) |
| Pathya-Apathya | 8% | 7,800 consolidated rules across 15 disease/health conditions |
| Viruddha Ahara | 6% | Incompatible food pair detection |

### Current Evaluation Results (2026-04-09)

| Metric | Score |
| ------ | ----- |
| **Overall Accuracy** | **87.66%** |
| Foods with Positive Score | 90.78% |
| Rasa Match | 97.87% |
| Diet Confidence | 0.716 (Moderate–Stable) |
| Meal Diversity Ratio | 0.69 |

**Per-Component Scores:**

```
DOSHA_RULE       70.43%  [Excellent]
PATHYA_APATHYA    8.21%  [Operational]
KG                6.41%  [Operational — AyurKOSH triples]
```

### Ayurvedic Intelligence

- **7,480 dosha–food rules** (enriched from large Ayurvedic dataset + Dr. Joshi guidelines)
- **7,800 pathya-apathya rules** (15 disease/health conditions: PRAMEHA, CKD_3, ASHMARI, NAFLD, AMAVATA, VATARAKTA, HTN, DYSLIPIDEMIA, HYPOTHYROID, IBS, OBESITY)
- **1,244-item rasa/virya/vipaka database** (`ayurvedic_properties.csv`)
- **95% Rasa/Virya/Vipaka food coverage** across 322 DB foods
- **Age-based dosha weighting**: Kapha phase (0–30), Pitta phase (30–60), Vata phase (60+)
- **Seasonal dosha modulation**: Indian Ritucharya mapped to 12 months
- **Dietary guidance**: Per-prakriti recommendations (6 types: V, P, K, VP, PK, VK)
- **Prakriti-specific nutrient targets**: Derived from Dr. Joshi Ayurvedic clinical guidelines

## ML Pipeline

### Prakriti Prediction Model

- **Model**: Calibrated XGBoost (CalibratedClassifierCV), StratifiedKFold CV
- **Accuracy**: 87.9% (CV mean 86.7%)
- **Per-class F1**: Kapha 0.876, Pitta 0.990, Vata 0.620
- **Dual-dosha detection**: Secondary prakriti identified when probability ≥ threshold
- **Inference modes**: Raw feature vector _or_ 20-question questionnaire
- **Artifacts**: `backend/models/prakriti_xgb.pkl`, `prakriti_metrics.json`, `prakriti_feature_importance.png`

### Diet Scoring ML Model (XGBoost)

- **Training data**: 581 real food-condition pairs from Dr. Joshi's Ayurvedic disease guidelines
- **Diseases covered**: Diabetes, Skin disorders, Joint Pain, Respiratory, Women's Health, Amavata
- **Features**: 20 (disease, prakriti, macronutrients, rasa, virya, vipaka, digestibility)
- **Weight in composite score**: 48% (majority contributor)
- **Artifact**: `backend/models/xgboost_diet_model_realdata_*.pkl`
- **Graceful fallback**: System operates without the model if artifact is missing

## Knowledge Graph

- **Engine**: Neo4j (bolt protocol)
- **Dataset**: AyurKOSH Ayurvedic ontology — **30,562 RDF triples** loaded
- **Entities**: Foods, Herbs, Doshas (classical Ayurvedic ontology nodes)
- **Relations**: aggravates, pacifies, increases, reduces (with source provenance)
- **Builder pipeline**: `backend/kg/` — text loading → spaCy NLP triple extraction → deduplication → Neo4j write
- **Integration**: 11 KG API endpoints + integrated into diet scorer (10% weight)
- **Quick start**: `docker-compose up -d neo4j` then `python backend/scripts/init_kg.py`

## Database State (Post Knowledge-Base Expansion)

| Resource | Count |
| -------- | ----- |
| Foods in PostgreSQL | 322 |
| Foods with calories | 322 (100%) |
| Foods with all 4 macros | 314 (97.5%) |
| Foods with Rasa data | 308 (95%) |
| Foods with Pathya rules | 301 (93%) |
| Foods with Apathya rules | 296 (91%) |
| Dosha-food CSV rules | 7,480 |
| Pathya-Apathya rules | 7,800 |
| Ayurvedic properties CSV | 1,244 entries |
| Neo4j KG triples (AyurKOSH) | 30,562 |

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router), React, TypeScript, TailwindCSS, Lucide Icons |
| Backend | FastAPI, Python 3.13, Uvicorn, SQLAlchemy (sync + async), Alembic |
| Database | PostgreSQL (Supabase), Neo4j (Knowledge Graph) |
| ML | scikit-learn, XGBoost, CalibratedClassifierCV |
| Auth | Supabase Auth (frontend) + JWT HS256 / Argon2 (backend) |
| PDF | WeasyPrint (requires GTK3 runtime) |
| NLP | spaCy (KG triple extraction) |

## Setup & Run

### Prerequisites
- Node.js 18+, Python 3.11+, PostgreSQL (Supabase), Neo4j (optional)

### 1. Frontend
```bash
npm install
# Create .env.local with Supabase + API config (see below)
npm run dev          # → http://localhost:3000
```

### 2. Backend
```bash
cd backend
python -m venv ../.venv
..\.venv\Scripts\activate      # Windows
pip install -r requirements.txt
# Create .env with DATABASE_URL, SECRET_KEY, NEO4J_* (see below)
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Or use the convenience scripts:
```bash
start_backend.bat    # activates venv, cd backend, uvicorn
start_frontend.bat   # npm run dev
```

### 3. Database Migrations
```bash
cd backend
alembic upgrade head
```

### 4. Train ML Model (optional — pretrained model included)
```bash
cd backend
python -m app.ml.train
```

### 5. Sync Dosha Rules & Pathya-Apathya to DB

```bash
cd backend
python scripts/sync_dosha_rules_v2.py --dry-run   # preview
python scripts/sync_dosha_rules_v2.py              # apply
python scripts/sync_pathya_v2.py                   # sync pathya/apathya rules
```

### 6. Load AyurKOSH Knowledge Graph (optional — requires Neo4j)

```bash
docker-compose up -d neo4j
python backend/scripts/load_ayurkosh_neo4j.py
# Verify: python backend/scripts/init_kg.py
```

### 7. Run Model Evaluation
```bash
python run_model_evaluation.py   # from project root
```

## Environment Variables

### Frontend (`.env.local`)
```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_HCAPTCHA_SITE_KEY=your-hcaptcha-sitekey
NEXT_PUBLIC_IS_DEMO=false
```

### Backend (`.env`)
```env
DATABASE_URL=postgresql://...
SECRET_KEY=your-jwt-secret
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-key
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password
# Diet weight overrides (auto-normalized to sum=1.0):
DIET_WEIGHT_ML_MODEL=0.48
DIET_WEIGHT_DOSHA_RULE=0.12
DIET_WEIGHT_KG=0.10
DIET_WEIGHT_TASTE_DOSHA=0.08
DIET_WEIGHT_NUTRIENT=0.08
DIET_WEIGHT_PATHYA_APATHYA=0.08
DIET_WEIGHT_VIRUDDHA=0.06
```

## Demo Mode

Set `NEXT_PUBLIC_IS_DEMO=true` in `.env.local` or click the "Demo Mode" button on the landing page. Authentication is bypassed and mock data is used — no backend or Supabase connection required.

Test credentials (when Supabase is active):
- **Doctor**: `doctor_test@rasacare.com` / `testpass`
- **Patient**: `patient@rasacare.com` / `password`

## Project Structure

```
app/                      # Next.js pages (18 routes)
  (auth)/                 # Login, Register
  doctor/                 # Doctor portal (dashboard, diet-generator, herbs, audit, prescriptions, profile, patient/[id])
  patient/                # Patient portal (dashboard, daily-plan, log, prescriptions, profile)
  contact/                # Contact page
components/
  features/               # DietGenerator, PatientList, HerbsExplorer, PrescriptionList, DietVersionHistory, AuditLog
  patient/                # DailyPlan, AdherenceForm, MyPrescriptions, PatientProfileView
  shared/                 # Sidebar, BackendReconnectCard
  PrakritiQuestionnaire.tsx
backend/
  app/
    routers/              # 12 FastAPI routers (~45 endpoints)
    models/               # 10 SQLAlchemy models
    services/
      diet/               # 6-layer diet engine
        scorer.py         # 7-signal composite scoring (ML 48% + 6 rule signals)
        xgboost_scorer.py # XGBoost diet food scorer (20-feature vector)
        rules.py          # DoshaRuleEngine, ViruddhaEngine, PathyaEngine, KGRuleEngine
        optimizer.py      # Deterministic meal builder
        presenter.py      # Output formatting with score decomposition
        generator.py      # Orchestrator
        repository.py     # DB access layer
      kg_service.py       # Neo4j Knowledge Graph service
      dosha_rules.py      # CSV-backed dosha rule engine (7,480 rules)
      pathya_apathya.py   # Wholesome/unwholesome classifier (7,800 rules)
      prakriti_service.py # Prakriti ML prediction service
    ml/                   # XGBoost training, inference, questionnaire
  kg/                     # KG builder pipeline (spaCy NLP → Neo4j)
  data/                   # CSV data files (dosha rules, ayurvedic properties, herbs, pathya rules)
    nutrient_standards.json  # Prakriti-specific Ayurvedic nutrient targets
  scripts/                # Data enrichment, sync, seed, verification scripts
  models/                 # Saved ML artifacts (prakriti_xgb.pkl, xgboost_diet_model_*.pkl)
lib/                      # Frontend utilities (api.ts, supabase.ts, utils.ts)
contexts/                 # AuthContext
Dataset/                  # Training datasets (USDA, Ayurveda, FoodData Central, AyurGenixAI)
```

## API Endpoints (Summary)

| Router | Prefix | Endpoints | Key Operations |
|--------|--------|-----------|----------------|
| Auth | `/api/v1/auth` | 1 | OAuth2 login → JWT |
| Users | `/api/v1/users` | 3 | Register, list, me |
| Patients | `/api/v1/patients` | 7 | CRUD, link doctor, self-service, diet list |
| Foods | `/api/v1/foods` | 2 | List (search), create |
| Herbs | `/api/v1/herbs` | 3 | List, search, detail |
| Recipes | `/api/v1/recipes` | 4 | List, search, types, detail |
| Diet | `/api/v1/diet` | 6 | Generate, save-edited, versions, compare, PDF, prescriptions |
| ML | `/api/v1/ml` | 3 | Predict (raw + questionnaire), questionnaire spec |
| KG | `/api/v1/kg` | 11 | Food/herb ↔ dosha queries, explain, score, stats |
| Audit | `/api/v1/audit` | 1 | List audit logs |
| Adherence | `/api/v1/adherence` | 3 | Log, list, daily-plan |
| Doctor Profile | `/api/v1/doctor` | 3 | Get, create, update profile |

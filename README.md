# RasaCare — Ayurvedic Clinical Diet & Nutrition Portal

## Overview

RasaCare is a full-stack Ayurvedic diet and nutrition portal connecting **doctors** and **patients**. It generates personalized diet plans grounded in Prakriti analysis, a Knowledge Graph of Ayurvedic food–dosha relationships, a calibrated XGBoost ML model, and classical rule engines (Viruddha Ahara, Pathya-Apathya, taste–dosha matrix).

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
│  6-layer arch  │  XGBoost 87.9% │  Neo4j + spaCy NLP      │
│  6 weighted    │  20-Q prakriti │  Food/Herb ↔ Dosha       │
│  scoring       │  dual-dosha    │  triples + scoring       │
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
| **Diet Generator** | 6-layer Ayurvedic diet engine with real-time confidence scoring, taste-dosha matrix, age/season modulation, calorie budgets, and per-item score decomposition |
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
| 2 — Rules | `rules.py` | DoshaRuleEngine (3,405 CSV rules), ViruddhaEngine (incompatible pairs), PathyaEngine (wholesome/unwholesome), KGRuleEngine (Neo4j soft-fail) |
| 3 — Optimizer | `optimizer.py` | Deterministic meal builder with calorie budgets (500/650/550 per meal), PRIMARY cap = 1, dry-to-cooked factor, dosha-specific template bonuses, category groups (PRIMARY · PROTEIN · VEGETABLE · FRUIT · CONDIMENT) |
| 4 — Scorer | `scorer.py` | 6-signal composite scoring: dosha rule (25%), taste-dosha rasa matrix (12%), KG (22%), nutrient alignment (18%), viruddha risk (10%), pathya-apathya (13%); age-based dosha weighting, seasonal dosha modulation (Ritucharya), metadata completeness discount |
| 5 — Presenter | `presenter.py` | Output formatting with per-item score decomposition, effective serving-adjusted nutrition, dietary guidance per prakriti type |
| 6 — Generator | `generator.py` | Thin orchestrator — 3-tier adaptive filtering → score → build meals × 3 → KG warnings → confidence → warnings → present |

### Scoring Signals (configurable via `.env`)

| Signal | Weight | Source |
|--------|--------|--------|
| Dosha Rule | 25% | 3,405 CSV rules (enriched from 3 reference datasets) |
| Taste-Dosha | 12% | 6×3 rasa–dosha matrix (Charaka Samhita) + age phase + seasonal modulation |
| Knowledge Graph | 22% | Neo4j food–dosha triples |
| Nutrient Alignment | 18% | Macro deviation from prakriti targets |
| Viruddha Ahara | 10% | Incompatible food pair detection |
| Pathya-Apathya | 13% | Classical wholesome/unwholesome classification |

### Ayurvedic Intelligence
- **3,405 dosha–food rules** (enriched from 112 → 3,405 via reference datasets)
- **1,064-item rasa/virya/vipaka database** (`ayurvedic_properties.csv`)
- **Age-based dosha weighting**: Kapha phase (0–30), Pitta phase (30–60), Vata phase (60+)
- **Seasonal dosha modulation**: Indian Ritucharya mapped to 12 months
- **Dietary guidance**: Per-prakriti recommendations (6 types: V, P, K, VP, PK, VK)

## ML Pipeline — Prakriti Prediction

- **Model**: Calibrated XGBoost (CalibratedClassifierCV), StratifiedKFold CV
- **Accuracy**: 87.9% (CV mean 86.7%)
- **Per-class F1**: Kapha 0.876, Pitta 0.990, Vata 0.620
- **Dual-dosha detection**: Secondary prakriti identified when probability ≥ threshold
- **Inference modes**: Raw feature vector _or_ 20-question questionnaire
- **Artifacts**: `backend/models/prakriti_xgb.pkl`, `prakriti_metrics.json`, `prakriti_feature_importance.png`

## Knowledge Graph

- **Engine**: Neo4j (bolt protocol)
- **Builder pipeline**: `backend/kg/` — text loading → spaCy NLP triple extraction → deduplication → Neo4j write
- **Entities**: Foods, Herbs, Doshas
- **Relations**: aggravates, pacifies, increases, reduces (with source provenance)
- **Integration**: 11 KG API endpoints + integrated into diet scorer (22% weight)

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

### 5. Sync Dosha Rules to DB/KG
```bash
cd backend
python scripts/sync_dosha_rules.py --dry-run   # preview
python scripts/sync_dosha_rules.py              # apply
```

## Environment Variables

### Frontend (`.env.local`)
```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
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
# Optional diet weight overrides (auto-normalized to sum=1.0):
DIET_WEIGHT_DOSHA_RULE=0.25
DIET_WEIGHT_TASTE_DOSHA=0.12
DIET_WEIGHT_KG=0.22
DIET_WEIGHT_NUTRIENT=0.18
DIET_WEIGHT_VIRUDDHA=0.10
DIET_WEIGHT_PATHYA_APATHYA=0.13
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
      kg_service.py       # Neo4j Knowledge Graph service
      dosha_rules.py      # CSV-backed dosha rule engine (3,405 rules)
      pathya_apathya.py   # Wholesome/unwholesome classifier
      prakriti_service.py # ML prediction service
    ml/                   # XGBoost training, inference, questionnaire
  kg/                     # KG builder pipeline (spaCy NLP → Neo4j)
  data/                   # CSV data files (dosha rules, ayurvedic properties, herbs, pathya rules)
  scripts/                # Data enrichment, sync, seed, verification scripts
  models/                 # Saved ML artifacts (prakriti_xgb.pkl)
lib/                      # Frontend utilities (api.ts, supabase.ts, utils.ts)
contexts/                 # AuthContext
Dataset/                  # Training datasets (USDA, Ayurveda, FoodData Central)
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

# RasaCare — Ayurvedic Clinical Diet & Nutrition Portal

> **Ministry of Ayush | Problem Statement PS-25024**
> Academic partnership: Shree Arogyam Ayurved Healthcare, Nashik
> Clinical guidance: Dr. Kedar Joshi (BAMS MD) · Academic supervisor: Ms. Thombare

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14-000000?style=flat-square&logo=nextdotjs&logoColor=white)
![Neo4j](https://img.shields.io/badge/Neo4j-KG-4581C3?style=flat-square&logo=neo4j&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-88%25_Prakriti-FF6600?style=flat-square)
![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=flat-square&logo=supabase&logoColor=white)
![License](https://img.shields.io/badge/License-Academic-blue?style=flat-square)

---

## What RasaCare Is

RasaCare is a **cloud-based Ayurvedic clinical diet and nutrition portal** that bridges traditional Ayurvedic medicine and modern ML-driven clinical decision support. It is not a generic diet app — it is a **doctor-prescribable, audit-logged clinical system** built in active partnership with a practising Ayurvedic physician.

A doctor logs in, selects a patient, and the system generates a personalized meal plan grounded in:
- The patient's **Prakriti** (constitutional type), classified by an XGBoost model trained on 18 physiological features
- A **6-layer Ayurvedic rule engine** sourcing rules from classical Samhita texts, a curated knowledge graph, and primary clinical PDFs from Dr. Kedar Joshi
- A **31-condition clinical constraint engine** with EU14 + FDA9 allergen detection and CKD/ADA clinical thresholds
- **538 pathya-apathya rules** across 13 disease/dosha conditions, extracted directly from Dr. Joshi's Marathi clinical PDFs

The doctor reviews, optionally overrides with an audit trail, and prescribes. The patient sees their daily meal plan and logs adherence.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  CLIENT TIER                                                        │
│  Next.js 14 (App Router) · TypeScript · TailwindCSS                │
│  Doctor Portal · Patient Portal · Demo Mode · 18 routes            │
│  Supabase Auth ↔ FastAPI JWT (HS256 + Argon2)                      │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ REST / JSON
┌──────────────────────────────▼──────────────────────────────────────┐
│  APPLICATION TIER                                                   │
│  FastAPI + Uvicorn · 12 routers · ~45 endpoints                    │
│  PostgreSQL (Supabase) — SQLAlchemy sync+async · Alembic migrations │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  STAGE 5 — RECOMMENDATION PIPELINE (11-phase, non-skippable)│   │
│  │  Prakriti → Constraint → Pathya → Score → Explain → Audit   │   │
│  │  23/23 safety tests passing · Non-suppressible disclaimer   │   │
│  └──────────────┬──────────────┬───────────────────────────────┘   │
│                 │              │                                     │
│  ┌──────────────▼──┐  ┌────────▼──────────┐  ┌──────────────────┐  │
│  │  ML PIPELINE    │  │  DIET ENGINE      │  │  CONSTRAINT      │  │
│  │  XGBoost 88%    │  │  6-layer arch     │  │  ENGINE          │  │
│  │  Prakriti clf   │  │  7-signal scoring │  │  31 conditions   │  │
│  │  18 features    │  │  Viruddha Anna    │  │  EU14+FDA9       │  │
│  │  5-fold CV      │  │  Ritucharya       │  │  CKD/ADA thresh  │  │
│  └─────────────────┘  └───────────────────┘  └──────────────────┘  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│  DATA TIER                                                          │
│                                                                     │
│  PostgreSQL (Supabase)     Neo4j KG V2                Audit Logs   │
│  322 foods + nutrients     23K+ nodes                 Immutable    │
│  31 disease templates      538 pathya-apathya edges   NDJSON       │
│  Alembic migrations        10-phase rebuild pipeline  Trail        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Key Metrics

| Metric | Value |
|--------|-------|
| Prakriti classification accuracy | **88%** (XGBoost, 5-fold CV) |
| Overall meal generation accuracy | **~87%** |
| Hard constraint satisfaction | **~98%** |
| Safety tests | **23 / 23 passing** |
| Meal diversity ratio | **1.0** |
| Diet confidence score | **~0.70** |
| Tier-1 meal candidates per slot | **~26** |

---

## Dataset Contributions

> *A primary research paper on these contributions is in preparation for a Scopus-indexed journal (target: IEEE Journal of Biomedical and Health Informatics / IEEE Access).*

RasaCare's primary scientific contribution is its curated Ayurvedic dataset — the first of its kind combining ML-ready physiological data with a structured clinical knowledge base.

### 1. Prakriti Assessment Dataset
- **18 physiological features** per subject (tongue coating, bowel pattern, skin type, pulse quality, etc.)
- Collected and annotated under clinical supervision of Dr. Kedar Joshi (BAMS MD)
- Train/test split used for XGBoost Prakriti classifier

### 2. Ayurvedic Food-Property Knowledge Graph
- **2,238 structured triples** extracted by a spaCy NLP pipeline from classical Ayurvedic texts
- Relations: `PACIFIES`, `AGGRAVATES`, `HAS_TASTE`, `HAS_VIRYA`, `HAS_VIPAKA`
- Stored in Neo4j V2 with 10-phase deterministic rebuild pipeline
- **23K+ total graph nodes** including Food, Herb, Dosha, Condition entities

### 3. Pathya-Apathya Clinical Rules Base
- **538 rules** across **13 disease/dosha conditions**
- Extracted directly from Dr. Kedar Joshi's Marathi/Devanagari clinical PDFs (no LLM intermediary)
- Conditions: MADHUMEHA, AMAVATA, VATAVYADHI, TVCHAROGA, ARTAVADOSHA, BALROGA, SHWASAROGA, YAKRUTROGA, MUTRAPINDVIKAR, SHREEAROGYAM (Vataj/Pittaj/Kaphaj/Common)
- Schema: 24 columns including `pathya_class`, `rule_strength`, `condition_qualifier`, `dosha_effect`, `guna_rationale`, `evidence_quote_mr/en`, `confidence`
- **303 net-new food nodes** not present in any nutritional database (INDB/USDA)

### 4. Viruddha Ahara (Food Incompatibility) Set
- Classical incompatible food combinations from Charaka Samhita
- Including thermal Viruddha (honey + hot foods), combinational Viruddha (milk + fish), and timing-based Viruddha

### 5. 200+ Annotated Evaluation Scenarios
- Used for constraint engine, safety test suite, and meal generation accuracy measurement

---

## Core Components

### Stage 5 — Clinical Recommendation Pipeline

An 11-phase, non-skippable orchestrator that produces every diet plan:

```
1. Patient Load       →  2. Prakriti Classification  →  3. Constraint Extraction
4. Contraindication   →  5. Pathya-Apathya Filter    →  6. Candidate Generation
7. Composite Scoring  →  8. Viruddha Check           →  9. Explainability Chain
10. Clinician Review  →  11. Audit Log + Disclaimer
```

Key properties:
- **Non-suppressible clinical disclaimer** on every generated plan
- **Doctor-prescribable only** — patients see prescribed plans, not generated drafts
- **Full audit trail** — every override, generation, and prescription is immutable-logged
- **LLM isolation** — no language model participates in any clinical inference path

### 6-Layer Diet Engine

| Layer | Responsibility |
|-------|----------------|
| Repository | Pure DB access — foods, patients, templates |
| Rules | DoshaRuleEngine · ViruddhaEngine · PathyaEngine · KGRuleEngine |
| Optimizer | Deterministic meal builder with calorie budgets (400/750/350 kcal) |
| Scorer | 7-signal composite (see below) |
| Presenter | Score decomposition, serving-adjusted nutrition, dietary guidance |
| Generator | 3-tier adaptive filtering → score → build × 3 meals → present |

### 7-Signal Composite Scoring

| Signal | Weight | Source |
|--------|--------|--------|
| ML Model (XGBoost) | 48% | Trained on Dr. Joshi clinical food-condition pairs |
| Dosha Rule | 12% | 5,984 deduplicated CSV rules (post-dedup from 7,480) |
| Knowledge Graph | 10% | Neo4j V2 — 2,238 Ayurvedic triples |
| Taste-Dosha (Rasa) | 8% | 6×3 rasa–dosha matrix + Ritucharya seasonal modulation |
| Nutrient Alignment | 8% | Prakriti-specific Ayurvedic nutrient targets |
| Pathya-Apathya | 8% | 538 rules across 13 conditions (V2 — PDF-extracted) |
| Viruddha Ahara | 6% | Incompatible food pair detection |

*Weights are configurable via `.env` and auto-normalized to sum = 1.0*

### KG V2 Rebuild Pipeline

A 10-phase deterministic rebuild pipeline for the Neo4j knowledge graph:

```
Phase 1   V1→V2 Migration (idempotent Cypher)
Phase 2   Schema Validation Gate (blocks on CRITICAL issues)
Phase 3   dosha_food_rules_v2.csv    (Tier 1 curated)
Phase 4   INDB.csv                   (Tier 1, kJ→kcal corrected)
Phase 5   USDA FoodData Central      (Tier 1)
Phase 6   AyurKOSH                   (Tier 2 classical)
Phase 7   joshi_pathya_apathya_v2    (Tier 2 PDF-extracted — dedicated handler)
Phase 8   Caraka Samhita V2          (Tier 1 classical)
Phase 9   Merge Pass                 (V1 collapse + alias rebuild + dedup)
Phase 10  Verification Gate          (10/10 criteria — no partial success)
```

### ML Pipeline

**Prakriti Classifier**
- Model: Calibrated XGBoost (CalibratedClassifierCV), StratifiedKFold 5-fold CV
- Accuracy: **88%** (CV mean 86.7%)
- Features: 18 physiological (tongue coating, bowel pattern, skin type, pulse quality, etc.)
- Dual-dosha detection when secondary Prakriti probability ≥ threshold
- Inference: raw feature vector or 20-question patient questionnaire

**Diet Scoring Model**
- XGBoost trained on food-condition pairs from Dr. Joshi's clinical guidelines
- Features: 20 (disease, prakriti, macronutrients, rasa, virya, vipaka, digestibility)
- Graceful fallback — system operates if artifact is missing

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router), React 18, TypeScript, TailwindCSS, Lucide Icons |
| Backend | FastAPI, Python 3.13, Uvicorn, SQLAlchemy (sync + async), Alembic |
| Databases | PostgreSQL (Supabase), Neo4j (Knowledge Graph V2) |
| ML | scikit-learn, XGBoost, CalibratedClassifierCV |
| Auth | Supabase Auth (frontend) + JWT HS256 / Argon2 (backend) |
| NLP | spaCy (KG triple extraction pipeline) |
| PDF | WeasyPrint (clinical diet plan PDF export, requires GTK3) |
| DevOps | GitHub (version control), Vercel (planned frontend deployment) |

---

## Setup & Run

### Prerequisites
- Node.js 18+, Python 3.11+
- PostgreSQL via [Supabase](https://supabase.com) (free tier works)
- Neo4j (optional — system degrades gracefully without it)

### 1. Clone & Frontend

```bash
git clone https://github.com/KirtirajChaudhari/RasaCare.git
cd RasaCare
npm install
cp .env.example .env.local     # fill in Supabase + API config
npm run dev                    # → http://localhost:3000
```

### 2. Backend

```bash
cd backend
python -m venv ../.venv
..\.venv\Scripts\activate      # Windows
# source ../.venv/bin/activate # macOS/Linux
pip install -r requirements.txt
cp .env.example .env           # fill in DATABASE_URL, SECRET_KEY, NEO4J_*
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Or use the convenience scripts from project root:
```bash
start_backend.bat   # Windows — activates venv + uvicorn
start_frontend.bat  # Windows — npm run dev
```

### 3. Database Migrations

```bash
cd backend
alembic upgrade head
```

### 4. Knowledge Graph (optional — requires Neo4j)

```bash
# Start Neo4j (docker or local install)
docker-compose up -d neo4j

# Run V2 rebuild pipeline (all 10 phases)
$env:PYTHONPATH = "D:\path\to\RasaCare"  # Windows
python backend/kg/v2/KG_V2_REBUILD_PIPELINE.py full \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password your-password

# Then ingest pathya-apathya rules (Phase 7 standalone)
python backend/etl/ingest_joshi_v2.py
```

### 5. Run Safety Test Suite

```bash
$env:PYTHONPATH = "."
pytest backend/app/services/recommendation/SAFETY_TEST_SUITE.py \
  -m safety_critical -v
# Expected: 23/23 passed
```

### 6. Train ML Model (optional — pretrained model included)

```bash
cd backend
python -m app.ml.train
```

### Demo Mode

Set `NEXT_PUBLIC_IS_DEMO=true` in `.env.local` or click **Demo Mode** on the landing page. Authentication is bypassed and mock data is used — no backend or Supabase connection required.

Test credentials (when Supabase is active):
- **Doctor**: `doctor_test@rasacare.com` / `testpass`
- **Patient**: `patient@rasacare.com` / `password`

---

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
DATABASE_URL=postgresql://user:pass@host/db
SECRET_KEY=your-jwt-secret-min-32-chars
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-neo4j-password

# Diet engine signal weights (auto-normalized to sum = 1.0)
DIET_WEIGHT_ML_MODEL=0.48
DIET_WEIGHT_DOSHA_RULE=0.12
DIET_WEIGHT_KG=0.10
DIET_WEIGHT_TASTE_DOSHA=0.08
DIET_WEIGHT_NUTRIENT=0.08
DIET_WEIGHT_PATHYA_APATHYA=0.08
DIET_WEIGHT_VIRUDDHA=0.06
```

---

## API Reference (Summary)

| Router | Prefix | Key Operations |
|--------|--------|----------------|
| Auth | `/api/v1/auth` | OAuth2 login → JWT |
| Users | `/api/v1/users` | Register, list, me |
| Patients | `/api/v1/patients` | CRUD, link doctor, diet list |
| Diet | `/api/v1/diet` | Generate, versions, compare, PDF, prescriptions |
| ML | `/api/v1/ml` | Predict prakriti (raw + questionnaire) |
| KG | `/api/v1/kg` | Food/herb ↔ dosha queries, score, stats |
| Herbs | `/api/v1/herbs` | List, search, detail |
| Audit | `/api/v1/audit` | Immutable action log |
| Adherence | `/api/v1/adherence` | Daily log, list, daily-plan |
| Doctor Profile | `/api/v1/doctor` | Get, create, update |

Full API documentation available at `http://localhost:8000/docs` (Swagger UI) when backend is running.

---

## Project Structure

```
RasaCare/
├── app/                          # Next.js pages (18 routes)
│   ├── (auth)/                   # Login, Register
│   ├── doctor/                   # Doctor portal
│   └── patient/                  # Patient portal
├── components/
│   ├── features/                 # DietGenerator, HerbsExplorer, PatientList, ...
│   ├── patient/                  # DailyPlan, AdherenceForm, ...
│   └── shared/                   # Sidebar, BackendReconnectCard
├── backend/
│   ├── app/
│   │   ├── routers/              # 12 FastAPI routers (~45 endpoints)
│   │   ├── models/               # 10 SQLAlchemy models
│   │   └── services/
│   │       ├── diet/             # 6-layer diet engine
│   │       │   ├── scorer.py     # 7-signal composite scoring
│   │       │   ├── rules.py      # DoshaRuleEngine, ViruddhaEngine, PathyaEngine
│   │       │   ├── optimizer.py  # Deterministic meal builder
│   │       │   └── generator.py  # Orchestrator
│   │       └── recommendation/   # Stage 5 — 11-phase clinical pipeline
│   │           ├── RECOMMENDATION_PIPELINE.py
│   │           ├── CONTRAINDICATION_ENGINE.py
│   │           ├── CLINICAL_CONSTRAINT_ENGINE.py
│   │           ├── RECOMMENDATION_SCORER.py
│   │           ├── EXPLAINABILITY_ENGINE.py
│   │           ├── CLINICIAN_OVERRIDE_SYSTEM.py
│   │           └── SAFETY_TEST_SUITE.py  # 23/23 passing
│   ├── etl/                      # Ingestion pipeline (KG, rules, datasets)
│   │   └── ingest_joshi_v2.py    # Pathya-apathya V2 ingestion (PDF-extracted)
│   ├── kg/
│   │   └── v2/
│   │       └── KG_V2_REBUILD_PIPELINE.py   # 10-phase deterministic rebuild
│   ├── data/                     # CSV datasets
│   │   ├── dosha_food_rules_v2.csv          # 5,984 rules (post-dedup)
│   │   ├── joshi_pathya_apathya_v2.csv      # 538 rules, 13 conditions
│   │   ├── INDB.csv                         # Indian Nutrient Databank
│   │   └── usda_food.csv                    # USDA FoodData Central
│   └── models/                   # ML artifacts (.pkl)
└── Dataset/                      # Raw training datasets
```

---

## Clinical Governance

RasaCare is designed for clinical use, not consumer self-prescription. Key safeguards:

- **Non-suppressible disclaimer** on every AI-generated diet plan
- **Doctor-prescribable architecture** — AI drafts, doctor prescribes
- **Immutable audit log** — every generation, override, and prescription is logged
- **LLM isolation** — no language model participates in any clinical inference path
- **Tier-based trust hierarchy** — classical Samhita texts (Tier 1) outrank LLM-extracted data (Tier 3) in conflict resolution
- **31-condition clinical constraint engine** with EU14 + FDA9 allergen thresholds

---

## Team

| Role | Name |
|------|------|
| Lead Developer | Kirtiraj Chaudhari |
| Team | Pranjal Nitin Kapadnis · Altaf Ajit Tadavi · Rutuja Santosh Gangurde |
| Clinical Guidance | Dr. Kedar Joshi (BAMS MD), Shree Arogyam Ayurved Healthcare, Nashik |
| Academic Supervisor | Ms. Thombare |
| Institution | Final Year Engineering (2025–26) |
| Project Code | Ministry of Ayush — PS-25024 |

---

## Publication

A systematic review paper on AI-driven Ayurvedic clinical diet management has been published. A primary research/results paper is in preparation targeting a Scopus-indexed journal.

If you use RasaCare's datasets or methodology in your research, please cite:

```bibtex
@misc{rasacare2026,
  title   = {RasaCare: An ML-Augmented Ayurvedic Clinical Diet Portal with
             Prakriti Classification and Multi-Layer Rule-Based Constraint Engine},
  author  = {Chaudhari, Kirtiraj and Kapadnis, Pranjal Nitin and
             Tadavi, Altaf Ajit and Gangurde, Rutuja Santosh},
  year    = {2026},
  note    = {Ministry of Ayush Problem Statement PS-25024.
             Clinical partner: Shree Arogyam Ayurved Healthcare, Nashik.
             Under guidance of Dr. Kedar Joshi (BAMS MD)},
  url     = {https://github.com/KirtirajChaudhari/RasaCare}
}
```

---

## Deployment

> Deployment is planned. This section will be updated when live.

**Target stack:**
- Frontend → Vercel
- Backend → Railway / Render
- Neo4j → Neo4j AuraDB (free tier)
- PostgreSQL → Supabase (existing)

---

*RasaCare is an academic research project. It is not a licensed medical device. All diet plans require review and prescription by a qualified Ayurvedic physician before patient use.*

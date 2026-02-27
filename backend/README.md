# RasaCare Backend

FastAPI backend for the RasaCare Ayurvedic Clinical Diet & Nutrition Portal.

## Quick Start

```bash
cd backend
python -m venv ../.venv
..\.venv\Scripts\activate          # Windows
pip install -r requirements.txt
# Create .env (see Environment Variables below)
alembic upgrade head               # run migrations
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Or use the convenience script from the project root:
```bash
start_backend.bat
```

## Environment Variables (`.env`)

```env
DATABASE_URL=postgresql://user:pass@host:port/dbname
SECRET_KEY=your-jwt-secret
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
NEO4J_URI=bolt://localhost:7687       # optional — KG soft-fails gracefully
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password

# Optional: diet scoring weight overrides (auto-normalized to sum=1.0)
DIET_WEIGHT_DOSHA_RULE=0.25
DIET_WEIGHT_TASTE_DOSHA=0.12
DIET_WEIGHT_KG=0.22
DIET_WEIGHT_NUTRIENT=0.18
DIET_WEIGHT_VIRUDDHA=0.10
DIET_WEIGHT_PATHYA_APATHYA=0.13
```

> Negative weight values are clamped to 0. If all values are invalid/zero, defaults are used.

## Database Migrations (Alembic)

```bash
alembic upgrade head                                    # apply all
alembic revision --autogenerate -m "describe change"    # create new
```

## API Endpoints (~45 total across 12 routers)

All routers are mounted under `/api/v1`.

| Router | Prefix | # | Key Operations |
|--------|--------|---|----------------|
| **Auth** | `/auth` | 1 | `POST /login/access-token` — OAuth2 form-data login, returns JWT (role, email, patient_code claims) |
| **Users** | `/users` | 3 | Register, list (paginated), get current user |
| **Patients** | `/patients` | 7 | CRUD, self-service, link doctor by patient_code, list diet plans |
| **Foods** | `/foods` | 2 | List (search `?q=`), create (admin) |
| **Herbs** | `/herbs` | 3 | List, search, detail (async) |
| **Recipes** | `/recipes` | 4 | List (filter by type/dosha/source), search, types, detail (async) |
| **Diet** | `/diet` | 6 | Generate plan, save-edited (version + audit), list versions, compare versions, generate PDF, list prescriptions |
| **ML** | `/ml` | 3 | Predict prakriti (raw features), get questionnaire spec, predict from questionnaire |
| **KG** | `/kg` | 11 | Foods/herbs ↔ dosha (aggravating, pacifying, increasing, reducing), explain, score, stats |
| **Audit** | `/audit` | 1 | List audit log entries (filter by action, paginated) |
| **Adherence** | `/adherence` | 3 | Log daily wellness, list logs, get today's meal checklist |
| **Doctor Profile** | `/doctor` | 3 | Get, create, update doctor profile |

## Database Models (10 tables)

| Model | Table | Purpose |
|-------|-------|---------|
| `User` | `users` | Auth (UUID PK, email, hashed_password, role: admin/doctor/patient) |
| `Patient` | `patients` | Clinical profile (age, gender, prakriti, vikriti, allergies, agni, conditions, patient_code) |
| `DietPlan` | `diet_plans` | Plan header (patient_id, doctor_id, status: draft/prescribed) |
| `DietPlanVersion` | `diet_plan_versions` | Versioned meal plan (JSON meal_plan, nutritional_summary, ayurvedic_analysis, warnings) |
| `Food` | `foods` | Nutritional + Ayurvedic food data (calories, macros, rasa, virya, vipaka, dosha_effect) |
| `Herb` | `herbs` | Herb database (rasa, guna, virya, vipaka, pacify/aggravate arrays, tridosha flag) |
| `Recipe` | `recipes` | Ayurvedic recipes (herbs_used, ingredients, dosha_indicated, disease_context) |
| `AdherenceLog` | `adherence_logs` | Daily wellness (water, bowel, mood, sleep 1–10, notes) |
| `AuditLog` | `audit_logs` | Immutable action audit trail (user_id, action, details JSON) |
| `DoctorProfile` | `doctor_profiles` | Doctor metadata (name, gender, contact_details) |

Connections: Sync (psycopg2) for most routes; Async (asyncpg) for herbs & recipes.

## Diet Engine — 6-Layer Architecture

Located in `app/services/diet/`. Each layer has a single responsibility:

```
Repository → Rules → Scorer → Optimizer → Presenter → Generator (orchestrator)
```

### Layer 1 — Repository (`repository.py`)
Pure DB access. `FoodRepository.get_all()`, `PatientRepository.get_by_id()`.

### Layer 2 — Rules (`rules.py`)
Four rule engines, each returning `ConstraintResult` (score_delta + hard_violation + structured Warning):

| Engine | Data Source | What It Does |
|--------|-------------|--------------|
| `DoshaRuleEngine` | `data/dosha_food_rules.csv` (3,405 rules) | Maps food → dosha effect (Pacifies +1.5, Aggravates −2.0) |
| `ViruddhaEngine` | Hardcoded pairs | Incompatible food pair detection (milk+fish, honey+ghee, etc.) + virya conflict |
| `PathyaEngine` | `data/pathya_apathya_rules.csv` (158 rules) | Wholesome/unwholesome classification per dosha |
| `KGRuleEngine` | Neo4j (soft-fail) | KG compatibility score + aggravating/beneficial food sets |

### Layer 3 — Optimizer (`optimizer.py`)
Deterministic meal builder:
- **Category groups**: PRIMARY, PROTEIN, VEGETABLE, FRUIT, CONDIMENT
- **Calorie budgets**: Breakfast 500, Lunch 650, Dinner 550 (hard cap at budget×1.15)
- **PRIMARY cap**: Max 1 per meal (no double-grain)
- **Serving sizes**: Per-food overrides + category defaults (e.g., oats 40g, biryani 200g, rice 200g)
- **Dry-to-cooked factor**: Compensates raw nutrient data (oats ×2.5, rice ×2.8, lentils ×2.2, etc.)
- **Template bonuses**: Dosha-specific meal preferences (e.g., penalize biryani/chole for Pitta)

### Layer 4 — Scorer (`scorer.py`)
6-signal weighted composite scoring:

| Signal | Weight | Source |
|--------|--------|--------|
| Dosha Rule | 25% | CSV rules (Pacifies/Aggravates) |
| Taste-Dosha | 12% | 6×3 rasa–dosha matrix (Charaka Samhita) with age-phase & seasonal modulation |
| Knowledge Graph | 22% | Neo4j food–dosha triples |
| Nutrient Alignment | 18% | Macro deviation from prakriti-specific targets |
| Viruddha Ahara | 10% | Incompatible food pair penalty |
| Pathya-Apathya | 13% | Wholesome/unwholesome classification |

Additional scoring features:
- **Taste-dosha matrix**: 6 rasas (Sweet, Sour, Salty, Pungent, Bitter, Astringent) × 3 doshas
- **Age-based dosha weighting**: Kapha phase (0–30), Pitta phase (30–60), Vata phase (60+) — boosts score for foods pacifying the age-dominant dosha
- **Seasonal dosha modulation**: Indian Ritucharya (6 seasons → 12 months) — boosts score for foods pacifying the season-dominant dosha
- **Enriched rasa lookup**: Falls back to `data/ayurvedic_properties.csv` (1,064 items) when DB rasa is missing
- **Metadata completeness discount**: 50% for no rasa AND no rule, 75% for partial, 60% for no nutritional data
- **Plan-level confidence**: Composite of composite_avg (35%), KG_avg (25%), viruddha_safety (15%), calorie_adequacy (15%), balance (10%)

### Layer 5 — Presenter (`presenter.py`)
Pure formatting — converts internal objects to the JSON contract:
- Per-item: name, category, serving_grams, effective_calories/macros, all 6 score components, dosha_effect, viruddha_flags, pathya class, explanation
- Per-meal: items, group_composition, effective nutrition, why_this_meal
- Plan-level: meals, nutritional_summary, ayurvedic_analysis (confidence + score breakdown + warning summary), dietary_guidance (per-prakriti)
- **Dietary guidance**: Foods to favor, foods to avoid, lifestyle — for all 6 prakriti types (V, P, K, VP, PK, VK)

### Layer 6 — Generator (`generator.py`)
Thin orchestrator:
1. Fetch patient → prakriti → dominant doshas
2. Fetch all foods
3. **3-tier adaptive filtering**: Tier 1 (strict rasa+virya match), Tier 2 (relaxed: neutral/beneficial/missing metadata), Tier 3 (fallback: all non-allergenic)
4. Score each candidate (creates per-plan scorer with patient age for age/season modulation)
5. Build Breakfast, Lunch, Dinner (calorie-aware, no-repeat)
6. KG warnings → plan confidence → aggregate warnings → present

## Data Files (`data/`)

| File | Records | Description |
|------|---------|-------------|
| `dosha_food_rules.csv` | 3,405 | Food–dosha effect rules (Dosha, Category, Item, Effect) — enriched from 3 reference datasets |
| `ayurvedic_properties.csv` | 1,064 | Rasa, virya, vipaka per food item — used by taste-dosha scorer as fallback |
| `pathya_apathya_rules.csv` | 158 | Wholesome/unwholesome classification per dosha |
| `dosha_taste_rules.csv` | 19 | Taste → dosha effect mapping |
| `dosha_diet_templates.csv` | 10 | Dosha-specific meal template preferences |
| `herbs_merged.json` | ~23K lines | Comprehensive herb database merged from multiple sources |

## ML Pipeline — Prakriti Prediction

### Training

Dataset: `../Dataset/Doshas for Vata Pitta and Kapha/Doshas for Vata Pitta and Kapha.csv`
(Override with `DOSHA_DATASET_PATH` env var)

```bash
python -m app.ml.train
```

Artifacts saved to `models/`:
- `prakriti_xgb.pkl` — serialized XGBoost pipeline
- `prakriti_metrics.json` — 87.9% accuracy, CV mean 86.7%
- `prakriti_feature_importance.png` — feature importance plot

### Model Details
- **Algorithm**: XGBoost + CalibratedClassifierCV (Platt scaling)
- **Validation**: StratifiedKFold (5-fold)
- **Per-class F1**: Kapha 0.876, Pitta 0.990, Vata 0.620
- **Dual-dosha detection**: Secondary prakriti identified when probability ≥ configurable threshold
- **Feature engineering**: `app/ml/preprocessing.py` — 20 questionnaire answers mapped to ML features

### Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/ml/prakriti-questionnaire` | Returns 20-question structure with options |
| POST | `/api/v1/ml/prakriti-predict-questionnaire` | Accepts q1..q20 → ensemble prediction (rule-based + ML) |
| POST | `/api/v1/ml/prakriti-predict` | Accepts raw feature vector → ML prediction |

## Knowledge Graph (Neo4j)

### KG Service (`app/services/kg_service.py`)
- Connects to Neo4j via bolt protocol
- Methods: `get_foods_aggravating_dosha()`, `get_foods_pacifying_dosha()`, etc.
- `score_food(food_name, prakriti)` — compatibility score used by diet scorer
- `explain_food_dosha(food, dosha)` — all KG relations with source provenance
- **Soft-fail**: KG unavailability returns zero contribution — diet generation continues unhindered

### KG Builder Pipeline (`kg/`)
| File | Purpose |
|------|---------|
| `kg_builder.py` | End-to-end CLI: load text → extract triples → dedupe → write Neo4j |
| `extractor.py` | spaCy NLP triple extraction (entity type inference, phrase matching) |
| `loader.py` | Load raw text documents |
| `cleaner.py` | Text preprocessing/normalization |
| `term_loader.py` | Load food/herb terms from PostgreSQL for phrase matching |
| `neo4j_writer.py` | Batch Neo4j inserts, schema/constraints, dedup, quality audit |

## Sync Dosha CSV Rules (DB + Neo4j)

Keep SQL and Neo4j aligned with the CSV rule source:

```bash
python scripts/sync_dosha_rules.py --dry-run        # preview
python scripts/sync_dosha_rules.py                   # apply
python scripts/sync_dosha_rules.py --skip-db         # Neo4j only
python scripts/sync_dosha_rules.py --skip-kg         # SQL only
python scripts/sync_dosha_rules.py --upsert-missing-foods  # create missing food rows first
```

## Key Scripts (`scripts/`)

| Script | Purpose |
|--------|---------|
| `sync_dosha_rules.py` | Sync dosha rules from CSV → DB + Neo4j |
| `enrich_dosha_rules.py` | Enrich dosha rules from reference datasets (112 → 3,405) |
| `enrich_foods.py` | Enrich food records with Ayurvedic properties |
| `enrich_food_nutrition.py` | Add nutritional data to foods |
| `enrich_missing_nutrition.py` | Fill gaps in nutritional data |
| `seed_millets.py` | Seed millet foods into database |
| `seed_recipes.py` | Seed recipes into database |
| `load_herbs.py` | Load herb data into database |
| `merge_herbs.py` | Merge herb data from multiple sources |
| `observe_diet_metrics.py` | Debug/observe diet scoring metrics |
| `verify_diet_flow.py` | End-to-end diet generation verification |

## Security

- **Password hashing**: Argon2 (via passlib) — `app/core/security.py`
- **JWT**: HS256, 30-min TTL — `app/core/config.py`
- **Auth flow**: Supabase Auth (frontend) → FastAPI JWT (backend) with role claims
- **Audit**: All diet saves, overrides, and logins are logged to `audit_logs` table

# SYSTEM ARCHITECTURE REPORT — RasaCare Forensic Audit
**Audit Date:** 2026-05-16  
**Auditor:** Forensic Agent (Claude Code)  
**Status:** Stage 1 — Read-Only Forensic Audit

---

## 1. SYSTEM OVERVIEW

RasaCare is an Ayurvedic health platform providing Prakriti assessment and AI-generated personalized diet plans. It consists of:
- A **Next.js 14** frontend (App Router)
- A **FastAPI** backend (Python 3.11+)
- **Supabase** for PostgreSQL hosting and auth
- **Neo4j** knowledge graph (local/Docker)
- **XGBoost** ML model for food scoring and Prakriti classification

---

## 2. FRONTEND ARCHITECTURE

### 2.1 CRITICAL: Two Diverged Frontend Codebases

The repository contains **two complete, independently-runnable Next.js applications** with near-identical file trees:

| Aspect | Root tree (active) | `frontend/` tree |
|---|---|---|
| `package.json` name | `"dev"` | `"rasacare-frontend"` |
| Start command | `start_frontend.bat` → `npm run dev` from **root** | Standalone (not started) |
| `app/` routes | 22 TSX files | 22 TSX files — identical paths |
| `components/` | 17 TSX files | 17 TSX files |
| Status | **ACTIVE** | **Production candidate (newer)** |

**Files that diverge between trees:**
- `app/(auth)/register/page.tsx` — `frontend/` version is ~566 lines vs root ~130 lines
- `app/(auth)/login/page.tsx`
- `app/auth/callback/page.tsx`
- `components/features/DietGenerator.tsx`
- `lib/api.ts` — significant differences

**Verdict:** `frontend/` is the newer production-intended tree. The root tree is being actively run in local dev. Any fix applied to one tree does NOT propagate to the other. Risk of deploying stale code.

**Severity: HIGH** — `D:/Engineering Masala/Sem 7/RasaCare/Dev/package.json` vs `frontend/package.json`

### 2.2 Route Map (Root Tree — currently active)

```
/                                   app/page.tsx                    Landing page
/login                              app/(auth)/login/page.tsx
/register                           app/(auth)/register/page.tsx
/auth/callback                      app/auth/callback/page.tsx      OAuth redirect
/contact                            app/contact/page.tsx
/doctor/dashboard                   app/doctor/dashboard/page.tsx
/doctor/diet-generator              app/doctor/diet-generator/page.tsx
/doctor/herbs                       app/doctor/herbs/page.tsx
/doctor/audit                       app/doctor/audit/page.tsx
/doctor/prescriptions               app/doctor/prescriptions/page.tsx
/doctor/profile                     app/doctor/profile/page.tsx
/doctor/patient/[id]                app/doctor/patient/[id]/page.tsx
/doctor/patient/[id]/diet/new       app/doctor/patient/[id]/diet/new/page.tsx
/doctor/patient/[id]/diet/history   app/doctor/patient/[id]/diet/history/page.tsx
/patient/dashboard                  app/patient/dashboard/page.tsx
/patient/daily-plan                 app/patient/daily-plan/page.tsx
/patient/log                        app/patient/log/page.tsx
/patient/prescriptions              app/patient/prescriptions/page.tsx
/patient/profile                    app/patient/profile/page.tsx
```

### 2.3 Auth Flow

A **dual-JWT architecture** — users must authenticate twice:

1. **Supabase Auth** (front-channel): `@supabase/supabase-js` handles sign-in/OAuth. Tokens stored in Supabase session.
2. **Backend JWT** (application-channel): After Supabase auth, `backendAuth.loginWithSupabase()` exchanges credentials for a RasaCare-issued JWT stored in `localStorage` under key `rcBackendToken`.

**Role detection fallback chain** (`contexts/AuthContext.tsx:145`):
```
user_metadata.role → decoded backend token role → email.includes("doc") heuristic
```
The last fallback (`email.includes("doc")`) is fragile — any user with "doc" in their email gets DOCTOR role.

**Severity: MEDIUM** — `D:/Engineering Masala/Sem 7/RasaCare/Dev/contexts/AuthContext.tsx:145`

### 2.4 Middleware Is a Pass-Through No-Op

`middleware.ts:4-15` — The Next.js middleware matches all routes but performs no authentication check:
```typescript
// For MVP with client-side Firebase, we heavily rely on client-side checks,
export function middleware(request: NextRequest) {
    return NextResponse.next(); // No authentication enforcement
}
```
Comment still references **Firebase** — auth was replaced by Supabase but middleware was never updated. All `/doctor/*` and `/patient/*` routes have zero server-side protection.

**Severity: HIGH** — `D:/Engineering Masala/Sem 7/RasaCare/Dev/middleware.ts`

### 2.5 Demo Mode Issues

`lib/api.ts` has a pervasive demo mode toggle (`getIsDemo()`). The mock data file exports empty arrays:
```typescript
// lib/mockData.ts
export const MOCK_PATIENTS: any[] = [];
export const MOCK_DIETS: any[] = [];
```

Additionally, `generateDietPlan` uses `require("./mockData")` (line 375) — a CommonJS `require()` inside an ES module context that throws at runtime when demo mode is used for diet generation.

**Severity: MEDIUM** — `D:/Engineering Masala/Sem 7/RasaCare/Dev/lib/api.ts:375`

---

## 3. BACKEND API MAP

### 3.1 All Registered Endpoints
Base prefix: `/api/v1`

#### Auth (`/api/v1/auth`)
- `POST /auth/login/access-token` — OAuth2 password login, returns RasaCare JWT
- `POST /auth/login/supabase` — Exchange Supabase token for RasaCare JWT (Google OAuth)

#### Users (`/api/v1/users`)
- `GET /users` — List all users ⚠️ **NO ROLE CHECK — any authenticated user**
- `POST /users` — Create user ⚠️ **UNAUTHENTICATED — no auth required**
- `GET /users/me` — Get current user

#### Patients (`/api/v1/patients`)
- `GET /patients` — List doctor's patients
- `POST /patients` — Create patient
- `GET /patients/self` — Patient self-profile
- `GET /patients/{id}` — Get patient by ID
- `PUT /patients/{id}` — Update patient
- `GET /patients/{id}/diet` — Get patient's diet plans
- `POST /patients/link` — Link patient by code (doctor only)
- `POST /patients/self` — Sync patient self-profile (upsert)
- `GET /patients/{patient_id}/medical-histories` — List medical histories
- `GET /patients/{patient_id}/medical-histories/{history_id}` — Get single
- `POST /patients/{patient_id}/medical-histories` — Add medical history
- `PUT /patients/{patient_id}/medical-histories/{history_id}` — Update
- `DELETE /patients/{patient_id}/medical-histories/{history_id}` — Delete
- `GET /patients/{patient_id}/surgical-histories` — List surgical histories
- `GET /patients/{patient_id}/surgical-histories/{history_id}` — Get single
- `POST /patients/{patient_id}/surgical-histories` — Add surgical history
- `PUT /patients/{patient_id}/surgical-histories/{history_id}` — Update
- `DELETE /patients/{patient_id}/surgical-histories/{history_id}` — Delete

#### Diet (`/api/v1/diet`)
- `POST /diet/generate/{patient_id}` — Generate Ayurvedic diet plan
- `POST /diet/save-edited` — Save clinician-edited plan as new version
- `GET /diet/versions/{plan_id}` — List versions of a diet plan
- `GET /diet/compare/{plan_id}?version_a=&version_b=` — Diff two versions
- `POST /diet/utils/generate-pdf` — Generate diet PDF (WeasyPrint + Supabase Storage)
- `GET /diet/prescriptions` — Doctor: list all prescribed plans ⚠️ **NO PAGINATION**

#### ML (`/api/v1/ml`)
- `POST /ml/prakriti-predict` — Predict Prakriti from features (doctor only)
- `GET /ml/prakriti-questionnaire` — Get questionnaire spec (doctor only)
- `POST /ml/prakriti-predict-questionnaire` — Predict from questionnaire answers (doctor only)

#### Knowledge Graph (`/api/v1/kg`)
- `GET /kg/foods/aggravating/{dosha}`
- `GET /kg/foods/pacifying/{dosha}`
- `GET /kg/foods/increasing/{dosha}`
- `GET /kg/foods/reducing/{dosha}`
- `GET /kg/herbs/pacifying/{dosha}`
- `GET /kg/herbs/aggravating/{dosha}`
- `GET /kg/herbs/increasing/{dosha}`
- `GET /kg/herbs/reducing/{dosha}`
- `GET /kg/explain/{food}/{dosha}`
- `GET /kg/score/{food}/{prakriti}`
- `GET /kg/stats`

#### Foods (`/api/v1/foods`)
- `GET /foods` — List/search foods
- `POST /foods` — Create food (admin check via string `"admin"` not enum)

#### Herbs (`/api/v1/herbs`) — async (asyncpg)
- `GET /herbs`, `GET /herbs/search?q=`, `GET /herbs/{herb_id}`

#### Recipes (`/api/v1/recipes`) — async (asyncpg)
- `GET /recipes`, `GET /recipes/search?q=`, `GET /recipes/types`, `GET /recipes/{recipe_id}`

#### Audit (`/api/v1/audit`)
- `GET /audit/logs` ⚠️ **NO ROLE CHECK — any authenticated user can read all audit logs**

#### Adherence (`/api/v1/adherence`)
- `POST /adherence` — Create adherence log (patient only)
- `GET /adherence` — List adherence logs (patient only)
- `GET /adherence/daily-plan` — Get daily meal checklist

#### Doctor Profile (`/api/v1/doctor`)
- `GET /doctor/profile`, `POST /doctor/profile`, `PUT /doctor/profile`

#### Health
- `GET /` — Welcome message
- `GET /api/v1/health` — Health check

---

## 4. DATABASE SCHEMA

### 4.1 Supabase Tables (12 tables)

| Table | Key Columns | Notes |
|---|---|---|
| `users` | id (UUID), email, hashed_password, role (enum: admin/doctor/patient), created_at | Passwords hashed (bcrypt) |
| `patients` | id, user_id (FK, unique), doctor_id (FK users), name, age, dob, gender, phone (unique), prakriti, vikriti, allergies (JSON), conditions (JSON), patient_code (unique) | |
| `doctor_profiles` | id, user_id (FK), name, gender, contact_details | Optional extended profile |
| `foods` | id, name (unique), category, calories, protein, carbs, fats, fiber, glycemic_index, sodium_mg, potassium_mg, phosphorus_mg, calcium_mg, iron_mg, rasa (JSON), guna (JSON), virya, vipaka, dosha_effect (JSON), contraindications (JSON), pathya_for (JSON), apathya_for (JSON) | Core Ayurvedic food data |
| `herbs` | id, name, rasa (JSON), guna (JSON), virya, vipaka, pacify (JSON), aggravate (JSON), tridosha, prabhav (JSON) | |
| `recipes` | id, name, recipe_type, dosha_indicated (JSON), ingredients (JSON), method, benefits, region, calories | |
| `diet_plans` | id, patient_id (FK), doctor_id (FK), created_at, status (draft/prescribed) | Plan envelope |
| `diet_plan_versions` | id, diet_plan_id (FK), version_number, created_at, meal_plan (JSON), nutritional_summary (JSON), ayurvedic_analysis (JSON), warnings (JSON) | Immutable version history |
| `audit_logs` | id, user_id (no FK — just UUID), action, timestamp, details (JSON) | No referential integrity on user_id |
| `adherence_logs` | id, patient_id (FK), date, water_intake, bowel_movement, mood, sleep_quality, notes | |
| `medical_histories` | id, patient_id (FK), condition_name, icd_code, notes, diagnosed_on, is_active | |
| `surgical_histories` | id, patient_id (FK), procedure_name, surgery_date, surgeon, hospital, notes, is_active | |

**Note:** Supabase is used as the Postgres host only. The application uses SQLAlchemy ORM — NOT the Supabase client SDK for DB queries. Row-Level Security (RLS) is likely NOT enabled since the backend connects via a service-level `DATABASE_URL`, bypassing RLS policies.

### 4.2 Mixed Sync/Async DB Engines

The backend uses **two separate connection pools** for the same Postgres database:
- **Synchronous** (`backend/app/database.py`): SQLAlchemy + psycopg2 — used by auth, patients, diet, users, audit, adherence, doctor_profile
- **Asynchronous** (`backend/app/database_async.py`): SQLAlchemy async + asyncpg — used only by herbs and recipes routers

Under concurrent load, both pools connect independently. At Supabase free tier (20–25 max connections), this risks connection exhaustion.

**Severity: MEDIUM** — `backend/app/database.py`, `backend/app/database_async.py`

---

## 5. DEPLOYMENT ARCHITECTURE

### 5.1 Local Development

```
start_backend.bat  →  uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
start_frontend.bat →  npm run dev  (from project root, NOT frontend/)
docker-compose.yml →  Neo4j only (port 7474/7687)
```

Backend binds to `127.0.0.1` only — not accessible from other machines.

### 5.2 CRITICAL: Backend Vercel Config Is a Stub

`backend/vercel.json` contains only `{ "version": 2 }` — no routes, no build configuration, no Python runtime specification. Vercel cannot deploy the FastAPI backend from this file.

**File:** `D:/Engineering Masala/Sem 7/RasaCare/Dev/backend/vercel.json`  
**Severity: CRITICAL**

`backend/app/index.py` re-exports `app` from `main.py` for Vercel serverless function compatibility — but the `vercel.json` stub makes this file currently pointless.

### 5.3 CRITICAL: Environment Variable Documentation Gaps

| Variable | Root `.env.example` | `frontend/.env.example` | `backend/config.py` | Required? |
|---|---|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | ✅ | ✅ | — | Yes |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | ✅ | ✅ | — | Yes |
| `NEXT_PUBLIC_API_BASE_URL` | ✅ | ✅ | — | Yes |
| `NEXT_PUBLIC_HCAPTCHA_SITE_KEY` | ✅ | ✅ | — | Yes (blocks registration) |
| `NEXT_PUBLIC_API_BEARER_TOKEN` | ❌ | ✅ | — | Optional |
| `DATABASE_URL` | ❌ | ❌ | Yes | **Yes (backend fails without it)** |
| `SECRET_KEY` | ❌ | ❌ | Yes (default: `"unsafe-secret-key"`) | **Yes** |
| `SUPABASE_URL` | ❌ | ❌ | Yes | Yes (Supabase OAuth) |
| `SUPABASE_JWT_AUD` | ❌ | ❌ | Yes | Yes (Supabase OAuth) |
| `SUPABASE_KEY` | ❌ | ❌ | ❌ | Yes (PDF upload) |
| `NEO4J_URI` | ❌ | ❌ | Yes (default: `bolt://localhost:7687`) | Optional |
| `NEO4J_PASSWORD` | ❌ | ❌ | Yes (default: `"password"`) | Optional |

`DATABASE_URL`, `SECRET_KEY`, and `SUPABASE_URL` have no entry in any `.env.example` file. A new developer following the README cannot configure the backend. `SUPABASE_KEY` (for PDF upload) is entirely undocumented.

---

## 6. SECURITY FINDINGS

### CRITICAL

**ARCH-S1 — SECRET_KEY Defaults to `"unsafe-secret-key"`**  
*File:* `backend/app/core/config.py:45`  
If `SECRET_KEY` env var is not set, all JWTs are signed with a known-public key. Any attacker can forge valid authentication tokens.

**ARCH-S2 — `POST /users` Is Unauthenticated**  
*File:* `backend/app/routers/users.py:26-49`  
No `Depends(deps.get_current_active_user)`. Any unauthenticated caller can create users with arbitrary roles (including doctor, admin).

**ARCH-S3 — Vercel Deployment Config Is a Stub**  
*File:* `backend/vercel.json`  
No valid Vercel deployment configuration exists. Deploying to Vercel produces a broken/empty backend.

### HIGH

**ARCH-S4 — `GET /users` Missing Role Check**  
*File:* `backend/app/routers/users.py:13-23`  
Returns all users in the system. Any authenticated user (including patients) can enumerate all user accounts.

**ARCH-S5 — `GET /audit/logs` Missing Role Check**  
*File:* `backend/app/routers/audit.py:48-66`  
Any patient with a valid JWT can read the full system audit log including actions by other users.

**ARCH-S6 — No Server-Side Route Protection**  
*File:* `middleware.ts:4-15`  
All route protection is client-side only. Any user can access doctor routes if they disable JavaScript or craft direct HTTP requests.

**ARCH-S7 — OAuth Login Allows Self-Assignment of DOCTOR/ADMIN Role**  
*File:* `backend/app/routers/auth.py:82-88`  
`role` is taken from JWT `user_metadata` claim first. A user who manipulates Supabase user metadata can register as DOCTOR or ADMIN.

### MEDIUM

**ARCH-S8 — Role Fallback via Email Heuristic**  
*File:* `contexts/AuthContext.tsx:145`  
Last-resort role assignment uses `email.includes("doc")` — any user with "doc" in their email gets DOCTOR role.

---

## 7. END-TO-END PIPELINE MAP

```
Doctor clicks "Generate Diet Plan"
    │
    ▼
Frontend: api.generateDietPlan(patientId)
    → POST /api/v1/diet/generate/{patient_id}
    │
    ▼
backend/app/routers/diet.py (line ~41)
    → Validates patient exists
    → Checks doctor permission
    → Verifies patient.prakriti is set
    → Instantiates DietGenerator(db)
    │
    ▼
backend/app/services/diet/generator.py
    → PatientRepository.get(patient_id)     ← Postgres (sync SQLAlchemy)
    → FoodRepository.get_all()              ← Postgres (sync SQLAlchemy)
    → Three-tier dosha filter:
        1. Hard filter (exclude aggravating foods)
        2. Soft filter (prefer pacifying foods)
        3. Relaxed filter (fallback if pool too small)
    │
    ▼
backend/app/services/diet/scorer.py (FoodScorer)
    Component scores (sum = 1.0):
    ┌─────────────────────────────┬────────┐
    │ dosha_rule                  │  0.12  │ DoshaRulesEngine (CSV rules)
    │ taste_dosha                 │  0.08  │ Rasa-based compatibility matrix
    │ kg                          │  0.10  │ Neo4j KGService (0.0 if offline)
    │ nutrient                    │  0.08  │ Nutritional target comparison
    │ viruddha                    │  0.06  │ Incompatible combination penalties
    │ pathya_apathya              │  0.08  │ Disease-specific Wholesome/Unwholesome
    │ ml_model                    │  0.48  │ XGBoost scorer (dominant signal)
    └─────────────────────────────┴────────┘
    │
    ▼
backend/app/services/diet/optimizer.py (MealOptimizer)
    → Builds 3 meals (breakfast/lunch/dinner) from category composition rules
    │
    ▼
backend/app/services/diet/rules.py (KGRuleEngine)
    → Generates food-dosha conflict warnings
    │
    ▼
DietPlan + DietPlanVersion records → Postgres
AuditLog record → Postgres
    │
    ▼
Frontend renders plan
    → Doctor edits → POST /api/v1/diet/save-edited
        → New DietPlanVersion (audit trail preserved)
    → PDF → POST /api/v1/diet/utils/generate-pdf
        → WeasyPrint (stub on Windows without GTK3)
        → Upload to Supabase Storage 'prescriptions' bucket
        → Return URL (mock URL if Supabase unconfigured)
```

---

## 8. DEAD CODE / LEGACY COMPONENTS

| Component | Location | Status |
|---|---|---|
| `diet_engine_legacy.py` | `backend/app/services/` | No router imports it — dead |
| `backend/backend/` | `backend/backend/` | Nested backend directory — purpose unknown |
| `audit_logs.user_id` FK | `backend/app/models/audit_logger.py:11` | No FK — orphaned rows on user deletion |
| `doctor_profile` relationship | `backend/app/models/user.py:25,33` | Defined twice (copy-paste error) |
| Firebase reference in middleware | `middleware.ts:7` | Auth was replaced by Supabase, comment stale |

---

## SUMMARY TABLE

| # | Severity | Finding | File(s) |
|---|---|---|---|
| 1 | CRITICAL | `backend/vercel.json` is a stub — no valid Vercel deployment config | `backend/vercel.json` |
| 2 | CRITICAL | `DATABASE_URL`, `SECRET_KEY`, `SUPABASE_URL` absent from all `.env.example` files | `.env.example` |
| 3 | CRITICAL | `SECRET_KEY` defaults to `"unsafe-secret-key"` — JWTs forgeable | `backend/app/core/config.py:45` |
| 4 | HIGH | `POST /users` unauthenticated — anyone can create doctor/admin accounts | `routers/users.py:26-49` |
| 5 | HIGH | `GET /users` missing role check — any patient can enumerate all users | `routers/users.py:13-23` |
| 6 | HIGH | `GET /audit/logs` missing role check — any patient can read all audit logs | `routers/audit.py:48-66` |
| 7 | HIGH | No server-side route protection — middleware is a pass-through no-op | `middleware.ts:4-15` |
| 8 | HIGH | Two diverged frontend codebases; ambiguous which is production | `package.json` vs `frontend/package.json` |
| 9 | HIGH | OAuth login allows self-assignment of DOCTOR/ADMIN role | `routers/auth.py:82-88` |
| 10 | MEDIUM | `require()` in ESM context in demo diet generation will throw at runtime | `lib/api.ts:375` |
| 11 | MEDIUM | Role assigned via email-contains-"doc" heuristic as last fallback | `contexts/AuthContext.tsx:145` |
| 12 | MEDIUM | Dual sync+async DB pools may exhaust Supabase free-tier connections | `database.py`, `database_async.py` |
| 13 | MEDIUM | `prescriptions` Supabase Storage bucket not auto-created; PDF upload silently fails | `services/pdf_service.py:53` |
| 14 | MEDIUM | `SUPABASE_KEY` entirely absent from all `.env.example` files | `services/pdf_service.py:21` |
| 15 | MEDIUM | Legacy diet engine (`diet_engine_legacy.py`) never imported by routers | `services/diet_engine_legacy.py` |
| 16 | MEDIUM | WeasyPrint generates stub PDF on Windows without GTK3 | `services/pdf_service.py:27-38` |
| 17 | LOW | Duplicate `doctor_profile` relationship on User model | `models/user.py:25,33` |
| 18 | LOW | `audit_logs.user_id` has no FK — orphaned rows on user deletion | `models/audit_logger.py:11` |
| 19 | LOW | `foods` admin check uses bare string not enum | `routers/foods.py:39` |
| 20 | LOW | Middleware comment references Firebase (replaced by Supabase) | `middleware.ts:7` |

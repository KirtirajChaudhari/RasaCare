# TECHNICAL DEBT REPORT — RasaCare Forensic Audit
**Audit Date:** 2026-05-16  
**Auditor:** Forensic Agent (Claude Code)  
**Status:** Stage 1 — Read-Only Forensic Audit

---

## Executive Summary

The codebase has a substantial gap between declared architecture and implemented functionality. The most critical items are: `ClinicalConstraintEngine` as dead code (see CLINICAL_SAFETY_REPORT.md), a placeholder security bypass in authentication, a mock URL returned from PDF upload in non-Supabase environments, no rate limiting on any endpoint, and incomplete XGBoost model integration with near-zero predictive validity.

---

## TECHNICAL DEBT FINDINGS

### TD-001 — CRITICAL | ClinicalConstraintEngine Never Wired Into Production Pipeline
**Files:** `backend/app/services/diet/generator.py` (missing import), `backend/app/services/diet/clinical_constraints.py`

1,229 lines of condition/surgery handling code that produces zero output in any production path. The architectural diagram in `generator.py` comments lists it as "Layer 0" but the call sequence starts at Layer 1. Layer 0 is absent. See CS-001 in CLINICAL_SAFETY_REPORT.md for full clinical consequences.

---

### TD-002 — CRITICAL | Authentication Active-User Check Is a Placeholder
**File:** `backend/app/api/deps.py:44`

```python
def get_current_active_user(
    current_user: UserModel = Depends(get_current_user),
) -> UserModel:
    # MVP: All users are active
    return current_user
```

The `get_current_active_user` dependency — used by every protected router — performs no active/inactive/suspended/banned check. Any account, including locked or suspended accounts, receives full API access once a valid JWT is issued. Explicitly marked as MVP placeholder code that was never completed.

---

### TD-003 — HIGH | PDF Upload Returns Hardcoded Mock URL in Non-Supabase Environments
**File:** `backend/app/services/pdf_service.py:50`

```python
def upload_pdf(self, pdf_bytes: bytes, filename: str) -> str:
    if not self.supabase:
        return "http://localhost:8000/mock-url/" + filename
```

When `SUPABASE_URL` or `SUPABASE_KEY` environment variables are absent, every call to `/diet/utils/generate-pdf` returns a non-functional mock URL. No error raised, no warning logged — caller receives HTTP 200 with a fake URL. Doctors receive broken PDF links for patient prescriptions in any misconfigured environment.

Additionally, when WeasyPrint (GTK3) is unavailable, `generate_diet_pdf` returns a stub PDF with only the text `"Diet Plan PDF (GTK Missing)"` — silently, with no error (`pdf_service.py:28-38`).

---

### TD-004 — HIGH | Secret Key Has Insecure Default in Config
**File:** `backend/app/core/config.py:45`

```python
SECRET_KEY: str = os.getenv("SECRET_KEY", "unsafe-secret-key")
```

If `SECRET_KEY` is not set in the environment, the application silently uses `"unsafe-secret-key"` to sign all JWTs. Anyone who knows this default can forge valid authentication tokens. No startup assertion to fail fast if `SECRET_KEY` is absent or default.

---

### TD-005 — HIGH | No Rate Limiting on Any Endpoint
**Files:** `backend/app/main.py`, all router files

No usage of `slowapi`, `fastapi-limiter`, or any rate-limiting middleware. Unprotected endpoints include:
- `POST /api/v1/diet/generate/{patient_id}` — computationally expensive XGBoost + KG + DB pipeline
- `POST /api/v1/ml/prakriti-predict` — ML inference
- `POST /api/v1/auth/login/access-token` — authentication brute-force vector
- `POST /api/v1/auth/login/supabase` — OAuth token exchange

---

### TD-006 — HIGH | XGBoost ML Model Carries 48% Weight But Has Near-Zero Predictive Power
**Files:** `backend/app/services/diet/scorer.py:57`, `backend/app/services/diet/xgboost_scorer.py`

`DIET_WEIGHT_ML_MODEL = 0.48` (48% of composite score). Documented R²≈0.004 — explains essentially none of the variance in food suitability. When model files are absent, scorer silently returns `ml_component = 0.0`, which reduces effective weight of all other components without any warning. Fallback neutral value (50.0 raw → 0.0 normalized) silently eliminates the largest scoring component.

---

### TD-007 — HIGH | Foods Router Admin Check Uses String Instead of Enum
**File:** `backend/app/routers/foods.py:40`

```python
if current_user.role != "admin":
    raise HTTPException(status_code=403, detail="Not enough permissions")
```

All other routers use `current_user.role != UserRole.ADMIN` (enum comparison). If `UserRole.ADMIN.value` ever changes from `"admin"`, this check silently breaks — no user can create foods, or any authenticated user can.

---

### TD-008 — MEDIUM | Patient Age Not Validated
**Files:** `backend/app/models/patient.py`, `backend/app/schemas/patient.py`

`Patient.age` is a plain `Column(Integer)` with no constraint. No Pydantic validator enforces a realistic range (0–120). The diet generator uses `patient.age` directly for age/season modulation at `scorer.py:248`.

---

### TD-009 — MEDIUM | Prakriti Field Free-Text, No Controlled Vocabulary
**Files:** `backend/app/models/patient.py`, `backend/app/services/diet/generator.py:91`

`Patient.prakriti` is a free-text string. Inputs like `"pitta kapha"` (space instead of dash) or `"vata"` (lowercase) silently fall through to the tridoshic default `["Vata", "Pitta", "Kapha"]`. No API-level validation enforces a controlled vocabulary.

---

### TD-010 — MEDIUM | Prakriti Assessment Has No Clinical Validation Disclosure
**Files:** `backend/app/ml/questionnaire.py`, `backend/app/routers/ml.py`

The questionnaire-based Prakriti assessment has not been clinically validated against gold-standard protocols (pulse diagnosis, physical examination). No baseline accuracy disclosure in API responses.

---

### TD-011 — MEDIUM | Supabase OAuth Login Allows Self-Assignment of DOCTOR/ADMIN Role
**File:** `backend/app/routers/auth.py:82-88`

```python
meta_role = (claims.get("user_metadata") or {}).get("role")
raw_role = payload.role or meta_role or "patient"
```

`role` is taken from the JWT `user_metadata` claim. A user who can manipulate their Supabase user metadata could register as `DOCTOR` or `ADMIN` by setting `user_metadata.role = "doctor"` at OAuth signup. No backend allowlist or admin approval step for elevated role creation via OAuth.

---

### TD-012 — MEDIUM | Legacy Diet Engine Still Present
**File:** `backend/app/services/diet_engine_legacy.py`

A legacy diet engine file exists alongside the new modular pipeline. No current router imports it, but its presence creates confusion and adds dead surface area.

---

### TD-013 — MEDIUM | Prescriptions Endpoint Has No Pagination
**File:** `backend/app/routers/diet.py:375`

`GET /diet/prescriptions` returns ALL diet plans for a doctor with no pagination (no `skip/limit`, no total count). Combined with no rate limiting (TD-005), a potential denial-of-service vector for doctors with large patient loads.

---

### TD-014 — LOW | `datetime.utcnow` Deprecation
**Files:** `backend/app/models/patient.py:28`, `backend/app/models/medical_history.py:73`, `backend/app/models/surgical_history.py:67`

`datetime.utcnow` is deprecated in Python 3.12+ in favor of `datetime.now(timezone.utc)`. The diet router uses the correct form but model defaults still use the deprecated form.

---

### TD-015 — LOW | XGBoost Digestibility Feature Hardcoded to 0.5
**File:** `backend/app/services/diet/xgboost_scorer.py:127`

```python
# 20. Digestibility (1)
features.append(0.5)  # Default neutral digestibility
```

The 20th feature in the XGBoost feature vector is permanently 0.5 for every food. If training data used actual digestibility values, this is a systematic train/inference distribution shift.

---

## TODO/FIXME Inventory

| Location | Text | Severity |
|---|---|---|
| `backend/app/api/deps.py:44` | `# MVP: All users are active` | CRITICAL |
| `backend/app/services/pdf_service.py:50` | Mock URL returned silently | HIGH |
| `backend/app/services/diet/clinical_constraints.py:890` | `"""IBS — advisory low-FODMAP guidance (no food-level flags yet)."""` | MEDIUM |
| `backend/app/services/diet/clinical_constraints.py:1051` | `# No food-level flags for spice currently; advisory warning` | MEDIUM |
| `backend/app/services/diet/xgboost_scorer.py:127` | `# Default neutral digestibility` | LOW |

---

## Summary Table

| ID | Severity | Finding | File(s) |
|---|---|---|---|
| TD-001 | CRITICAL | ClinicalConstraintEngine dead code | `generator.py`, `clinical_constraints.py` |
| TD-002 | CRITICAL | Active-user check is MVP placeholder | `api/deps.py:44` |
| TD-003 | HIGH | PDF upload returns mock URL, no error raised | `services/pdf_service.py:50` |
| TD-004 | HIGH | SECRET_KEY defaults to `"unsafe-secret-key"` | `core/config.py:45` |
| TD-005 | HIGH | No rate limiting on any endpoint | `main.py`, all routers |
| TD-006 | HIGH | XGBoost at 48% weight, R²≈0.004 | `scorer.py:57` |
| TD-007 | HIGH | Foods POST admin check uses string not enum | `routers/foods.py:40` |
| TD-008 | MEDIUM | Patient age not validated (no 0–120 range) | `models/patient.py` |
| TD-009 | MEDIUM | Prakriti free-text, no controlled vocabulary | `models/patient.py` |
| TD-010 | MEDIUM | Prakriti assessment lacks clinical validation disclosure | `routers/ml.py` |
| TD-011 | MEDIUM | OAuth allows self-assignment of DOCTOR/ADMIN role | `routers/auth.py:82-88` |
| TD-012 | MEDIUM | Legacy diet engine file still present | `services/diet_engine_legacy.py` |
| TD-013 | MEDIUM | Prescriptions endpoint has no pagination | `routers/diet.py:375` |
| TD-014 | LOW | `datetime.utcnow` deprecated in Python 3.12 | `models/patient.py:28` |
| TD-015 | LOW | XGBoost digestibility feature hardcoded to 0.5 | `xgboost_scorer.py:127` |

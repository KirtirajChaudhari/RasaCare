from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
from app.core.config import settings
from app.routers import (
    adherence,
    audit,
    auth,
    diet,
    foods,
    herbs,
    internal,
    kg,
    medical_history,
    ml,
    patients,
    recipes,
    stats,
    surgical_history,
    users,
)
from app.middleware.audit import PhiAuditMiddleware
from app.services.diet.scorer import resolve_weights

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    redirect_slashes=False,
)

app.add_middleware(PhiAuditMiddleware)

# Set all CORS enabled origins
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "https://rasacare.app",
            "https://www.rasacare.app",
            "https://rasa-care.vercel.app",
            "https://rasacare.onrender.com",
            "http://localhost:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(internal.router, prefix=f"{settings.API_V1_STR}/internal", tags=["internal"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["users"])
app.include_router(patients.router, prefix=f"{settings.API_V1_STR}/patients", tags=["patients"])
app.include_router(foods.router, prefix=f"{settings.API_V1_STR}/foods", tags=["foods"])
app.include_router(herbs.router, prefix=f"{settings.API_V1_STR}/herbs", tags=["herbs"])
app.include_router(recipes.router, prefix=f"{settings.API_V1_STR}/recipes", tags=["recipes"])
app.include_router(stats.router, prefix=f"{settings.API_V1_STR}/stats", tags=["stats"])
app.include_router(diet.router, prefix=f"{settings.API_V1_STR}/diet", tags=["diet"])
app.include_router(ml.router, prefix=f"{settings.API_V1_STR}/ml", tags=["ml"])
app.include_router(kg.router, prefix=f"{settings.API_V1_STR}/kg", tags=["kg"])
app.include_router(audit.router, prefix=f"{settings.API_V1_STR}/audit", tags=["audit"])
app.include_router(adherence.router, prefix=f"{settings.API_V1_STR}/adherence", tags=["adherence"])
app.include_router(medical_history.router, prefix=f"{settings.API_V1_STR}/patients", tags=["medical-history"])
app.include_router(surgical_history.router, prefix=f"{settings.API_V1_STR}/patients", tags=["surgical-history"])

# Doctor Profiles
from app.routers import doctor_profile
app.include_router(doctor_profile.router, prefix=f"{settings.API_V1_STR}/doctor", tags=["doctor"])

# Clinical conditions + pathya/apathya rules
from app.routers.clinical import router as clinical_router
app.include_router(clinical_router, prefix=f"{settings.API_V1_STR}/clinical", tags=["clinical"])


@app.on_event("startup")
def on_startup() -> None:
    # Idempotent column add (no alembic step on deploy). Rows that predate email/password
    # sign-up were all created by Google sign-in, hence the 'google' default.
    try:
        from sqlalchemy import text
        from app.database import engine
        with engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS auth_providers VARCHAR NOT NULL DEFAULT 'google'"
            ))
    except Exception as exc:
        logger.error("Could not ensure users.auth_providers column: %s", exc)

    weights = resolve_weights()
    logger.info("Diet ranking active normalized weights: %s", weights)

    # Pre-load Prakriti ML model so the first prediction request isn't slow.
    try:
        from app.ml.inference import _ensure_model
        _ensure_model()
        logger.info("Prakriti ML model loaded into memory.")
    except Exception as exc:
        logger.warning("Could not pre-load Prakriti model at startup: %s", exc)

    # Pre-load XGBoost diet scorer singleton (pickle.load once, reused every generation).
    try:
        from app.services.diet.scorer import _ensure_ml_scorer
        ml = _ensure_ml_scorer()
        if ml:
            logger.info("XGBoost diet scorer singleton loaded.")
        else:
            logger.info("XGBoost diet scorer not available (model files absent).")
    except Exception as exc:
        logger.warning("Could not pre-load XGBoost diet scorer: %s", exc)

    # Warm the in-memory food cache from DB.
    try:
        from app.database import SessionLocal
        from app.services.diet.repository import warm_food_cache
        db = SessionLocal()
        try:
            warm_food_cache(db)
            logger.info("Food cache warmed.")
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Could not warm food cache at startup: %s", exc)

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "RasaCare API", "version": "1.0.0"}

@app.get("/")
def root():
    return {"status": "ok", "message": "RasaCare API is running"}

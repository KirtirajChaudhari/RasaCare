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
    kg,
    medical_history,
    ml,
    patients,
    recipes,
    surgical_history,
    users,
)
from app.services.diet.scorer import resolve_weights

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    redirect_slashes=False,
)

# Set all CORS enabled origins
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[0-1])\.\d+\.\d+)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["users"])
app.include_router(patients.router, prefix=f"{settings.API_V1_STR}/patients", tags=["patients"])
app.include_router(foods.router, prefix=f"{settings.API_V1_STR}/foods", tags=["foods"])
app.include_router(herbs.router, prefix=f"{settings.API_V1_STR}/herbs", tags=["herbs"])
app.include_router(recipes.router, prefix=f"{settings.API_V1_STR}/recipes", tags=["recipes"])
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
def log_diet_ranking_weights() -> None:
    weights = resolve_weights()
    logger.info("Diet ranking active normalized weights: %s", weights)

@app.get("/")
def read_root():
    return {"message": "Welcome to RasaCare Backend API"}

@app.get(f"{settings.API_V1_STR}/health")
def health_check():
    return {"status": "ok"}

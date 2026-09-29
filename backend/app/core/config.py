import os
import json
from pathlib import Path
from dotenv import load_dotenv

# 1. Determine base directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE_PATH = BASE_DIR / ".env"

# 2. Load .env file explicitly
load_dotenv(ENV_FILE_PATH)

from pydantic_settings import BaseSettings

def _parse_cors_origins() -> list[str]:
    default_origins = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]
    raw_origins = os.getenv("BACKEND_CORS_ORIGINS", "").strip()
    if not raw_origins:
        return default_origins

    try:
        parsed = json.loads(raw_origins)
        if isinstance(parsed, list):
            configured = [str(origin).strip() for origin in parsed if str(origin).strip()]
        else:
            configured = []
    except json.JSONDecodeError:
        configured = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

    return list(dict.fromkeys(default_origins + configured))

class Settings(BaseSettings):
    PROJECT_NAME: str = "RasaCare Backend"
    API_V1_STR: str = "/api/v1"

    # Runtime environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    # Security — SECRET_KEY must be set in .env; app will not start without it
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Neo4j (Knowledge Graph)
    # AuraDB exports NEO4J_USERNAME; local uses NEO4J_USER — accept both
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER") or os.getenv("NEO4J_USERNAME", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "password")
    NEO4J_DATABASE: str = os.getenv("NEO4J_DATABASE", "neo4j")

    # Diet ranking weights (Score -> Rank -> Compose) — 7 components (sum to 1.0)
    DIET_WEIGHT_DOSHA_RULE: float = float(os.getenv("DIET_WEIGHT_DOSHA_RULE", "0.12"))
    DIET_WEIGHT_TASTE_DOSHA: float = float(os.getenv("DIET_WEIGHT_TASTE_DOSHA", "0.08"))
    DIET_WEIGHT_KG: float = float(os.getenv("DIET_WEIGHT_KG", "0.10"))
    DIET_WEIGHT_NUTRIENT: float = float(os.getenv("DIET_WEIGHT_NUTRIENT", "0.08"))
    DIET_WEIGHT_VIRUDDHA: float = float(os.getenv("DIET_WEIGHT_VIRUDDHA", "0.06"))
    DIET_WEIGHT_PATHYA_APATHYA: float = float(os.getenv("DIET_WEIGHT_PATHYA_APATHYA", "0.08"))
    DIET_WEIGHT_ML_MODEL: float = float(os.getenv("DIET_WEIGHT_ML_MODEL", "0.48"))

    # Supabase (for OAuth token verification)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_JWT_AUD: str = os.getenv("SUPABASE_JWT_AUD", "authenticated")

    # Only this email may be granted the ADMIN role through /auth/login/supabase
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL") or os.getenv("NEXT_PUBLIC_ADMIN_EMAIL", "")

    # Internal webhook secret — shared with Supabase Database Webhook
    INTERNAL_WEBHOOK_SECRET: str = os.getenv("INTERNAL_WEBHOOK_SECRET", "")

    # CORS
    BACKEND_CORS_ORIGINS: list[str] = _parse_cors_origins()

    class Config:
        case_sensitive = True


settings = Settings()

# S-02: Fail at startup if SECRET_KEY is missing or using the insecure placeholder.
# Generate a key with: python -c "import secrets; print(secrets.token_hex(32))"
_UNSAFE_KEYS = {"", "unsafe-secret-key", "your_secret_key_here"}
if settings.SECRET_KEY in _UNSAFE_KEYS:
    raise RuntimeError(
        "SECRET_KEY is not configured. Set it in backend/.env before starting.\n"
        "Generate a secure key: python -c \"import secrets; print(secrets.token_hex(32))\""
    )

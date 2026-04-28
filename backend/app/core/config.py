import os
from pathlib import Path
from dotenv import load_dotenv

# 1. Determine base directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE_PATH = BASE_DIR / ".env"

# 2. Load .env file explicitly
load_dotenv(ENV_FILE_PATH)

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "RasaCare Backend"
    API_V1_STR: str = "/api/v1"
    
    # Database - Read from os.environ, fail if missing
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "unsafe-secret-key")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Neo4j (Knowledge Graph)
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "password")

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

    # CORS
    # CORS
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]
    
    class Config:
        case_sensitive = True

settings = Settings()

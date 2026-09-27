from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

# Force psycopg2 dialect so SQLAlchemy 2.x doesn't default to psycopg (v3)
SQLALCHEMY_DATABASE_URL = (
    settings.DATABASE_URL
    .replace("postgres://", "postgresql://")
    .replace("postgresql://", "postgresql+psycopg2://")
)

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

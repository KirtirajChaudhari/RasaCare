"""Simple database connection test without app imports."""
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load .env from backend directory
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

db_url = os.getenv("DATABASE_URL", "")
if not db_url:
    print("ERROR: DATABASE_URL not found")
    exit(1)

# Remove asyncpg driver if present
if "+asyncpg" in db_url:
    db_url = db_url.replace("+asyncpg", "")

print(f"Connecting to DB...")

engine = create_engine(db_url, pool_pre_ping=True)

try:
    with engine.connect() as conn:
        result = conn.execute(text("SELECT count(*) FROM foods"))
        count = result.scalar()
        print(f"SUCCESS: Connected to DB")
        print(f"Foods in database: {count}")
except Exception as e:
    print(f"ERROR: {e}")
    exit(1)

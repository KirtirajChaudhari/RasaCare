"""Add missing Ayurvedic columns to foods table."""
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

db_url = os.getenv("DATABASE_URL", "").replace("+asyncpg", "")
conn = psycopg2.connect(db_url)
cur = conn.cursor()

# Add missing columns
columns_to_add = [
    ("derived_guna", "JSONB DEFAULT '[]'::jsonb"),
    ("is_abhishyandi", "BOOLEAN DEFAULT FALSE"),
    ("ama_forming", "BOOLEAN DEFAULT FALSE"),
    ("pathya_for", "JSONB DEFAULT '[]'::jsonb"),
    ("apathya_for", "JSONB DEFAULT '[]'::jsonb"),
]

for col_name, col_def in columns_to_add:
    try:
        cur.execute(f"ALTER TABLE foods ADD COLUMN IF NOT EXISTS {col_name} {col_def}")
        print(f"Added column: {col_name}")
    except Exception as e:
        print(f"Column {col_name}: {e}")

conn.commit()
print("\nMigration complete!")

cur.close()
conn.close()

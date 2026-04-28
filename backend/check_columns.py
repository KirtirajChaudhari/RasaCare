"""Get foods table columns."""
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

db_url = os.getenv("DATABASE_URL", "").replace("+asyncpg", "")
conn = psycopg2.connect(db_url)
cur = conn.cursor()

cur.execute("""
    SELECT column_name 
    FROM information_schema.columns 
    WHERE table_name = 'foods' 
    ORDER BY ordinal_position
""")

columns = [r[0] for r in cur.fetchall()]
print("Available columns in foods table:")
for col in columns:
    print(f"  - {col}")

cur.close()
conn.close()

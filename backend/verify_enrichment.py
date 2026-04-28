"""Verify enrichment in database."""
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

db_url = os.getenv("DATABASE_URL", "").replace("+asyncpg", "")
conn = psycopg2.connect(db_url)
cur = conn.cursor()

# 1. Count enriched foods
cur.execute("SELECT COUNT(*) FROM foods WHERE enrichment_confidence IS NOT NULL")
print(f"Total enriched: {cur.fetchone()[0]}")

# 2. Abhishyandi count
cur.execute("SELECT COUNT(*) FROM foods WHERE is_abhishyandi = true")
print(f"Abhishyandi foods: {cur.fetchone()[0]}")

# 3. Ama-forming count
cur.execute("SELECT COUNT(*) FROM foods WHERE ama_forming = true")
print(f"Ama-forming foods: {cur.fetchone()[0]}")

# 4. PRAMEHA apathya count
cur.execute("SELECT COUNT(*) FROM foods WHERE apathya_for ? 'PRAMEHA'")
print(f"PRAMEHA apathya foods: {cur.fetchone()[0]}")

# 5. Sample 3 enriched foods
print("\nSample enriched foods:")
cur.execute("""
    SELECT name, rasa, guna, virya, vipaka, is_abhishyandi, pathya_for, apathya_for
    FROM foods
    WHERE enrichment_confidence = 'HIGH'
    LIMIT 3
""")
for row in cur.fetchall():
    print(f"  {row[0]}:")
    print(f"    rasa={row[1]}, guna={row[2]}, virya={row[3]}, vipaka={row[4]}")
    print(f"    abhishyandi={row[5]}")
    print(f"    pathya={row[6]}")
    print(f"    apathya={row[7]}")

cur.close()
conn.close()

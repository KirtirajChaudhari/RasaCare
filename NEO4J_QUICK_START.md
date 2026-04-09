# 🚀 Neo4j Quick Start - Get Running in 5 Minutes

## For Windows Users (Fastest Way)

### Step 1: Run the Setup Script
```bash
cd "d:\Engineering Masala\Sem 7\RasaCare\Dev"
setup_neo4j.bat
```
Then select option: **1. Start Neo4j (Docker)**

### Step 2: Wait for Neo4j to Start
The container needs 10-15 seconds to fully initialize. You'll see:
```
neo4j    | Remote interface available at http://localhost:7474
neo4j    | Connection data: ServerAddress{address=[localhost, 7474]}
```

### Step 3: Initialize Knowledge Graph
Back in setup_neo4j.bat, select: **3. Initialize Knowledge Graph**

This runs:
```bash
python backend/scripts/init_kg.py
```

### Step 4: Verify It Works
In setup_neo4j.bat, select: **5. Check Neo4j Status**

Should show:
```
STATUS   Erestartsys
rasacare-neo4j   running
```

### Step 5: View Data
Browser: http://localhost:7474
- Username: **neo4j**
- Password: **rasacare**

---

## For Linux/Mac Users

```bash
cd "/d/Engineering Masala/Sem 7/RasaCare/Dev"

# Start Neo4j
docker-compose up -d neo4j

# Wait 10-15 seconds for startup
sleep 15

# Initialize knowledge graph
python backend/scripts/init_kg.py

# Verify
curl http://localhost:7474
```

---

## Test It Works

### Via Browser
- Visit: http://localhost:7474
- Click "Database Information" to see stats
- Run query in browser:
```cypher
MATCH (f:Food)-[r:RELATION]->(d:Dosha {name: "Vata"})
RETURN f.name LIMIT 5
```

### Via Backend API
```bash
# Get stats
curl http://localhost:8000/api/v1/kg/stats

# Get foods that pacify Vata
curl http://localhost:8000/api/v1/kg/foods/pacifying/Vata

# Get herbs that aggravate Pitta
curl http://localhost:8000/api/v1/kg/herbs/aggravating/Pitta
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| **"Container already in use"** | `docker-compose down` then try again |
| **"Connection refused"** | Wait 15 seconds for Neo4j to start |
| **"Invalid credentials"** | Check `.env`: NEO4J_PASSWORD=rasacare |
| **"Can't find docker-compose"** | Navigate to project root folder first |
| **"Port 7687 already in use"** | Stop other Neo4j: `docker ps` then `docker stop <id>` |

---

## What Was Installed

✅ **docker-compose.yml** - Configuration for containerized Neo4j
✅ **backend/scripts/init_kg.py** - Knowledge graph initialization script
✅ **NEO4J_SETUP.md** - Full documentation with advanced setup options
✅ **setup_neo4j.bat** - Interactive setup wizard for Windows

---

## Data Added to Neo4j

- **25 Foods** (rice, wheat, ghee, milk, turmeric, etc.)
- **10 Herbs** (ashwagandha, brahmi, triphala, neem, etc.)
- **3 Doshas** (Vata, Pitta, Kapha)
- **100+ Relationships** with sources (Charaka Samhita, Sushruta Samhita, etc.)

**Example Knowledge:**
- Rice pacifies Vata (Charaka Samhita)
- Ghee pacifies Pitta (Sushruta Samhita)
- Turmeric pacifies Pitta & Kapha (Charaka Samhita)
- Chili pacifies Kapha (Charaka Samhita)

---

## Next Steps

1. ✅ Start Neo4j: `docker-compose up -d neo4j`
2. ✅ Initialize: `python backend/scripts/init_kg.py`
3. ✅ Test: Visit http://localhost:7474
4. 📝 Optional: Customize diet weights in `.env`
5. 🚀 Optional: Deploy Neo4j to cloud (see NEO4J_SETUP.md)

---

## Useful Commands

```bash
# View Neo4j logs
docker-compose logs -f neo4j

# Stop Neo4j
docker-compose down

# Delete all data and restart
docker-compose down -v && docker-compose up -d neo4j

# Execute Cypher query directly
docker exec rasacare-neo4j cypher-shell -u neo4j -p rasacare \
  "MATCH (n) RETURN COUNT(n) AS total_nodes"

# Reinitialize knowledge graph (clears old data)
python backend/scripts/init_kg.py --clear
```

---

## What Neo4j Does in RasaCare

The Knowledge Graph is used by the diet generation engine to:

1. **Find foods that pacify/aggravate doshas** - Filters food suggestions
2. **Score foods** - Assigns positive/negative scores based on contraindications
3. **Generate warnings** - Alerts when selected foods may conflict with patient's constitution
4. **Explain recommendations** - Shows why certain foods are/aren't recommended with source citations

**Example Usage in Code:**
```python
from app.services.kg_service import KGService

kg = KGService()
# Get foods that are good for Vata-Pitta constitution
vata_foods = kg.get_foods_pacifying_dosha("Vata")
pitta_foods = kg.get_foods_pacifying_dosha("Pitta")

# Score a food for this patient
score = kg.score_food("turmeric", "Vata-Pitta")

# Explain why turmeric is recommended
explanations = kg.explain_food_dosha("turmeric", "Pitta")
# Returns: [{"food": "turmeric", "relation": "pacifies", "dosha": "Pitta", "source": "Charaka Samhita"}]

kg.close()
```

---

## Advanced: Cloud Deployment

See **NEO4J_SETUP.md** for:
- Neo4j Aura (managed cloud)
- Self-hosted VPS setup
- Performance tuning
- Backup strategies

---

**Questions?** Check NEO4J_SETUP.md for full documentation!

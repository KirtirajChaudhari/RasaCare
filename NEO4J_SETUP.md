# 🚀 Neo4j Knowledge Graph Setup Guide

## Overview

RasaCare uses **Neo4j** to store Ayurvedic medical knowledge as a graph database. This guide covers setting up Neo4j for development/production.

**Quick Facts:**
- **Database:** Neo4j 5.16 (Community Edition)
- **Default Port:** 7687 (Bolt protocol) / 7474 (Web UI)
- **Default Credentials:** neo4j / rasacare
- **Purpose:** Stores food/herb relationships with doshas (Vata, Pitta, Kapha)

---

## Option 1: Docker Setup (Recommended for Development) 🐳

### Prerequisites
- Docker & Docker Compose installed

### Quick Start

```bash
# 1. Navigate to project root
cd /d/Engineering\ Masala/Sem\ 7/RasaCare/Dev

# 2. Start Neo4j container
docker-compose up -d neo4j

# 3. Wait for Neo4j to be ready (~10 seconds)
docker-compose logs -f neo4j

# 4. Initialize the knowledge graph with data
python backend/scripts/init_kg.py

# 5. Verify setup
curl http://localhost:7474  # Should return HTTP 200
```

### Accessing Neo4j

- **Web Browser:** http://localhost:7474
- **Username:** neo4j
- **Password:** rasacare
- **Bolt Connection:** bolt://localhost:7687

### Common Commands

```bash
# Stop Neo4j
docker-compose down

# Stop and remove data
docker-compose down -v

# View logs
docker-compose logs -f neo4j

# Execute Cypher query
docker exec rasacare-neo4j cypher-shell -u neo4j -p rasacare "MATCH (n) RETURN COUNT(n)"
```

---

## Option 2: Local Installation (Windows 11) 🪟

### Download & Install

1. **Download Neo4j Desktop**
   - Go to https://neo4j.com/download/
   - Download Neo4j Desktop for Windows
   - Install and launch

2. **Create a Local Database**
   - Click "Create" → "Local DBMS"
   - Name: `RasaCare`
   - Version: 5.16 (or latest 5.x)
   - Password: `rasacare`
   - Create

3. **Start the Database**
   - Click the "Start" button
   - Wait for status to show "Running"

4. **Open Neo4j Browser**
   - Click "Open" button
   - You'll be taken to http://localhost:7474
   - Login with neo4j / rasacare

### Initialize Knowledge Graph

```bash
# From project root
python backend/scripts/init_kg.py --uri "bolt://localhost:7687" --user neo4j --password rasacare
```

---

## Option 3: Neo4j Cloud (Production) ☁️

### Using Neo4j Aura (Managed Cloud)

1. **Sign Up**
   - Go to https://aura.neo4j.io/
   - Create a free account

2. **Create Instance**
   - Click "Create database"
   - Select "Free" tier
   - Name: `RasaCare`
   - Region: Closest to your users
   - Create

3. **Get Connection Details**
   - Copy the Connection URI (looks like: `neo4j+s://xxxxx.databases.neo4j.io`)
   - Save the username and password

4. **Update Environment Variables**
   ```bash
   # In backend/.env
   NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_password_here
   ```

5. **Initialize (connects to cloud)**
   ```bash
   python backend/scripts/init_kg.py \
     --uri "neo4j+s://xxxxx.databases.neo4j.io:7687" \
     --user neo4j \
     --password your_password_here
   ```

---

## Data Model

### Nodes

- **Food** - Ayurvedic food items
  ```cypher
  MATCH (f:Food) RETURN f LIMIT 5
  ```

- **Herb** - Medicinal herbs
  ```cypher
  MATCH (h:Herb) RETURN h LIMIT 5
  ```

- **Dosha** - Three constitutional types
  ```cypher
  MATCH (d:Dosha) RETURN d
  ```

### Relationships

**Type:** `RELATION` with properties:
- `type`: "aggravates" | "pacifies" | "increases" | "reduces"
- `source`: "Charaka Samhita" | "Sushruta Samhita" | "Classical Ayurveda"

**Example Queries:**
```cypher
# Foods that pacify Vata
MATCH (f:Food)-[r:RELATION {type: "pacifies"}]->(d:Dosha {name: "Vata"})
RETURN f.name, r.source

# Herbs that aggravate Kapha
MATCH (h:Herb)-[r:RELATION {type: "aggravates"}]->(d:Dosha {name: "Kapha"})
RETURN h.name, r.source
```

---

## Troubleshooting

### Connection Refused

```
neo4j.exceptions.ServiceUnavailable: Unable to connect to bolt://localhost:7687
```

**Solution:**
- Ensure Neo4j is running: `docker-compose ps` or check Neo4j Desktop
- Check port isn't blocked: `netstat -an | grep 7687`
- Verify credentials in `.env`

### "MERGE" Constraint Violations

```
Neo.ClientError.Schema.ConstraintValidationFailed
```

**Solution:**
```bash
# Clear and reinitialize
python backend/scripts/init_kg.py --clear
```

### Memory Issues in Docker

Edit `docker-compose.yml`:
```yaml
environment:
  NEO4J_server__memory__heap__max__size: "2G"  # Increase if needed
```

### Can't Login to Web UI

- Default: neo4j / rasacare
- If changed in docker-compose, use those credentials instead
- Reset: `docker-compose down -v && docker-compose up -d neo4j`

---

## Integration with Backend

The backend connects automatically via `kg_service.py`:

```python
from app.services.kg_service import KGService

service = KGService()
foods = service.get_foods_pacifying_dosha("Vata")
warnings = service.get_kg_warnings_for_foods(["Rice", "Ghee"], "Vata-Pitta")
service.close()
```

### Available Endpoints

```bash
# Get foods by dosha effect
GET http://localhost:8000/api/v1/kg/foods/pacifying/Vata
GET http://localhost:8000/api/v1/kg/foods/aggravating/Pitta

# Get herbs
GET http://localhost:8000/api/v1/kg/herbs/pacifying/Kapha

# Explain food-dosha relationship with sources
GET http://localhost:8000/api/v1/kg/explain/Turmeric/Pitta

# Get knowledge graph statistics
GET http://localhost:8000/api/v1/kg/stats
```

---

## Environment Configuration

Add to `backend/.env`:

```bash
# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687          # For Docker/Local
NEO4J_USER=neo4j
NEO4J_PASSWORD=rasacare

# Cloud example:
# NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io:7687
```

---

## Performance Tuning

### For Production

**Indexes:**
```cypher
CREATE INDEX food_name IF NOT EXISTS FOR (f:Food) ON (f.name);
CREATE INDEX herb_name IF NOT EXISTS FOR (h:Herb) ON (h.name);
CREATE INDEX dosha_name IF NOT EXISTS FOR (d:Dosha) ON (d.name);
```

**Memory Configuration:**
```yaml
# docker-compose.yml
NEO4J_server__memory__heap__initial__size: "1G"
NEO4J_server__memory__heap__max__size: "4G"
NEO4J_server__memory__pagecache__size: "2G"
```

### Query Optimization
```cypher
# Use EXPLAIN to analyze queries
EXPLAIN MATCH (f:Food)-[r:RELATION]->(d:Dosha)
WHERE d.name = "Vata"
RETURN f.name
```

---

## Backup & Restore

### Docker

```bash
# Backup
docker exec rasacare-neo4j neo4j-admin database dump neo4j > backup.dump

# Restore
docker exec rasacare-neo4j neo4j-admin database load neo4j backup.dump
```

### Neo4j Desktop
- Right-click database → "Dump to..." → select location
- To restore: drag & drop dump file into Neo4j Desktop

---

## Next Steps

1. ✅ Start Neo4j (Docker or Local)
2. ✅ Run initialization script: `python backend/scripts/init_kg.py`
3. ✅ Verify data: Visit http://localhost:7474
4. ✅ Test backend endpoints: `curl http://localhost:8000/api/v1/kg/stats`
5. 📝 Optional: Load additional data via backend endpoints or custom scripts

---

## Resources

- **Official Docs:** https://neo4j.com/docs/
- **Cypher Guide:** https://neo4j.com/docs/cypher-manual/current/
- **Neo4j Aura:** https://aura.neo4j.io/
- **Community:** https://community.neo4j.com/

---

## Support

For issues:
1. Check local Neo4j connectivity: `telnet localhost 7687`
2. View backend logs: Check FastAPI server output
3. Query Neo4j Browser directly at http://localhost:7474

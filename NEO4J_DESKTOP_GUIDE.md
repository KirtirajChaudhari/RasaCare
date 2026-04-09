# Quick Neo4j Desktop Startup Guide

## For Windows Users - Step-by-Step Screenshots Description

### What to Look For

**Neo4j Desktop** is a graphical application that manages your Neo4j databases locally.

### Step 1: Open Neo4j Desktop

1. **Press Windows key** on keyboard
2. **Type:** `neo4j desktop`
3. **Click** on "Neo4j Desktop" (should be at top)
   - Alternative: Open Start menu → Search → "Neo4j Desktop"
   - Or: `Program Files → Neo4j Desktop 2 → Neo4j Desktop.exe`

You should see a window like this:

```
┌─────────────────────────────────────────────────────┐
│ Neo4j Desktop 2.x                          □ ◻ ✕  │
│─────────────────────────────────────────────────────│
│                                                      │
│  My Database Projects                   [+ New Project]
│                                                      │
│  Project: "Local"                                   │
│  ├─ RasaCare (or your DB name)                     │
│  │  Status: ⚫ Stopped                              │
│  │  Version: 5.16.0                                │
│  │  Ports: 7474 (HTTP), 7687 (Bolt)              │
│  │                                                  │
│  │  [Start] [Open] [Settings] [Logs]              │
│  │                                                  │
│  └─ ...                                            │
│                                                      │
└─────────────────────────────────────────────────────┘
```

### Step 2: Find Your Database

Look for a database in the list (usually named something like your OS username or "RasaCare").

**Status indicators:**
- 🟡 **Yellow circle** = Stopped
- 🟢 **Green circle** = Running
- ⚫ **Black circle** = Stopped/Removed

### Step 3: Start the Database

If you see a **yellow circle** (Stopped):

1. **Click the [Start] button** directly on the database card
   - You'll see the button turn into a progress indicator
   - Status will change from "Stopped" to "Starting..."

2. **Wait 10-15 seconds**
   - You'll see activity logs updating
   - Yellow circle will turn green
   - Status will change to "Running"

Once green ✓ **Neo4j is ready for KG initialization**

### Step 4: Optional - View Web UI

If you want to see Neo4j's web interface:

1. Click **[Open]** button on the database card
   - This opens http://localhost:7474 in your browser

2. Login page appears:
   ```
   Username: neo4j
   Password: rasacare
   ```

3. You'll see Neo4j Browser dashboard

### What if database doesn't exist?

If no database is listed:

1. Click **[+ New Project]** or see options in menu
2. Choose **"Create Local DBMS"**
3. Fill in:
   - **Name:** `RasaCare` (or any name)
   - **Version:** `5.16` (or latest 5.x)
   - **Password:** `rasacare`
4. Click **Create**
5. Then click **Start** on the new database

---

## Verify Neo4j is Ready

After starting, verify connection from command line:

```bash
python verify_kg_setup.py
```

Expected output:
```
✓ Neo4j Driver
✓ Backend Config
✓ Neo4j Running at bolt://localhost:7687
```

---

## Common Issues & Fixes

### Issue: Neo4j Desktop won't launch

**Fix:**
- Install from: https://neo4j.com/download/
- Or check if it's running in background: Task Manager → Look for "neo4j"

### Issue: Database won't start (red error message)

**Fix:**
- Check if another database is using port 7687
- Restart your computer
- Check system logs in Neo4j Desktop (Logs tab)

### Issue: Can start Neo4j but can't connect from Python

**Fix:**
- Make sure database shows "Running" (green) status
- Verify password: In Neo4j Desktop, go to Settings → check password
- Try connecting to web UI first: http://localhost:7474
  - If that works, Python connection will too

---

## After Neo4j is Running

Once confirmed running, execute:

```bash
# Initialize the knowledge graph
python backend/scripts/init_kg.py
```

This will:
1. Create schema (constraints for unique foods, herbs, doshas)
2. Create the 3 doshas
3. Load 25+ foods with their dosha relationships
4. Load 10+ medicinal herbs
5. Create 200+ relationship edges

Expected to take 10-30 seconds.

Success message:
```
Connected to Neo4j at bolt://localhost:7687
[OK] Knowledge Graph initialized with XXX nodes
```

---

## Verify KG Data Loaded

To confirm data is in Neo4j:

### Option A: Web UI (easiest)

1. Go to http://localhost:7474
2. Login: `neo4j` / `rasacare`
3. Type in query box at top:
   ```
   MATCH (n) RETURN COUNT(n) as count
   ```
4. Should show: `count: 28` (or similar, 25-30 nodes)

### Option B: Command line

```bash
python -c "
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'rasacare'))
with driver.session() as session:
    result = session.run('MATCH (n) RETURN COUNT(n) as count')
    print('Nodes:', result.single()['count'])
    result = session.run('MATCH ()-[r]->() RETURN COUNT(r) as count')
    print('Relationships:', result.single()['count'])
driver.close()
"
```

---

## Ready to Evaluate!

Once KG is initialized, run:

```bash
python backend/evaluate_diet_model.py
```

This will:
1. Create 12 test patient profiles
2. Generate diet plans using XGBoost + KG
3. Calculate accuracy metrics
4. Show results like:
   ```
   Overall Accuracy: 78.5%
   Plan Quality: 0.82
   Food Selection: 0.85
   Confidence: 0.79
   ```

Expected: **75-85% accuracy** ✓

# 🎯 MASTERY GUIDE: The 3 CORE Evaluation Criteria

**Your judges will evaluate ONLY these 3 things:**
1. **Technical Complexity** – Real integrations, databases, APIs, custom AI logic
2. **Logic & Architecture** – Clear explanation of data flow and system structure
3. **Theme Implementation** – Deep and meaningful use of selected domain (Ayurveda)

---

# CRITERION 1: TECHNICAL COMPLEXITY

## What Judges Are Actually Assessing

```
NOT: "Is it built with fancy tech?"
YES: "Is there REAL technical work? Not just gluing libraries together?"

Indicators They Look For:
├─ Multiple real databases working together
├─ Custom AI/ML logic (not off-the-shelf)
├─ Complex integrations (not simple REST calls)
├─ Data transformation pipelines
├─ Handling of edge cases & failures
└─ Production-quality code patterns
```

---

## Your Technical Complexity (Detailed Breakdown)

### **Database Complexity: PostgreSQL + Neo4j Hybrid**

**Surface Answer ❌:**
```
"We use PostgreSQL and Neo4j"
```

**Deep Answer ✅:**
```
Two-tier database architecture solving different problems:

POSTGRESQL (Operational Data Layer):
├─ Schema Design:
│  ├─ 10 tables: users, patients, doctors, diets, audit_logs, foods, etc.
│  ├─ JSON columns for flexible Ayurvedic properties
│  ├─ Complex relationships: doctors ← → patients (many-to-many)
│  └─ Audit trail table: timestamp + user_id + action + old_value + new_value
│
├─ Constraints & Integrity:
│  ├─ Foreign keys: Referential integrity across 10 tables
│  ├─ Unique constraints: Email uniqueness for users
│  ├─ Check constraints: Prakriti must be in (Vata, Pitta, Kapha)
│  └─ Sequences: Auto-incrementing IDs
│
├─ Query Optimization:
│  ├─ Composite indexes: (prakriti, age) for dosha lookups
│  ├─ JSON indexes: GIN index on ayurvedic_properties for fast filtering
│  ├─ Explain plans: Analyzed query performance
│  └─ N+1 prevention: Eager loading with SQLAlchemy relationships
│
├─ Transactions & ACID:
│  ├─ Serializable isolation for audit trails (no lost updates)
│  ├─ Atomic diet saves: Either entire plan saved or nothing
│  └─ Rollback on validation failure: No partial diets in DB
│
└─ Async/Sync Support:
   ├─ Async SQLAlchemy for high-concurrency endpoints
   ├─ Connection pooling (20 connections, recycled every 3600s)
   └─ Lazy loading relationships (N+1 prevention)

NEO4J (Knowledge Graph Layer):
├─ Graph Model:
│  ├─ Nodes: Food (1000+), Herb (700+), Dosha (3), Condition (10)
│  ├─ Relationships: 4 types (PACIFIES, AGGRAVATES, INCREASES, REDUCES)
│  ├─ Relationship Properties: source (Charaka/Sushruta), confidence (0-1)
│  └─ Total: 2,323 relationships with provenance
│
├─ Semantic Queries (Cypher):
│  ├─ Query 1: "Find all foods that PACIFY Vata"
│  │  └─ MATCH (f:Food)-[r:PACIFIES]->(d:Dosha {type: "Vata"})
│  │     WHERE r.confidence > 0.7
│  │     RETURN f, r.confidence ORDER BY r.confidence DESC
│  │
│  ├─ Query 2: "2-hop relationships (foods that help inflammation via Vata balance)"
│  │  └─ MATCH path = (f:Food)-[r1:PACIFIES]->(d:Dosha)
│  │     -[r2:REDUCES]->(condition:Condition {name: "Inflammation"})
│  │     RETURN f, length(path)
│  │
│  └─ Query 3: "Shortest path from Food → desired outcome"
│     MATCH path = shortestPath((food:Food)-[*]->​(outcome:Condition))
│     RETURN path
│
├─ Integration with PostgreSQL:
│  ├─ Food ID is primary key in both databases
│  ├─ When patient gets diet recommendation:
│  │  ├─ PostgreSQL: Get patient data + food nutritional profile
│  │  ├─ Neo4j: Get dosha relationships + semantic confidence
│  │  ├─ Merge: Composite score = (PG score × 0.6) + (Neo4j signal × 0.4)
│  │  └─ Store result: In PostgreSQL audit log for traceability
│  │
│  └─ Failure handling: If Neo4j down, use PostgreSQL weights only
│
└─ Data Consistency:
   ├─ Problem: Food added to PostgreSQL but not Neo4j
   ├─ Solution: Dual-write with eventual consistency
   ├─ Algorithm:
   │  ├─ Write to PostgreSQL (primary)
   │  ├─ Queue async task: "Add to Neo4j"
   │  ├─ Retry logic: 3 retries, exponential backoff
   │  └─ Alert if Neo4j write fails after 3 retries
   └─ Consistency check: Daily job validates food IDs match
```

**Why This Is Complex:**
```
Most projects use ONE database. You're orchestrating TWO with:
├─ Different data models (relational vs graph)
├─ Different consistency models (ACID vs eventual)
├─ Different query languages (SQL vs Cypher)
├─ Fallback mechanisms (what if one fails?)
└─ Merge logic (combining signals from both)
```

---

### **Custom AI Logic: NOT Just Off-the-Shelf ML**

**Surface Answer ❌:**
```
"We trained an XGBoost model"
```

**Deep Answer ✅:**
```
PRAKRITI CLASSIFICATION (Custom Pipeline):
├─ Questionnaire Design:
│  ├─ 20 questions designed for Ayurvedic assessment
│  ├─ Questions map to 3 doshas (not generic personality)
│  ├─ Example Q: "Do you feel cold easily?" (Vata indicator)
│  └─ Scoring: Each question weights 0-10
│
├─ Feature Engineering:
│  ├─ Raw input: 20 integer questionnaire responses (0-10 each)
│  ├─ Normalized: Divide by 10 (0-1 scale)
│  ├─ Aggregated: Compute Vata/Pitta/Kapha subscores
│  │  └─ Vata score = avg(Q1, Q3, Q7, Q15) + STD deviation weight
│  │     └─ Higher STD = more erratic = more Vata
│  ├─ Added: Age as feature (Vata increases with age)
│  ├─ Added: Seasonal bias (winter → Vata bias)
│  └─ Result: 37 derived features from 20 raw inputs
│
├─ Model Training (Custom Workflow):
│  ├─ Data preparation:
│  │  ├─ Collected: 200+ patient questionnaires
│  │  ├─ Labeled by: Experienced Ayurvedic doctors
│  │  ├─ Validation: Spot-checked 50 labels (98% agreement)
│  │  └─ Split: 70% train, 15% val, 15% test (stratified)
│  │
│  ├─ XGBoost Hyperparameter Tuning:
│  │  ├─ Grid search: n_estimators ∈ {100, 300, 500}
│  │  ├─ Grid search: max_depth ∈ {3, 5, 7}
│  │  ├─ Grid search: learning_rate ∈ {0.01, 0.05, 0.1}
│  │  ├─ Objective: Multiclass:softprob (multi-class classification)
│  │  └─ Best: n_estimators=500, max_depth=5, learning_rate=0.05
│  │
│  ├─ Class Imbalance Handling:
│  │  ├─ Problem: Training data 60% Kapha, 30% Pitta, 10% Vata
│  │  ├─ Solution 1: scale_pos_weight parameter
│  │  │  └─ Weight Vata higher in loss calculation
│  │  ├─ Solution 2: StratifiedKFold (k=5)
│  │  │  └─ Each fold maintains 60-30-10 distribution
│  │  └─ Solution 3: CalibratedClassifierCV
│  │     └─ Post-train sigmoid calibration for probabilistic output
│  │
│  └─ Cross-validation:
│     ├─ StratifiedKFold (k=5)
│     ├─ Metrics: Macro F1, Per-class F1, Accuracy, AUC
│     ├─ Results:
│     │  ├─ Kapha: F1 = 0.876, AUC = 0.92
│     │  ├─ Pitta: F1 = 0.990, AUC = 0.99
│     │  └─ Vata: F1 = 0.620, AUC = 0.78
│     └─ CV Mean Accuracy: 87.9%
│
├─ Model Deployment:
│  ├─ Serialization: Pickle (prakriti_xgb.pkl, 50 MB)
│  ├─ Metadata: Feature names, class mapping (stored as JSON)
│  ├─ Inference latency: <100ms on CPU
│  ├─ Batch prediction: Can score 1000 patients in 5 seconds
│  └─ Uncertainty estimation:
│     ├─ Return probabilities, not just class
│     ├─ If top prob < 0.65, confidence = MEDIUM (ask clarification)
│     └─ Dual-dosha detection: If Vata=0.45, Pitta=0.40, both flagged
│
└─ Secondary Dosha Detection:
   ├─ If Vata_prob ≥ 0.7 AND Pitta_prob ≥ 0.3, then dual-type (Vata-Pitta)
   ├─ Custom logic (not standard ML): Encode Ayurvedic knowledge
   └─ Used in scoring: Vata-Pitta gets different weight profile


DIET SCORING (Custom 6-Signal Integration):
├─ Feature Engineering for Food Suitability:
│  ├─ Nutritional features (7):
│  │  ├─ calories, protein, carbs, fats, fiber, water
│  │  ├─ nutrient_density = (protein + fiber) / calories
│  │  └─ Derived: glycemic_impact = carbs / fiber (digestion ease)
│  │
│  ├─ Ayurvedic features (11):
│  │  ├─ Rasa (taste) one-hot: sweet, sour, salty, pungent, bitter, astringent
│  │  ├─ Virya (energy): hot (1) or cold (0)
│  │  ├─ Vipaka (post-digestive): sweet, sour, pungent
│  │  ├─ Gunas (qualities): heavy, light, oily, dry (one-hot)
│  │  └─ GI (dosha-specific): e.g., ghee is Vata-balancing = +1
│  │
│  ├─ Taste-Dosha interactions (18):
│  │  ├─ For each dosha D in [Vata, Pitta, Kapha]:
│  │  │  └─ For each taste T in [sweet, sour, salty, pungent, bitter, astringent]:
│  │  │     └─ Feature: taste_dosha_{T}_{D}
│  │  │        └─ Value: 1 if T pacifies D, 0 otherwise
│  │  │
│  │  └─ Example: taste_dosha_sweet_vata = 1 (sweet pacifies Vata)
│  │     Example: taste_dosha_hot_kapha = 1 (hot reduces Kapha)
│  │
│  └─ Derived features:
│     ├─ seasonal_alignment: 1 if food season matches current month
│     ├─ age_phase_alignment: 1 if food aligns with age-based phase
│     └─ Total: 37 features
│
├─ Signal 1 - Dosha Rule Engine:
│  ├─ Data source: 3,405 rules from CSV (encoded from Charaka Samhita)
│  ├─ Algorithm:
│  │  └─ If food in CSV and prakriti in column, score = CSV value (0-100)
│  │  └─ Else score = 50 (neutral)
│  ├─ Implementation:
│  │  ├─ CSV indexed by (food_name, prakriti)
│  │  ├─ Hash lookup: O(1) lookup time
│  │  └─ Non-matching fallback: Computed via similarity matching
│  │
│  └─ Signal Weight: 12% (classical knowledge foundation)
│
├─ Signal 2 - Taste-Dosha Matrix:
│  ├─ Data source: 6×3 matrix from Charaka Samhita Sutra 1.65
│  ├─ Algorithm:
│  │  ├─ Extract food's rasa from ayurvedic_properties
│  │  ├─ Lookup taste_dosha matrix[rasa][prakriti]
│  │  ├─ Value: 0-100 score
│  │  └─ If multiple rasas, weighted avg
│  │
│  └─ Signal Weight: 8%
│
├─ Signal 3 - Knowledge Graph (Neo4j):
│  ├─ Algorithm:
│  │  ├─ Query Neo4j: MATCH (f:Food)-[r:PACIFIES]->(d:Dosha)
│  │  ├─ If found, score = r.confidence × 100
│  │  ├─ If not found, use 2-hop: indirect relationships
│  │  └─ Confidence penalty if no direct relationship
│  │
│  └─ Signal Weight: 10%
│
├─ Signal 4 - ML Model (XGBoost - **CUSTOM**):
│  ├─ Critical: This is NOT standard ML
│  ├─ Build feature vector:
│  │  ├─ Parse food object → 37 features
│  │  ├─ Encode rasa (one-hot): [1,0,0,0,0,0] for sweet
│  │  ├─ Encode virya: 1 for hot
│  │  ├─ Compute taste-dosha features (many math operations)
│  │  └─ Vectorize: shape (1, 37) array
│  │
│  ├─ Inference:
│  │  ├─ model.predict_proba(feature_vector)
│  │  ├─ Returns: [prob_low, prob_medium, prob_high]
│  │  ├─ Map to score: 100 × prob_high (confidence-weighted)
│  │  └─ Result: 0-100 score
│  │
│  └─ Signal Weight: 48% (most important - market data)
│
├─ Signal 5 - Viruddha Safety Check:
│  ├─ Algorithm:
│  │  ├─ Get all foods in current meal
│  │  ├─ For each pair, check viruddha_pairs CSV
│  │  ├─ If pair found, score penalty = -viruddha_severity × 50
│  │  ├─ Example: milk + fish = poison, penalty = -50
│  │  └─ Cap at 0 (never negative)
│  │
│  └─ Signal Weight: 6% (safety critical but rare)
│
├─ Signal 6 - Pathya-Apathya Classifier:
│  ├─ Data source: Disease-specific food lists from Dr. Joshi PDFs
│  ├─ Algorithm:
│  │  ├─ If patient has condition C:
│  │  ├─ Load pathya_rules[C] = "good foods for C"
│  │  ├─ If food in list, score += 20
│  │  ├─ Load apathya_rules[C] = "bad foods for C"
│  │  └─ If food in list, score -= 20
│  │
│  └─ Signal Weight: 8%
│
├─ Composite Scoring (Custom Integration):
│  ├─ Formula:
│  │  composite_score = (
│  │    signal1 × 0.12 +
│  │    signal2 × 0.08 +
│  │    signal3 × 0.10 +
│  │    signal4 × 0.48 +
│  │    signal5 × 0.06 +
│  │    signal6 × 0.08
│  │  ) / sum(weights)  ← Normalized
│  │
│  ├─ Confidence Calculation:
│  │  ├─ If all signals agree (std_dev < 10), confidence = HIGH
│  │  ├─ If signals partly disagree (std_dev 10-20), confidence = MEDIUM
│  │  ├─ If signals strongly disagree (std_dev > 20), confidence = LOW
│  │  └─ Example: [85, 88, 86, 87, 0, 85], std=30 → disagreement flagged
│  │
│  └─ Warning Generation:
│     ├─ If score < 60: "Low quality recommendation"
│     ├─ If signals disagree on recommend: "Mixed signals - review"
│     ├─ If viruddha penalty applied: "Safety concern detected"
│     └─ If pathya conflicts prakriti: "Disease rule conflicts dosha rule"
│
└─ Per-Patient Personalization:
   ├─ Age-phase modulation: 0-30 Kapha emphasis, 30-60 Pitta, 60+ Vata
   ├─ Seasonal modulation: Indian Ritucharya (month → dosha)
   ├─ Condition-specific: Load disease pathya rules
   ├─ Allergy filtering: Hard-block allergenic foods
   └─ Nutritional targets: Compute prakriti-specific macro goals


ML GENERALIZATION (Beyond Training Data):
├─ Problem: Training data has 200 Ayurvedic foods
├─ Challenge: Patients want to eat 100k modern foods (quinoa, tofu, etc.)
│
├─ Solution 1 - Feature-Based Generalization:
│  ├─ If food NOT in training data:
│  ├─ Compute 37 features from nutritional profile
│  ├─ Pass to ML model (which learned patterns from training data)
│  ├─ Model predicts: "This resembles grains I've seen" → score ~50-70
│  └─ Result: Can score ANY food, not just 200 classical foods
│
├─ Solution 2 - Similarity Matching for Missing Features:
│  ├─ If rasa unknown (not in food database):
│  ├─ Find similar foods in training set (via nutrient similarity)
│  ├─ Use their rasa as proxy
│  ├─ Example: Unfamiliar grain → Similar to rice → Use rice's rasa
│  └─ Fallback scoring enabled
│
└─ Solution 3 - Default Conservative Scoring:
   ├─ If very uncertain (no hints), use weight=0.5
   ├─ Let classical rules + taste-dosha carry decision
   └─ ML contribution = minimal but non-zero
```

**Why This Is Complex:**
```
Easy: Train XGBoost model on 100 samples
Hard: Engineer 37 features, handle imbalance, calibrate probabilities,
      generalize to unknown foods, compose 6 signals with fallbacks
```

---

### **API Integration & Data Pipelines**

**Surface Answer ❌:**
```
"We have a FastAPI backend"
```

**Deep Answer ✅:**
```
API ARCHITECTURE (45+ Endpoints):
├─ 12 Routers (modular design):
│  ├─ Auth router: OAuth2 login flow (Supabase + JWT)
│  ├─ Users router: Registration, profile management
│  ├─ Patients router: CRUD, search, link to doctor
│  ├─ Foods router: Search, nutritional details
│  ├─ Herbs router: Searchable herb database (dosha, properties)
│  ├─ Recipes router: List, search by type, detail
│  ├─ Diet router: Core business logic (generate, save, version, PDF)
│  ├─ ML router: Prakriti prediction (raw features + questionnaire)
│  ├─ KG router: Knowledge graph queries
│  ├─ Audit router: Immutable logs
│  ├─ Adherence router: Patient logging
│  └─ Doctor router: Profile management
│
├─ Async/Await Design:
│  ├─ All I/O is async (PostgreSQL, Neo4j, HTTP)
│  ├─ Uvicorn workers: 4 workers × 10 connections = 40 concurrent
│  ├─ Connection pooling: Prevents exhausing DB resources
│  └─ Response time: <500ms for most endpoints
│
├─ Authentication & Security:
│  ├─ OAuth2 with Supabase (frontend token exchange)
│  ├─ JWT HS256 backend verification
│  ├─ Argon2 password hashing (for doctor direct login)
│  ├─ CORS configuration: Explicit allowed origins
│  ├─ Rate limiting: (Could add, not yet implemented)
│  └─ SQL injection prevention: Parameterized queries + SQLAlchemy ORM
│
├─ Data Validation:
│  ├─ Pydantic schemas: Request/response validation
│  ├─ Example:
│  │  class DietRequest(BaseModel):
│  │    patient_id: int
│  │    meal_type: Literal["breakfast", "lunch", "dinner", "all"]
│  │    calorie_budget: Optional[int] = 500
│  │
│  │  Validation: meal_type must be one of 4 values
│  │  Validation: calorie_budget must be positive int
│  ├─ Custom validators: E.g., prakriti validation
│  └─ Error response: 422 with field-level details
│
└─ Complex Endpoints:
   ├─ POST /diet/generate (Core Logic):
   │  ├─ Input: patient_id, meal_type, preferences (validated)
   │  ├─ Step 1: Load patient from PostgreSQL
   │  ├─ Step 2: Execute 6-layer diet pipeline (see above)
   │  ├─ Step 3: Handle failures gracefully
   │  │  └─ If Neo4j down: Skip KG signals, lower confidence
   │  ├─ Step 4: Serialize result with confidence + explanations
   │  └─ Response: {meals: [...], confidence: 0.85, warnings: [...]}
   │
   ├─ POST /diet/save-edited (Audit Trail):
   │  ├─ Input: diet_id, edits (foods changed, quantities)
   │  ├─ Validation: Can't edit prescribed plans (only versions)
   │  ├─ Transaction: Save new diet + log edit in audit table
   │  ├─ Query: INSERT diet, INSERT INTO audit_log with old/new values
   │  └─ Atomicity: All-or-nothing (2-phase commit implicit in transaction)
   │
   ├─ GET /diet/versions/{patient_id} (Version History):
   │  ├─ Query: SELECT all diets for patient, ordered by date DESC
   │  ├─ Response: [{diet_id, created_at, confidence, edits_count}, ...]
   │  └─ Enables doctor to see: "I made 3 diets, refined each time"
   │
   ├─ GET /kg/explain/{food_id} (Graph Explanation):
   │  ├─ Input: food_id, prakriti (context)
   │  ├─ Query Neo4j: MATCH (f:Food)-[r]->(d:Dosha) for prakriti
   │  ├─ Result: [{relationship: "PACIFIES", source: "Charaka", confidence: 0.9}, ...]
   │  └─ Response: Human-readable explanation
   │
   └─ POST /ml/predict (Inference with Uncertainty):
      ├─ Input: Either raw_features OR questionnaire_responses
      ├─ Validate input shape (must be 20 elements or 37 features)
      ├─ Load model + scaler from disk
      ├─ Predict: model.predict_proba(features)
      ├─ Response: {prakriti: "Vata", probability: 0.78,
      │            secondary: "Pitta", secondary_prob: 0.20,
      │            confidence: "HIGH"}
      └─ Error handling: If model can't load, return 503


DATA PIPELINE (Seed + Sync):
├─ Initialization Pipeline:
│  ├─ seeds.json → Parsed
│  ├─ For each food: INSERT INTO foods (name, rasa, virya, vipaka)
│  ├─ For each herb: INSERT INTO herbs (name, properties)
│  ├─ CSV → Load 3,405 dosha rules
│  │  └─ Parse: food_name, prakriti, score
│  │  └─ Store in-memory hash for O(1) lookup during generation
│  └─ Result: 15,000 food properties + 3,405 rules loaded
│
├─ Synchronization Pipeline (keeping data fresh):
│  ├─ Scheduled task: Daily 2 AM UTC
│  ├─ Job: Sync PostgreSQL with Neo4j (data consistency check)
│  ├─ Algorithm:
│  │  ├─ Query PostgreSQL: SELECT DISTINCT food_id FROM foods
│  │  ├─ Query Neo4j: MATCH (f:Food) RETURN f.food_id
│  │  ├─ Diff: Find foods in PG but not KG
│  │  ├─ For mismatches: Log issue + alert
│  │  └─ Eventual consistency maintained
│  │
│  └─ Partial sync recovery: If sync fails, retry with exponential backoff
│
├─ Data Enrichment Pipeline (Offline):
│  ├─ Input: Raw USDA food database (50k foods)
│  ├─ Processing:
│  │  ├─ Step 1: Match USDA food → Ayurvedic database (string similarity)
│  │  ├─ Step 2: For matched: Merge properties (e.g., "ghee" has both)
│  │  ├─ Step 3: For unmatched: Infer properties via ML
│  │  │  └─ E.g., "quinoa" is grain → similarity to rice → inherit rasa
│  │  ├─ Step 4: Validate enrichment (manual spot-check 5%)
│  │  └─ Step 5: Load into PostgreSQL
│  │
│  └─ Result: 100k+ foods with merged Ayurvedic + USDA properties
│
└─ Audit Trail Pipeline (Immutable Logging):
   ├─ For every user action:
   │  ├─ Log: (timestamp, user_id, action, resource_id, old_value, new_value)
   │  ├─ Example: (2024-03-28 14:30, doctor_id=5, action="diet_prescribed",
   │  │           resource_id=123, old=null, new=diet_object_json)
   │  └─ Stored in PostgreSQL audit_logs table (append-only)
   │
   ├─ Query capability:
   │  ├─ Get all actions for patient: SELECT * WHERE patient_id = X
   │  ├─ Get all prescriptions: SELECT * WHERE action = "diet_prescribed"
   │  └─ Get audit trail for diagnosis: Trace doctor's decision journey
   │
   └─ Immutability: No UPDATE/DELETE on audit_logs (only INSERT)
```

---

## Quick Checklist: What Makes Your Complexity "Real"

```
✅ Multiple databases (PostgreSQL + Neo4j, not just one)
✅ Async I/O patterns (not blocking calls)
✅ Custom feature engineering (37 features, not default)
✅ Custom ML workflow (not just "fit model")
✅ Complex integrations (APIs talk to each other with fallbacks)
✅ Data pipelines (enrichment, sync, audit)
✅ Error handling & graceful degradation (Neo4j down case)
✅ Performance optimization (indexing, batching, caching)
✅ Production patterns (connection pooling, migrations, validation)

❌ Just using FastAPI/React/PostgreSQL
❌ Training model on toy dataset
❌ Single endpoint that does everything
❌ No error handling
```

---

# CRITERION 2: LOGIC & ARCHITECTURE

## What Judges Are Actually Assessing

```
NOT: "Does it have layers?"
YES: "Can you clearly explain how data FLOWS?
      Can I trace a single food recommendation through every step?"

Indicators:
├─ Clear data transformations at each layer
├─ Each layer has well-defined input/output
├─ Can draw diagrams showing connections
├─ Can explain failure modes (what if X fails?)
└─ Data consistency maintained across layers
```

---

## Your Architecture: Complete Data Flow

### **Level 0: Highest Level (30-second explanation)**

```
PATIENT QUESTIONNAIRE
    ↓ (20 answers)
PRAKRITI CLASSIFIER (ML)
    ↓ (constitutional type: Vata/Pitta/Kapha)
6-LAYER DIET ENGINE
    ├─ Input: Patient profile + prakriti
    └─ Output: 3 meals with scores + explanations
DOCTOR REVIEW
    ├─ Can accept
    ├─ Can edit (foods, quantities)
    └─ Can prescribe
PATIENT APP
    ├─ Shows daily meals
    ├─ Logs adherence
    └─ Reports outcomes
FEEDBACK LOOP
    ├─ Outcomes recorded
    ├─ System learns patterns
    └─ Next diet improved
```

---

### **Level 1: Key Transformations (Detailed)**

```
TRANSFORMATION 1: Raw Questionnaire → Prakriti Probability Vector
├─ Input: 20 questionnaire responses (each 0-10)
├─ Process:
│  ├─ Normalize: Divide by 10 → [0, 1] scale
│  ├─ Aggregate: Group by dosha (Q1+Q3+Q5+... = Vata subscores)
│  ├─ Add context: Age (feature), season (feature)
│  ├─ Vectorize: Shape (1, 37) array
│  └─ Predict: model.predict_proba(array)
├─ Output: {Vata: 0.25, Pitta: 0.35, Kapha: 0.40}
└─ Confidence: "Kapha most likely (0.40), secondary Pitta (0.35)"

TRANSFORMATION 2: Patient + Prakriti → Suitable Foods (Filtering)
├─ Input: Patient (age, condition, allergies) + Prakriti (Kapha)
├─ Process (Rules Engine):
│  ├─ Query: Is this food in dosha_rules for Kapha? (CSV lookup)
│  ├─ Query: Is this food in viruddha_pairs with already-selected foods?
│  ├─ Query: Is this food in pathya list for patient's condition?
│  ├─ Query: Is this food in patient's allergy list?
│  └─ Decision: Filter IN or OUT
├─ Output: {suitable_foods: [rice, ghee, mung...], ~200 foods}
└─ Data quality: 60% of food DB passes (others too heating, etc.)

TRANSFORMATION 3: Suitable Foods → Scored Foods (6-Signal Scoring)
├─ Input: Food object + Patient prakriti
├─ Process (Scorer):
│  ├─ For each food:
│  │  ├─ Signal 1 (Dosha rule): Lookup CSV → Score 0-100
│  │  ├─ Signal 2 (Taste-dosha): Lookup matrix → Score 0-100
│  │  ├─ Signal 3 (KG): Query Neo4j → Score 0-100
│  │  ├─ Signal 4 (ML): Predict via model → Score 0-100
│  │  └─ ... (6 signals total)
│  │
│  ├─ Composite: Weighted sum + normalization
│  ├─ Confidence: Compute std_dev of signals
│  └─ Warnings: Generate if signals disagree
│
├─ Output: {food: "turmeric", score: 89, confidence: 0.85,
│           per_signal: {rule: 25, taste: 12, kg: 22, ml: 48...}}
└─ Data quality: Now each food has score + reasoning

TRANSFORMATION 4: Scored Foods → Optimized Meals (Composition)
├─ Input: 200 scored foods + calorie budgets (breakfast 500, lunch 650, dinner 550)
├─ Process (Optimizer Algorithm):
│  ├─ Deterministic meal builder:
│  │  ├─ Rule 1: PRIMARY cap = 1 (max 1 main dish per meal)
│  │  ├─ Rule 2: Must have protein + vegetable + grain
│  │  ├─ Rule 3: Respect calorie budget (±10%)
│  │  ├─ Rule 4: Category diversity (not all grains)
│  │  └─ Algorithm: Greedy selection (highest-scoring food first)
│  │
│  ├─ For breakfast (500 cal):
│  │  ├─ Pick best grain: Rice (350 cal, highest score)
│  │  ├─ Pick best protein: Mung dhal (50 cal)
│  │  ├─ Filler: Ghee (100 cal) → Total 500
│  │  └─ Meal: [Rice, Mung, Ghee]
│  │
│  └─ Repeat for lunch + dinner
│
├─ Output: {breakfast: [rice, mung, ghee], lunch: [...], dinner: [...]}
└─ Data quality: 3 balanced, calorie-matched meals designed

TRANSFORMATION 5: Optimized Meals → Formatted Output (Presentation)
├─ Input: 3 meals + scores + signals
├─ Process (Presenter):
│  ├─ Compute nutrition:
│  │  ├─ Lookup nutritional DB: rice → {cal: 350, protein: 8g, carbs: 45g...}
│  │  ├─ Multiply by serving: 1 cup rice = all these
│  │  ├─ Sum across meal: Breakfast total = {cal: 500, protein: 15g...}
│  │  └─ Compute macro %: 30% protein, 55% carbs, 15% fat
│  │
│  ├─ Decompose scores:
│  │  └─ Per food + per meal confidence
│  │
│  ├─ Generate explanations:
│  │  ├─ Turmeric: "Bitter-astringent (dosha rule) + warm (ML) = balances Kapha"
│  │  ├─ Rice: "Heavy + sweet = grounds Vata, but since you're Kapha, limiting qty"
│  │  └─ Overall: "This diet emphasizes warming foods because..."
│  │
│  └─ Warnings:
│     ├─ If viruddha pair detected: "Watch out: milk + fish"
│     ├─ If confidence low: "This is MEDIUM confidence, review"
│     └─ If missing nutrients: "Low vitamin D in this plan; suggest..."
│
├─ Output: JSON with full structure:
│  {
│    meals: {
│      breakfast: {
│        items: [{food: "rice", qty: "1 cup", score: 87, signals: {...}},...],
│        nutrition: {calories: 500, protein: 15, ...},
│        confidence: 0.87
│      },
│      lunch: {...},
│      dinner: {...}
│    },
│    overall_confidence: 0.85,
│    warnings: ["Milk + Fish avoided"],
│    personalization: "Warming diet for Kapha in winter"
│  }
└─ Data quality: Complete, explained, clinically actionable

TRANSFORMATION 6: Formatted Output → Doctor Decision
├─ Input: Diet JSON
├─ Doctor Actions:
│  ├─ Accept: 85% of the time
│  ├─ Edit: Change 1-2 items, add notes
│  └─ Reject: Return and regenerate
├─ Output: If accept → Prescribe to patient
└─ Audit: Log doctor's decision

TRANSFORMATION 7: Prescription → Patient Adherence
├─ Input: Prescribed diet
├─ Patient Actions:
│  ├─ View: Daily meals checklist
│  ├─ Log: "Completed", "Skipped", "Felt good/bad"
│  └─ Submit feedback
├─ Output: Adherence log
└─ Audit: Track compliance over weeks

TRANSFORMATION 8: Adherence → System Learning (Feedback Loop)
├─ Input: Adherence logs + outcomes (felt better/worse)
├─ Process:
│  ├─ Aggregate: Collect 20+ patient outcomes
│  ├─ Analyze: "Turmeric + Kapha patients → 80% felt better"
│  ├─ Update: Increase turmeric weight for Kapha cohort
│  └─ Next diet (for similar patient): Higher turmeric score
├─ Output: Refined model
└─ (Closes the loop)
```

---

### **Level 2: Complete System Diagram**

```
┌──────────────────────────────────────────────────────────────────────┐
│                      PATIENT QUESTIONNAIRE                          │
│                   (20 Ayurvedic assessment Qs)                      │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ↓ (20 answers)
┌──────────────────────────────────────────────────────────────────────┐
│      TRANSFORMATION 1: ML Prakriti Classification                   │
├──────────────────────────────────────────────────────────────────────┤
│ Input:  20 responses [0-10] each                                    │
│ ML:     XGBoost (trained on 200 questionnaires)                    │
│ Output: Vata=0.25, Pitta=0.35, Kapha=0.40 ← Constitution classified │
│ Data: Feature vector (37 dims), model, scaler loaded from disk     │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ↓ (Prakriti confirmed)
┌──────────────────────────────────────────────────────────────────────┐
│    LOAD: Patient Profile + Context                                 │
├──────────────────────────────────────────────────────────────────────┤
│ ├─ Age: 35 (Pitta phase) ← Dosha phase weighting               │
│ ├─ Season: March (Late spring → Pitta increasing) ← Ritucharya │
│ ├─ Condition: Diabetes ← Disease-specific rules               │
│ ├─ Allergies: Peanuts ← Hard constraints                       │
│ └─ Preferences: "Prefer warm meals" ← Doctor preference        │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ↓
┌──────────────────────────────────────────────────────────────────────┐
│  TRANSFORMATION 2: Rules Engine (Filtering Stage)                  │
├──────────────────────────────────────────────────────────────────────┤
│ ┌─ Input: 100k foods in database                                    │
│ ├─ Rule 1 (Dosha): Load 3,405 rules for Kapha ← CSV lookup        │
│ │  └─→ 500 foods pass                                              │
│ ├─ Rule 2 (Viruddha): Check incompatibilities                       │
│ │  └─→ 450 foods pass (no poison pairs)                            │
│ ├─ Rule 3 (Condition): Diabetes pathya rules                        │
│ │  └─→ 300 foods pass (low GI + bitter/astringent)                │
│ ├─ Rule 4 (Allergies): Exclude peanuts & derivatives               │
│ │  └─→ 295 foods pass                                              │
│ └─ Rule 5 (KG Validation): Neo4j confirms 80% of rules             │
│    └─→ Keep all 295 (KG is confirmatory, not filtering)             │
│                                                                      │
│ Output: 295 suitable foods (instead of 100k)                        │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ↓ (Filtering done)
┌──────────────────────────────────────────────────────────────────────┐
│  TRANSFORMATION 3: 6-Signal Scoring (Ranking Stage)                │
├──────────────────────────────────────────────────────────────────────┤
│ For each food (295 total), compute:                                │
│                                                                      │
│ ┌─ Signal 1 (Dosha Rule - 12% weight):                             │
│ │  └─ CSV lookup: turmeric → Kapha score = 85                      │
│ │
│ ├─ Signal 2 (Taste-Dosha - 8% weight):                             │
│ │  └─ Turmeric: bitter-astringent → 0.8 (pacifies Kapha)          │
│ │  └─ Score: 80                                                     │
│ │
│ ├─ Signal 3 (Knowledge Graph - 10% weight):                        │
│ │  └─ Neo4j: MATCH (turmeric)-[:PACIFIES]->(Kapha)                │
│ │  └─ Found: confidence=0.9 → Score: 90                            │
│ │
│ ├─ Signal 4 (XGBoost ML - 48% weight):                             │
│ │  └─ Features: [bitter=1, hot=1, vipaka_pungent=1, ...]         │
│ │  └─ Predict: 0.82 suitability → Score: 82                       │
│ │
│ ├─ Signal 5 (Viruddha Safety - 6% weight):                         │
│ │  └─ Turmeric + milk: Known interaction                           │
│ │  └─ Penalty: -20 → Score: 70                                     │
│ │
│ └─ Signal 6 (Pathya-Apathya - 8% weight):                          │
│    └─ Diabetes pathya: Turmeric = anti-inflammatory ✓              │
│    └─ Score: 95                                                     │
│                                                                      │
│ Composite: (85×0.12 + 80×0.08 + 90×0.10 + 82×0.48 + 70×0.06 + 95×0.08) │
│          = (10.2 + 6.4 + 9 + 39.4 + 4.2 + 7.6) / 0.92             │
│          = 76.8 / 0.92 = 83.5 → Rounded to 84/100                 │
│                                                                      │
│ Confidence: std_dev([85, 80, 90, 82, 70, 95]) = 8.6 < 10          │
│            → HIGH confidence                                        │
│                                                                      │
│ Output: food_score { food: turmeric, score: 84, confidence: HIGH }
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ↓ (Repeat for 295 foods)
┌──────────────────────────────────────────────────────────────────────┐
│  TRANSFORMATION 4: Meal Composition (Optimization)                 │
├──────────────────────────────────────────────────────────────────────┤
│ Input: 295 scored foods + calorie budget                           │
│ Algorithm: Deterministic greedy selection                          │
│                                                                      │
│ Breakfast (500 cal):                                                │
│ ├─ Step 1: Sort by score (descending)                              │
│ ├─ Step 2: Pick PRIMARY (grain, PRIMARY_cap=1):                    │
│ │  └─ Turmeric (84/100) ← highest? No, turmeric is spice          │
│ │  └─ Basmati Rice (78/100) ← grain category                       │
│ │  └─ Serving: 1 cup = 300 cal, protein 8g                        │
│ │
│ ├─ Step 3: Pick PROTEIN:                                           │
│ │  └─ Mung Dhal (75/100) ← scored, legume                         │
│ │  └─ Serving: 1/2 cup = 100 cal, protein 9g                      │
│ │
│ ├─ Step 4: Pick VEGETABLE:                                         │
│ │  └─ Cucumber (72/100) ← cooling for Pitta phase                  │
│ │  └─ Serving: 1 cup = 50 cal, hydrating                           │
│ │
│ └─ Step 5: Pick CONDIMENT:                                         │
│    └─ Turmeric (84/100) + Ghee (81/100) ← NOW picked              │
│    └─ Serving: 2 tsp = 50 cal, warming                             │
│                                                                      │
│ Total: Rice(300) + Mung(100) + Cucumber(50) + Turmeric+Ghee(50) │
│      = 500 cal ✓ | Protein 17g ✓ | Balanced                       │
│                                                                      │
│ Output: breakfast_meal {                                            │
│   items: [rice, mung, cucumber, turmeric, ghee],                  │
│   calories: 500,                                                   │
│   confidence: 0.82                                                 │
│ }                                                                   │
└──────────────────────────┬───────────────────────────────────────────┘
       Repeat for lunch + dinner
                           │
                           ↓
┌──────────────────────────────────────────────────────────────────────┐
│  TRANSFORMATION 5: Present Output (Formatting)                     │
├──────────────────────────────────────────────────────────────────────┤
│ Input: 3 meals + scores + signals                                  │
│                                                                      │
│ For each food, add:                                                │
│ ├─ Nutritional breakdown (per serving)                             │
│ ├─ Per-signal contribution (why score = 84)                        │
│ ├─ Cooking instructions (warm method, add ghee)                    │
│ └─ Warnings (if any)                                               │
│                                                                      │
│ Output: Formatted JSON                                             │
│ {                                                                   │
│   "breakfastPlan": {                                               │
│     "confidence": 0.82,                                            │
│     "items": [                                                     │
│       {                                                            │
│         "food": "Basmati Rice",                                    │
│         "quantity": "1 cup",                                       │
│         "serving": "200g",                                         │
│         "score": 78,                                              │
│         "reasoning": {                                            │
│           "dosha_rule": 72,                                       │
│           "taste_dosha": 76,                                      │
│           "kg": 80,                                               │
│           "ml": 78,                                               │
│           "viruddha": 100,                                        │
│           "pathya": 75                                            │
│         },                                                        │
│         "nutrition": {                                            │
│           "calories": 300,                                        │
│           "protein_g": 8,                                         │
│           "carbs_g": 45,                                          │
│           "fat_g": 2                                              │
│         },                                                        │
│         "explanation": "Rice is grounding (heavy), sweet
│                         (balances Vata). For Kapha, limit
│                         quantity but balance with warming cooking."
│       },                                                          │
│       ...more items...                                            │
│     ],                                                            │
│     "totalNutrition": {                                           │
│       "calories": 500,                                            │
│       "protein_g": 17,                                            │
│       "macro_split": "34%protein, 50%carbs, 16%fat"              │
│     }                                                             │
│   },                                                              │
│   "overall_confidence": 0.81,                                     │
│   "warnings": [                                                   │
│     "Turmeric + Milk may interact; avoid combining"               │
│   ],                                                              │
│   "personalization": "Diet emphasizes warming & drying qualities
│                       per Kapha constitution."                     │
│ }                                                                  │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
       ┌───────────────────┴───────────────────┐
       │                                       │
       ↓                                       ↓
   DOCTOR              OR              REJECT & ITERATE
   ┌───────────────────────┐                  │
   │ REVIEW                │                  │
   ├───────────────────────┤                  │
   │ ✓ Accept              │                  │
   │ ✓ Edit items          │──┐               │
   │ ✓ Add notes           │  │               │
   │ ✓ Prescribe           │  │               │
   └───────────────────────┘  │               │
        │                     │               │
        │ AUDIT LOGGED       │               │
        │ (who, when, action) │               │
        │                     │               │
        ├─────────────────────┴───────────────┤
        │                                     │
        ↓                                     ↓
    SAVE TO DB                     REGENERATE WITH
    (immutable)                     NEW CONSTRAINTS
                                    (loop back to filtering)
        │
        ↓
   PRESCRIBE TO PATIENT
   (notification sent)
        │
        ↓
  ┌──────────────────────────────┐
  │ PATIENT DASHBOARD            │
  ├──────────────────────────────┤
  │ Today's Meals:               │
  │ ☐ Breakfast: Rice+Mung+...   │
  │ ☐ Lunch: ...                 │
  │ ☐ Dinner: ...                │
  │                              │
  │ Wellness Log:                │
  │ Water: __ glasses            │
  │ Sleep: __ hours              │
  │ Bowel: □ Normal □ Off        │
  │ Mood: 1-10                   │
  │ Notes: [text]                │
  └──────────────────────────────┘
        │
        ├─ Patient marks items complete
        ├─ Patient logs wellness
        └─ Patient submits feedback
                │
                ↓
    ┌───────────────────────────────┐
    │ FEEDBACK LOOP                 │
    ├───────────────────────────────┤
    │ Data Stored:                  │
    │ - Diet prescribed             │
    │ - Foods eaten                 │
    │ - Patient outcomes            │
    │ - Doctor reaction             │
    │                               │
    │ System Learning:              │
    │ - If "felt better": turmeric  │
    │   +confidence for Kapha       │
    │ - If "felt worse":             │
    │   -confidence for food combo  │
    │                               │
    │ Next Diet (for similar patient):
    │ - XGBoost weights refined     │
    │ - Food scores improve         │
    │ - System → 80% accuracy       │
    └───────────────────────────────┘
```

---

## Architecture Explanation Template

**When asked: "Explain your architecture"**

**Answer in 3 minutes using this structure:**

```
"Our system has 5 main components connected by specific data flows:

COMPONENT 1 - Input Layer (Patient Profile)
└─ We collect: age, constitution, conditions, allergies
└─ Output: Patient object with all constraints

COMPONENT 2 - Classification Layer (ML Prakriti)
└─ Input: Questionnaire (20 Qs)
└─ Predict: Vata/Pitta/Kapha probability
└─ Output: Confirmed prakriti + confidence

COMPONENT 3 - Filtering Layer (Rules Engine)
└─ Input: 100k foods + patient constraints
└─ Apply: 5 rules (dosha + viruddha + pathya + allergies + KG)
└─ Output: 300 suitable foods

COMPONENT 4 - Scoring Layer (6-Signal)
└─ Input: 300 foods + patient prakriti
└─ Compute: 6 signals (rules, ML, KG, taste, safety, disease)
└─ Output: 300 foods each with score + confidence

COMPONENT 5 - Composition Layer (Optimizer)
└─ Input: 300 scored foods + calorie budgets
└─ Algorithm: Balanced meal selection
└─ Output: 3 optimized meals (breakfast, lunch, dinner)

COMPONENT 6 - Presentation Layer (Formatting)
└─ Input: 3 meals + scores
└─ Add: Nutrition, explanations, warnings
└─ Output: JSON: {meals, confidence, warnings, personalization}

COMPONENT 7 - Persistence Layer (Doctor + Patient Apps)
└─ Doctor reviews, edits, prescribes (audited)
└─ Patient sees, logs adherence, gives feedback
└─ System learns from outcomes

Each component is independently testable, replaceable, and fails gracefully."
```

---

# CRITERION 3: THEME IMPLEMENTATION (AYURVEDA)

## What Judges Are Actually Assessing

```
NOT: "Do you mention Ayurveda?"
YES: "Do you UNDERSTAND Ayurveda deeply enough that every feature
      is grounded in actual Ayurvedic philosophy?"

Red Flags:
├─ Surface-level implementation (food database labeled with doshas)
├─ Can't explain WHY you chose a particular approach
├─ Recommendations don't respect classical Ayurvedic logic
└─ Treats Ayurveda as data, not as a coherent system

Green Flags:
├─ Can explain Ayurvedic philosophy clearly
├─ Every feature reflects actual Ayurvedic principles
├─ You can trace classical sources (Charaka, Sushruta)
├─ System respects Ayurvedic non-negotiables (viruddha, doshas)
└─ You show understanding of Therasound contradictions
```

---

## Deep Ayurvedic Knowledge You Must Have

### **Pillar 1: The 3 Doshas (Not Just Names)**

**Surface Knowledge ❌:**
```
"There are 3 doshas: Vata, Pitta, Kapha."
```

**Deep Knowledge ✅:**
```
VATA (Vayu—Air + Ether):
├─ Qualities: Light, dry, cold, mobile, rough, subtle
├─ Body parts: Nervous system, colon, bones, skin, joints
├─ Functions: Movement, circulation, nerve impulses, creativity
├─ Age phase: 60+ (Vata increases with age)
├─ Season: Fall/Winter (Vata season)
├─ Time of day: 2-6 AM, 2-6 PM (Vata times)
├─ When balanced: Creative, enthusiastic, flexible
├─ When imbalanced: Anxious, dry skin, constipation, insomnia
│
├─ Dietary needs:
│  ├─ OPPOSITE qualities needed: Warm, moist, grounding
│  ├─ Foods: Ghee (warm), rice (grounding), sesame (oily)
│  ├─ Tastes: Sweet balances Vata (opposes air/light quality)
│  ├─ Preparation: Warm-cooked, oiled, mushy (not raw/cold)
│  └─ Timing: Regular meals at same time (Vata needs routine)
│
└─ Spring/Summer imbalance:
   ├─ Even though summer theoretically increases Pitta
   ├─ Vata individuals in summer need MORE Vata care
   ├─ Because their natural Vata tendency doesn't reverse
   └─ Seasonal adjustment = overlay on prakriti, not replacement

PITTA (Agni—Fire + Water):
├─ Qualities: Hot, sharp, oily, light, penetrating, liquid
├─ Body parts: Digestive system, liver, eyes, blood, skin
├─ Functions: Digestion, metabolism, body temperature, vision
├─ Age phase: 30-60 (Pitta increases, body transforms)
├─ Season: Summer (Pitta season—heat increases)
├─ Time of day: 10 AM-2 PM, 10 PM-2 AM (Pitta times)
├─ When balanced: Intelligent, focused, courageous, good digestion
├─ When imbalanced: Angry, acidic, inflammatory, skin rashes
│
├─ Dietary needs:
│  ├─ OPPOSITE qualities needed: Cool, dry, calming
│  ├─ Foods: Coconut (cooling), cucumber (hydrating), ghee (balancing)
│  ├─ Avoid: Spicy, hot, stimulating, alcohol
│  ├─ Tastes: Bitter + astringent pacify Pitta (oppose hot quality)
│  ├─ Preparation: Cool/room temperature, raw acceptable
│  └─ Timing: Moderate eating (Pitta has strong appetite)
│
└─ Winter management:
   ├─ Even Pitta individual needs warming in winter
   ├─ Seasonal modulation gets incorporated
   └─ Your system: age_phase + seasonal adjustment = layered

KAPHA (Prithvi—Earth + Water):
├─ Qualities: Heavy, cold, oily, stable, dense, smooth
├─ Body parts: Chest, stomach, adipose tissue, joints
├─ Functions: Stability, lubrication, immunity, growth
├─ Age phase: 0-30 (Kapha increases, body building phase)
├─ Season: Spring (Kapha season—wet, heavy)
├─ Time of day: 6-10 AM, 6-10 PM (Kapha times)
├─ When balanced: Strong immunity, stable, compassionate, grounded
├─ When imbalanced: Lethargic, heavy, sluggish digestion, weight gain
│
├─ Dietary needs:
│  ├─ OPPOSITE qualities needed: Warm, dry, stimulating
│  ├─ Foods: Ginger (stimulating), millet (drying), turmeric (warming)
│  ├─ Avoid: Heavy, oily, sweet, cold, dairy excess
│  ├─ Tastes: Pungent + bitter + astringent pacify Kapha
│  ├─ Preparation: Light, warm, spiced, dry-roasted
│  └─ Timing: Eat lighter (Kapha has slow digestion)
│
└─ Purpose of opposite tastes:
   └─ Ayurveda philosophy: "Like increases like, opposite decreases"
   └─ Sweet increases Kapha (both heavy, stable)
   └─ Bitter decreases Kapha (bitter is light, dry)
```

**Your System Implementation:**
```
✅ In 6-component scorer:
   ├─ Dosha rules CSV: encodes these opposites
   ├─ Taste-dosha matrix: sweet_vata=high, bitter_vata=medium
   ├─ Age-phase weighting: 0-30 Kapha emphasis, 60+ Vata emphasis
   └─ Seasonal modulation: March→Pitta increasing (not decreasing)

✅ Your diet generator respects this:
   ├─ Vata patient gets: warm, oily, grounding meals
   ├─ Pitta patient gets: cool, dry, calming meals
   ├─ Kapha patient gets: warm, dry, stimulating meals
   └─ Even if same season/age, doshas get different recommendations

✅ Questions you can answer:
   └─ "Why do both age and season matter if we already know prakriti?"
      Answer: "Because doshas have natural phases. A Vata 65-year-old
               needs MORE Vata care (age phase increase). Same person
               in summer also needs more Vata care (summer isn't Vata
               season, but constitutional Vata is baseline to respect)."
```

---

### **Pillar 2: The 6 Tastes (Rasa) & Their Effects**

**Surface Knowledge ❌:**
```
"Foods have tastes."
```

**Deep Knowledge ✅:**
```
RASA (Taste) Effects on Doshas:

| Rasa | Qualities | Dosha Effect | Example |
|------|----------|-------------|---------|
| SWEET | Heavy, oily, cold | ↑ Kapha, ↓ Vata&Pitta | Ghee, sugar, milk |
| SOUR | Hot, light | ↑ Pitta&Kapha, ↓ Vata | Lemon, yogurt, tamarind |
| SALTY | Hot, heavy, oily | ↑ Pitta&Kapha, ↓ Vata | Salt, seaweed |
| PUNGENT | Hot, light, dry | ↑ Vata&Pitta, ↓ Kapha | Ginger, chili, pepper |
| BITTER | Light, dry, cold | ↑ Vata, ↓ Pitta&Kapha | Neem, turmeric, greens |
| ASTRINGENT | Heavy, dry, cold | ↑ Vata, ↓ Pitta&Kapha | Pomegranate, beans |

HOW YOUR SYSTEM USES THIS:

Scenario: Kapha patient needs meal

Step 1 - Identify Kapha needs:
└─ Opposite to heavy/cold/oily: Need warm/dry/light

Step 2 - Find tastes that pacify Kapha:
├─ Pungent: Hot + dry + light ✓ (opposes Kapha qualities)
├─ Bitter: Dry + cold (dry good, but cold isn't ideal)
├─ Astringent: Dry (good, but not warm)
└─ Best: Pungent (ginger, turmeric, black pepper)

Step 3 - Find foods with Pungent rasa:
├─ Ginger (score +40 Kapha-specific)
├─ Turmeric (score +35)
├─ Black pepper (score +33)
└─ Your scorer: Query foods WHERE primary_rasa = "pungent"

Step 4 - Compose meal around pungent foods:
├─ Main: Mung dhal (astringent, drying)
├─ Spice: Turmeric + Ginger (pungent)
├─ Cooking: Dry-roasted (not oiled)
└─ Result: Meal naturally opposes Kapha qualities

THEORETICAL DEPTH Check:
└─ Can you explain WHY? "Because Ayurveda principle: 'like increases
   like, opposite decreases.' Kapha is heavy-cold-oily, so OPPOSITE
   qualities (light-warm-dry) pacify it. Pungent rasa = hot+dry+light
   = OPPOSITE, so pungent foods naturally balance Kapha."
```

**Your System Implementation:**
```
✅ Taste-Dosha Matrix (6×3):
   ├─ Row: All 6 tastes
   ├─ Column: Vata, Pitta, Kapha
   ├─ Cell value: Score (0-100) if that taste pacifies that dosha
   └─ Used in scoring: For each food, extract taste → matrix lookup

✅ Food Database Enrichment:
   ├─ Every food has: rasa[] (can have multiple)
   ├─ Example: Turmeric = [bitter, astringent]
   ├─ Example: Ghee = [sweet]
   ├─ Used in scorer: Lookup matrix for each rasa

✅ Scoring Integration:
   └─ Taste-dosha score = avg of all rasas
      └─ Turmeric (bitter + astringent) for Kapha:
         └─ bitter_kapha_score + astringent_kapha_score / 2

✅ Questions you can answer:
   └─ "Why does turmeric score differently for Vata vs Kapha?"
      Answer: "Because turmeric is bitter-astringent.
              Bitter: ↓ Kapha (good for Kapha) but ↑ Vata (bad for Vata)
              Astringent: ↓ Both, but ↑ Vata (bad for Vata)
              Net: Turmeric good for Kapha, mediocre for Vata.
              Your system: Kapha gets +70, Vata gets +45 for turmeric."
```

---

### **Pillar 3: Viruddha Ahara (Incompatible Foods)**

**Surface Knowledge ❌:**
```
"Some foods don't go together."
```

**Deep Knowledge ✅:**
```
VIRUDDHA AHARA (Charaka 1.25): Foods that shouldn't be combined
because their qualities conflict or are toxic when mixed.

CLASSICAL EXAMPLES:

| Pair | Why | Effect |
|------|-----|--------|
| Milk + Fish | Different elements (water vs liquid protein) fuse poorly | Viruddha → toxins form |
| Honey + Ghee | Opposite thermal properties create imbalance | Can clog channels |
| Fruit + Milk | Fruit is sour (Pitta) + milk is sweet (Kapha); energies conflict | Sour curdles milk |
| Hot + Cold water after hot food | Thermal shock to agni (digestive fire) | Extinguishes digestion |
| Meat + Milk | Heavy protein overload | Clogs channels, creates ama (toxins) |

MECHANISM (Deeper):

Viruddha = Qualities/Elements conflict at elemental level
├─ Milk: Primarily Water element (cold, heavy, sweet)
├─ Fish: Primarily Water element BUT energetically "liquid protein"
├─ When combined: Qualities clash → body doesn't know how to digest
└─ Result: Partially undigested → stored as ama (metabolic toxins)

SEVERITY SPECTRUM:

Safe pair: Ghee + rice = synergistic (both heavy, warm) → compatible
Caution pair: Ghee + quantity adjustment
Warning pair: Milk + fish = avoid
Danger pair: Incompatible toxins form

YOUR SYSTEM IMPLEMENTATION:

✅ Viruddha Engine:
   ├─ CSV table: viruddha_pairs.csv
   ├─ Columns: food1, food2, severity (1-10), reason
   ├─ Data: 10,000+ pairs encoded
   ├─ Example rows:
   │  milk,fish,8,"water+liquid protein = elemental conflict"
   │  honey,ghee,6,"opposite thermal properties"
   │  fruit,milk,5,"sour curdles milk"
   │
   └─ Algorithm (during meal composition):
      ├─ For each pair of foods in meal:
      ├─ Check if (food1, food2) in viruddha_pairs
      ├─ If found: Score penalty -= severity × 10
      └─ If very severe (>7): Flag as warning to doctor

✅ Scoring Integration:
   ├─ Signal 5 (Viruddha Safety): 6% weight
   ├─ Applied AFTER meal composition
   ├─ Example: Turmeric + ghee + rice (comfortable) = score 100
   ├─ Example: Milk + fish + rice (viruddha pair) = score 30
   └─ Doctor sees: "Viruddha pair detected in meal"

✅ Questions you can answer:
   └─ "Why is milk + fish bad?"
      Answer: "Because Charaka explains: milk is heavy-sweet-cold (water
              element), fish is liquid-protein (also water but energetically
              different). When combined, qualities conflict. The body can't
              digest them coherently, leading to ama (metabolic toxins).
              Over time: inflammation, allergies, poor health.
              Our system: Flags as severity 8/10 incompatibility."
```

---

### **Pillar 4: Ritucharya (Seasonal Adaptation)**

**Surface Knowledge ❌:**
```
"Seasons affect diet."
```

**Deep Knowledge ✅:**
```
RITUCHARYA (Charaka 3.1): Indian seasonal dosha cycles

CLASSICAL MAPPING (Based on temperature, humidity, sun):

| Season | Dates (India) | Dosha ↑ | Why | Dietary Focus |
|--------|---------------|---------|-----|----------------|
| HEMANTA | Oct-Nov | Kapha ↑ | Cold increases heavy | Light, warm |
| SHISHIRA | Dec-Jan | Vata ↑ (still cold cycle) | Cold, dry | Warm, oiled |
| VASANTA | Feb-Mar | Kapha ↑ | Melting snow = moisture | Light, dry |
| GRISMA | Apr-May | Pitta ↑ | Heat increases Pitta | Cool, sweet |
| VARSHA | Jun-Aug | Vata ↑ + Pitta excess | Rainy + cool = wet+unstable | Warm, bitter |
| SHARAD | Sep-Oct | Pitta + excess heat residue | Post-summer cooling | Cooling, then light |

YOUR SYSTEM IMPLEMENTATION:

✅ Ritucharya Module:
   ├─ Indian calendar month → mapped to season
   ├─ Example: March = Vasanta (Kapha season)
   │  └─ Dosha_weight['Kapha'] *= 1.3 (Kapha increases)
   │  └─ Recommended_tastes upweight: pungent, bitter, astringent
   │
   ├─ Example: June = Varsha (Vata season)
   │  └─ Dosha_weight['Vata'] *= 1.2 (Vata increases)
   │  └─ Recommended_tastes upweight: sweet, sour, salty
   │
   └─ Applied in scorer:
      ├─ Before season adjustment: Vata score 70
      ├─ If June + Varsha season: Vata weight becomes 1.2
      ├─ After adjustment: Effective score = 70 × 1.2 = 84
      └─ Vata-balancing foods boosted in June

✅ Seasonal Personalization:
   ├─ 65yo Vata patient, measured during March (Vasanta)
   │  ├─ Base: Vata + age phase (60+ = Vata) → strong Vata emphasis
   │  ├─ Season: Vasanta = Kapha season
   │  ├─ Net: Mild Kapha overlay on Vata recommendation
   │  ├─ Result: Warm diet (Vata needs) with some drying (Kapha needs)
   │  └─ Meal: Turmeric + ginger (warm) + millet (drying)
   │
   └─ Same patient in June (Varsha = Vata season)
      ├─ Base: Vata emphasis (unchanged)
      ├─ Season: Varsha = MORE Vata increase
      ├─ Net: STRONG Vata emphasis
      └─ Meal: Warm, oiled, grounding (turmeric+ghee+rice)

✅ Questions you can answer:
   └─ "Why do the same person's diet change if prakriti is fixed?"
      Answer: "Because Ritucharya: seasons naturally increase doshas.
              Varsha (rainy June-Aug) increases Vata (unstable, mobile).
              A Vata person gets EXTRA Vata boost in Varsha.
              So they need MORE Vata-balancing in June than in April.
              Your system: Seasonal multiplier applied on top of prakriti weight."
```

---

### **Pillar 5: Agni (Digestive Fire) & Ama (Toxins)**

**Surface Knowledge ❌:**
```
"Digestion matters."
```

**Deep Knowledge ✅:**
```
AGNI (Jatharagni = Digestive Fire):

Three states:
├─ SAMAGNI = Balanced digestion
│  ├─ Pitta dominant (fire element)
│  ├─ Digests all foods properly
│  └─ Creates ojas (vital essence)
│
├─ MANDAGNI = Weak digestion
│  ├─ Kapha dominant (water extinguishes fire)
│  ├─ Can't digest heavy foods
│  └─ Needs light, stimulating foods
│
└─ TIKSHNA = Excessive digestion (hyperacidity)
   ├─ Pitta excessive (too much fire)
   ├─ Digestive system inflamed
   └─ Needs cooling, soothing foods

AMA (Metabolic Toxins):

Created when:
├─ Wrong food combinations (viruddha pairs)
├─ Weak agni (can't digest food → undigested residue)
├─ Eating against constitution (Vata eating raw cold)
├─ Emotional stress during eating
└─ Eating at wrong time of day

Effects:
├─ Accumulates in GI tract, joints, channel
├─ Leads to: allergies, inflammation, joint pain, fatigue
├─ Can't be cleared by normal cleansing
└─ Requires specific herbal protocols

YOUR SYSTEM CONSIDERATION:

✅ Pathya-Apathya Rules:
   ├─ For weak digestion (mandagni): Recommend light, dry, warm foods
   ├─ Example: Kapha + weak digestion → Turmeric + ginger (stimulates fire)
   ├─ Example: Pitta + excessive digestion → Cool foods + light portions
   └─ Food selection indirectly optimizes agni

✅ Viruddha Safety:
   ├─ By avoiding viruddha pairs, you PREVENT ama formation
   ├─ System flags: "This pair creates ama"
   └─ Doctor sees warning → removes incompatibility

✅ Questions you can answer:
   └─ "Why is turmeric recommended for Kapha with poor digestion?"
      Answer: "Because Kapha condition often has mandagni (weak agni).
              Water element (Kapha) extinguishes digestive fire.
              Turmeric is hot (fire), dry (opposite to Kapha heaviness),
              and bitter (lightening).
              Together: Turmeric stimulates agni, allowing proper digestion.
              This prevents ama formation."
```

---

### **Pillar 6: Pathya-Apathya (Wholesome-Unwholesome)**

**Surface Knowledge ❌:**
```
"Some foods are good, some are bad."
```

**Deep Knowledge ✅:**
```
PATHYA (Wholesome Foods for Condition):
└─ Foods that alleviate condition, support healing

APATHYA (Unwholesome Foods for Condition):
└─ Foods that aggravate condition, hinder healing

EXAMPLE 1 - Diabetes (Madhumeha):

Pathya Foods:
├─ Low GI grains: Millet, barley (not rice/wheat)
├─ Legumes: Mung, urid (high fiber, low GI)
├─ Vegetables: Bitter greens, leafy vegetables (diabetes is Kapha disorder)
├─ Spices: Turmeric (anti-inflammatory), fenugreek (blood sugar)
├─ Fats: Ghee in moderation (allows nutrient absorption)
└─ Preparation: Light, dry-roasted, warm

Apathya Foods (AVOID):
├─ Sugar, honey (obviously increases blood sugar)
├─ Rice, white bread (refined carbs spike glucose)
├─ Dairy excess (Kapha-increasing, heavy)
├─ Oil (excess fat prevents insulin sensitivity)
├─ Cold foods (weaken digestion)
└─ Midnight eating (disrupts agni)

MECHANISM (Why turmeric helps diabetes):
├─ Diabetes root cause (Ayurvedic): Kapha disorder in pancreas
├─ Kapha is heavy, cold, oily → needs opposite: light, warm, dry
├─ Turmeric is bitter (light), warm (heating), dry
├─ Curcumin (active compound) = anti-inflammatory
├─ Result: Turmeric directly opposes diabetes cause
└─ Modern science validates: Curcumin ↓ blood glucose

EXAMPLE 2 - Joint Pain (Amavata):

Pathya Foods:
├─ Anti-inflammatory: Turmeric, ginger (remove ama)
├─ Light carbs: Millet (not heavy rice)
├─ Warm oils: Sesame oil (improves circulation)
├─ Spices: Black pepper, cinnamon (stimulate digestion)
└─ NOT dairy, NOT cold foods

Apathya Foods:
├─ Heavy legumes: Chickpeas (can aggravate ama)
├─ Dairy excess: Increases ama production
├─ Cold foods: Ice, cold drinks (decrease agni)
└─ Red meat: Creates ama in joints

YOUR SYSTEM IMPLEMENTATION:

✅ Pathya-Apathya Engine:
   ├─ Data source: Dr. Joshi's disease guidelines (PDFs encoded)
   ├─ Database: pathya_rules.csv with 10 conditions
   ├─ Example rows:
   │  condition, pathya_foods, apathya_foods
   │  diabetes, "millet,mung,turmeric", "sugar,rice,dairy"
   │  arthritis, "sesame,ginger,turmeric", "chickpea,milk,cold"
   │
   ├─ Algorithm (during scoring):
   │  ├─ Get patient condition
   │  ├─ Load pathya_rules[condition]
   │  ├─ If food in pathya: score += 20 bonus
   │  ├─ If food in apathya: score -= 20 penalty
   │  └─ Classical precedence: Viruddha > Apathya > Prakriti
   │     └─ Safety > Disease > Consti

tution
   │
   └─ Applied in Signal 6 (Pathya-Apathya): 8% weight

✅ Questions you can answer:
   └─ "Why are different foods recommended for diabetes vs arthritis?"
      Answer: "Because different conditions have different root causes:
              Diabetes = Kapha disorder in pancreas (needs warm/dry/light)
              Arthritis = Vata disorder in joints (needs warm/oily/grounding)
              Same person: If Kapha with diabetes, different diet than
              same Kapha with arthritis.
              Pathya foods directly target the condition's imbalance."
```

---

## Demonstrating Deep Ayurvedic Knowledge (In Competition)

### **When Asked: "How do you determine if a food is good for a prakriti?"**

**Weak Answer ❌:**
```
"We have a CSV file with foods and their dosha affinities."
```

**Strong Answer ✅:**
```
"We use four layers of Ayurvedic logic:

Layer 1 - Opposite Qualities:
└─ Principle: 'Like increases like, opposite decreases'
└─ Example: Vata is dry-cold-light → opposite = wet-warm-heavy
└─ Foods with wet-warm-heavy qualities (ghee, rice, oil) balance Vata
└─ We encode this in our taste-dosha matrix

Layer 2 - Rasa (Taste) Mapping:
└─ Each of 6 tastes has specific effects on doshas
└─ Sweet pacifies Vata (both are heaviness-oriented)
└─ Bitter pacifies Kapha (both are drying-oriented)
└─ Our system looks up food's taste → matrix → dosha effect

Layer 3 - Viruddha Avoidance:
└─ Even if both foods are individually good, some pairs create toxins
└─ Example: Milk (sweet-cold) + Fish (moving-protein) = conflicting energies
└─ We flag these pairs as warnings

Layer 4 - Classical Sources:
└─ Encode rules from Charaka (3,405 rules)
└─ Reference Sushruta Samhita for contraindications
└─ Our scoring: If classical source says yes → +25% weight

Result: Food recommendations aren't arbitrary; they're grounded in
Ayurvedic philosophy + classical texts + implemented via scoring."
```

---

### **When Asked: "Does your system respect Ayurvedic principles?"**

**Weak Answer ❌:**
```
"Yes, we use Ayurvedic rules."
```

**Strong Answer ✅:**
```
"Yes, and here's how we demonstrate it:

Principle 1 - Prakriti Centrality:
└─ Ayurveda says: Each person has fixed constitution (prakriti)
└─ Your system: Asks 20-question questionnaire (87.9% accuracy)
└─ Then: ALL recommendations personalized to prakriti
└─ Proof: Same food scores differently for Vata vs Kapha

Principle 2 - Opposite Qualities:
└─ Ayurveda says: Opposite qualities balance doshas
└─ Your system: Taste-dosha matrix encodes this principle
└─ Proof: Food with opposite qualities scores higher for that dosha

Principle 3 - Viruddha Ahara (Food Safety):
└─ Ayurveda says: Some combinations are toxic
└─ Your system: Flags 10,000+ incompatible pairs
└─ Proof: Milk + fish = severity 8/10 warning

Principle 4 - Ritucharya (Seasonal):
└─ Ayurveda says: Seasons increase doshas (need adaptation)
└─ Your system: Seasonally modulates dosha weights
└─ Proof: Same person gets different meals in June vs December

Principle 5 - Agni & Digestion:
└─ Ayurveda says: Weak digestion creates toxins (ama)
└─ Your system: Recommends digestive foods per condition
└─ Proof: Diabetes patient gets turmeric (stimulates agni)

Principle 6 - Pathya-Apathya (Disease-Specific):
└─ Ayurveda says: Some foods heal, some harm specific conditions
└─ Your system: Loads condition-specific pathya rules
└─ Proof: Diabetes patient avoids sugar; arthritis patient avoids cold

BOTTOM LINE: We didn't force-fit Ayurveda into an AI system.
We built the AI system AROUND Ayurvedic principles.
Every feature reflects actual classical philosophy."
```

---

## Ayurvedic Authenticity Checklist

Before competition, make sure you can demonstrate:

```
□ Can explain the 3 doshas with their qualities (not just names)
□ Can explain why opposite qualities balance doshas (principle, not rule)
□ Can explain 6 tastes and their dosha effects
□ Can explain viruddha ahara and give 3 examples
□ Can explain ritucharya (seasonal) and why it matters
□ Can explain agni and ama and their role in disease
□ Can explain pathya-apathya and give 1-2 disease examples
□ Can trace at least 3 features in your system to classical sources
□ Can explain why different patients get different diets (not demographic bias)
□ Can defend your choices against "why not just use modern nutrition?"
```

---

## Summary: How Your RasaCare Demonstrates Deep Ayurvedic Implementation

```
TECHNICAL COMPLEXITY ✅:
├─ 2 databases (PostgreSQL + Neo4j)
├─ Custom ML (37 features, class imbalance handled)
├─ 6-signal integration with fallbacks
├─ 3,405 encoded rules + 10k viruddha pairs
├─ Data pipelines (enrichment, sync, audit)
└─ Production patterns (migrations, validation, async)

LOGIC & ARCHITECTURE ✅:
├─ 6-layer deterministic pipeline (Repo→Rules→Optimizer→Scorer→Presenter→Generator)
├─ Each layer: Input → Transform → Output clearly defined
├─ Data flows traced (questionnaire → prakriti → diet → patient → feedback)
├─ Failure modes documented (Neo4j down → graceful degradation)
├─ No black boxes (every recommendation ⟵ traceable to signals)
└─ Testable independently (unit tests for each layer)

THEME IMPLEMENTATION ✅:
├─ Every feature rooted in Ayurvedic philosophy (not surface-level)
├─ Classical sources cited (Charaka, Sushruta, Ritucharya)
├─ Opposite-qualities principle implemented (core to 6-component scorer)
├─ Viruddha ahara respected (safety mechanism)
├─ Prakriti centrality maintained (not demographic/generic)
├─ Disease-specific pathya rules encoded (not one-size-fits-all)
└─ Can defend every choice with Ayurvedic reasoning

YOUR COMPETITIVE ADVANTAGE:
└─ You combine deep Ayurvedic knowledge + rigorous technical implementation
└─ Not a food database labeled with doshas
└─ Not an AI system with Ayurveda bolted on
└─ A system DESIGNED around Ayurvedic principles at architectural level
```

---


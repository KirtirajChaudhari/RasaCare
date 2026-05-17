// ============================================================================
// KG V2 SCHEMA — RasaCare Knowledge Graph
// Version: 2.0.0
// Date: 2026-05-16
// Run this script ONCE on a fresh Neo4j instance, or after a full graph wipe.
// Safe to re-run: all statements use IF NOT EXISTS / IF EXISTS guards.
// ============================================================================


// ----------------------------------------------------------------------------
// SECTION 0 — DROP V1 LEGACY CONSTRAINTS
// V1 used name-based uniqueness on individual label types.
// These conflict with the V2 canonical_id-based constraint system.
// ----------------------------------------------------------------------------

DROP CONSTRAINT entity_name IF EXISTS;
DROP CONSTRAINT food_name IF EXISTS;
DROP CONSTRAINT herb_name IF EXISTS;
DROP CONSTRAINT dosha_name IF EXISTS;
DROP CONSTRAINT food_canonical_name IF EXISTS;
DROP CONSTRAINT herb_canonical_name IF EXISTS;


// ----------------------------------------------------------------------------
// SECTION 1 — NODE UNIQUENESS CONSTRAINTS (canonical_id)
//
// Every node in the V2 graph MUST have a canonical_id.
// Format: F000001 (food), H000001 (herb), D000001 (disease),
//         DO000001 (dosha), ND000001 (nutrient), AP000001 (AyurvedicProperty),
//         SD000001 (SourceDocument), ER000001 (ExtractionRun)
//
// The :Entity base label is applied to ALL substantive nodes.
// Subtype labels (:Food, :Herb, etc.) are applied in addition.
// ----------------------------------------------------------------------------

CREATE CONSTRAINT entity_canonical_id IF NOT EXISTS
  FOR (n:Entity)
  REQUIRE n.canonical_id IS UNIQUE;

// Subtype-specific uniqueness — belt-and-suspenders on top of :Entity constraint
CREATE CONSTRAINT food_canonical_id IF NOT EXISTS
  FOR (n:Food)
  REQUIRE n.canonical_id IS UNIQUE;

CREATE CONSTRAINT herb_canonical_id IF NOT EXISTS
  FOR (n:Herb)
  REQUIRE n.canonical_id IS UNIQUE;

CREATE CONSTRAINT dosha_canonical_id IF NOT EXISTS
  FOR (n:Dosha)
  REQUIRE n.canonical_id IS UNIQUE;

CREATE CONSTRAINT nutrient_canonical_id IF NOT EXISTS
  FOR (n:Nutrient)
  REQUIRE n.canonical_id IS UNIQUE;

CREATE CONSTRAINT condition_canonical_id IF NOT EXISTS
  FOR (n:Condition)
  REQUIRE n.canonical_id IS UNIQUE;

CREATE CONSTRAINT symptom_canonical_id IF NOT EXISTS
  FOR (n:Symptom)
  REQUIRE n.canonical_id IS UNIQUE;

CREATE CONSTRAINT source_document_id IF NOT EXISTS
  FOR (n:SourceDocument)
  REQUIRE n.source_id IS UNIQUE;

CREATE CONSTRAINT extraction_run_id IF NOT EXISTS
  FOR (n:ExtractionRun)
  REQUIRE n.run_id IS UNIQUE;


// ----------------------------------------------------------------------------
// SECTION 2 — PROPERTY EXISTENCE CONSTRAINTS
//
// Every :Entity node MUST have these properties at creation time.
// Neo4j 5.x supports IS NOT NULL constraints.
// ----------------------------------------------------------------------------

// canonical_id is mandatory on all entity nodes
CREATE CONSTRAINT entity_canonical_id_not_null IF NOT EXISTS
  FOR (n:Entity)
  REQUIRE n.canonical_id IS NOT NULL;

// canonical_name is mandatory — used for display and alias seeding
CREATE CONSTRAINT entity_canonical_name_not_null IF NOT EXISTS
  FOR (n:Entity)
  REQUIRE n.canonical_name IS NOT NULL;

// ingested_at is mandatory — pipeline auditability
CREATE CONSTRAINT entity_ingested_at_not_null IF NOT EXISTS
  FOR (n:Entity)
  REQUIRE n.ingested_at IS NOT NULL;


// ----------------------------------------------------------------------------
// SECTION 3 — NODE INDEXES
//
// Performance indexes for the access patterns used by:
//   - kg_service.py  (by canonical_id lookup)
//   - FOOD_ENTITY_RESOLVER (alias array search)
//   - GRAPH_VALIDATION_ENGINE (provenance coverage scan)
// ----------------------------------------------------------------------------

// Primary lookup: canonical_id on base label
CREATE INDEX entity_id_lookup IF NOT EXISTS
  FOR (n:Entity)
  ON (n.canonical_id);

// Canonical name lookup (used in audit and merge detection)
CREATE INDEX entity_name_lookup IF NOT EXISTS
  FOR (n:Entity)
  ON (n.canonical_name);

// Subtype-specific ID indexes (faster for label-specific queries)
CREATE INDEX food_id_lookup IF NOT EXISTS
  FOR (n:Food)
  ON (n.canonical_id);

CREATE INDEX herb_id_lookup IF NOT EXISTS
  FOR (n:Herb)
  ON (n.canonical_id);

CREATE INDEX dosha_id_lookup IF NOT EXISTS
  FOR (n:Dosha)
  ON (n.canonical_id);

CREATE INDEX condition_id_lookup IF NOT EXISTS
  FOR (n:Condition)
  ON (n.canonical_id);

// Source tier index — used for provenance coverage queries
CREATE INDEX entity_source_tier IF NOT EXISTS
  FOR (n:Entity)
  ON (n.source_tier);

// ingested_at index — used for temporal audit queries
CREATE INDEX entity_ingested_at IF NOT EXISTS
  FOR (n:Entity)
  ON (n.ingested_at);


// ----------------------------------------------------------------------------
// SECTION 4 — FULL-TEXT SEARCH INDEX
//
// Enables alias-aware fuzzy search across canonical_aliases array.
// FOOD_ENTITY_RESOLVER uses canonical_aliases for lookup after the
// CANONICAL_ALIAS_REGISTRY SQLite lookup, as a Neo4j-side fallback.
// ----------------------------------------------------------------------------

CREATE FULLTEXT INDEX entity_aliases_fulltext IF NOT EXISTS
  FOR (n:Entity)
  ON EACH [n.canonical_name, n.canonical_aliases];


// ----------------------------------------------------------------------------
// SECTION 5 — RELATIONSHIP INDEXES
//
// Edge property indexes for the most frequent traversal patterns.
// ----------------------------------------------------------------------------

// confidence index — used by EDGE_CONFIDENCE_ENGINE exclusion queries
CREATE INDEX rel_confidence IF NOT EXISTS
  FOR ()-[r:PACIFIES]-()
  ON (r.confidence);

CREATE INDEX rel_confidence_agg IF NOT EXISTS
  FOR ()-[r:AGGRAVATES]-()
  ON (r.confidence);

// disputed flag index — used by DISPUTED_EDGE_HANDLER and recommendation scorer
CREATE INDEX rel_disputed_pacifies IF NOT EXISTS
  FOR ()-[r:PACIFIES]-()
  ON (r.disputed);

CREATE INDEX rel_disputed_aggravates IF NOT EXISTS
  FOR ()-[r:AGGRAVATES]-()
  ON (r.disputed);

// source_tier index on dosha-effect edges — used by conflict resolution
CREATE INDEX rel_source_tier IF NOT EXISTS
  FOR ()-[r:PACIFIES]-()
  ON (r.source_tier);


// ----------------------------------------------------------------------------
// SECTION 6 — SEED DOSHA NODES
//
// These three nodes must exist before any food/herb edge ingestion.
// Canonical IDs D000001–D000003 are reserved by convention.
// Written as MERGE so this section is idempotent.
// ----------------------------------------------------------------------------

MERGE (vata:Entity:Dosha {canonical_id: 'D000001'})
ON CREATE SET
  vata.canonical_name    = 'vata',
  vata.canonical_aliases = ['vata', 'vaata', 'वात'],
  vata.ingested_at       = datetime(),
  vata.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  vata.source_tier       = 2;

MERGE (pitta:Entity:Dosha {canonical_id: 'D000002'})
ON CREATE SET
  pitta.canonical_name    = 'pitta',
  pitta.canonical_aliases = ['pitta', 'pita', 'pittā', 'पित्त'],
  pitta.ingested_at       = datetime(),
  pitta.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  pitta.source_tier       = 2;

MERGE (kapha:Entity:Dosha {canonical_id: 'D000003'})
ON CREATE SET
  kapha.canonical_name    = 'kapha',
  kapha.canonical_aliases = ['kapha', 'kafa', 'कफ'],
  kapha.ingested_at       = datetime(),
  kapha.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  kapha.source_tier       = 2;


// ----------------------------------------------------------------------------
// SECTION 7 — SEED RASA PROPERTY NODES
//
// Rasa (taste) nodes are referenced by HAS_RASA edges from Food/Herb.
// Using AP prefix (AyurvedicProperty). IDs AP000001–AP000006.
// ----------------------------------------------------------------------------

MERGE (madhura:Entity:AyurvedicProperty:Rasa {canonical_id: 'AP000001'})
ON CREATE SET
  madhura.canonical_name    = 'madhura',
  madhura.property_type     = 'rasa',
  madhura.canonical_aliases = ['madhura', 'sweet', 'मधुर'],
  madhura.ingested_at       = datetime(),
  madhura.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  madhura.source_tier       = 2;

MERGE (amla:Entity:AyurvedicProperty:Rasa {canonical_id: 'AP000002'})
ON CREATE SET
  amla.canonical_name    = 'amla',
  amla.property_type     = 'rasa',
  amla.canonical_aliases = ['amla', 'sour', 'अम्ल'],
  amla.ingested_at       = datetime(),
  amla.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  amla.source_tier       = 2;

MERGE (lavana:Entity:AyurvedicProperty:Rasa {canonical_id: 'AP000003'})
ON CREATE SET
  lavana.canonical_name    = 'lavana',
  lavana.property_type     = 'rasa',
  lavana.canonical_aliases = ['lavana', 'salty', 'लवण'],
  lavana.ingested_at       = datetime(),
  lavana.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  lavana.source_tier       = 2;

MERGE (katu:Entity:AyurvedicProperty:Rasa {canonical_id: 'AP000004'})
ON CREATE SET
  katu.canonical_name    = 'katu',
  katu.property_type     = 'rasa',
  katu.canonical_aliases = ['katu', 'pungent', 'कटु'],
  katu.ingested_at       = datetime(),
  katu.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  katu.source_tier       = 2;

MERGE (tikta:Entity:AyurvedicProperty:Rasa {canonical_id: 'AP000005'})
ON CREATE SET
  tikta.canonical_name    = 'tikta',
  tikta.property_type     = 'rasa',
  tikta.canonical_aliases = ['tikta', 'bitter', 'तिक्त'],
  tikta.ingested_at       = datetime(),
  tikta.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  tikta.source_tier       = 2;

MERGE (kashaya:Entity:AyurvedicProperty:Rasa {canonical_id: 'AP000006'})
ON CREATE SET
  kashaya.canonical_name    = 'kashaya',
  kashaya.property_type     = 'rasa',
  kashaya.canonical_aliases = ['kashaya', 'astringent', 'कषाय'],
  kashaya.ingested_at       = datetime(),
  kashaya.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  kashaya.source_tier       = 2;


// ----------------------------------------------------------------------------
// SECTION 8 — SEED VIRYA PROPERTY NODES
// AP000007 = ushna (hot), AP000008 = sheeta (cool)
// ----------------------------------------------------------------------------

MERGE (ushna:Entity:AyurvedicProperty:Virya {canonical_id: 'AP000007'})
ON CREATE SET
  ushna.canonical_name    = 'ushna',
  ushna.property_type     = 'virya',
  ushna.canonical_aliases = ['ushna', 'hot', 'heating', 'उष्ण'],
  ushna.ingested_at       = datetime(),
  ushna.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  ushna.source_tier       = 2;

MERGE (sheeta:Entity:AyurvedicProperty:Virya {canonical_id: 'AP000008'})
ON CREATE SET
  sheeta.canonical_name    = 'sheeta',
  sheeta.property_type     = 'virya',
  sheeta.canonical_aliases = ['sheeta', 'cool', 'cooling', 'cold', 'शीत'],
  sheeta.ingested_at       = datetime(),
  sheeta.created_by_script = 'backend/kg/schema/KG_V2_SCHEMA.cypher',
  sheeta.source_tier       = 2;


// ============================================================================
// END OF SCHEMA — run KG_CONSTRAINTS.cypher next for enforcement validation
// ============================================================================

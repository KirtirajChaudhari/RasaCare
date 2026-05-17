// ============================================================================
// KG CONSTRAINTS — RasaCare Knowledge Graph V2
// Version: 2.0.0
// Date: 2026-05-16
//
// This file serves two purposes:
//   1. PRE-FLIGHT VALIDATION — Run these READ queries before any rebuild to
//      assert the graph state is clean. All should return 0 rows.
//   2. ENFORCEMENT CONSTRAINTS — CREATE CONSTRAINT statements that block
//      non-compliant writes at the Neo4j driver level.
//
// Run after KG_V2_SCHEMA.cypher.
// Safe to re-run (IF NOT EXISTS guards on all CREATE statements).
// ============================================================================


// ============================================================================
// PART A — PRE-FLIGHT VALIDATION QUERIES
//
// Each query MUST return 0 rows on a compliant V2 graph.
// Run these queries via GraphValidationEngine.run_full_audit() before
// triggering a full rebuild. If any returns > 0, the rebuild is blocked.
// ============================================================================

// ---[ V1-LEGACY-01 ]---
// V1 legacy edges: generic :RELATION type must be zero after migration
// Owner: KG_V2_REBUILD_PIPELINE.py → migrate_v1_to_v2()
MATCH ()-[r:RELATION]->()
RETURN 'V1-LEGACY-01' AS check_id,
       'V1 generic :RELATION edges still present' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ CANON-ID-01 ]---
// Every :Entity node must have a non-null canonical_id
// Owner: FOOD_ENTITY_RESOLVER.py → resolve()
MATCH (n:Entity)
WHERE n.canonical_id IS NULL
RETURN 'CANON-ID-01' AS check_id,
       'Entity node missing canonical_id' AS description,
       count(n) AS violation_count,
       collect(n.canonical_name)[..5] AS sample_names;
// Expected: violation_count = 0


// ---[ CANON-ID-02 ]---
// canonical_id format must match pattern [FHDDO][0-9]{6,}
// Note: Cypher regex — F/H/D = food/herb/disease, DO = dosha, AP = AyurvedicProperty
MATCH (n:Entity)
WHERE n.canonical_id IS NOT NULL
  AND NOT n.canonical_id =~ '^(F|H|D|DO|AP|ND|SD|ER|CL|SY|PM|RG)[0-9]{6,}$'
RETURN 'CANON-ID-02' AS check_id,
       'Entity canonical_id does not match required format' AS description,
       count(n) AS violation_count,
       collect(n.canonical_id)[..5] AS sample_ids;
// Expected: violation_count = 0


// ---[ PROV-01 ]---
// Every edge must have a confidence property
// Owner: KG_V2_INGESTOR.py → ingest_edge()
MATCH ()-[r]->()
WHERE r.confidence IS NULL
  AND type(r) IN ['PACIFIES', 'AGGRAVATES', 'HAS_RASA', 'HAS_VIRYA',
                  'BENEFICIAL_FOR', 'CONTRAINDICATED_FOR', 'IS_PATHYA_FOR',
                  'IS_APATHYA_FOR', 'TREATS', 'VIRUDDHA_WITH']
RETURN 'PROV-01' AS check_id,
       'Scored relationship missing confidence property' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ PROV-02 ]---
// Every edge must have a disputed flag
// Owner: KG_V2_INGESTOR.py → ingest_edge()
MATCH ()-[r]->()
WHERE r.disputed IS NULL
  AND type(r) IN ['PACIFIES', 'AGGRAVATES']
RETURN 'PROV-02' AS check_id,
       'Dosha-effect relationship missing disputed flag' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ PROV-03 ]---
// Every edge must have ingested_at
// Owner: KG_V2_INGESTOR.py → _edge_merge_cypher()
MATCH ()-[r]->()
WHERE r.ingested_at IS NULL
  AND type(r) IN ['PACIFIES', 'AGGRAVATES', 'BENEFICIAL_FOR',
                  'CONTRAINDICATED_FOR', 'IS_PATHYA_FOR', 'IS_APATHYA_FOR']
RETURN 'PROV-03' AS check_id,
       'Clinical relationship missing ingested_at' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ PROV-04 ]---
// Every edge must have source_tier
// Owner: KG_V2_INGESTOR.py via ProvenanceRecord.source_tier
MATCH ()-[r]->()
WHERE r.source_tier IS NULL
  AND type(r) IN ['PACIFIES', 'AGGRAVATES', 'BENEFICIAL_FOR', 'CONTRAINDICATED_FOR']
RETURN 'PROV-04' AS check_id,
       'Clinical relationship missing source_tier' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ ONTOLOGY-01 ]---
// No relationship types outside V2_RELATIONSHIP_TYPES are allowed
// (Excludes structural types like ALIAS_OF, DERIVED_FROM, SUPPORTED_BY)
MATCH ()-[r]->()
WHERE NOT type(r) IN [
  'PACIFIES', 'AGGRAVATES', 'HAS_RASA', 'HAS_VIRYA', 'HAS_VIPAKA', 'HAS_GUNA',
  'CONTAINS_NUTRIENT', 'BENEFICIAL_FOR', 'CONTRAINDICATED_FOR',
  'IS_PATHYA_FOR', 'IS_APATHYA_FOR', 'ALIAS_OF', 'DERIVED_FROM',
  'HAS_PRAKRITI_AFFINITY', 'TREATS', 'AGGRAVATES_DISEASE', 'SOURCED_FROM',
  'PART_OF', 'CONTRADICTS', 'SAME_AS', 'VIRUDDHA_WITH', 'COMPATIBLE_WITH',
  'MAY_SUPPORT', 'REQUIRES_REVIEW', 'SUPPORTED_BY', 'DISPUTED_BY',
  'EXTRACTED_FROM', 'NEUTRAL_FOR', 'CONTAINS', 'INDICATED_FOR',
  'CONTRAINDICATED_WITH', 'RECOMMENDED_IN', 'AVOIDED_IN'
]
RETURN 'ONTOLOGY-01' AS check_id,
       'Unknown relationship type found' AS description,
       type(r) AS rel_type,
       count(r) AS violation_count;
// Expected: violation_count = 0 per rel_type


// ---[ CONFIDENCE-01 ]---
// Confidence must be in [0.0, 1.0]
MATCH ()-[r]->()
WHERE r.confidence IS NOT NULL
  AND (r.confidence < 0.0 OR r.confidence > 1.0)
RETURN 'CONFIDENCE-01' AS check_id,
       'Edge confidence outside [0.0, 1.0]' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ CONFIDENCE-02 ]---
// Disputed edges must have confidence = 0.0
MATCH ()-[r]->()
WHERE r.disputed = true AND r.confidence > 0.0
RETURN 'CONFIDENCE-02' AS check_id,
       'Disputed edge has non-zero confidence' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ---[ DEDUP-01 ]---
// No duplicate semantic edges: same (from_id, rel_type, to_id, source_tier)
MATCH (a:Entity)-[r]->(b:Entity)
WITH a.canonical_id AS from_id,
     type(r) AS rel_type,
     b.canonical_id AS to_id,
     r.source_tier AS tier,
     count(r) AS edge_count
WHERE edge_count > 1
  AND rel_type IN ['PACIFIES', 'AGGRAVATES', 'HAS_RASA', 'HAS_VIRYA']
RETURN 'DEDUP-01' AS check_id,
       'Duplicate semantic edges detected' AS description,
       from_id, rel_type, to_id, tier,
       edge_count AS violation_count;
// Expected: no rows returned


// ---[ ORPHAN-01 ]---
// No completely isolated entity nodes (no edges in or out)
MATCH (n:Entity)
WHERE NOT (n)--()
  AND NOT n:Dosha  -- Doshas are valid anchor nodes
RETURN 'ORPHAN-01' AS check_id,
       'Orphan entity node with no edges' AS description,
       count(n) AS violation_count,
       collect(n.canonical_id)[..5] AS sample_ids;
// Expected: violation_count = 0 (warn above 5% of total node count)


// ---[ ALIAS-01 ]---
// canonical_aliases array must exist on all Entity nodes
MATCH (n:Entity)
WHERE n.canonical_aliases IS NULL
RETURN 'ALIAS-01' AS check_id,
       'Entity missing canonical_aliases array' AS description,
       count(n) AS violation_count;
// Expected: violation_count = 0


// ---[ DISPUTED-SCORING-01 ]---
// Disputed edges must NEVER have confidence > 0.0
// This is an integrity check: the recommendation scorer must never see these
MATCH (a:Entity)-[r {disputed: true}]->(b:Entity)
WHERE r.confidence > 0.0
RETURN 'DISPUTED-SCORING-01' AS check_id,
       'Disputed edge exposed to scoring (confidence > 0)' AS description,
       a.canonical_id AS from_id,
       type(r) AS rel_type,
       b.canonical_id AS to_id,
       r.confidence AS current_confidence;
// Expected: 0 rows


// ---[ CLINICAL-SAFETY-01 ]---
// IS_APATHYA_FOR and CONTRAINDICATED_FOR edges must have source_tier <= 2
// (High-stakes clinical exclusions must come from trusted sources only)
MATCH ()-[r:IS_APATHYA_FOR|CONTRAINDICATED_FOR]->()
WHERE r.source_tier > 2
RETURN 'CLINICAL-SAFETY-01' AS check_id,
       'Clinical exclusion edge from untrusted source (Tier > 2)' AS description,
       count(r) AS violation_count;
// Expected: violation_count = 0


// ============================================================================
// PART B — ENFORCEMENT CONSTRAINTS
//
// These CREATE CONSTRAINT statements enforce data quality at write time.
// Neo4j 5.x enforces these at transaction commit — non-compliant writes fail.
// ============================================================================

// Confidence must be typed correctly (not a string)
// Note: Neo4j does not support type constraints directly — enforced via APOC
// or application-level validation in EDGE_CONFIDENCE_ENGINE.py

// Relationship type enforcement is handled at application level by:
//   EdgeSpec.validate() in KG_V2_INGESTOR.py (raises ValueError on unknown type)

// Additional property existence constraints (supplement SECTION 2 of KG_V2_SCHEMA.cypher)
CREATE CONSTRAINT entity_aliases_not_null IF NOT EXISTS
  FOR (n:Entity)
  REQUIRE n.canonical_aliases IS NOT NULL;

CREATE CONSTRAINT source_doc_name_not_null IF NOT EXISTS
  FOR (n:SourceDocument)
  REQUIRE n.source_name IS NOT NULL;

CREATE CONSTRAINT extraction_run_script_not_null IF NOT EXISTS
  FOR (n:ExtractionRun)
  REQUIRE n.script_path IS NOT NULL;


// ============================================================================
// PART C — HEALTH SUMMARY QUERY
//
// Run after migration to get a quick graph state snapshot.
// Used by GRAPH_AUDIT_PIPELINE.py → compute_health_metrics()
// ============================================================================

MATCH (n:Entity)
RETURN labels(n)[1] AS node_type,
       count(n) AS node_count
ORDER BY node_count DESC;

MATCH ()-[r]->()
RETURN type(r) AS relationship_type,
       count(r) AS edge_count,
       avg(r.confidence) AS avg_confidence,
       sum(CASE WHEN r.disputed = true THEN 1 ELSE 0 END) AS disputed_count
ORDER BY edge_count DESC;

// Provenance coverage (target: ≥ 90%)
MATCH ()-[r:PACIFIES|AGGRAVATES|HAS_RASA|HAS_VIRYA|BENEFICIAL_FOR|CONTRAINDICATED_FOR]->()
RETURN
  count(r) AS total_clinical_edges,
  sum(CASE WHEN r.confidence IS NOT NULL THEN 1 ELSE 0 END) AS with_confidence,
  sum(CASE WHEN r.source_tier IS NOT NULL THEN 1 ELSE 0 END) AS with_source_tier,
  sum(CASE WHEN r.ingested_at IS NOT NULL THEN 1 ELSE 0 END) AS with_ingested_at,
  toFloat(sum(CASE WHEN r.confidence IS NOT NULL AND r.source_tier IS NOT NULL
                        AND r.ingested_at IS NOT NULL THEN 1 ELSE 0 END)) / count(r)
    AS provenance_coverage_ratio;

// ============================================================================
// END — run GRAPH_VALIDATION_ENGINE.py for automated compliance checking
// ============================================================================

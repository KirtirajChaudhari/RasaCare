"""
RasaCare Canonical ETL Pipeline — Stage 3.

Package structure (dependency order):

  Layer 0:  MULTILINGUAL_NORMALIZER   — name normalization
            SOURCE_TRUST_SCORER       — tier-based confidence
  Layer 1:  FOOD_ENTITY_RESOLVER      — alias → canonical ID
            DATASET_VALIDATION_ENGINE  — quarantine / fabrication
            PROVENANCE_ENRICHER        — evidence metadata
  Layer 2:  CONFLICT_RESOLVER         — contradiction detection + resolution
  Layer 3:  RULE_RECONCILIATION_ENGINE — Ayurvedic arbitration
            CLINICAL_SAFETY_FILTER     — hard exclusion layer
  Layer 4:  KG_V2_INGESTOR             — Neo4j canonical writer
  Layer 5:  PIPELINE_ORCHESTRATOR      — deterministic DAG runner
"""

"""
RasaCare Knowledge Graph V2 — governed clinical inference layer.

Package structure (dependency order):

  GRAPH_VALIDATION_ENGINE  — audit, drift detection, ontology enforcement
  EDGE_CONFIDENCE_ENGINE   — confidence propagation, trust decay, disputed exclusion
  DISPUTED_EDGE_HANDLER    — dispute lifecycle management
  KG_MERGE_ENGINE          — canonical merge, alias collapse, deduplication
  GRAPH_AUDIT_PIPELINE     — observability, health metrics, snapshot/diff
  KG_V2_REBUILD_PIPELINE   — deterministic rebuild, rollback, migration

All Python files in this package depend on:
  - backend/etl/KG_V2_INGESTOR.py   (NodeSpec, EdgeSpec, V2_RELATIONSHIP_TYPES)
  - backend/etl/CONFLICT_RESOLVER.py (ConflictResolver, ResolutionResult)
  - backend/etl/PROVENANCE_ENRICHER.py (ProvenanceRecord)
  - backend/etl/FOOD_ENTITY_RESOLVER.py (FoodEntityResolver)
  - backend/etl/PIPELINE_ORCHESTRATOR.py (PipelineOrchestrator)

None of these files modify the V1 backend/kg/ layer — they supersede it.
"""

# PROVENANCE SPECIFICATION — RasaCare
**Version:** 1.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Grounded in:** `EXTRACTION_LINEAGE_REPORT.md`, `DATASET_FORENSICS_REPORT.md`, `backend/kg/neo4j_writer.py:178`, `DevDataset/`, `backend/data/`

---

## 1. Problem Statement

The current system stores provenance as a single string field on KG edges: `{source: "Charaka Samhita"}`. This is insufficient because:

- No page, sutra, chapter, or DOI — citations cannot be verified
- No extraction method — a human transcription and an LLM hallucination are indistinguishable
- No confidence score — every edge is implicitly confidence 1.0
- No timestamp — impossible to know when data was last validated
- No pipeline trace — cannot answer "which script produced this node from which file"

The result: when a conflict is detected (833+ in dosha_food_rules.csv), there is no provenance data to use for resolution.

---

## 2. Provenance Data Model

### 2.1 Core Provenance Object

Every data field that enters any RasaCare pipeline MUST be associated with a provenance object. Provenance is stored:
- On KG edge properties (for graph relationships)
- On entity node properties (for Ayurvedic property fields)
- In the audit log (for pipeline run records)

```python
@dataclass
class ProvenanceRecord:
    # Source identification
    source_type: str        # "classical_text" | "peer_reviewed" | "expert_clinical" | 
                            #  "curated_dataset" | "llm_extracted" | "heuristic" | "user_input"
    source_name: str        # Human-readable source name: "Charaka Samhita", "USDA FoodData Central 2025"
    source_tier: int        # 1-4 per DATASET_TRUST_HIERARCHY.md
    
    # Locator (how to find the claim in the source)
    doi: str | None         # DOI for peer-reviewed papers
    isbn: str | None        # ISBN for books
    url: str | None         # URL for web sources (use permanent/archived URLs)
    page: int | None        # Page number in book/PDF
    chapter: str | None     # Chapter identifier: "Sutrasthana 25" or "Chapter 4.1"
    sutra: str | None       # Sutra reference: "25.38" for verse 25, line 38
    row_index: int | None   # Row index in CSV file
    dataset_path: str | None  # Relative path: "backend/data/dosha_food_rules.csv"
    
    # Extraction metadata
    extraction_method: str  # Same controlled vocab as CANONICAL_ENTITY_SCHEMA.md Section 2.3
    extraction_script: str | None  # "backend/scripts/init_kg.py" or "backend/kg/neo4j_writer.py"
    extraction_model: str | None   # LLM model if extraction_method = "llm_extracted"
    extraction_prompt_version: str | None  # Prompt version for reproducibility
    llm_confidence_tag: str | None # "HIGH" | "MEDIUM" | "LOW" (for llm_extracted only)
    
    # Trust
    confidence: float       # 0.0-1.0 calculated per RELATION_CONFIDENCE_MODEL.md
    clinician_verified: bool  # False by default
    clinician_name: str | None  # Name of verifying clinician
    clinician_verification_date: str | None  # ISO-8601
    
    # Temporal
    ingested_at: str        # ISO-8601 UTC timestamp of ingestion
    source_version: str | None  # Dataset version/edition: "2025 release" or "2024-03-15"
    source_published: str | None  # Publication date of source: "2020"
```

### 2.2 Minimal Valid Provenance (Tier 1 Source)

```json
{
  "source_type": "peer_reviewed",
  "source_name": "USDA FoodData Central 2025",
  "source_tier": 1,
  "url": "https://fdc.nal.usda.gov/",
  "dataset_path": "DevDataset/.../USDA.csv",
  "extraction_method": "dataset_lookup",
  "extraction_script": "backend/scripts/enrich_indb_nutrition.py",
  "confidence": 0.90,
  "clinician_verified": false,
  "ingested_at": "2026-05-16T10:00:00Z",
  "source_version": "April 2025 release"
}
```

### 2.3 Minimal Valid Provenance (Classical Text)

```json
{
  "source_type": "classical_text",
  "source_name": "Charaka Samhita",
  "source_tier": 2,
  "chapter": "Sutrasthana 25",
  "sutra": "25.38",
  "extraction_method": "classical_text",
  "extraction_script": "webscrap/scrape_caraka.py",
  "confidence": 0.95,
  "clinician_verified": true,
  "clinician_name": "Dr. Joshi",
  "clinician_verification_date": "2026-03-15",
  "ingested_at": "2026-05-16T10:00:00Z"
}
```

### 2.4 Minimal Valid Provenance (LLM Extraction)

```json
{
  "source_type": "llm_extracted",
  "source_name": "Dr. Joshi SHREEAROGYAM Vol. 3",
  "source_tier": 2,
  "page": 47,
  "dataset_path": "DevDataset/.../llm_extracted_output/joshi_pathya_apathya.csv",
  "extraction_method": "llm_extraction",
  "extraction_model": "claude-opus-4",
  "extraction_prompt_version": "v2.1",
  "llm_confidence_tag": "HIGH",
  "confidence": 0.65,
  "clinician_verified": false,
  "ingested_at": "2026-05-16T10:00:00Z"
}
```

---

## 3. Neo4j Edge Provenance Storage

### 3.1 Mapping to Edge Properties

The provenance fields map directly to the edge properties defined in `KG_V2_ONTOLOGY.md` Section 4.1:

```cypher
-- Example: PACIFIES edge with full provenance
MATCH (f:Entity:Food {canonical_id: "F000001"})
MATCH (d:Entity:Dosha {canonical_name: "pitta"})
MERGE (f)-[r:PACIFIES]->(d)
ON CREATE SET
    -- Core provenance
    r.confidence           = 0.95,
    r.evidence_level       = "classical_text",
    r.source_tier          = 2,
    r.source_ref           = "Charaka Samhita Sutrasthana 25.38",
    r.source_name          = "Charaka Samhita",
    r.chapter              = "Sutrasthana 25",
    r.sutra                = "25.38",
    r.extraction_method    = "classical_text",
    r.extraction_script    = "backend/scripts/init_kg.py",
    r.clinician_verified   = false,
    r.ingested_at          = datetime(),
    r.disputed             = false
```

### 3.2 What MUST NOT be stored on edges

- Full text of the classical sutra (too large; store citation reference only)
- Raw LLM prompt or response (store in separate audit table)
- Patient-identifiable data (never)
- Mutable state (edge properties are immutable after creation except `disputed` and `updated_at`)

---

## 4. Pipeline Lineage Tracking

### 4.1 Pipeline Run Record

Every ingestion script execution MUST append an entry to `backend/data/audit/pipeline_runs.ndjson`:

```json
{
  "run_id": "RUN-20260516-102233-init_kg",
  "script_path": "backend/scripts/init_kg.py",
  "git_commit": "a6e313a355c4",
  "git_branch": "codex/UNIG_Level",
  "started_at": "2026-05-16T10:22:33Z",
  "completed_at": "2026-05-16T10:23:15Z",
  "status": "SUCCESS",
  "source_datasets": [
    {
      "path": "backend/data/dosha_food_rules_v2.csv",
      "tier": 2,
      "row_count": 7200,
      "sha256": "d4f8a2..."
    }
  ],
  "entities_created": 47,
  "entities_updated": 723,
  "edges_created": 1250,
  "edges_updated": 340,
  "conflicts_detected": 0,
  "tier4_rows_blocked": 0,
  "canonical_ids_allocated": 47,
  "canonical_ids_matched": 723,
  "errors": []
}
```

### 4.2 Entity Creation Trace

When any entity node is created in Neo4j or Postgres, the following MUST be recorded on the node:

```cypher
SET node.created_by_script = "backend/scripts/init_kg.py"
SET node.created_at_git_commit = "a6e313a355c4"
SET node.ingested_at = datetime()
```

### 4.3 Source Document Registry

All source documents (PDFs, CSVs, scraped pages) MUST be registered in `backend/data/source_registry.json`:

```json
{
  "sources": [
    {
      "source_id": "SRC-001",
      "name": "Charaka Samhita (Sutrasthana)",
      "type": "classical_text",
      "tier": 2,
      "format": "web_scrape",
      "path": "webscrap/caraka_sutrasthana.html",
      "original_url": "https://www.wisdomlib.org/hinduism/book/charaka-samhita/",
      "archived_url": "https://web.archive.org/web/20250101/...",
      "language": "Sanskrit+English",
      "edition": "P.V. Sharma translation 1981",
      "ingested_at": "2026-01-15T00:00:00Z",
      "sha256": "e3b0c44298..."
    },
    {
      "source_id": "SRC-002",
      "name": "Dr. Joshi SHREEAROGYAM Vol. 3 — Diabetes",
      "type": "expert_clinical_pdf",
      "tier": 2,
      "format": "pdf",
      "path": "DevDataset/.../shreearogyam_diabetes.pdf",
      "author": "Dr. Joshi",
      "language": "Marathi",
      "pages": 112,
      "llm_extraction_script": "DevDataset/.../llm_extracted_output/extract_joshi.py",
      "llm_model": "claude-opus-4",
      "llm_prompt_version": "v2.1",
      "extracted_rows": 420,
      "ingested_at": "2026-03-10T00:00:00Z",
      "sha256": "ab12cd34..."
    }
  ]
}
```

---

## 5. Provenance for Existing Data (Retroactive)

For data already in the system without provenance, the following retroactive strategy applies.

### 5.1 Classification by Script Origin

Each existing script that wrote data can be matched to a provenance tier:

| Script | Inferred Source | Tier | Evidence Level | Default Confidence |
|---|---|---|---|---|
| `backend/scripts/init_kg.py` | AyurKOSH + team-curated | 2 | `curated_dataset` | 0.65 |
| `backend/kg/neo4j_writer.py` | Various (mixed) | 2–3 | `curated_dataset` | 0.60 |
| `backend/scripts/load_ayurkosh_neo4j.py` | AyurKOSH Dataset (IEEE) | 2 | `peer_reviewed` | 0.75 |
| `backend/scripts/enrich_indb_nutrition.py` | INDB (ICMR) | 1 | `peer_reviewed` | 0.90 |
| `webscrap/scrape_caraka.py` | Caraka Samhita web scrape | 2 | `classical_text` | 0.85 |
| LLM extraction scripts | Dr. Joshi PDFs (Marathi) | 2 | `llm_extracted` | 0.65 |

### 5.2 Retroactive Tag Cypher

```cypher
-- Tag all nodes created by init_kg.py that don't have extraction_script
MATCH (n)
WHERE n.ingested_at IS NULL
SET n.ingested_at = datetime("2026-03-26T00:00:00Z")  -- approximate creation date
SET n.extraction_script = "backend/scripts/init_kg.py"
SET n.provenance_retroactive = true

-- Tag edges without source_tier
MATCH ()-[r:RELATION]->()
WHERE r.source_tier IS NULL
SET r.source_tier = 2  -- conservative default
SET r.provenance_retroactive = true
```

All retroactively-tagged entities have `provenance_retroactive = true` — this flag indicates they should be re-validated during enrichment passes.

---

## 6. LLM Extraction Reproducibility

The Dr. Joshi PDF extraction produced 2,036 rows in `joshi_pathya_apathya.csv` but the extraction is currently NOT reproducible: no script preserved, no prompt version, no model version.

### 6.1 Required Artifacts for Reproducibility

For every LLM extraction run, these MUST be preserved:

```
DevDataset/llm_extractions/{source_name}_{date}/
    README.md                  # Describes what was extracted and why
    extract.py                 # Extraction script (deterministic)
    prompts/
        v{N}/
            system_prompt.txt  # System prompt
            user_prompt.txt    # User prompt template
            schema.json        # Expected output JSON schema
    inputs/
        {source_pdf_sha256}.pdf  # Input PDF (or symlink)
    outputs/
        raw_llm_output_{timestamp}.jsonl  # Full LLM responses
        validated_{timestamp}.csv         # Post-validation output
        rejected_{timestamp}.csv          # Rows that failed validation
        validation_report_{timestamp}.md  # Summary of validation
    metadata.json              # model, temperature, prompt_version, extraction_date
```

### 6.2 Extraction Metadata Schema (`metadata.json`)

```json
{
  "extraction_id": "EXT-20260310-joshi-diabetes",
  "source_document": "shreearogyam_diabetes.pdf",
  "source_sha256": "ab12cd34...",
  "model": "claude-opus-4",
  "model_version": "claude-opus-4-20250514",
  "prompt_version": "v2.1",
  "temperature": 0.0,
  "extraction_date": "2026-03-10T14:22:00Z",
  "extractor": "backend/scripts/extract_joshi_pdfs.py",
  "total_rows_extracted": 420,
  "rows_validated": 398,
  "rows_rejected": 22,
  "rejection_reasons": {
    "low_confidence": 15,
    "schema_mismatch": 5,
    "duplicate": 2
  },
  "confidence_distribution": {
    "HIGH": 245,
    "MEDIUM": 153,
    "LOW": 0
  }
}
```

### 6.3 Re-Extraction Protocol for Dr. Joshi Corpus

Since the original extraction is not reproducible, the following protocol re-establishes provenance:

1. **Archive current output**: copy `joshi_pathya_apathya.csv` to `DevDataset/llm_extractions/joshi_v1_unversioned/outputs/joshi_pathya_apathya_2026-03-original.csv`
2. **Document as best-effort**: set `provenance_retroactive = true` and `extraction_model = "unknown_llm_2026"` on all rows from this source
3. **Re-extract with versioned pipeline**: create `backend/scripts/extract_joshi_pdfs.py` using the prompt structure in `backend/evaluation/prompt.txt` (678 lines) as the basis, with all metadata captured per Section 6.2
4. **Compare outputs**: run diff between original and re-extracted; rows that diverge go to clinician review

---

## 7. Provenance API

The provenance system MUST expose a read endpoint for each entity:

```
GET /api/v1/kg/provenance/{canonical_id}
Response:
{
  "canonical_id": "F000001",
  "canonical_name": "mung bean",
  "fields": {
    "rasa": {
      "value": "madhura",
      "provenance": {
        "source_name": "Charaka Samhita",
        "chapter": "Sutrasthana 25",
        "sutra": "25.38",
        "confidence": 0.95,
        "clinician_verified": false,
        "ingested_at": "2026-05-16T10:00:00Z"
      }
    },
    "dosha_effect.pitta": {
      "value": "pacifies",
      "provenance": { ... }
    }
  },
  "neo4j_edges": [
    {
      "relationship": "PACIFIES",
      "target": "Pitta",
      "confidence": 0.92,
      "source_ref": "Charaka Samhita Sutrasthana 25.38",
      "disputed": false
    }
  ]
}
```

Access control: Public for food/herb entities; `DOCTOR` role required for patient-specific provenance queries.

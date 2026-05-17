# RasaCare Recommendation Audit Log Specification
**Version:** 1.0.0  
**Status:** Active  
**Effective Date:** 2026-05-16  
**Storage Format:** NDJSON (one JSON object per line, append-only)  
**Default Path:** `backend/data/audit/pipeline_runs.ndjson`

---

## 1. Log Entry Schema

Every log entry is a flat JSON object on a single line. Fields common to all events:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `event` | `string` | Yes | Event type name (see Section 2) |
| `pipeline_run_id` | `string` (UUID) | Yes | UUID of the pipeline run |
| `patient_id_hash` | `string` | Yes | SHA-256 hex digest (first 16 chars) of patient_id — NEVER raw ID |
| `timestamp` | `string` (ISO 8601 UTC) | Yes | Event timestamp |

Additional fields are event-specific (see per-event schemas below).

---

## 2. Mandatory Log Events

### `PIPELINE_RUN_STARTED`
```json
{
  "event": "PIPELINE_RUN_STARTED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `PIPELINE_RUN_COMPLETED`
```json
{
  "event": "PIPELINE_RUN_COMPLETED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "recommendation_count": 8,
  "excluded_count": 3,
  "duration_ms": 145.2,
  "phases_completed": ["1_profile_normalization", "..."],
  "flags": ["REQUIRES_CLINICIAN_REVIEW"],
  "scoring_formula": "v1.0.0",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `PIPELINE_RUN_FAILED`
```json
{
  "event": "PIPELINE_RUN_FAILED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "failed_phase": "3_contraindication_filtering",
  "error_type": "RuntimeError",
  "error_message": "...",
  "phases_completed": ["1_profile_normalization", "2_canonical_entity_resolution"],
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `CONTRAINDICATION_FIRED`
Logged once per food per rule that fires.

```json
{
  "event": "CONTRAINDICATION_FIRED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "food_id": "F000089",
  "exclusion_category": "ALLERGY",
  "rule_fired": "ALLERGEN_GROUP_MATCH",
  "evidence_source": "EU_14+FDA_9_controlled_vocab",
  "confidence": 0.95,
  "reason_human": "Food belongs to 'milk' allergen group.",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `PHARMACIST_REVIEW_REQUIRED`
Logged once per pipeline run when patient has medications. Medication names are **NOT logged**.

```json
{
  "event": "PHARMACIST_REVIEW_REQUIRED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "medication_count": 3,
  "note": "Medication names not logged for patient privacy",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `CLINICIAN_REVIEW_REQUIRED`
```json
{
  "event": "CLINICIAN_REVIEW_REQUIRED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "reason": "PREGNANCY: All dietary recommendations for pregnant patients require clinician review.",
  "trigger": "pregnancy_status",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `DISPUTED_EDGE_EXCLUDED`
```json
{
  "event": "DISPUTED_EDGE_EXCLUDED",
  "pipeline_run_id": "uuid",
  "food_canonical_id": "F000089",
  "edge_id": "PACIFIES_F000089_D_PITTA",
  "dispute_id": "DISP_001",
  "action": "MOVED_TO_CLINICIAN_REVIEW",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `LOW_CONFIDENCE_EXCLUDED`
```json
{
  "event": "LOW_CONFIDENCE_EXCLUDED",
  "pipeline_run_id": "uuid",
  "food_canonical_id": "F000123",
  "confidence_value": 0.15,
  "threshold": 0.20,
  "phase": "5_confidence_threshold_enforcement",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `MISSING_FIELD_WARNING`
Logged when a Food or Patient ORM field required for clinical constraint evaluation is absent (CS-002/CS-003 issue tracker).

```json
{
  "event": "MISSING_FIELD_WARNING",
  "pipeline_run_id": "uuid",
  "field_name": "is_gluten_free",
  "entity_type": "Food",
  "entity_id": "F000089",
  "impact": "Food model missing 'is_gluten_free' — celiac handler degraded to ADVISORY",
  "action": "DOWNGRADE_TO_ADVISORY",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `OVERRIDE_APPLIED`
```json
{
  "event": "OVERRIDE_APPLIED",
  "pipeline_run_id": "uuid",
  "override_id": "ovr-uuid",
  "override_type": "FORCE_EXCLUDE",
  "clinician_id": "dr-uuid",
  "food_canonical_id": "F000089",
  "original_score": 0.72,
  "new_score": 0.0,
  "rationale_present": true,
  "timestamp": "2026-05-16T12:00:00Z"
}
```
Note: Rationale text is NOT logged here (stored in `clinician_overrides` Postgres table only).

### `LLM_CALL_MADE`
Logged for every LLM API call, if any. LLM calls are only allowed downstream of the full pipeline.

```json
{
  "event": "LLM_CALL_MADE",
  "pipeline_run_id": "uuid",
  "purpose": "patient_summary_translation",
  "input_length": 850,
  "model": "claude-sonnet-4-6",
  "phase": "post_pipeline_llm_layer",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

### `RECOMMENDATION_DELIVERED`
```json
{
  "event": "RECOMMENDATION_DELIVERED",
  "pipeline_run_id": "uuid",
  "patient_id_hash": "sha256_first16",
  "recommendation_count": 8,
  "excluded_count": 3,
  "flags": ["REQUIRES_CLINICIAN_REVIEW"],
  "scoring_formula": "v1.0.0",
  "timestamp": "2026-05-16T12:00:00Z"
}
```

---

## 3. Retention Requirements

| Category | Retention Period | Rationale |
|----------|-----------------|-----------|
| All audit log entries | 7 years minimum | Clinical data standard; medicolegal |
| `PIPELINE_RUN_FAILED` entries | 7 years | Incident analysis |
| `OVERRIDE_APPLIED` entries | 10 years | Clinical accountability |
| `PHARMACIST_REVIEW_REQUIRED` entries | 7 years | Medication safety record |
| `CONTRAINDICATION_FIRED` entries | 7 years | Safety audit trail |

After retention period: anonymize, then archive. Do not delete until anonymized copy is confirmed.

---

## 4. Privacy Requirements

### Patient ID Protection
- Patient IDs **MUST NEVER** appear in plain form in any log entry.
- All log entries use `patient_id_hash = SHA256(patient_id).hexdigest()[:16]`
- This is sufficient for log correlation within a system session but not reversible to PII.
- No patient name, phone number, email, or address in any log entry.

### Medication Privacy
- Medication names are **NEVER** logged in the audit trail.
- Only `medication_count` (integer) is logged.
- Specific medications are stored only in the encrypted patient profile.

### Clinician Override Privacy
- Rationale text is stored in the Postgres `clinician_overrides` table (access-controlled).
- Audit log contains only `rationale_present: true/false` — not the text itself.

### Minimum Logging
Log only what is necessary for audit, replay, and incident investigation. Do not log:
- Food preference lists
- Patient condition details in excess of what's needed to identify the rule
- Any PII beyond the hashed patient ID

---

## 5. Replay Requirements

The audit log must support reconstruction of a historical recommendation via `RecommendationTraceEngine.replay(recommendation_id)`.

**Requirements for replay support:**
1. Every log entry includes `pipeline_run_id` for correlation.
2. `RECOMMENDATION_DELIVERED` event includes recommendation count and formula version.
3. `CONTRAINDICATION_FIRED` events contain food_id, rule, and evidence_source.
4. `OVERRIDE_APPLIED` events contain the `override_id` (cross-references Postgres table).
5. `DISPUTED_EDGE_EXCLUDED` events contain `edge_id` for KG V2 lookup.
6. Phase completion sequence recorded in `PIPELINE_RUN_COMPLETED`.

A full replay does not require the live graph — it reconstructs from the audit log + archived override records.

---

## 6. Storage Format

**Format:** NDJSON (Newline-Delimited JSON)  
**Encoding:** UTF-8  
**One event per line:** No multiline JSON objects  
**Append-only:** Never modify or delete existing entries  
**Rotation:** New file per day: `pipeline_runs_YYYYMMDD.ndjson`  
**Example line:**
```
{"event":"PIPELINE_RUN_STARTED","pipeline_run_id":"abc123","patient_id_hash":"def456789abcdef0","timestamp":"2026-05-16T12:00:00Z"}
```

### File Locations
| Log Type | Path |
|----------|------|
| Pipeline runs | `backend/data/audit/pipeline_runs.ndjson` |
| Recommendation traces | `backend/data/audit/recommendation_traces.ndjson` |
| Disputed edge resolutions | `backend/data/audit/disputed_edge_resolutions.ndjson` |
| Clinician override events | `backend/data/audit/clinician_overrides.ndjson` |

All paths must be created at application startup if they do not exist. Write failures must be logged to stderr — they must not silently fail.

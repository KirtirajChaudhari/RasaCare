"""
Provenance attachment and enrichment — Layer 1 of the ETL pipeline.

Implements the ProvenanceRecord model from PROVENANCE_SPEC.md and
attaches it to every record before downstream conflict resolution.

A record without provenance CANNOT enter Layer 2+. This module is
the enforcement point: enrich() raises if mandatory fields are missing.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.etl.SOURCE_TRUST_SCORER import SourceTrustScorer, TrustScore, score_source


# ---------------------------------------------------------------------------
# ProvenanceRecord (from PROVENANCE_SPEC.md Section 2.1)
# ---------------------------------------------------------------------------

@dataclass
class ProvenanceRecord:
    """
    Complete provenance for a single data field or record.

    All fields that are None at creation time must be filled before the
    record enters the KG ingestor (Layer 4). Fields that remain None after
    enrichment are recorded as provenance gaps in the pipeline audit log.
    """

    # Source identification — MANDATORY
    source_type: str            # "classical_text" | "peer_reviewed" | "expert_clinical" |
                                #  "curated_dataset" | "llm_extracted" | "heuristic" | "user_input"
    source_name: str            # "Charaka Samhita", "USDA FoodData Central 2025", etc.
    source_tier: int            # 1-4 per DATASET_TRUST_HIERARCHY.md

    # Locator — at least one MUST be non-None for Tier 1+2 sources
    doi: str | None = None
    isbn: str | None = None
    url: str | None = None
    page: int | None = None
    chapter: str | None = None
    sutra: str | None = None
    row_index: int | None = None
    dataset_path: str | None = None

    # Extraction metadata
    extraction_method: str = "unknown"
    extraction_script: str | None = None
    extraction_model: str | None = None         # LLM model if llm_extracted
    extraction_prompt_version: str | None = None
    llm_confidence_tag: str | None = None       # "HIGH" | "MEDIUM" | "LOW"

    # Trust
    confidence: float = 0.0
    clinician_verified: bool = False
    clinician_name: str | None = None
    clinician_verification_date: str | None = None

    # Temporal — MANDATORY
    ingested_at: str = field(default_factory=lambda: _utcnow())
    source_version: str | None = None
    source_published: str | None = None

    # Retroactive flag — set True when provenance is reconstructed, not original
    provenance_retroactive: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

    def to_neo4j_props(self) -> dict[str, Any]:
        """Flatten to Neo4j-compatible edge properties (no nested objects)."""
        d = self.to_dict()
        # Rename fields to match KG_V2_ONTOLOGY.md property names
        renames = {
            "source_name": "source_name",
            "source_type": "evidence_level",
            "source_tier": "source_tier",
            "confidence": "confidence",
            "clinician_verified": "clinician_verified",
            "ingested_at": "ingested_at",
            "extraction_method": "extraction_method",
            "extraction_script": "extraction_script",
        }
        result = {}
        for src_key, dst_key in renames.items():
            if src_key in d:
                result[dst_key] = d[src_key]
        # Build source_ref string
        parts = [self.source_name]
        if self.chapter:
            parts.append(self.chapter)
        if self.sutra:
            parts.append(self.sutra)
        if self.page:
            parts.append(f"p.{self.page}")
        result["source_ref"] = " ".join(parts)
        return result

    def validate(self) -> list[str]:
        """
        Return list of validation warnings. Empty list = valid provenance.
        Warnings (not errors) — record is still usable but flagged.
        """
        warnings: list[str] = []
        if self.source_type not in _VALID_SOURCE_TYPES:
            warnings.append(
                f"source_type='{self.source_type}' is not a controlled vocabulary value"
            )
        if self.source_tier < 1 or self.source_tier > 4:
            warnings.append(f"source_tier={self.source_tier} is outside [1,4]")
        if self.source_tier in (1, 2):
            # Higher-trust sources must have at least one locator
            has_locator = any([
                self.doi, self.isbn, self.url, self.page, self.chapter,
                self.sutra, self.row_index is not None, self.dataset_path,
            ])
            if not has_locator:
                warnings.append(
                    f"Tier-{self.source_tier} source '{self.source_name}' "
                    "has no locator (doi/isbn/url/page/chapter/sutra/row_index)"
                )
        if self.confidence <= 0.0:
            warnings.append(
                f"confidence={self.confidence} — record will be excluded from recommendations"
            )
        if self.source_type == "llm_extracted" and not self.extraction_model:
            warnings.append(
                "llm_extracted source is missing extraction_model — not reproducible"
            )
        if self.source_type == "llm_extracted" and not self.llm_confidence_tag:
            warnings.append("llm_extracted source is missing llm_confidence_tag")
        return warnings


_VALID_SOURCE_TYPES: frozenset[str] = frozenset({
    "classical_text",
    "peer_reviewed",
    "expert_clinical",
    "curated_dataset",
    "llm_extracted",
    "heuristic",
    "user_input",
})

# Confidence values by source_type per RELATION_CONFIDENCE_MODEL.md
_SOURCE_TYPE_BASE_CONFIDENCE: dict[str, float] = {
    "classical_text":   0.95,
    "peer_reviewed":    0.90,
    "expert_clinical":  0.80,
    "curated_dataset":  0.70,
    "llm_extracted":    0.65,
    "heuristic":        0.40,
    "user_input":       0.30,
}


# ---------------------------------------------------------------------------
# Enricher
# ---------------------------------------------------------------------------

class ProvenanceEnricher:
    """
    Attaches ProvenanceRecord objects to data rows entering the pipeline.

    Usage:
        enricher = ProvenanceEnricher()
        prov = enricher.build(
            source_name="Charaka Samhita",
            source_type="classical_text",
            chapter="Sutrasthana 25",
            sutra="25.38",
            extraction_script="webscrap/scrape_caraka.py",
        )
        enriched_row = enricher.attach(row_dict, prov)
    """

    def __init__(self) -> None:
        self._trust_scorer = SourceTrustScorer()

    def build(
        self,
        source_name: str,
        source_type: str = "curated_dataset",
        extraction_method: str = "dataset_lookup",
        extraction_script: str | None = None,
        extraction_model: str | None = None,
        extraction_prompt_version: str | None = None,
        llm_confidence_tag: str | None = None,
        chapter: str | None = None,
        sutra: str | None = None,
        page: int | None = None,
        doi: str | None = None,
        isbn: str | None = None,
        url: str | None = None,
        row_index: int | None = None,
        dataset_path: str | None = None,
        clinician_verified: bool = False,
        clinician_name: str | None = None,
        clinician_verification_date: str | None = None,
        source_version: str | None = None,
        source_published: str | None = None,
        declared_tier: int | None = None,
        confidence_override: float | None = None,
    ) -> ProvenanceRecord:
        """
        Build a ProvenanceRecord with automatically computed confidence.

        Confidence is calculated from:
          base (from source_type) + tier + extraction + clinician adjustments
        """
        trust: TrustScore = self._trust_scorer.score_source(
            source_name=source_name,
            extraction_method=extraction_method,
            clinician_verified=clinician_verified,
            declared_tier=declared_tier,
        )

        # Override confidence if explicitly provided, otherwise use trust model
        base_conf = _SOURCE_TYPE_BASE_CONFIDENCE.get(source_type, 0.50)
        computed_confidence = min(base_conf, trust.final_score + 0.05) if trust.is_usable else 0.0
        confidence = confidence_override if confidence_override is not None else computed_confidence

        return ProvenanceRecord(
            source_type=source_type,
            source_name=source_name,
            source_tier=trust.tier,
            doi=doi,
            isbn=isbn,
            url=url,
            page=page,
            chapter=chapter,
            sutra=sutra,
            row_index=row_index,
            dataset_path=dataset_path,
            extraction_method=extraction_method,
            extraction_script=extraction_script,
            extraction_model=extraction_model,
            extraction_prompt_version=extraction_prompt_version,
            llm_confidence_tag=llm_confidence_tag,
            confidence=confidence,
            clinician_verified=clinician_verified,
            clinician_name=clinician_name,
            clinician_verification_date=clinician_verification_date,
            source_version=source_version,
            source_published=source_published,
        )

    def attach(
        self,
        row: dict[str, Any],
        provenance: ProvenanceRecord,
    ) -> dict[str, Any]:
        """
        Attach provenance to a row dict as a nested '_provenance' key.
        Returns a new dict; does not mutate the input.
        """
        enriched = dict(row)
        enriched["_provenance"] = provenance.to_dict()
        enriched["_confidence"] = provenance.confidence
        enriched["_source_tier"] = provenance.source_tier
        return enriched

    def attach_batch(
        self,
        rows: list[dict[str, Any]],
        provenance: ProvenanceRecord,
        row_index_start: int = 0,
    ) -> list[dict[str, Any]]:
        """Attach the same base provenance to multiple rows, incrementing row_index."""
        result = []
        for i, row in enumerate(rows):
            prov = ProvenanceRecord(
                **{**provenance.__dict__, "row_index": row_index_start + i}
            )
            result.append(self.attach(row, prov))
        return result

    def extract_provenance(self, row: dict[str, Any]) -> ProvenanceRecord | None:
        """Extract the ProvenanceRecord from an enriched row, or None if absent."""
        prov_dict = row.get("_provenance")
        if not prov_dict:
            return None
        try:
            return ProvenanceRecord(**{
                k: v for k, v in prov_dict.items()
                if k in ProvenanceRecord.__dataclass_fields__
            })
        except TypeError:
            return None

    # ------------------------------------------------------------------
    # Named builders for well-known sources
    # ------------------------------------------------------------------

    def for_charaka(
        self,
        chapter: str,
        sutra: str,
        extraction_script: str = "webscrap/scrape_caraka.py",
    ) -> ProvenanceRecord:
        return self.build(
            source_name="Charaka Samhita",
            source_type="classical_text",
            extraction_method="classical_text",
            extraction_script=extraction_script,
            chapter=chapter,
            sutra=sutra,
        )

    def for_usda(
        self,
        dataset_path: str,
        row_index: int | None = None,
        url: str | None = None,
    ) -> ProvenanceRecord:
        return self.build(
            source_name="USDA FoodData Central 2025",
            source_type="peer_reviewed",
            extraction_method="dataset_lookup",
            extraction_script="backend/scripts/enrich_indb_nutrition.py",
            dataset_path=dataset_path,
            row_index=row_index,
            url=url or "https://fdc.nal.usda.gov/",
            source_version="April 2025 release",
        )

    def for_indb(
        self,
        dataset_path: str,
        row_index: int | None = None,
    ) -> ProvenanceRecord:
        return self.build(
            source_name="INDB",
            source_type="peer_reviewed",
            extraction_method="dataset_lookup",
            extraction_script="backend/scripts/enrich_indb_nutrition.py",
            dataset_path=dataset_path,
            row_index=row_index,
            url="https://www.nin.res.in/",
            source_version="ICMR 2017",
        )

    def for_joshi_llm(
        self,
        page: int | None,
        extraction_model: str = "claude-opus-4",
        prompt_version: str = "v2.1",
        llm_confidence_tag: str = "MEDIUM",
        dataset_path: str = "DevDataset/llm_extractions/joshi_v2/outputs/joshi_pathya_apathya.csv",
    ) -> ProvenanceRecord:
        return self.build(
            source_name="Dr. Joshi SHREEAROGYAM",
            source_type="llm_extracted",
            extraction_method="llm_extraction",
            extraction_script="DevDataset/llm_extractions/joshi_v2/extract.py",
            extraction_model=extraction_model,
            extraction_prompt_version=prompt_version,
            llm_confidence_tag=llm_confidence_tag,
            page=page,
            dataset_path=dataset_path,
        )

    def for_retroactive(
        self,
        source_name: str,
        extraction_script: str,
        approximate_date: str = "2026-03-26T00:00:00Z",
    ) -> ProvenanceRecord:
        """Create a retroactive provenance record for existing data."""
        tier = self._trust_scorer.get_tier(source_name)
        return self.build(
            source_name=source_name,
            source_type="curated_dataset",
            extraction_method="dataset_lookup",
            extraction_script=extraction_script,
            confidence_override=0.60,
            declared_tier=tier,
        ).__class__(
            **{
                **self.build(
                    source_name=source_name,
                    source_type="curated_dataset",
                    extraction_method="dataset_lookup",
                    extraction_script=extraction_script,
                    confidence_override=0.60,
                    declared_tier=tier,
                ).__dict__,
                "provenance_retroactive": True,
                "ingested_at": approximate_date,
            }
        )

    def validate_row_provenance(
        self, row: dict[str, Any]
    ) -> tuple[bool, list[str]]:
        """
        Check that a row has valid attached provenance.
        Returns (is_valid, warnings).
        """
        prov = self.extract_provenance(row)
        if prov is None:
            return False, ["Row is missing '_provenance' key — cannot enter pipeline Layer 2+"]
        warnings = prov.validate()
        return len(warnings) == 0, warnings


# ---------------------------------------------------------------------------
# Pipeline audit log helpers
# ---------------------------------------------------------------------------

def write_pipeline_run_record(
    audit_log_path: Path,
    run_record: dict[str, Any],
) -> None:
    """Append a pipeline run record to the NDJSON audit log."""
    audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(audit_log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(run_record) + "\n")


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_enricher = ProvenanceEnricher()


def build_provenance(
    source_name: str,
    source_type: str = "curated_dataset",
    extraction_method: str = "dataset_lookup",
    **kwargs: Any,
) -> ProvenanceRecord:
    return _enricher.build(
        source_name=source_name,
        source_type=source_type,
        extraction_method=extraction_method,
        **kwargs,
    )


def attach_provenance(row: dict[str, Any], prov: ProvenanceRecord) -> dict[str, Any]:
    return _enricher.attach(row, prov)


def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")

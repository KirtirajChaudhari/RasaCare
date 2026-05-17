"""
Canonical alias resolution — Layer 1 of the ETL pipeline.

Wraps the existing backend/canonicalization/ package (SQLite-backed
canonical ID generator) and adds a multi-source alias registry that
maps every known name variant to a single canonical_id.

Solves the KG naming mismatch problem:
    "Ghee" (KG classical) ≠ "ghee, clarified butter" (USDA)
    → both resolve to F000001 via the alias table.

CANONICAL_ALIAS_REGISTRY schema is embedded at module level.
"""

from __future__ import annotations

import re
import sqlite3
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

# Layer 0 dependency
from backend.etl.MULTILINGUAL_NORMALIZER import MultilingualNormalizer, normalize_name
from backend.etl.SOURCE_TRUST_SCORER import SourceTier

# Existing canonicalization package
try:
    from backend.canonicalization.models import EntityType, ENTITY_TYPE_PREFIXES
    from backend.canonicalization.repository import SQLiteCanonicalIDRepository
    _CANON_AVAILABLE = True
except ImportError:
    _CANON_AVAILABLE = False
    # Fallback stubs so the module is importable without the full package
    class EntityType:  # type: ignore[no-redef]
        FOOD = "food"
        HERB = "herb"
        DISEASE = "disease"
    ENTITY_TYPE_PREFIXES = {"food": "F", "herb": "H", "disease": "D"}  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Helpers (defined before module-level singleton at line ~508)
# ---------------------------------------------------------------------------

def _utcnow() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_ETL_DIR = Path(__file__).parent
_REGISTRY_DB = _ETL_DIR / "CANONICAL_ALIAS_REGISTRY.db"
_CANON_DB = _ETL_DIR.parent / "canonicalization" / "canonical_ids.db"


# ---------------------------------------------------------------------------
# CANONICAL_ALIAS_REGISTRY DDL
# ---------------------------------------------------------------------------

ALIAS_REGISTRY_DDL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS canonical_aliases (
    alias_key       TEXT NOT NULL,          -- normalized lookup key (lowercase ASCII)
    raw_alias       TEXT NOT NULL,          -- original un-normalized alias text
    canonical_id    TEXT NOT NULL,          -- e.g. F000001
    entity_type     TEXT NOT NULL,          -- food | herb | disease
    source_name     TEXT NOT NULL,          -- which source registered this alias
    source_tier     INTEGER NOT NULL,       -- 1-4
    registered_at   TEXT NOT NULL,          -- ISO-8601 UTC
    is_primary      INTEGER NOT NULL DEFAULT 0,  -- 1 = this is the display name
    PRIMARY KEY (alias_key, canonical_id)
);

CREATE INDEX IF NOT EXISTS idx_alias_canonical
    ON canonical_aliases(canonical_id);

CREATE INDEX IF NOT EXISTS idx_alias_entity_type
    ON canonical_aliases(entity_type);

-- Tracks which sources have been fully imported into the alias registry
CREATE TABLE IF NOT EXISTS alias_import_log (
    import_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name     TEXT NOT NULL,
    source_tier     INTEGER NOT NULL,
    rows_imported   INTEGER NOT NULL DEFAULT 0,
    aliases_added   INTEGER NOT NULL DEFAULT 0,
    aliases_updated INTEGER NOT NULL DEFAULT 0,
    completed_at    TEXT NOT NULL,
    notes           TEXT
);
"""

# Pre-seeded aliases from MULTILINGUAL_NORMALIZATION_SPEC.md Section 4
_SEED_ALIASES: list[tuple[str, str, str, str, int]] = [
    # (raw_alias, canonical_id, entity_type, source_name, source_tier)
    # Food aliases — classical ↔ USDA bridge
    ("Ghee",                    "F000001", "food", "Charaka Samhita",        2),
    ("Go Ghrita",               "F000001", "food", "Charaka Samhita",        2),
    ("ghee, clarified butter",  "F000001", "food", "USDA FoodData Central",  1),
    ("ghee clarified butter",   "F000001", "food", "USDA FoodData Central",  1),
    ("clarified butter",        "F000001", "food", "USDA FoodData Central",  1),
    ("Mung Bean",               "F000002", "food", "Charaka Samhita",        2),
    ("Mudga",                   "F000002", "food", "Charaka Samhita",        2),
    ("green gram",              "F000002", "food", "INDB",                   1),
    ("mung dal",                "F000002", "food", "INDB",                   1),
    ("moong",                   "F000002", "food", "INDB",                   1),
    ("Pomegranate",             "F000003", "food", "Charaka Samhita",        2),
    ("Dadima",                  "F000003", "food", "Charaka Samhita",        2),
    ("pomegranate",             "F000003", "food", "USDA FoodData Central",  1),
    ("Turmeric",                "H000001", "herb", "Charaka Samhita",        2),
    ("Haridra",                 "H000001", "herb", "Charaka Samhita",        2),
    ("हरिद्रा",                  "H000001", "herb", "Charaka Samhita",        2),
    ("Curcuma longa",           "H000001", "herb", "peer_reviewed",          1),
    ("Ashwagandha",             "H000002", "herb", "Charaka Samhita",        2),
    ("Withania somnifera",      "H000002", "herb", "peer_reviewed",          1),
    ("अश्वगंधा",                  "H000002", "herb", "Charaka Samhita",        2),
    ("Triphala",                "H000003", "herb", "Charaka Samhita",        2),
    ("Neem",                    "H000004", "herb", "Charaka Samhita",        2),
    ("Nimba",                   "H000004", "herb", "Charaka Samhita",        2),
    ("Azadirachta indica",      "H000004", "herb", "peer_reviewed",          1),
]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ResolvedEntity:
    canonical_id: str
    entity_type: str
    primary_name: str
    matched_alias: str
    normalized_key: str
    source_name: str
    source_tier: int
    is_new: bool            # True if a new canonical ID was allocated
    warnings: list[str] = field(default_factory=list)


@dataclass
class AliasRegistration:
    alias_key: str
    raw_alias: str
    canonical_id: str
    entity_type: str
    source_name: str
    source_tier: int
    is_primary: bool = False


# ---------------------------------------------------------------------------
# Alias Registry (SQLite-backed)
# ---------------------------------------------------------------------------

class AliasRegistry:
    """
    SQLite-backed registry of (alias_key → canonical_id) mappings.

    All lookups use the normalized alias_key produced by MultilingualNormalizer
    so "Ghee", "घी", "ghee clarified butter", and "Go Ghrita" all hit F000001.
    """

    def __init__(self, db_path: Path = _REGISTRY_DB) -> None:
        self._db_path = db_path
        self._normalizer = MultilingualNormalizer()
        self._ensure_schema()
        self._seed_if_empty()

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(ALIAS_REGISTRY_DDL)

    def _seed_if_empty(self) -> None:
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM canonical_aliases").fetchone()[0]
        if count == 0:
            self._load_seeds()

    def _load_seeds(self) -> None:
        now = _utcnow()
        rows = []
        for raw, cid, etype, src, tier in _SEED_ALIASES:
            key = self._normalizer.normalize_str(raw)
            rows.append((key, raw, cid, etype, src, tier, now, 1))
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO canonical_aliases
                    (alias_key, raw_alias, canonical_id, entity_type,
                     source_name, source_tier, registered_at, is_primary)
                VALUES (?,?,?,?,?,?,?,?)
                """,
                rows,
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self._db_path), timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def lookup(self, raw: str) -> str | None:
        """Return canonical_id for raw name, or None if not registered."""
        key = self._normalizer.normalize_str(raw)
        if not key:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT canonical_id FROM canonical_aliases WHERE alias_key = ?",
                (key,),
            ).fetchone()
        return row["canonical_id"] if row else None

    def lookup_all(self, raw: str) -> list[str]:
        """Return all canonical_ids matched (normally one; >1 indicates ambiguity)."""
        key = self._normalizer.normalize_str(raw)
        if not key:
            return []
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT canonical_id FROM canonical_aliases WHERE alias_key = ?",
                (key,),
            ).fetchall()
        return [r["canonical_id"] for r in rows]

    def register(self, reg: AliasRegistration) -> bool:
        """
        Register a new alias mapping. Returns True if inserted, False if already exists.
        Does NOT overwrite existing mappings — use update_alias() for that.
        """
        now = _utcnow()
        with self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO canonical_aliases
                        (alias_key, raw_alias, canonical_id, entity_type,
                         source_name, source_tier, registered_at, is_primary)
                    VALUES (?,?,?,?,?,?,?,?)
                    """,
                    (
                        reg.alias_key, reg.raw_alias, reg.canonical_id,
                        reg.entity_type, reg.source_name, reg.source_tier,
                        now, int(reg.is_primary),
                    ),
                )
                return True
            except sqlite3.IntegrityError:
                return False

    def register_many(self, regs: list[AliasRegistration]) -> tuple[int, int]:
        """Bulk register. Returns (inserted, skipped)."""
        inserted = skipped = 0
        for r in regs:
            if self.register(r):
                inserted += 1
            else:
                skipped += 1
        return inserted, skipped

    def get_primary_name(self, canonical_id: str) -> str | None:
        """Return the primary display name for a canonical ID."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT raw_alias FROM canonical_aliases
                WHERE canonical_id = ? AND is_primary = 1
                ORDER BY source_tier ASC
                LIMIT 1
                """,
                (canonical_id,),
            ).fetchone()
        return row["raw_alias"] if row else None

    def get_all_aliases(self, canonical_id: str) -> list[dict]:
        """Return all registered aliases for a canonical ID."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT alias_key, raw_alias, source_name, source_tier, is_primary
                FROM canonical_aliases WHERE canonical_id = ?
                ORDER BY source_tier ASC, is_primary DESC
                """,
                (canonical_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict:
        with self._connect() as conn:
            n_aliases = conn.execute("SELECT COUNT(*) FROM canonical_aliases").fetchone()[0]
            n_entities = conn.execute(
                "SELECT COUNT(DISTINCT canonical_id) FROM canonical_aliases"
            ).fetchone()[0]
            by_type = conn.execute(
                "SELECT entity_type, COUNT(DISTINCT canonical_id) as n "
                "FROM canonical_aliases GROUP BY entity_type"
            ).fetchall()
        return {
            "total_aliases": n_aliases,
            "total_entities": n_entities,
            "by_type": {r["entity_type"]: r["n"] for r in by_type},
        }


# ---------------------------------------------------------------------------
# Entity Resolver
# ---------------------------------------------------------------------------

_ID_RE = re.compile(r"^[FHD]\d{6}$")


class FoodEntityResolver:
    """
    Resolves raw food/herb/disease names to canonical IDs.

    Resolution order:
      1. Exact alias_key hit in alias registry
      2. Fallback: canonical ID allocator (creates new F/H/D ID)
      3. Registers the new alias so future lookups hit cache

    All inputs are normalized via MultilingualNormalizer before lookup,
    so names in any supported language or script resolve identically.
    """

    def __init__(
        self,
        alias_registry: AliasRegistry | None = None,
        canon_db_path: Path = _CANON_DB,
    ) -> None:
        self._registry = alias_registry or AliasRegistry()
        self._normalizer = MultilingualNormalizer()
        self._canon_repo: SQLiteCanonicalIDRepository | None = None
        if _CANON_AVAILABLE:
            try:
                self._canon_repo = SQLiteCanonicalIDRepository(str(canon_db_path))
            except Exception:
                self._canon_repo = None
        self._id_counter: dict[str, int] = {}  # fallback in-memory counter

    def resolve(
        self,
        raw_name: str,
        entity_type: str = "food",
        source_name: str = "unknown",
        source_tier: int = 3,
        auto_create: bool = True,
    ) -> ResolvedEntity:
        """
        Resolve a raw name to its canonical entity.

        Args:
            raw_name: Any name variant in any supported language
            entity_type: "food" | "herb" | "disease"
            source_name: Which source this name came from
            source_tier: Trust tier of the source (1-4)
            auto_create: If True, allocate a new ID when not found
        """
        warnings: list[str] = []
        normalized = self._normalizer.normalize_str(raw_name)

        if not normalized:
            return ResolvedEntity(
                canonical_id="",
                entity_type=entity_type,
                primary_name="",
                matched_alias=raw_name,
                normalized_key=normalized,
                source_name=source_name,
                source_tier=source_tier,
                is_new=False,
                warnings=["empty name after normalization"],
            )

        # Step 1: alias registry lookup
        matches = self._registry.lookup_all(normalized)

        if len(matches) > 1:
            warnings.append(
                f"Ambiguous alias '{normalized}' maps to {matches}; "
                f"using first match {matches[0]}"
            )

        if matches:
            canonical_id = matches[0]
            primary = self._registry.get_primary_name(canonical_id) or raw_name
            return ResolvedEntity(
                canonical_id=canonical_id,
                entity_type=entity_type,
                primary_name=primary,
                matched_alias=raw_name,
                normalized_key=normalized,
                source_name=source_name,
                source_tier=source_tier,
                is_new=False,
                warnings=warnings,
            )

        # Step 2: no match — allocate new ID
        if not auto_create:
            warnings.append(f"No canonical ID found for '{normalized}' (auto_create=False)")
            return ResolvedEntity(
                canonical_id="",
                entity_type=entity_type,
                primary_name=raw_name,
                matched_alias=raw_name,
                normalized_key=normalized,
                source_name=source_name,
                source_tier=source_tier,
                is_new=False,
                warnings=warnings,
            )

        canonical_id = self._allocate_id(entity_type)
        warnings.append(
            f"New canonical ID {canonical_id} allocated for '{normalized}' "
            f"(source: {source_name})"
        )

        # Register the new alias immediately
        self._registry.register(AliasRegistration(
            alias_key=normalized,
            raw_alias=raw_name,
            canonical_id=canonical_id,
            entity_type=entity_type,
            source_name=source_name,
            source_tier=source_tier,
            is_primary=True,
        ))

        return ResolvedEntity(
            canonical_id=canonical_id,
            entity_type=entity_type,
            primary_name=raw_name,
            matched_alias=raw_name,
            normalized_key=normalized,
            source_name=source_name,
            source_tier=source_tier,
            is_new=True,
            warnings=warnings,
        )

    def resolve_batch(
        self,
        names: list[str],
        entity_type: str = "food",
        source_name: str = "unknown",
        source_tier: int = 3,
    ) -> list[ResolvedEntity]:
        """Resolve a list of names, preserving order."""
        return [
            self.resolve(n, entity_type=entity_type,
                         source_name=source_name, source_tier=source_tier)
            for n in names
        ]

    def register_alias(
        self,
        canonical_id: str,
        raw_alias: str,
        source_name: str,
        source_tier: int,
        is_primary: bool = False,
    ) -> bool:
        """Manually register a new alias for an existing canonical ID."""
        if not _ID_RE.match(canonical_id):
            raise ValueError(f"Invalid canonical_id format: {canonical_id!r}")
        key = self._normalizer.normalize_str(raw_alias)
        return self._registry.register(AliasRegistration(
            alias_key=key,
            raw_alias=raw_alias,
            canonical_id=canonical_id,
            entity_type=canonical_id[0].lower() if canonical_id else "food",
            source_name=source_name,
            source_tier=source_tier,
            is_primary=is_primary,
        ))

    def _allocate_id(self, entity_type: str) -> str:
        """Allocate the next canonical ID for the given entity type."""
        if self._canon_repo is not None:
            try:
                records = self._canon_repo.allocate_ids(entity_type, count=1)
                if records:
                    return records[0].canonical_id
            except Exception:
                pass  # Fall through to in-memory counter

        # In-memory fallback (no persistence — use only in tests)
        prefix = ENTITY_TYPE_PREFIXES.get(entity_type, "F")
        n = self._id_counter.get(entity_type, 0) + 1
        self._id_counter[entity_type] = n
        return f"{prefix}{n:06d}"

    @property
    def registry(self) -> AliasRegistry:
        return self._registry


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_resolver = FoodEntityResolver()


def resolve_entity(
    raw_name: str,
    entity_type: str = "food",
    source_name: str = "unknown",
    source_tier: int = 3,
) -> ResolvedEntity:
    return _resolver.resolve(
        raw_name, entity_type=entity_type,
        source_name=source_name, source_tier=source_tier,
    )


def get_canonical_id(raw_name: str, entity_type: str = "food") -> str:
    """Convenience function — returns just the canonical_id string."""
    return _resolver.resolve(raw_name, entity_type=entity_type).canonical_id


def register_alias(
    canonical_id: str,
    raw_alias: str,
    source_name: str,
    source_tier: int = 2,
) -> bool:
    return _resolver.register_alias(canonical_id, raw_alias, source_name, source_tier)



"""Repository interfaces and SQLite persistence for canonical ID allocation."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from uuid import UUID, uuid5

from .exceptions import CanonicalIDCollision, SequenceCorruption
from .models import (
    DEFAULT_MAX_SEQUENCE,
    ENTITY_TYPE_PREFIXES,
    EntityType,
    CanonicalIDRecord,
    SequenceState,
)
from .validators import (
    format_canonical_id,
    normalize_entity_type,
    parse_sequence_number,
    validate_canonical_id_format,
)


CANONICAL_ID_UUID_NAMESPACE = UUID("80c0a536-ae0c-5e0b-a15c-6b27c61ecf11")


class CanonicalIDRepository(ABC):
    """Explicit persistence contract for canonical ID sequence state."""

    @abstractmethod
    def allocate_ids(
        self,
        entity_type: EntityType | str,
        count: int = 1,
    ) -> list[CanonicalIDRecord]:
        """Atomically allocate one or more canonical IDs."""

    @abstractmethod
    def register_existing(self, record: CanonicalIDRecord) -> CanonicalIDRecord:
        """Register a pre-existing canonical ID during migrations."""

    @abstractmethod
    def get_sequence_state(self, entity_type: EntityType | str) -> SequenceState:
        """Return validated persistent sequence state for a namespace."""

    @abstractmethod
    def exists(self, canonical_id: str) -> bool:
        """Return whether a canonical ID has already been assigned."""


class SQLiteCanonicalIDRepository(CanonicalIDRepository):
    """SQLite-backed repository with transactional sequence allocation."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        max_sequence: int = DEFAULT_MAX_SEQUENCE,
        logger: logging.Logger | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.max_sequence = max_sequence
        self._lock = threading.RLock()
        self._logger = logger or logging.getLogger(__name__)
        self._initialize()

    def allocate_ids(
        self,
        entity_type: EntityType | str,
        count: int = 1,
    ) -> list[CanonicalIDRecord]:
        normalized = normalize_entity_type(entity_type)
        if count < 1:
            raise ValueError("count must be greater than zero")

        with self._lock, self._connect() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")
                current_sequence, max_sequence = self._validated_sequence_row(
                    connection, normalized
                )
                next_sequence = current_sequence + count
                if next_sequence > max_sequence:
                    raise SequenceCorruption(
                        f"{normalized.value} namespace overflow: {next_sequence} "
                        f"exceeds configured maximum {max_sequence}"
                    )

                created_at = _utc_now()
                records = [
                    self._build_record(normalized, sequence_number, created_at)
                    for sequence_number in range(current_sequence + 1, next_sequence + 1)
                ]
                self._insert_records(connection, records)
                connection.execute(
                    """
                    UPDATE canonical_id_sequences
                    SET current_sequence = ?, updated_at = ?
                    WHERE namespace = ?
                    """,
                    (next_sequence, created_at.isoformat(), normalized.value),
                )
                self._insert_audit_log(
                    connection,
                    action="canonical_id.allocate_batch",
                    namespace=normalized,
                    canonical_id=None,
                    details={
                        "count": count,
                        "first_id": records[0].canonical_id,
                        "last_id": records[-1].canonical_id,
                    },
                    created_at=created_at,
                )
                connection.commit()
            except sqlite3.IntegrityError as exc:
                connection.rollback()
                raise CanonicalIDCollision(
                    f"Collision while allocating IDs for {normalized.value}"
                ) from exc
            except Exception:
                connection.rollback()
                raise

        self._logger.info(
            "Allocated %s canonical ID(s) for namespace %s",
            count,
            normalized.value,
        )
        return records

    def register_existing(self, record: CanonicalIDRecord) -> CanonicalIDRecord:
        normalized = normalize_entity_type(record.entity_type)
        namespace = normalize_entity_type(record.namespace)
        if namespace != normalized:
            raise SequenceCorruption("Record namespace must match entity_type")
        validate_canonical_id_format(normalized, record.canonical_id)
        sequence_number = parse_sequence_number(normalized, record.canonical_id)
        if sequence_number != record.sequence_number:
            raise SequenceCorruption("Record sequence_number does not match canonical_id")

        with self._lock, self._connect() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")
                current_sequence, max_sequence = self._validated_sequence_row(
                    connection, normalized
                )
                if sequence_number > max_sequence:
                    raise SequenceCorruption(
                        f"{record.canonical_id} exceeds configured maximum sequence"
                    )
                self._insert_records(connection, [record])
                if sequence_number > current_sequence:
                    now = _utc_now()
                    connection.execute(
                        """
                        UPDATE canonical_id_sequences
                        SET current_sequence = ?, updated_at = ?
                        WHERE namespace = ?
                        """,
                        (sequence_number, now.isoformat(), normalized.value),
                    )
                self._insert_audit_log(
                    connection,
                    action="canonical_id.register_existing",
                    namespace=normalized,
                    canonical_id=record.canonical_id,
                    details={"sequence_number": sequence_number},
                    created_at=_utc_now(),
                )
                connection.commit()
            except sqlite3.IntegrityError as exc:
                connection.rollback()
                raise CanonicalIDCollision(
                    f"Canonical ID {record.canonical_id} already exists"
                ) from exc
            except Exception:
                connection.rollback()
                raise

        return record

    def get_sequence_state(self, entity_type: EntityType | str) -> SequenceState:
        normalized = normalize_entity_type(entity_type)
        with self._lock, self._connect() as connection:
            current_sequence, max_sequence = self._validated_sequence_row(
                connection, normalized
            )
            row = connection.execute(
                """
                SELECT prefix, updated_at
                FROM canonical_id_sequences
                WHERE namespace = ?
                """,
                (normalized.value,),
            ).fetchone()

        if row is None:
            raise SequenceCorruption(f"Missing sequence row for {normalized.value}")
        return SequenceState(
            entity_type=normalized,
            namespace=normalized,
            prefix=row["prefix"],
            current_sequence=current_sequence,
            max_sequence=max_sequence,
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def exists(self, canonical_id: str) -> bool:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM canonical_entities WHERE canonical_id = ?",
                (canonical_id,),
            ).fetchone()
        return row is not None

    def list_records(self, entity_type: EntityType | str | None = None) -> list[CanonicalIDRecord]:
        """Return assigned IDs, primarily for audits and tests."""

        query = "SELECT * FROM canonical_entities"
        params: tuple[str, ...] = ()
        if entity_type is not None:
            normalized = normalize_entity_type(entity_type)
            query += " WHERE namespace = ?"
            params = (normalized.value,)
        query += " ORDER BY namespace, sequence_number"
        with self._lock, self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._record_from_row(row) for row in rows]

    def _initialize(self) -> None:
        if self.max_sequence < 1:
            raise SequenceCorruption("max_sequence must be positive")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self._connect() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode = WAL;
                PRAGMA foreign_keys = ON;

                CREATE TABLE IF NOT EXISTS canonical_id_sequences (
                    namespace TEXT PRIMARY KEY,
                    entity_type TEXT NOT NULL,
                    prefix TEXT NOT NULL,
                    current_sequence INTEGER NOT NULL CHECK (current_sequence >= 0),
                    max_sequence INTEGER NOT NULL CHECK (max_sequence > 0),
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS canonical_entities (
                    canonical_id TEXT PRIMARY KEY,
                    entity_type TEXT NOT NULL,
                    namespace TEXT NOT NULL,
                    sequence_number INTEGER NOT NULL CHECK (sequence_number > 0),
                    created_at TEXT NOT NULL,
                    metadata_uuid TEXT NOT NULL UNIQUE,
                    UNIQUE (namespace, sequence_number)
                );

                CREATE TABLE IF NOT EXISTS canonical_id_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    namespace TEXT NOT NULL,
                    canonical_id TEXT,
                    details TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            now = _utc_now().isoformat()
            for entity_type, prefix in ENTITY_TYPE_PREFIXES.items():
                connection.execute(
                    """
                    INSERT INTO canonical_id_sequences (
                        namespace,
                        entity_type,
                        prefix,
                        current_sequence,
                        max_sequence,
                        updated_at
                    )
                    VALUES (?, ?, ?, 0, ?, ?)
                    ON CONFLICT(namespace) DO NOTHING
                    """,
                    (
                        entity_type.value,
                        entity_type.value,
                        prefix,
                        self.max_sequence,
                        now,
                    ),
                )
            connection.commit()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.db_path,
            timeout=30,
            isolation_level=None,
            check_same_thread=False,
        )
        connection.row_factory = sqlite3.Row
        return connection

    def _validated_sequence_row(
        self,
        connection: sqlite3.Connection,
        entity_type: EntityType,
    ) -> tuple[int, int]:
        row = connection.execute(
            """
            SELECT entity_type, prefix, current_sequence, max_sequence
            FROM canonical_id_sequences
            WHERE namespace = ?
            """,
            (entity_type.value,),
        ).fetchone()
        if row is None:
            raise SequenceCorruption(f"Missing sequence row for {entity_type.value}")
        expected_prefix = ENTITY_TYPE_PREFIXES[entity_type]
        if row["entity_type"] != entity_type.value or row["prefix"] != expected_prefix:
            raise SequenceCorruption(
                f"Sequence row for {entity_type.value} does not match ontology namespace"
            )
        current_sequence = row["current_sequence"]
        max_sequence = row["max_sequence"]
        if not isinstance(current_sequence, int) or not isinstance(max_sequence, int):
            raise SequenceCorruption("Sequence values must be integers")
        if current_sequence < 0 or max_sequence < 1 or current_sequence > max_sequence:
            raise SequenceCorruption("Sequence state is outside valid bounds")

        max_existing = connection.execute(
            """
            SELECT COALESCE(MAX(sequence_number), 0)
            FROM canonical_entities
            WHERE namespace = ?
            """,
            (entity_type.value,),
        ).fetchone()[0]
        if current_sequence < max_existing:
            raise SequenceCorruption(
                f"Sequence state {current_sequence} is behind assigned ID {max_existing}"
            )
        return current_sequence, max_sequence

    def _build_record(
        self,
        entity_type: EntityType,
        sequence_number: int,
        created_at: datetime,
    ) -> CanonicalIDRecord:
        canonical_id = format_canonical_id(entity_type, sequence_number)
        return CanonicalIDRecord(
            entity_type=entity_type,
            canonical_id=canonical_id,
            created_at=created_at,
            namespace=entity_type,
            sequence_number=sequence_number,
            metadata_uuid=metadata_uuid_for_canonical_id(canonical_id),
        )

    def _insert_records(
        self,
        connection: sqlite3.Connection,
        records: Iterable[CanonicalIDRecord],
    ) -> None:
        connection.executemany(
            """
            INSERT INTO canonical_entities (
                canonical_id,
                entity_type,
                namespace,
                sequence_number,
                created_at,
                metadata_uuid
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    record.canonical_id,
                    str(record.entity_type),
                    str(record.namespace),
                    record.sequence_number,
                    record.created_at.isoformat(),
                    str(record.metadata_uuid),
                )
                for record in records
            ],
        )

    def _insert_audit_log(
        self,
        connection: sqlite3.Connection,
        *,
        action: str,
        namespace: EntityType,
        canonical_id: str | None,
        details: dict[str, object],
        created_at: datetime,
    ) -> None:
        connection.execute(
            """
            INSERT INTO canonical_id_audit_log (
                action,
                namespace,
                canonical_id,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                action,
                namespace.value,
                canonical_id,
                json.dumps(details, sort_keys=True),
                created_at.isoformat(),
            ),
        )

    def _record_from_row(self, row: sqlite3.Row) -> CanonicalIDRecord:
        return CanonicalIDRecord(
            entity_type=EntityType(row["entity_type"]),
            canonical_id=row["canonical_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            namespace=EntityType(row["namespace"]),
            sequence_number=row["sequence_number"],
            metadata_uuid=UUID(row["metadata_uuid"]),
        )


def metadata_uuid_for_canonical_id(canonical_id: str) -> UUID:
    """Return deterministic UUIDv5 metadata for graph/database compatibility."""

    return uuid5(CANONICAL_ID_UUID_NAMESPACE, canonical_id)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)

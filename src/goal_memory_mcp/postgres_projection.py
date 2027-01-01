"""Generation-bound PostgreSQL persistence for Goal Memory vector projections.

The adapter reuses the already provisioned writer transaction. It neither owns a
connection pool nor creates append-time state: GM-0303/GM-0524 must insert the
PENDING state in the same transaction that commits the canonical memory entry.
"""
from __future__ import annotations

import asyncio
import math
import re
from contextlib import AbstractContextManager
from typing import Mapping, Protocol, Sequence

from .memory_projection import ProjectedMemoryVector, ProjectionError

_HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")

_MEMORY_REVISION_SQL = """
SELECT content_sha256
FROM goal_memory.memory_entries
WHERE memory_id = %s
"""

_STATE_LOCK_SQL = """
SELECT status, dimensions, chunk_count
FROM goal_memory.memory_projection_states
WHERE memory_id = %s
  AND source_revision = %s
  AND model_space_id = %s
  AND model_revision = %s
FOR UPDATE
"""

_CHUNK_KEYS_SQL = """
SELECT projection_key
FROM goal_memory.memory_projection_chunks
WHERE memory_id = %s
  AND source_revision = %s
  AND model_space_id = %s
  AND model_revision = %s
ORDER BY ordinal
"""

_UPSERT_CHUNK_SQL = """
INSERT INTO goal_memory.memory_projection_chunks (
    projection_key, memory_id, source_revision, model_space_id,
    model_revision, dimensions, ordinal, chunk_text, embedding
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
ON CONFLICT (projection_key) DO UPDATE
SET projection_key = EXCLUDED.projection_key
WHERE goal_memory.memory_projection_chunks.memory_id = EXCLUDED.memory_id
  AND goal_memory.memory_projection_chunks.source_revision = EXCLUDED.source_revision
  AND goal_memory.memory_projection_chunks.model_space_id = EXCLUDED.model_space_id
  AND goal_memory.memory_projection_chunks.model_revision = EXCLUDED.model_revision
  AND goal_memory.memory_projection_chunks.dimensions = EXCLUDED.dimensions
  AND goal_memory.memory_projection_chunks.ordinal = EXCLUDED.ordinal
  AND goal_memory.memory_projection_chunks.chunk_text = EXCLUDED.chunk_text
  AND goal_memory.memory_projection_chunks.embedding = EXCLUDED.embedding
RETURNING projection_key
"""

_MARK_READY_SQL = """
UPDATE goal_memory.memory_projection_states
SET status = 'ready',
    chunk_count = %s,
    error_code = NULL,
    updated_at = clock_timestamp()
WHERE memory_id = %s
  AND source_revision = %s
  AND model_space_id = %s
  AND model_revision = %s
  AND dimensions = %s
  AND status IN ('pending', 'error')
RETURNING memory_id
"""


class ProjectionPersistenceError(ProjectionError):
    """The canonical database state does not permit this projection write."""


class ProjectionStateMissingError(ProjectionPersistenceError):
    """The canonical append transaction has not created projection state."""


class ProjectionConflictError(ProjectionPersistenceError):
    """A projection key or chunk identity already names different content."""


class ProjectionTransaction(Protocol):
    """The narrow transaction surface supplied by the existing PG adapter."""

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> Sequence[Mapping[str, object]]: ...

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> object: ...


class GenerationBoundWriter(Protocol):
    """A role-specific database that attests its target on each transaction."""

    @property
    def read_only(self) -> bool: ...

    def transaction(self) -> AbstractContextManager[ProjectionTransaction]: ...


class PsycopgVectorProjectionStore:
    """Persist one complete vector projection in the existing Goal Memory PG.

    Pass the already composed generation-bound writer adapter, never a reader
    pool or an independently opened connection. Each upsert locks the canonical
    state row, validates the immutable source revision, writes every chunk, and
    transitions PENDING/ERROR to READY in one transaction.

    A READY replay succeeds only when its exact chunk-key set and each stored
    chunk payload match. A partially written transaction rolls back as a unit.
    No model identity or dimension is selected here; they come from the
    validated ProjectedMemoryVector records.
    """

    def __init__(self, database: GenerationBoundWriter) -> None:
        if getattr(database, "read_only", None) is not False:
            raise ValueError("vector projection persistence requires the existing writer database")
        self._database = database

    async def upsert(self, records: Sequence[ProjectedMemoryVector]) -> None:
        """Commit an idempotent projection or raise for safe caller reconciliation."""
        validated = _validate_records(records)
        await asyncio.to_thread(self._upsert_sync, validated)

    def _upsert_sync(
        self,
        validated: tuple[
            tuple[str, str, str, str, int],
            tuple[tuple[ProjectedMemoryVector, tuple[float, ...]], ...],
        ],
    ) -> None:
        identity, chunks = validated
        memory_id, source_revision, model_space_id, model_revision, dimensions = identity
        identity_parameters: tuple[object, ...] = (
            memory_id, source_revision, model_space_id, model_revision
        )
        expected_keys = {record.projection_key for record, _vector in chunks}

        with self._database.transaction() as transaction:
            memory_rows = transaction.fetch_all(_MEMORY_REVISION_SQL, (memory_id,))
            if len(memory_rows) != 1:
                raise ProjectionPersistenceError("canonical memory entry does not exist")
            if memory_rows[0].get("content_sha256") != source_revision:
                raise ProjectionConflictError("projection source revision differs from canonical memory")

            state_rows = transaction.fetch_all(_STATE_LOCK_SQL, identity_parameters)
            if len(state_rows) != 1:
                raise ProjectionStateMissingError(
                    "append transaction has not created this projection's PENDING state"
                )
            state = state_rows[0]
            status = state.get("status")
            if state.get("dimensions") != dimensions:
                raise ProjectionConflictError("projection dimensions differ from durable state")
            if status not in {"pending", "error", "ready"}:
                raise ProjectionPersistenceError("projection state is not writable")
            if isinstance(state.get("chunk_count"), bool) or not isinstance(state.get("chunk_count"), int):
                raise ProjectionPersistenceError("durable projection chunk count is invalid")

            before_rows = transaction.fetch_all(_CHUNK_KEYS_SQL, identity_parameters)
            before_keys = {str(row.get("projection_key")) for row in before_rows}
            if status == "ready":
                if state["chunk_count"] != len(chunks) or before_keys != expected_keys:
                    raise ProjectionConflictError("READY projection does not match the replayed chunk set")
            elif not before_keys.issubset(expected_keys):
                raise ProjectionConflictError("pending projection contains a conflicting chunk set")

            for record, vector in chunks:
                vector_literal = "[" + ",".join(format(value, ".17g") for value in vector) + "]"
                parameters: tuple[object, ...] = (
                    record.projection_key,
                    record.memory_id,
                    record.source_revision,
                    record.model_space_id,
                    record.model_revision,
                    record.dimensions,
                    record.ordinal,
                    record.text,
                    vector_literal,
                )
                returned = transaction.fetch_all(_UPSERT_CHUNK_SQL, parameters)
                if len(returned) != 1 or returned[0].get("projection_key") != record.projection_key:
                    raise ProjectionConflictError(
                        "projection key already identifies different chunk content"
                    )

            after_rows = transaction.fetch_all(_CHUNK_KEYS_SQL, identity_parameters)
            after_keys = {str(row.get("projection_key")) for row in after_rows}
            if after_keys != expected_keys:
                raise ProjectionConflictError("persisted projection chunk set is incomplete")

            if status != "ready":
                updated = transaction.fetch_all(
                    _MARK_READY_SQL,
                    (
                        len(chunks),
                        memory_id,
                        source_revision,
                        model_space_id,
                        model_revision,
                        dimensions,
                    ),
                )
                if len(updated) != 1 or updated[0].get("memory_id") != memory_id:
                    raise ProjectionPersistenceError("projection state could not transition to READY")


def _validate_records(
    records: Sequence[ProjectedMemoryVector],
) -> tuple[
    tuple[str, str, str, str, int],
    tuple[tuple[ProjectedMemoryVector, tuple[float, ...]], ...],
]:
    items = tuple(records)
    if not items:
        raise ValueError("a vector projection must contain at least one chunk")
    if any(not isinstance(record, ProjectedMemoryVector) for record in items):
        raise TypeError("vector store accepts ProjectedMemoryVector records only")

    first = items[0]
    identity = (
        first.memory_id,
        first.source_revision,
        first.model_space_id,
        first.model_revision,
        first.dimensions,
    )
    memory_id, source_revision, model_space_id, model_revision, dimensions = identity
    for name, value in (
        ("memory_id", memory_id),
        ("model_space_id", model_space_id),
        ("model_revision", model_revision),
    ):
        if not isinstance(value, str) or not value or value != value.strip() or "\x00" in value:
            raise ValueError(f"{name} must be a non-empty trimmed string")
    if not isinstance(source_revision, str) or not _HEX_SHA256.fullmatch(source_revision):
        raise ValueError("source_revision must be a lowercase SHA-256 digest")
    if isinstance(dimensions, bool) or not isinstance(dimensions, int) or dimensions <= 0:
        raise ValueError("projection dimensions must be a positive integer")

    normalized: list[tuple[ProjectedMemoryVector, tuple[float, ...]]] = []
    keys: set[str] = set()
    ordinals: set[int] = set()
    for record in items:
        if not isinstance(record, ProjectedMemoryVector):
            raise TypeError("vector store accepts ProjectedMemoryVector records only")
        actual_identity = (
            record.memory_id,
            record.source_revision,
            record.model_space_id,
            record.model_revision,
            record.dimensions,
        )
        if actual_identity != identity:
            raise ValueError("one vector upsert cannot mix projection identities")
        if not isinstance(record.projection_key, str) or not _HEX_SHA256.fullmatch(record.projection_key):
            raise ValueError("projection_key must be a lowercase SHA-256 digest")
        if record.projection_key in keys:
            raise ValueError("projection_key values must be unique within one upsert")
        keys.add(record.projection_key)
        if isinstance(record.ordinal, bool) or not isinstance(record.ordinal, int) or record.ordinal < 0:
            raise ValueError("chunk ordinals must be non-negative integers")
        if record.ordinal in ordinals:
            raise ValueError("chunk ordinals must be unique within one upsert")
        ordinals.add(record.ordinal)
        if (
            not isinstance(record.text, str)
            or not record.text.strip()
            or "\x00" in record.text
            or len(record.text) > 16000
        ):
            raise ValueError("chunk text must contain 1 to 16000 non-NUL characters")
        try:
            raw_vector = tuple(record.vector)
        except TypeError as exc:
            raise ValueError("embedding must be a numeric sequence") from exc
        if len(raw_vector) != dimensions:
            raise ValueError("embedding dimensions differ from the projection identity")
        vector: list[float] = []
        for component in raw_vector:
            if isinstance(component, bool):
                raise ValueError("embedding contains a non-numeric component")
            try:
                value = float(component)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("embedding contains a non-numeric component") from exc
            if not math.isfinite(value):
                raise ValueError("embedding contains a non-finite component")
            vector.append(value)
        normalized.append((record, tuple(vector)))

    if sorted(ordinals) != list(range(len(items))):
        raise ValueError("chunk ordinals must form a complete zero-based sequence")
    normalized.sort(key=lambda pair: pair[0].ordinal)
    return identity, tuple(normalized)

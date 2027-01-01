"""Injected async vector projection for canonical Goal Memory entries."""
from __future__ import annotations

import asyncio
import hashlib
import math
from dataclasses import dataclass
from typing import Protocol, Sequence

from .chunking import ChunkingPolicy, OffsetTokenizer, plan_memory_chunks
from .indexing_admission import IndexingAdmission


class ProjectionError(RuntimeError):
    """Base error for derived semantic projection failures."""


class EmbeddingUnavailable(ProjectionError):
    """Embedding failed before a vector-store write was attempted."""


class ProjectionWriteOutcomeUnknown(ProjectionError):
    """The write may have committed; reconcile/replay using identical keys."""


@dataclass(frozen=True, slots=True)
class EmbeddingSpace:
    model_space_id: str
    model_revision: str
    dimensions: int

    def __post_init__(self) -> None:
        if (
            not isinstance(self.model_space_id, str)
            or not self.model_space_id.strip()
            or not isinstance(self.model_revision, str)
            or not self.model_revision.strip()
        ):
            raise ValueError("model-space identity is required")
        if isinstance(self.dimensions, bool) or not isinstance(self.dimensions, int) or self.dimensions <= 0:
            raise ValueError("dimensions must be a positive integer")


@dataclass(frozen=True, slots=True)
class MemoryProjectionSource:
    memory_id: str
    source_revision: str
    content: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.memory_id, str)
            or not self.memory_id.strip()
            or not isinstance(self.content, str)
            or not self.content.strip()
        ):
            raise ValueError("memory_id and content must be non-empty strings")
        digest = hashlib.sha256(self.content.encode("utf-8")).hexdigest()
        if digest != self.source_revision:
            raise ValueError("source_revision does not match canonical content")


@dataclass(frozen=True, slots=True)
class ProjectedMemoryVector:
    projection_key: str
    memory_id: str
    source_revision: str
    model_space_id: str
    model_revision: str
    dimensions: int
    ordinal: int
    text: str
    vector: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class MemoryProjectionResult:
    memory_id: str
    source_revision: str
    model_space_id: str
    model_revision: str
    dimensions: int
    projection_keys: tuple[str, ...]

    @property
    def chunk_count(self) -> int:
        return len(self.projection_keys)


class EmbeddingProvider(Protocol):
    async def embed(self, texts: Sequence[str], *, space: EmbeddingSpace) -> Sequence[Sequence[float]]: ...


class VectorProjectionStore(Protocol):
    async def upsert(self, records: Sequence[ProjectedMemoryVector]) -> None:
        """Idempotently upsert by projection_key and return only after commit."""


async def project_memory(
    source: MemoryProjectionSource, *, tokenizer: OffsetTokenizer,
    policy: ChunkingPolicy, space: EmbeddingSpace,
    embedding_provider: EmbeddingProvider, vector_store: VectorProjectionStore,
    admission: IndexingAdmission, timeout_seconds: float = 30.0,
) -> MemoryProjectionResult:
    """Project a committed revision under the runtime's existing bounded permit.

    Admission covers embedding and vector upsert. No work is queued or retried
    here; canonical PENDING/READY/ERROR state remains in Goal Memory PostgreSQL.
    """
    async with admission.acquire():
        return await _project_memory_admitted(
            source, tokenizer=tokenizer, policy=policy, space=space,
            embedding_provider=embedding_provider, vector_store=vector_store,
            timeout_seconds=timeout_seconds,
        )


async def _project_memory_admitted(
    source: MemoryProjectionSource, *, tokenizer: OffsetTokenizer,
    policy: ChunkingPolicy, space: EmbeddingSpace,
    embedding_provider: EmbeddingProvider, vector_store: VectorProjectionStore,
    timeout_seconds: float = 30.0,
) -> MemoryProjectionResult:
    """Project one committed memory revision; never called by append or lexical search.

    The caller owns durable PENDING/READY/ERROR state in Goal Memory PostgreSQL.
    This use case creates no queue, worker, retry, database or model fallback.
    """
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive and finite")
    chunks = plan_memory_chunks(
        memory_id=source.memory_id, source_revision=source.source_revision,
        model_space_id=space.model_space_id, model_revision=space.model_revision,
        content=source.content, tokenizer=tokenizer, policy=policy,
    )
    try:
        vectors = await asyncio.wait_for(
            embedding_provider.embed(tuple(c.text for c in chunks), space=space),
            timeout=timeout_seconds,
        )
    except Exception as exc:
        raise EmbeddingUnavailable("embedding provider failed or timed out") from exc
    try:
        values = tuple(vectors)
    except TypeError as exc:
        raise EmbeddingUnavailable("embedding provider returned no vector sequence") from exc
    if len(values) != len(chunks):
        raise EmbeddingUnavailable("embedding count does not match chunk count")
    records: list[ProjectedMemoryVector] = []
    for chunk, raw in zip(chunks, values):
        if isinstance(raw, (str, bytes)):
            raise EmbeddingUnavailable("embedding result is not a numeric vector")
        try:
            components = tuple(raw)
        except TypeError as exc:
            raise EmbeddingUnavailable("embedding result is not a numeric vector") from exc
        vector: list[float] = []
        for item in components:
            if isinstance(item, bool):
                raise EmbeddingUnavailable("embedding vector contains a non-numeric value")
            try:
                component = float(item)
            except (TypeError, ValueError, OverflowError) as exc:
                raise EmbeddingUnavailable("embedding vector contains a non-numeric value") from exc
            if not math.isfinite(component):
                raise EmbeddingUnavailable("embedding vector contains a non-finite value")
            vector.append(component)
        if len(vector) != space.dimensions:
            raise EmbeddingUnavailable("embedding dimensions do not match model-space contract")
        identity = "|".join((chunk.projection_key, str(space.dimensions)))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        records.append(ProjectedMemoryVector(
            projection_key=key, memory_id=chunk.memory_id,
            source_revision=chunk.source_revision, model_space_id=space.model_space_id,
            model_revision=space.model_revision, dimensions=space.dimensions,
            ordinal=chunk.ordinal, text=chunk.text, vector=tuple(vector),
        ))
    try:
        await asyncio.wait_for(vector_store.upsert(tuple(records)), timeout=timeout_seconds)
    except Exception as exc:
        raise ProjectionWriteOutcomeUnknown(
            "vector-store result is ambiguous; reconcile or replay the same projection keys"
        ) from exc
    return MemoryProjectionResult(
        memory_id=source.memory_id, source_revision=source.source_revision,
        model_space_id=space.model_space_id, model_revision=space.model_revision,
        dimensions=space.dimensions, projection_keys=tuple(r.projection_key for r in records),
    )

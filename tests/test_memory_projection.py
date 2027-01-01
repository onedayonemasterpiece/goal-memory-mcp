"""Synthetic contract/fault tests for the injected memory projection use case."""
from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.chunking import ChunkingPolicy, TokenOffset
from goal_memory_mcp.indexing_admission import (
    IndexingAdmission,
    IndexingBackpressureError,
)
from goal_memory_mcp.memory_projection import (
    EmbeddingSpace, EmbeddingUnavailable, MemoryProjectionSource,
    ProjectionWriteOutcomeUnknown, project_memory,
)


class WordOffsetTokenizer:
    _word = re.compile(r"\S+")

    def token_offsets(self, text: str) -> tuple[TokenOffset, ...]:
        return tuple(TokenOffset(m.start(), m.end()) for m in self._word.finditer(text))


class FakeEmbeddingProvider:
    def __init__(self, *, failure: Exception | None = None, delay: float = 0.0, dimensions: int = 3) -> None:
        self.failure = failure
        self.delay = delay
        self.dimensions = dimensions
        self.calls: list[tuple[tuple[str, ...], EmbeddingSpace]] = []

    async def embed(self, texts, *, space):
        self.calls.append((tuple(texts), space))
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.failure:
            raise self.failure
        return [tuple(float(i + 1) for i in range(self.dimensions)) for _ in texts]


class FakeVectorStore:
    def __init__(self, *, failure: Exception | None = None, delay: float = 0.0) -> None:
        self.failure = failure
        self.delay = delay
        self.rows = {}
        self.calls = 0

    async def upsert(self, records):
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.failure:
            raise self.failure
        for record in records:
            self.rows[record.projection_key] = record


class MemoryProjectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.content = "One. Two. Three. Four. Five."
        self.source = MemoryProjectionSource(
            memory_id="memory-123",
            source_revision=hashlib.sha256(self.content.encode()).hexdigest(),
            content=self.content,
        )
        self.space = EmbeddingSpace("space-v1", "encoder-2027-01", 3)
        self.policy = ChunkingPolicy(target_tokens=2, max_tokens=3, max_input_characters=16000)
        self.tokenizer = WordOffsetTokenizer()
        self.admission = IndexingAdmission(max_active=1, max_pending=1)

    async def project(self, provider=None, store=None, **kwargs):
        provider = provider or FakeEmbeddingProvider()
        store = store or FakeVectorStore()
        admission = kwargs.pop("admission", self.admission)
        result = await project_memory(
            self.source, tokenizer=self.tokenizer, policy=self.policy,
            space=self.space, embedding_provider=provider, vector_store=store,
            admission=admission, **kwargs,
        )
        return result, provider, store

    async def test_success_persists_parent_revision_and_model_identity(self) -> None:
        result, provider, store = await self.project()
        self.assertGreaterEqual(len(store.rows), 2)
        self.assertEqual(result.memory_id, self.source.memory_id)
        self.assertEqual(result.source_revision, self.source.source_revision)
        self.assertEqual(result.model_space_id, self.space.model_space_id)
        self.assertEqual(result.model_revision, self.space.model_revision)
        self.assertEqual(result.chunk_count, len(store.rows))
        self.assertEqual(set(result.projection_keys), set(store.rows))
        self.assertTrue(all(row.memory_id == self.source.memory_id for row in store.rows.values()))
        self.assertTrue(all(row.source_revision == self.source.source_revision for row in store.rows.values()))
        self.assertEqual(len(provider.calls), 1)

    async def test_replay_uses_same_keys_and_store_upsert_is_idempotent(self) -> None:
        store = FakeVectorStore()
        first, _, _ = await self.project(store=store)
        second, _, _ = await self.project(store=store)
        self.assertEqual(first.projection_keys, second.projection_keys)
        self.assertEqual(len(store.rows), first.chunk_count)
        self.assertEqual(store.calls, 2)

    async def test_model_space_revision_changes_projection_identity(self) -> None:
        first, _, _ = await self.project()
        other_space = EmbeddingSpace("space-v1", "encoder-2027-02", 3)
        store = FakeVectorStore()
        other = await project_memory(
            self.source, tokenizer=self.tokenizer, policy=self.policy,
            space=other_space, embedding_provider=FakeEmbeddingProvider(),
            vector_store=store, admission=self.admission,
        )
        self.assertNotEqual(first.projection_keys, other.projection_keys)

    async def test_existing_indexing_admission_rejects_before_inference(self) -> None:
        admission = IndexingAdmission(max_active=1, max_pending=0)
        provider = FakeEmbeddingProvider()
        store = FakeVectorStore()
        async with admission.acquire():
            with self.assertRaises(IndexingBackpressureError):
                await self.project(provider=provider, store=store, admission=admission)
        self.assertEqual(provider.calls, [])
        self.assertEqual(store.calls, 0)
        snapshot = await admission.snapshot()
        self.assertEqual(snapshot.active, 0)
        self.assertEqual(snapshot.rejected, 1)

    async def test_provider_failure_never_calls_vector_store(self) -> None:
        provider = FakeEmbeddingProvider(failure=RuntimeError("synthetic provider failure"))
        store = FakeVectorStore()
        with self.assertRaises(EmbeddingUnavailable):
            await self.project(provider=provider, store=store)
        self.assertEqual(store.calls, 0)
        self.assertEqual(store.rows, {})

    async def test_provider_timeout_never_calls_vector_store(self) -> None:
        provider = FakeEmbeddingProvider(delay=0.1)
        store = FakeVectorStore()
        with self.assertRaises(EmbeddingUnavailable):
            await self.project(provider=provider, store=store, timeout_seconds=0.005)
        self.assertEqual(store.calls, 0)

    async def test_wrong_vector_dimensions_are_rejected_before_store_write(self) -> None:
        provider = FakeEmbeddingProvider(dimensions=2)
        store = FakeVectorStore()
        with self.assertRaisesRegex(EmbeddingUnavailable, "dimensions"):
            await self.project(provider=provider, store=store)
        self.assertEqual(store.calls, 0)

    async def test_non_finite_vector_values_are_rejected_before_store_write(self) -> None:
        class NonFiniteProvider:
            async def embed(self, texts, *, space):
                return [(float("nan"), 0.0, 1.0) for _ in texts]
        store = FakeVectorStore()
        with self.assertRaisesRegex(EmbeddingUnavailable, "non-finite"):
            await self.project(provider=NonFiniteProvider(), store=store)
        self.assertEqual(store.calls, 0)

    async def test_commit_before_lost_ack_is_ambiguous_and_same_keys_reconcile(self) -> None:
        class CommitThenLoseAckStore(FakeVectorStore):
            async def upsert(self, records):
                self.calls += 1
                for record in records:
                    self.rows[record.projection_key] = record
                if self.calls == 1:
                    await asyncio.sleep(0.1)

        store = CommitThenLoseAckStore()
        with self.assertRaises(ProjectionWriteOutcomeUnknown):
            await self.project(store=store, timeout_seconds=0.005)
        after_timeout = await self.admission.snapshot()
        self.assertEqual(after_timeout.active, 0)
        self.assertEqual(after_timeout.released, 1)
        self.assertGreater(len(store.rows), 0)  # synthetic commit happened before timeout
        first_keys = set(store.rows)

        # Reconcile/replay the same semantic identity after the lost acknowledgement.
        result, _, _ = await self.project(store=store)
        self.assertEqual(set(result.projection_keys), first_keys)
        self.assertEqual(set(store.rows), first_keys)  # upsert did not duplicate rows
        self.assertEqual(store.calls, 2)
        after_replay = await self.admission.snapshot()
        self.assertEqual(after_replay.active, 0)
        self.assertEqual(after_replay.released, 2)

    def test_source_revision_must_match_exact_canonical_content(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not match"):
            MemoryProjectionSource("memory-123", "a" * 64, "content")


    async def test_external_task_cancellation_after_store_commit_is_replayable(self) -> None:
        class CommitThenCancelStore(FakeVectorStore):
            def __init__(self) -> None:
                super().__init__()
                self.committed = asyncio.Event()

            async def upsert(self, records):
                self.calls += 1
                for record in records:
                    self.rows[record.projection_key] = record
                self.committed.set()
                if self.calls == 1:
                    await asyncio.sleep(60)

        store = CommitThenCancelStore()
        task = asyncio.create_task(self.project(store=store))
        await store.committed.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

        first_keys = set(store.rows)
        self.assertGreater(len(first_keys), 0)
        after_cancel = await self.admission.snapshot()
        self.assertEqual(after_cancel.active, 0)
        self.assertEqual(after_cancel.released, 1)

        result, _, _ = await self.project(store=store)
        self.assertEqual(set(result.projection_keys), first_keys)
        self.assertEqual(set(store.rows), first_keys)
        self.assertEqual(store.calls, 2)
        after_replay = await self.admission.snapshot()
        self.assertEqual(after_replay.active, 0)
        self.assertEqual(after_replay.released, 2)

if __name__ == "__main__":
    unittest.main()
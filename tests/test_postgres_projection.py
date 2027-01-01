"""Synthetic contract tests for the Goal Memory PostgreSQL projection adapter.

These fakes exercise adapter orchestration and rollback/replay rules only. They
are not PostgreSQL, pgvector, Kaggle, BGE or production-runtime evidence.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.memory_projection import ProjectedMemoryVector
from goal_memory_mcp.postgres_projection import (
    ProjectionConflictError,
    ProjectionStateMissingError,
    PsycopgVectorProjectionStore,
)


def _identity(record: ProjectedMemoryVector):
    return (
        record.memory_id,
        record.source_revision,
        record.model_space_id,
        record.model_revision,
    )


class FakeProjectionTransaction:
    """Synthetic SQL-aware transaction double; it is not PostgreSQL."""

    def __init__(self, database: "FakeProjectionDatabase") -> None:
        self.database = database

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        raise AssertionError("adapter must use the transaction's fetch_all contract")

    def fetch_all(self, statement: str, parameters: tuple[object, ...] = ()):
        db = self.database
        if "SELECT content_sha256" in statement:
            if db.memory_content_sha256 is None:
                return []
            return [{"content_sha256": db.memory_content_sha256}]

        if "FROM goal_memory.memory_projection_states" in statement and "FOR UPDATE" in statement:
            if db.state is None or tuple(parameters) != db.state_identity:
                return []
            return [dict(db.state)]

        if "SELECT projection_key" in statement and "FROM goal_memory.memory_projection_chunks" in statement:
            identity = tuple(parameters)
            return [
                {"projection_key": key}
                for key, row in sorted(
                    db.chunks.items(),
                    key=lambda item: int(item[1]["ordinal"]),
                )
                if row["identity"] == identity
            ]

        if "INSERT INTO goal_memory.memory_projection_chunks" in statement:
            db.upsert_attempts += 1
            if db.fail_on_upsert_number == db.upsert_attempts:
                raise RuntimeError("synthetic transaction failure after prior chunk write")
            (
                projection_key,
                memory_id,
                source_revision,
                model_space_id,
                model_revision,
                dimensions,
                ordinal,
                chunk_text,
                vector_literal,
            ) = parameters
            identity = (memory_id, source_revision, model_space_id, model_revision)
            proposed = {
                "identity": identity,
                "dimensions": dimensions,
                "ordinal": ordinal,
                "chunk_text": chunk_text,
                "vector_literal": vector_literal,
            }
            existing = db.chunks.get(str(projection_key))
            if existing is not None:
                if existing != proposed:
                    return []
                return [{"projection_key": projection_key}]
            if any(
                row["identity"] == identity and row["ordinal"] == ordinal
                for row in db.chunks.values()
            ):
                return []
            db.chunks[str(projection_key)] = proposed
            return [{"projection_key": projection_key}]

        if "UPDATE goal_memory.memory_projection_states" in statement:
            if db.state is None:
                return []
            chunk_count, memory_id, source_revision, model_space_id, model_revision, dimensions = parameters
            identity = (memory_id, source_revision, model_space_id, model_revision)
            if db.state_identity != identity:
                return []
            if db.state["status"] not in {"pending", "error"} or db.state["dimensions"] != dimensions:
                return []
            db.state["status"] = "ready"
            db.state["chunk_count"] = chunk_count
            return [{"memory_id": memory_id}]

        raise AssertionError("unexpected synthetic SQL statement: " + statement[:180])


class FakeProjectionDatabase:
    """In-memory transaction fake with deterministic commit/rollback behavior."""

    def __init__(
        self,
        *,
        memory_content_sha256: str | None,
        state_identity: tuple[str, str, str, str] | None,
        state: dict[str, object] | None,
        read_only: bool = False,
    ) -> None:
        self.memory_content_sha256 = memory_content_sha256
        self.state_identity = state_identity
        self.state = dict(state) if state is not None else None
        self.read_only = read_only
        self.chunks: dict[str, dict[str, object]] = {}
        self.commits = 0
        self.rollbacks = 0
        self.upsert_attempts = 0
        self.fail_on_upsert_number: int | None = None

    @contextmanager
    def transaction(self):
        state_before = dict(self.state) if self.state is not None else None
        chunks_before = {key: dict(row) for key, row in self.chunks.items()}
        self.upsert_attempts = 0
        try:
            yield FakeProjectionTransaction(self)
        except Exception:
            self.state = state_before
            self.chunks = chunks_before
            self.rollbacks += 1
            raise
        else:
            self.commits += 1


def projection_records(
    *,
    memory_id: str = "mem_000000000000000000000001",
    content: str = "A committed memory with two semantic chunks.",
    model_space_id: str = "owner-approved-space",
    model_revision: str = "revision-2027-01",
    dimensions: int = 3,
):
    source_revision = hashlib.sha256(content.encode("utf-8")).hexdigest()
    texts = ("A committed memory", "with two semantic chunks.")
    vectors = ((0.1, 0.2, 0.3), (0.4, 0.5, 0.6))
    return tuple(
        ProjectedMemoryVector(
            projection_key=hashlib.sha256(f"projection-{ordinal}".encode()).hexdigest(),
            memory_id=memory_id,
            source_revision=source_revision,
            model_space_id=model_space_id,
            model_revision=model_revision,
            dimensions=dimensions,
            ordinal=ordinal,
            text=text,
            vector=vector,
        )
        for ordinal, (text, vector) in enumerate(zip(texts, vectors))
    )


class PostgreSQLVectorProjectionStoreTests(unittest.IsolatedAsyncioTestCase):
    def make_database(self, records, *, status="pending", dimensions=None):
        first = records[0]
        return FakeProjectionDatabase(
            memory_content_sha256=first.source_revision,
            state_identity=_identity(first),
            state={
                "status": status,
                "dimensions": dimensions if dimensions is not None else first.dimensions,
                "chunk_count": 0 if status != "ready" else len(records),
            },
        )

    async def test_pending_projection_commits_all_chunks_then_transitions_ready(self):
        records = projection_records()
        database = self.make_database(records)
        store = PsycopgVectorProjectionStore(database)

        await store.upsert(records)

        self.assertEqual(database.commits, 1)
        self.assertEqual(database.rollbacks, 0)
        self.assertEqual(len(database.chunks), len(records))
        self.assertEqual(database.state["status"], "ready")
        self.assertEqual(database.state["chunk_count"], len(records))
        self.assertEqual(
            {key for key in database.chunks},
            {record.projection_key for record in records},
        )

    async def test_ready_projection_replay_is_idempotent_and_does_not_retransition(self):
        records = projection_records()
        database = self.make_database(records, status="pending")
        store = PsycopgVectorProjectionStore(database)
        await store.upsert(records)
        committed_state = dict(database.state)
        committed_chunks = {key: dict(row) for key, row in database.chunks.items()}

        await store.upsert(records)

        self.assertEqual(database.commits, 2)
        self.assertEqual(database.rollbacks, 0)
        self.assertEqual(database.state, committed_state)
        self.assertEqual(database.chunks, committed_chunks)
        self.assertEqual(len(database.chunks), len(records))

    async def test_lost_commit_ack_replay_uses_the_same_keys(self):
        records = projection_records()
        database = self.make_database(records)
        store = PsycopgVectorProjectionStore(database)
        await store.upsert(records)

        # The second invocation models a caller that cannot distinguish the
        # first commit response; only the same exact keys and payload are replayed.
        await store.upsert(records)

        self.assertEqual(database.state["status"], "ready")
        self.assertEqual(set(database.chunks), {record.projection_key for record in records})
        self.assertEqual(database.commits, 2)

    async def test_pending_state_with_an_identical_existing_prefix_finishes_atomically(self):
        records = projection_records()
        database = self.make_database(records)
        first = records[0]
        database.chunks[first.projection_key] = {
            "identity": _identity(first),
            "dimensions": first.dimensions,
            "ordinal": first.ordinal,
            "chunk_text": first.text,
            "vector_literal": "[" + ",".join(format(value, ".17g") for value in first.vector) + "]",
        }

        await PsycopgVectorProjectionStore(database).upsert(records)

        self.assertEqual(database.state["status"], "ready")
        self.assertEqual(len(database.chunks), 2)
        self.assertEqual(database.commits, 1)

    async def test_missing_append_time_state_fails_closed_before_chunk_write(self):
        records = projection_records()
        database = self.make_database(records)
        database.state = None

        with self.assertRaises(ProjectionStateMissingError):
            await PsycopgVectorProjectionStore(database).upsert(records)

        self.assertEqual(database.chunks, {})
        self.assertEqual(database.commits, 0)
        self.assertEqual(database.rollbacks, 1)

    async def test_canonical_source_revision_mismatch_fails_before_projection_write(self):
        records = projection_records()
        database = self.make_database(records)
        database.memory_content_sha256 = "f" * 64

        with self.assertRaises(ProjectionConflictError):
            await PsycopgVectorProjectionStore(database).upsert(records)

        self.assertEqual(database.chunks, {})
        self.assertEqual(database.rollbacks, 1)

    async def test_dimension_mismatch_with_durable_state_fails_closed(self):
        records = projection_records()
        database = self.make_database(records, dimensions=4)

        with self.assertRaises(ProjectionConflictError):
            await PsycopgVectorProjectionStore(database).upsert(records)

        self.assertEqual(database.chunks, {})
        self.assertEqual(database.rollbacks, 1)

    async def test_transaction_failure_after_first_chunk_rolls_back_everything(self):
        records = projection_records()
        database = self.make_database(records)
        database.fail_on_upsert_number = 2

        with self.assertRaisesRegex(RuntimeError, "synthetic transaction failure"):
            await PsycopgVectorProjectionStore(database).upsert(records)

        self.assertEqual(database.chunks, {})
        self.assertEqual(database.state["status"], "pending")
        self.assertEqual(database.state["chunk_count"], 0)
        self.assertEqual(database.commits, 0)
        self.assertEqual(database.rollbacks, 1)

    async def test_ready_projection_with_a_different_key_set_is_rejected(self):
        records = projection_records()
        database = self.make_database(records, status="pending")
        store = PsycopgVectorProjectionStore(database)
        await store.upsert(records)
        database.chunks.pop(records[1].projection_key)

        with self.assertRaises(ProjectionConflictError):
            await store.upsert(records)

        self.assertEqual(database.rollbacks, 1)
        self.assertEqual(database.state["status"], "ready")

    async def test_same_projection_key_with_changed_payload_is_rejected_and_rolled_back(self):
        records = projection_records()
        database = self.make_database(records)
        original = records[0]
        database.chunks[original.projection_key] = {
            "identity": _identity(original),
            "dimensions": original.dimensions,
            "ordinal": original.ordinal,
            "chunk_text": "different committed text",
            "vector_literal": "[" + ",".join(format(value, ".17g") for value in original.vector) + "]",
        }

        with self.assertRaises(ProjectionConflictError):
            await PsycopgVectorProjectionStore(database).upsert(records)

        self.assertEqual(database.chunks[original.projection_key]["chunk_text"], "different committed text")
        self.assertEqual(database.rollbacks, 1)
        self.assertEqual(database.state["status"], "pending")

    async def test_read_only_pool_is_rejected_at_construction(self):
        records = projection_records()
        database = self.make_database(records)
        database.read_only = True

        with self.assertRaisesRegex(ValueError, "existing writer database"):
            PsycopgVectorProjectionStore(database)

        self.assertEqual(database.commits, 0)
        self.assertEqual(database.rollbacks, 0)

    async def test_invalid_record_type_is_rejected_before_io(self):
        records = projection_records()
        database = self.make_database(records)

        with self.assertRaisesRegex(TypeError, "ProjectedMemoryVector"):
            await PsycopgVectorProjectionStore(database).upsert((object(),))

        self.assertEqual(database.commits, 0)
        self.assertEqual(database.rollbacks, 0)

    async def test_invalid_dimension_and_non_finite_components_are_rejected_before_io(self):
        records = projection_records()
        database = self.make_database(records)
        invalid = (
            ProjectedMemoryVector(
                projection_key=records[0].projection_key,
                memory_id=records[0].memory_id,
                source_revision=records[0].source_revision,
                model_space_id=records[0].model_space_id,
                model_revision=records[0].model_revision,
                dimensions=records[0].dimensions,
                ordinal=records[0].ordinal,
                text=records[0].text,
                vector=(0.1, float("nan"), 0.3),
            ),
            records[1],
        )

        with self.assertRaisesRegex(ValueError, "non-finite"):
            await PsycopgVectorProjectionStore(database).upsert(invalid)

        self.assertEqual(database.commits, 0)
        self.assertEqual(database.rollbacks, 0)

    async def test_one_upsert_cannot_mix_model_space_or_duplicate_chunk_ordinals(self):
        records = projection_records()
        database = self.make_database(records)
        mixed = (
            records[0],
            ProjectedMemoryVector(
                projection_key=hashlib.sha256(b"other-model").hexdigest(),
                memory_id=records[1].memory_id,
                source_revision=records[1].source_revision,
                model_space_id="different-space",
                model_revision=records[1].model_revision,
                dimensions=records[1].dimensions,
                ordinal=records[1].ordinal,
                text=records[1].text,
                vector=records[1].vector,
            ),
        )

        with self.assertRaisesRegex(ValueError, "mix projection identities"):
            await PsycopgVectorProjectionStore(database).upsert(mixed)

        duplicate_ordinal = (
            records[0],
            ProjectedMemoryVector(
                projection_key=hashlib.sha256(b"same-ordinal-new-key").hexdigest(),
                memory_id=records[0].memory_id,
                source_revision=records[0].source_revision,
                model_space_id=records[0].model_space_id,
                model_revision=records[0].model_revision,
                dimensions=records[0].dimensions,
                ordinal=records[0].ordinal,
                text="different chunk at the same ordinal",
                vector=records[0].vector,
            ),
        )
        with self.assertRaisesRegex(ValueError, "chunk ordinals must be unique"):
            await PsycopgVectorProjectionStore(database).upsert(duplicate_ordinal)
        self.assertEqual(database.commits, 0)

    def test_migration_uses_generic_owner_supplied_pgvector_identity_and_leaves_lexical_rows_untouched(self):
        migration = (
            Path(__file__).resolve().parents[1]
            / "src"
            / "goal_memory_mcp"
            / "migrations"
            / "0006_memory_vector_projections.sql"
        ).read_text(encoding="utf-8")

        self.assertIn("CREATE TABLE goal_memory.memory_projection_states", migration)
        self.assertIn("CREATE TABLE goal_memory.memory_projection_chunks", migration)
        self.assertIn("embedding vector NOT NULL", migration)
        self.assertIn("vector_dims(embedding) = dimensions", migration)
        self.assertIn("model_space_id", migration)
        self.assertIn("model_revision", migration)
        self.assertIn("dimensions INTEGER NOT NULL", migration)
        self.assertFalse(any(
            line.lstrip().upper().startswith("CREATE EXTENSION ")
            for line in migration.splitlines()
            if not line.lstrip().startswith("--")
        ))
        self.assertNotIn("vector(768)", migration)
        self.assertNotIn("UPDATE goal_memory.memory_entries", migration.upper())
        self.assertNotIn("DELETE FROM goal_memory.memory_entries", migration.upper())
        self.assertNotIn("memory_entries_content_fts_gin_idx", migration)


if __name__ == "__main__":
    unittest.main()

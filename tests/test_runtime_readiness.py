"""Synthetic tests for composed Goal Memory PostgreSQL readiness; no live PG is used."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import Settings
from goal_memory_mcp.memory_append import MemoryAppendCommand
from goal_memory_mcp.migrations import MigrationFrontier
from goal_memory_mcp.postgres import (
    PostgreSQLRuntimeAttestation,
    PostgreSQLRuntimeDatabases,
    PostgreSQLTargetMismatchError,
    RuntimeIdentity,
)
from goal_memory_mcp.runtime import (
    AuthenticatedPrincipal,
    PostgreSQLReadinessDatabase,
    ReadinessUnavailableError,
    RuntimeReadinessSnapshot,
)


def settings() -> Settings:
    """Return explicit synthetic target pins."""
    return Settings(
        target_owner="synthetic-owner",
        target_id="synthetic-target",
        pg_socket_dir=Path("/run/goal-memory"),
        pg_data_dir=Path("/var/lib/goal-memory/pg"),
        pg_database="goal_memory",
        pg_reader_user="goal_memory_reader",
        pg_writer_user="goal_memory_writer",
        pg_migrator_user="goal_memory_migrator",
        database_generation="synthetic-db-generation",
        writer_generation="synthetic-writer-generation",
        pg_major_version=17,
        migrations_dir=Path("/opt/goal-memory/migrations"),
        reader_pool_size=2,
        writer_pool_size=1,
        auth_issuer="https://identity.example/tenant",
        auth_audience="synthetic-goal-memory",
    )


def attestation(
    *,
    data_directory: Path = Path("/var/lib/goal-memory/pg"),
    frontier: MigrationFrontier = MigrationFrontier(3, 3),
    target_owner: str = "synthetic-owner",
) -> PostgreSQLRuntimeAttestation:
    """Build a synthetic server observation, not a PostgreSQL result."""
    return PostgreSQLRuntimeAttestation(
        database_name="goal_memory",
        data_directory=data_directory,
        postgres_major_version=17,
        runtime_identity=RuntimeIdentity(
            target_owner=target_owner,
            target_id="synthetic-target",
            database_generation="synthetic-db-generation",
            writer_generation="synthetic-writer-generation",
        ),
        migration_frontier=frontier,
        required_indexes_ready=True if frontier.complete else None,
    )


class FakeAttester:
    """Synthetic role pool exposing only the read-only attestation call."""

    def __init__(self, value=None, error: Exception | None = None) -> None:
        self.read_only = True
        self.value = value or attestation()
        self.error = error
        self.calls = 0

    def read_runtime_attestation(self):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.value


def application_readiness(**overrides) -> RuntimeReadinessSnapshot:
    """Build matching synthetic app readiness; never a live target observation."""
    values = {
        "target_owner": "synthetic-owner",
        "target_id": "synthetic-target",
        "database_name": "goal_memory",
        "database_connected": True,
        "database_generation": "synthetic-db-generation",
        "writer_generation": "synthetic-writer-generation",
        "postgres_major_version": 17,
        "schema_version": 3,
        "schema_ready": True,
        "extensions_ready": False,
        "reader_pool_ready": True,
        "writer_pool_ready": True,
        "recovery_ready": False,
        "indexing_worker_ready": False,
    }
    values.update(overrides)
    return RuntimeReadinessSnapshot(**values)


class FakeBootstrapDatabase:
    """Synthetic application adapter used only to verify delegation."""

    def __init__(self, readiness=None, readiness_error=None) -> None:
        self.bootstrap_calls = 0
        self.transaction_calls = 0
        self.readiness_calls = 0
        self.readiness = readiness or application_readiness()
        self.readiness_error = readiness_error
        self.append_calls = []
        self.append_result = {"status": "accepted", "receipt_id": "synthetic-receipt"}

    @contextmanager
    def transaction(self):
        self.transaction_calls += 1
        yield "synthetic-transaction"

    async def read_bootstrap(self, **kwargs):
        self.bootstrap_calls += 1
        return {"goal_id": kwargs["goal_id"], "principal": kwargs["principal"]}

    async def append_memory(self, *, principal, command):
        self.append_calls.append((principal, command))
        return self.append_result

    async def read_readiness(self):
        self.readiness_calls += 1
        if self.readiness_error is not None:
            raise self.readiness_error
        return self.readiness


class PostgreSQLReadinessCompositionTests(unittest.TestCase):
    def make_adapter(
        self,
        reader_value=None,
        writer_value=None,
        *,
        reader_error=None,
        application_value=None,
        application_error=None,
    ):
        self.reader = FakeAttester(reader_value, reader_error)
        self.writer = FakeAttester(writer_value)
        self.application = FakeBootstrapDatabase(application_value, application_error)
        pools = PostgreSQLRuntimeDatabases(reader=self.reader, writer=self.writer)
        return PostgreSQLReadinessDatabase(self.application, pools, settings=settings())

    def test_derives_database_facts_from_both_existing_role_pools(self) -> None:
        adapter = self.make_adapter()

        snapshot = asyncio.run(adapter.read_readiness())

        self.assertEqual(self.reader.calls, 1)
        self.assertEqual(self.writer.calls, 1)
        self.assertEqual(self.application.readiness_calls, 1)
        self.assertEqual(snapshot.target_owner, "synthetic-owner")
        self.assertEqual(snapshot.target_id, "synthetic-target")
        self.assertEqual(snapshot.database_name, "goal_memory")
        self.assertTrue(snapshot.database_connected)
        self.assertEqual(snapshot.database_generation, "synthetic-db-generation")
        self.assertEqual(snapshot.writer_generation, "synthetic-writer-generation")
        self.assertEqual(snapshot.postgres_major_version, 17)
        self.assertEqual(snapshot.schema_version, 3)
        self.assertTrue(snapshot.schema_ready)
        self.assertTrue(snapshot.reader_pool_ready)
        self.assertTrue(snapshot.writer_pool_ready)
        # No successful PG read can prove these separate deployment capabilities.
        self.assertFalse(snapshot.extensions_ready)
        self.assertFalse(snapshot.recovery_ready)
        self.assertFalse(snapshot.indexing_worker_ready)

    def test_propagates_matching_application_owned_capabilities(self) -> None:
        capabilities = application_readiness(
            extensions_ready=True,
            recovery_ready=True,
            indexing_worker_ready=True,
        )
        adapter = self.make_adapter(application_value=capabilities)

        snapshot = asyncio.run(adapter.read_readiness())

        self.assertTrue(snapshot.schema_ready)
        self.assertTrue(snapshot.extensions_ready)
        self.assertTrue(snapshot.recovery_ready)
        self.assertTrue(snapshot.indexing_worker_ready)
        self.assertEqual(self.application.readiness_calls, 1)

    def test_application_generation_mismatch_fails_closed(self) -> None:
        stale = application_readiness(database_generation="stale-generation")
        adapter = self.make_adapter(application_value=stale)
        with self.assertRaises(PostgreSQLTargetMismatchError):
            asyncio.run(adapter.read_readiness())

    def test_application_readiness_failure_is_sanitized(self) -> None:
        adapter = self.make_adapter(
            application_error=RuntimeError("private recovery provider detail")
        )

        with self.assertRaises(ReadinessUnavailableError) as raised:
            asyncio.run(adapter.read_readiness())

        self.assertNotIn("private recovery provider detail", str(raised.exception))

    def test_non_boolean_application_capability_is_not_accepted(self) -> None:
        invalid = application_readiness(recovery_ready=1)
        adapter = self.make_adapter(application_value=invalid)

        with self.assertRaises(ReadinessUnavailableError):
            asyncio.run(adapter.read_readiness())

    def test_partial_migration_frontier_is_not_ready(self) -> None:
        partial = attestation(frontier=MigrationFrontier(2, 3))
        adapter = self.make_adapter(partial, partial)

        snapshot = asyncio.run(adapter.read_readiness())

        self.assertEqual(snapshot.schema_version, 2)
        self.assertFalse(snapshot.schema_ready)

    def test_role_pool_frontier_disagreement_is_not_ready(self) -> None:
        reader = attestation(frontier=MigrationFrontier(2, 3))
        writer = attestation(frontier=MigrationFrontier(3, 3))
        adapter = self.make_adapter(reader, writer)

        snapshot = asyncio.run(adapter.read_readiness())

        self.assertEqual(snapshot.schema_version, 2)
        self.assertFalse(snapshot.schema_ready)

    def test_missing_required_indexes_on_either_pool_keeps_schema_not_ready(self) -> None:
        for reader_ready, writer_ready in ((False, True), (True, False)):
            with self.subTest(reader_ready=reader_ready, writer_ready=writer_ready):
                reader = replace(attestation(), required_indexes_ready=reader_ready)
                writer = replace(attestation(), required_indexes_ready=writer_ready)
                adapter = self.make_adapter(reader, writer)

                snapshot = asyncio.run(adapter.read_readiness())

                self.assertFalse(snapshot.schema_ready)
                self.assertFalse(snapshot.extensions_ready)
                self.assertFalse(snapshot.recovery_ready)
                self.assertFalse(snapshot.indexing_worker_ready)

    def test_reader_writer_target_disagreement_fails_closed(self) -> None:
        reader = attestation()
        writer = attestation(data_directory=Path("/var/lib/other-cluster"))
        adapter = self.make_adapter(reader, writer)

        with self.assertRaises(PostgreSQLTargetMismatchError):
            asyncio.run(adapter.read_readiness())

    def test_settings_target_mismatch_fails_closed(self) -> None:
        adapter = self.make_adapter(attestation(target_owner="other-owner"))

        with self.assertRaises(PostgreSQLTargetMismatchError):
            asyncio.run(adapter.read_readiness())

    def test_pool_errors_are_sanitized(self) -> None:
        adapter = self.make_adapter(reader_error=RuntimeError("private driver detail"))

        with self.assertRaises(ReadinessUnavailableError) as raised:
            asyncio.run(adapter.read_readiness())

        self.assertNotIn("private driver detail", str(raised.exception))

    def test_append_memory_delegates_principal_and_command_unchanged(self) -> None:
        adapter = self.make_adapter()
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="synthetic-subject",
            principal_ref="synthetic-principal",
        )
        command = MemoryAppendCommand(
            idempotency_key="client-key-append-001",
            scope="project",
            project_id="synthetic-project",
            goal_id="synthetic-goal",
            content="Preserve the exact immutable append command.",
            author_label="observation",
        )

        result = asyncio.run(
            adapter.append_memory(principal=principal, command=command)
        )

        self.assertIs(result, self.application.append_result)
        self.assertEqual(len(self.application.append_calls), 1)
        forwarded_principal, forwarded_command = self.application.append_calls[0]
        self.assertIs(forwarded_principal, principal)
        self.assertIs(forwarded_command, command)
        self.assertEqual(self.reader.calls, 0)
        self.assertEqual(self.writer.calls, 0)
        self.assertEqual(self.application.readiness_calls, 0)
        self.assertEqual(self.application.transaction_calls, 0)

    def test_migration_transaction_delegates_to_the_existing_application_adapter(self) -> None:
        adapter = self.make_adapter()

        with adapter.transaction() as tx:
            self.assertEqual(tx, "synthetic-transaction")

        self.assertEqual(self.application.transaction_calls, 1)
        self.assertEqual(self.application.bootstrap_calls, 0)


if __name__ == "__main__":
    unittest.main()
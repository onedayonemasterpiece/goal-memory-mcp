"""Synthetic composition contracts; no PostgreSQL or identity provider is contacted."""
from __future__ import annotations

import asyncio
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import Settings
from goal_memory_mcp.membership import MembershipListCommand
from goal_memory_mcp.memory_append import MemoryAppendCommand
from goal_memory_mcp.postgres import PostgreSQLRuntimeDatabases
from goal_memory_mcp.runtime import (
    AuthenticatedPrincipal,
    KnownRequirementRevision,
    PostgreSQLPrincipalResolver,
    PostgreSQLReadinessDatabase,
    compose_postgres_runtime_adapters,
)


def settings(*, issuer: str = "https://identity.example/tenant") -> Settings:
    """Return explicit synthetic settings; no process environment is read."""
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
        auth_issuer=issuer,
        auth_audience="synthetic-goal-memory",
    )


class PostgreSQLRuntimeCompositionTests(unittest.TestCase):
    def setUp(self) -> None:
        # These adapters are synthetic handles: the composition tests never
        # acquire a connection or claim to prove live PostgreSQL behavior.
        self.reader = SimpleNamespace(read_only=True)
        self.writer = SimpleNamespace(read_only=False)
        self.database = object()
        self.token_verifier = object()
        self.postgres_databases = PostgreSQLRuntimeDatabases(
            reader=self.reader, writer=self.writer
        )

    def test_composes_the_existing_reader_and_supplied_application_ports(self) -> None:
        adapters = compose_postgres_runtime_adapters(
            self.database,
            self.postgres_databases,
            self.token_verifier,
            settings=settings(),
        )

        self.assertIsInstance(adapters.database, PostgreSQLReadinessDatabase)
        self.assertIs(adapters.database._application_database, self.database)
        self.assertIs(adapters.database._postgres_databases, self.postgres_databases)
        self.assertIs(adapters.token_verifier, self.token_verifier)
        self.assertIsInstance(adapters.principal_resolver, PostgreSQLPrincipalResolver)
        self.assertIs(adapters.principal_resolver._database, self.reader)
        self.assertEqual(
            adapters.principal_resolver._expected_issuer,
            "https://identity.example/tenant",
        )

    def test_membership_list_uses_existing_reader_transaction_and_verified_principal(self) -> None:
        class Reader:
            read_only = True

            def __init__(self) -> None:
                self.transaction_calls = 0
                self.tx = object()

            @contextmanager
            def transaction(self):
                self.transaction_calls += 1
                yield self.tx

        reader = Reader()
        databases = PostgreSQLRuntimeDatabases(reader=reader, writer=self.writer)
        runtime = PostgreSQLReadinessDatabase(
            self.database, databases, settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="principal-ref",
        )
        command = MembershipListCommand(
            project_id="project-a", scope_kind="tenant", limit=3
        )
        expected = {"scope_kind": "tenant", "memberships": []}
        observed = {}

        def read_page(tx, *, project_id, actor_principal_ref, command):
            observed.update(
                tx=tx,
                project_id=project_id,
                actor_principal_ref=actor_principal_ref,
                command=command,
            )
            return expected

        with patch("goal_memory_mcp.runtime.read_membership_page", side_effect=read_page):
            actual = asyncio.run(
                runtime.list_memberships(principal=principal, command=command)
            )

        self.assertIs(actual, expected)
        self.assertEqual(reader.transaction_calls, 1)
        self.assertIs(observed["tx"], reader.tx)
        self.assertEqual(observed["project_id"], "project-a")
        self.assertEqual(observed["actor_principal_ref"], "principal-ref")
        self.assertIs(observed["command"], command)

    def test_rejects_one_adapter_reused_for_reader_and_writer(self) -> None:
        same = SimpleNamespace(read_only=True)
        postgres_databases = PostgreSQLRuntimeDatabases(reader=same, writer=same)

        with self.assertRaisesRegex(ValueError, "must be distinct"):
            compose_postgres_runtime_adapters(
                self.database,
                postgres_databases,
                self.token_verifier,
                settings=settings(),
            )

    def test_rejects_a_writable_principal_lookup_reader(self) -> None:
        self.reader.read_only = False

        with self.assertRaisesRegex(ValueError, "read-only reader"):
            compose_postgres_runtime_adapters(
                self.database,
                self.postgres_databases,
                self.token_verifier,
                settings=settings(),
            )

    def test_rejects_a_read_only_writer_adapter(self) -> None:
        self.writer.read_only = True

        with self.assertRaisesRegex(ValueError, "write capability"):
            compose_postgres_runtime_adapters(
                self.database,
                self.postgres_databases,
                self.token_verifier,
                settings=settings(),
            )

    def test_requires_an_explicit_token_verifier(self) -> None:
        with self.assertRaisesRegex(ValueError, "TokenVerifier"):
            compose_postgres_runtime_adapters(
                self.database,
                self.postgres_databases,
                None,  # type: ignore[arg-type]
                settings=settings(),
            )

    def test_rejects_an_empty_configured_issuer_without_provider_fallback(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected_issuer"):
            compose_postgres_runtime_adapters(
                self.database,
                self.postgres_databases,
                self.token_verifier,
                settings=settings(issuer=" "),
            )


    def test_append_memory_delegates_the_principal_and_typed_command_unchanged(self) -> None:
        class ApplicationDatabase:
            def __init__(self) -> None:
                self.received = None

            async def append_memory(self, *, principal, command):
                self.received = (principal, command)
                return {"memory_id": "memory-1", "revision": 1}

        application = ApplicationDatabase()
        runtime = PostgreSQLReadinessDatabase(
            application, self.postgres_databases, settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="principal-ref",
        )
        command = MemoryAppendCommand(
            idempotency_key="append-request-1",
            scope="project",
            project_id="project-a",
            content="source-grounded note",
            author_label="observation",
        )

        actual = asyncio.run(runtime.append_memory(principal=principal, command=command))

        self.assertEqual(actual, {"memory_id": "memory-1", "revision": 1})
        self.assertIs(application.received[0], principal)
        self.assertIs(application.received[1], command)

    def test_read_bootstrap_delegates_scope_revision_and_limit_unchanged(self) -> None:
        class ApplicationDatabase:
            def __init__(self) -> None:
                self.received = None

            async def read_bootstrap(
                self, *, principal, goal_id, known_requirement_revisions, task_limit
            ):
                self.received = (
                    principal, goal_id, known_requirement_revisions, task_limit
                )
                return {"goal": {"goal_id": goal_id}, "facts": []}

        application = ApplicationDatabase()
        runtime = PostgreSQLReadinessDatabase(
            application, self.postgres_databases, settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="principal-ref",
        )
        revisions = (KnownRequirementRevision(requirement_id="REQ-1", revision=3),)

        actual = asyncio.run(
            runtime.read_bootstrap(
                principal=principal,
                goal_id="goal-1",
                known_requirement_revisions=revisions,
                task_limit=9,
            )
        )

        self.assertEqual(actual, {"goal": {"goal_id": "goal-1"}, "facts": []})
        self.assertIs(application.received[0], principal)
        self.assertEqual(application.received[1], "goal-1")
        self.assertIs(application.received[2], revisions)
        self.assertEqual(application.received[3], 9)


if __name__ == "__main__":
    unittest.main()

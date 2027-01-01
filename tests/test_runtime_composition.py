"""Synthetic composition contracts; no PostgreSQL or identity provider is contacted."""
from __future__ import annotations

import asyncio
import sys
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import Settings
from goal_memory_mcp.membership import MembershipListCommand, ProjectAccessContext
from goal_memory_mcp.memory_append import MemoryAppendCommand
from goal_memory_mcp.postgres import PostgreSQLRuntimeDatabases
from goal_memory_mcp.runtime import (
    AuthenticatedPrincipal,
    GoalBootstrapNotFoundError,
    KnownRequirementRevision,
    PostgreSQLPrincipalResolver,
    PostgreSQLReadinessDatabase,
    SourceUnavailableError,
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
        self.database = SimpleNamespace(
            transaction=Mock(), read_readiness=Mock(), append_memory=Mock()
        )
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

    def test_rejects_application_database_missing_each_required_callable(self) -> None:
        for missing in ("transaction", "read_readiness", "append_memory"):
            with self.subTest(missing=missing):
                methods = {
                    "transaction": Mock(),
                    "read_readiness": Mock(),
                    "append_memory": Mock(),
                }
                methods[missing] = None
                incomplete = SimpleNamespace(**methods)

                with self.assertRaises(ValueError) as raised:
                    compose_postgres_runtime_adapters(
                        incomplete,
                        self.postgres_databases,
                        self.token_verifier,
                        settings=settings(),
                    )

                self.assertIn(missing, str(raised.exception))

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

    def test_read_bootstrap_projects_authorized_goal_and_explicit_unknowns(self) -> None:
        class Transaction:
            def __init__(self) -> None:
                self.fetches = []

            def fetch_all(self, statement, parameters=()):
                self.fetches.append((statement, parameters))
                if "txid_current_snapshot()" in statement:
                    return [{
                        "observed_at": datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
                        "snapshot_ref": "123:123:123",
                    }]
                raise AssertionError(f"unexpected SQL in projection test: {statement}")

            def execute(self, statement, parameters=()):
                raise AssertionError("bootstrap projection must remain read-only")

        class Reader:
            read_only = True

            def __init__(self) -> None:
                self.tx = Transaction()
                self.transaction_calls = 0

            @contextmanager
            def transaction(self):
                self.transaction_calls += 1
                yield self.tx

        reader = Reader()
        databases = SimpleNamespace(reader=reader, writer=self.writer)
        runtime = PostgreSQLReadinessDatabase(
            object(), databases, settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="principal-ref",
        )
        revisions = (KnownRequirementRevision(requirement_id="REQ-1", revision=3),)
        goal = {
            "goal_id": "goal-1",
            "project_id": "project-a",
            "current_revision": 4,
            "lifecycle_state": "active",
            "owner_principal_ref": "principal-owner",
            "title": "Authorized Goal",
            "outcome": "A consumer can read its current Goal.",
            "source_ref_type": "repo_file",
            "source_ref_id": "docs/goal.md",
            "source_ref_revision": "source-revision-4",
            "metrics": [],
            "observations": [],
            "acceptance_criteria": [],
            "truncation": {
                "metrics": False,
                "observations": False,
                "acceptance_criteria": False,
            },
        }
        seen = {}

        def project_lookup(tx, *, goal_id):
            seen["project_tx"] = tx
            seen["goal_id"] = goal_id
            return "project-a"

        def project_access(tx, *, project_id, actor_principal_ref):
            seen["access_tx"] = tx
            seen["project_id"] = project_id
            seen["actor"] = actor_principal_ref
            return ProjectAccessContext("project-a", "tenant-a", "reader")

        def goal_details(tx, *, project_id, goal_id, max_collection_items):
            seen["goal_tx"] = tx
            seen["max_collection_items"] = max_collection_items
            return dict(goal)

        with (
            patch("goal_memory_mcp.runtime.read_goal_project_id", side_effect=project_lookup),
            patch("goal_memory_mcp.runtime.read_project_access", side_effect=project_access),
            patch("goal_memory_mcp.runtime.read_goal_record_details", side_effect=goal_details),
            patch(
                "goal_memory_mcp.runtime.read_migration_frontier",
                return_value=SimpleNamespace(current_version=5, complete=True),
            ) as frontier,
        ):
            actual = asyncio.run(
                runtime.read_bootstrap(
                    principal=principal,
                    goal_id="goal-1",
                    known_requirement_revisions=revisions,
                    task_limit=9,
                )
            )

        self.assertEqual(reader.transaction_calls, 1)
        self.assertIs(seen["project_tx"], reader.tx)
        self.assertIs(seen["access_tx"], reader.tx)
        self.assertIs(seen["goal_tx"], reader.tx)
        self.assertEqual(seen["goal_id"], "goal-1")
        self.assertEqual(seen["project_id"], "project-a")
        self.assertEqual(seen["actor"], "principal-ref")
        self.assertEqual(seen["max_collection_items"], 20)
        frontier.assert_called_once_with(reader.tx, settings().migrations_dir)
        self.assertEqual(actual["goal"]["goal_id"], "goal-1")
        self.assertEqual(actual["goal"]["revision"], 4)
        self.assertEqual(actual["goal"]["evidence_class"], "VERIFIED")
        self.assertEqual(actual["goal"]["source_ref"]["source_revision"], "source-revision-4")
        self.assertEqual(actual["goal"]["metrics"], [])
        self.assertEqual(
            actual["goal"]["truncation"],
            {"metrics": False, "observations": False, "acceptance_criteria": False},
        )
        self.assertIsNone(actual["requirements"]["active"])
        self.assertEqual(actual["requirements"]["state"], "UNKNOWN")
        self.assertEqual(actual["requirements"]["revision_delta"]["known_hint_count"], 1)
        self.assertIsNone(actual["task_board"]["tasks"])
        self.assertEqual(actual["task_board"]["requested_limit"], 9)
        self.assertEqual(actual["execution"]["state"], "UNKNOWN")
        self.assertIsNone(actual["blockers"]["open_decisions"])
        self.assertEqual(len(actual["unknowns"]), 4)
        observation = actual["observation"]
        self.assertEqual(observation["observed_at"], "2027-01-01T10:00:00Z")
        self.assertEqual(observation["source"], "goal_memory_pg")
        self.assertEqual(observation["database_generation"], "synthetic-db-generation")
        self.assertEqual(observation["writer_generation"], "synthetic-writer-generation")
        self.assertEqual(observation["schema_revision"], 5)
        self.assertEqual(observation["freshness"], "CURRENT")
        self.assertTrue(observation["snapshot_ref"].startswith("pgsnap_"))
        self.assertNotEqual(observation["snapshot_ref"], "123:123:123")
        self.assertEqual(len(reader.tx.fetches), 1)

    def test_read_bootstrap_does_not_read_goal_details_before_project_authorization(self) -> None:
        class Reader:
            @contextmanager
            def transaction(self):
                yield object()

        runtime = PostgreSQLReadinessDatabase(
            object(), SimpleNamespace(reader=Reader(), writer=self.writer), settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="foreign-principal",
        )
        with (
            patch("goal_memory_mcp.runtime.read_goal_project_id", return_value="project-a"),
            patch("goal_memory_mcp.runtime.read_project_access", return_value=None),
            patch("goal_memory_mcp.runtime.read_goal_record_details") as details,
        ):
            with self.assertRaises(GoalBootstrapNotFoundError):
                asyncio.run(
                    runtime.read_bootstrap(
                        principal=principal,
                        goal_id="secret-goal",
                        known_requirement_revisions=(),
                        task_limit=12,
                    )
                )
        details.assert_not_called()

    def test_read_bootstrap_reports_missing_goal_without_project_disclosure(self) -> None:
        class Reader:
            @contextmanager
            def transaction(self):
                yield object()

        runtime = PostgreSQLReadinessDatabase(
            object(), SimpleNamespace(reader=Reader(), writer=self.writer), settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="principal-ref",
        )
        with (
            patch("goal_memory_mcp.runtime.read_goal_project_id", return_value=None),
            patch("goal_memory_mcp.runtime.read_project_access") as access,
            patch("goal_memory_mcp.runtime.read_goal_record_details") as details,
        ):
            with self.assertRaises(GoalBootstrapNotFoundError):
                asyncio.run(
                    runtime.read_bootstrap(
                        principal=principal,
                        goal_id="missing-goal",
                        known_requirement_revisions=(),
                        task_limit=12,
                    )
                )
        access.assert_not_called()
        details.assert_not_called()

    def test_read_bootstrap_fails_closed_when_snapshot_metadata_is_unavailable(self) -> None:
        class Transaction:
            def fetch_all(self, statement, parameters=()):
                return []

        class Reader:
            @contextmanager
            def transaction(self):
                yield Transaction()

        runtime = PostgreSQLReadinessDatabase(
            object(), SimpleNamespace(reader=Reader(), writer=self.writer), settings=settings()
        )
        principal = AuthenticatedPrincipal(
            issuer="https://identity.example/tenant",
            subject="verified-subject",
            principal_ref="principal-ref",
        )
        goal = {
            "goal_id": "goal-1",
            "project_id": "project-a",
            "current_revision": 1,
            "lifecycle_state": "active",
            "owner_principal_ref": "owner",
            "title": "Goal",
            "outcome": "Outcome",
            "source_ref_type": "repo_file",
            "source_ref_id": "docs/goal.md",
            "source_ref_revision": "r1",
            "metrics": [],
            "observations": [],
            "acceptance_criteria": [],
        }
        with (
            patch("goal_memory_mcp.runtime.read_goal_project_id", return_value="project-a"),
            patch(
                "goal_memory_mcp.runtime.read_project_access",
                return_value=ProjectAccessContext("project-a", "tenant-a", "reader"),
            ),
            patch("goal_memory_mcp.runtime.read_goal_record_details", return_value=goal),
            patch(
                "goal_memory_mcp.runtime.read_migration_frontier",
                return_value=SimpleNamespace(current_version=5, complete=True),
            ),
        ):
            with self.assertRaises(SourceUnavailableError):
                asyncio.run(
                    runtime.read_bootstrap(
                        principal=principal,
                        goal_id="goal-1",
                        known_requirement_revisions=(),
                        task_limit=12,
                    )
                )


if __name__ == "__main__":
    unittest.main()
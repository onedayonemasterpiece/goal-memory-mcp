"""Synthetic contracts for explicit Goal Memory PostgreSQL startup orchestration.

All migration databases, identities and pools below are in-memory test doubles.
These tests do not connect to PostgreSQL, exercise Kaggle, or prove target grants.
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from typing import get_type_hints
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import Settings
from goal_memory_mcp.migrations import MigrationDriftError, MigrationResult
from goal_memory_mcp.postgres import (
    PostgreSQLRuntimeDatabases,
    RuntimeIdentity,
    RuntimeIdentityMismatchError,
)
from goal_memory_mcp.runtime import (
    GoalMemoryApplicationDatabase,
    RuntimeAdapters,
    RuntimeAdaptersUnavailableError,
)
from goal_memory_mcp.startup import (
    PreparedPostgreSQLRuntime,
    open_postgres_runtime,
    provision_postgres_runtime,
)
from goal_memory_mcp.server import main


def synthetic_settings() -> Settings:
    """Return explicit test pins; no process environment or live target is read."""
    return Settings(
        target_owner="synthetic-owner",
        target_id="synthetic-target",
        pg_socket_dir=Path("/run/goal-memory-test"),
        pg_data_dir=Path("/var/lib/goal-memory-test/pg"),
        pg_database="goal_memory_test",
        pg_reader_user="goal_memory_reader",
        pg_writer_user="goal_memory_writer",
        pg_migrator_user="goal_memory_migrator",
        database_generation="synthetic-db-generation",
        writer_generation="synthetic-writer-generation",
        pg_major_version=16,
        migrations_dir=Path("/opt/goal-memory-test/migrations"),
        reader_pool_size=2,
        writer_pool_size=1,
        auth_issuer="https://identity.example.test",
        auth_audience="https://goal-memory.example.test/mcp",
    )


def synthetic_identity() -> RuntimeIdentity:
    """Return a synthetic identity value, not a row read from PostgreSQL."""
    return RuntimeIdentity(
        target_owner="synthetic-owner",
        target_id="synthetic-target",
        database_generation="synthetic-db-generation",
        writer_generation="synthetic-writer-generation",
    )


class FakeMigrationDatabase:
    """Tracks commit/rollback/close; never opens a database connection."""

    def __init__(self) -> None:
        self.active = False
        self.transactions = 0
        self.commits = 0
        self.rollbacks = 0
        self.close_calls = 0

    @contextmanager
    def transaction(self):
        if self.active:
            raise AssertionError("synthetic transaction unexpectedly nested")
        self.active = True
        self.transactions += 1
        try:
            yield self
        except BaseException:
            self.rollbacks += 1
            raise
        else:
            self.commits += 1
        finally:
            self.active = False

    def close(self) -> None:
        self.close_calls += 1


class FakePool:
    """Owned serving-pool double used only for lifecycle assertions."""

    def __init__(self) -> None:
        self.close_calls = 0

    def close(self) -> None:
        self.close_calls += 1


class PostgreSQLProvisioningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = synthetic_settings()
        self.database = FakeMigrationDatabase()
        self.migration_result = MigrationResult(
            current_version=4, applied_versions=(1, 2, 3, 4)
        )

    def test_provisions_migrations_then_identity_and_closes_migrator(self) -> None:
        events = []

        def preflight(tx, settings):
            self.assertIs(tx, self.database)
            self.assertTrue(self.database.active)
            self.assertIs(settings, self.settings)
            events.append("preflight")

        def apply(tx_database, migrations_dir):
            self.assertIs(tx_database, self.database)
            self.assertFalse(self.database.active)
            self.assertEqual(migrations_dir, self.settings.migrations_dir)
            events.append("migrations")
            return self.migration_result

        def grant(tx, settings):
            self.assertIs(tx, self.database)
            self.assertTrue(self.database.active)
            self.assertIs(settings, self.settings)
            events.append("grant")

        def seed(tx, settings):
            self.assertIs(tx, self.database)
            self.assertTrue(self.database.active)
            self.assertIs(settings, self.settings)
            events.append("identity")
            return synthetic_identity()

        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_migration_database",
                return_value=self.database,
            ) as open_database,
            patch(
                "goal_memory_mcp.startup.verify_migrator_authority",
                side_effect=preflight,
            ) as verify,
            patch(
                "goal_memory_mcp.startup.apply_migrations",
                side_effect=apply,
            ) as apply_migrations,
            patch(
                "goal_memory_mcp.startup.grant_runtime_data_directory_access",
                side_effect=grant,
            ) as grant_access,
            patch(
                "goal_memory_mcp.startup.initialize_or_verify_runtime_identity",
                side_effect=seed,
            ) as seed_identity,
        ):
            result = provision_postgres_runtime(self.settings)

        open_database.assert_called_once_with(self.settings)
        verify.assert_called_once_with(self.database, self.settings)
        apply_migrations.assert_called_once_with(
            self.database, self.settings.migrations_dir
        )
        grant_access.assert_called_once_with(self.database, self.settings)
        seed_identity.assert_called_once()
        self.assertEqual(events, ["preflight", "migrations", "grant", "identity"])
        self.assertEqual(self.database.transactions, 2)
        self.assertEqual(self.database.commits, 2)
        self.assertEqual(self.database.rollbacks, 0)
        self.assertEqual(self.database.close_calls, 1)
        self.assertEqual(result.migrations, self.migration_result)
        self.assertEqual(result.runtime_identity, synthetic_identity())

    def test_migrator_preflight_failure_stops_before_any_migration(self) -> None:
        failure = RuntimeError("synthetic migrator authority failure")
        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_migration_database",
                return_value=self.database,
            ),
            patch(
                "goal_memory_mcp.startup.verify_migrator_authority",
                side_effect=failure,
            ) as verify,
            patch("goal_memory_mcp.startup.apply_migrations") as apply,
            patch(
                "goal_memory_mcp.startup.initialize_or_verify_runtime_identity"
            ) as seed_identity,
        ):
            with self.assertRaises(RuntimeError) as caught:
                provision_postgres_runtime(self.settings)

        self.assertIs(caught.exception, failure)
        verify.assert_called_once_with(self.database, self.settings)
        apply.assert_not_called()
        seed_identity.assert_not_called()
        self.assertEqual(self.database.transactions, 1)
        self.assertEqual(self.database.commits, 0)
        self.assertEqual(self.database.rollbacks, 1)
        self.assertEqual(self.database.close_calls, 1)

    def test_migration_failure_closes_migrator_without_seeding_identity(self) -> None:
        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_migration_database",
                return_value=self.database,
            ),
            patch("goal_memory_mcp.startup.verify_migrator_authority"),
            patch(
                "goal_memory_mcp.startup.apply_migrations",
                side_effect=MigrationDriftError("synthetic checksum drift"),
            ),
            patch(
                "goal_memory_mcp.startup.initialize_or_verify_runtime_identity"
            ) as seed_identity,
        ):
            with self.assertRaises(MigrationDriftError):
                provision_postgres_runtime(self.settings)

        seed_identity.assert_not_called()
        self.assertEqual(self.database.transactions, 1)
        self.assertEqual(self.database.commits, 1)
        self.assertEqual(self.database.rollbacks, 0)
        self.assertEqual(self.database.close_calls, 1)

    def test_grant_failure_rolls_back_before_runtime_identity_seed(self) -> None:
        failure = RuntimeError("synthetic target-role grant failure")
        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_migration_database",
                return_value=self.database,
            ),
            patch("goal_memory_mcp.startup.verify_migrator_authority"),
            patch(
                "goal_memory_mcp.startup.apply_migrations",
                return_value=self.migration_result,
            ),
            patch(
                "goal_memory_mcp.startup.grant_runtime_data_directory_access",
                side_effect=failure,
            ),
            patch(
                "goal_memory_mcp.startup.initialize_or_verify_runtime_identity"
            ) as seed_identity,
        ):
            with self.assertRaises(RuntimeError) as caught:
                provision_postgres_runtime(self.settings)

        self.assertIs(caught.exception, failure)
        seed_identity.assert_not_called()
        self.assertEqual(self.database.transactions, 2)
        self.assertEqual(self.database.commits, 1)
        self.assertEqual(self.database.rollbacks, 1)
        self.assertEqual(self.database.close_calls, 1)

    def test_identity_conflict_rolls_back_seed_transaction_and_closes_migrator(self) -> None:
        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_migration_database",
                return_value=self.database,
            ),
            patch("goal_memory_mcp.startup.verify_migrator_authority"),
            patch(
                "goal_memory_mcp.startup.apply_migrations",
                return_value=self.migration_result,
            ),
            patch(
                "goal_memory_mcp.startup.grant_runtime_data_directory_access"
            ),
            patch(
                "goal_memory_mcp.startup.initialize_or_verify_runtime_identity",
                side_effect=RuntimeIdentityMismatchError(),
            ),
        ):
            with self.assertRaises(RuntimeIdentityMismatchError):
                provision_postgres_runtime(self.settings)

        self.assertEqual(self.database.transactions, 2)
        self.assertEqual(self.database.commits, 1)
        self.assertEqual(self.database.rollbacks, 1)
        self.assertEqual(self.database.close_calls, 1)


class PostgreSQLServingRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = synthetic_settings()
        self.reader_pool = FakePool()
        self.reader_pool.read_only = True
        self.writer_pool = FakePool()
        self.writer_pool.read_only = False
        self.pools = PostgreSQLRuntimeDatabases(
            reader=self.reader_pool, writer=self.writer_pool
        )
        self.application_database = SimpleNamespace(
            transaction=Mock(), read_readiness=Mock(), append_memory=Mock()
        )
        self.token_verifier = object()
        self.adapters = RuntimeAdapters(
            database=object(),
            principal_resolver=object(),
            token_verifier=self.token_verifier,
        )

    def test_composes_explicit_ports_and_closes_both_pools_once(self) -> None:
        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_runtime_databases",
                return_value=self.pools,
            ) as open_pools,
            patch(
                "goal_memory_mcp.startup.compose_postgres_runtime_adapters",
                return_value=self.adapters,
            ) as compose,
        ):
            prepared = open_postgres_runtime(
                self.application_database,
                self.token_verifier,
                settings=self.settings,
            )

        self.assertIsInstance(prepared, PreparedPostgreSQLRuntime)
        self.assertIs(prepared.settings, self.settings)
        self.assertIs(prepared.adapters, self.adapters)
        self.assertIs(prepared.postgres_databases, self.pools)
        open_pools.assert_called_once_with(self.settings)
        compose.assert_called_once_with(
            self.application_database,
            self.pools,
            self.token_verifier,
            settings=self.settings,
        )

        with prepared:
            self.assertFalse(prepared._closed)
        prepared.close()

        self.assertTrue(prepared._closed)
        self.assertEqual(self.writer_pool.close_calls, 1)
        self.assertEqual(self.reader_pool.close_calls, 1)

    def test_open_runtime_accepts_the_minimal_application_database_port(self) -> None:
        self.assertIs(
            get_type_hints(open_postgres_runtime)["database"],
            GoalMemoryApplicationDatabase,
        )

    def test_open_runtime_rejects_incomplete_port_before_opening_pools(self) -> None:
        incomplete = SimpleNamespace(transaction=Mock(), read_readiness=Mock())
        with patch(
            "goal_memory_mcp.startup.open_postgres_runtime_databases",
            return_value=self.pools,
        ) as open_pools:
            with self.assertRaisesRegex(ValueError, "append_memory"):
                open_postgres_runtime(
                    incomplete, self.token_verifier, settings=self.settings
                )

        open_pools.assert_not_called()

    def test_composition_failure_closes_both_pools_and_preserves_error(self) -> None:
        failure = ValueError("synthetic adapter mismatch")
        with (
            patch(
                "goal_memory_mcp.startup.open_postgres_runtime_databases",
                return_value=self.pools,
            ),
            patch(
                "goal_memory_mcp.startup.compose_postgres_runtime_adapters",
                side_effect=failure,
            ),
        ):
            with self.assertRaises(ValueError) as caught:
                open_postgres_runtime(
                    self.application_database,
                    self.token_verifier,
                    settings=self.settings,
                )

        self.assertIs(caught.exception, failure)
        self.assertEqual(self.writer_pool.close_calls, 1)
        self.assertEqual(self.reader_pool.close_calls, 1)

    def test_entrypoint_uses_prepared_settings_and_closes_on_server_exit(self) -> None:
        prepared = PreparedPostgreSQLRuntime(
            settings=self.settings,
            adapters=self.adapters,
            postgres_databases=self.pools,
        )
        server = Mock()
        with (
            patch("goal_memory_mcp.server.Settings.from_env") as load_settings,
            patch(
                "goal_memory_mcp.server.create_server", return_value=server
            ) as create_server,
        ):
            main(prepared)

        load_settings.assert_not_called()
        create_server.assert_called_once()
        self.assertIs(create_server.call_args.args[0], self.adapters)
        self.assertEqual(
            create_server.call_args.kwargs["settings"], self.settings
        )
        server.run.assert_called_once_with(
            transport="streamable-http", host="127.0.0.1", port=8000
        )
        self.assertEqual(self.writer_pool.close_calls, 1)
        self.assertEqual(self.reader_pool.close_calls, 1)

    def test_entrypoint_closes_prepared_pools_when_server_start_raises(self) -> None:
        prepared = PreparedPostgreSQLRuntime(
            settings=self.settings,
            adapters=self.adapters,
            postgres_databases=self.pools,
        )
        server = Mock()
        server.run.side_effect = RuntimeError("synthetic server startup failure")
        with (
            patch("goal_memory_mcp.server.Settings.from_env") as load_settings,
            patch(
                "goal_memory_mcp.server.create_server", return_value=server
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "synthetic server"):
                main(prepared)

        load_settings.assert_not_called()
        self.assertEqual(self.writer_pool.close_calls, 1)
        self.assertEqual(self.reader_pool.close_calls, 1)


    def test_console_entrypoint_loads_prepared_runtime_from_trusted_factory(self) -> None:
        prepared = PreparedPostgreSQLRuntime(
            settings=self.settings,
            adapters=self.adapters,
            postgres_databases=self.pools,
        )
        factory = Mock(return_value=prepared)
        module = SimpleNamespace(create_prepared_runtime=factory)
        server = Mock()
        reference = "deployment_host.runtime:create_prepared_runtime"
        loader = SimpleNamespace(import_module=Mock(return_value=module))
        with (
            patch.dict("os.environ", {"GOAL_MEMORY_RUNTIME_FACTORY": reference}),
            patch("goal_memory_mcp.server.importlib", loader),
            patch(
                "goal_memory_mcp.server.create_server", return_value=server
            ) as create_server,
            patch("goal_memory_mcp.server.Settings.from_env") as load_settings,
        ):
            main()

        loader.import_module.assert_called_once_with("deployment_host.runtime")
        factory.assert_called_once_with()
        load_settings.assert_not_called()
        create_server.assert_called_once()
        self.assertIs(create_server.call_args.args[0], self.adapters)
        self.assertEqual(create_server.call_args.kwargs["settings"], self.settings)
        auth_settings = create_server.call_args.kwargs["auth_settings"]
        self.assertEqual(str(auth_settings.issuer_url), self.settings.auth_issuer)
        self.assertEqual(
            str(auth_settings.resource_server_url), self.settings.auth_audience
        )
        server.run.assert_called_once_with(
            transport="streamable-http", host="127.0.0.1", port=8000
        )
        self.assertEqual(self.writer_pool.close_calls, 1)
        self.assertEqual(self.reader_pool.close_calls, 1)

    def test_console_entrypoint_rejects_malformed_factory_reference_before_import(self) -> None:
        loader = SimpleNamespace(import_module=Mock())
        with (
            patch.dict("os.environ", {"GOAL_MEMORY_RUNTIME_FACTORY": "bad module:create"}),
            patch("goal_memory_mcp.server.importlib", loader),
            patch("goal_memory_mcp.server.create_server") as create_server,
        ):
            with self.assertRaises(RuntimeAdaptersUnavailableError):
                main()

        loader.import_module.assert_not_called()
        create_server.assert_not_called()

    def test_console_entrypoint_rejects_factory_that_returns_unprepared_adapters(self) -> None:
        factory = Mock(return_value=self.adapters)
        module = SimpleNamespace(create_prepared_runtime=factory)
        loader = SimpleNamespace(import_module=Mock(return_value=module))
        with (
            patch.dict(
                "os.environ",
                {"GOAL_MEMORY_RUNTIME_FACTORY": "deployment_host.runtime:create_prepared_runtime"},
            ),
            patch("goal_memory_mcp.server.importlib", loader),
            patch("goal_memory_mcp.server.create_server") as create_server,
        ):
            with self.assertRaises(RuntimeAdaptersUnavailableError):
                main()

        factory.assert_called_once_with()
        create_server.assert_not_called()

    def test_console_entrypoint_sanitizes_factory_initialization_failure(self) -> None:
        factory = Mock(side_effect=RuntimeError("private token material"))
        module = SimpleNamespace(create_prepared_runtime=factory)
        loader = SimpleNamespace(import_module=Mock(return_value=module))
        with (
            patch.dict(
                "os.environ",
                {"GOAL_MEMORY_RUNTIME_FACTORY": "deployment_host.runtime:create_prepared_runtime"},
            ),
            patch("goal_memory_mcp.server.importlib", loader),
        ):
            with self.assertRaises(RuntimeAdaptersUnavailableError) as raised:
                main()

        self.assertNotIn("private token material", str(raised.exception))
        factory.assert_called_once_with()

    def test_console_entrypoint_refuses_to_start_without_trusted_factory(self) -> None:
        with (
            patch.dict("os.environ", {"GOAL_MEMORY_RUNTIME_FACTORY": ""}),
            patch(
                "goal_memory_mcp.server.Settings.from_env",
                return_value=self.settings,
            ) as load_settings,
            patch("goal_memory_mcp.server.create_server") as create_server,
            patch("goal_memory_mcp.startup.provision_postgres_runtime") as provision,
            patch("goal_memory_mcp.startup.open_postgres_runtime") as open_runtime,
        ):
            with self.assertRaises(RuntimeAdaptersUnavailableError):
                main()

        load_settings.assert_not_called()
        create_server.assert_not_called()
        provision.assert_not_called()
        open_runtime.assert_not_called()


if __name__ == "__main__":
    unittest.main()
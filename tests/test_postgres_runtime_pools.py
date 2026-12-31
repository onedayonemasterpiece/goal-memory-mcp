"""Synthetic tests for the separate Goal Memory PostgreSQL role pools.

These tests exercise only pool construction and lifecycle. They do not connect to
PostgreSQL, create roles, apply GRANTs, or prove target permissions.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import Settings
from goal_memory_mcp.errors import InvalidConfigurationError
from goal_memory_mcp.postgres import (
    PostgreSQLRuntimeDatabases,
    PostgreSQLUnavailableError,
    PsycopgGenerationBoundDatabase,
    PsycopgMigrationDatabase,
    open_postgres_migration_database,
    open_postgres_runtime_databases,
)


class SyntheticConnectionPool:
    """Captures pool construction without opening a network connection."""

    instances: list["SyntheticConnectionPool"] = []
    fail_application_name: str | None = None

    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs
        self.open_calls: list[dict[str, object]] = []
        self.closed = False
        self.opened = False
        type(self).instances.append(self)

    def open(self, *, wait: bool, timeout: float) -> None:
        self.open_calls.append({"wait": wait, "timeout": timeout})
        self.opened = True
        if (
            self.kwargs["conninfo"].endswith(
                str(type(self).fail_application_name)
            )
        ):
            raise RuntimeError("synthetic password=must-not-leak connection failure")

    def close(self) -> None:
        self.closed = True


def make_settings() -> Settings:
    return Settings.from_env(
        {
            "GOAL_MEMORY_TARGET_OWNER": "synthetic-owner",
            "GOAL_MEMORY_TARGET_ID": "synthetic-target",
            "GOAL_MEMORY_PG_SOCKET_DIR": "/run/goal-memory-test",
            "GOAL_MEMORY_PG_DATA_DIR": "/var/lib/goal-memory-test/pg",
            "GOAL_MEMORY_PG_DATABASE": "goal_memory_test",
            "GOAL_MEMORY_PG_READER_USER": "goal_memory_reader",
            "GOAL_MEMORY_PG_WRITER_USER": "goal_memory_writer",
            "GOAL_MEMORY_PG_MIGRATOR_USER": "goal_memory_migrator",
            "GOAL_MEMORY_DATABASE_GENERATION": "synthetic-db-generation",
            "GOAL_MEMORY_WRITER_GENERATION": "synthetic-writer-generation",
            "GOAL_MEMORY_PG_MAJOR_VERSION": "16",
            "GOAL_MEMORY_MIGRATIONS_DIR": "/opt/goal-memory-test/migrations",
            "GOAL_MEMORY_READER_POOL_SIZE": "3",
            "GOAL_MEMORY_WRITER_POOL_SIZE": "2",
            "GOAL_MEMORY_AUTH_ISSUER": "https://identity.example.test",
            "GOAL_MEMORY_AUTH_AUDIENCE": "https://goal-memory.example.test/mcp",
        }
    )


class PostgreSQLRuntimePoolFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        SyntheticConnectionPool.instances = []
        SyntheticConnectionPool.fail_application_name = None
        self.conninfo_calls: list[dict[str, str]] = []
        psycopg = types.ModuleType("psycopg")
        psycopg.__path__ = []  # type: ignore[attr-defined]
        conninfo = types.ModuleType("psycopg.conninfo")

        def make_conninfo(**values: str) -> str:
            self.conninfo_calls.append(dict(values))
            return "synthetic-conninfo:" + values["application_name"]

        conninfo.make_conninfo = make_conninfo  # type: ignore[attr-defined]
        rows = types.ModuleType("psycopg.rows")
        rows.dict_row = object()  # type: ignore[attr-defined]
        pool = types.ModuleType("psycopg_pool")
        pool.ConnectionPool = SyntheticConnectionPool  # type: ignore[attr-defined]
        self.modules = patch.dict(
            sys.modules,
            {
                "psycopg": psycopg,
                "psycopg.conninfo": conninfo,
                "psycopg.rows": rows,
                "psycopg_pool": pool,
            },
        )
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def test_opens_distinct_reader_and_writer_pools_with_fenced_modes(self) -> None:
        settings = make_settings()

        databases = open_postgres_runtime_databases(settings)

        self.assertIsInstance(databases, PostgreSQLRuntimeDatabases)
        self.assertIsInstance(databases.reader, PsycopgGenerationBoundDatabase)
        self.assertIsInstance(databases.writer, PsycopgGenerationBoundDatabase)
        self.assertTrue(databases.reader._read_only)
        self.assertFalse(databases.writer._read_only)
        reader_pool, writer_pool = SyntheticConnectionPool.instances
        self.assertIs(databases.reader._pool, reader_pool)
        self.assertIs(databases.writer._pool, writer_pool)
        self.assertEqual(reader_pool.kwargs["name"], "goal-memory-reader")
        self.assertEqual(writer_pool.kwargs["name"], "goal-memory-writer")
        self.assertEqual(reader_pool.kwargs["max_size"], settings.reader_pool_size)
        self.assertEqual(writer_pool.kwargs["max_size"], settings.writer_pool_size)
        self.assertEqual(reader_pool.kwargs["kwargs"]["row_factory"], self._dict_row())
        self.assertEqual(writer_pool.kwargs["kwargs"]["row_factory"], self._dict_row())
        self.assertEqual(reader_pool.open_calls, [{"wait": True, "timeout": 10.0}])
        self.assertEqual(writer_pool.open_calls, [{"wait": True, "timeout": 10.0}])
        self.assertEqual(
            self.conninfo_calls,
            [
                {
                    "host": str(settings.pg_socket_dir),
                    "dbname": settings.pg_database,
                    "application_name": "goal-memory-mcp-reader",
                    "user": "goal_memory_reader",
                },
                {
                    "host": str(settings.pg_socket_dir),
                    "dbname": settings.pg_database,
                    "application_name": "goal-memory-mcp-writer",
                    "user": "goal_memory_writer",
                },
            ],
        )
        self.assertTrue(all("password" not in call for call in self.conninfo_calls))

        databases.close()
        self.assertTrue(reader_pool.closed)
        self.assertTrue(writer_pool.closed)

    def test_rejects_same_role_before_opening_any_pool(self) -> None:
        with self.assertRaises(InvalidConfigurationError) as raised:
            open_postgres_runtime_databases(
                replace(make_settings(), pg_writer_user="goal_memory_reader")
            )

        self.assertEqual(raised.exception.setting, "GOAL_MEMORY_PG_WRITER_USER")
        self.assertEqual(SyntheticConnectionPool.instances, [])
        self.assertEqual(self.conninfo_calls, [])

    def test_rejects_blank_and_nul_role_names(self) -> None:
        for reader_user in ("", "   ", "bad\x00role"):
            with self.subTest(reader_user=reader_user):
                with self.assertRaises(InvalidConfigurationError):
                    open_postgres_runtime_databases(
                        replace(make_settings(), pg_reader_user=reader_user)
                    )
        self.assertEqual(SyntheticConnectionPool.instances, [])

    def test_writer_open_failure_closes_reader_and_redacts_driver_error(self) -> None:
        SyntheticConnectionPool.fail_application_name = "goal-memory-mcp-writer"

        with self.assertRaises(PostgreSQLUnavailableError) as raised:
            open_postgres_runtime_databases(make_settings())

        self.assertNotIn("password", raised.exception.message.lower())
        reader_pool, writer_pool = SyntheticConnectionPool.instances
        self.assertTrue(reader_pool.closed)
        self.assertTrue(writer_pool.closed)

    def test_reader_open_failure_closes_reader_and_redacts_driver_error(self) -> None:
        SyntheticConnectionPool.fail_application_name = "goal-memory-mcp-reader"

        with self.assertRaises(PostgreSQLUnavailableError) as raised:
            open_postgres_runtime_databases(make_settings())

        self.assertNotIn("password", raised.exception.message.lower())
        (reader_pool,) = SyntheticConnectionPool.instances
        self.assertEqual(len(SyntheticConnectionPool.instances), 1)
        self.assertTrue(reader_pool.closed)
        self.assertEqual(
            reader_pool.open_calls, [{"wait": True, "timeout": 10.0}]
        )

    def test_migration_pool_uses_an_explicit_trusted_role(self) -> None:
        settings = make_settings()

        database = open_postgres_migration_database(settings)

        self.assertIsInstance(database, PsycopgMigrationDatabase)
        pool = SyntheticConnectionPool.instances[0]
        self.assertEqual(pool.kwargs["name"], "goal-memory-migrations")
        self.assertEqual(pool.kwargs["max_size"], settings.writer_pool_size)
        self.assertEqual(
            self.conninfo_calls,
            [
                {
                    "host": str(settings.pg_socket_dir),
                    "dbname": settings.pg_database,
                    "application_name": "goal-memory-mcp-migrations",
                    "user": "goal_memory_migrator",
                }
            ],
        )
        self.assertNotIn("password", self.conninfo_calls[0])
        self.assertNotIn(
            self.conninfo_calls[0]["user"],
            {"goal_memory_reader", "goal_memory_writer"},
        )
        database.close()
        self.assertTrue(pool.closed)

    def test_migration_pool_rejects_reuse_of_either_serving_role(self) -> None:
        for serving_role in ("goal_memory_reader", "goal_memory_writer"):
            with self.subTest(serving_role=serving_role):
                settings = replace(make_settings(), pg_migrator_user=serving_role)
                with self.assertRaises(InvalidConfigurationError) as raised:
                    open_postgres_migration_database(settings)
                self.assertEqual(
                    raised.exception.setting, "GOAL_MEMORY_PG_MIGRATOR_USER"
                )

        self.assertEqual(SyntheticConnectionPool.instances, [])
        self.assertEqual(self.conninfo_calls, [])

    def test_migration_pool_rejects_blank_or_nul_role_before_opening(self) -> None:
        for migration_user in ("", "   ", "bad\x00role"):
            with self.subTest(migration_user=migration_user):
                with self.assertRaises(InvalidConfigurationError) as raised:
                    open_postgres_migration_database(
                        replace(make_settings(), pg_migrator_user=migration_user)
                    )
                self.assertEqual(
                    raised.exception.setting, "GOAL_MEMORY_PG_MIGRATOR_USER"
                )
        self.assertEqual(SyntheticConnectionPool.instances, [])
        self.assertEqual(self.conninfo_calls, [])

    @staticmethod
    def _dict_row() -> object:
        return sys.modules["psycopg.rows"].dict_row  # type: ignore[attr-defined]


if __name__ == "__main__":
    unittest.main()

"""Synthetic contract tests for the Psycopg migration adapter boundary."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.postgres import (
    PsycopgMigrationDatabase,
    PostgreSQLUnavailableError,
)


class FakeCursor:
    """Synthetic mapping-row cursor; it is not PostgreSQL."""

    def __init__(self) -> None:
        self.executed: list[tuple[str, tuple[object, ...]]] = []
        self.rows: list[dict[str, object]] = [
            {"version": 1, "name": "initial", "checksum": "a" * 64}
        ]

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> None:
        self.executed.append((statement, parameters))

    def fetchall(self):
        return [dict(row) for row in self.rows]

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


class FakeConnection:
    """Synthetic transaction context with observable commit/rollback."""

    def __init__(self) -> None:
        self.cursor_value = FakeCursor()
        self.commits = 0
        self.rollbacks = 0
        self.releases = 0

    @contextmanager
    def transaction(self):
        try:
            yield
        except Exception:
            self.rollbacks += 1
            raise
        else:
            self.commits += 1

    @contextmanager
    def cursor(self):
        yield self.cursor_value

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.releases += 1
        return None


class FakePool:
    """Synthetic pool; it provides no network or database persistence."""

    def __init__(self) -> None:
        self.connection_value = FakeConnection()
        self.closed = False
        self.acquisitions = 0

    @contextmanager
    def connection(self):
        self.acquisitions += 1
        with self.connection_value:
            yield self.connection_value

    def close(self) -> None:
        self.closed = True


class PsycopgMigrationDatabaseTests(unittest.TestCase):
    def test_transaction_executes_and_fetches_mapping_rows_with_parameters(self):
        pool = FakePool()
        database = PsycopgMigrationDatabase(pool)

        with database.transaction() as tx:
            tx.execute("CREATE TABLE goal_memory.items (id INT)")
            rows = tx.fetch_all(
                "SELECT version FROM goal_memory.schema_migrations WHERE version=%s",
                (1,),
            )

        self.assertEqual(rows, ({"version": 1, "name": "initial", "checksum": "a" * 64},))
        self.assertEqual(
            pool.connection_value.cursor_value.executed,
            [
                ("CREATE TABLE goal_memory.items (id INT)", ()),
                (
                    "SELECT version FROM goal_memory.schema_migrations WHERE version=%s",
                    (1,),
                ),
            ],
        )
        self.assertEqual(pool.connection_value.commits, 1)
        self.assertEqual(pool.connection_value.rollbacks, 0)
        self.assertEqual(pool.connection_value.releases, 1)
        self.assertEqual(pool.acquisitions, 1)

    def test_exception_rolls_back_and_releases_the_connection(self):
        pool = FakePool()
        database = PsycopgMigrationDatabase(pool)

        with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
            with database.transaction() as tx:
                tx.execute("CREATE TABLE goal_memory.partial (id INT)")
                raise RuntimeError("synthetic failure")

        self.assertEqual(pool.connection_value.commits, 0)
        self.assertEqual(pool.connection_value.rollbacks, 1)
        self.assertEqual(pool.connection_value.releases, 1)

    def test_non_mapping_rows_fail_inside_the_transaction(self):
        pool = FakePool()
        pool.connection_value.cursor_value.fetchall = lambda: ["unexpected row"]
        database = PsycopgMigrationDatabase(pool)

        with self.assertRaisesRegex(TypeError, "mapping rows"):
            with database.transaction() as tx:
                tx.fetch_all("SELECT 1")

        self.assertEqual(pool.connection_value.commits, 0)
        self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_close_releases_the_owned_pool(self):
        pool = FakePool()
        PsycopgMigrationDatabase(pool).close()
        self.assertTrue(pool.closed)

    def test_driver_absence_is_a_sanitized_runtime_error(self):
        error = PostgreSQLUnavailableError()
        self.assertEqual(error.code, "postgres_unavailable")
        self.assertNotIn("password", error.message.lower())


if __name__ == "__main__":
    unittest.main()

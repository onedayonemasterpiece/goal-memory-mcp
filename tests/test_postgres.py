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
from goal_memory_mcp.config import Settings
from goal_memory_mcp.postgres import (
    RuntimeIdentity,
    RuntimeIdentityMismatchError,
    initialize_or_verify_runtime_identity,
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




class FakeIdentityDatabase:
    """Synthetic transaction store; it is not PostgreSQL."""

    def __init__(self, rows=None) -> None:
        self.identity_rows = [dict(row) for row in (rows or [])]
        self.commits = 0
        self.rollbacks = 0

    @contextmanager
    def transaction(self):
        before = [dict(row) for row in self.identity_rows]
        tx = FakeIdentityTransaction(self)
        try:
            yield tx
        except Exception:
            self.identity_rows = before
            self.rollbacks += 1
            raise
        else:
            self.commits += 1


class FakeIdentityTransaction:
    """Models only INSERT ... ON CONFLICT DO NOTHING and a bounded SELECT."""

    def __init__(self, database: FakeIdentityDatabase) -> None:
        self.database = database
        self.executed: list[tuple[str, tuple[object, ...]]] = []

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        self.executed.append((statement, parameters))
        if "INSERT INTO goal_memory.runtime_identity" not in statement:
            raise AssertionError("unexpected synthetic SQL")
        if not self.database.identity_rows:
            self.database.identity_rows.append(
                {
                    "singleton": True,
                    "target_owner": parameters[0],
                    "target_id": parameters[1],
                    "database_generation": parameters[2],
                    "writer_generation": parameters[3],
                }
            )

    def fetch_all(self, statement: str, parameters: tuple[object, ...] = ()):
        if "FROM goal_memory.runtime_identity" not in statement:
            raise AssertionError("unexpected synthetic SQL")
        return [dict(row) for row in self.database.identity_rows]


def synthetic_settings() -> Settings:
    return Settings(
        target_owner="owner-a",
        target_id="goal-memory-target",
        pg_socket_dir=Path("/run/goal-memory/postgres"),
        pg_data_dir=Path("/var/lib/goal-memory/postgres"),
        pg_database="goal_memory",
        database_generation="db-generation-1",
        writer_generation="writer-generation-1",
        pg_major_version=17,
        migrations_dir=Path("/opt/goal-memory/migrations"),
        reader_pool_size=1,
        writer_pool_size=1,
        auth_issuer="https://issuer.example",
        auth_audience="https://goal-memory.example",
    )


class RuntimeIdentityProvisioningTests(unittest.TestCase):
    def test_empty_database_identity_is_seeded_and_read_back_in_one_transaction(
        self,
    ):
        database = FakeIdentityDatabase()

        with database.transaction() as tx:
            identity = initialize_or_verify_runtime_identity(tx, synthetic_settings())

        self.assertEqual(
            identity,
            RuntimeIdentity(
                target_owner="owner-a",
                target_id="goal-memory-target",
                database_generation="db-generation-1",
                writer_generation="writer-generation-1",
            ),
        )
        self.assertEqual(len(database.identity_rows), 1)
        self.assertEqual(database.commits, 1)
        self.assertEqual(database.rollbacks, 0)

    def test_matching_identity_is_idempotent_and_never_uses_update(self):
        database = FakeIdentityDatabase()

        with database.transaction() as tx:
            initialize_or_verify_runtime_identity(tx, synthetic_settings())
        original = [dict(row) for row in database.identity_rows]

        with database.transaction() as tx:
            identity = initialize_or_verify_runtime_identity(tx, synthetic_settings())

        self.assertEqual(database.identity_rows, original)
        self.assertEqual(identity.target_id, "goal-memory-target")
        self.assertEqual(database.commits, 2)
        insert_sql = tx.executed[0][0].upper()
        self.assertIn("ON CONFLICT (SINGLETON) DO NOTHING", insert_sql)
        self.assertNotIn("UPDATE", insert_sql)

    def test_conflicting_identity_is_not_overwritten_and_transaction_rolls_back(
        self,
    ):
        existing = {
            "singleton": True,
            "target_owner": "owner-a",
            "target_id": "different-target",
            "database_generation": "db-generation-1",
            "writer_generation": "writer-generation-1",
        }
        database = FakeIdentityDatabase([existing])

        with self.assertRaises(RuntimeIdentityMismatchError):
            with database.transaction() as tx:
                initialize_or_verify_runtime_identity(tx, synthetic_settings())

        self.assertEqual(database.identity_rows, [existing])
        self.assertEqual(database.commits, 0)
        self.assertEqual(database.rollbacks, 1)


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

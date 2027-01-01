"""Synthetic contract tests for the Psycopg migration adapter boundary."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.postgres import (
    PsycopgGenerationBoundDatabase,
    PsycopgMigrationDatabase,
    PostgreSQLLoginRoleMismatchError,
    PostgreSQLSchemaNotReadyError,
    PostgreSQLServingRolePolicyError,
    PostgreSQLUnavailableError,
    PostgreSQLIndexCatalogInvalidError,
)
from goal_memory_mcp.config import Settings
from goal_memory_mcp.postgres import (
    RuntimeIdentity,
    RuntimeIdentityMismatchError,
    PostgreSQLTargetMismatchError,
    grant_runtime_data_directory_access,
    initialize_or_verify_runtime_identity,
)
from goal_memory_mcp.migrations import MigrationDriftError


class FakeCursor:
    """Synthetic mapping-row cursor; it is not PostgreSQL."""

    def __init__(self) -> None:
        self.executed: list[tuple[str, tuple[object, ...]]] = []
        self.rows: list[dict[str, object]] = [
            {"version": 1, "name": "initial", "checksum": "a" * 64}
        ]
        self.current_statement = ""
        self.session_user = "goal_memory_migrator"
        self.current_user = "goal_memory_migrator"

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> None:
        self.executed.append((statement, parameters))
        self.current_statement = statement

    def fetchall(self):
        if "session_user" in self.current_statement:
            return [
                {
                    "session_user": self.session_user,
                    "current_user": self.current_user,
                }
            ]
        return [dict(row) for row in self.rows]

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


class ScriptedAttestationCursor(FakeCursor):
    """Synthetic query responses for one runtime-attestation transaction."""

    def __init__(self, server_facts, identity_rows, migration_rows, index_rows=None) -> None:
        super().__init__()
        self.server_facts = [dict(server_facts)]
        self.identity_rows = [dict(row) for row in identity_rows]
        self.migration_rows = [dict(row) for row in migration_rows]
        index_names = (
            "memory_source_refs_identity_uidx",
            "memory_entries_principal_scope_created_idx",
            "memory_entries_project_goal_created_idx",
            "memory_entries_role_keys_gin_idx",
            "memory_entries_content_fts_gin_idx",
            "memory_source_refs_lookup_idx",
            "projects_tenant_idx",
            "tenant_memberships_tenant_state_idx",
            "project_memberships_project_state_idx",
            "domain_events_entity_revision_idx",
        )
        self.index_rows = [
            dict(row)
            for row in (
                index_rows
                if index_rows is not None
                else [
                    {
                        "index_name": name,
                        "indisvalid": True,
                        "indisready": True,
                        "indislive": True,
                    }
                    for name in index_names
                ]
            )
        ]
        self.current_statement = ""

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> None:
        super().execute(statement, parameters)
        self.current_statement = statement

    def fetchall(self):
        if "current_database()" in self.current_statement:
            return [dict(row) for row in self.server_facts]
        if "session_user" in self.current_statement:
            return [dict(row) for row in self.server_facts]
        if "FROM goal_memory.runtime_identity" in self.current_statement:
            return [dict(row) for row in self.identity_rows]
        if "FROM goal_memory.schema_migrations" in self.current_statement:
            return [dict(row) for row in self.migration_rows]
        if "FROM pg_catalog.pg_index" in self.current_statement:
            return [dict(row) for row in self.index_rows]
        raise AssertionError("unexpected synthetic SQL fetch")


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
        pg_reader_user="goal_memory_reader",
        pg_writer_user="goal_memory_writer",
        pg_migrator_user="goal_memory_migrator",
        database_generation="db-generation-1",
        writer_generation="writer-generation-1",
        pg_major_version=17,
        migrations_dir=Path("/opt/goal-memory/migrations"),
        reader_pool_size=1,
        writer_pool_size=1,
        auth_issuer="https://issuer.example",
        auth_audience="https://goal-memory.example",
    )


class FakeServingRoleGrantTransaction:
    """Synthetic target-role catalog and privilege readback; never PostgreSQL."""

    def __init__(
        self,
        roles,
        *,
        schema_create: bool = False,
        function_execute: bool = True,
    ) -> None:
        self.roles = [dict(role) for role in roles]
        self.schema_create = schema_create
        self.function_execute = function_execute
        self.executed: list[tuple[str, tuple[object, ...]]] = []
        self.fetches: list[tuple[str, tuple[object, ...]]] = []

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        self.executed.append((statement, parameters))

    def fetch_all(self, statement: str, parameters: tuple[object, ...] = ()):
        self.fetches.append((statement, parameters))
        if "has_schema_usage" in statement:
            return [
                {
                    "rolname": role["rolname"],
                    "has_schema_usage": True,
                    "has_schema_create": self.schema_create,
                    "has_function_execute": self.function_execute,
                }
                for role in self.roles
            ]
        return [dict(role) for role in self.roles]


def safe_serving_role(name: str) -> dict[str, object]:
    """Return one synthetic least-privilege login-role catalog row."""
    return {
        "rolname": name,
        "rolcanlogin": True,
        "rolsuper": False,
        "rolcreatedb": False,
        "rolcreaterole": False,
        "rolreplication": False,
        "rolbypassrls": False,
        "has_pg_read_all_settings": False,
        "has_pg_monitor": False,
        "has_attestation_owner": False,
    }


class RuntimeDataDirectoryAccessGrantTests(unittest.TestCase):
    def test_grants_only_schema_usage_and_fixed_function_to_verified_roles(self):
        settings = replace(
            synthetic_settings(),
            pg_reader_user='reader"role',
            pg_writer_user="writer space",
        )
        tx = FakeServingRoleGrantTransaction(
            [
                safe_serving_role(settings.pg_reader_user),
                safe_serving_role(settings.pg_writer_user),
            ]
        )

        grant_runtime_data_directory_access(tx, settings)

        identifiers = '"reader""role", "writer space"'
        statements = [statement for statement, _ in tx.executed]
        self.assertEqual(
            statements,
            [
                f"GRANT USAGE ON SCHEMA goal_memory TO {identifiers}",
                "GRANT goal_memory_attestation_owner TO CURRENT_USER "
                "WITH INHERIT FALSE, SET TRUE",
                "SET ROLE goal_memory_attestation_owner",
                "GRANT EXECUTE ON FUNCTION goal_memory.runtime_data_directory() "
                f"TO {identifiers}",
                "RESET ROLE",
                "REVOKE goal_memory_attestation_owner FROM CURRENT_USER",
            ],
        )
        self.assertEqual(len(tx.fetches), 2)
        self.assertEqual(
            tx.fetches[0][1],
            (["reader\"role", "writer space"],),
        )
        self.assertEqual(
            tx.fetches[1][1],
            (["reader\"role", "writer space"],),
        )

    def test_rejects_overprivileged_serving_role_before_any_grant(self):
        reader = safe_serving_role("goal_memory_reader")
        writer = safe_serving_role("goal_memory_writer")
        writer["rolcreaterole"] = True
        tx = FakeServingRoleGrantTransaction([reader, writer])

        with self.assertRaises(PostgreSQLServingRolePolicyError):
            grant_runtime_data_directory_access(tx, synthetic_settings())

        self.assertEqual(tx.executed, [])
        self.assertEqual(len(tx.fetches), 1)

    def test_rejects_missing_serving_role_before_any_grant(self):
        tx = FakeServingRoleGrantTransaction(
            [safe_serving_role("goal_memory_reader")]
        )

        with self.assertRaises(PostgreSQLServingRolePolicyError):
            grant_runtime_data_directory_access(tx, synthetic_settings())

        self.assertEqual(tx.executed, [])
        self.assertEqual(len(tx.fetches), 1)


    def test_rejects_serving_role_with_schema_create_after_grant_readback(self):
        tx = FakeServingRoleGrantTransaction(
            [
                safe_serving_role("goal_memory_reader"),
                safe_serving_role("goal_memory_writer"),
            ],
            schema_create=True,
        )

        with self.assertRaises(PostgreSQLServingRolePolicyError):
            grant_runtime_data_directory_access(tx, synthetic_settings())

        self.assertEqual(len(tx.fetches), 2)
        self.assertIn("GRANT EXECUTE ON FUNCTION", tx.executed[3][0])

    def test_rejects_missing_function_execute_after_grant_readback(self):
        tx = FakeServingRoleGrantTransaction(
            [
                safe_serving_role("goal_memory_reader"),
                safe_serving_role("goal_memory_writer"),
            ],
            function_execute=False,
        )

        with self.assertRaises(PostgreSQLServingRolePolicyError):
            grant_runtime_data_directory_access(tx, synthetic_settings())

        self.assertEqual(len(tx.fetches), 2)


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
        database = PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator")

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
                (
                    "\nSELECT session_user::text AS session_user,\n       current_user::text AS current_user\n",
                    (),
                ),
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
        database = PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator")

        with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
            with database.transaction() as tx:
                tx.execute("CREATE TABLE goal_memory.partial (id INT)")
                raise RuntimeError("synthetic failure")

        self.assertEqual(pool.connection_value.commits, 0)
        self.assertEqual(pool.connection_value.rollbacks, 1)
        self.assertEqual(pool.connection_value.releases, 1)

    def test_non_mapping_rows_fail_inside_the_transaction(self):
        pool = FakePool()
        cursor = pool.connection_value.cursor_value
        cursor.fetchall = lambda: (
            [{"session_user": "goal_memory_migrator", "current_user": "goal_memory_migrator"}]
            if "session_user" in cursor.current_statement
            else ["unexpected row"]
        )
        database = PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator")

        with self.assertRaisesRegex(TypeError, "mapping rows"):
            with database.transaction() as tx:
                tx.fetch_all("SELECT 1")

        self.assertEqual(pool.connection_value.commits, 0)
        self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_migration_transaction_refuses_a_misconfigured_login_before_sql(self):
        pool = FakePool()
        pool.connection_value.cursor_value.session_user = "goal_memory_writer"
        pool.connection_value.cursor_value.current_user = "goal_memory_writer"
        database = PsycopgMigrationDatabase(
            pool, expected_login_role="goal_memory_migrator"
        )

        with self.assertRaises(PostgreSQLLoginRoleMismatchError):
            with database.transaction() as tx:
                tx.execute("CREATE TABLE goal_memory.must_not_exist (id INT)")

        executed = pool.connection_value.cursor_value.executed
        self.assertEqual(len(executed), 1)
        self.assertIn("session_user", executed[0][0])
        self.assertEqual(pool.connection_value.commits, 0)
        self.assertEqual(pool.connection_value.rollbacks, 1)
        self.assertEqual(pool.connection_value.releases, 1)

    def test_close_releases_the_owned_pool(self):
        pool = FakePool()
        PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator").close()
        self.assertTrue(pool.closed)

    def test_driver_absence_is_a_sanitized_runtime_error(self):
        error = PostgreSQLUnavailableError()
        self.assertEqual(error.code, "postgres_unavailable")
        self.assertNotIn("password", error.message.lower())


class PostgreSQLRuntimeAttestationTests(unittest.TestCase):
    @contextmanager
    def runtime_fixture(
        self,
        *,
        server_overrides=None,
        identity_overrides=None,
        migration_checksum_override=None,
        partial_frontier=False,
        login_role=None,
        index_rows=None,
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            data_directory = root / "pgdata"
            data_directory.mkdir()
            migration_dir = root / "migrations"
            migration_dir.mkdir()
            first_sql = "CREATE TABLE goal_memory.runtime_identity (singleton BOOLEAN PRIMARY KEY);\n"
            first_bytes = first_sql.encode("utf-8")
            (migration_dir / "0001_runtime_identity.sql").write_bytes(first_bytes)
            migration_rows = [
                {
                    "version": 1,
                    "name": "runtime_identity",
                    "checksum": migration_checksum_override
                    or hashlib.sha256(first_bytes).hexdigest(),
                }
            ]
            if partial_frontier:
                second_sql = "CREATE TABLE goal_memory.extra (id BIGINT);\n"
                (migration_dir / "0002_extra.sql").write_text(
                    second_sql, encoding="utf-8"
                )

            settings = replace(
                synthetic_settings(),
                pg_data_dir=data_directory,
                migrations_dir=migration_dir,
            )
            expected_login_role = login_role or settings.pg_migrator_user
            server_facts = {
                "session_user": expected_login_role,
                "current_user": expected_login_role,
                "database_name": settings.pg_database,
                "data_directory": str(data_directory),
                "server_version_num": "170002",
            }
            server_facts.update(server_overrides or {})
            identity = {
                "singleton": True,
                "target_owner": settings.target_owner,
                "target_id": settings.target_id,
                "database_generation": settings.database_generation,
                "writer_generation": settings.writer_generation,
            }
            identity.update(identity_overrides or {})
            pool = FakePool()
            pool.connection_value.cursor_value = ScriptedAttestationCursor(
                server_facts,
                [identity],
                migration_rows,
                index_rows=index_rows,
            )
            yield settings, pool

    def test_attestation_uses_one_read_only_repeatable_read_transaction(self):
        with self.runtime_fixture() as (settings, pool):
            result = PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator").read_runtime_attestation(settings)

            self.assertEqual(result.database_name, settings.pg_database)
            self.assertEqual(result.data_directory, settings.pg_data_dir.resolve())
            self.assertEqual(result.postgres_major_version, 17)
            self.assertEqual(result.runtime_identity.target_id, settings.target_id)
            self.assertTrue(result.schema_ready)

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(
                executed[0],
                (
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",
                    (),
                ),
            )
            self.assertEqual(len(executed), 4)
            self.assertIn("session_user::text AS session_user", executed[1][0])
            self.assertIn("current_user::text AS current_user", executed[1][0])
            self.assertIn("current_database()", executed[1][0])
            self.assertIn("goal_memory.runtime_data_directory()", executed[1][0])
            self.assertNotIn("current_setting('data_directory')", executed[1][0])
            self.assertIn("FROM goal_memory.runtime_identity", executed[2][0])
            self.assertIn("FROM goal_memory.schema_migrations", executed[3][0])
            self.assertEqual(pool.acquisitions, 1)
            self.assertEqual(pool.connection_value.commits, 1)
            self.assertEqual(pool.connection_value.rollbacks, 0)
            self.assertEqual(pool.connection_value.releases, 1)

    def test_login_or_effective_role_mismatch_fails_closed_before_identity_read(self):
        cases = (
            {"session_user": "wrong_login", "current_user": "wrong_login"},
            {"session_user": "goal_memory_migrator", "current_user": "SET_ROLE"},
        )
        for overrides in cases:
            with self.subTest(overrides=overrides):
                with self.runtime_fixture(server_overrides=overrides) as (
                    settings,
                    pool,
                ):
                    database = PsycopgMigrationDatabase(
                        pool, expected_login_role=settings.pg_migrator_user
                    )
                    with self.assertRaises(PostgreSQLLoginRoleMismatchError):
                        database.read_runtime_attestation(settings)

                    executed = pool.connection_value.cursor_value.executed
                    self.assertEqual(len(executed), 2)
                    self.assertIn("current_database()", executed[1][0])
                    self.assertFalse(
                        any("FROM goal_memory.runtime_identity" in sql for sql, _ in executed)
                    )
                    self.assertEqual(pool.connection_value.commits, 0)
                    self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_server_database_directory_and_major_mismatches_fail_closed(self):
        cases = (
            {"database_name": "other_database"},
            {"data_directory": "/var/lib/other-cluster"},
            {"server_version_num": "160003"},
        )
        for overrides in cases:
            with self.subTest(overrides=overrides):
                with self.runtime_fixture(server_overrides=overrides) as (
                    settings,
                    pool,
                ):
                    with self.assertRaises(PostgreSQLTargetMismatchError):
                        PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator").read_runtime_attestation(
                            settings
                        )

                    executed = pool.connection_value.cursor_value.executed
                    self.assertEqual(len(executed), 2)
                    self.assertIn("current_database()", executed[1][0])
                    self.assertEqual(pool.connection_value.commits, 0)
                    self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_runtime_identity_mismatch_rolls_back_the_attestation(self):
        with self.runtime_fixture(
            identity_overrides={"writer_generation": "stale-writer"}
        ) as (settings, pool):
            with self.assertRaises(RuntimeIdentityMismatchError):
                PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator").read_runtime_attestation(settings)

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(len(executed), 3)
            self.assertIn("FROM goal_memory.runtime_identity", executed[2][0])
            self.assertEqual(pool.connection_value.commits, 0)
            self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_migration_checksum_drift_rolls_back_the_attestation(self):
        with self.runtime_fixture(
            migration_checksum_override="0" * 64
        ) as (settings, pool):
            with self.assertRaises(MigrationDriftError):
                PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator").read_runtime_attestation(settings)

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(len(executed), 4)
            self.assertIn("FROM goal_memory.schema_migrations", executed[3][0])
            self.assertEqual(pool.connection_value.commits, 0)
            self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_valid_partial_migration_prefix_is_not_schema_ready(self):
        with self.runtime_fixture(partial_frontier=True) as (settings, pool):
            result = PsycopgMigrationDatabase(pool, expected_login_role="goal_memory_migrator").read_runtime_attestation(settings)

            self.assertEqual(result.migration_frontier.current_version, 1)
            self.assertEqual(result.migration_frontier.expected_version, 2)
            self.assertFalse(result.schema_ready)
            self.assertEqual(pool.connection_value.commits, 1)
            self.assertEqual(pool.connection_value.rollbacks, 0)


    def test_generation_bound_writer_attests_before_yield_in_same_transaction(self):
        with self.runtime_fixture(login_role="goal_memory_writer") as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=False)
            statement = "INSERT INTO goal_memory.sample (id) VALUES (%s)"
            with database.transaction() as tx:
                tx.execute(statement, (7,))

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(
                executed[0], ("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ", ())
            )
            self.assertIn("current_database()", executed[1][0])
            self.assertIn("FROM goal_memory.runtime_identity", executed[2][0])
            self.assertIn("FROM goal_memory.schema_migrations", executed[3][0])
            self.assertEqual(executed[4], (statement, (7,)))
            self.assertEqual(pool.connection_value.commits, 1)
            self.assertEqual(pool.connection_value.rollbacks, 0)
            self.assertEqual(pool.connection_value.releases, 1)

    def test_generation_bound_writer_rejects_reader_login_before_application_sql(self):
        with self.runtime_fixture(login_role="goal_memory_reader") as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=False)

            with self.assertRaises(PostgreSQLLoginRoleMismatchError):
                with database.transaction() as tx:
                    tx.execute("INSERT INTO goal_memory.sample (id) VALUES (9)")

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(len(executed), 2)
            self.assertFalse(
                any("INSERT INTO goal_memory.sample" in sql for sql, _ in executed)
            )
            self.assertEqual(pool.connection_value.commits, 0)
            self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_generation_bound_reader_keeps_transaction_read_only(self):
        with self.runtime_fixture(login_role="goal_memory_reader") as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=True)
            with database.transaction() as tx:
                tx.execute("SELECT 1")

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(
                executed[0],
                (
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",
                    (),
                ),
            )
            self.assertEqual(executed[4], ("SELECT 1", ()))
            self.assertEqual(pool.connection_value.commits, 1)

    def test_generation_mismatch_never_yields_writer_transaction(self):
        with self.runtime_fixture(
            identity_overrides={"writer_generation": "stale-writer"},
            login_role="goal_memory_writer",
        ) as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=False)
            with self.assertRaises(RuntimeIdentityMismatchError):
                with database.transaction() as tx:
                    tx.execute("DELETE FROM goal_memory.sample")

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(len(executed), 3)
            self.assertFalse(any("DELETE FROM" in sql for sql, _ in executed))
            self.assertEqual(pool.connection_value.commits, 0)
            self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_incomplete_schema_never_yields_reader_transaction(self):
        with self.runtime_fixture(
            partial_frontier=True, login_role="goal_memory_reader"
        ) as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=True)
            with self.assertRaises(PostgreSQLSchemaNotReadyError):
                with database.transaction() as tx:
                    tx.execute("SELECT 1")

            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(len(executed), 4)
            self.assertFalse(any(sql == "SELECT 1" for sql, _ in executed))
            self.assertEqual(pool.connection_value.commits, 0)
            self.assertEqual(pool.connection_value.rollbacks, 1)

    def test_generation_bound_pool_attestation_is_read_only_even_for_writer(self):
        with self.runtime_fixture(login_role="goal_memory_writer") as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=False)

            attestation = database.read_runtime_attestation()

            self.assertEqual(attestation.database_name, settings.pg_database)
            self.assertEqual(attestation.runtime_identity.target_id, settings.target_id)
            self.assertTrue(attestation.schema_ready)
            self.assertTrue(attestation.required_indexes_ready)
            executed = pool.connection_value.cursor_value.executed
            self.assertEqual(
                executed[0],
                (
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",
                    (),
                ),
            )
            self.assertEqual(len(executed), 5)
            self.assertTrue(any("pg_catalog.pg_index" in sql for sql, _ in executed))
            self.assertEqual(pool.acquisitions, 1)
            self.assertEqual(pool.connection_value.commits, 1)
            self.assertEqual(pool.connection_value.rollbacks, 0)
            self.assertEqual(pool.connection_value.releases, 1)

    def test_generation_bound_attestation_reports_partial_frontier_without_accepting_it(
        self,
    ):
        with self.runtime_fixture(
            partial_frontier=True, login_role="goal_memory_reader"
        ) as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=True)

            attestation = database.read_runtime_attestation()

            self.assertEqual(attestation.migration_frontier.current_version, 1)
            self.assertEqual(attestation.migration_frontier.expected_version, 2)
            self.assertFalse(attestation.schema_ready)
            self.assertIsNone(attestation.required_indexes_ready)
            executed = pool.connection_value.cursor_value.executed
            self.assertFalse(any("pg_catalog.pg_index" in sql for sql, _ in executed))
            self.assertEqual(pool.connection_value.commits, 1)
            self.assertEqual(pool.connection_value.rollbacks, 0)

    def test_missing_required_schema_index_is_not_ready(self):
        with self.runtime_fixture(
            login_role="goal_memory_reader", index_rows=[
                {
                    "index_name": "memory_source_refs_identity_uidx",
                    "indisvalid": True,
                    "indisready": True,
                    "indislive": True,
                }
            ]
        ) as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=True)

            attestation = database.read_runtime_attestation()

            self.assertFalse(attestation.required_indexes_ready)
            self.assertTrue(attestation.schema_ready)

    def test_invalid_or_unready_index_is_not_ready(self):
        for flag in ("indisvalid", "indisready", "indislive"):
            with self.subTest(flag=flag):
                with self.runtime_fixture(login_role="goal_memory_reader") as (settings, pool):
                    cursor = pool.connection_value.cursor_value
                    cursor.index_rows[0][flag] = False
                    database = PsycopgGenerationBoundDatabase(pool, settings, read_only=True)

                    attestation = database.read_runtime_attestation()

                    self.assertFalse(attestation.required_indexes_ready)

    def test_malformed_index_catalog_row_is_sanitized(self):
        with self.runtime_fixture(login_role="goal_memory_reader") as (settings, pool):
            pool.connection_value.cursor_value.index_rows[0]["indisvalid"] = "true"
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=True)

            with self.assertRaises(PostgreSQLIndexCatalogInvalidError) as raised:
                database.read_runtime_attestation()

            self.assertNotIn("true", str(raised.exception))

    def test_generation_bound_attestation_mismatch_rolls_back(self):
        with self.runtime_fixture(
            identity_overrides={"writer_generation": "stale-writer"},
            login_role="goal_memory_writer",
        ) as (settings, pool):
            database = PsycopgGenerationBoundDatabase(pool, settings, read_only=False)

            with self.assertRaises(RuntimeIdentityMismatchError):
                database.read_runtime_attestation()

            self.assertEqual(pool.connection_value.commits, 0)
            self.assertEqual(pool.connection_value.rollbacks, 1)
            self.assertEqual(pool.connection_value.releases, 1)


if __name__ == "__main__":
    unittest.main()

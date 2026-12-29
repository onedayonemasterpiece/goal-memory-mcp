"""Psycopg-backed transaction adapter for Goal Memory-owned PostgreSQL."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .config import Settings
from .errors import GoalMemoryError
from .migrations import (
    MigrationFrontier,
    MigrationTransaction,
    read_migration_frontier,
)


_RUNTIME_IDENTITY_INSERT_SQL = """
INSERT INTO goal_memory.runtime_identity (
    singleton, target_owner, target_id, database_generation, writer_generation
)
VALUES (TRUE, %s, %s, %s, %s)
ON CONFLICT (singleton) DO NOTHING
"""
_RUNTIME_IDENTITY_READ_SQL = """
SELECT singleton, target_owner, target_id, database_generation, writer_generation
FROM goal_memory.runtime_identity
"""
_RUNTIME_SERVER_FACTS_SQL = """
SELECT current_database() AS database_name,
       current_setting('data_directory') AS data_directory,
       current_setting('server_version_num') AS server_version_num
"""
_READ_ONLY_REPEATABLE_READ_SQL = (
    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
)


class RuntimeIdentityMismatchError(GoalMemoryError):
    """The Goal Memory database identity is missing, malformed or conflicting."""

    code = "runtime_identity_mismatch"

    def __init__(self) -> None:
        super().__init__(
            "The Goal Memory PostgreSQL runtime identity does not match its trusted configuration."
        )


@dataclass(frozen=True)
class RuntimeIdentity:
    """Database-owned identity returned after a successful seed/readback."""

    target_owner: str
    target_id: str
    database_generation: str
    writer_generation: str


def read_runtime_identity(
    tx: MigrationTransaction, settings: Settings
) -> RuntimeIdentity:
    """Read the protected singleton identity without mutating it."""
    rows = tx.fetch_all(_RUNTIME_IDENTITY_READ_SQL)
    if len(rows) != 1:
        raise RuntimeIdentityMismatchError()

    row = rows[0]
    if row.get("singleton") is not True:
        raise RuntimeIdentityMismatchError()
    target_owner = row.get("target_owner")
    target_id = row.get("target_id")
    database_generation = row.get("database_generation")
    writer_generation = row.get("writer_generation")
    if (
        not isinstance(target_owner, str)
        or not target_owner.strip()
        or target_owner != settings.target_owner
        or not isinstance(target_id, str)
        or not target_id.strip()
        or target_id != settings.target_id
        or not isinstance(database_generation, str)
        or not database_generation.strip()
        or database_generation != settings.database_generation
        or not isinstance(writer_generation, str)
        or not writer_generation.strip()
        or writer_generation != settings.writer_generation
    ):
        raise RuntimeIdentityMismatchError()

    return RuntimeIdentity(
        target_owner=target_owner,
        target_id=target_id,
        database_generation=database_generation,
        writer_generation=writer_generation,
    )


def initialize_or_verify_runtime_identity(
    tx: MigrationTransaction, settings: Settings
) -> RuntimeIdentity:
    """Seed an empty identity once, or verify its exact readback.

    Call only from the trusted Goal Memory provisioning path, inside one
    transaction opened with the owner-authorized database identity. Ordinary
    application startup must call read_runtime_identity(), never this seeding
    helper. ON CONFLICT performs no update; a mismatch raises and rolls back.
    """
    expected = (
        settings.target_owner,
        settings.target_id,
        settings.database_generation,
        settings.writer_generation,
    )
    tx.execute(_RUNTIME_IDENTITY_INSERT_SQL, expected)
    return read_runtime_identity(tx, settings)


class PostgreSQLTargetMismatchError(GoalMemoryError):
    """The connected PostgreSQL server is not the configured Goal Memory target."""

    code = "postgres_target_mismatch"

    def __init__(self) -> None:
        super().__init__(
            "The connected PostgreSQL server does not match the configured Goal Memory target."
        )


@dataclass(frozen=True)
class PostgreSQLRuntimeAttestation:
    """Server and Goal Memory schema facts observed from one transaction snapshot."""

    database_name: str
    data_directory: Path
    postgres_major_version: int
    runtime_identity: RuntimeIdentity
    migration_frontier: MigrationFrontier

    @property
    def schema_ready(self) -> bool:
        return self.migration_frontier.complete


def attest_postgres_runtime(
    tx: MigrationTransaction, settings: Settings
) -> PostgreSQLRuntimeAttestation:
    """Read server identity, protected generation and schema from one stable snapshot.

    READ COMMITTED gives each SELECT its own snapshot even inside a transaction.
    The first statement therefore fixes REPEATABLE READ and READ ONLY before
    any observations are taken.
    """
    tx.execute(_READ_ONLY_REPEATABLE_READ_SQL)
    rows = tx.fetch_all(_RUNTIME_SERVER_FACTS_SQL)
    if len(rows) != 1:
        raise PostgreSQLTargetMismatchError()

    database_name = rows[0].get("database_name")
    data_directory = rows[0].get("data_directory")
    server_version_num = rows[0].get("server_version_num")
    if (
        not isinstance(database_name, str)
        or not database_name.strip()
        or not isinstance(data_directory, str)
        or not data_directory.strip()
        or not isinstance(server_version_num, str)
        or not server_version_num.isdecimal()
    ):
        raise PostgreSQLTargetMismatchError()

    version_number = int(server_version_num, 10)
    if version_number < 100000:
        raise PostgreSQLTargetMismatchError()
    postgres_major_version = version_number // 10000

    try:
        configured_data_directory = Path(data_directory)
        if (
            not configured_data_directory.is_absolute()
            or not settings.pg_data_dir.is_absolute()
        ):
            raise ValueError("PostgreSQL data directory must be absolute")
        actual_data_directory = configured_data_directory.resolve(strict=False)
        expected_data_directory = settings.pg_data_dir.resolve(strict=False)
    except (OSError, RuntimeError, ValueError):
        raise PostgreSQLTargetMismatchError() from None

    if (
        not actual_data_directory.is_absolute()
        or database_name != settings.pg_database
        or actual_data_directory != expected_data_directory
        or postgres_major_version != settings.pg_major_version
    ):
        raise PostgreSQLTargetMismatchError()

    identity = read_runtime_identity(tx, settings)
    frontier = read_migration_frontier(tx, settings.migrations_dir)
    return PostgreSQLRuntimeAttestation(
        database_name=database_name,
        data_directory=actual_data_directory,
        postgres_major_version=postgres_major_version,
        runtime_identity=identity,
        migration_frontier=frontier,
    )

class PostgreSQLUnavailableError(GoalMemoryError):
    """The configured Goal Memory PostgreSQL endpoint cannot be opened."""

    code = "postgres_unavailable"

    def __init__(self) -> None:
        super().__init__(
            "The configured Goal Memory PostgreSQL database is unavailable."
        )


class _Cursor(Protocol):
    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> object: ...

    def fetchall(self) -> Sequence[Mapping[str, object]]: ...

    def __enter__(self) -> "_Cursor": ...

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> object: ...


class _Connection(Protocol):
    def transaction(self) -> AbstractContextManager[object]: ...

    def cursor(self) -> AbstractContextManager[_Cursor]: ...


class _ConnectionPool(Protocol):
    def connection(self) -> AbstractContextManager[_Connection]: ...

    def close(self) -> None: ...


class PsycopgMigrationTransaction(MigrationTransaction):
    """Execute migration SQL through one cursor in the caller's transaction."""

    def __init__(self, cursor: _Cursor) -> None:
        self._cursor = cursor

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> None:
        self._cursor.execute(statement, parameters)

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> Sequence[Mapping[str, object]]:
        self._cursor.execute(statement, parameters)
        rows = self._cursor.fetchall()
        if not all(isinstance(row, Mapping) for row in rows):
            raise TypeError("PostgreSQL cursor did not return mapping rows.")
        return tuple(dict(row) for row in rows)


class PsycopgMigrationDatabase:
    """Pool adapter for the existing MigrationDatabase transaction port.

    The pool is connected to the configured local PostgreSQL Unix socket and
    database. Authentication is delegated to the target service account and
    PostgreSQL's configured local authentication; tool arguments never select
    a database or supply credentials. Migrations use the writer pool only.
    The deployment owner remains responsible for pinning this pool to the
    configured database and writer generation before injecting it.
    """

    def __init__(self, pool: _ConnectionPool) -> None:
        self._pool = pool

    @contextmanager
    def transaction(self):
        """Commit on success and roll back on every exception."""
        with self._pool.connection() as connection:
            with connection.transaction():
                with connection.cursor() as cursor:
                    yield PsycopgMigrationTransaction(cursor)

    def read_runtime_attestation(
        self, settings: Settings
    ) -> PostgreSQLRuntimeAttestation:
        """Attest the target and schema over one read-only pool transaction."""
        with self.transaction() as tx:
            return attest_postgres_runtime(tx, settings)

    def close(self) -> None:
        """Close the owned pool during target-runtime shutdown."""
        self._pool.close()


def open_postgres_migration_database(settings: Settings) -> PsycopgMigrationDatabase:
    """Open the configured Goal Memory PostgreSQL pool or fail closed.

    The psycopg dependency is imported only at this production boundary, so
    ordinary unit/contract tests do not need a local PostgreSQL installation.
    """
    try:
        from psycopg.conninfo import make_conninfo
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
    except ImportError:
        raise PostgreSQLUnavailableError() from None

    conninfo = make_conninfo(
        host=str(settings.pg_socket_dir),
        dbname=settings.pg_database,
        application_name="goal-memory-mcp-migrations",
    )
    pool = ConnectionPool(
        conninfo=conninfo,
        min_size=1,
        max_size=settings.writer_pool_size,
        kwargs={"row_factory": dict_row},
        open=False,
        name="goal-memory-migrations",
    )
    try:
        pool.open(wait=True, timeout=10.0)
    except Exception:
        pool.close()
        raise PostgreSQLUnavailableError() from None
    return PsycopgMigrationDatabase(pool)

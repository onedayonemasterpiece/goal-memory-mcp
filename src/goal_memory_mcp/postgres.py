"""Psycopg-backed transaction adapter for Goal Memory-owned PostgreSQL."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Protocol

from .config import Settings
from .errors import GoalMemoryError
from .migrations import MigrationTransaction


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


def initialize_or_verify_runtime_identity(
    tx: MigrationTransaction, settings: Settings
) -> RuntimeIdentity:
    """Seed an empty identity row once, or verify the existing row without replacing it.

    Call only from the trusted Goal Memory provisioning path, inside one
    transaction opened with the owner-authorized database identity. Ordinary
    application startup must not call this function. On conflict it performs
    no update; any missing, malformed or mismatched readback raises so the
    caller's transaction rolls back.
    """
    expected = (
        settings.target_owner,
        settings.target_id,
        settings.database_generation,
        settings.writer_generation,
    )
    tx.execute(_RUNTIME_IDENTITY_INSERT_SQL, expected)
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

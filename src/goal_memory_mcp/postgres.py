"""Psycopg-backed transaction adapter for Goal Memory-owned PostgreSQL."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from typing import Protocol

from .config import Settings
from .errors import GoalMemoryError
from .migrations import MigrationTransaction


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

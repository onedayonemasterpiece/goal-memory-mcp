"""Goal Memory-owned, ordered PostgreSQL migrations.

The database adapter is injected and must bind each transaction to the accepted
Goal Memory database/writer generation. Each migration and its ledger row commit
in the same transaction. This module never connects to or selects a database.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
from typing import Mapping, Protocol, Sequence

from .errors import GoalMemoryError


_FILENAME = re.compile(r"^(?P<version>[0-9]{4})_(?P<name>[a-z][a-z0-9_]*)\.sql$")
_SCHEMA_SQL = "CREATE SCHEMA IF NOT EXISTS goal_memory"
_LEDGER_SQL = """
CREATE TABLE IF NOT EXISTS goal_memory.schema_migrations (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    name TEXT NOT NULL UNIQUE,
    checksum CHAR(64) NOT NULL CHECK (checksum ~ '^[0-9a-f]{64}$'),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
)
"""
_READ_SQL = """
SELECT version, name, checksum
FROM goal_memory.schema_migrations
ORDER BY version
"""
_INSERT_SQL = """
INSERT INTO goal_memory.schema_migrations (version, name, checksum)
VALUES (%s, %s, %s)
"""


class MigrationError(GoalMemoryError):
    """Base for safe migration diagnostics."""

    code = "migration_error"


class InvalidMigrationError(MigrationError):
    """A migration bundle is malformed or incomplete."""

    code = "migration_invalid"


class MigrationDriftError(MigrationError):
    """The database migration frontier disagrees with the supplied bundle."""

    code = "migration_drift"


class MigrationExecutionError(MigrationError):
    """A migration failed or its commit outcome could not be confirmed."""

    code = "migration_execution_failed"


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    checksum: str
    sql: str


@dataclass(frozen=True)
class AppliedMigration:
    version: int
    name: str
    checksum: str


@dataclass(frozen=True)
class MigrationResult:
    current_version: int
    applied_versions: tuple[int, ...]


@dataclass(frozen=True)
class MigrationFrontier:
    """Validated database migration prefix compared with the trusted bundle."""

    current_version: int
    expected_version: int

    @property
    def complete(self) -> bool:
        return self.expected_version > 0 and self.current_version == self.expected_version


class MigrationTransaction(Protocol):
    """Operations on one database transaction/connection."""

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> object:
        """Execute trusted SQL; parameters are used only for ledger values."""

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> Sequence[Mapping[str, object]]:
        """Return rows as mappings keyed by selected column name."""


class MigrationDatabase(Protocol):
    """Generation-bound transaction provider supplied by the PG owner adapter.

    Successful exit commits. A raised exception does not prove whether the
    database committed; callers must reconcile the durable migration ledger
    before retrying. The implementation must never switch database/writer
    generation silently.
    """

    def transaction(self) -> AbstractContextManager[MigrationTransaction]:
        """Open one transaction against the already accepted Goal Memory PG."""


def load_migrations(directory: Path) -> tuple[Migration, ...]:
    """Load a contiguous 0001_name.sql ... NNNN_name.sql migration prefix."""
    if not directory.is_dir():
        raise InvalidMigrationError("Migration directory is missing or not a directory.")

    try:
        paths = sorted(
            (path for path in directory.iterdir() if path.suffix == ".sql"),
            key=lambda path: path.name,
        )
    except OSError:
        raise InvalidMigrationError("Migration directory cannot be read.") from None

    migrations: list[Migration] = []
    seen_versions: set[int] = set()
    for path in paths:
        match = _FILENAME.fullmatch(path.name)
        if match is None:
            raise InvalidMigrationError(
                "Every SQL migration must use the name NNNN_lowercase_name.sql."
            )

        version = int(match.group("version"))
        name = match.group("name")
        if version in seen_versions:
            raise InvalidMigrationError("Migration versions must be unique.")
        seen_versions.add(version)

        try:
            raw = path.read_bytes()
            sql = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            raise InvalidMigrationError(
                f"Migration {version:04d} cannot be read as UTF-8."
            ) from None
        if not sql.strip():
            raise InvalidMigrationError(f"Migration {version:04d} is empty.")

        migrations.append(
            Migration(
                version=version,
                name=name,
                checksum=hashlib.sha256(raw).hexdigest(),
                sql=sql,
            )
        )

    for expected, migration in enumerate(migrations, start=1):
        if migration.version != expected:
            raise InvalidMigrationError(
                f"Migration bundle has a gap: expected version {expected:04d}."
            )

    return tuple(migrations)


def _read_applied(tx: MigrationTransaction) -> tuple[AppliedMigration, ...]:
    rows = tx.fetch_all(_READ_SQL)
    applied: list[AppliedMigration] = []
    for row in rows:
        version = row.get("version")
        name = row.get("name")
        checksum = row.get("checksum")
        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or not isinstance(name, str)
            or not isinstance(checksum, str)
            or re.fullmatch(r"[0-9a-f]{64}", checksum.strip()) is None
        ):
            raise MigrationDriftError("The Goal Memory migration ledger is malformed.")
        applied.append(
            AppliedMigration(version=version, name=name, checksum=checksum.strip())
        )
    return tuple(applied)


def _validate_frontier(
    applied: Sequence[AppliedMigration], migrations: Sequence[Migration]
) -> None:
    if len(applied) > len(migrations):
        raise MigrationDriftError(
            "Database schema is newer than this migration bundle; downgrade refused."
        )

    for index, record in enumerate(applied):
        expected = migrations[index]
        if record.version != index + 1:
            raise MigrationDriftError(
                f"Migration ledger is not a contiguous prefix at version {index + 1:04d}."
            )
        if (
            record.version != expected.version
            or record.name != expected.name
            or record.checksum != expected.checksum
        ):
            raise MigrationDriftError(
                f"Applied migration {record.version:04d} differs from the trusted bundle."
            )


def read_migration_frontier(
    tx: MigrationTransaction, directory: Path
) -> MigrationFrontier:
    """Read and validate the current ledger without opening a new transaction.

    The caller owns the transaction so server identity, runtime identity and
    schema frontier can be observed from one PostgreSQL snapshot.
    """
    migrations = load_migrations(directory)
    applied = _read_applied(tx)
    _validate_frontier(applied, migrations)
    return MigrationFrontier(
        current_version=applied[-1].version if applied else 0,
        expected_version=migrations[-1].version if migrations else 0,
    )


def apply_migrations(
    database: MigrationDatabase, directory: Path
) -> MigrationResult:
    """Apply pending migrations and verify the resulting ledger frontier.

    Every migration runs in its own transaction so its DDL and ledger row are
    atomic. Existing versions are checked before any pending migration runs.
    """
    migrations = load_migrations(directory)
    try:
        with database.transaction() as tx:
            tx.execute(_SCHEMA_SQL)
            tx.execute(_LEDGER_SQL)
            applied = _read_applied(tx)
            _validate_frontier(applied, migrations)
    except MigrationError:
        raise
    except Exception:
        raise MigrationExecutionError(
            "Goal Memory migration ledger initialization failed."
        ) from None

    applied_now: list[int] = []
    for migration in migrations:
        try:
            with database.transaction() as tx:
                current = _read_applied(tx)
                _validate_frontier(current, migrations)
                if migration.version <= len(current):
                    continue
                if migration.version != len(current) + 1:
                    raise MigrationDriftError(
                        f"Unexpected migration frontier before {migration.version:04d}."
                    )
                tx.execute(migration.sql)
                tx.execute(
                    _INSERT_SQL,
                    (migration.version, migration.name, migration.checksum),
                )
            applied_now.append(migration.version)
        except MigrationError:
            raise
        except Exception:
            raise MigrationExecutionError(
                f"Migration {migration.version:04d} failed or its commit outcome is unknown; "
                "reconcile the schema migration ledger before retrying."
            ) from None

    try:
        with database.transaction() as tx:
            final = _read_applied(tx)
            _validate_frontier(final, migrations)
    except MigrationError:
        raise
    except Exception:
        raise MigrationExecutionError(
            "Goal Memory migration frontier readback failed."
        ) from None

    return MigrationResult(
        current_version=final[-1].version if final else 0,
        applied_versions=tuple(applied_now),
    )

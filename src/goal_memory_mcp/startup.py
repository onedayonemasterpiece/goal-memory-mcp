"""Explicit PostgreSQL provisioning and serving-pool lifecycle composition.

This module reuses the existing migration, runtime-identity and role-pool
adapters. Provisioning is an explicit trusted operation; opening serving pools
never runs DDL or seeds identity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import TracebackType
from typing import Self

from mcp.server.auth.provider import TokenVerifier

from .config import Settings
from .migrations import MigrationResult, apply_migrations
from .migrator_policy import verify_migrator_authority
from .postgres import (
    PostgreSQLRuntimeDatabases,
    RuntimeIdentity,
    grant_runtime_data_directory_access,
    initialize_or_verify_runtime_identity,
    open_postgres_migration_database,
    open_postgres_runtime_databases,
)
from .runtime import (
    GoalMemoryApplicationDatabase,
    RuntimeAdapters,
    compose_postgres_runtime_adapters,
    validate_application_database_port,
)


@dataclass(frozen=True)
class PostgreSQLProvisioningResult:
    """Read-back result from one explicit, trusted provisioning operation."""

    migrations: MigrationResult
    runtime_identity: RuntimeIdentity


@dataclass
class PreparedPostgreSQLRuntime:
    """Composed application adapters plus the owned serving pools they depend on.

    The host must close this handle when its server stops. It is also a context
    manager so construction and serving can share one deterministic lifetime.
    The supplied application database and token verifier remain host-owned and
    are never closed or replaced here.
    """

    settings: Settings
    adapters: RuntimeAdapters
    postgres_databases: PostgreSQLRuntimeDatabases
    _closed: bool = field(default=False, init=False, repr=False)

    def close(self) -> None:
        """Close the owned reader/writer pools at most once."""
        if self._closed:
            return
        self._closed = True
        self.postgres_databases.close()

    def __enter__(self) -> Self:
        if self._closed:
            raise RuntimeError("The prepared Goal Memory runtime is already closed.")
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        self.close()
        return False


def provision_postgres_runtime(settings: Settings) -> PostgreSQLProvisioningResult:
    """Apply ordered migrations and seed/verify the immutable runtime identity.

    Call only from the explicitly authorized Goal Memory provisioning path after
    the target database and migrator authority have been verified. This is not
    part of ordinary server startup. Migrations use the existing per-migration
    transaction/checksum ledger; the identity write is a separate transaction
    after the complete schema frontier has been applied. Both operations are
    retry-safe: migrations are idempotent and identity seeding never overwrites
    a conflicting row. The migrator pool is always closed.
    """
    migration_database = open_postgres_migration_database(settings)
    try:
        # Verify the exact migrator login and grants before the first DDL.
        with migration_database.transaction() as tx:
            verify_migrator_authority(tx, settings)
        migration_result = apply_migrations(
            migration_database, settings.migrations_dir
        )
        with migration_database.transaction() as tx:
            grant_runtime_data_directory_access(tx, settings)
            identity = initialize_or_verify_runtime_identity(tx, settings)
        return PostgreSQLProvisioningResult(
            migrations=migration_result,
            runtime_identity=identity,
        )
    finally:
        migration_database.close()


def open_postgres_runtime(
    database: GoalMemoryApplicationDatabase,
    token_verifier: TokenVerifier,
    *,
    settings: Settings,
) -> PreparedPostgreSQLRuntime:
    """Compose the supplied application/security ports with existing PG pools.

    This opens only the separately configured serving reader/writer pools. It
    does not run migrations, seed runtime identity, create roles/grants, resolve
    a token-verifier provider, or construct a GoalMemoryDatabase. Those remain
    explicit trusted provisioning/deployment inputs. If composition fails,
    both pools are closed before the original error is propagated.
    """
    validate_application_database_port(database)
    postgres_databases = open_postgres_runtime_databases(settings)
    try:
        adapters = compose_postgres_runtime_adapters(
            database,
            postgres_databases,
            token_verifier,
            settings=settings,
        )
        return PreparedPostgreSQLRuntime(
            settings=settings,
            adapters=adapters,
            postgres_databases=postgres_databases,
        )
    except BaseException:
        try:
            postgres_databases.close()
        except BaseException:
            pass
        raise
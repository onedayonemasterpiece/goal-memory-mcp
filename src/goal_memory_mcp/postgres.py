"""Psycopg-backed transaction adapter for Goal Memory-owned PostgreSQL."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .config import Settings
from .errors import GoalMemoryError, InvalidConfigurationError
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
_RUNTIME_LOGIN_ROLE_SQL = """
SELECT session_user::text AS session_user,
       current_user::text AS current_user
"""
_RUNTIME_SERVING_ROLE_POLICY_SQL = """
SELECT role_row.rolname,
       role_row.rolcanlogin,
       role_row.rolsuper,
       role_row.rolcreatedb,
       role_row.rolcreaterole,
       role_row.rolreplication,
       role_row.rolbypassrls,
       pg_catalog.pg_has_role(
           role_row.oid, 'pg_read_all_settings'::regrole, 'MEMBER'
       ) AS has_pg_read_all_settings,
       pg_catalog.pg_has_role(
           role_row.oid, 'pg_monitor'::regrole, 'MEMBER'
       ) AS has_pg_monitor,
       pg_catalog.pg_has_role(
           role_row.oid, 'goal_memory_attestation_owner'::regrole, 'MEMBER'
       ) AS has_attestation_owner
FROM pg_catalog.pg_roles AS role_row
WHERE role_row.rolname = ANY(%s)
ORDER BY role_row.rolname
"""
_RUNTIME_SERVING_ROLE_GRANT_READBACK_SQL = """
SELECT role_row.rolname,
       pg_catalog.has_schema_privilege(
           role_row.oid, 'goal_memory', 'USAGE'
       ) AS has_schema_usage,
       pg_catalog.has_schema_privilege(
           role_row.oid, 'goal_memory', 'CREATE'
       ) AS has_schema_create,
       pg_catalog.has_function_privilege(
           role_row.oid,
           'goal_memory.runtime_data_directory()',
           'EXECUTE'
       ) AS has_function_execute
FROM pg_catalog.pg_roles AS role_row
WHERE role_row.rolname = ANY(%s)
ORDER BY role_row.rolname
"""
_RUNTIME_SERVER_FACTS_SQL = """
SELECT session_user::text AS session_user,
       current_user::text AS current_user,
       current_database() AS database_name,
       goal_memory.runtime_data_directory() AS data_directory,
       current_setting('server_version_num') AS server_version_num
"""
_READ_ONLY_REPEATABLE_READ_SQL = (
    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
)
_REPEATABLE_READ_SQL = "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
_GOAL_RECORD_HEAD_READ_SQL = """
SELECT
    goal.goal_id,
    goal.project_id,
    goal.lifecycle_state,
    goal.current_revision,
    goal.created_at,
    goal.updated_at,
    revision.owner_principal_ref,
    revision.title,
    revision.outcome,
    revision.source_ref_type,
    revision.source_ref_id,
    revision.source_ref_revision,
    revision.change_reason,
    revision.created_at AS revision_created_at
FROM goal_memory.goals AS goal
JOIN goal_memory.goal_revisions AS revision
  ON revision.goal_id = goal.goal_id
 AND revision.revision = goal.current_revision
WHERE goal.project_id = %s
  AND goal.goal_id = %s
"""

_GOAL_METRICS_READ_SQL = """
SELECT
    metric.goal_id,
    metric.metric_id,
    metric.metric_revision,
    metric.defined_in_goal_revision,
    metric.name,
    metric.definition,
    metric.target_spec,
    metric.unit,
    metric.window_spec,
    metric.source_ref_type,
    metric.source_ref_id,
    metric.source_ref_revision,
    metric.created_at
FROM goal_memory.goal_metrics AS metric
JOIN goal_memory.goals AS goal
  ON goal.goal_id = metric.goal_id
WHERE goal.project_id = %s
  AND metric.goal_id = %s
ORDER BY metric.metric_id, metric.metric_revision
"""

_GOAL_METRIC_OBSERVATIONS_READ_SQL = """
SELECT
    observation.observation_id,
    observation.goal_id,
    observation.metric_id,
    observation.metric_revision,
    observation.value,
    observation.unit,
    observation.measured_at,
    observation.period_start,
    observation.period_end,
    observation.source_ref_type,
    observation.source_ref_id,
    observation.source_ref_revision,
    observation.recorded_at
FROM goal_memory.goal_metric_observations AS observation
JOIN goal_memory.goal_metrics AS metric
  ON metric.goal_id = observation.goal_id
 AND metric.metric_id = observation.metric_id
 AND metric.metric_revision = observation.metric_revision
JOIN goal_memory.goals AS goal
  ON goal.goal_id = observation.goal_id
WHERE goal.project_id = %s
  AND observation.goal_id = %s
ORDER BY observation.measured_at, observation.recorded_at,
         observation.observation_id
"""

_GOAL_ACCEPTANCE_CRITERIA_READ_SQL = """
SELECT
    criterion.goal_id,
    criterion.criterion_id,
    criterion.criterion_revision,
    criterion.defined_in_goal_revision,
    criterion.criterion_kind,
    criterion.statement,
    criterion.source_ref_type,
    criterion.source_ref_id,
    criterion.source_ref_revision,
    criterion.created_at
FROM goal_memory.goal_acceptance_criteria AS criterion
JOIN goal_memory.goals AS goal
  ON goal.goal_id = criterion.goal_id
WHERE goal.project_id = %s
  AND criterion.goal_id = %s
ORDER BY criterion.criterion_kind, criterion.criterion_id,
         criterion.criterion_revision
"""

 
_GOAL_BOOTSTRAP_METRICS_READ_SQL = """
SELECT DISTINCT ON (metric.metric_id)
    metric.goal_id,
    metric.metric_id,
    metric.metric_revision,
    metric.defined_in_goal_revision,
    metric.name,
    metric.definition,
    metric.target_spec,
    metric.unit,
    metric.window_spec,
    metric.source_ref_type,
    metric.source_ref_id,
    metric.source_ref_revision,
    metric.created_at
FROM goal_memory.goal_metrics AS metric
JOIN goal_memory.goals AS goal
  ON goal.goal_id = metric.goal_id
WHERE goal.project_id = %s
  AND metric.goal_id = %s
ORDER BY metric.metric_id, metric.metric_revision DESC
LIMIT %s
"""

_GOAL_BOOTSTRAP_OBSERVATIONS_READ_SQL = """
WITH latest_metric AS (
    SELECT DISTINCT ON (metric.metric_id)
        metric.goal_id,
        metric.metric_id,
        metric.metric_revision
    FROM goal_memory.goal_metrics AS metric
    JOIN goal_memory.goals AS goal
      ON goal.goal_id = metric.goal_id
    WHERE goal.project_id = %s
      AND metric.goal_id = %s
    ORDER BY metric.metric_id, metric.metric_revision DESC
),
latest_observation AS (
    SELECT DISTINCT ON (observation.metric_id)
        observation.observation_id,
        observation.goal_id,
        observation.metric_id,
        observation.metric_revision,
        observation.value,
        observation.unit,
        observation.measured_at,
        observation.period_start,
        observation.period_end,
        observation.source_ref_type,
        observation.source_ref_id,
        observation.source_ref_revision,
        observation.recorded_at
    FROM goal_memory.goal_metric_observations AS observation
    JOIN latest_metric
      ON latest_metric.goal_id = observation.goal_id
     AND latest_metric.metric_id = observation.metric_id
     AND latest_metric.metric_revision = observation.metric_revision
    WHERE observation.goal_id = %s
    ORDER BY observation.metric_id, observation.measured_at DESC,
             observation.recorded_at DESC, observation.observation_id DESC
)
SELECT *
FROM latest_observation
ORDER BY measured_at DESC, recorded_at DESC, observation_id DESC
LIMIT %s
"""

_GOAL_BOOTSTRAP_CRITERIA_READ_SQL = """
SELECT *
FROM (
    SELECT DISTINCT ON (criterion.criterion_id)
        criterion.goal_id,
        criterion.criterion_id,
        criterion.criterion_revision,
        criterion.defined_in_goal_revision,
        criterion.criterion_kind,
        criterion.statement,
        criterion.source_ref_type,
        criterion.source_ref_id,
        criterion.source_ref_revision,
        criterion.created_at
    FROM goal_memory.goal_acceptance_criteria AS criterion
    JOIN goal_memory.goals AS goal
      ON goal.goal_id = criterion.goal_id
    WHERE goal.project_id = %s
      AND criterion.goal_id = %s
    ORDER BY criterion.criterion_id, criterion.criterion_revision DESC
) AS latest_criterion
ORDER BY criterion_kind, criterion_id
LIMIT %s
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


class PostgreSQLLoginRoleMismatchError(GoalMemoryError):
    """The authenticated PostgreSQL login/effective role is not the configured role."""

    code = "postgres_login_role_mismatch"

    def __init__(self) -> None:
        super().__init__(
            "The connected PostgreSQL login role does not match the configured Goal Memory role."
        )


class PostgreSQLServingRolePolicyError(GoalMemoryError):
    """A configured reader/writer role violates the narrow runtime-access policy."""

    code = "postgres_serving_role_policy"

    def __init__(self) -> None:
        super().__init__(
            "A configured Goal Memory serving role violates the least-privilege policy."
        )


def _quote_postgres_identifier(value: str) -> str:
    """Quote one exact, already-verified PostgreSQL identifier."""
    return '"' + value.replace('"', '""') + '"'


def grant_runtime_data_directory_access(
    tx: MigrationTransaction, settings: Settings
) -> None:
    """Grant only the fixed attestation function to the configured serving roles.

    The caller owns one trusted migrator transaction after migrations have run.
    The migrator verifies the exact reader/writer roles, grants schema USAGE as
    schema owner, temporarily assumes the function-owner role to grant EXECUTE,
    then resets and revokes that temporary membership before commit. No serving
    role receives membership in pg_read_all_settings, pg_monitor, or the
    attestation-owner role.
    """
    reader_role = _runtime_database_user(
        "GOAL_MEMORY_PG_READER_USER", settings.pg_reader_user
    )
    writer_role = _runtime_database_user(
        "GOAL_MEMORY_PG_WRITER_USER", settings.pg_writer_user
    )
    migrator_role = _runtime_database_user(
        "GOAL_MEMORY_PG_MIGRATOR_USER", settings.pg_migrator_user
    )
    if len({reader_role, writer_role, migrator_role}) != 3:
        raise PostgreSQLServingRolePolicyError()

    expected_roles = {reader_role, writer_role}
    ordered_roles = sorted(expected_roles)
    rows = tx.fetch_all(
        _RUNTIME_SERVING_ROLE_POLICY_SQL,
        (ordered_roles,),
    )
    by_name = {
        row.get("rolname"): row
        for row in rows
        if isinstance(row.get("rolname"), str)
    }
    if set(by_name) != expected_roles:
        raise PostgreSQLServingRolePolicyError()

    forbidden_properties = (
        "rolsuper",
        "rolcreatedb",
        "rolcreaterole",
        "rolreplication",
        "rolbypassrls",
        "has_pg_read_all_settings",
        "has_pg_monitor",
        "has_attestation_owner",
    )
    for role in expected_roles:
        row = by_name[role]
        if row.get("rolcanlogin") is not True or any(
            row.get(property_name) is not False
            for property_name in forbidden_properties
        ):
            raise PostgreSQLServingRolePolicyError()

    identifiers = ", ".join(
        _quote_postgres_identifier(role) for role in ordered_roles
    )
    tx.execute(f"GRANT USAGE ON SCHEMA goal_memory TO {identifiers}")
    tx.execute(
        "GRANT goal_memory_attestation_owner TO CURRENT_USER "
        "WITH INHERIT FALSE, SET TRUE"
    )
    tx.execute("SET ROLE goal_memory_attestation_owner")
    tx.execute(
        "GRANT EXECUTE ON FUNCTION goal_memory.runtime_data_directory() "
        f"TO {identifiers}"
    )
    tx.execute("RESET ROLE")
    tx.execute("REVOKE goal_memory_attestation_owner FROM CURRENT_USER")

    granted_rows = tx.fetch_all(
        _RUNTIME_SERVING_ROLE_GRANT_READBACK_SQL,
        (ordered_roles,),
    )
    granted_by_name = {
        row.get("rolname"): row
        for row in granted_rows
        if isinstance(row.get("rolname"), str)
    }
    if set(granted_by_name) != expected_roles or any(
        granted_by_name[role].get("has_schema_usage") is not True
        or granted_by_name[role].get("has_schema_create") is not False
        or granted_by_name[role].get("has_function_execute") is not True
        for role in expected_roles
    ):
        raise PostgreSQLServingRolePolicyError()


def _assert_postgres_login_role(
    rows: Sequence[Mapping[str, object]], expected_login_role: str
) -> None:
    """Fail closed unless both the authenticated login and effective role match."""
    if (
        not isinstance(expected_login_role, str)
        or not expected_login_role
        or expected_login_role != expected_login_role.strip()
        or len(rows) != 1
        or rows[0].get("session_user") != expected_login_role
        or rows[0].get("current_user") != expected_login_role
    ):
        raise PostgreSQLLoginRoleMismatchError()


_REQUIRED_SCHEMA_INDEX_NAMES = (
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

_REQUIRED_SCHEMA_INDEX_STATE_SQL = """
SELECT index_class.relname AS index_name,
       index_state.indisvalid,
       index_state.indisready,
       index_state.indislive
FROM pg_catalog.pg_index AS index_state
JOIN pg_catalog.pg_class AS index_class
  ON index_class.oid = index_state.indexrelid
JOIN pg_catalog.pg_namespace AS index_namespace
  ON index_namespace.oid = index_class.relnamespace
WHERE index_namespace.nspname = %s
  AND index_class.relname = ANY(%s)
"""


class PostgreSQLIndexCatalogInvalidError(GoalMemoryError):
    """The PostgreSQL index catalog did not return the required typed rows."""

    code = "postgres_index_catalog_invalid"

    def __init__(self) -> None:
        super().__init__("The Goal Memory PostgreSQL index catalog is unavailable.")


def read_required_schema_indexes(tx: MigrationTransaction) -> bool:
    """Require every migration-owned secondary index to be valid and live."""
    rows = tx.fetch_all(
        _REQUIRED_SCHEMA_INDEX_STATE_SQL,
        ("goal_memory", list(_REQUIRED_SCHEMA_INDEX_NAMES)),
    )
    if len(rows) != len(_REQUIRED_SCHEMA_INDEX_NAMES):
        return False

    states: dict[str, bool] = {}
    expected = set(_REQUIRED_SCHEMA_INDEX_NAMES)
    for row in rows:
        name = row.get("index_name")
        valid = row.get("indisvalid")
        ready = row.get("indisready")
        live = row.get("indislive")
        if (
            not isinstance(name, str)
            or name not in expected
            or name in states
            or type(valid) is not bool
            or type(ready) is not bool
            or type(live) is not bool
        ):
            raise PostgreSQLIndexCatalogInvalidError()
        states[name] = valid and ready and live
    return set(states) == expected and all(states.values())


@dataclass(frozen=True)
class PostgreSQLRuntimeAttestation:
    """Server and Goal Memory schema facts observed from one transaction snapshot."""

    database_name: str
    data_directory: Path
    postgres_major_version: int
    runtime_identity: RuntimeIdentity
    migration_frontier: MigrationFrontier
    required_indexes_ready: bool | None = None

    @property
    def schema_ready(self) -> bool:
        return self.migration_frontier.complete


def attest_postgres_runtime(
    tx: MigrationTransaction,
    settings: Settings,
    *,
    expected_login_role: str,
    read_only: bool = True,
) -> PostgreSQLRuntimeAttestation:
    """Read login, server, protected generation and schema in one stable snapshot.

    The first statement fixes REPEATABLE READ before any observations. Read-only
    adapters additionally request READ ONLY; write-capable adapters retain their
    transaction's write capability while verifying the target before yielding it.
    Both session_user (authenticated login) and current_user (effective role) must
    match the immutable pool role; SET ROLE or a miswired pool fails closed.
    """
    tx.execute(_READ_ONLY_REPEATABLE_READ_SQL if read_only else _REPEATABLE_READ_SQL)
    rows = tx.fetch_all(_RUNTIME_SERVER_FACTS_SQL)
    if len(rows) != 1:
        raise PostgreSQLTargetMismatchError()
    _assert_postgres_login_role(rows, expected_login_role)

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

class PostgreSQLSchemaNotReadyError(GoalMemoryError):
    """The configured Goal Memory database has not reached its full schema frontier."""

    code = "postgres_schema_not_ready"

    def __init__(self) -> None:
        super().__init__("The Goal Memory PostgreSQL schema frontier is incomplete.")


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


_GOAL_PROJECT_ID_READ_SQL = """
SELECT project_id
FROM goal_memory.goals
WHERE goal_id = %s
LIMIT 2
"""


class GoalProjectLookupInvalidError(GoalMemoryError):
    """The selected Goal does not have one valid canonical project anchor."""

    code = "goal_project_lookup_invalid"

    def __init__(self) -> None:
        super().__init__("The Goal Memory Goal/project record is invalid.")


def read_goal_project_id(
    tx: MigrationTransaction, *, goal_id: str
) -> str | None:
    """Resolve a Goal's project anchor without exposing the Goal to the caller.

    This selector is only a routing step: callers must authorize the returned
    project against the authenticated principal before reading Goal details.
    The query uses the caller's existing generation-bound transaction.
    """
    if not isinstance(goal_id, str) or not goal_id.strip():
        raise ValueError("goal_id must be non-empty")

    rows = tx.fetch_all(_GOAL_PROJECT_ID_READ_SQL, (goal_id,))
    if not rows:
        return None
    if len(rows) != 1:
        raise GoalProjectLookupInvalidError()

    project_id = rows[0].get("project_id")
    if not isinstance(project_id, str) or not project_id.strip():
        raise GoalProjectLookupInvalidError()
    return project_id


def read_goal_record_head(
    tx: MigrationTransaction, *, project_id: str, goal_id: str
) -> Mapping[str, object] | None:
    """Read one current Goal revision inside the caller's fenced transaction.

    The caller must authorize the authenticated principal for ``project_id``
    before exposing this result. The project predicate prevents cross-project
    row selection, but an identifier is not itself proof of membership. Pass
    the transaction yielded by the existing generation-bound database adapter.
    Missing Goals and Goals outside the selected project both return ``None``.
    """
    rows = tx.fetch_all(_GOAL_RECORD_HEAD_READ_SQL, (project_id, goal_id))
    return dict(rows[0]) if rows else None


def read_goal_record_details(
    tx: MigrationTransaction,
    *,
    project_id: str,
    goal_id: str,
    max_collection_items: int | None = None,
) -> Mapping[str, object] | None:
    """Read Goal history, or a bounded current-state projection for bootstrap.

    Without a cap, this preserves the complete versioned metric, observation and
    criterion history for detailed consumers. With a cap, it selects the latest
    metric definition and criterion revision per identity plus the latest
    observation for each current metric definition, then bounds each collection.
    All reads use the caller's single generation-fenced transaction.
    """
    if max_collection_items is not None and (
        isinstance(max_collection_items, bool)
        or not isinstance(max_collection_items, int)
        or not 1 <= max_collection_items <= 100
    ):
        raise ValueError("max_collection_items must be between 1 and 100")

    head = read_goal_record_head(tx, project_id=project_id, goal_id=goal_id)
    if head is None:
        return None

    parameters = (project_id, goal_id)
    if max_collection_items is None:
        metrics = tx.fetch_all(_GOAL_METRICS_READ_SQL, parameters)
        observations = tx.fetch_all(_GOAL_METRIC_OBSERVATIONS_READ_SQL, parameters)
        criteria = tx.fetch_all(_GOAL_ACCEPTANCE_CRITERIA_READ_SQL, parameters)
        truncation = None
    else:
        query_limit = max_collection_items + 1
        metrics = tx.fetch_all(
            _GOAL_BOOTSTRAP_METRICS_READ_SQL, (*parameters, query_limit)
        )
        observations = tx.fetch_all(
            _GOAL_BOOTSTRAP_OBSERVATIONS_READ_SQL,
            (*parameters, goal_id, query_limit),
        )
        criteria = tx.fetch_all(
            _GOAL_BOOTSTRAP_CRITERIA_READ_SQL, (*parameters, query_limit)
        )
        truncation = {
            "metrics": len(metrics) > max_collection_items,
            "observations": len(observations) > max_collection_items,
            "acceptance_criteria": len(criteria) > max_collection_items,
        }
        metrics = metrics[:max_collection_items]
        observations = observations[:max_collection_items]
        criteria = criteria[:max_collection_items]

    result: dict[str, object] = {
        **head,
        "metrics": [dict(row) for row in metrics],
        "observations": [dict(row) for row in observations],
        "acceptance_criteria": [dict(row) for row in criteria],
    }
    if truncation is not None:
        result["truncation"] = truncation
    return result



class PrincipalRecordInvalidError(GoalMemoryError):
    """The canonical principal lookup violated its unique, opaque-reference shape."""

    code = "principal_record_invalid"

    def __init__(self) -> None:
        super().__init__("The Goal Memory principal record is invalid.")


_PRINCIPAL_LOOKUP_SQL = """
SELECT principal_ref
FROM goal_memory.principals
WHERE issuer = %s
  AND subject = %s
LIMIT 2
"""


def read_principal_ref(
    tx: MigrationTransaction, *, issuer: str, subject: str
) -> str | None:
    """Resolve one previously provisioned identity using the caller's read transaction.

    The caller must supply issuer/subject taken from the verified MCP AccessToken.
    This is lookup-only: it never provisions a principal or grants membership.
    """
    rows = tx.fetch_all(_PRINCIPAL_LOOKUP_SQL, (issuer, subject))
    if not rows:
        return None
    if len(rows) != 1:
        raise PrincipalRecordInvalidError()
    principal_ref = rows[0].get("principal_ref")
    if not isinstance(principal_ref, str) or not principal_ref.strip():
        raise PrincipalRecordInvalidError()
    return principal_ref


class PsycopgMigrationDatabase:
    """Pool adapter for the existing MigrationDatabase transaction port.

    The pool is connected to the configured local PostgreSQL Unix socket and
    database. Authentication is delegated to the target service account and
    PostgreSQL's configured local authentication; tool arguments never select
    a database or supply credentials. Migrations use the trusted migrator pool
    only, and every transaction verifies its authenticated login before SQL.
    """

    def __init__(
        self, pool: _ConnectionPool, *, expected_login_role: str
    ) -> None:
        self._pool = pool
        self._expected_login_role = _runtime_database_user(
            "GOAL_MEMORY_PG_MIGRATOR_USER", expected_login_role
        )

    @contextmanager
    def _transaction(self, *, verify_login_role: bool):
        """Own one transaction and optionally verify the pool login before use."""
        with self._pool.connection() as connection:
            with connection.transaction():
                with connection.cursor() as cursor:
                    tx = PsycopgMigrationTransaction(cursor)
                    if verify_login_role:
                        rows = tx.fetch_all(_RUNTIME_LOGIN_ROLE_SQL)
                        _assert_postgres_login_role(rows, self._expected_login_role)
                    yield tx

    @contextmanager
    def transaction(self):
        """Commit on success and roll back unless the configured migrator is active."""
        with self._transaction(verify_login_role=True) as tx:
            yield tx

    def read_runtime_attestation(
        self, settings: Settings
    ) -> PostgreSQLRuntimeAttestation:
        """Attest the migrator login, target and schema in one read-only snapshot."""
        with self._transaction(verify_login_role=False) as tx:
            return attest_postgres_runtime(
                tx, settings, expected_login_role=self._expected_login_role
            )

    def close(self) -> None:
        """Close the owned pool during target-runtime shutdown."""
        self._pool.close()


class PsycopgGenerationBoundDatabase:
    """Generation-attested transaction port for an existing Goal Memory PG pool.

    Construct one instance around each role-specific pool. Every new transaction
    attests server identity, the protected target/database/writer generation and
    the checksummed schema frontier before yielding it to callers. Attestation
    and subsequent SQL share one REPEATABLE READ snapshot. Reader pools use
    READ ONLY; writer pools retain write capability. This per-acquisition check
    does not drain an already-open writer transaction or coordinate handover:
    the trusted owner must quiesce the old writer before changing generations.
    This class neither creates roles nor grants privileges; the caller supplies
    the correctly provisioned pool. Trusted migration/identity seeding remains
    in the separate PsycopgMigrationDatabase provisioning path.
    """

    def __init__(
        self, pool: _ConnectionPool, settings: Settings, *, read_only: bool
    ) -> None:
        self._pool = pool
        self._settings = settings
        self._read_only = read_only
        self._expected_login_role = _runtime_database_user(
            "GOAL_MEMORY_PG_READER_USER" if read_only else "GOAL_MEMORY_PG_WRITER_USER",
            settings.pg_reader_user if read_only else settings.pg_writer_user,
        )

    @property
    def read_only(self) -> bool:
        """Expose the pool's configured transaction mode to adapter composition."""
        return self._read_only

    @contextmanager
    def transaction(self):
        """Fence one pool transaction before exposing it to application SQL."""
        with self._pool.connection() as connection:
            with connection.transaction():
                with connection.cursor() as cursor:
                    tx = PsycopgMigrationTransaction(cursor)
                    attestation = attest_postgres_runtime(
                        tx,
                        self._settings,
                        expected_login_role=self._expected_login_role,
                        read_only=self._read_only,
                    )
                    if not attestation.schema_ready:
                        raise PostgreSQLSchemaNotReadyError()
                    yield tx
    def read_runtime_attestation(self) -> PostgreSQLRuntimeAttestation:
        """Read target/schema diagnostics from this role-specific pool.

        This intentionally returns an incomplete migration frontier so the
        caller can report not-ready accurately. The diagnostic transaction is
        always read-only, including when this object wraps the writer pool.
        """
        with self._pool.connection() as connection:
            with connection.transaction():
                with connection.cursor() as cursor:
                    tx = PsycopgMigrationTransaction(cursor)
                    attestation = attest_postgres_runtime(
                        tx,
                        self._settings,
                        expected_login_role=self._expected_login_role,
                        read_only=True,
                    )
                    indexes_ready = (
                        read_required_schema_indexes(tx)
                        if attestation.migration_frontier.complete
                        else None
                    )
                    return PostgreSQLRuntimeAttestation(
                        database_name=attestation.database_name,
                        data_directory=attestation.data_directory,
                        postgres_major_version=attestation.postgres_major_version,
                        runtime_identity=attestation.runtime_identity,
                        migration_frontier=attestation.migration_frontier,
                        required_indexes_ready=indexes_ready,
                    )

    def close(self) -> None:
        """Close this adapter's role-specific pool."""
        self._pool.close()


@dataclass(frozen=True)
class PostgreSQLRuntimeDatabases:
    """The separately authenticated reader and writer pools used by the runtime."""

    reader: PsycopgGenerationBoundDatabase
    writer: PsycopgGenerationBoundDatabase

    def close(self) -> None:
        """Close both owned pools during orderly runtime shutdown."""
        try:
            self.writer.close()
        finally:
            self.reader.close()


def _runtime_database_user(setting: str, value: str) -> str:
    """Validate a trusted PostgreSQL login-role name before libpq configuration."""
    if (
        not isinstance(value, str)
        or not value.strip()
        or value != value.strip()
        or "\x00" in value
    ):
        raise InvalidConfigurationError(
            setting, "must be a non-empty PostgreSQL login-role name"
        )
    return value


def _open_postgres_pool(
    settings: Settings,
    *,
    pool_name: str,
    application_name: str,
    max_size: int,
    database_user: str | None = None,
) -> _ConnectionPool:
    """Open one pool against the configured private socket and database.

    Credentials remain in the target's normal libpq authentication setup;
    only the trusted login-role name is supplied here.
    """
    try:
        from psycopg.conninfo import make_conninfo
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
    except ImportError:
        raise PostgreSQLUnavailableError() from None

    conninfo_values = {
        "host": str(settings.pg_socket_dir),
        "dbname": settings.pg_database,
        "application_name": application_name,
    }
    if database_user is not None:
        conninfo_values["user"] = database_user
    conninfo = make_conninfo(**conninfo_values)
    pool = ConnectionPool(
        conninfo=conninfo,
        min_size=1,
        max_size=max_size,
        kwargs={"row_factory": dict_row},
        open=False,
        name=pool_name,
    )
    try:
        pool.open(wait=True, timeout=10.0)
    except Exception:
        pool.close()
        raise PostgreSQLUnavailableError() from None
    return pool


def open_postgres_runtime_databases(settings: Settings) -> PostgreSQLRuntimeDatabases:
    """Open distinct, generation-fenced Goal Memory reader and writer pools.

    Reader and writer login roles come from the immutable trusted Settings
    snapshot. This function never creates PostgreSQL roles or grants privileges;
    GM-0206 owns their provisioning contract. The reader is transactionally
    READ ONLY, while the writer retains DML capability after the same generation checks.
    """
    reader_role = _runtime_database_user(
        "GOAL_MEMORY_PG_READER_USER", settings.pg_reader_user
    )
    writer_role = _runtime_database_user(
        "GOAL_MEMORY_PG_WRITER_USER", settings.pg_writer_user
    )
    if reader_role == writer_role:
        raise InvalidConfigurationError(
            "GOAL_MEMORY_PG_WRITER_USER",
            "must use a different login role from the reader",
        )

    reader_pool = _open_postgres_pool(
        settings,
        pool_name="goal-memory-reader",
        application_name="goal-memory-mcp-reader",
        max_size=settings.reader_pool_size,
        database_user=reader_role,
    )
    try:
        writer_pool = _open_postgres_pool(
            settings,
            pool_name="goal-memory-writer",
            application_name="goal-memory-mcp-writer",
            max_size=settings.writer_pool_size,
            database_user=writer_role,
        )
    except Exception:
        try:
            reader_pool.close()
        except Exception:
            pass
        raise

    return PostgreSQLRuntimeDatabases(
        reader=PsycopgGenerationBoundDatabase(
            reader_pool, settings, read_only=True
        ),
        writer=PsycopgGenerationBoundDatabase(
            writer_pool, settings, read_only=False
        ),
    )


def open_postgres_migration_database(settings: Settings) -> PsycopgMigrationDatabase:
    """Open the trusted migration pool with an explicit target-owned login role.

    The trusted migrator login role comes from Settings, not a tool argument
    or libpq's process-default identity. This function creates no role and grants
    no privileges; GM-0206 owns target-side provisioning and grants.
    """
    migration_role = _runtime_database_user(
        "GOAL_MEMORY_PG_MIGRATOR_USER", settings.pg_migrator_user
    )
    reader_role = _runtime_database_user(
        "GOAL_MEMORY_PG_READER_USER", settings.pg_reader_user
    )
    writer_role = _runtime_database_user(
        "GOAL_MEMORY_PG_WRITER_USER", settings.pg_writer_user
    )
    if migration_role in {reader_role, writer_role}:
        raise InvalidConfigurationError(
            "GOAL_MEMORY_PG_MIGRATOR_USER",
            "must use a different login role from the serving pools",
        )
    pool = _open_postgres_pool(
        settings,
        pool_name="goal-memory-migrations",
        application_name="goal-memory-mcp-migrations",
        max_size=settings.writer_pool_size,
        database_user=migration_role,
    )
    return PsycopgMigrationDatabase(
        pool, expected_login_role=migration_role
    )
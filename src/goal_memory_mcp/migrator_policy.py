"""Fail-closed preflight for the dedicated PostgreSQL migrator role."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from .config import Settings
from .errors import GoalMemoryError
from .migrations import MigrationTransaction


_MIGRATOR_AUTHORITY_SQL = """
SELECT session_user::text AS session_user,
       current_user::text AS current_user,
       role_row.rolname,
       role_row.rolcanlogin,
       role_row.rolsuper,
       role_row.rolcreatedb,
       role_row.rolcreaterole,
       role_row.rolreplication,
       role_row.rolbypassrls,
       EXISTS (
           SELECT 1
           FROM pg_catalog.pg_auth_members AS membership
           WHERE membership.member = role_row.oid
             AND membership.roleid =
                 pg_catalog.to_regrole('pg_read_all_settings')
             AND membership.admin_option IS TRUE
       ) AS has_pg_read_all_settings_admin_option,
       pg_catalog.pg_has_role(
           role_row.oid, 'pg_read_all_settings'::regrole, 'USAGE'
       ) AS has_pg_read_all_settings_usage,
       pg_catalog.pg_has_role(
           role_row.oid, 'pg_read_all_settings'::regrole, 'SET'
       ) AS has_pg_read_all_settings_set,
       pg_catalog.pg_has_role(
           role_row.oid, 'pg_monitor'::regrole, 'MEMBER'
       ) AS has_pg_monitor_membership
FROM pg_catalog.pg_roles AS role_row
WHERE role_row.rolname = %s
LIMIT 2
"""
_READ_ONLY_PREFLIGHT_SQL = (
    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
)


class PostgreSQLMigratorAuthorityError(GoalMemoryError):
    """The configured migrator is not the exact, minimally privileged login."""

    code = "postgres_migrator_authority"

    def __init__(self) -> None:
        super().__init__(
            "The configured PostgreSQL migrator does not have the required verified authority."
        )


def verify_migrator_authority(
    tx: MigrationTransaction, settings: Settings
) -> None:
    """Verify migrator identity and required grants before any migration DDL.

    The query runs in the caller's dedicated read-only transaction. It requires
    one exact configured login row, matching authenticated/effective identities,
    LOGIN, non-superuser status, CREATEROLE, and a direct ADMIN OPTION membership
    for pg_read_all_settings that grants neither inherited USAGE nor SET access.
    It rejects CREATEDB, replication, BYPASSRLS and pg_monitor membership. No
    role, grant, or schema state is changed here.
    """
    expected_role = settings.pg_migrator_user
    if (
        not isinstance(expected_role, str)
        or not expected_role
        or expected_role != expected_role.strip()
        or "\x00" in expected_role
    ):
        raise PostgreSQLMigratorAuthorityError()

    tx.execute(_READ_ONLY_PREFLIGHT_SQL)
    rows = tx.fetch_all(_MIGRATOR_AUTHORITY_SQL, (expected_role,))
    if (
        not isinstance(rows, Sequence)
        or isinstance(rows, (str, bytes))
        or len(rows) != 1
        or not isinstance(rows[0], Mapping)
    ):
        raise PostgreSQLMigratorAuthorityError()

    row = rows[0]
    if (
        row.get("rolname") != expected_role
        or row.get("session_user") != expected_role
        or row.get("current_user") != expected_role
        or row.get("rolcanlogin") is not True
        or row.get("rolsuper") is not False
        or row.get("rolcreatedb") is not False
        or row.get("rolcreaterole") is not True
        or row.get("rolreplication") is not False
        or row.get("rolbypassrls") is not False
        or row.get("has_pg_read_all_settings_admin_option") is not True
        or row.get("has_pg_read_all_settings_usage") is not False
        or row.get("has_pg_read_all_settings_set") is not False
        or row.get("has_pg_monitor_membership") is not False
    ):
        raise PostgreSQLMigratorAuthorityError()
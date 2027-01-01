"""Synthetic contracts for the PostgreSQL migrator authority preflight."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from typing import cast

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import Settings
from goal_memory_mcp.errors import GoalMemoryError
from goal_memory_mcp.migrator_policy import verify_migrator_authority


ROLE = "goal_memory_migrator"


def synthetic_settings(role: str = ROLE) -> Settings:
    """Return explicit settings without reading process configuration."""
    return Settings(
        target_owner="synthetic-owner",
        target_id="synthetic-target",
        pg_socket_dir=Path("/run/goal-memory-test"),
        pg_data_dir=Path("/var/lib/goal-memory-test/pg"),
        pg_database="goal_memory_test",
        pg_reader_user="goal_memory_reader",
        pg_writer_user="goal_memory_writer",
        pg_migrator_user=role,
        database_generation="synthetic-db-generation",
        writer_generation="synthetic-writer-generation",
        pg_major_version=16,
        migrations_dir=Path("/opt/goal-memory-test/migrations"),
        reader_pool_size=2,
        writer_pool_size=1,
        auth_issuer="https://identity.example.test",
        auth_audience="https://goal-memory.example.test/mcp",
    )


def authority_row(role: str = ROLE) -> dict[str, object]:
    return {
        "session_user": role,
        "current_user": role,
        "rolname": role,
        "rolcanlogin": True,
        "rolsuper": False,
        "rolcreatedb": False,
        "rolcreaterole": True,
        "rolreplication": False,
        "rolbypassrls": False,
        "has_pg_read_all_settings_admin_option": True,
        "has_pg_read_all_settings_usage": False,
        "has_pg_read_all_settings_set": False,
        "has_pg_monitor_membership": False,
    }


class FakeMigrationTransaction:
    """Records the read-only preflight query without contacting PostgreSQL."""

    def __init__(self, rows: object) -> None:
        self.rows = rows
        self.statements: list[tuple[str, tuple[object, ...]]] = []
        self.queries: list[tuple[str, tuple[object, ...]]] = []

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> None:
        self.statements.append((statement, parameters))

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> Sequence[Mapping[str, object]]:
        self.queries.append((statement, parameters))
        return cast(Sequence[Mapping[str, object]], self.rows)


class MigratorAuthorityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = synthetic_settings()

    def test_accepts_exact_login_with_required_privileges_and_admin_option(self) -> None:
        tx = FakeMigrationTransaction([authority_row()])

        verify_migrator_authority(tx, self.settings)

        self.assertEqual(
            tx.statements,
            [
                (
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",
                    (),
                )
            ],
        )
        self.assertEqual(len(tx.queries), 1)
        query, parameters = tx.queries[0]
        self.assertEqual(parameters, (ROLE,))
        self.assertNotIn(ROLE, query)
        self.assertIn("session_user::text AS session_user", query)
        self.assertIn("current_user::text AS current_user", query)
        self.assertIn("FROM pg_catalog.pg_roles", query)
        self.assertIn("FROM pg_catalog.pg_auth_members", query)
        self.assertIn("membership.member = role_row.oid", query)
        self.assertIn(
            "membership.roleid =\n                 pg_catalog.to_regrole('pg_read_all_settings')",
            query,
        )
        self.assertIn("membership.admin_option IS TRUE", query)
        self.assertIn("role_row.rolcanlogin", query)
        self.assertIn("role_row.rolsuper", query)
        self.assertIn("role_row.rolcreatedb", query)
        self.assertIn("role_row.rolcreaterole", query)
        self.assertIn("role_row.rolreplication", query)
        self.assertIn("role_row.rolbypassrls", query)
        self.assertIn("pg_catalog.pg_has_role", query)
        self.assertIn("'pg_read_all_settings'::regrole, 'USAGE'", query)
        self.assertIn("'pg_read_all_settings'::regrole, 'SET'", query)
        self.assertIn("'pg_monitor'::regrole, 'MEMBER'", query)
        self.assertIn("LIMIT 2", query)

    def test_parameterizes_unusual_configured_role_name(self) -> None:
        role = "migrator' OR TRUE --"
        settings = replace(self.settings, pg_migrator_user=role)
        tx = FakeMigrationTransaction([authority_row(role)])

        verify_migrator_authority(tx, settings)

        self.assertEqual(tx.queries[0][1], (role,))
        self.assertNotIn(role, tx.queries[0][0])

    def test_missing_duplicate_and_malformed_catalog_rows_fail_closed(self) -> None:
        malformed_cases = (
            [],
            [authority_row(), authority_row()],
            ["not a mapping"],
            [None],
        )
        for rows in malformed_cases:
            with self.subTest(rows=rows):
                tx = FakeMigrationTransaction(rows)
                with self.assertRaises(GoalMemoryError):
                    verify_migrator_authority(tx, self.settings)
                self.assertEqual(
                    tx.statements,
                    [
                        (
                            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",
                            (),
                        )
                    ],
                )
                self.assertEqual(len(tx.queries), 1)

    def test_wrong_identity_or_any_missing_required_privilege_fails_closed(self) -> None:
        cases = (
            {"rolname": "another_role"},
            {"session_user": "another_role"},
            {"current_user": "another_role"},
            {"rolcanlogin": False},
            {"rolcanlogin": None},
            {"rolsuper": True},
            {"rolsuper": None},
            {"rolcreatedb": True},
            {"rolcreatedb": None},
            {"rolcreaterole": False},
            {"rolcreaterole": 1},
            {"rolreplication": True},
            {"rolreplication": None},
            {"rolbypassrls": True},
            {"rolbypassrls": None},
            {"has_pg_read_all_settings_admin_option": False},
            {"has_pg_read_all_settings_admin_option": None},
            {"has_pg_read_all_settings_usage": True},
            {"has_pg_read_all_settings_usage": None},
            {"has_pg_read_all_settings_set": True},
            {"has_pg_read_all_settings_set": None},
            {"has_pg_monitor_membership": True},
            {"has_pg_monitor_membership": None},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                row = authority_row()
                row.update(changes)
                tx = FakeMigrationTransaction([row])
                with self.assertRaises(GoalMemoryError):
                    verify_migrator_authority(tx, self.settings)
                self.assertEqual(len(tx.queries), 1)

    def test_invalid_configured_role_fails_before_database_query(self) -> None:
        for role in (None, "", " ", " padded ", "migrator\x00"):
            with self.subTest(role=role):
                settings = replace(
                    self.settings, pg_migrator_user=cast(str, role)
                )
                tx = FakeMigrationTransaction([authority_row()])
                with self.assertRaises(GoalMemoryError):                    verify_migrator_authority(tx, settings)
                self.assertEqual(tx.statements, [])
                self.assertEqual(tx.queries, [])


if __name__ == "__main__":
    unittest.main()
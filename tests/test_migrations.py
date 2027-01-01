"""Synthetic contract tests for the Goal Memory migration adapter boundary."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.migrations import (
    MigrationDriftError,
    MigrationExecutionError,
    InvalidMigrationError,
    apply_migrations,
)


class FakeTransaction:
    """In-memory test double; it is not a PostgreSQL implementation."""

    def __init__(self, database: "FakeDatabase") -> None:
        self.database = database

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        if statement.lstrip().startswith("INSERT INTO goal_memory.schema_migrations"):
            version, name, checksum = parameters
            self.database.rows.append(
                {"version": version, "name": name, "checksum": checksum}
            )
            return
        if "RAISE_MIGRATION_FAILURE" in statement:
            raise RuntimeError("synthetic transaction failure")
        self.database.statements.append(statement)

    def fetch_all(self, statement: str, parameters: tuple[object, ...] = ()):
        if "FROM goal_memory.schema_migrations" not in statement:
            raise AssertionError("unexpected synthetic SQL")
        return [dict(row) for row in self.database.rows]


class FakeDatabase:
    """Synthetic transactional fake with rollback on every raised exception."""

    def __init__(self) -> None:
        self.rows: list[dict[str, object]] = []
        self.statements: list[str] = []

    @contextmanager
    def transaction(self):
        rows_before = [dict(row) for row in self.rows]
        statements_before = list(self.statements)
        tx = FakeTransaction(self)
        try:
            yield tx
        except Exception:
            self.rows = rows_before
            self.statements = statements_before
            raise


class LostCommitAcknowledgementDatabase(FakeDatabase):
    """Synthetic fake that commits, then loses the client acknowledgement once."""

    def __init__(self) -> None:
        super().__init__()
        self.lose_next_commit_ack = True

    @contextmanager
    def transaction(self):
        rows_before = [dict(row) for row in self.rows]
        statements_before = list(self.statements)
        try:
            yield FakeTransaction(self)
        except Exception:
            self.rows = rows_before
            self.statements = statements_before
            raise
        else:
            if self.lose_next_commit_ack and len(self.rows) > len(rows_before):
                self.lose_next_commit_ack = False
                raise ConnectionError("synthetic commit acknowledgement lost")


class MigrationTests(unittest.TestCase):
    def write(self, directory: Path, name: str, sql: str) -> None:
        (directory / name).write_text(sql, encoding="utf-8")

    def test_clean_apply_then_repeat_is_idempotent_and_reads_back_version(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            self.write(directory, "0001_initial.sql", "CREATE TABLE goal_memory.items (id INT);")
            self.write(directory, "0002_add_label.sql", "ALTER TABLE goal_memory.items ADD COLUMN label TEXT;")
            database = FakeDatabase()

            first = apply_migrations(database, directory)
            second = apply_migrations(database, directory)

            self.assertEqual(first.current_version, 2)
            self.assertEqual(first.applied_versions, (1, 2))
            self.assertEqual(second.current_version, 2)
            self.assertEqual(second.applied_versions, ())
            self.assertEqual([row["version"] for row in database.rows], [1, 2])
            migration_sql = [
                statement
                for statement in database.statements
                if "goal_memory.items" in statement
            ]
            self.assertEqual(len(migration_sql), 2)

    def test_lost_commit_ack_is_unknown_then_reconciled_from_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            self.write(directory, "0001_initial.sql", "CREATE TABLE goal_memory.items (id INT);")
            database = LostCommitAcknowledgementDatabase()

            with self.assertRaises(MigrationExecutionError) as raised:
                apply_migrations(database, directory)

            self.assertIn("commit outcome is unknown", str(raised.exception))
            self.assertIn("reconcile the schema migration ledger", str(raised.exception))
            self.assertNotIn("rolled back", str(raised.exception))
            self.assertEqual([row["version"] for row in database.rows], [1])
            migration_sql = [
                statement
                for statement in database.statements
                if "CREATE TABLE goal_memory.items" in statement
            ]
            self.assertEqual(len(migration_sql), 1)

            resumed = apply_migrations(database, directory)

            self.assertEqual(resumed.current_version, 1)
            self.assertEqual(resumed.applied_versions, ())
            self.assertEqual([row["version"] for row in database.rows], [1])
            migration_sql = [
                statement
                for statement in database.statements
                if "CREATE TABLE goal_memory.items" in statement
            ]
            self.assertEqual(len(migration_sql), 1)

    def test_checksum_drift_is_refused_before_any_new_migration(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            first = directory / "0001_initial.sql"
            first.write_text("CREATE TABLE goal_memory.items (id INT);", encoding="utf-8")
            self.write(directory, "0002_add_label.sql", "ALTER TABLE goal_memory.items ADD COLUMN label TEXT;")
            database = FakeDatabase()
            apply_migrations(database, directory)

            first.write_text("CREATE TABLE goal_memory.items (id BIGINT);", encoding="utf-8")
            with self.assertRaises(MigrationDriftError):
                apply_migrations(database, directory)

            self.assertEqual([row["version"] for row in database.rows], [1, 2])
            self.assertEqual(len(database.statements), 4)

    def test_name_drift_is_refused_even_when_sql_checksum_matches(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            sql = "CREATE TABLE goal_memory.items (id INT);"
            self.write(directory, "0001_initial.sql", sql)
            database = FakeDatabase()
            apply_migrations(database, directory)

            (directory / "0001_initial.sql").unlink()
            self.write(directory, "0001_bootstrap.sql", sql)
            with self.assertRaises(MigrationDriftError):
                apply_migrations(database, directory)

    def test_gap_in_migration_prefix_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            self.write(directory, "0001_initial.sql", "SELECT 1;")
            self.write(directory, "0003_later.sql", "SELECT 3;")

            with self.assertRaises(InvalidMigrationError):
                apply_migrations(FakeDatabase(), directory)

    def test_failed_migration_rolls_back_its_ledger_row_and_keeps_prior_commit(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            self.write(directory, "0001_initial.sql", "CREATE TABLE goal_memory.items (id INT);")
            self.write(directory, "0002_failing.sql", "RAISE_MIGRATION_FAILURE")
            database = FakeDatabase()

            with self.assertRaises(MigrationExecutionError):
                apply_migrations(database, directory)

            self.assertEqual([row["version"] for row in database.rows], [1])
            migration_sql = [
                statement
                for statement in database.statements
                if "goal_memory.items" in statement
            ]
            self.assertEqual(len(migration_sql), 1)

    def test_database_newer_than_bundle_is_refused_as_downgrade(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database = FakeDatabase()
            database.rows.append(
                {"version": 1, "name": "removed", "checksum": "a" * 64}
            )

            with self.assertRaises(MigrationDriftError):
                apply_migrations(database, Path(temp_dir))

    def test_noncontiguous_applied_ledger_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            self.write(directory, "0001_initial.sql", "SELECT 1;")
            self.write(directory, "0002_next.sql", "SELECT 2;")
            database = FakeDatabase()
            database.rows.append(
                {"version": 2, "name": "next", "checksum": "a" * 64}
            )

            with self.assertRaises(MigrationDriftError):
                apply_migrations(database, directory)


    def test_goal_migrations_apply_once_and_preserve_identity_and_goal_contracts(self) -> None:
        migration_dir = (
            Path(__file__).resolve().parents[1]
            / "src"
            / "goal_memory_mcp"
            / "migrations"
        )
        database = FakeDatabase()

        first = apply_migrations(database, migration_dir)
        second = apply_migrations(database, migration_dir)

        self.assertEqual(first.current_version, 6)
        self.assertEqual(first.applied_versions, (1, 2, 3, 4, 5, 6))
        self.assertEqual(second.current_version, 6)
        self.assertEqual(second.applied_versions, ())
        self.assertEqual([row["version"] for row in database.rows], [1, 2, 3, 4, 5, 6])
        identity_ddl = [
            statement
            for statement in database.statements
            if "CREATE TABLE goal_memory.runtime_identity" in statement
        ]
        self.assertEqual(len(identity_ddl), 1)
        normalized = " ".join(identity_ddl[0].split())
        for clause in (
            "singleton BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (singleton IS TRUE)",
            "target_owner TEXT NOT NULL CHECK (btrim(target_owner) <> '')",
            "target_id TEXT NOT NULL CHECK (btrim(target_id) <> '')",
            "database_generation TEXT NOT NULL CHECK (btrim(database_generation) <> '')",
            "writer_generation TEXT NOT NULL CHECK (btrim(writer_generation) <> '')",
            "updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()",
        ):
            self.assertIn(clause, normalized)
        self.assertNotIn("INSERT INTO goal_memory.runtime_identity", identity_ddl[0])

        goal_ddl = [
            statement
            for statement in database.statements
            if "CREATE TABLE goal_memory.goals (" in statement
        ]
        self.assertEqual(len(goal_ddl), 1)
        goal_sql = " ".join(goal_ddl[0].split())
        for relation in (
            "goals",
            "goal_revisions",
            "goal_metrics",
            "goal_metric_observations",
            "goal_acceptance_criteria",
        ):
            self.assertIn(f"CREATE TABLE goal_memory.{relation} (", goal_sql)
        for clause in (
            "lifecycle_state TEXT NOT NULL DEFAULT 'draft'",
            "FOREIGN KEY (goal_id, current_revision)",
            "DEFERRABLE INITIALLY DEFERRED",
            "owner_principal_ref TEXT NOT NULL",
            "source_ref_type TEXT NOT NULL",
            "source_ref_id TEXT NOT NULL",
            "target_spec JSONB NOT NULL",
            "metric_revision INTEGER NOT NULL",
            "measured_at TIMESTAMPTZ NOT NULL",
            "period_start TIMESTAMPTZ",
            "period_end TIMESTAMPTZ",
            "value JSONB NOT NULL",
            "criterion_kind TEXT NOT NULL CHECK (criterion_kind IN ('success', 'guardrail'))",
            "CREATE FUNCTION goal_memory.reject_immutable_row_mutation()",
            "CREATE TRIGGER goal_revisions_are_immutable",
            "CREATE TRIGGER goal_metrics_are_immutable",
            "CREATE TRIGGER goal_metric_observations_are_immutable",
            "CREATE TRIGGER goal_acceptance_criteria_are_immutable",
        ):
            self.assertIn(clause, goal_sql)
        self.assertNotIn("CREATE TABLE goal_memory.memory_entries", goal_sql)
        self.assertNotIn("CREATE TABLE goal_memory.milestones", goal_sql)

        accessor_ddl = [
            statement
            for statement in database.statements
            if "CREATE FUNCTION goal_memory.runtime_data_directory()" in statement
        ]
        self.assertEqual(len(accessor_ddl), 1)
        accessor_sql = " ".join(accessor_ddl[0].split())
        for clause in (
            "CREATE ROLE goal_memory_attestation_owner NOLOGIN INHERIT NOSUPERUSER "
            "NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS",
            "GRANT pg_read_all_settings TO goal_memory_attestation_owner",
            "GRANT CREATE ON SCHEMA goal_memory TO goal_memory_attestation_owner",
            "GRANT goal_memory_attestation_owner TO CURRENT_USER WITH INHERIT FALSE, SET TRUE",
            "RETURNS text LANGUAGE sql STABLE SECURITY DEFINER",
            "SET search_path = pg_catalog, pg_temp",
            "SELECT pg_catalog.current_setting('data_directory')",
            "ALTER FUNCTION goal_memory.runtime_data_directory() OWNER TO goal_memory_attestation_owner",
            "REVOKE goal_memory_attestation_owner FROM CURRENT_USER",
            "REVOKE CREATE ON SCHEMA goal_memory FROM goal_memory_attestation_owner",
            "REVOKE ALL ON FUNCTION goal_memory.runtime_data_directory() FROM PUBLIC",
        ):
            self.assertIn(clause, accessor_sql)
        temporary_membership_grant = accessor_sql.index(
            "GRANT goal_memory_attestation_owner TO CURRENT_USER"
        )
        function_owner_transfer = accessor_sql.index(
            "ALTER FUNCTION goal_memory.runtime_data_directory() OWNER TO goal_memory_attestation_owner"
        )
        temporary_membership_revoke = accessor_sql.index(
            "REVOKE goal_memory_attestation_owner FROM CURRENT_USER"
        )
        self.assertLess(temporary_membership_grant, function_owner_transfer)
        self.assertLess(function_owner_transfer, temporary_membership_revoke)
        self.assertNotIn("pg_monitor", accessor_sql)
        self.assertNotIn("GRANT EXECUTE", accessor_sql)
        self.assertNotIn("goal_memory_reader", accessor_sql)
        self.assertNotIn("goal_memory_writer", accessor_sql)

        memory_entry_ddl = [
            statement
            for statement in database.statements
            if "CREATE TABLE goal_memory.memory_entries (" in statement
        ]
        self.assertEqual(len(memory_entry_ddl), 1)
        memory_entry_sql = " ".join(memory_entry_ddl[0].split())
        for clause in (
            "memory_id TEXT PRIMARY KEY",
            "principal_ref TEXT NOT NULL",
            "scope TEXT NOT NULL CHECK (scope IN ('global', 'project', 'role'))",
            "project_id TEXT",
            "goal_id TEXT",
            "role_keys TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[]",
            "content TEXT NOT NULL CHECK (char_length(content) BETWEEN 1 AND 16000)",
            "author_label TEXT NOT NULL",
            "content_sha256 CHAR(64) NOT NULL",
            "memory_entries_scope_fields_ck",
            "memory_entries_role_keys_ck",
        ):
            self.assertIn(clause, memory_entry_sql)
        self.assertIn("author_label IN ('assertion', 'observation', 'inference', 'unknown')", memory_entry_sql)
        self.assertIn("scope = 'global'", memory_entry_sql)
        self.assertIn("scope = 'project'", memory_entry_sql)
        self.assertIn("scope = 'role'", memory_entry_sql)
        self.assertIn("cardinality(role_keys) BETWEEN 1 AND 8", memory_entry_sql)
        self.assertNotIn("'verified'", memory_entry_sql)
        self.assertNotIn("'accepted_decision'", memory_entry_sql)

        source_ref_ddl = [
            statement
            for statement in database.statements
            if "CREATE TABLE goal_memory.memory_source_refs (" in statement
        ]
        self.assertEqual(len(source_ref_ddl), 1)
        source_ref_sql = " ".join(source_ref_ddl[0].split())
        for clause in (
            "memory_id TEXT NOT NULL",
            "ordinal SMALLINT NOT NULL CHECK (ordinal BETWEEN 0 AND 15)",
            "reference_type TEXT NOT NULL",
            "reference_id TEXT NOT NULL",
            "source_revision TEXT",
            "PRIMARY KEY (memory_id, ordinal)",
            "FOREIGN KEY (memory_id)",
            "ON DELETE RESTRICT",
            "'repo_file'",
            "'git_commit'",
            "'provider_operation'",
            "'message'",
            "'artifact'",
            "'external_uri'",
            "'other'",
        ):
            self.assertIn(clause, source_ref_sql)

        indexes = "\\n".join(
            statement
            for statement in database.statements
            if "CREATE INDEX memory_entries_" in statement or "CREATE UNIQUE INDEX memory_source_refs_" in statement
        )
        for index_name in (
            "memory_source_refs_identity_uidx",
            "memory_entries_principal_scope_created_idx",
            "memory_entries_project_goal_created_idx",
            "memory_entries_role_keys_gin_idx",
            "memory_entries_content_fts_gin_idx",
            "memory_source_refs_lookup_idx",
        ):
            self.assertIn(index_name, indexes)
        self.assertIn("USING GIN (to_tsvector('simple', content))", indexes)
        self.assertIn("USING GIN (role_keys)", indexes)
        self.assertIn("COALESCE(source_revision, '')", indexes)

        immutable_triggers = "\\n".join(database.statements)
        self.assertIn("CREATE TRIGGER memory_entries_are_immutable", immutable_triggers)
        self.assertIn("CREATE TRIGGER memory_source_refs_are_immutable", immutable_triggers)
        self.assertIn("CREATE TABLE goal_memory.domain_events", immutable_triggers)
        projection_ddl = [
            statement
            for statement in database.statements
            if "CREATE TABLE goal_memory.memory_projection_states (" in statement
        ]
        self.assertEqual(len(projection_ddl), 1)
        self.assertNotIn("CREATE TABLE goal_memory.memory_projection", "\n".join(
            statement for statement in database.statements if "CREATE TABLE goal_memory.memory_entries (" in statement
        ))

        membership_ddl = [
            statement
            for statement in database.statements
            if "CREATE TABLE goal_memory.principals (" in statement
        ]
        self.assertEqual(len(membership_ddl), 1)
        membership_sql = " ".join(membership_ddl[0].split())
        for relation in (
            "principals",
            "tenants",
            "projects",
            "tenant_memberships",
            "tenant_membership_revisions",
            "project_memberships",
            "project_membership_revisions",
            "domain_events",
        ):
            self.assertIn(f"CREATE TABLE goal_memory.{relation} (", membership_sql)
        for clause in (
            "CONSTRAINT principals_issuer_subject_uidx UNIQUE (issuer, subject)",
            "CONSTRAINT projects_tenant_fk",
            "CONSTRAINT tenant_memberships_identity_uidx UNIQUE (tenant_id, principal_ref)",
            "CONSTRAINT tenant_membership_revisions_identity_state_uidx",
            "FOREIGN KEY (membership_ref, current_revision, state)",
            "DEFERRABLE INITIALLY DEFERRED",
            "tenant_role IN ('member', 'tenant_owner')",
            "CONSTRAINT project_memberships_identity_uidx UNIQUE (project_id, principal_ref)",
            "project_permission IN ('reader', 'contributor', 'maintainer')",
            "CONSTRAINT project_membership_revisions_identity_state_uidx",
            "CONSTRAINT domain_events_project_idempotency_uidx",
            "UNIQUE (project_id, idempotency_key)",
            "request_digest CHAR(64)",
            "source_refs JSONB",
            "result_ref JSONB",
            "database_generation TEXT NOT NULL",
            "writer_generation TEXT NOT NULL",
            "committed_at TIMESTAMPTZ",
            "CREATE TRIGGER tenant_membership_revisions_are_immutable",
            "CREATE TRIGGER project_membership_revisions_are_immutable",
            "CREATE TRIGGER domain_events_are_immutable",
        ):
            self.assertIn(clause, membership_sql)
        self.assertNotIn("CREATE TABLE goal_memory.memory_entries", membership_sql)


if __name__ == "__main__":
    unittest.main()

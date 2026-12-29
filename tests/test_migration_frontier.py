"""Synthetic contract tests for read-only migration-frontier inspection."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.migrations import (
    Migration,
    MigrationDriftError,
    load_migrations,
    read_migration_frontier,
)


class ReadOnlyLedgerTransaction:
    """Synthetic transaction; it returns ledger rows but never writes."""

    def __init__(self, rows: list[dict[str, object]]) -> None:
        self.rows = rows
        self.read_statements: list[str] = []

    def execute(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> object:
        raise AssertionError("frontier inspection must not execute SQL writes")

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> list[dict[str, object]]:
        if "FROM goal_memory.schema_migrations" not in statement:
            raise AssertionError("unexpected synthetic SQL")
        self.read_statements.append(statement)
        return [dict(row) for row in self.rows]


class MigrationFrontierTests(unittest.TestCase):
    def make_bundle(self, directory: Path) -> tuple[Migration, ...]:
        (directory / "0001_initial.sql").write_text("SELECT 1;\n", encoding="utf-8")
        (directory / "0002_next.sql").write_text("SELECT 2;\n", encoding="utf-8")
        return load_migrations(directory)

    def test_complete_frontier_is_read_without_writes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            migrations = self.make_bundle(directory)
            tx = ReadOnlyLedgerTransaction(
                [
                    {"version": item.version, "name": item.name, "checksum": item.checksum}
                    for item in migrations
                ]
            )

            frontier = read_migration_frontier(tx, directory)

            self.assertEqual(frontier.current_version, 2)
            self.assertEqual(frontier.expected_version, 2)
            self.assertTrue(frontier.complete)
            self.assertEqual(len(tx.read_statements), 1)

    def test_partial_prefix_is_reported_not_mutated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            first, _ = self.make_bundle(directory)
            tx = ReadOnlyLedgerTransaction(
                [{"version": first.version, "name": first.name, "checksum": first.checksum}]
            )

            frontier = read_migration_frontier(tx, directory)

            self.assertEqual(frontier.current_version, 1)
            self.assertEqual(frontier.expected_version, 2)
            self.assertFalse(frontier.complete)
            self.assertEqual(len(tx.read_statements), 1)

    def test_empty_migration_bundle_is_not_schema_ready(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            tx = ReadOnlyLedgerTransaction([])

            frontier = read_migration_frontier(tx, directory)

            self.assertEqual(frontier.current_version, 0)
            self.assertEqual(frontier.expected_version, 0)
            self.assertFalse(frontier.complete)
            self.assertEqual(len(tx.read_statements), 1)

    def test_checksum_drift_fails_closed_before_any_write(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            first, _ = self.make_bundle(directory)
            tx = ReadOnlyLedgerTransaction(
                [{"version": 1, "name": first.name, "checksum": "0" * 64}]
            )

            with self.assertRaises(MigrationDriftError):
                read_migration_frontier(tx, directory)

            self.assertEqual(len(tx.read_statements), 1)


if __name__ == "__main__":
    unittest.main()

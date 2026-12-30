"""Synthetic contract tests for the scoped Goal-record read projection."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.postgres import read_goal_record_head


class SyntheticGoalTransaction:
    """A deterministic transaction double; it is not PostgreSQL."""

    def __init__(self, row: dict[str, object]) -> None:
        self.row = dict(row)
        self.queries: list[tuple[str, tuple[object, ...]]] = []

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        raise AssertionError("the Goal read projection must not mutate state")

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> list[dict[str, object]]:
        self.queries.append((statement, parameters))
        if parameters == ("project-a", "goal-a"):
            return [dict(self.row)]
        return []


class GoalRecordReadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.row = {
            "goal_id": "goal-a",
            "project_id": "project-a",
            "lifecycle_state": "active",
            "current_revision": 3,
            "owner_principal_ref": "principal-owner",
            "title": "Deliver a verified Goal Memory MVP",
            "outcome": "A consumer can read the current authorized Goal revision.",
            "source_ref_type": "repo_file",
            "source_ref_id": "docs/IMPLEMENTATION_TASK_REGISTER.md",
            "source_ref_revision": "1f89db9e74a0e86f7302f013bd038a10bdd9b3fc",
            "change_reason": "Initial Goal read contract fixture",
        }
        self.tx = SyntheticGoalTransaction(self.row)

    def test_reads_only_the_current_revision_in_the_requested_project(self) -> None:
        result = read_goal_record_head(
            self.tx, project_id="project-a", goal_id="goal-a"
        )

        self.assertEqual(result, self.row)
        self.assertEqual(len(self.tx.queries), 1)
        statement, parameters = self.tx.queries[0]
        self.assertEqual(parameters, ("project-a", "goal-a"))
        self.assertIn("revision.revision = goal.current_revision", statement)
        self.assertIn("WHERE goal.project_id = %s", statement)
        self.assertIn("AND goal.goal_id = %s", statement)

    def test_other_project_and_missing_goal_both_return_none(self) -> None:
        other_project = read_goal_record_head(
            self.tx, project_id="project-b", goal_id="goal-a"
        )
        missing_goal = read_goal_record_head(
            self.tx, project_id="project-a", goal_id="missing"
        )

        self.assertIsNone(other_project)
        self.assertIsNone(missing_goal)
        self.assertEqual(len(self.tx.queries), 2)
        self.assertEqual(self.tx.queries[0][1], ("project-b", "goal-a"))
        self.assertEqual(self.tx.queries[1][1], ("project-a", "missing"))


if __name__ == "__main__":
    unittest.main()

"""Synthetic contract tests for scoped Goal-record read projections."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.postgres import (
    GoalProjectLookupInvalidError,
    read_goal_project_id,
    read_goal_record_details,
    read_goal_record_head,
)


class SyntheticGoalTransaction:
    """A deterministic transaction double; it is not PostgreSQL."""

    def __init__(
        self,
        row: dict[str, object],
        *,
        metrics: tuple[dict[str, object], ...] = (),
        observations: tuple[dict[str, object], ...] = (),
        criteria: tuple[dict[str, object], ...] = (),
    ) -> None:
        self.row = dict(row)
        self.metrics = [dict(item) for item in metrics]
        self.observations = [dict(item) for item in observations]
        self.criteria = [dict(item) for item in criteria]
        self.queries: list[tuple[str, tuple[object, ...]]] = []

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        raise AssertionError("the Goal read projection must not mutate state")

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> list[dict[str, object]]:
        self.queries.append((statement, parameters))
        if parameters[:2] != ("project-a", "goal-a"):
            return []
        if "JOIN goal_memory.goal_revisions AS revision" in statement:
            return [dict(self.row)]
        if "FROM goal_memory.goal_metric_observations AS observation" in statement:
            return [dict(item) for item in self.observations]
        if "FROM goal_memory.goal_metrics AS metric" in statement:
            return [dict(item) for item in self.metrics]
        if "FROM goal_memory.goal_acceptance_criteria AS criterion" in statement:
            return [dict(item) for item in self.criteria]
        raise AssertionError(f"unexpected Goal projection SQL: {statement}")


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
            "source_ref_revision": "de26594e731659a784490e27be79f882ef3fcdf5",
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

    def test_reads_metric_history_observations_and_criteria_with_provenance(self) -> None:
        metrics = (
            {
                "goal_id": "goal-a",
                "metric_id": "productive_pages",
                "metric_revision": 1,
                "defined_in_goal_revision": 2,
                "name": "Productive pages",
                "definition": "Accepted pages advanced in the rolling window.",
                "target_spec": {"gte": 20},
                "unit": "pages",
                "window_spec": {"minutes": 10},
                "source_ref_type": "repo_file",
                "source_ref_id": "docs/goal-contract.md",
                "source_ref_revision": "goal-revision-2",
            },
            {
                "goal_id": "goal-a",
                "metric_id": "productive_pages",
                "metric_revision": 2,
                "defined_in_goal_revision": 3,
                "name": "Productive pages",
                "definition": "Accepted pages advanced in the rolling window.",
                "target_spec": {"gte": 22},
                "unit": "pages",
                "window_spec": {"minutes": 10},
                "source_ref_type": "git_commit",
                "source_ref_id": "metric-definition-update",
                "source_ref_revision": "2",
            },
        )
        observations = (
            {
                "observation_id": "obs-1",
                "goal_id": "goal-a",
                "metric_id": "productive_pages",
                "metric_revision": 1,
                "value": 21,
                "unit": "pages",
                "measured_at": "2026-12-29T10:00:00Z",
                "period_start": "2026-12-29T09:50:00Z",
                "period_end": "2026-12-29T10:00:00Z",
                "source_ref_type": "provider_operation",
                "source_ref_id": "run-1",
                "source_ref_revision": "receipt-1",
            },
            {
                "observation_id": "obs-2",
                "goal_id": "goal-a",
                "metric_id": "productive_pages",
                "metric_revision": 2,
                "value": 23,
                "unit": "pages",
                "measured_at": "2026-12-29T10:10:00Z",
                "period_start": "2026-12-29T10:00:00Z",
                "period_end": "2026-12-29T10:10:00Z",
                "source_ref_type": "provider_operation",
                "source_ref_id": "run-2",
                "source_ref_revision": "receipt-2",
            },
        )
        criteria = (
            {
                "goal_id": "goal-a",
                "criterion_id": "usable-read-path",
                "criterion_revision": 1,
                "defined_in_goal_revision": 2,
                "criterion_kind": "success",
                "statement": "A scoped Goal read returns its authoritative revision.",
                "source_ref_type": "repo_file",
                "source_ref_id": "docs/goal-contract.md",
                "source_ref_revision": "goal-revision-2",
            },
            {
                "goal_id": "goal-a",
                "criterion_id": "no-cross-project-read",
                "criterion_revision": 2,
                "defined_in_goal_revision": 3,
                "criterion_kind": "guardrail",
                "statement": "A caller cannot read another project's Goal.",
                "source_ref_type": "repo_file",
                "source_ref_id": "docs/security-model.md",
                "source_ref_revision": "guardrail-revision-2",
            },
        )
        tx = SyntheticGoalTransaction(
            self.row, metrics=metrics, observations=observations, criteria=criteria
        )

        result = read_goal_record_details(
            tx, project_id="project-a", goal_id="goal-a"
        )

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result["goal_id"], "goal-a")
        self.assertEqual(result["current_revision"], 3)
        self.assertEqual(result["metrics"], list(metrics))
        self.assertEqual(result["observations"], list(observations))
        self.assertEqual(result["acceptance_criteria"], list(criteria))
        self.assertEqual(result["metrics"][1]["metric_revision"], 2)
        self.assertEqual(result["observations"][1]["metric_revision"], 2)
        self.assertEqual(
            result["observations"][1]["measured_at"], "2026-12-29T10:10:00Z"
        )
        self.assertEqual(result["metrics"][1]["window_spec"], {"minutes": 10})
        self.assertEqual(
            result["acceptance_criteria"][1]["criterion_kind"], "guardrail"
        )
        self.assertEqual(
            result["acceptance_criteria"][1]["criterion_revision"], 2
        )
        self.assertEqual(len(tx.queries), 4)
        self.assertTrue(all(q[1] == ("project-a", "goal-a") for q in tx.queries))
        self.assertIn(
            "metric.metric_revision = observation.metric_revision",
            tx.queries[2][0],
        )
        self.assertIn("WHERE goal.project_id = %s", tx.queries[1][0])
        self.assertIn("ORDER BY observation.measured_at", tx.queries[2][0])

    def test_missing_or_cross_project_goal_skips_all_detail_queries(self) -> None:
        other_project = read_goal_record_details(
            self.tx, project_id="project-b", goal_id="goal-a"
        )
        missing_goal = read_goal_record_details(
            self.tx, project_id="project-a", goal_id="missing"
        )

        self.assertIsNone(other_project)
        self.assertIsNone(missing_goal)
        self.assertEqual(len(self.tx.queries), 2)
        self.assertIn(
            "JOIN goal_memory.goal_revisions AS revision", self.tx.queries[0][0]
        )
        self.assertIn(
            "JOIN goal_memory.goal_revisions AS revision", self.tx.queries[1][0]
        )

    def test_bounded_bootstrap_details_use_current_definitions_and_report_truncation(self) -> None:
        metrics = tuple(
            {"metric_id": f"metric-{index}", "metric_revision": 2}
            for index in range(3)
        )
        observations = tuple(
            {
                "observation_id": f"observation-{index}",
                "metric_id": f"metric-{index}",
                "metric_revision": 2,
                "measured_at": f"2027-01-01T10:0{index}:00Z",
            }
            for index in range(3)
        )
        criteria = tuple(
            {
                "criterion_id": f"criterion-{index}",
                "criterion_revision": 2,
                "criterion_kind": "success",
            }
            for index in range(3)
        )
        tx = SyntheticGoalTransaction(
            self.row, metrics=metrics, observations=observations, criteria=criteria
        )

        result = read_goal_record_details(
            tx, project_id="project-a", goal_id="goal-a", max_collection_items=2
        )

        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result["metrics"], list(metrics[:2]))
        self.assertEqual(result["observations"], list(observations[:2]))
        self.assertEqual(result["acceptance_criteria"], list(criteria[:2]))
        self.assertEqual(
            result["truncation"],
            {"metrics": True, "observations": True, "acceptance_criteria": True},
        )
        self.assertEqual(len(tx.queries), 4)
        metrics_query = tx.queries[1]
        observations_query = tx.queries[2]
        criteria_query = tx.queries[3]
        self.assertEqual(metrics_query[1], ("project-a", "goal-a", 3))
        self.assertIn("DISTINCT ON (metric.metric_id)", metrics_query[0])
        self.assertIn("metric.metric_revision DESC", metrics_query[0])
        self.assertEqual(observations_query[1], ("project-a", "goal-a", "goal-a", 3))
        self.assertIn("DISTINCT ON (observation.metric_id)", observations_query[0])
        self.assertIn("latest_metric.metric_revision = observation.metric_revision", observations_query[0])
        self.assertIn("observation.measured_at DESC", observations_query[0])
        self.assertEqual(criteria_query[1], ("project-a", "goal-a", 3))
        self.assertIn("DISTINCT ON (criterion.criterion_id)", criteria_query[0])
        self.assertIn("criterion.criterion_revision DESC", criteria_query[0])


class GoalProjectLookupTests(unittest.TestCase):
    class Transaction:
        def __init__(self, rows):
            self.rows = rows
            self.queries = []

        def fetch_all(self, statement, parameters=()):
            self.queries.append((statement, parameters))
            return self.rows

        def execute(self, statement, parameters=()):
            raise AssertionError("the Goal project lookup must remain read-only")

    def test_resolves_project_anchor_without_returning_goal_content(self):
        tx = self.Transaction([{"project_id": "project-a"}])

        result = read_goal_project_id(tx, goal_id="goal-a")

        self.assertEqual(result, "project-a")
        self.assertEqual(len(tx.queries), 1)
        statement, parameters = tx.queries[0]
        self.assertEqual(parameters, ("goal-a",))
        self.assertIn("SELECT project_id", statement)
        self.assertIn("WHERE goal_id = %s", statement)
        self.assertIn("LIMIT 2", statement)

    def test_missing_goal_is_non_disclosing(self):
        tx = self.Transaction([])

        self.assertIsNone(read_goal_project_id(tx, goal_id="missing"))
        self.assertEqual(tx.queries[0][1], ("missing",))

    def test_duplicate_or_malformed_project_anchor_fails_closed(self):
        for rows in (
            [{"project_id": "project-a"}, {"project_id": "project-a"}],
            [{"project_id": ""}],
            [{"project_id": None}],
        ):
            with self.subTest(rows=rows):
                with self.assertRaises(GoalProjectLookupInvalidError):
                    read_goal_project_id(self.Transaction(rows), goal_id="goal-a")

    def test_rejects_empty_goal_id_before_query(self):
        tx = self.Transaction([])

        with self.assertRaises(ValueError):
            read_goal_project_id(tx, goal_id=" ")
        self.assertEqual(tx.queries, [])


if __name__ == "__main__":
    unittest.main()

"""MCP application composition tests; adapters and returned records are synthetic."""
from __future__ import annotations

import json
import unittest
from unittest.mock import Mock, patch

from mcp import Client

from goal_memory_mcp.runtime import (
    AuthenticatedPrincipal,
    RuntimeAdapters,
    RuntimeAdaptersUnavailableError,
    create_server,
)
from goal_memory_mcp.server import main


class SyntheticPrincipalResolver:
    """Test-only trusted identity adapter; never used by the production entrypoint."""

    def __init__(self, principal: AuthenticatedPrincipal | None) -> None:
        self.principal = principal

    async def resolve_principal(self, context):
        return self.principal


class SyntheticGoalMemoryDatabase:
    """Test-only database fake; this is not PostgreSQL or Kaggle evidence."""

    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    async def read_bootstrap(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "evidence_class": "SYNTHETIC_TEST_FIXTURE",
            "goal": {"goal_id": kwargs["goal_id"], "revision": 1},
            "observation": {
                "source": "synthetic_test_fixture",
                "freshness": "UNKNOWN",
            },
            "task_limit": kwargs["task_limit"],
            "requirement_revision_count": len(
                kwargs["known_requirement_revisions"]
            ),
        }


def synthetic_adapters(
    principal: AuthenticatedPrincipal | None = None,
) -> tuple[RuntimeAdapters, SyntheticGoalMemoryDatabase]:
    database = SyntheticGoalMemoryDatabase()
    resolver = SyntheticPrincipalResolver(
        principal
        or AuthenticatedPrincipal(
            issuer="https://identity.invalid",
            subject="synthetic-subject",
            principal_ref="synthetic-principal",
        )
    )
    return RuntimeAdapters(database=database, principal_resolver=resolver), database


class MCPServerSmokeTest(unittest.IsolatedAsyncioTestCase):
    async def test_fixed_registry_and_bootstrap_call_use_injected_adapters(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(adapters)

        async with Client(server, mode="legacy", raise_exceptions=True) as client:
            self.assertEqual(client.server_info.name, "goal-memory-mcp")
            tools = await client.list_tools()
            self.assertEqual([tool.name for tool in tools.tools], ["goal.bootstrap"])

            result = await client.call_tool(
                "goal.bootstrap",
                {
                    "goal_id": "synthetic-goal-1",
                    "known_requirement_revisions": [
                        {"requirement_id": "req-1", "revision": 3}
                    ],
                    "task_limit": 7,
                },
            )

        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["goal"]["goal_id"], "synthetic-goal-1")
        self.assertEqual(payload["evidence_class"], "SYNTHETIC_TEST_FIXTURE")
        self.assertEqual(len(database.calls), 1)
        self.assertEqual(database.calls[0]["principal"].principal_ref, "synthetic-principal")
        self.assertEqual(database.calls[0]["task_limit"], 7)
        self.assertEqual(
            database.calls[0]["known_requirement_revisions"][0].requirement_id,
            "req-1",
        )

    async def test_unauthenticated_context_fails_before_database_access(self) -> None:
        adapters, database = synthetic_adapters(principal=None)
        adapters = RuntimeAdapters(
            database=database,
            principal_resolver=SyntheticPrincipalResolver(None),
        )
        server = create_server(adapters)

        async with Client(server, mode="legacy", raise_exceptions=False) as client:
            result = await client.call_tool(
                "goal.bootstrap", {"goal_id": "synthetic-goal-1"}
            )

        self.assertTrue(result.is_error)
        self.assertEqual(database.calls, [])

    async def test_invalid_revision_list_is_rejected_before_database_access(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(adapters)

        async with Client(server, mode="legacy", raise_exceptions=False) as client:
            result = await client.call_tool(
                "goal.bootstrap",
                {
                    "goal_id": "synthetic-goal-1",
                    "known_requirement_revisions": [
                        {"requirement_id": "req-1", "revision": 1},
                        {"requirement_id": "req-1", "revision": 2},
                    ],
                },
            )

        self.assertTrue(result.is_error)
        self.assertEqual(database.calls, [])


class MCPEntrypointTest(unittest.TestCase):
    def test_entrypoint_requires_adapters_instead_of_serving_empty_registry(self) -> None:
        with patch("goal_memory_mcp.server.Settings.from_env"):
            with self.assertRaises(RuntimeAdaptersUnavailableError):
                main()

    def test_entrypoint_uses_loopback_streamable_http_with_injected_adapters(self) -> None:
        adapters, _ = synthetic_adapters()
        server = Mock()
        with (
            patch("goal_memory_mcp.server.Settings.from_env") as load_settings,
            patch("goal_memory_mcp.server.create_server", return_value=server) as compose,
        ):
            main(adapters)

        load_settings.assert_called_once_with()
        compose.assert_called_once_with(adapters)
        server.run.assert_called_once_with(
            transport="streamable-http",
            host="127.0.0.1",
            port=8000,
        )


if __name__ == "__main__":
    unittest.main()

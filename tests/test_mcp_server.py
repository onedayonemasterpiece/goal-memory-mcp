"""MCP protocol and deterministic lifecycle smoke tests."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from mcp import Client

from goal_memory_mcp.server import main, mcp


class MCPServerSmokeTest(unittest.IsolatedAsyncioTestCase):
    async def test_initialize_list_tools_and_clean_shutdown(self) -> None:
        async with Client(mcp, mode="legacy", raise_exceptions=True) as client:
            self.assertEqual(client.server_info.name, "goal-memory-mcp")
            result = await client.list_tools()
            self.assertEqual(result.tools, [])

        # The client is no longer usable after its async context has exited.
        with self.assertRaises(RuntimeError):
            await client.list_tools()

    def test_entrypoint_uses_loopback_streamable_http(self) -> None:
        with patch.object(mcp, "run") as run:
            main()

        run.assert_called_once_with(
            transport="streamable-http",
            host="127.0.0.1",
            port=8000,
        )


if __name__ == "__main__":
    unittest.main()

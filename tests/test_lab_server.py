"""Protocol and safety tests for the isolated Goal Memory MCP Lab."""
from __future__ import annotations

import hashlib
import json
import unittest

from mcp import Client
from starlette.testclient import TestClient

from goal_memory_mcp.lab_server import RequestGuard, create_app, mcp


class LabMCPProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_three_fixed_tools_are_advertised(self) -> None:
        async with Client(mcp, mode="legacy", raise_exceptions=False) as client:
            result = await client.list_tools()
        self.assertEqual(
            [tool.name for tool in result.tools], ["lab_info", "ping", "echo", "send_payload"]
        )

    async def test_lab_info_discloses_no_production_connections(self) -> None:
        async with Client(mcp, mode="legacy", raise_exceptions=False) as client:
            result = await client.call_tool("lab_info", {})
        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["name"], "Goal Memory MCP Lab")
        self.assertFalse(payload["production_goal_memory_connected"])
        self.assertFalse(payload["postgres_connected"])
        self.assertFalse(payload["kaggle_worker_connected"])

    async def test_ping_round_trip_preserves_nonce(self) -> None:
        nonce = "gm-lab-test-20270101-001"
        async with Client(mcp, mode="legacy", raise_exceptions=False) as client:
            result = await client.call_tool("ping", {"nonce": nonce})
        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["response"], "pong")
        self.assertEqual(payload["nonce"], nonce)
        self.assertEqual(payload["nonce_sha256"], hashlib.sha256(nonce.encode()).hexdigest())

    async def test_echo_is_bounded_and_reports_no_persistence(self) -> None:
        message = "ChatGPT MCP connector smoke test"
        async with Client(mcp, mode="legacy", raise_exceptions=False) as client:
            result = await client.call_tool("echo", {"message": message})
        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["message"], message)
        self.assertEqual(payload["persisted"], False)
        self.assertEqual(payload["forwarded"], False)
        self.assertEqual(payload["sha256"], hashlib.sha256(message.encode()).hexdigest())

    def test_http_health_endpoint(self) -> None:
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            response = client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["component"], "goal-memory-mcp-lab")

    def test_public_mcp_host_allowlist_rejects_unexpected_host(self) -> None:
        with TestClient(create_app(), base_url="http://attacker.example") as client:
            response = client.get("/mcp")
        self.assertEqual(response.status_code, 421)


class LabRequestGuardTests(unittest.IsolatedAsyncioTestCase):
    async def test_rate_limit_is_bounded(self) -> None:
        async def ok_app(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        guard = RequestGuard(ok_app, max_requests=2, window_seconds=60)
        statuses = []
        for _ in range(3):
            sent = []

            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}

            async def send(message):
                sent.append(message)

            await guard(
                {"type": "http", "method": "GET", "path": "/mcp", "headers": []},
                receive,
                send,
            )
            statuses.append(next(x["status"] for x in sent if x["type"] == "http.response.start"))
        self.assertEqual(statuses, [200, 200, 429])

    async def test_oversized_mcp_post_is_rejected_before_application(self) -> None:
        called = False

        async def app(scope, receive, send):
            nonlocal called
            called = True

        guard = RequestGuard(app, max_body_bytes=8)
        sent = []

        async def receive():
            return {"type": "http.request", "body": b"x" * 9, "more_body": False}

        async def send(message):
            sent.append(message)

        await guard(
            {"type": "http", "method": "POST", "path": "/mcp", "headers": []},
            receive,
            send,
        )
        self.assertFalse(called)
        self.assertEqual(
            next(x["status"] for x in sent if x["type"] == "http.response.start"),
            413,
        )


if __name__ == "__main__":
    unittest.main()

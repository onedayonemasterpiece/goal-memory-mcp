"""Isolated, stateless MCP connector lab; never loads production Goal Memory runtime."""
from __future__ import annotations

import hashlib
import os
import time
from collections import deque
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from starlette.requests import Request
from starlette.responses import JSONResponse

_SERVER_NAME = "Goal Memory MCP Lab"
_BUILD_SHA = os.environ.get("GOAL_MEMORY_LAB_BUILD", "unversioned")
_MAX_BODY_BYTES = 16 * 1024
_MAX_REQUESTS_PER_MINUTE = 90

mcp = MCPServer(
    name="goal-memory-mcp-lab",
    title=_SERVER_NAME,
    version="0.1.0",
    instructions=(
        "Isolated test connector only. The available tools are harmless "
        "metadata, nonce ping and bounded text echo. No Goal Memory production "
        "data or worker channel is connected."
    ),
    log_level=None,
)


@mcp.tool()
def lab_info() -> dict[str, Any]:
    """Return static identity and capability information for this test server."""
    return {
        "name": _SERVER_NAME,
        "purpose": "ChatGPT custom MCP transport and tool-discovery smoke test",
        "build_sha": _BUILD_SHA,
        "transport": "MCP Streamable HTTP",
        "production_goal_memory_connected": False,
        "postgres_connected": False,
        "kaggle_worker_connected": False,
        "tools": ["lab_info", "ping", "echo"],
    }


@mcp.tool()
def ping(
    nonce: Annotated[
        str,
        Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._:-]+$"),
    ],
) -> dict[str, str]:
    """Return pong with the exact caller nonce and a deterministic digest."""
    digest = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    return {"response": "pong", "nonce": nonce, "nonce_sha256": digest}


@mcp.tool()
def echo(
    message: Annotated[str, Field(min_length=1, max_length=128)],
) -> dict[str, Any]:
    """Echo one short text value; no value is persisted or forwarded."""
    encoded = message.encode("utf-8")
    return {
        "message": message,
        "character_count": len(message),
        "utf8_bytes": len(encoded),
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "persisted": False,
        "forwarded": False,
    }


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_: Request) -> JSONResponse:
    return JSONResponse(
        {"status": "ok", "component": "goal-memory-mcp-lab", "build_sha": _BUILD_SHA}
    )


class RequestGuard:
    """Small in-process guard for the public, deliberately tiny MCP surface."""

    def __init__(
        self,
        app: Any,
        *,
        max_requests: int = _MAX_REQUESTS_PER_MINUTE,
        window_seconds: float = 60.0,
        max_body_bytes: int = _MAX_BODY_BYTES,
    ) -> None:
        self.app = app
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_body_bytes = max_body_bytes
        self.requests: deque[float] = deque()

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http" or scope.get("path") not in {"/mcp", "/mcp/"}:
            await self.app(scope, receive, send)
            return

        now = time.monotonic()
        cutoff = now - self.window_seconds
        while self.requests and self.requests[0] <= cutoff:
            self.requests.popleft()
        if len(self.requests) >= self.max_requests:
            response = JSONResponse({"error": "rate_limit_exceeded"}, status_code=429)
            await response(scope, receive, send)
            return
        self.requests.append(now)

        if scope.get("method") != "POST":
            await self.app(scope, receive, send)
            return

        content_length = next(
            (
                value.decode("latin-1")
                for name, value in scope.get("headers", [])
                if name.lower() == b"content-length"
            ),
            None,
        )
        if content_length is not None:
            try:
                if int(content_length) > self.max_body_bytes:
                    response = JSONResponse(
                        {"error": "request_too_large"}, status_code=413
                    )
                    await response(scope, receive, send)
                    return
            except ValueError:
                response = JSONResponse(
                    {"error": "invalid_content_length"}, status_code=400
                )
                await response(scope, receive, send)
                return

        buffered: list[dict[str, Any]] = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                buffered.append(message)
                break
            if message["type"] == "http.request":
                size += len(message.get("body", b""))
                if size > self.max_body_bytes:
                    response = JSONResponse(
                        {"error": "request_too_large"}, status_code=413
                    )
                    await response(scope, receive, send)
                    return
                buffered.append(message)
                if not message.get("more_body", False):
                    break
            else:
                buffered.append(message)

        async def replay_receive() -> dict[str, Any]:
            if buffered:
                return buffered.pop(0)
            return {"type": "http.disconnect"}

        await self.app(scope, replay_receive, send)


def create_app() -> RequestGuard:
    """Create the standalone ASGI app without touching production adapters."""
    transport_security = TransportSecuritySettings(
        allowed_hosts=[
            "127.0.0.1",
            "localhost",
            "identity.kenigevents.ru",
        ]
    )
    return RequestGuard(
        mcp.streamable_http_app(
            json_response=True,
            stateless_http=True,
            max_request_body_size=_MAX_BODY_BYTES,
            transport_security=transport_security,
        )
    )


def main() -> None:
    import uvicorn

    port = int(os.environ.get("GOAL_MEMORY_LAB_PORT", "7321"))
    if not 1 <= port <= 65535:
        raise ValueError("GOAL_MEMORY_LAB_PORT must be a valid TCP port")
    uvicorn.run(
        create_app(),
        host="127.0.0.1",
        port=port,
        access_log=False,
        server_header=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()

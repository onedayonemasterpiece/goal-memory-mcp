"""Runnable Streamable HTTP shell for the Goal Memory MCP server.

Domain tools, authentication, and PostgreSQL wiring are added by their
separately tracked implementation tasks. The initial listener is loopback-only.
"""
from __future__ import annotations

from mcp.server import MCPServer

from . import __version__

mcp = MCPServer(
    name="goal-memory-mcp",
    title="Goal Memory MCP",
    description="Goal Memory and Coordination MCP server.",
    version=__version__,
)


def main() -> None:
    """Run the local Streamable HTTP server on the loopback interface."""
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)

"""Runnable, fail-closed Streamable HTTP entrypoint for Goal Memory MCP."""
from __future__ import annotations

from .config import Settings
from .runtime import RuntimeAdapters, RuntimeAdaptersUnavailableError, create_server


def main(adapters: RuntimeAdapters | None = None) -> None:
    """Run the authenticated application on loopback with explicitly injected ports.

    The production PostgreSQL and trusted-identity adapter factory is target-owned
    deployment work. Until that factory is configured, the console entrypoint
    refuses to serve an empty or unauthenticated tool registry.
    """
    Settings.from_env()
    if adapters is None:
        raise RuntimeAdaptersUnavailableError()

    server = create_server(adapters)
    server.run(transport="streamable-http", host="127.0.0.1", port=8000)

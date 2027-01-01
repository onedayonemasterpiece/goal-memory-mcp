"""Runnable, fail-closed Streamable HTTP entrypoint for Goal Memory MCP."""
from __future__ import annotations

from mcp.server.auth.settings import AuthSettings

from .config import Settings
from .runtime import RuntimeAdapters, RuntimeAdaptersUnavailableError, create_server
from .startup import PreparedPostgreSQLRuntime


def main(
    adapters: RuntimeAdapters | PreparedPostgreSQLRuntime | None = None,
) -> None:
    """Run the authenticated application with explicit, trusted adapters.

    Passing a PreparedPostgreSQLRuntime transfers the serving-pool lifetime to
    this entrypoint: both owned pools close when the server exits or startup
    fails. A bare RuntimeAdapters remains caller-owned. No target adapter,
    verifier, role, grant or application database is inferred by this function.
    """
    prepared = (
        adapters if isinstance(adapters, PreparedPostgreSQLRuntime) else None
    )
    settings = prepared.settings if prepared is not None else Settings.from_env()
    if adapters is None:
        raise RuntimeAdaptersUnavailableError()

    runtime_adapters = prepared.adapters if prepared is not None else adapters
    try:
        auth_settings = AuthSettings(
            issuer_url=settings.auth_issuer,
            resource_server_url=settings.auth_audience,
            validate_token_resource=True,
        )
        server = create_server(
            runtime_adapters, auth_settings=auth_settings, settings=settings
        )
        server.run(transport="streamable-http", host="127.0.0.1", port=8000)
    finally:
        if prepared is not None:
            prepared.close()

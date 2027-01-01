"""Runnable, fail-closed Streamable HTTP entrypoint for Goal Memory MCP."""
from __future__ import annotations

import importlib
import os

from mcp.server.auth.settings import AuthSettings

from .config import Settings
from .runtime import RuntimeAdapters, RuntimeAdaptersUnavailableError, create_server
from .startup import PreparedPostgreSQLRuntime


def _load_prepared_runtime_from_environment() -> PreparedPostgreSQLRuntime:
    """Load one trusted deployment factory; never infer or synthesize adapters."""
    reference = os.environ.get("GOAL_MEMORY_RUNTIME_FACTORY")
    if (
        not isinstance(reference, str)
        or not reference
        or len(reference) > 512
        or reference != reference.strip()
    ):
        raise RuntimeAdaptersUnavailableError()

    module_name, separator, attribute_name = reference.partition(":")
    module_parts = module_name.split(".")
    if (
        not separator
        or ":" in attribute_name
        or not module_name
        or not attribute_name
        or not all(part.isascii() and part.isidentifier() for part in module_parts)
        or not attribute_name.isascii()
        or not attribute_name.isidentifier()
    ):
        raise RuntimeAdaptersUnavailableError()

    try:
        factory = getattr(importlib.import_module(module_name), attribute_name)
        if not callable(factory):
            raise RuntimeAdaptersUnavailableError()
        prepared = factory()
    except RuntimeAdaptersUnavailableError:
        raise
    except Exception:
        raise RuntimeAdaptersUnavailableError() from None

    if not isinstance(prepared, PreparedPostgreSQLRuntime):
        raise RuntimeAdaptersUnavailableError()
    return prepared


def main(
    adapters: RuntimeAdapters | PreparedPostgreSQLRuntime | None = None,
) -> None:
    """Run the authenticated application with explicit, trusted adapters.

    A console launch resolves GOAL_MEMORY_RUNTIME_FACTORY as a trusted
    ``module:callable`` reference. The synchronous, zero-argument factory must
    return a PreparedPostgreSQLRuntime; its settings snapshot and owned-pool
    lifetime are then transferred to this entrypoint. Passing a prepared handle
    directly remains supported, while a bare RuntimeAdapters remains caller-owned.
    The factory is deployment code, never a request/tool input. No target
    adapter, verifier, role, grant or application database is inferred here.
    """
    prepared = (
        adapters if isinstance(adapters, PreparedPostgreSQLRuntime) else None
    )
    if adapters is None:
        prepared = _load_prepared_runtime_from_environment()
        adapters = prepared

    settings = prepared.settings if prepared is not None else Settings.from_env()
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

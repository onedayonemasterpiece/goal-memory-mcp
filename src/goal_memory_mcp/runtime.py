"""Injected Goal Memory application composition and its fixed read-only bootstrap tool."""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Protocol

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import __version__
from .config import Settings
from .errors import GoalMemoryError
from .migrations import MigrationDatabase
from .postgres import (
    PostgreSQLRuntimeDatabases,
    PsycopgGenerationBoundDatabase,
    read_principal_ref,
)


_REGISTERED_TOOL_NAMES = ("goal.bootstrap",)


class AuthenticationRequiredError(GoalMemoryError):
    """The authenticated transport did not provide an authorized principal."""

    code = "unauthenticated"

    def __init__(self) -> None:
        super().__init__("An authenticated Goal Memory principal is required.")


class AuthenticationUnavailableError(GoalMemoryError):
    """The trusted identity adapter could not establish request identity."""

    code = "authentication_unavailable"

    def __init__(self) -> None:
        super().__init__("The trusted identity source is unavailable.")


class SourceUnavailableError(GoalMemoryError):
    """The Goal Memory-owned database could not provide a current bootstrap view."""

    code = "source_unavailable"

    def __init__(self) -> None:
        super().__init__("The Goal Memory data source is unavailable.")


class RuntimeAdaptersUnavailableError(GoalMemoryError):
    """The executable entrypoint has no production adapters to compose."""

    code = "runtime_adapters_unavailable"

    def __init__(self) -> None:
        super().__init__("Goal Memory runtime adapters are not configured.")


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Identity resolved from trusted transport context, never tool arguments."""

    issuer: str
    subject: str
    principal_ref: str


@dataclass(frozen=True)
class RuntimeReadinessSnapshot:
    """Sanitized live observations supplied by the Goal Memory PG/runtime owner."""

    target_owner: str
    target_id: str
    database_name: str
    database_connected: bool
    database_generation: str
    writer_generation: str
    postgres_major_version: int
    schema_version: int
    schema_ready: bool
    extensions_ready: bool
    reader_pool_ready: bool
    writer_pool_ready: bool
    recovery_ready: bool
    indexing_worker_ready: bool


class KnownRequirementRevision(BaseModel):
    """A comparison hint; it never grants authority or records an acknowledgement."""

    requirement_id: str = Field(min_length=1, max_length=128)
    revision: int = Field(ge=1)


class PrincipalResolver(Protocol):
    """Trusted adapter that resolves the authenticated MCP request principal."""

    async def resolve_principal(
        self, access_token: AccessToken
    ) -> AuthenticatedPrincipal | None:
        """Map an SDK-verified access token to a provisioned Goal Memory principal."""


class PostgreSQLPrincipalResolver:
    """Lookup-only identity adapter over Goal Memory's read-only PG pool."""

    def __init__(
        self,
        database: PsycopgGenerationBoundDatabase,
        *,
        expected_issuer: str,
    ) -> None:
        if not isinstance(expected_issuer, str) or not expected_issuer.strip():
            raise ValueError("expected_issuer must be non-empty")
        if not database.read_only:
            raise ValueError("principal resolution requires the read-only database pool")
        self._database = database
        self._expected_issuer = expected_issuer

    async def resolve_principal(
        self, access_token: AccessToken
    ) -> AuthenticatedPrincipal | None:
        """Resolve only a verified exact issuer/subject pair; never provision it."""
        if not isinstance(access_token, AccessToken):
            return None
        claims = access_token.claims
        issuer = claims.get("iss") if isinstance(claims, Mapping) else None
        subject = access_token.subject
        if (
            not isinstance(issuer, str)
            or not issuer.strip()
            or issuer != self._expected_issuer
            or not isinstance(subject, str)
            or not subject.strip()
        ):
            return None

        try:
            principal_ref = await asyncio.to_thread(
                self._read_principal_ref, issuer, subject
            )
        except Exception:
            raise AuthenticationUnavailableError() from None
        if principal_ref is None:
            return None
        return AuthenticatedPrincipal(
            issuer=issuer,
            subject=subject,
            principal_ref=principal_ref,
        )

    def _read_principal_ref(self, issuer: str, subject: str) -> str | None:
        with self._database.transaction() as tx:
            return read_principal_ref(tx, issuer=issuer, subject=subject)


class GoalMemoryDatabase(MigrationDatabase, Protocol):
    """Goal Memory-owned PG adapter used by the typed bootstrap read path."""

    async def read_bootstrap(
        self,
        *,
        principal: AuthenticatedPrincipal,
        goal_id: str,
        known_requirement_revisions: tuple[KnownRequirementRevision, ...],
        task_limit: int,
    ) -> Mapping[str, Any]:
        """Read one authorized, bounded, coherent bootstrap projection."""

    async def read_readiness(self) -> RuntimeReadinessSnapshot:
        """Read live Goal Memory ownership, PG and runtime readiness.

        The owner adapter must verify the configured target/database identity,
        database and writer generations, PG compatibility, the exact contiguous
        checksummed Goal Memory schema frontier, required extensions, usable
        reader/writer pools, completed startup/recovery and worker attachment.
        Process liveness or an RKB-owned database must never satisfy this contract.
        """


@dataclass(frozen=True)
class RuntimeAdapters:
    """Explicit application ports; no global database, identity or RKB state."""

    database: GoalMemoryDatabase
    principal_resolver: PrincipalResolver
    token_verifier: TokenVerifier


def compose_postgres_runtime_adapters(
    database: GoalMemoryDatabase,
    postgres_databases: PostgreSQLRuntimeDatabases,
    token_verifier: TokenVerifier,
    *,
    settings: Settings,
) -> RuntimeAdapters:
    """Bind supplied application and verifier ports to the existing role pools.

    The verifier/provider and the GoalMemoryDatabase implementation remain
    explicit deployment-owned inputs. Principal lookup is bound only to the
    existing generation-attested READ ONLY reader; this function opens no pool,
    provisions no identity, and creates no fallback adapter or service.
    """
    reader = postgres_databases.reader
    writer = postgres_databases.writer
    if reader is writer:
        raise ValueError("Goal Memory reader and writer adapters must be distinct")
    if not reader.read_only:
        raise ValueError("Goal Memory principal lookup requires the read-only reader")
    if writer.read_only:
        raise ValueError("Goal Memory writer adapter must retain write capability")
    if token_verifier is None:
        raise ValueError("an explicitly configured MCP TokenVerifier is required")

    return RuntimeAdapters(
        database=database,
        principal_resolver=PostgreSQLPrincipalResolver(
            reader, expected_issuer=settings.auth_issuer
        ),
        token_verifier=token_verifier,
    )


def create_server(
    adapters: RuntimeAdapters, *, auth_settings: AuthSettings, settings: Settings
) -> MCPServer:
    """Compose the Goal Memory MCP application with a static tool allowlist."""
    server = MCPServer(
        name="goal-memory-mcp",
        title="Goal Memory MCP",
        description="Goal Memory and Coordination MCP server.",
        version=__version__,
        token_verifier=adapters.token_verifier,
        auth=auth_settings,
    )

    @server.tool(
        name=_REGISTERED_TOOL_NAMES[0],
        description=(
            "Read one bounded, authorized Goal and project context from Goal Memory. "
            "The authenticated principal is resolved by the trusted transport adapter."
        ),
    )
    async def goal_bootstrap(
        goal_id: Annotated[str, Field(min_length=1, max_length=128)],
        known_requirement_revisions: list[KnownRequirementRevision] | None = None,
        task_limit: Annotated[int, Field(ge=1, le=20)] = 12,
    ) -> dict[str, Any]:
        revisions = tuple(known_requirement_revisions or ())
        if len(revisions) > 64:
            raise ToolError(
                "known_requirement_revisions must contain at most 64 items."
            ) from None
        revision_ids = [item.requirement_id for item in revisions]
        if len(revision_ids) != len(set(revision_ids)):
            raise ToolError(
                "known_requirement_revisions must have unique requirement_id values."
            ) from None

        access_token = get_access_token()
        if not isinstance(access_token, AccessToken):
            raise ToolError(AuthenticationRequiredError().message) from None

        try:
            principal = await adapters.principal_resolver.resolve_principal(access_token)
        except Exception:
            raise ToolError(AuthenticationUnavailableError().message) from None
        if (
            not isinstance(principal, AuthenticatedPrincipal)
            or not principal.issuer.strip()
            or not principal.subject.strip()
            or not principal.principal_ref.strip()
        ):
            raise ToolError(AuthenticationRequiredError().message) from None

        try:
            result = await adapters.database.read_bootstrap(
                principal=principal,
                goal_id=goal_id,
                known_requirement_revisions=revisions,
                task_limit=task_limit,
            )
        except GoalMemoryError as exc:
            raise ToolError(exc.message) from None
        except Exception:
            raise ToolError(SourceUnavailableError().message) from None
        if not isinstance(result, Mapping):
            raise ToolError(SourceUnavailableError().message) from None
        return dict(result)

    @server.custom_route("/health/live", methods=["GET"])
    async def health_live(request: Request) -> JSONResponse:
        """Report process liveness only; never depend on the datastore."""
        return JSONResponse({"status": "live"})

    @server.custom_route("/health/ready", methods=["GET"])
    async def health_ready(request: Request) -> JSONResponse:
        """Report whether the owned PG/runtime and fixed tool surface are usable."""
        try:
            snapshot = await adapters.database.read_readiness()
        except Exception:
            return JSONResponse(
                {"status": "not_ready", "reason": "database_unavailable"},
                status_code=503,
            )

        if not isinstance(snapshot, RuntimeReadinessSnapshot):
            return JSONResponse(
                {"status": "not_ready", "reason": "readiness_snapshot_invalid"},
                status_code=503,
            )

        text_values = (
            snapshot.target_owner,
            snapshot.target_id,
            snapshot.database_name,
            snapshot.database_generation,
            snapshot.writer_generation,
        )
        boolean_values = (
            snapshot.database_connected,
            snapshot.schema_ready,
            snapshot.extensions_ready,
            snapshot.reader_pool_ready,
            snapshot.writer_pool_ready,
            snapshot.recovery_ready,
            snapshot.indexing_worker_ready,
        )
        integers_valid = (
            isinstance(snapshot.postgres_major_version, int)
            and not isinstance(snapshot.postgres_major_version, bool)
            and snapshot.postgres_major_version > 0
            and isinstance(snapshot.schema_version, int)
            and not isinstance(snapshot.schema_version, bool)
            and snapshot.schema_version >= 0
        )
        if (
            not all(isinstance(value, str) and value.strip() for value in text_values)
            or not all(isinstance(value, bool) for value in boolean_values)
            or not integers_valid
        ):
            return JSONResponse(
                {"status": "not_ready", "reason": "readiness_snapshot_invalid"},
                status_code=503,
            )

        checks = {
            "target_owner_matches": snapshot.target_owner == settings.target_owner,
            "target_id_matches": snapshot.target_id == settings.target_id,
            "database_name_matches": snapshot.database_name == settings.pg_database,
            "database_connected": snapshot.database_connected,
            "database_generation_matches": (
                snapshot.database_generation == settings.database_generation
            ),
            "writer_generation_matches": (
                snapshot.writer_generation == settings.writer_generation
            ),
            "postgres_major_version_matches": (
                snapshot.postgres_major_version == settings.pg_major_version
            ),
            "schema_ready": snapshot.schema_ready and snapshot.schema_version > 0,
            "extensions_ready": snapshot.extensions_ready,
            "reader_pool_ready": snapshot.reader_pool_ready,
            "writer_pool_ready": snapshot.writer_pool_ready,
            "recovery_ready": snapshot.recovery_ready,
            "indexing_worker_ready": snapshot.indexing_worker_ready,
            "tool_registry_ready": bool(_REGISTERED_TOOL_NAMES),
        }
        ready = all(checks.values())
        return JSONResponse(
            {
                "status": "ready" if ready else "not_ready",
                "database_generation": snapshot.database_generation,
                "writer_generation": snapshot.writer_generation,
                "postgres_major_version": snapshot.postgres_major_version,
                "schema_version": snapshot.schema_version,
                "registered_tools": list(_REGISTERED_TOOL_NAMES),
                "checks": checks,
            },
            status_code=200 if ready else 503,
        )

    return server

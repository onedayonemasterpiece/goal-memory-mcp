"""Injected Goal Memory application composition and its fixed read-only bootstrap tool."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Protocol

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from . import __version__
from .errors import GoalMemoryError
from .migrations import MigrationDatabase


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


@dataclass(frozen=True)
class RuntimeAdapters:
    """Explicit application ports; no global database, identity or RKB state."""

    database: GoalMemoryDatabase
    principal_resolver: PrincipalResolver
    token_verifier: TokenVerifier


def create_server(
    adapters: RuntimeAdapters, *, auth_settings: AuthSettings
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
        name="goal.bootstrap",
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

    return server

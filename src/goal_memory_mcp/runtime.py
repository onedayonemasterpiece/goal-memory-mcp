"""Injected Goal Memory application composition and its fixed MCP tools."""
from __future__ import annotations

import asyncio
from contextlib import AbstractContextManager
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Literal, Protocol

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.exceptions import MCPError
from pydantic import BaseModel, Field, ValidationError
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import __version__
from .config import Settings
from .errors import GoalMemoryError
from .migrations import MigrationDatabase, MigrationTransaction
from .memory_append import MemoryAppendCommand, MemorySourceReference
from .membership import MembershipListCommand, read_membership_page
from .postgres import (
    PostgreSQLLoginRoleMismatchError,
    PostgreSQLRuntimeDatabases,
    PostgreSQLTargetMismatchError,
    PsycopgGenerationBoundDatabase,
    read_principal_ref,
)


_REGISTERED_TOOL_NAMES = ("goal.bootstrap", "memory.append", "membership.list")


_STRICT_TOOL_MODELS = {
    "memory.append": MemoryAppendCommand,
    "membership.list": MembershipListCommand,
}


async def _reject_undeclared_memory_append_arguments(
    ctx: Any, call_next: Any
) -> Any:
    """Reject raw fields the pinned MCP SDK would otherwise silently ignore."""
    params = ctx.params
    if ctx.method == "tools/call" and isinstance(params, Mapping):
        tool_name = params.get("name")
        model = _STRICT_TOOL_MODELS.get(tool_name)
        raw_arguments = params.get("arguments")
        if model is not None and isinstance(raw_arguments, Mapping):
            undeclared = set(raw_arguments).difference(model.model_fields)
            if undeclared:
                raise MCPError(
                    code=-32602,
                    message=f"{tool_name} contains undeclared input properties.",
                )
    return await call_next(ctx)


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


class GoalMemoryBootstrapDatabase(MigrationDatabase, Protocol):
    """Goal Memory-owned adapter for its authorized, coherent bootstrap read."""

    async def read_bootstrap(
        self,
        *,
        principal: AuthenticatedPrincipal,
        goal_id: str,
        known_requirement_revisions: tuple[KnownRequirementRevision, ...],
        task_limit: int,
    ) -> Mapping[str, Any]:
        """Read one authorized, bounded, coherent bootstrap projection."""


class GoalMemoryDatabase(GoalMemoryBootstrapDatabase, Protocol):
    """Complete runtime-facing Goal Memory database composition."""

    async def read_readiness(self) -> RuntimeReadinessSnapshot:
        """Read live Goal Memory ownership, PG and runtime readiness."""

    async def list_memberships(
        self,
        *,
        principal: AuthenticatedPrincipal,
        command: MembershipListCommand,
    ) -> Mapping[str, Any]:
        """Read a bounded membership page using current tenant-owner authority."""

    async def append_memory(
        self,
        *,
        principal: AuthenticatedPrincipal,
        command: MemoryAppendCommand,
    ) -> Mapping[str, Any]:
        """Authorize and apply one command in a writer-generation-fenced transaction."""


class ReadinessUnavailableError(GoalMemoryError):
    """The configured Goal Memory reader/writer pools could not be attested."""

    code = "readiness_unavailable"

    def __init__(self) -> None:
        super().__init__("Goal Memory runtime readiness could not be verified.")


class PostgreSQLReadinessDatabase:
    """Compose app-owned capability checks with live, role-specific PG attestation.

    This wrapper opens no pools or stores. It reuses the already-created reader and
    writer pools, delegates bootstrap and migration transactions unchanged, and
    accepts extension, recovery and indexing readiness only from the existing
    application readiness port when its target and generations match the PG facts.
    A successful database connection never implies those conditions are ready.
    """

    def __init__(
        self,
        application_database: GoalMemoryDatabase,
        postgres_databases: PostgreSQLRuntimeDatabases,
        *,
        settings: Settings,
    ) -> None:
        self._application_database = application_database
        self._postgres_databases = postgres_databases
        self._settings = settings

    def transaction(self) -> AbstractContextManager[MigrationTransaction]:
        """Delegate the existing migration transaction boundary unchanged."""
        return self._application_database.transaction()

    async def read_bootstrap(
        self,
        *,
        principal: AuthenticatedPrincipal,
        goal_id: str,
        known_requirement_revisions: tuple[KnownRequirementRevision, ...],
        task_limit: int,
    ) -> Mapping[str, Any]:
        """Delegate the existing authorized application read unchanged."""
        return await self._application_database.read_bootstrap(
            principal=principal,
            goal_id=goal_id,
            known_requirement_revisions=known_requirement_revisions,
            task_limit=task_limit,
        )

    async def append_memory(
        self,
        *,
        principal: AuthenticatedPrincipal,
        command: MemoryAppendCommand,
    ) -> Mapping[str, Any]:
        """Delegate the typed append command to the same-target application adapter."""
        return await self._application_database.append_memory(
            principal=principal, command=command
        )

    async def list_memberships(
        self,
        *,
        principal: AuthenticatedPrincipal,
        command: MembershipListCommand,
    ) -> Mapping[str, Any]:
        """Recheck owner authority and page rows in one existing read-only PG snapshot."""
        return await asyncio.to_thread(
            self._read_membership_page, principal=principal, command=command
        )

    def _read_membership_page(
        self,
        *,
        principal: AuthenticatedPrincipal,
        command: MembershipListCommand,
    ) -> Mapping[str, Any]:
        with self._postgres_databases.reader.transaction() as tx:
            return read_membership_page(
                tx,
                project_id=command.project_id,
                actor_principal_ref=principal.principal_ref,
                command=command,
            )

    async def read_readiness(self) -> RuntimeReadinessSnapshot:
        """Compose source-owned capability checks with both live PG attestations."""
        try:
            reader, writer, application = await asyncio.gather(
                asyncio.to_thread(
                    self._postgres_databases.reader.read_runtime_attestation
                ),
                asyncio.to_thread(
                    self._postgres_databases.writer.read_runtime_attestation
                ),
                self._application_database.read_readiness(),
            )
        except PostgreSQLTargetMismatchError:
            raise
        except Exception:
            raise ReadinessUnavailableError() from None

        if not isinstance(application, RuntimeReadinessSnapshot):
            raise ReadinessUnavailableError()

        identity = reader.runtime_identity
        if (
            reader.database_name != writer.database_name
            or reader.data_directory != writer.data_directory
            or reader.postgres_major_version != writer.postgres_major_version
            or reader.runtime_identity != writer.runtime_identity
            or identity.target_owner != self._settings.target_owner
            or identity.target_id != self._settings.target_id
            or identity.database_generation != self._settings.database_generation
            or identity.writer_generation != self._settings.writer_generation
            or reader.database_name != self._settings.pg_database
            or reader.data_directory != self._settings.pg_data_dir
            or reader.postgres_major_version != self._settings.pg_major_version
            or application.target_owner != identity.target_owner
            or application.target_id != identity.target_id
            or application.database_name != reader.database_name
            or application.database_generation != identity.database_generation
            or application.writer_generation != identity.writer_generation
            or application.postgres_major_version != reader.postgres_major_version
        ):
            raise PostgreSQLTargetMismatchError()

        capability_flags = (
            application.extensions_ready,
            application.recovery_ready,
            application.indexing_worker_ready,
        )
        if not all(isinstance(value, bool) for value in capability_flags):
            raise ReadinessUnavailableError()

        same_frontier = reader.migration_frontier == writer.migration_frontier
        schema_version = min(
            reader.migration_frontier.current_version,
            writer.migration_frontier.current_version,
        )
        return RuntimeReadinessSnapshot(
            target_owner=identity.target_owner,
            target_id=identity.target_id,
            database_name=reader.database_name,
            database_connected=True,
            database_generation=identity.database_generation,
            writer_generation=identity.writer_generation,
            postgres_major_version=reader.postgres_major_version,
            schema_version=schema_version,
            schema_ready=(
                same_frontier and reader.schema_ready and writer.schema_ready
            ),
            extensions_ready=application.extensions_ready,
            reader_pool_ready=True,
            writer_pool_ready=True,
            recovery_ready=application.recovery_ready,
            indexing_worker_ready=application.indexing_worker_ready,
        )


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
        database=PostgreSQLReadinessDatabase(
            database, postgres_databases, settings=settings
        ),
        principal_resolver=PostgreSQLPrincipalResolver(
            reader, expected_issuer=settings.auth_issuer
        ),
        token_verifier=token_verifier,
    )


def _bootstrap_readiness_satisfied(
    snapshot: RuntimeReadinessSnapshot, settings: Settings
) -> bool:
    """Require the verified core PG/recovery contract for the metadata bootstrap.

    goal.bootstrap reads canonical records only. It does not depend on vector
    extensions or the indexing worker, whose readiness remains a separate
    capability and is still reported independently by /health/ready.
    """
    return (
        isinstance(snapshot, RuntimeReadinessSnapshot)
        and snapshot.target_owner == settings.target_owner
        and snapshot.target_id == settings.target_id
        and snapshot.database_name == settings.pg_database
        and snapshot.database_generation == settings.database_generation
        and snapshot.writer_generation == settings.writer_generation
        and isinstance(snapshot.postgres_major_version, int)
        and not isinstance(snapshot.postgres_major_version, bool)
        and snapshot.postgres_major_version == settings.pg_major_version
        and isinstance(snapshot.schema_version, int)
        and not isinstance(snapshot.schema_version, bool)
        and snapshot.schema_version > 0
        and snapshot.database_connected is True
        and snapshot.schema_ready is True
        and snapshot.reader_pool_ready is True
        and snapshot.writer_pool_ready is True
        and snapshot.recovery_ready is True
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
    # MCP SDK 2.4.1's generated ArgModelBase ignores unknown keys; middleware
    # sees the original tools/call params before that model is applied.
    server.middleware.append(_reject_undeclared_memory_append_arguments)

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
            readiness = await adapters.database.read_readiness()
            if not _bootstrap_readiness_satisfied(readiness, settings):
                raise SourceUnavailableError()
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

    @server.tool(
        name="memory.append",
        description=(
            "Append one typed, idempotent memory command to Goal Memory. "
            "The authenticated principal comes from the trusted transport; "
            "durability is reported only by the injected database adapter."
        ),
    )
    async def memory_append(
        idempotency_key: Annotated[str, Field(min_length=8, max_length=128)],
        scope: Literal["global", "project", "role"],
        content: Annotated[str, Field(min_length=1, max_length=16000)],
        author_label: Literal["assertion", "observation", "inference", "unknown"],
        project_id: Annotated[str, Field(min_length=1, max_length=128)] | None = None,
        goal_id: Annotated[str, Field(min_length=1, max_length=128)] | None = None,
        role_keys: Annotated[
            list[Annotated[str, Field(min_length=1, max_length=128)]],
            Field(max_length=8),
        ] | None = None,
        source_refs: Annotated[list[MemorySourceReference], Field(max_length=16)] | None = None,
    ) -> dict[str, Any]:
        try:
            command = MemoryAppendCommand(
                idempotency_key=idempotency_key,
                scope=scope,
                project_id=project_id,
                goal_id=goal_id,
                role_keys=role_keys,
                content=content,
                author_label=author_label,
                source_refs=source_refs or (),
            )
        except ValidationError:
            raise ToolError(
                "INVALID_ARGUMENT: The memory.append request is invalid."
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
            result = await adapters.database.append_memory(
                principal=principal, command=command
            )
        except GoalMemoryError as exc:
            raise ToolError(f"{exc.code.upper()}: {exc.message}") from None
        except Exception:
            raise ToolError(
                "SOURCE_UNAVAILABLE: The Goal Memory data source is unavailable."
            ) from None
        if not isinstance(result, Mapping):
            raise ToolError(
                "SOURCE_UNAVAILABLE: The Goal Memory data source is unavailable."
            ) from None
        return dict(result)

    @server.tool(
        name=_REGISTERED_TOOL_NAMES[2],
        description=(
            "List one bounded page of tenant or project memberships. "
            "The authenticated actor is resolved from the verified transport; "
            "current tenant-owner authority is rechecked in the read-only PG snapshot."
        ),
    )
    async def membership_list(
        project_id: Annotated[str, Field(min_length=1, max_length=128)],
        scope_kind: Literal["tenant", "project"],
        limit: Annotated[int, Field(ge=1, le=100)] = 50,
        cursor: Annotated[str, Field(max_length=2048)] | None = None,
    ) -> dict[str, Any]:
        try:
            command = MembershipListCommand.model_validate(
                {
                    "project_id": project_id,
                    "scope_kind": scope_kind,
                    "limit": limit,
                    "cursor": cursor,
                }
            )
        except ValidationError:
            raise ToolError(
                "INVALID_ARGUMENT: The membership.list request is invalid."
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
            result = await adapters.database.list_memberships(
                principal=principal, command=command
            )
        except GoalMemoryError as exc:
            raise ToolError(f"{exc.code.upper()}: {exc.message}") from None
        except Exception:
            raise ToolError(
                "SOURCE_UNAVAILABLE: The Goal Memory data source is unavailable."
            ) from None
        if not isinstance(result, Mapping):
            raise ToolError(
                "SOURCE_UNAVAILABLE: The Goal Memory data source is unavailable."
            ) from None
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
        except PostgreSQLTargetMismatchError:
            return JSONResponse(
                {"status": "not_ready", "reason": "database_target_mismatch"},
                status_code=503,
            )
        except PostgreSQLLoginRoleMismatchError:
            return JSONResponse(
                {
                    "status": "not_ready",
                    "reason": "database_login_role_mismatch",
                },
                status_code=503,
            )
        except ReadinessUnavailableError:
            return JSONResponse(
                {"status": "not_ready", "reason": "readiness_unavailable"},
                status_code=503,
            )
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

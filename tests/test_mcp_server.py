"""MCP application composition tests; adapters and returned records are synthetic."""
from __future__ import annotations

import json
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from mcp import Client
from mcp.shared.exceptions import MCPError
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from goal_memory_mcp.config import Settings
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.testclient import TestClient

from goal_memory_mcp.runtime import (
    AuthenticatedPrincipal,
    RuntimeAdapters,
    RuntimeAdaptersUnavailableError,
    RuntimeReadinessSnapshot,
    PostgreSQLLoginRoleMismatchError,
    PostgreSQLTargetMismatchError,
    ReadinessUnavailableError,
    create_server,
)
from goal_memory_mcp.server import main


AUTH_ISSUER = "https://identity.example.test"
AUTH_RESOURCE = "https://goal-memory.example.test/mcp"
SYNTHETIC_TOKEN = "synthetic-access-token"


def synthetic_access_token(
    token: str = SYNTHETIC_TOKEN,
    resource: str = AUTH_RESOURCE,
    expires_at: int | None = None,
) -> AccessToken:
    return AccessToken(
        token=token,
        client_id="synthetic-client",
        scopes=[],
        expires_at=expires_at,
        resource=resource,
        subject="synthetic-subject",
        claims={"iss": AUTH_ISSUER},
    )


def synthetic_auth_settings() -> AuthSettings:
    return AuthSettings(
        issuer_url=AUTH_ISSUER,
        resource_server_url=AUTH_RESOURCE,
        validate_token_resource=True,
    )


def synthetic_settings() -> Settings:
    return Settings.from_env(
        {
            "GOAL_MEMORY_TARGET_OWNER": "synthetic-owner",
            "GOAL_MEMORY_TARGET_ID": "synthetic-target",
            "GOAL_MEMORY_PG_SOCKET_DIR": "/run/goal-memory-test",
            "GOAL_MEMORY_PG_DATA_DIR": "/var/lib/goal-memory-test/pg",
            "GOAL_MEMORY_PG_DATABASE": "goal_memory_test",
            "GOAL_MEMORY_PG_READER_USER": "goal_memory_reader",
            "GOAL_MEMORY_PG_WRITER_USER": "goal_memory_writer",
            "GOAL_MEMORY_PG_MIGRATOR_USER": "goal_memory_migrator",
            "GOAL_MEMORY_DATABASE_GENERATION": "synthetic-db-generation",
            "GOAL_MEMORY_WRITER_GENERATION": "synthetic-writer-generation",
            "GOAL_MEMORY_PG_MAJOR_VERSION": "16",
            "GOAL_MEMORY_MIGRATIONS_DIR": "/opt/goal-memory-test/migrations",
            "GOAL_MEMORY_READER_POOL_SIZE": "2",
            "GOAL_MEMORY_WRITER_POOL_SIZE": "1",
            "GOAL_MEMORY_AUTH_ISSUER": AUTH_ISSUER,
            "GOAL_MEMORY_AUTH_AUDIENCE": AUTH_RESOURCE,
        }
    )


class SyntheticTokenVerifier:
    """Test-only bearer verifier; it is not a production identity provider."""

    async def verify_token(self, token: str) -> AccessToken | None:
        if token == SYNTHETIC_TOKEN:
            return synthetic_access_token()
        if token == "wrong-resource":
            return synthetic_access_token(
                token=token, resource="https://attacker.example/mcp"
            )
        if token == "expired":
            return synthetic_access_token(token=token, expires_at=1)
        return None


class SyntheticPrincipalResolver:
    """Test-only trusted identity adapter; never used by the production entrypoint."""

    def __init__(self, principal: AuthenticatedPrincipal | None) -> None:
        self.principal = principal
        self.access_tokens: list[AccessToken] = []

    async def resolve_principal(self, access_token: AccessToken):
        self.access_tokens.append(access_token)
        return self.principal


class SyntheticGoalMemoryDatabase:
    """Test-only database fake; this is not PostgreSQL or Kaggle evidence."""

    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.append_calls: list[dict[str, object]] = []
        self.membership_calls: list[dict[str, object]] = []
        self.readiness_calls = 0
        self.readiness_error: Exception | None = None
        self.readiness = RuntimeReadinessSnapshot(
            target_owner="synthetic-owner",
            target_id="synthetic-target",
            database_name="goal_memory_test",
            database_connected=True,
            database_generation="synthetic-db-generation",
            writer_generation="synthetic-writer-generation",
            postgres_major_version=16,
            schema_version=1,
            schema_ready=True,
            extensions_ready=True,
            reader_pool_ready=True,
            writer_pool_ready=True,
            recovery_ready=True,
            indexing_worker_ready=True,
        )

    async def read_bootstrap(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "evidence_class": "SYNTHETIC_TEST_FIXTURE",
            "goal": {"goal_id": kwargs["goal_id"], "revision": 1},
            "observation": {
                "source": "synthetic_test_fixture",
                "freshness": "UNKNOWN",
            },
            "task_limit": kwargs["task_limit"],
            "requirement_revision_count": len(
                kwargs["known_requirement_revisions"]
            ),
        }

    async def append_memory(self, **kwargs):
        self.append_calls.append(kwargs)
        command = kwargs["command"]
        return {
            "evidence_class": "SYNTHETIC_TEST_FIXTURE",
            "operation": "memory.append",
            "request_digest": command.request_digest,
            "content_sha256": command.content_sha256,
        }

    async def list_memberships(self, *, principal, command):
        self.membership_calls.append({"principal": principal, "command": command})
        result = {
            "evidence_class": "SYNTHETIC_TEST_FIXTURE",
            "scope_kind": command.scope_kind,
            "project_ref": command.project_id,
            "memberships": [],
            "next_cursor": None,
        }
        if command.scope_kind == "tenant":
            result["tenant_ref"] = "synthetic-tenant"
        return result

    async def read_readiness(self) -> RuntimeReadinessSnapshot:
        self.readiness_calls += 1
        if self.readiness_error is not None:
            raise self.readiness_error
        return self.readiness


def synthetic_adapters(
    principal: AuthenticatedPrincipal | None = None,
) -> tuple[RuntimeAdapters, SyntheticGoalMemoryDatabase]:
    database = SyntheticGoalMemoryDatabase()
    resolver = SyntheticPrincipalResolver(
        principal
        or AuthenticatedPrincipal(
            issuer="https://identity.invalid",
            subject="synthetic-subject",
            principal_ref="synthetic-principal",
        )
    )
    return RuntimeAdapters(
        database=database,
        principal_resolver=resolver,
        token_verifier=SyntheticTokenVerifier(),
    ), database


class MCPServerSmokeTest(unittest.IsolatedAsyncioTestCase):
    async def test_fixed_registry_and_bootstrap_call_use_injected_adapters(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=True) as client:
                self.assertEqual(client.server_info.name, "goal-memory-mcp")
                tools = await client.list_tools()
                self.assertEqual([tool.name for tool in tools.tools], ["goal.bootstrap", "memory.append", "membership.list"])

                result = await client.call_tool(
                    "goal.bootstrap",
                    {
                        "goal_id": "synthetic-goal-1",
                        "known_requirement_revisions": [
                            {"requirement_id": "req-1", "revision": 3}
                        ],
                        "task_limit": 7,
                    },
                )

        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["goal"]["goal_id"], "synthetic-goal-1")
        self.assertEqual(payload["evidence_class"], "SYNTHETIC_TEST_FIXTURE")
        self.assertEqual(len(database.calls), 1)
        self.assertEqual(database.calls[0]["principal"].principal_ref, "synthetic-principal")
        self.assertEqual(len(adapters.principal_resolver.access_tokens), 1)
        self.assertEqual(
            adapters.principal_resolver.access_tokens[0].subject,
            "synthetic-subject",
        )
        self.assertEqual(database.calls[0]["task_limit"], 7)
        self.assertEqual(
            database.calls[0]["known_requirement_revisions"][0].requirement_id,
            "req-1",
        )

    async def test_goal_bootstrap_rejects_undeclared_authority_before_identity_resolution(
        self,
    ) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with self.assertRaises(ExceptionGroup) as raised:
            with patch(
                "goal_memory_mcp.runtime.get_access_token",
                return_value=synthetic_access_token(),
            ):
                async with Client(
                    server, mode="legacy", raise_exceptions=False
                ) as client:
                    await client.call_tool(
                        "goal.bootstrap",
                        {
                            "goal_id": "synthetic-goal-1",
                            "principal_ref": "attacker-selected-principal",
                        },
                    )

        nested = [raised.exception]
        protocol_errors = []
        while nested:
            error = nested.pop()
            if isinstance(error, BaseExceptionGroup):
                nested.extend(error.exceptions)
            else:
                protocol_errors.append(error)
        self.assertTrue(
            any(
                isinstance(error, MCPError) and error.code == -32602
                for error in protocol_errors
            )
        )
        self.assertEqual(database.readiness_calls, 0)
        self.assertEqual(database.calls, [])
        self.assertEqual(adapters.principal_resolver.access_tokens, [])

    async def test_goal_bootstrap_rejects_undeclared_nested_requirement_fields_before_identity_resolution(
        self,
    ) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with self.assertRaises(ExceptionGroup) as raised:
            with patch(
                "goal_memory_mcp.runtime.get_access_token",
                return_value=synthetic_access_token(),
            ):
                async with Client(
                    server, mode="legacy", raise_exceptions=False
                ) as client:
                    await client.call_tool(
                        "goal.bootstrap",
                        {
                            "goal_id": "synthetic-goal-1",
                            "known_requirement_revisions": [
                                {
                                    "requirement_id": "req-1",
                                    "revision": 1,
                                    "principal_ref": "attacker-selected-principal",
                                }
                            ],
                        },
                    )

        nested = [raised.exception]
        protocol_errors = []
        while nested:
            error = nested.pop()
            if isinstance(error, BaseExceptionGroup):
                nested.extend(error.exceptions)
            else:
                protocol_errors.append(error)
        self.assertTrue(
            any(
                isinstance(error, MCPError) and error.code == -32602
                for error in protocol_errors
            )
        )
        self.assertEqual(database.readiness_calls, 0)
        self.assertEqual(database.calls, [])
        self.assertEqual(adapters.principal_resolver.access_tokens, [])

    async def test_membership_list_is_authenticated_bounded_and_exposes_only_fixed_fields(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                tools = await client.list_tools()
                list_tool = next(
                    tool for tool in tools.tools if tool.name == "membership.list"
                )
                properties = list_tool.input_schema["properties"]
                self.assertEqual(
                    set(properties), {"project_id", "scope_kind", "limit", "cursor"}
                )
                result = await client.call_tool(
                    "membership.list",
                    {
                        "project_id": "synthetic-project",
                        "scope_kind": "tenant",
                        "limit": 7,
                    },
                )

        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["evidence_class"], "SYNTHETIC_TEST_FIXTURE")
        self.assertEqual(payload["tenant_ref"], "synthetic-tenant")
        self.assertEqual(len(database.membership_calls), 1)
        call = database.membership_calls[0]
        self.assertEqual(call["principal"].principal_ref, "synthetic-principal")
        self.assertEqual(call["command"].project_id, "synthetic-project")
        self.assertEqual(call["command"].scope_kind, "tenant")
        self.assertEqual(call["command"].limit, 7)
        self.assertEqual(len(adapters.principal_resolver.access_tokens), 1)

    async def test_membership_list_rejects_undeclared_authority_before_identity_resolution(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with self.assertRaises(ExceptionGroup) as raised:
            with patch(
                "goal_memory_mcp.runtime.get_access_token",
                return_value=synthetic_access_token(),
            ):
                async with Client(
                    server, mode="legacy", raise_exceptions=False
                ) as client:
                    await client.call_tool(
                        "membership.list",
                        {
                            "project_id": "synthetic-project",
                            "scope_kind": "tenant",
                            "tenant_id": "attacker-selected-tenant",
                        },
                    )

        nested = [raised.exception]
        protocol_errors = []
        while nested:
            error = nested.pop()
            if isinstance(error, BaseExceptionGroup):
                nested.extend(error.exceptions)
            else:
                protocol_errors.append(error)
        self.assertTrue(
            any(
                isinstance(error, MCPError) and error.code == -32602
                for error in protocol_errors
            )
        )
        self.assertEqual(database.membership_calls, [])
        self.assertEqual(adapters.principal_resolver.access_tokens, [])

    async def test_membership_list_requires_verified_transport_identity(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch("goal_memory_mcp.runtime.get_access_token", return_value=None):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "membership.list",
                    {"project_id": "synthetic-project", "scope_kind": "tenant"},
                )

        self.assertTrue(result.is_error)
        self.assertEqual(database.membership_calls, [])
        self.assertEqual(adapters.principal_resolver.access_tokens, [])

    async def test_memory_append_delegates_fixed_command_with_verified_principal(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )
        arguments = {
            "idempotency_key": "client-key-0001",
            "scope": "project",
            "project_id": "synthetic-project",
            "goal_id": "synthetic-goal-1",
            "content": "A source-grounded synthetic observation.",
            "author_label": "observation",
            "source_refs": [
                {
                    "type": "repo_file",
                    "id": "owner/repository:docs/README.md",
                    "revision": "a" * 40,
                }
            ],
        }

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                tools = await client.list_tools()
                append_tool = next(
                    tool for tool in tools.tools if tool.name == "memory.append"
                )
                properties = append_tool.input_schema["properties"]
                self.assertEqual(
                    set(properties),
                    {
                        "idempotency_key",
                        "scope",
                        "project_id",
                        "goal_id",
                        "role_keys",
                        "content",
                        "author_label",
                        "source_refs",
                    },
                )
                self.assertNotIn("principal_ref", properties)
                self.assertNotIn("database_generation", properties)
                result = await client.call_tool("memory.append", arguments)

        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["evidence_class"], "SYNTHETIC_TEST_FIXTURE")
        self.assertEqual(payload["operation"], "memory.append")
        self.assertEqual(len(database.append_calls), 1)
        call = database.append_calls[0]
        self.assertEqual(call["principal"].principal_ref, "synthetic-principal")
        command = call["command"]
        self.assertEqual(command.idempotency_key, "client-key-0001")
        self.assertEqual(command.scope, "project")
        self.assertEqual(command.project_id, "synthetic-project")
        self.assertEqual(command.goal_id, "synthetic-goal-1")
        self.assertEqual(command.source_refs[0].revision, "a" * 40)
        self.assertEqual(payload["request_digest"], command.request_digest)
        self.assertEqual(payload["content_sha256"], command.content_sha256)

    async def test_memory_append_scope_validation_fails_before_adapter(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "memory.append",
                    {
                        "idempotency_key": "client-key-0001",
                        "scope": "global",
                        "project_id": "forbidden-project",
                        "content": "This request violates global scope.",
                        "author_label": "assertion",
                    },
                )

        self.assertTrue(result.is_error)
        self.assertEqual(database.append_calls, [])

    async def test_memory_append_schema_has_no_caller_supplied_authority_fields(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        async with Client(server, mode="legacy", raise_exceptions=False) as client:
            tools = await client.list_tools()

        append_tool = next(tool for tool in tools.tools if tool.name == "memory.append")
        properties = append_tool.input_schema["properties"]
        for forbidden in (
            "principal_ref",
            "principal_id",
            "tenant_id",
            "owner",
            "verified",
            "accepted_decision",
            "database_generation",
            "writer_generation",
            "sql",
            "handler",
            "destination",
        ):
            self.assertNotIn(forbidden, properties)
        role_array_schema = next(
            branch
            for branch in properties["role_keys"]["anyOf"]
            if branch.get("type") == "array"
        )
        source_array_schema = next(
            branch
            for branch in properties["source_refs"]["anyOf"]
            if branch.get("type") == "array"
        )
        self.assertEqual(role_array_schema["maxItems"], 8)
        self.assertEqual(source_array_schema["maxItems"], 16)
        self.assertEqual(database.append_calls, [])

    async def test_memory_append_rejects_undeclared_raw_properties_before_resolution(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )
        arguments = {
            "idempotency_key": "client-key-0001",
            "scope": "project",
            "project_id": "synthetic-project",
            "content": "A source-grounded synthetic observation.",
            "author_label": "observation",
            "unexpected": "must-not-be-silently-ignored",
        }

        with self.assertRaises(ExceptionGroup) as raised:
            with patch(
                "goal_memory_mcp.runtime.get_access_token",
                return_value=synthetic_access_token(),
            ):
                async with Client(
                    server, mode="legacy", raise_exceptions=False
                ) as client:
                    await client.call_tool("memory.append", arguments)

        nested = [raised.exception]
        protocol_errors = []
        while nested:
            error = nested.pop()
            if isinstance(error, BaseExceptionGroup):
                nested.extend(error.exceptions)
            else:
                protocol_errors.append(error)
        self.assertTrue(
            any(
                isinstance(error, MCPError) and error.code == -32602
                for error in protocol_errors
            )
        )
        self.assertEqual(database.append_calls, [])
        self.assertEqual(adapters.principal_resolver.access_tokens, [])

    async def test_memory_append_requires_verified_transport_identity(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch("goal_memory_mcp.runtime.get_access_token", return_value=None):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "memory.append",
                    {
                        "idempotency_key": "client-key-0001",
                        "scope": "global",
                        "content": "No token means no append.",
                        "author_label": "assertion",
                    },
                )

        self.assertTrue(result.is_error)
        self.assertEqual(database.append_calls, [])
        self.assertEqual(adapters.principal_resolver.access_tokens, [])

    async def test_unauthenticated_context_fails_before_database_access(self) -> None:
        adapters, database = synthetic_adapters(principal=None)
        adapters = RuntimeAdapters(
            database=database,
            principal_resolver=SyntheticPrincipalResolver(None),
            token_verifier=adapters.token_verifier,
        )
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch("goal_memory_mcp.runtime.get_access_token", return_value=None):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "goal.bootstrap", {"goal_id": "synthetic-goal-1"}
                )

        self.assertTrue(result.is_error)
        self.assertEqual(database.calls, [])

    async def test_invalid_revision_list_is_rejected_before_database_access(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "goal.bootstrap",
                    {
                        "goal_id": "synthetic-goal-1",
                        "known_requirement_revisions": [
                            {"requirement_id": "req-1", "revision": 1},
                            {"requirement_id": "req-1", "revision": 2},
                        ],
                    },
                )

        self.assertTrue(result.is_error)
        self.assertEqual(database.calls, [])

    async def test_bootstrap_refuses_unready_schema_and_unverified_recovery(self) -> None:
        unready_values = {
            "target_owner": "unexpected-owner",
            "target_id": "unexpected-target",
            "database_name": "other_database",
            "database_generation": "stale-database-generation",
            "writer_generation": "stale-writer-generation",
            "postgres_major_version": 15,
            "schema_version": 0,
            "database_connected": False,
            "schema_ready": False,
            "reader_pool_ready": False,
            "writer_pool_ready": False,
            "recovery_ready": False,
        }
        for field, value in unready_values.items():
            with self.subTest(field=field):
                adapters, database = synthetic_adapters()
                database.readiness = replace(database.readiness, **{field: value})
                server = create_server(
                    adapters,
                    auth_settings=synthetic_auth_settings(),
                    settings=synthetic_settings(),
                )

                with patch(
                    "goal_memory_mcp.runtime.get_access_token",
                    return_value=synthetic_access_token(),
                ):
                    async with Client(
                        server, mode="legacy", raise_exceptions=False
                    ) as client:
                        result = await client.call_tool(
                            "goal.bootstrap", {"goal_id": "synthetic-goal-1"}
                        )

                self.assertTrue(result.is_error)
                self.assertEqual(database.calls, [])
                self.assertEqual(database.readiness_calls, 1)

    async def test_bootstrap_does_not_require_unrelated_indexing_readiness(self) -> None:
        adapters, database = synthetic_adapters()
        database.readiness = replace(
            database.readiness,
            extensions_ready=False,
            indexing_worker_ready=False,
        )
        server = create_server(
            adapters,
            auth_settings=synthetic_auth_settings(),
            settings=synthetic_settings(),
        )

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "goal.bootstrap", {"goal_id": "synthetic-goal-1"}
                )

        self.assertFalse(result.is_error)
        self.assertEqual(len(database.calls), 1)
        self.assertEqual(database.readiness_calls, 1)


class MCPHTTPAuthTest(unittest.TestCase):
    def test_streamable_http_rejects_bad_tokens_and_resolves_verified_identity(self) -> None:
        adapters, _ = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        @server.custom_route("/__test-auth-context", methods=["GET"])
        async def auth_context_probe(request: Request) -> JSONResponse:
            access_token = get_access_token()
            if access_token is None:
                return JSONResponse({"principal_ref": None}, status_code=401)
            principal = await adapters.principal_resolver.resolve_principal(access_token)
            return JSONResponse(
                {"principal_ref": principal.principal_ref if principal else None}
            )

        app = server.streamable_http_app(
            host="127.0.0.1",
            transport_security=TransportSecuritySettings(allowed_hosts=["127.0.0.1"]),
        )
        with TestClient(app, base_url="http://127.0.0.1") as client:
            missing = client.get("/mcp")
            invalid = client.get(
                "/mcp", headers={"Authorization": "Bearer invalid-token"}
            )
            expired = client.get(
                "/mcp", headers={"Authorization": "Bearer expired"}
            )
            wrong_resource = client.get(
                "/mcp", headers={"Authorization": "Bearer wrong-resource"}
            )
            verified = client.get(
                "/__test-auth-context",
                headers={"Authorization": f"Bearer {SYNTHETIC_TOKEN}"},
            )

        self.assertEqual(missing.status_code, 401)
        self.assertEqual(invalid.status_code, 401)
        self.assertEqual(expired.status_code, 401)
        self.assertEqual(wrong_resource.status_code, 401)
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(
            verified.json(), {"principal_ref": "synthetic-principal"}
        )
        self.assertEqual(len(adapters.principal_resolver.access_tokens), 1)
        self.assertEqual(
            adapters.principal_resolver.access_tokens[0].subject,
            "synthetic-subject",
        )


class MCPHealthReadinessTest(unittest.TestCase):
    def test_liveness_is_independent_of_unready_database_and_worker(self) -> None:
        adapters, database = synthetic_adapters()
        database.readiness = RuntimeReadinessSnapshot(
            target_owner="rkb-owner",
            target_id="rkb-target",
            database_name="rkb_v4",
            database_connected=False,
            database_generation="synthetic-db-generation",
            writer_generation="stale-writer-generation",
            postgres_major_version=16,
            schema_version=0,
            schema_ready=False,
            extensions_ready=False,
            reader_pool_ready=False,
            writer_pool_ready=False,
            recovery_ready=False,
            indexing_worker_ready=False,
        )
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with TestClient(server.streamable_http_app(host="127.0.0.1")) as client:
            live = client.get("/health/live")
            ready = client.get("/health/ready")

        self.assertEqual(live.status_code, 200)
        self.assertEqual(live.json(), {"status": "live"})
        self.assertEqual(ready.status_code, 503)
        self.assertEqual(ready.json()["status"], "not_ready")
        self.assertFalse(ready.json()["checks"]["target_owner_matches"])
        self.assertFalse(ready.json()["checks"]["target_id_matches"])
        self.assertFalse(ready.json()["checks"]["database_name_matches"])
        self.assertFalse(ready.json()["checks"]["database_connected"])
        self.assertFalse(ready.json()["checks"]["writer_generation_matches"])
        self.assertFalse(ready.json()["checks"]["extensions_ready"])
        self.assertFalse(ready.json()["checks"]["recovery_ready"])
        self.assertFalse(ready.json()["checks"]["indexing_worker_ready"])
        self.assertEqual(database.readiness_calls, 1)

    def test_readiness_reports_only_sanitized_generation_schema_and_tool_state(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with TestClient(server.streamable_http_app(host="127.0.0.1")) as client:
            response = client.get("/health/ready")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["database_generation"], "synthetic-db-generation")
        self.assertEqual(body["writer_generation"], "synthetic-writer-generation")
        self.assertEqual(body["schema_version"], 1)
        self.assertEqual(body["registered_tools"], ["goal.bootstrap", "memory.append", "membership.list"])
        self.assertTrue(all(body["checks"].values()))
        self.assertEqual(database.readiness_calls, 1)

    def test_readiness_sanitizes_adapter_errors(self) -> None:
        adapters, database = synthetic_adapters()
        database.readiness_error = RuntimeError("private-password-and-query")
        server = create_server(
            adapters, auth_settings=synthetic_auth_settings(), settings=synthetic_settings()
        )

        with TestClient(server.streamable_http_app(host="127.0.0.1")) as client:
            response = client.get("/health/ready")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "not_ready", "reason": "database_unavailable"},
        )
        self.assertNotIn("private-password-and-query", response.text)
        self.assertEqual(database.readiness_calls, 1)


 
    def test_readiness_uses_stable_sanitized_reasons_for_typed_failures(self) -> None:
        failures = (
            (PostgreSQLTargetMismatchError(), "database_target_mismatch"),
            (PostgreSQLLoginRoleMismatchError(), "database_login_role_mismatch"),
            (ReadinessUnavailableError(), "readiness_unavailable"),
        )
        for error, reason in failures:
            with self.subTest(reason=reason):
                adapters, database = synthetic_adapters()
                database.readiness_error = error
                server = create_server(
                    adapters,
                    auth_settings=synthetic_auth_settings(),
                    settings=synthetic_settings(),
                )

                with TestClient(
                    server.streamable_http_app(host="127.0.0.1")
                ) as client:
                    response = client.get("/health/ready")

                self.assertEqual(response.status_code, 503)
                self.assertEqual(
                    response.json(), {"status": "not_ready", "reason": reason}
                )
                self.assertEqual(database.readiness_calls, 1)

    def test_readiness_rejects_invalid_snapshot_without_exposing_details(self) -> None:
        adapters, database = synthetic_adapters()
        database.readiness = object()
        server = create_server(
            adapters,
            auth_settings=synthetic_auth_settings(),
            settings=synthetic_settings(),
        )

        with TestClient(server.streamable_http_app(host="127.0.0.1")) as client:
            response = client.get("/health/ready")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "not_ready", "reason": "readiness_snapshot_invalid"},
        )
        self.assertEqual(database.readiness_calls, 1)

class MCPEntrypointTest(unittest.TestCase):
    def test_entrypoint_requires_adapters_instead_of_serving_empty_registry(self) -> None:
        with patch("goal_memory_mcp.server.Settings.from_env"):
            with self.assertRaises(RuntimeAdaptersUnavailableError):
                main()

    def test_entrypoint_uses_loopback_streamable_http_with_injected_adapters(self) -> None:
        adapters, _ = synthetic_adapters()
        server = Mock()
        settings = synthetic_settings()
        with (
            patch("goal_memory_mcp.server.Settings.from_env", return_value=settings) as load_settings,
            patch("goal_memory_mcp.server.create_server", return_value=server) as compose,
        ):
            main(adapters)

        load_settings.assert_called_once_with()
        compose.assert_called_once_with(
            adapters, auth_settings=synthetic_auth_settings(), settings=settings
        )
        server.run.assert_called_once_with(
            transport="streamable-http",
            host="127.0.0.1",
            port=8000,
        )


if __name__ == "__main__":
    unittest.main()

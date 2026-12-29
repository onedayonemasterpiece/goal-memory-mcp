"""MCP application composition tests; adapters and returned records are synthetic."""
from __future__ import annotations

import json
import unittest
from unittest.mock import Mock, patch

from mcp import Client
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.testclient import TestClient

from goal_memory_mcp.runtime import (
    AuthenticatedPrincipal,
    RuntimeAdapters,
    RuntimeAdaptersUnavailableError,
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
        server = create_server(adapters, auth_settings=synthetic_auth_settings())

        with patch(
            "goal_memory_mcp.runtime.get_access_token",
            return_value=synthetic_access_token(),
        ):
            async with Client(server, mode="legacy", raise_exceptions=True) as client:
                self.assertEqual(client.server_info.name, "goal-memory-mcp")
                tools = await client.list_tools()
                self.assertEqual([tool.name for tool in tools.tools], ["goal.bootstrap"])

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

    async def test_unauthenticated_context_fails_before_database_access(self) -> None:
        adapters, database = synthetic_adapters(principal=None)
        adapters = RuntimeAdapters(
            database=database,
            principal_resolver=SyntheticPrincipalResolver(None),
            token_verifier=adapters.token_verifier,
        )
        server = create_server(adapters, auth_settings=synthetic_auth_settings())

        with patch("goal_memory_mcp.runtime.get_access_token", return_value=None):
            async with Client(server, mode="legacy", raise_exceptions=False) as client:
                result = await client.call_tool(
                    "goal.bootstrap", {"goal_id": "synthetic-goal-1"}
                )

        self.assertTrue(result.is_error)
        self.assertEqual(database.calls, [])

    async def test_invalid_revision_list_is_rejected_before_database_access(self) -> None:
        adapters, database = synthetic_adapters()
        server = create_server(adapters, auth_settings=synthetic_auth_settings())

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


class MCPHTTPAuthTest(unittest.TestCase):
    def test_streamable_http_rejects_bad_tokens_and_resolves_verified_identity(self) -> None:
        adapters, _ = synthetic_adapters()
        server = create_server(adapters, auth_settings=synthetic_auth_settings())

        @server.custom_route("/__test-auth-context", methods=["GET"])
        async def auth_context_probe(request: Request) -> JSONResponse:
            access_token = get_access_token()
            if access_token is None:
                return JSONResponse({"principal_ref": None}, status_code=401)
            principal = await adapters.principal_resolver.resolve_principal(access_token)
            return JSONResponse(
                {"principal_ref": principal.principal_ref if principal else None}
            )

        app = server.streamable_http_app(host="127.0.0.1")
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


class MCPEntrypointTest(unittest.TestCase):
    def test_entrypoint_requires_adapters_instead_of_serving_empty_registry(self) -> None:
        with patch("goal_memory_mcp.server.Settings.from_env"):
            with self.assertRaises(RuntimeAdaptersUnavailableError):
                main()

    def test_entrypoint_uses_loopback_streamable_http_with_injected_adapters(self) -> None:
        from types import SimpleNamespace

        adapters, _ = synthetic_adapters()
        server = Mock()
        settings = SimpleNamespace(auth_issuer=AUTH_ISSUER, auth_audience=AUTH_RESOURCE)
        with (
            patch("goal_memory_mcp.server.Settings.from_env", return_value=settings) as load_settings,
            patch("goal_memory_mcp.server.create_server", return_value=server) as compose,
        ):
            main(adapters)

        load_settings.assert_called_once_with()
        compose.assert_called_once_with(
            adapters, auth_settings=synthetic_auth_settings()
        )
        server.run.assert_called_once_with(
            transport="streamable-http",
            host="127.0.0.1",
            port=8000,
        )


if __name__ == "__main__":
    unittest.main()

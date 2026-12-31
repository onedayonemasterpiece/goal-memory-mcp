"""Synthetic contract tests for verified-token principal resolution; not PostgreSQL."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcp.server.auth.provider import AccessToken

from goal_memory_mcp.runtime import (
    AuthenticationUnavailableError,
    AuthenticatedPrincipal,
    PostgreSQLPrincipalResolver,
)


ISSUER = "https://identity.example/tenant"
SUBJECT = "CaseSensitive:User+Tag"
PRINCIPAL_REF = "principal_opaque_01"


class SyntheticPrincipalTransaction:
    """A read-only scripted transaction double; it never connects to PostgreSQL."""

    def __init__(self, rows=(), error: Exception | None = None) -> None:
        self.rows = [dict(row) for row in rows]
        self.error = error
        self.queries: list[tuple[str, tuple[object, ...]]] = []

    def fetch_all(
        self, statement: str, parameters: tuple[object, ...] = ()
    ) -> list[dict[str, object]]:
        self.queries.append((statement, parameters))
        if self.error is not None:
            raise self.error
        return [dict(row) for row in self.rows]

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        raise AssertionError("principal resolution must never mutate PostgreSQL")


class SyntheticReaderDatabase:
    """Read-only transaction provider double; it is not a real PG pool."""

    def __init__(
        self,
        rows=(),
        *,
        error: Exception | None = None,
        read_only: bool = True,
    ) -> None:
        self.read_only = read_only
        self.tx = SyntheticPrincipalTransaction(rows, error)
        self.transactions = 0

    @contextmanager
    def transaction(self):
        self.transactions += 1
        yield self.tx


def token(*, issuer: str | None = ISSUER, subject: str | None = SUBJECT) -> AccessToken:
    claims = None if issuer is None else {"iss": issuer, "sub": subject}
    return AccessToken(
        token="synthetic-verified-token",
        client_id="synthetic-client",
        scopes=[],
        subject=subject,
        claims=claims,
    )


class PostgreSQLPrincipalResolverTests(unittest.IsolatedAsyncioTestCase):
    async def test_resolves_exact_verified_identity_from_the_read_only_reader(self) -> None:
        database = SyntheticReaderDatabase([{"principal_ref": PRINCIPAL_REF}])
        resolver = PostgreSQLPrincipalResolver(database, expected_issuer=ISSUER)

        principal = await resolver.resolve_principal(token())

        self.assertEqual(
            principal,
            AuthenticatedPrincipal(
                issuer=ISSUER,
                subject=SUBJECT,
                principal_ref=PRINCIPAL_REF,
            ),
        )
        self.assertEqual(database.transactions, 1)
        self.assertEqual(len(database.tx.queries), 1)
        statement, parameters = database.tx.queries[0]
        self.assertEqual(parameters, (ISSUER, SUBJECT))
        self.assertIn("FROM goal_memory.principals", statement)
        self.assertIn("WHERE issuer = %s", statement)
        self.assertIn("AND subject = %s", statement)
        self.assertIn("LIMIT 2", statement)

    async def test_unknown_principal_is_not_created_or_granted_access(self) -> None:
        database = SyntheticReaderDatabase()
        resolver = PostgreSQLPrincipalResolver(database, expected_issuer=ISSUER)

        principal = await resolver.resolve_principal(token())

        self.assertIsNone(principal)
        self.assertEqual(database.transactions, 1)
        self.assertEqual(len(database.tx.queries), 1)

    async def test_missing_or_untrusted_identity_never_reaches_the_database(self) -> None:
        database = SyntheticReaderDatabase([{"principal_ref": PRINCIPAL_REF}])
        resolver = PostgreSQLPrincipalResolver(database, expected_issuer=ISSUER)

        self.assertIsNone(await resolver.resolve_principal(token(issuer=None)))
        self.assertIsNone(
            await resolver.resolve_principal(token(issuer="https://other.example"))
        )
        self.assertIsNone(await resolver.resolve_principal(token(subject=None)))

        self.assertEqual(database.transactions, 0)
        self.assertEqual(database.tx.queries, [])

    async def test_database_errors_are_sanitized(self) -> None:
        database = SyntheticReaderDatabase(error=RuntimeError("postgres://user:secret@host"))
        resolver = PostgreSQLPrincipalResolver(database, expected_issuer=ISSUER)

        with self.assertRaises(AuthenticationUnavailableError) as raised:
            await resolver.resolve_principal(token())

        self.assertNotIn("secret", str(raised.exception))
        self.assertNotIn("postgres://", str(raised.exception))
        self.assertEqual(database.transactions, 1)

    async def test_duplicate_or_malformed_principal_rows_fail_closed(self) -> None:
        cases = (
            [{"principal_ref": "first"}, {"principal_ref": "second"}],
            [{"principal_ref": "  "}],
            [{"unexpected": "field"}],
        )
        for rows in cases:
            with self.subTest(rows=rows):
                database = SyntheticReaderDatabase(rows)
                resolver = PostgreSQLPrincipalResolver(database, expected_issuer=ISSUER)

                with self.assertRaises(AuthenticationUnavailableError):
                    await resolver.resolve_principal(token())

                self.assertEqual(database.transactions, 1)

    async def test_writer_pool_cannot_be_used_for_identity_resolution(self) -> None:
        database = SyntheticReaderDatabase(read_only=False)

        with self.assertRaisesRegex(ValueError, "read-only"):
            PostgreSQLPrincipalResolver(database, expected_issuer=ISSUER)

        self.assertEqual(database.transactions, 0)


if __name__ == "__main__":
    unittest.main()

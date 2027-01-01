"""Synthetic contracts for the read-only membership authorization seam.

These tests exercise local query construction and fail-closed row validation;
they do not execute SQL against PostgreSQL or prove target ACLs.
"""
from __future__ import annotations

import unittest

from goal_memory_mcp.membership import (
    MembershipContextInvalidError,
    TenantOwnerContext,
    read_tenant_owner_context,
)


class FakeMembershipTransaction:
    def __init__(self, rows=()):
        self.rows = tuple(dict(row) for row in rows)
        self.fetches = []
        self.executed = []

    def fetch_all(self, statement, parameters=()):
        self.fetches.append((statement, parameters))
        return self.rows

    def execute(self, statement, parameters=()):
        self.executed.append((statement, parameters))


class TenantOwnerContextTests(unittest.TestCase):
    def test_reads_current_active_tenant_owner_for_server_derived_tenant(self):
        tx = FakeMembershipTransaction(
            [
                {
                    "project_id": "project-a",
                    "tenant_id": "tenant-a",
                    "membership_ref": "tenant-membership-a",
                    "current_revision": 3,
                }
            ]
        )

        context = read_tenant_owner_context(
            tx, project_id="project-a", actor_principal_ref="principal-a"
        )

        self.assertEqual(
            context,
            TenantOwnerContext(
                project_id="project-a",
                tenant_id="tenant-a",
                membership_ref="tenant-membership-a",
                revision=3,
            ),
        )
        self.assertEqual(len(tx.fetches), 1)
        self.assertEqual(tx.fetches[0][1], ("principal-a", "project-a"))
        self.assertEqual(tx.executed, [])

    def test_query_derives_tenant_and_checks_the_exact_active_owner_revision(self):
        tx = FakeMembershipTransaction()

        self.assertIsNone(
            read_tenant_owner_context(
                tx, project_id="project-a", actor_principal_ref="principal-a"
            )
        )

        statement = tx.fetches[0][0]
        self.assertIn("project.tenant_id", statement)
        self.assertIn("tenant_membership.tenant_id = project.tenant_id", statement)
        self.assertIn("tenant_membership.principal_ref = %s", statement)
        self.assertIn("tenant_membership.state = 'active'", statement)
        self.assertIn(
            "membership_revision.revision = tenant_membership.current_revision",
            statement,
        )
        self.assertIn("membership_revision.state = 'active'", statement)
        self.assertIn("membership_revision.tenant_role = 'tenant_owner'", statement)
        self.assertNotIn("project_memberships", statement)
        self.assertNotIn("tenant_id = %s", statement)
        self.assertIn("LIMIT 2", statement)

    def test_missing_project_and_non_owner_are_non_disclosing_none(self):
        tx = FakeMembershipTransaction()
        self.assertIsNone(
            read_tenant_owner_context(
                tx,
                project_id="unavailable-project",
                actor_principal_ref="actor",
            )
        )

    def test_rejects_duplicate_authorization_context_rows(self):
        row = {
            "project_id": "project-a",
            "tenant_id": "tenant-a",
            "membership_ref": "tenant-membership-a",
            "current_revision": 1,
        }
        tx = FakeMembershipTransaction((row, row))

        with self.assertRaises(MembershipContextInvalidError):
            read_tenant_owner_context(
                tx, project_id="project-a", actor_principal_ref="principal-a"
            )

    def test_rejects_malformed_or_non_positive_current_revision(self):
        invalid_revisions = (None, 0, -1, True, "2")
        for revision in invalid_revisions:
            with self.subTest(revision=revision):
                tx = FakeMembershipTransaction(
                    [
                        {
                            "project_id": "project-a",
                            "tenant_id": "tenant-a",
                            "membership_ref": "tenant-membership-a",
                            "current_revision": revision,
                        }
                    ]
                )
                with self.assertRaises(MembershipContextInvalidError):
                    read_tenant_owner_context(
                        tx, project_id="project-a", actor_principal_ref="principal-a"
                    )

    def test_rejects_a_database_row_for_a_different_project(self):
        tx = FakeMembershipTransaction(
            [
                {
                    "project_id": "project-b",
                    "tenant_id": "tenant-b",
                    "membership_ref": "tenant-membership-b",
                    "current_revision": 1,
                }
            ]
        )
        with self.assertRaises(MembershipContextInvalidError):
            read_tenant_owner_context(
                tx, project_id="project-a", actor_principal_ref="principal-a"
            )

    def test_rejects_missing_identifiers_before_query(self):
        tx = FakeMembershipTransaction()
        for project_id, principal_ref in (("", "actor"), ("project", " "), (None, "actor")):
            with self.subTest(project_id=project_id, principal_ref=principal_ref):
                with self.assertRaises(ValueError):
                    read_tenant_owner_context(
                        tx,
                        project_id=project_id,
                        actor_principal_ref=principal_ref,
                    )
        self.assertEqual(tx.fetches, [])

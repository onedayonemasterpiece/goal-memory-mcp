"""Synthetic contracts for the read-only membership authorization seam.

These tests exercise local query construction and fail-closed row validation;
they do not execute SQL against PostgreSQL or prove target ACLs.
"""
from __future__ import annotations

import unittest

from goal_memory_mcp.membership import (
    MembershipContextInvalidError,
    MembershipCursorInvalidError,
    MembershipListCommand,
    MembershipListNotFoundError,
    ProjectAccessContext,
    TenantOwnerContext,
    project_permission_satisfies,
    read_membership_page,
    read_project_access,
    read_tenant_owner_context,
)



class FakeMembershipTransaction:
    def __init__(self, rows=(), responses=None):
        self.rows = tuple(dict(row) for row in rows)
        self.responses = (
            tuple(tuple(dict(row) for row in group) for group in responses)
            if responses is not None
            else None
        )
        self.fetches = []
        self.executed = []

    def fetch_all(self, statement, parameters=()):
        self.fetches.append((statement, parameters))
        if self.responses is not None:
            return self.responses[len(self.fetches) - 1]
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


class MembershipListTests(unittest.TestCase):
    @staticmethod
    def owner_row():
        return {
            "project_id": "project-a",
            "tenant_id": "tenant-a",
            "membership_ref": "owner-membership",
            "current_revision": 4,
        }

    @staticmethod
    def tenant_membership(ref):
        return {
            "membership_ref": ref,
            "target_principal_ref": "target-" + ref,
            "state": "active",
            "tenant_role": "member",
            "revision": 2,
            "granted_at": "2027-01-01T00:00:00+00:00",
            "revoked_at": None,
        }

    def test_tenant_list_is_owner_scoped_bounded_and_returns_bound_cursor(self):
        tx = FakeMembershipTransaction(
            responses=[
                [self.owner_row()],
                [self.tenant_membership("membership-a"), self.tenant_membership("membership-b")],
            ]
        )
        command = MembershipListCommand(
            project_id="project-a", scope_kind="tenant", limit=1
        )

        page = read_membership_page(
            tx, project_id="project-a", actor_principal_ref="owner-a", command=command
        )

        self.assertEqual(page["scope_kind"], "tenant")
        self.assertEqual(page["project_ref"], "project-a")
        self.assertEqual(page["tenant_ref"], "tenant-a")
        self.assertEqual([row["membership_ref"] for row in page["memberships"]], ["membership-a"])
        self.assertEqual(page["memberships"][0]["tenant_role"], "member")
        self.assertNotIn("issuer", page["memberships"][0])
        self.assertNotIn("subject", page["memberships"][0])
        self.assertIsInstance(page["next_cursor"], str)
        self.assertIn("goal_memory.tenant_memberships", tx.fetches[1][0])
        self.assertEqual(tx.fetches[1][1], ("tenant-a", "", 2))
        self.assertEqual(tx.executed, [])

    def test_cursor_continues_after_last_key_and_is_bound_to_actor_project_and_scope(self):
        first = FakeMembershipTransaction(
            responses=[[self.owner_row()], [
                self.tenant_membership("membership-a"),
                self.tenant_membership("membership-b"),
            ]]
        )
        first_page = read_membership_page(
            first,
            project_id="project-a",
            actor_principal_ref="owner-a",
            command=MembershipListCommand(project_id="project-a", scope_kind="tenant", limit=1),
        )
        second = FakeMembershipTransaction(
            responses=[[self.owner_row()], [self.tenant_membership("membership-b")]]
        )
        second_page = read_membership_page(
            second,
            project_id="project-a",
            actor_principal_ref="owner-a",
            command=MembershipListCommand(
                project_id="project-a",
                scope_kind="tenant",
                limit=1,
                cursor=first_page["next_cursor"],
            ),
        )

        self.assertEqual(second.fetches[1][1], ("tenant-a", "membership-a", 2))
        self.assertEqual(second_page["memberships"][0]["membership_ref"], "membership-b")
        self.assertIsNone(second_page["next_cursor"])

        for actor, project, scope in (
            ("other-owner", "project-a", "tenant"),
            ("owner-a", "other-project", "tenant"),
            ("owner-a", "project-a", "project"),
        ):
            owner = self.owner_row()
            owner["project_id"] = project
            tx = FakeMembershipTransaction(responses=[[owner]])
            with self.subTest(actor=actor, project=project, scope=scope):
                with self.assertRaises(MembershipCursorInvalidError):
                    read_membership_page(
                        tx,
                        project_id=project,
                        actor_principal_ref=actor,
                        command=MembershipListCommand(
                            project_id=project,
                            scope_kind=scope,
                            cursor=first_page["next_cursor"],
                        ),
                    )
                self.assertEqual(len(tx.fetches), 1)

    def test_project_list_uses_project_relation_and_returns_only_project_permission(self):
        project_row = {
            "membership_ref": "project-membership-a",
            "target_principal_ref": "target-a",
            "state": "revoked",
            "project_permission": "reader",
            "revision": 3,
            "granted_at": "2026-12-01T00:00:00+00:00",
            "revoked_at": "2027-01-01T00:00:00+00:00",
        }
        tx = FakeMembershipTransaction(responses=[[self.owner_row()], [project_row]])

        page = read_membership_page(
            tx,
            project_id="project-a",
            actor_principal_ref="owner-a",
            command=MembershipListCommand(project_id="project-a", scope_kind="project"),
        )

        self.assertIn("goal_memory.project_memberships", tx.fetches[1][0])
        self.assertEqual(tx.fetches[1][1], ("project-a", "", 51))
        self.assertEqual(page["memberships"][0]["project_permission"], "reader")
        self.assertEqual(page["memberships"][0]["revoked_at"], project_row["revoked_at"])
        self.assertNotIn("tenant_ref", page)

    def test_inaccessible_project_returns_non_disclosing_not_found_without_listing(self):
        tx = FakeMembershipTransaction(responses=[[]])
        with self.assertRaises(MembershipListNotFoundError):
            read_membership_page(
                tx,
                project_id="foreign-project",
                actor_principal_ref="owner-a",
                command=MembershipListCommand(
                    project_id="foreign-project", scope_kind="tenant"
                ),
            )
        self.assertEqual(len(tx.fetches), 1)

    def test_strict_command_rejects_authority_fields_and_invalid_limits(self):
        for values in (
            {"project_id": "project-a", "scope_kind": "tenant", "tenant_id": "tenant-b"},
            {"project_id": "project-a", "scope_kind": "tenant", "limit": 101},
            {"project_id": "project-a", "scope_kind": "unknown"},
        ):
            with self.subTest(values=values):
                with self.assertRaises(Exception):
                    MembershipListCommand.model_validate(values)

    def test_rejects_mismatched_command_and_transaction_project(self):
        tx = FakeMembershipTransaction()
        with self.assertRaises(MembershipContextInvalidError):
            read_membership_page(
                tx,
                project_id="project-a",
                actor_principal_ref="owner-a",
                command=MembershipListCommand(
                    project_id="project-b", scope_kind="tenant"
                ),
            )
        self.assertEqual(tx.fetches, [])


class ProjectAccessTests(unittest.TestCase):
    def test_reads_active_project_reader_from_current_membership_revision(self):
        tx = FakeMembershipTransaction(
            [{"project_id": "project-a", "tenant_id": "tenant-a", "permission": "reader"}]
        )
        access = read_project_access(
            tx, project_id="project-a", actor_principal_ref="principal-a"
        )
        self.assertEqual(
            access,
            ProjectAccessContext("project-a", "tenant-a", "reader"),
        )
        self.assertEqual(tx.fetches[0][1], ("principal-a", "principal-a", "project-a"))
        self.assertIn("project_revision.revision = project_membership.current_revision", tx.fetches[0][0])
        self.assertIn("tenant_revision.revision = tenant_membership.current_revision", tx.fetches[0][0])
        self.assertEqual(tx.executed, [])

    def test_tenant_owner_inherits_access_only_through_selected_project_tenant(self):
        tx = FakeMembershipTransaction(
            [{"project_id": "project-a", "tenant_id": "tenant-a", "permission": "tenant_owner"}]
        )
        access = read_project_access(
            tx, project_id="project-a", actor_principal_ref="owner-a"
        )
        self.assertEqual(access.permission, "tenant_owner")
        self.assertEqual(access.tenant_id, "tenant-a")
        self.assertTrue(project_permission_satisfies(access, "maintainer"))

    def test_project_permission_hierarchy(self):
        reader = ProjectAccessContext("project-a", "tenant-a", "reader")
        contributor = ProjectAccessContext("project-a", "tenant-a", "contributor")
        maintainer = ProjectAccessContext("project-a", "tenant-a", "maintainer")
        self.assertTrue(project_permission_satisfies(reader, "reader"))
        self.assertFalse(project_permission_satisfies(reader, "contributor"))
        self.assertTrue(project_permission_satisfies(contributor, "contributor"))
        self.assertFalse(project_permission_satisfies(contributor, "maintainer"))
        self.assertTrue(project_permission_satisfies(maintainer, "maintainer"))

    def test_missing_membership_is_non_disclosing(self):
        tx = FakeMembershipTransaction()
        self.assertIsNone(
            read_project_access(
                tx, project_id="project-a", actor_principal_ref="principal-a"
            )
        )
        self.assertEqual(len(tx.fetches), 1)

    def test_duplicate_or_invalid_rows_fail_closed(self):
        row = {"project_id": "project-a", "tenant_id": "tenant-a", "permission": "reader"}
        duplicate = FakeMembershipTransaction(responses=[[row, row]])
        with self.assertRaises(MembershipContextInvalidError):
            read_project_access(
                duplicate, project_id="project-a", actor_principal_ref="principal-a"
            )
        invalid = FakeMembershipTransaction(
            [{"project_id": "project-a", "tenant_id": "tenant-a", "permission": "owner"}]
        )
        with self.assertRaises(MembershipContextInvalidError):
            read_project_access(
                invalid, project_id="project-a", actor_principal_ref="principal-a"
            )

    def test_rejects_missing_identifiers_before_query(self):
        tx = FakeMembershipTransaction()
        with self.assertRaises(ValueError):
            read_project_access(tx, project_id="", actor_principal_ref="principal-a")
        with self.assertRaises(ValueError):
            read_project_access(tx, project_id="project-a", actor_principal_ref=" ")
        self.assertEqual(tx.fetches, [])

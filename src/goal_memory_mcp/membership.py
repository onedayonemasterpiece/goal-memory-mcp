"""Read-only membership authorization primitives for Goal Memory.

All decisions use the caller's existing transaction and canonical PostgreSQL
membership heads/revisions. This module owns no pool, cache, identity provider,
or alternate authorization store.
"""
from __future__ import annotations

from dataclasses import dataclass

from .errors import GoalMemoryError
from .migrations import MigrationTransaction


_TENANT_OWNER_CONTEXT_SQL = """
SELECT
    project.project_id,
    project.tenant_id,
    tenant_membership.membership_ref,
    tenant_membership.current_revision
FROM goal_memory.projects AS project
JOIN goal_memory.tenant_memberships AS tenant_membership
  ON tenant_membership.tenant_id = project.tenant_id
 AND tenant_membership.principal_ref = %s
 AND tenant_membership.state = 'active'
JOIN goal_memory.tenant_membership_revisions AS membership_revision
  ON membership_revision.membership_ref = tenant_membership.membership_ref
 AND membership_revision.revision = tenant_membership.current_revision
 AND membership_revision.state = 'active'
 AND membership_revision.tenant_role = 'tenant_owner'
WHERE project.project_id = %s
LIMIT 2
"""


class MembershipContextInvalidError(GoalMemoryError):
    """The canonical membership rows violate the expected unique current shape."""

    code = "membership_context_invalid"

    def __init__(self) -> None:
        super().__init__("The Goal Memory membership authorization record is invalid.")


@dataclass(frozen=True)
class TenantOwnerContext:
    """Server-derived project/tenant context for an active tenant owner."""

    project_id: str
    tenant_id: str
    membership_ref: str
    revision: int


def read_tenant_owner_context(
    tx: MigrationTransaction,
    *,
    project_id: str,
    actor_principal_ref: str,
) -> TenantOwnerContext | None:
    """Read the actor's current tenant-owner authority for one project anchor.

    The tenant is derived exclusively through projects.tenant_id. The actor
    must have an active tenant-membership head whose exact current revision is
    also active and has tenant_role='tenant_owner'. Project membership alone
    never grants membership-administration authority.

    Missing projects and actors without that exact authority both return None,
    so callers cannot distinguish a foreign tenant from an absent project. The
    caller supplies the existing read-only, generation-fenced transaction;
    this function opens no connection and performs no writes or caching.
    """
    if (
        not isinstance(project_id, str)
        or not project_id.strip()
        or not isinstance(actor_principal_ref, str)
        or not actor_principal_ref.strip()
    ):
        raise ValueError("project_id and actor_principal_ref must be non-empty")

    rows = tx.fetch_all(
        _TENANT_OWNER_CONTEXT_SQL,
        (actor_principal_ref, project_id),
    )
    if not rows:
        return None
    if len(rows) != 1:
        raise MembershipContextInvalidError()

    row = rows[0]
    row_project_id = row.get("project_id")
    tenant_id = row.get("tenant_id")
    membership_ref = row.get("membership_ref")
    revision = row.get("current_revision")
    if (
        not isinstance(row_project_id, str)
        or row_project_id != project_id
        or not isinstance(tenant_id, str)
        or not tenant_id.strip()
        or not isinstance(membership_ref, str)
        or not membership_ref.strip()
        or not isinstance(revision, int)
        or isinstance(revision, bool)
        or revision < 1
    ):
        raise MembershipContextInvalidError()

    return TenantOwnerContext(
        project_id=row_project_id,
        tenant_id=tenant_id,
        membership_ref=membership_ref,
        revision=revision,
    )

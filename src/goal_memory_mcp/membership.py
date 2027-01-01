"""Read-only membership authorization primitives for Goal Memory.

All decisions use the caller's existing transaction and canonical PostgreSQL
membership heads/revisions. This module owns no pool, cache, identity provider,
or alternate authorization store.
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from collections.abc import Mapping
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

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


@dataclass(frozen=True)
class ProjectAccessContext:
    """Current project permission resolved from the caller's existing PG snapshot."""

    project_id: str
    tenant_id: str
    permission: Literal["reader", "contributor", "maintainer", "tenant_owner"]


_PROJECT_ACCESS_SQL = """
SELECT
    project.project_id,
    project.tenant_id,
    CASE
        WHEN tenant_revision.tenant_role = 'tenant_owner' THEN 'tenant_owner'
        ELSE project_revision.project_permission
    END AS permission
FROM goal_memory.projects AS project
LEFT JOIN goal_memory.tenant_memberships AS tenant_membership
  ON tenant_membership.tenant_id = project.tenant_id
 AND tenant_membership.principal_ref = %s
 AND tenant_membership.state = 'active'
LEFT JOIN goal_memory.tenant_membership_revisions AS tenant_revision
  ON tenant_revision.membership_ref = tenant_membership.membership_ref
 AND tenant_revision.revision = tenant_membership.current_revision
 AND tenant_revision.state = 'active'
LEFT JOIN goal_memory.project_memberships AS project_membership
  ON project_membership.project_id = project.project_id
 AND project_membership.principal_ref = %s
 AND project_membership.state = 'active'
LEFT JOIN goal_memory.project_membership_revisions AS project_revision
  ON project_revision.membership_ref = project_membership.membership_ref
 AND project_revision.revision = project_membership.current_revision
 AND project_revision.state = 'active'
WHERE project.project_id = %s
  AND (
      tenant_revision.tenant_role = 'tenant_owner'
      OR project_revision.project_permission IS NOT NULL
  )
LIMIT 2
"""


def read_project_access(
    tx: MigrationTransaction,
    *,
    project_id: str,
    actor_principal_ref: str,
) -> ProjectAccessContext | None:
    """Resolve current project read/write permission without opening a connection.

    Tenant ownership is derived through the selected project's tenant and grants
    permission only inside that tenant. Otherwise the actor needs an active
    project-membership head whose exact current revision is active. The caller
    supplies the existing generation-fenced transaction so authorization and
    subsequent domain reads can share one REPEATABLE READ snapshot.
    """
    if (
        not isinstance(project_id, str)
        or not project_id.strip()
        or not isinstance(actor_principal_ref, str)
        or not actor_principal_ref.strip()
    ):
        raise ValueError("project_id and actor_principal_ref must be non-empty")

    rows = tx.fetch_all(
        _PROJECT_ACCESS_SQL,
        (actor_principal_ref, actor_principal_ref, project_id),
    )
    if not rows:
        return None
    if len(rows) != 1:
        raise MembershipContextInvalidError()

    row = rows[0]
    row_project_id = row.get("project_id")
    tenant_id = row.get("tenant_id")
    permission = row.get("permission")
    if (
        not isinstance(row_project_id, str)
        or row_project_id != project_id
        or not isinstance(tenant_id, str)
        or not tenant_id.strip()
        or permission not in {"reader", "contributor", "maintainer", "tenant_owner"}
    ):
        raise MembershipContextInvalidError()

    return ProjectAccessContext(
        project_id=row_project_id,
        tenant_id=tenant_id,
        permission=permission,
    )


def project_permission_satisfies(
    context: ProjectAccessContext,
    minimum: Literal["reader", "contributor", "maintainer"],
) -> bool:
    """Apply the accepted reader < contributor < maintainer permission order."""
    if minimum not in {"reader", "contributor", "maintainer"}:
        raise ValueError("minimum must be a supported project permission")
    if context.permission == "tenant_owner":
        return True
    rank = {"reader": 1, "contributor": 2, "maintainer": 3}
    return rank[context.permission] >= rank[minimum]


class MembershipListCommand(BaseModel):
    """Strict bounded request for the read-only membership.list MCP tool."""

    model_config = ConfigDict(extra="forbid", strict=True)

    project_id: str = Field(min_length=1, max_length=128)
    scope_kind: Literal["tenant", "project"]
    limit: int = Field(default=50, ge=1, le=100)
    cursor: str | None = Field(default=None, max_length=2048)


class MembershipListNotFoundError(GoalMemoryError):
    """The selected project is absent or not administrable by this actor."""

    code = "not_found"

    def __init__(self) -> None:
        super().__init__("The selected project is unavailable or not administrable.")


class MembershipCursorInvalidError(GoalMemoryError):
    """A membership keyset cursor is malformed or bound to another request."""

    code = "invalid_argument"

    def __init__(self) -> None:
        super().__init__("The membership cursor is invalid for this request.")


_TENANT_MEMBERSHIP_PAGE_SQL = """
SELECT
    membership.membership_ref,
    membership.principal_ref AS target_principal_ref,
    membership.state,
    revision.tenant_role,
    membership.current_revision AS revision,
    membership.created_at AS granted_at,
    CASE WHEN membership.state = 'revoked'
         THEN revision.created_at ELSE NULL END AS revoked_at
FROM goal_memory.tenant_memberships AS membership
JOIN goal_memory.tenant_membership_revisions AS revision
  ON revision.membership_ref = membership.membership_ref
 AND revision.revision = membership.current_revision
 AND revision.state = membership.state
WHERE membership.tenant_id = %s
  AND membership.membership_ref > %s
ORDER BY membership.membership_ref
LIMIT %s
"""

_PROJECT_MEMBERSHIP_PAGE_SQL = """
SELECT
    membership.membership_ref,
    membership.principal_ref AS target_principal_ref,
    membership.state,
    revision.project_permission,
    membership.current_revision AS revision,
    membership.created_at AS granted_at,
    CASE WHEN membership.state = 'revoked'
         THEN revision.created_at ELSE NULL END AS revoked_at
FROM goal_memory.project_memberships AS membership
JOIN goal_memory.project_membership_revisions AS revision
  ON revision.membership_ref = membership.membership_ref
 AND revision.revision = membership.current_revision
 AND revision.state = membership.state
WHERE membership.project_id = %s
  AND membership.membership_ref > %s
ORDER BY membership.membership_ref
LIMIT %s
"""


def _encode_membership_cursor(
    *, actor: str, project: str, scope: str, after: str
) -> str:
    payload = json.dumps(
        {"v": 1, "actor": actor, "project": project, "scope": scope, "after": after},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return base64.urlsafe_b64encode(payload).rstrip(b"=").decode("ascii")


def _decode_membership_cursor(
    cursor: str, *, actor: str, project: str, scope: str
) -> str:
    try:
        if (
            not isinstance(cursor, str)
            or not cursor
            or len(cursor) > 2048
            or any(ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for ch in cursor)
        ):
            raise ValueError
        padded = cursor + ("=" * (-len(cursor) % 4))
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
        if (
            not isinstance(payload, dict)
            or set(payload) != {"v", "actor", "project", "scope", "after"}
            or payload.get("v") != 1
            or isinstance(payload.get("v"), bool)
            or payload.get("actor") != actor
            or payload.get("project") != project
            or payload.get("scope") != scope
            or not isinstance(payload.get("after"), str)
            or not payload["after"].strip()
            or len(payload["after"]) > 256
        ):
            raise ValueError
        return payload["after"]
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
        raise MembershipCursorInvalidError() from None


def _membership_timestamp(value: Any, *, required: bool) -> str | None:
    if value is None:
        if required:
            raise MembershipContextInvalidError()
        return None
    if isinstance(value, str) and value:
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    raise MembershipContextInvalidError()


def read_membership_page(
    tx: MigrationTransaction,
    *,
    project_id: str,
    actor_principal_ref: str,
    command: MembershipListCommand,
) -> dict[str, Any]:
    """Read one bounded membership page after rechecking current tenant-owner authority.

    The caller supplies one existing generation-fenced READ ONLY transaction.
    Project/tenant authorization and the page query execute in that same snapshot;
    no pool, cache, identity lookup, count query or write is opened here.
    """
    if not isinstance(command, MembershipListCommand):
        raise TypeError("command must be a MembershipListCommand")
    if not isinstance(project_id, str) or not project_id.strip():
        raise ValueError("project_id must be non-empty")
    if command.project_id != project_id:
        raise MembershipContextInvalidError()

    owner_context = read_tenant_owner_context(
        tx, project_id=project_id, actor_principal_ref=actor_principal_ref
    )
    if owner_context is None:
        raise MembershipListNotFoundError()

    after = ""
    if command.cursor is not None:
        after = _decode_membership_cursor(
            command.cursor,
            actor=actor_principal_ref,
            project=project_id,
            scope=command.scope_kind,
        )

    if command.scope_kind == "tenant":
        statement = _TENANT_MEMBERSHIP_PAGE_SQL
        scope_ref = owner_context.tenant_id
    else:
        statement = _PROJECT_MEMBERSHIP_PAGE_SQL
        scope_ref = project_id

    rows = tx.fetch_all(statement, (scope_ref, after, command.limit + 1))
    if not isinstance(rows, (list, tuple)):
        raise MembershipContextInvalidError()

    has_more = len(rows) > command.limit
    selected = rows[: command.limit]
    memberships: list[dict[str, Any]] = []
    for row in selected:
        if not isinstance(row, Mapping):
            raise MembershipContextInvalidError()
        membership_ref = row.get("membership_ref")
        target_principal_ref = row.get("target_principal_ref")
        state = row.get("state")
        revision = row.get("revision")
        if (
            not isinstance(membership_ref, str)
            or not membership_ref.strip()
            or not isinstance(target_principal_ref, str)
            or not target_principal_ref.strip()
            or state not in {"active", "revoked"}
            or not isinstance(revision, int)
            or isinstance(revision, bool)
            or revision < 1
        ):
            raise MembershipContextInvalidError()

        record: dict[str, Any] = {
            "membership_ref": membership_ref,
            "target_principal_ref": target_principal_ref,
            "state": state,
            "revision": revision,
            "granted_at": _membership_timestamp(row.get("granted_at"), required=True),
            "revoked_at": _membership_timestamp(row.get("revoked_at"), required=False),
        }
        if command.scope_kind == "tenant":
            role = row.get("tenant_role")
            if role not in {"member", "tenant_owner"} or row.get("project_permission") is not None:
                raise MembershipContextInvalidError()
            record["tenant_role"] = role
        else:
            permission = row.get("project_permission")
            if permission not in {"reader", "contributor", "maintainer"} or row.get("tenant_role") is not None:
                raise MembershipContextInvalidError()
            record["project_permission"] = permission
        memberships.append(record)

    next_cursor = None
    if has_more and memberships:
        next_cursor = _encode_membership_cursor(
            actor=actor_principal_ref,
            project=project_id,
            scope=command.scope_kind,
            after=memberships[-1]["membership_ref"],
        )

    result: dict[str, Any] = {
        "scope_kind": command.scope_kind,
        "project_ref": owner_context.project_id,
        "memberships": memberships,
        "next_cursor": next_cursor,
    }
    if command.scope_kind == "tenant":
        result["tenant_ref"] = owner_context.tenant_id
    return result

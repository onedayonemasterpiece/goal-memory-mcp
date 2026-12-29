# Tenant/project membership tool contract — GM-0523

| Field | Value |
|---|---|
| Task | GM-0523 / revision 2 (resolves GM-0526) |
| Status | Accepted design contract; application, membership tables, trusted bootstrap and authorization enforcement are not implemented or live-verified |
| Date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Dependencies | GM-0108 security/authorization model; GM-0112 common typed mutation contract |

## 1. Purpose and boundaries

This contract adds the missing fixed tool surface for administering the tenant and project membership records proposed by GM-0108. It defines exactly three operations:

- `membership.list` — read a bounded, sanitized membership page;
- `membership.grant` — create, reactivate or revise one membership;
- `membership.revoke` — revoke one exact membership revision.

The operations administer canonical `principals`, `tenants`, `tenant_memberships`, `projects` and `project_memberships` in Goal Memory's own PostgreSQL database. The accepted `domain_events` ledger remains the only mutation/idempotency receipt ledger. These relations are proposed, not existing tables; GM-0524 owns their migrations, constraints, initial owner bootstrap and persistence implementation.

This contract does not select an identity provider, add a separate identity or authorization service, create a second database/store, or implement migrations. It does not change the existing Goal/Task/owner-control tool contract or its common receipt semantics. RKB and DevCoveer stores remain reference/host mechanisms, not Goal Memory domain stores.

## 2. Authority and scope invariants

### 2.1 Actor is server-derived

For every operation, the application derives the acting principal from the verified MCP transport/authentication context as the stable trusted `(issuer, subject)` identity described by GM-0108. The caller cannot select or assert the actor.

No operation accepts authority-bearing actor fields such as `principal_id`, `issuer`, `subject`, `tenant_id`, `owner`, `is_admin`, caller permissions, actor role, database role, authenticated headers or authorization grants. Unknown fields are rejected by strict schemas. A role value in a grant request describes the target membership being changed; it never authenticates the actor or grants the caller authority.

### 2.2 Project selector and tenant resolution

Every operation requires an exact `project_id` selector.

- For `scope_kind="project"`, the server resolves that exact project and its authoritative tenant.
- For `scope_kind="tenant"`, the selected project is only a context anchor: the server derives its tenant through the canonical `projects.tenant_id` relation and administers tenant-wide membership for that tenant. The caller does not supply a tenant ID.
- The server resolves the selected project and its tenant internally, without disclosing either to the caller, then checks that the actor is an active `tenant_owner` of the derived tenant. Tenant-owner authority is sufficient to administer membership without a separate project-membership row, but only within this tenant. A project ID is a locator, not a grant.
- A tenant owner may administer memberships only within that same tenant. Tenant ownership never crosses tenant boundaries.

A missing or inaccessible project is reported without exposing whether an inaccessible project or its tenant exists. Every list query is scoped in SQL to the resolved project/tenant before rows or counts are returned. The required `project_id` also preserves GM-0112's project-scoped idempotency namespace for tenant-level mutations.

**Initial project context:** the trusted first-owner bootstrap must create one operator-configured initial project, linked to the new tenant, in the same Goal Memory-owned PostgreSQL transaction as the tenant, configured owner principal/membership and initial `domain_events` receipt. The stable initial project identifier is supplied through trusted, non-secret runtime configuration (for example `GOAL_MEMORY_INITIAL_PROJECT_ID`); it is never accepted from an MCP caller or used as an authority claim. Provisioning occurs after migrations and before readiness/domain requests are served. The bootstrap inserts/resolves the project before writing the bootstrap event, so the existing project-scoped idempotency contract remains unchanged. The transaction either commits the tenant, owner, project and receipt together or rolls them all back. Replaying the same trusted configuration must return the same project/receipt; a conflicting existing project or tenant binding fails closed. The operator bootstrap readback exposes the exact `project_id` for subsequent `membership.*` calls. This is bootstrap provisioning, not a public `project.create` tool; additional project lifecycle is outside this contract.

### 2.3 Target principal and membership scope

Mutations identify the target with `target_principal_ref`, an opaque reference to an already provisioned row in the canonical `principals` relation. It is a target locator only: it is not an authenticated principal claim and does not confer authority. Raw issuer/subject values and caller-supplied principal IDs are not accepted. An unknown target is not auto-created from request data; it returns a non-disclosing `NOT_FOUND` outcome and performs no write.

The trusted process by which a new target principal becomes provisioned is deliberately not invented here. GM-0525 is registered to resolve that boundary against the selected runtime/authentication adapter. Until that is accepted, only already provisioned principal references can be granted.

Tenant and project membership are distinct records:

- Tenant membership carries `tenant_role` = `member` or `tenant_owner`.
- Project membership carries `project_permission` = `reader`, `contributor` or `maintainer`.
- Tenant `member` does not itself grant project access. A project grant is required unless the principal is an active tenant owner of the project's tenant.
- An active tenant owner inherits the project permission minima only for projects in that tenant, as defined by GM-0108.

## 3. Fixed tool schemas

The server registers only the following fixed names and strict JSON schemas. No dynamic tool names, handler selection, table names, SQL fragments, arbitrary query filters or caller-selected database are accepted.

### 3.1 `membership.list` (read-only)

Request:

| Field | Required | Contract |
|---|---|---|
| `project_id` | yes | Exact context project; tenant is derived by the server. |
| `scope_kind` | yes | `tenant` or `project`. Selects which membership relation to list. |
| `limit` | no | Integer 1–100; default 50. |
| `cursor` | no | Opaque keyset cursor bound to this actor, project, scope and ordering. |

Authorization: actor must be an active `tenant_owner` of the tenant derived from `project_id`, for both tenant and project membership listings. This matches the GM-0108 permission matrix; project membership alone is not sufficient to administer membership.

Response:

- `scope_kind`, the resolved project reference and, for tenant scope, a non-sensitive tenant reference;
- `memberships[]`, each with `membership_ref`, `target_principal_ref`, `state` (`active` or `revoked`), exactly one of `tenant_role` / `project_permission`, current `revision`, `granted_at`, and nullable `revoked_at`;
- `next_cursor` when another page exists, otherwise null.

The response never contains bearer credentials, tokens, raw authentication headers, issuer/subject values, email addresses, secret configuration or membership rows outside the authorized tenant/project. It does not return counts for unauthorized scopes. Cursor reuse with a different actor, project or scope is rejected as `INVALID_ARGUMENT`.

### 3.2 `membership.grant` (mutation)

Request:

| Field | Required | Contract |
|---|---|---|
| `project_id` | yes | Exact project selector/context anchor; tenant derived by server. |
| `scope_kind` | yes | `tenant` or `project`. |
| `membership_ref` | yes | Stable ID of the membership entity being created or revised. |
| `target_principal_ref` | yes | Existing trusted/provisioned target principal reference. |
| `tenant_role` | tenant scope only | `member` or `tenant_owner`. |
| `project_permission` | project scope only | `reader`, `contributor` or `maintainer`. |
| `expected_revision` | yes | 0 asserts the membership does not yet exist; positive value must equal its current revision. |
| `idempotency_key` | yes | Stable identity for this logical grant. |
| `reason` | yes | Bounded non-secret rationale recorded with the event. |
| `source_refs` | no | Typed provenance references under GM-0112. |

Exactly one scope-specific permission field is allowed. Supplying `tenant_role` for project scope, `project_permission` for tenant scope, both fields, or neither is `INVALID_ARGUMENT`. The requested target permission is mutation data only; the server independently authenticates and authorizes the actor.

Authorization: the actor must be an active tenant owner of the tenant derived from the exact selected project. The target principal must already resolve in the canonical principal relation. `membership.grant` cannot grant or elevate the actor's own membership; a self-targeting request that would add or increase the actor's authority is rejected as `FORBIDDEN`. A tenant owner can grant another provisioned principal tenant membership or project permission only inside the owner's tenant.

A first grant uses `expected_revision=0`. Re-granting a revoked membership or changing an existing target permission uses its exact current `membership_ref` and positive current revision; it appends a new immutable revision and never erases the revocation/history. The unique relationship is one target principal per exact tenant or project scope. An existing active membership with the same permission is a no-op conflict, not a second row.

### 3.3 `membership.revoke` (mutation)

Request:

| Field | Required | Contract |
|---|---|---|
| `project_id` | yes | Exact project selector/context anchor; tenant derived by server. |
| `scope_kind` | yes | `tenant` or `project`; must match the target membership. |
| `membership_ref` | yes | Exact existing membership entity. |
| `expected_revision` | yes | Positive exact current revision. |
| `idempotency_key` | yes | Stable identity for this logical revoke. |
| `reason` | yes | Bounded non-secret rationale recorded with the event. |
| `source_refs` | no | Typed provenance references under GM-0112. |

Authorization is the same tenant-owner check as `membership.grant`. The target membership must belong to the derived tenant/project and match `scope_kind`; a mismatch does not reveal the foreign membership. Revocation appends a new immutable revision with state `revoked`; the previous active revision and grant history remain readable to an authorized tenant owner.

A principal's own membership may be revoked only if doing so preserves at least one other active tenant owner. A project membership revoke has no tenant-owner-count effect. Repeating an already committed identical request returns its original receipt with `replayed=true`; a new key against an already revoked membership returns a non-mutating `INVALID_TRANSITION` outcome.

## 4. Revision, idempotency and transaction semantics

All mutations use the GM-0112 common mutation envelope and receipt contract. The scope anchor `project_id` is required even for a tenant-level change; it provides the existing project-scoped idempotency namespace while the server derives the actual tenant. The request digest covers the fixed operation name, project anchor, scope kind, membership reference, target principal reference, expected revision, requested target permission, reason and normalized source references.

For each grant/revoke, the server:

1. validates the strict operation schema and bounds;
2. derives the actor from the verified transport context;
3. resolves the exact project, derives its tenant, and verifies the actor is an active tenant owner of that tenant;
4. resolves the target principal and membership only within that authorized scope;
5. checks the exact `expected_revision` and the target/scope relationship;
6. validates self-grant and last-owner invariants;
7. in one Goal Memory-owned PostgreSQL transaction, writes the current membership head, immutable membership revision and one `domain_events` record with actor, target, scope, revision, request digest, idempotency key and result reference;
8. commits before returning a successful domain receipt.

The membership mutation and its event/idempotency receipt commit atomically. PostgreSQL uniqueness and transaction constraints enforce one membership relationship per target and scope. No second receipt store, local mirror, retry queue, identity database or window-long transaction is introduced.

Same project + same idempotency key + same semantic digest returns the original committed receipt with `replayed=true`. Same key with a different digest returns `IDEMPOTENCY_CONFLICT` and changes nothing. A stale revision returns `REVISION_CONFLICT` with only safe current-revision metadata. A pre-commit transaction failure returns `WRITE_FAILED`; the caller may retry the same intent with the same key. If the connection is lost around commit, return/record `WRITE_OUTCOME_UNKNOWN` and reconcile only by the original idempotency key against `domain_events`; never invent a second key.

The successful receipt contains the GM-0112 fields: `domain_event_id`, `entity_type`, `entity_id`, `revision`, `idempotency_key`, `request_digest`, `committed_at`, `database_generation`, `writer_generation` and `replayed`. A successful MCP response is not emitted before the authoritative PG commit is known.

## 5. Last-owner and concurrency invariant

A tenant must always retain at least one active `tenant_owner`. A request that revokes or demotes the last active owner is rejected with `LAST_TENANT_OWNER`; an owner grant that adds a replacement owner may proceed in its own committed mutation before a later revoke.

For tenant-level owner grant/revoke, the transaction locks the canonical tenant row, re-reads current active owner memberships, applies the requested change and appends the `domain_events` receipt before commit. This uses the existing tenant row and PostgreSQL transaction semantics; it does not add a lock table, lease, coordinator or recovery service. Concurrent requests are serialized on that canonical tenant row, so two owners cannot concurrently remove one another and leave the tenant ownerless.

A project membership change is also bound to the tenant derived from the selected project. It cannot change a different tenant, and it does not alter tenant-owner count.

## 6. Revocation and immediate authorization

Every MCP tool call re-reads the current membership needed for its authorization decision from Goal Memory's canonical database. A committed revoke is effective for the next authorization decision; no unbounded membership cache or stale authenticated-session role is authoritative. Existing transport authentication may remain connected, but the next operation is denied when the current active membership no longer authorizes it.

For list and mutation errors, use the common GM-0112 semantics:

| Outcome | Meaning |
|---|---|
| `UNAUTHENTICATED` | No verified runtime principal is available. |
| `FORBIDDEN` | Verified actor is not an owner for the exact tenant or attempts self-escalation. |
| `NOT_FOUND` | Project, target principal or membership is absent/inaccessible within the actor's authorized view; do not disclose foreign existence. |
| `INVALID_ARGUMENT` | Unknown/authority-bearing field, invalid enum, scope/permission mismatch, malformed cursor or invalid bounds. |
| `REVISION_CONFLICT` | Supplied expected revision is stale. |
| `IDEMPOTENCY_CONFLICT` | Same project/key was used for a different semantic request. |
| `LAST_TENANT_OWNER` | The requested change would leave no active tenant owner. |
| `INVALID_TRANSITION` | The same membership is already revoked or the requested no-op grant is already active. |
| `WRITE_FAILED` / `WRITE_OUTCOME_UNKNOWN` | Transaction rollback / ambiguous commit; use the original key for reconciliation. |
| `SOURCE_UNAVAILABLE` / `NOT_READY` | Goal Memory's authoritative PG/runtime cannot safely serve the operation. |

Errors are sanitized and do not include secrets, raw identity claims, inaccessible rows or SQL details.

## 7. Distinguishing contract cases

| Case | Expected outcome | Must not happen |
|---|---|---|
| Tenant owner A selects a project in tenant B | `FORBIDDEN` or non-disclosing `NOT_FOUND` | No membership list, count or mutation in tenant B. |
| Caller supplies `owner=true`, actor role, `tenant_id`, `principal_id`, raw `issuer/subject` or caller permissions | `INVALID_ARGUMENT` | No authority is inferred from request fields. |
| Owner attempts to grant/increase their own membership | `FORBIDDEN` | No self-escalation or revision is written. |
| Target principal ref is not already provisioned | Non-disclosing `NOT_FOUND` | No principal is created from caller-supplied identity data. |
| Expected membership revision is stale | `REVISION_CONFLICT` | No overwrite or partial event. |
| Same key and same digest after lost ACK | Original receipt, `replayed=true` | No duplicate membership or event. |
| Same key with different target/scope/permission/reason | `IDEMPOTENCY_CONFLICT` | Original record is unchanged. |
| Revoke/demote would remove the last tenant owner | `LAST_TENANT_OWNER` | Tenant is never left without an active owner. |
| Two concurrent requests attempt to remove the last two owners | Serialized tenant-row transaction; at most one can commit | No ownerless tenant due to a check-then-write race. |
| Membership revoke commits while the MCP connection stays open | Next authorization check denies the revoked grant | No stale membership cache authorizes the next call. |
| List uses a cursor from another actor/project/scope | `INVALID_ARGUMENT` | No cross-scope page access. |

These cases define contract outcomes; they are not claims that executable tests or a live PostgreSQL target have already passed. GM-0524 owns deterministic synthetic contract/fault coverage for persistence; GM-0507 owns the broader security regression suite and target-specific boundary. Synthetic PASS must remain labelled synthetic and cannot prove live PG, authentication or deployment behavior.

## 8. Implementation and verification crosswalk

| Area | Owner | Acceptance boundary |
|---|---|---|
| Membership relations, revisions, uniqueness and tenant/project foreign keys | GM-0524 | Goal Memory-owned migration applies and reads back; no RKB schema or second store. |
| Trusted principal provisioning/lookup for grant targets | GM-0525 (analysis first) | Exact selected runtime/auth source and safe provisioning path are established before implementation is claimed. |
| Initial project context for tenant-scoped administration | GM-0524 (implementation; GM-0526 analysis accepted) | Trusted bootstrap creates/read-backs one configured initial project atomically with tenant, owner and bootstrap event before serving; the existing project-scoped idempotency selector is unchanged. |
| Fixed `membership.list/grant/revoke` tool registration and authenticated routing | GM-0015 and GM-0524 | Exact tool schemas, actor derivation and authorized read/write paths in the Goal Memory app. |
| Atomic membership/event write and last-owner serialization | GM-0524 | Same-transaction readback, duplicate replay, conflicting-key rejection and concurrent last-owner tests. |
| Synthetic security and revocation tests | GM-0507, GM-0524 | Cross-tenant, self-grant, stale revision, lost ACK, immediate revoke and secret/error redaction. |
| Live target/PG/auth/readiness proof | GM-0016, GM-0507, GM-0516 | Separate real Goal Memory target receipts; fixtures are not live evidence. |

## 9. Simplicity review and task disposition

- **Who notices / how often:** every tenant owner when listing or changing tenant/project memberships, and every authenticated MCP caller on the next access check after a membership change.
- **Concrete gap:** the accepted first-owner bootstrap creates a tenant and owner principal/membership but no project; all three GM-0523 operations require `project_id` and derive tenant through `projects.tenant_id`, so an empty tenant has no usable membership-administration context.
- **Root rule:** the project selector is also GM-0112's idempotency namespace. Trusted bootstrap can seed one stable configured project before writing its receipt, preserving that existing contract; the missing work is bootstrap scope, not a broader tenant-scoped mutation envelope.
- **Net production code lines:** 0; this is one architecture contract.
- **Deliberately not added:** second identity/membership store, new auth proxy, membership cache, ACL daemon, queue, scheduler, lease, lock table, retry controller, alternate receipt journal or caller-selectable SQL/handler.
- **Reused:** GM-0108 principal/tenant/project authorization model; GM-0112 fixed-tool, revision, idempotency and `domain_events` semantics; Goal Memory's existing PG transaction and constraints.
- **Task discovery:** GM-0524 remains the single implementation owner; its scope includes creating and reading back one trusted configured initial project atomically with tenant, configured owner principal/membership and bootstrap `domain_events`, then implementing all three fixed tools and focused contract tests. GM-0525 remains OPEN for safe trusted target-principal lookup/provisioning. GM-0526 is accepted with `docs/research/tenant-first-project-provisioning.md` (SHA-256 `1507e77c21b1e74767b6429d2ce30f64b28b719207c48c252451acd5a0693bed`); its finding resolves the initial-context ambiguity without a new task ID. GM-0524 already depends on both prerequisites. No identity provider, public project-creation tool or parallel store is chosen here.
- **Verification boundary:** this source-grounded artifact requires complete readback and digest/structure checks. No executable MCP app, migration, PostgreSQL membership write, authentication adapter, security test, Kaggle operation, deployment or ChatGPT connection was run. No local, provider or production security PASS is claimed.

## 10. Source basis and precedence

| Source | Accepted source revision / digest | Use |
|---|---|---|
| GM-0108 security model | `docs/design/security-model.md`, SHA-256 `c5b624a6898be0ff16642da99eded62851774b0bc54b56803d5631220e0c3c08` | Trusted actor, proposed relations, owner-only authority, per-request membership and tenant boundary. |
| GM-0112 control tool contract | `docs/design/control-tool-contract.md`, SHA-256 `8e088ef86f54f1db7974aa7643eda65542b0e634686d9d93b1477774967152d5` | Fixed tool schemas, expected revisions, idempotency, domain-event receipt and ambiguous-commit reconciliation. |
| GM-0526 first-project provisioning analysis | `docs/research/tenant-first-project-provisioning.md`, SHA-256 `1507e77c21b1e74767b6429d2ce30f64b28b719207c48c252451acd5a0693bed` | Source-pinned gap and trusted first-project bootstrap decision; analysis only, implementation remains GM-0524. |
| Current project instructions | `AGENTS.md`, SHA-256 `c2330809740c2b56d3d8da3d6d1b540941afca640f763a383d2856504d80cf4b` | Same-window follow-up registration and one canonical backlog. |
| Task window contract | `docs/TASK_WINDOW_CONTRACT.md`, SHA-256 `825d1c2011d1e5604472fa0d036d9c91c06584a848bfa7cf4c10200e2c6695df` | Bounded artifact, acceptance evidence and canonical-main closeout. |
| Devserver simplicity policy | `codex-devcoveer-mcp/main`, `skills/devserver-simplicity/SKILL.md`, blob `dbc6271eecf2ba12a261bdcf6f009424cc432412` | Keep one authoritative store and prefer the existing transaction/authorization mechanisms. |

**Precedence:** GM-0014/GM-0102 establish Goal Memory's separate runtime/database and canonical domain mappings. GM-0108 governs principal/tenant/project authorization; GM-0112 governs the common mutation/receipt contract. This artifact accepts the typed membership API design only; it does not accept membership implementation or live authorization.

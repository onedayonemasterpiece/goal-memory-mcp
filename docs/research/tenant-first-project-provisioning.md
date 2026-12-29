# First-project provisioning for tenant membership administration — GM-0526

| Field | Value |
|---|---|
| Task | GM-0526 / revision 1 |
| Status | Accepted source-grounded analysis; implementation belongs to GM-0524 |
| Date | 2026-12-29 |
| Canonical source | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Launcher window | `12b36472-024a-4806-ac3b-e767de3459da` |
| Parent/design | GM-0523, `docs/design/access-control-tool-contract.md` |

## Finding

There is no accepted project-create or project-provisioning API in the current repository. The current runnable `server.py` is only a loopback Streamable HTTP shell; its module docstring explicitly says domain tools, authentication and PostgreSQL wiring remain future implementation. A complete current-worktree search for `project.create` and `provision project` returned no matches (58 files / 2,022,089 bytes scanned; complete, no truncation). `Settings.from_env()` has no initial project setting.

The accepted security model defines trusted first-owner bootstrap as creating the tenant, configured owner principal/membership and initial event in Goal Memory's own PostgreSQL. It does not create a project. In contrast, the accepted GM-0523 membership contract requires an exact `project_id` for all three `membership.list/grant/revoke` operations. For tenant scope it derives the tenant only by resolving that project through `projects.tenant_id`. Therefore the just-bootstrapped empty tenant has no usable context for tenant-scope membership administration. This is a real contract gap, not evidence of a deployed failure: the application, PG schema and membership tools are not yet implemented.

## Decision

GM-0524's trusted first-owner bootstrap must seed one configured initial project in the same Goal Memory-owned PostgreSQL transaction as the tenant, configured owner principal/membership and initial `domain_events` receipt.

- The initial project has a stable, explicit non-secret identifier supplied by trusted operator/runtime configuration (implementation may name the setting `GOAL_MEMORY_INITIAL_PROJECT_ID`). The identifier is never accepted from an MCP request as proof of tenant or authority.
- Provisioning runs through the existing trusted migration/bootstrap path after migrations and before readiness/domain requests are served. It is not a public `project.create` MCP tool.
- The bootstrap transaction inserts/resolves the project with its authoritative `tenant_id` before recording the bootstrap event, so the event can retain GM-0112's existing project-scoped idempotency namespace. Project, owner/tenant records and bootstrap receipt either commit together or roll back together.
- A restart/replay with the same trusted bootstrap configuration must read the same project and receipt; it must not create another project or silently rebind the project to a different tenant. A conflicting pre-existing project/configuration fails closed.
- The operator bootstrap receipt/readback must expose the exact resulting `project_id` (and safe tenant/project references) so the configured owner can use it in `membership.*` calls.

## Why this is the smallest compatible path

GM-0112 explicitly scopes mutation idempotency keys by project. Changing that common envelope to tenant scope would broaden every control mutation and weaken the already accepted contract without evidence that it is necessary. A trusted bootstrap can create the first project and append its receipt in one transaction, using that newly inserted project as the receipt's existing scope.

No separate project registry, tenant selector, identity service, database, queue, scheduler, public project-creation tool or second receipt ledger is needed. Additional project lifecycle/creation is outside this task; the immediate required outcome is one valid initial project context for the existing membership administration API.

## Source evidence

| Source | Exact source revision | Evidence |
|---|---|---|
| `docs/design/security-model.md` | current main blob `77f80a6ecd40b962a763973c38880fe2933a16f0` | §3.3, lines 73–75: trusted bootstrap creates tenant, configured owner principal/membership and initial event in the same Goal Memory DB; no project is specified. Lines 55–58 define separate `tenants`, `tenant_memberships`, `projects(tenant_id)` and `project_memberships`. |
| `docs/design/access-control-tool-contract.md` (GM-0523) | current main blob `3e78a9b4a6161d6b210bff1056b8921068d1a6af`; SHA-256 `6b61ad890f7105a94488f8711c736ecc7268757243b58770acdc47d1b0e5490e` | §2.2, lines 31–40: every operation requires `project_id`; tenant is derived through `projects.tenant_id`; the contract already records the empty-tenant gap. |
| `docs/design/control-tool-contract.md` (GM-0112) | current main blob `e2fdecaeabe71012af711d037602a2ffba3eb20e` | Lines 40, 48, 52–60: project is a selector rather than authority; actor is server-derived; uniqueness scope for idempotency keys is the project; replay/conflict and commit semantics. |
| `docs/design/deployment-and-recovery.md` | current main blob `a722caebf2521305174e61a1d6d407e47172336f` | §4, lines 68–88: migration/bootstrap and role setup precede app start; readiness and authenticated MCP proof follow startup. This fixes the safe place for initial provisioning: trusted PG bootstrap after migrations and before serving. |
| `src/goal_memory_mcp/server.py` | current main blob `374ad39a2ba5e00cea23dd74b9ae506089a93f4e` | 23-line shell only; no domain tool handlers, auth or PG wiring. |
| `src/goal_memory_mcp/config.py` | current main blob `ac7fd5e6350ec7b14777121574d12805d4758c50` | `Settings.from_env()` includes target, PG generation, pool and auth settings but no initial project identity. |
| Current source search | HEAD `0681b20c8494c707ae88a4e91c208e1195adf76d` | `project.create` and `provision project` both returned complete no-match searches over 58 files; not a claim about a future runtime. |

## Task disposition and acceptance boundary

- GM-0526 is accepted for this analysis artifact only. The initial-project bootstrap implementation is assigned to existing GM-0524; its row and the GM-0523 contract must be updated together. No new task ID is needed because GM-0524 already owns first-owner bootstrap, the tenant/project relations and the membership tools.
- GM-0525 remains open for its separate trusted target-principal lookup/provisioning decision. It is not duplicated or resolved by this project-context finding.
- No code, SQL migration, database or production setting was changed. No unit test applies to a source-grounded design task. No Goal Memory PG transaction, authenticated request, deployment, Kaggle operation or live membership authorization was exercised.
- Next implementation owner: GM-0524, after its remaining prerequisites (including GM-0525) are accepted. Live target proof remains with GM-0016/GM-0507/GM-0516.

## Devserver simplicity review

- **Who notices / how often:** the configured tenant owner on first setup and whenever opening the first tenant-scoped membership administration call.
- **Concrete gap:** the accepted bootstrap creates the tenant/owner but not the project required by every accepted `membership.*` operation.
- **Root rule:** `membership.*` derives tenant from a required project selector, while GM-0112 keeps idempotency scoped to a project.
- **Added production code/infrastructure:** none. The decision adds only one trusted bootstrap input and reuses the same Goal Memory PG transaction and `domain_events` ledger already owned by GM-0524.
- **Deliberately not added:** caller-supplied tenant authority, tenant-scoped idempotency, public `project.create`, a second store, service, queue, retry or recovery controller.
- **Distinguishing verification for GM-0524:** on a fresh synthetic bootstrap, one configured project and its tenant/owner/bootstrap event are visible together; replay yields the same project and event; a conflicting project/tenant binding is rejected. Then the returned exact `project_id` is accepted as context by a tenant-scope membership list. These are future implementation tests, not tests run in this analysis window.

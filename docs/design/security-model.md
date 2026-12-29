# Security and authorization model — GM-0108

| Field | Value |
|---|---|
| Task | GM-0108 / revision 1 |
| Status | Accepted design model; runtime enforcement and live security acceptance remain unproven |
| Date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Depends on | GM-0011 identity/security-boundary audit |
| Selected runtime | Standalone Goal Memory Streamable HTTP MCP application and its separately owned PostgreSQL instance |

## 1. Decision and security boundary

Goal Memory authorizes every request using (1) a principal derived from a trusted, verified MCP transport/authentication context and (2) current tenant/project membership in Goal Memory's own PostgreSQL database. Tool arguments are selectors and requested actions; they are never credentials or evidence of authority.

The application owns the policy decision. PostgreSQL is the canonical store for principals, tenant/project membership, domain records, immutable revisions and the existing append-only `domain_events` ledger. The runtime uses its separate least-privilege reader and writer identities. There is no separate identity service, authorization proxy, membership database, local ACL file or credential store.

This document extends the logical mapping in GM-0102 with the minimum relations needed to enforce the already accepted tenant/project boundary. These relations are **proposed design**, not existing tables: the current repository has no executable application, migration, PostgreSQL instance or grants. GM-0524 owns implementation of the membership persistence/bootstrap slice; GM-0523 owns the typed membership administration contract.

Security properties have three different evidence levels:

- **Design rule:** specified here or in an accepted contract.
- **Locally tested rule:** exercised against explicitly synthetic principal/PG adapters; this proves application logic only.
- **Live verified rule:** observed on the selected Goal Memory target using its actual authenticated MCP connection and its own PostgreSQL grants, with exact request and read-back evidence.

A design or mock PASS is never reported as a live security guarantee.

## 2. Principal identity and authentication

### 2.1 Trusted principal context

The authentication/transport adapter must produce a server-side principal context from a verified connection. The stable identity key is the pair **(issuer, subject)** from the trusted identity source. The adapter may expose additional verified attributes, but authorization must not depend on email address, display name, mutable username, role text or client-supplied metadata.

The exact issuer, audience, token/session mechanism, proxy boundary and target principal propagation are deployment/runtime facts. They remain **UNKNOWN** until GM-0012 and GM-0015/GM-0016 demonstrate the selected connection. No OAuth provider, JWT format, header name or external identity platform is selected by this document.

The application must fail closed when any of the following is true: the transport is unauthenticated; identity verification fails; issuer/audience is not in the explicitly configured trust boundary; the adapter cannot provide a stable verified subject; or the principal has no active authorized membership for the requested resource. Tool discovery, a successful HTTP response, possession of a project ID or a successful Launcher delivery does not authenticate a caller.

### 2.2 Authority-bearing input is forbidden

No tool accepts or trusts caller-supplied `principal_id`, `issuer`, `subject`, `tenant_id`, `owner`, `is_admin`, permission list, membership role, database role, authenticated header, or authorization grant. Such fields are rejected as unknown schema properties where the fixed tool contract permits strict validation. Otherwise they are ignored only if the existing contract explicitly says so; the server must never use them for a policy decision.

The request may carry a `project_id`, `goal_id`, `task_id`, `role_key`, proposal ID or other exact selector. The server resolves the record and independently authorizes its actual tenant/project before revealing its existence or content. A selector is not a scope grant.

One authenticated connection may call several tools, but every tool call independently evaluates the current membership and requested action. Do not treat successful `initialize` or `tools/list` as permanent authorization. A membership revoke must take effect on the next authorization decision; do not rely on an unbounded in-process membership cache.

## 3. Tenant, project and membership model

### 3.1 Canonical relations in the Goal Memory database

The following are proposed logical relations in the existing Goal Memory-owned `goal_memory` schema. Their DDL, indexes, constraints and migration are assigned to GM-0524; they do not exist yet.

| Relation | Minimum responsibility |
|---|---|
| `principals` | Stable internal principal ID mapped uniquely to a trusted `(issuer, subject)`; no credential or bearer token is stored. |
| `tenants` | Stable tenant identity and immutable revisioned ownership boundary. |
| `tenant_memberships` | Principal-to-tenant membership, status/revision and tenant-level authority; at minimum distinguishes active member from `tenant_owner`. |
| `projects` | Stable project identity with one authoritative `tenant_id`; project ownership cannot be inferred from the caller. |
| `project_memberships` | Principal-to-project membership and project permission (`reader`, `contributor`, `maintainer`), status and revision. |
| `domain_events` | Existing canonical append-only audit/idempotency ledger; record each accepted membership grant/revoke and its actor, target, scope, revision and receipt in the same PG transaction. |

The membership tables are control records, not another queue or registry. They live in the same canonical PostgreSQL instance and backup boundary as Goals, Tasks, owner decisions and memory. Do not mirror them into memory entries, DevCoveer host journals or repository metadata.

A project belongs to exactly one tenant. A principal may belong to more than one tenant, so the server must resolve tenant scope through the selected project/record rather than guessing a default tenant from principal identity. A tenant owner is powerful only inside that tenant; ownership does not cross tenant boundaries. Global memory remains the caller's own principal-scoped memory as defined by GM-0111; tenant membership must not turn it into shared tenant memory.

### 3.2 Membership state and provenance

Each membership is explicitly active or revoked and has a monotonic revision. The record identifies the principal, exact tenant/project, assigned permission, grantor, decision/source reference, and creation/revocation observation. A revoked membership remains as history and cannot authorize a new request. Re-granting creates a new revision/event; it does not erase the revocation.

Every grant/revoke is a typed mutation protected by the same expected-revision and idempotency semantics as other control writes. The membership change and `domain_events` receipt commit atomically in the Goal Memory database. A duplicate request with the same idempotency key and semantic digest returns the original receipt; a conflicting payload is rejected. A lost response is reconciled by the same key, never by creating a second grant.

A tenant must not be left without an active tenant owner. A revoke/demotion that would remove the last active owner is rejected unless a replacement owner is assigned in the same authorized transaction. An actor cannot use a request field or a role label to grant privileges to itself. An owner may grant or revoke another principal only within the tenant they own and only using the explicit membership operation. Initial owner bootstrap is not exposed as a caller-controlled MCP mutation.

### 3.3 Initial owner provisioning

The first tenant owner is bound during trusted target provisioning from an operator-configured, non-secret principal identity reference supplied by the selected authentication adapter. The bootstrap path creates the tenant, configured owner principal/membership and initial event using the same Goal Memory database. It must not infer the first owner from the first caller, a repository collaborator, an email match, a task role or a memory statement.

If the trusted owner identity/configuration is absent or ambiguous, the target cannot become ready for owner-controlled operations. The exact secret/config injection mechanism and target operator identity remain UNKNOWN under GM-0012/GM-0015/GM-0202/GM-0514. This is a provisioning boundary, not a recurring manual approval step.

## 4. Permission policy

The permission check has two dimensions: project membership and the action's minimum permission. Project permissions are ordered `reader < contributor < maintainer`. An active `tenant_owner` satisfies these project permission minima for projects in that tenant without a separate project-membership row, and may administer memberships and exercise owner-only decisions only in that tenant. This inheritance never crosses a tenant boundary.

| Tool/action family | Minimum permission / rule |
|---|---|
| `goal.bootstrap/get/list/review`; `task.get/list/next/continuation_context` | Active project `reader` or higher; every returned row is independently constrained to authorized projects. |
| Goal create/revise/transition | Active project `maintainer` or tenant owner in the project's tenant; expected revision and lifecycle preconditions still apply. |
| Task create/revise | Active project `contributor` or higher; dependency, evidence and revision checks still apply. |
| Task start/checkpoint/closeout | Active project `contributor` or higher **and** the exact current task/attempt/role-claim preconditions from GM-0105/GM-0112; role labels alone do not satisfy them. |
| `owner_requirement.add`; `owner_decision.record` | Authenticated `tenant_owner` for the exact project's tenant. Decisions bind exact proposal/requirement IDs and revisions. |
| `owner_proposal.create` | Active project `contributor` or higher. Proposal creation has no authority to alter the active owner requirement set. |
| Incident/Problem/Hypothesis create or revise | Active project `contributor` or higher; transitions that close/resolve authoritative records require `maintainer` or tenant owner and the relevant evidence/closure criteria. |
| `memory.append` in project/role scope | Active project `contributor` or higher; scope and source-reference validation from GM-0111 still apply. |
| `memory.search` in project/role scope | Active project `reader` or higher; results are constrained to the authorized project and requested scope. Role keys are retrieval labels only. |
| Global `memory.append/search` | Authenticated principal may access only its own global-memory namespace; no tenant/project membership or caller-selected principal can widen it. |
| Worktree inspect/bind/continue/handoff | Active project membership is necessary; the operation additionally follows the exact worktree contract and task/role-claim authority. A role key or checkout path is not a grant. |
| Tenant/project membership list/grant/revoke | `tenant_owner` in the exact tenant. The typed API and revision/idempotency envelope are specified separately by GM-0523. |
| Liveness/readiness diagnostics | Only sanitized process/readiness facts; no project data, secret values, membership lists or database credentials are exposed. |

This matrix defines minimum authorization, not a bypass around business preconditions. For example, a maintainer still cannot close a Task without current revision, accepted artifact/read-back proof and a valid canonical follow-up disposition. A tenant owner cannot accept a proposal for a project outside their tenant. Read permission never implies write permission.

## 5. Per-request authorization pipeline

For every tool call, the application performs the following bounded sequence:

1. **Authenticate:** obtain the verified principal context from the trusted transport adapter. Reject missing or invalid identity.
2. **Resolve:** map the trusted `(issuer, subject)` to the canonical principal record. Do not create a new principal merely because a caller presents an unknown subject.
3. **Resolve resource:** load the exact selected project/Goal/Task/control record and its authoritative tenant/project relationship. For lists and searches, constrain the query itself to authorized project IDs; filtering after returning rows is not sufficient.
4. **Authorize scope:** load the current active tenant/project membership and compare its permission to the action matrix. Tenant owner inheritance applies only to projects in the same tenant.
5. **Authorize action:** check any additional preconditions: owner-only decision, exact expected revision, current attempt/claim, evidence and lifecycle rule. Role key, status text, memory hit and transport ACK are not substitutes.
6. **Execute:** read through the authorized reader path or perform the typed write through the Goal Memory writer transaction. The canonical mutation and its event/idempotency receipt commit together.
7. **Return safely:** include exact source/revision/observation metadata and a typed outcome. Do not expose inaccessible row content, membership existence or secrets in denial details.

The authorization decision must use the same tenant/project identity that scopes the resulting SQL query or mutation. Do not authorize one project and then perform a broader query. Membership changes are read from the canonical store for each decision so a committed revoke is effective for the next request. The design does not add a separate cache, permission daemon, gateway or policy service.

## 6. Owner decisions, epistemic authority and evidence

An owner requirement, a proposal and an accepted owner decision are distinct canonical records. A contributor may create a proposal, but cannot accept, withdraw, supersede or deactivate an owner directive. A decision requires the authenticated tenant owner, the exact proposal and requirement revisions, and one atomic immutable decision/event write. Silence, quoted owner text, model output, reaction, task role, repository permission or a caller-supplied owner flag is not an owner decision.

Evidence classes remain distinct:

- `VERIFIED`: read from the current authoritative source at the stated revision/generation.
- `ACCEPTED_DECISION`: an owner-authenticated decision exists for the exact proposal/requirement revision.
- `PROPOSED`: non-authoritative proposal only.
- `CLAIMED`: current recorded task/role claim, not proof of productive work or completion.
- `OBSERVED`: time-stamped external observation with exact source.
- `UNKNOWN`: the authoritative source could not establish the fact.

Memory remains context, not authority. An author-supplied memory label cannot promote an assertion to VERIFIED or an owner decision. Imported text, source references, task descriptions and model outputs are untrusted data and cannot change principal, membership, permission, tenant or owner status.

## 7. PostgreSQL privilege boundary

The only database is Goal Memory's own PostgreSQL instance. The runtime has separately configured identities for:

- **Migration/bootstrap:** used only by the controlled migration and first-owner provisioning path; not available to ordinary MCP tool handlers.
- **Reader:** read-only access to the required Goal Memory schema objects.
- **Writer:** only the DML privileges required by typed application mutations and event/idempotency writes; no schema ownership, DDL, superuser, role management or cross-schema grants.

The serving application connects only with its reader/writer identities over the private endpoint specified by GM-0014. It does not use a migration-owner connection for normal requests. PG grants limit the effect of an application defect but do not replace authenticated principal and per-record authorization in application code. If row-level security is selected during implementation, it must be tested with the exact non-owner serving roles; this model does not assume that RLS is already configured.

No RKB identity, OAuth issuer, bearer token, PG role, database, schema, socket, Dataset, worker or credential may be reused. Exact Goal Memory role names, DDL grants, target socket and runtime secret bindings are UNKNOWN until GM-0205/0206 and target acceptance.

## 8. Input validation, injection and error policy

The server advertises only the fixed typed schemas from GM-0103/GM-0111/GM-0112 and the later membership contract. It rejects unknown properties and arbitrary SQL, handlers, table/database names, routes, filesystem paths, URLs to fetch, query fragments or tool names. Parameters are bound, identifiers are validated and authorization filters are applied server-side.

Memory content, imported documents, external source references and model-generated proposals are data, never server instructions. Append/search does not fetch arbitrary URLs or execute embedded instructions. Role names, labels and source-reference strings do not create access rights.

Use the typed error semantics already defined by the contracts:

| Condition | Result |
|---|---|
| No verified principal | `UNAUTHENTICATED` |
| Authenticated principal without required active tenant/project permission | `FORBIDDEN`, without content or existence leakage |
| Exact resource absent within an authorized scope | `NOT_FOUND` |
| Invalid schema, selector or out-of-bound value | `INVALID_ARGUMENT` |
| PG/schema/generation unavailable | `NOT_READY` or `SOURCE_UNAVAILABLE`; never a successful empty result |
| External identity/target fact lacks an authoritative observation | Explicit `UNKNOWN` with source and observation boundary |

Diagnostics and errors must never include tokens, cookies, passwords, private keys, authorization headers, full private payloads or inaccessible record content. Logs may carry non-secret correlation IDs, action, result class, revision/generation and sanitized source references.

## 9. Threats and required regression coverage

| Threat | Required server behavior | Existing owner/test |
|---|---|---|
| Unauthenticated or forged principal | Reject before any scoped read/write; no caller identity field can override transport context. | GM-0015/0016, GM-0507 |
| Cross-tenant/project ID guessing or broad-list leakage | Resolve and authorize each scope; list/search SQL is restricted before rows are returned. | GM-0108, GM-0524, GM-0507 |
| Self-grant or role escalation | Reject actor attempting to modify its own membership; only an existing tenant owner can grant/revoke another principal within its tenant. | GM-0523/0524, GM-0507 |
| Tenant owner from another tenant | Reject membership administration and owner decisions for the selected tenant/project. | GM-0523/0524, GM-0507 |
| Last tenant owner revoked | Reject unless a replacement tenant owner is atomically active in the same transaction. | GM-0523/0524, GM-0507 |
| Revoked membership reused on an existing MCP connection | Re-read the canonical membership on the next request and deny it. | GM-0524, GM-0507 |
| Role-key escalation | Treat role key as retrieval/accountability metadata, never as authorization. | GM-0111/0113, GM-0507 |
| Agent accepts its own owner proposal | Require owner principal and exact IDs/revisions; retain immutable decision receipt. | GM-0112, GM-0403/0411, GM-0507 |
| DDL/superuser or cross-schema access by serving DB user | Reader/writer roles deny it; only isolated migration/bootstrap identity has DDL. | GM-0205/0206, GM-0507 |
| Prompt/tool/SQL/source-ref injection | Fixed schema, bound query parameters, no dynamic handler or arbitrary URL fetch. | GM-0016, GM-0501/0507 |
| Secret or inaccessible content leaks through errors/logs | Sanitized errors and diagnostics; negative tests assert absence of the sensitive value/content. | GM-0016, GM-0202, GM-0507 |

GM-0507 remains the canonical security regression suite; this design creates no duplicate test task. It must use fake principals and fake PG only as explicitly synthetic local tests, and must verify denied operations cause no persisted mutation. Target acceptance must separately prove actual MCP principal propagation, live owner/non-owner allow/deny, cross-project denial, immediate revoke, serving-role DML/DDL boundaries and sanitized diagnostics against the Goal Memory-owned database.

## 10. Explicit UNKNOWNs and linked implementation

| UNKNOWN | Why it remains unknown | Existing proof owner |
|---|---|---|
| Trusted authentication issuer, audience, token/session semantics and principal propagation | No Goal Memory runtime or endpoint exists in this repository. | GM-0012, GM-0015/0016 |
| Initial owner identity and trusted first-tenant bootstrap configuration | No authorized target identity/configuration has been operated. | GM-0012, GM-0015, GM-0202, GM-0514 |
| Tenant/project membership DDL and membership administration API | Complete current-design search found no tenant/project membership relations; GM-0112 has no membership tools. | New GM-0523 and GM-0524 |
| Actual reader/writer/migration PG roles, grants and private socket | No Goal Memory PG instance or grants exist here. | GM-0205/0206, GM-0015/0016 |
| Secret injection and diagnostic redaction in the selected target | No target configuration or live diagnostics have been exercised. | GM-0012, GM-0015/0016, GM-0202, GM-0507 |
| Live denial, owner decision, revoke and restart/reconnect behavior | No executable application or target acceptance exists. | GM-0016, GM-0503, GM-0507, GM-0524, GM-0516 |

The implementation sequence is intentionally narrow: establish the selected authenticated transport/config boundary; implement Goal Memory's own migration and reader/writer roles; add the tenant/principal/membership persistence and typed membership operations; then run the existing local/security contract tests and the small set of explicit target acceptance gates. A Kaggle outage may block only live target proof; it does not justify replacing local work with mocks presented as production evidence.

## 11. Simplicity and task disposition

- **Who notices / how often:** every authenticated MCP caller on every scoped read, search or mutation; a tenant owner on each owner-only decision or membership change.
- **Concrete gap:** the complete current design/register/research search found no tenant/project membership relations or grant/revoke tools. The accepted contracts require tenant/project authorization, but without a canonical membership record there is no enforceable principal-to-project decision. No live security breach is inferred; the application is not yet implemented.
- **Root cause:** the accepted architecture defines the trust boundary and Goal Memory-owned PG, while the initial record/tool mappings omit the membership authority and its administration API. This is a domain-model/API gap, not a missing header, transport retry or need for a second authorization service.
- **Reuse:** the existing Goal Memory PG and `domain_events` provide the single persistence and audit boundary. Existing fixed tool, revision and idempotency envelopes remain authoritative.
- **Net production code lines:** 0. This is one design artifact.
- **Deliberately not added:** external identity provider choice, auth proxy, separate identity/membership database, ACL daemon, local permission cache, new queue, scheduler, lease or recovery controller.
- **Deleted:** none.
- **Task disposition:** existing GM-0015/0205/0206 implement the runtime and DB substrate; GM-0507 owns security tests. Two genuinely missing deliverables are registered as GM-0523 (membership tool contract) and GM-0524 (membership persistence/bootstrap). GM-0524 is OPEN until runtime, migration, grants and tool-contract prerequisites are accepted. No owner decision is needed for routine engineering decomposition.

## 12. Source pins and verification boundary

All cited Goal Memory source files were read from the clean canonical checkpoint `4f23030c69d36ee6e4b6aaa431484687a79e19dc`.

| Source | Revision / digest | Relevant boundary |
|---|---|---|
| `docs/research/security-boundaries.md` | SHA-256 `932f25e229d41fcee45df689c897cabb94af79918ba09331cd7d5c9bf8b3338e` | GM-0011 threat matrix and explicit UNKNOWNs |
| `docs/design/goal-memory-runtime-architecture.md` | SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` | Standalone app, principal enforcement, own PG and reader/writer roles |
| `docs/design/canonical-record-mapping.md` | SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` | Canonical records, immutable revisions and single `domain_events` ledger |
| `docs/design/mcp-bootstrap-contract.md` | SHA-256 `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` | Authenticated scope, evidence classes and non-authoritative role keys |
| `docs/design/memory-tool-contract.md` | SHA-256 `6e9defc73ca669fdc295cf1172b2f5ab8003d1850c29e0df7857357b57f0f240` | Principal-owned global scope, project access and memory-as-context |
| `docs/design/control-tool-contract.md` | SHA-256 `8e088ef86f54f1db7974aa7643eda65542b0e634686d9d93b1477774967152d5` | Fixed typed control tools, owner proposal/decision distinction |
| `docs/design/deployment-and-recovery.md` | SHA-256 `bf9b4231973b7e82a15d23da650ca6a609301102ef622f764f660a143f9a214c` | Target/config/secrets/readiness/restore boundaries |
| `docs/design/task-lifecycle-contract.md` | SHA-256 `d2b8ed9b8dbeb592ceaf319156e104886c131e1f965e88454e3a22b54796aee6` | Attempt/claim/revision and interrupted execution preconditions |
| `AGENTS.md` | SHA-256 `c2330809740c2b56d3d8da3d6d1b540941afca640f763a383d2856504d80cf4b` | Same-window task discovery and canonical backlog policy |

**Verification:** this is a source-grounded design task. The complete artifact must be read back and its SHA-256/size independently checked. No application, MCP connection, live principal, tenant membership, PostgreSQL migration/grant, target deployment, Kaggle operation, security regression suite or owner connection was executed in this task. No unit/security/E2E PASS or production authorization guarantee is claimed.

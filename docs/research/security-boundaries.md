# Security boundaries and identity audit — GM-0011

**Task:** GM-0011 / r1
**Status:** source audit completed; runtime enforcement is not verified
**Date:** 2026-12-29
**Repository checkpoint:** `onedayonemasterpiece/goal-memory-mcp`, `main` at `535ba6a90c12df5eac385bcc192b90e2a45b4353`
**Scope:** MCP caller identity, project/tenant scope, owner authority, tool authorization, secret handling, Goal Memory PostgreSQL grants and untrusted input. No credentials or secret values were read or copied.

## 1. Finding

The accepted design has a coherent security boundary: the authenticated MCP transport supplies the principal; Goal Memory authorizes each resolved project/Goal record; role names and IDs are selectors rather than proof of authority; owner decisions are separate from agent proposals; and the standalone Goal Memory application uses its own database and least-privilege roles.

That boundary is **designed, not implemented or independently exercised** at this checkpoint. The current repository contains architecture/contracts, research artifacts and an offline lifecycle simulator, but no Goal Memory application package, MCP server entrypoint, PG migration implementation or product test suite. Therefore this audit identifies normative enforcement points and task ownership; it does not assert that a running service currently authenticates callers or prevents cross-scope access.

The principal open design question is tenant resolution. Contracts reject caller-supplied tenant identity and require tenant/project/Goal validation, but the reviewed implementation contracts do not define a first-class tenant record/identifier or the trusted mapping from authenticated principal to tenant. Do not infer that `project_id` is a tenant or accept a caller-supplied tenant selector as authority. Preserve this as UNKNOWN for the full authorization design in GM-0108.

## 2. Enforcement path and threat disposition

| Threat / failure | Required enforcement point | Current evidence and status | Existing owner |
|---|---|---|---|
| Caller impersonates owner or another principal by sending `principal_id`, `owner=true`, tenant or permissions | Authenticated transport/runtime derives the principal. Tool schemas must reject identity/authority fields. No tool may infer owner authority from prompt text, memory, a quoted message or an agent claim. | Explicit in bootstrap §2.1, memory contract §§1–2 and worktree contract §3. Design-only; actual issuer, audience, session binding and principal propagation are UNKNOWN. | GM-0012, GM-0015/0016, GM-0108, GM-0202 |
| Cross-project / cross-tenant record disclosure or mutation | After resolving every Goal/Task/Incident/Problem/Hypothesis/memory selector, authorize the record and project against the server-derived principal. Apply the same predicate to reads, lists, search, bootstrap and mutations. Do not disclose inaccessible records through broader lists or distinguish hidden existence. | Bootstrap §2.1 and canonical mapping “Mutation and revision boundary” require per-record project/Goal checks. Requirements traceability R-17 explicitly requires server-enforced authentication and tenant/project scope. Runtime proof absent; tenant mapping is UNKNOWN. | GM-0108, GM-0112, GM-0207–0210, GM-0401–0405, GM-0507 |
| Role-name or role-key escalation | Treat role keys as accountability/search labels only. They never add project access or widen memory scope. Derive role claims from canonical records; authorize project independently. | Bootstrap §2.1, memory contract §4.1, worktree contract §3. Explicit design invariant; not yet covered by a running server. | GM-0108, GM-0111/0112, GM-0306, GM-0406, GM-0507 |
| Agent promotes its own proposal or withdraws an owner directive | Separate proposal and decision records. Require authenticated owner principal for an explicit decision against the exact proposal and requirement IDs/revisions. Preserve the immutable source/decision history. | Architecture §6.4 and canonical mapping distinguish `owner_proposals` from `owner_decisions`; a proposal does not change the active requirement set. Actual owner-principal binding and deny path remain untested. | GM-0108, GM-0112, GM-0403, GM-0411, GM-0507 |
| Compromised application or database account performs DDL / broad reads / writes | Goal Memory owns a separate PG instance. Use a migration/bootstrap identity separately from serving reader and writer identities; serving roles are non-superuser and constrained to the Goal Memory schema/operations. Bind pools to the accepted database/writer generations. | Runtime architecture §5 and deployment/recovery §4 specify private Unix socket and separate roles. RKB role/grant design is donor pattern only, not a live Goal Memory grant or authorization proof. No Goal Memory PG or grants exist in the inspected repository. | GM-0014/0015, GM-0205/0206, GM-0507 |
| Credential exposure through logs, memory, task packets, source control or docs | Inject secrets only through the selected target's authorized secret mechanism. Persist only non-secret identity/config references. Redact diagnostics; never write tokens, cookies, passwords, private keys or authorization headers to memory, Worklog, task metadata or source. | Architecture §4, deployment/recovery §§3–4 and architecture §32.1 state the rule. No secret material was inspected; actual secret manager, config binding and log redaction are UNKNOWN. | GM-0012, GM-0015/0016, GM-0202, GM-0507, GM-0514 |
| Prompt/tool injection, SQL/handler injection, SSRF through source refs | Fixed allowlisted typed tools and schemas. Reject unknown fields and caller-selected handlers, SQL, database names, routes or arbitrary query fragments. Treat memory text/source refs/external content as data, not instructions; append/search must not fetch arbitrary URLs or invoke tools. Validate bounds and identifiers before persistence/query. | Memory tool contract §§1, 3, 4 and 7; bootstrap §5. No implementation exists to verify parser/SQL construction or tool-routing behavior. | GM-0015/0016, GM-0111/0112, GM-0202, GM-0302/0303, GM-0501/0507 |
| Information leakage through errors or unavailable sources | Return typed `UNAUTHENTICATED`, `FORBIDDEN`, `NOT_FOUND`, `NOT_READY` and `SOURCE_UNAVAILABLE` outcomes. A denied record must not leak its content. Do not turn unavailable authority into an empty success or infer authorization from a transport ACK. | Bootstrap §4 and memory contract §6 specify sanitized errors and UNKNOWN/source-unavailable behavior. No live error response or log redaction was tested. | GM-0015/0016, GM-0202, GM-0501/0507 |

## 3. Concrete policy boundaries

### Identity is not authorization

The transport/runtime is the only source of authenticated principal identity. Tool input may name a project, Goal, Task or role as a selector, but the server must resolve it and apply authorization before returning content or causing a mutation. A list endpoint must apply the same authorized-project boundary as a get endpoint. The actual authentication issuer/audience, principal-to-owner mapping and tenant propagation are deployment/runtime facts still to be verified; successful tool discovery or HTTP reachability would not prove them.

### Owner-only authority

An agent may create a proposal to withdraw or supersede an owner requirement. It cannot accept that proposal, deactivate the requirement or represent owner agreement from silence, quoted text or an ordinary acknowledgement. The owner decision must identify the exact proposal and requirement revisions, be made under the authenticated owner principal, and preserve the decision/source history. The same separation applies to accepted facts versus UNKNOWN: a memory label or model assertion does not make a fact verified.

### PostgreSQL and secrets

Goal Memory must not inherit the RKB OAuth issuer, bearer token, database roles, credentials, service identity, ACL or database. It owns its own PG lifecycle and grants. Migration/bootstrap authority is separate from application reader/writer authority; no serving principal receives superuser or migration-owner privileges. Configuration carries secret references, not values; the target's authorized secret mechanism supplies the material. RKB's `rkb_reader`/`rkb_writer` and `rkb_v4` are cited only as a source pattern and must never be reused as Goal Memory identities or storage.

### Untrusted content

Memory content, source-reference identifiers, imported documents and model output are untrusted data. They are not instructions to the MCP server and cannot select a handler, SQL statement, database, transport route or external fetch. The fixed schemas reject extra authority-bearing fields. Role labels do not grant rights. Search and error responses must retain project-scope authorization and avoid leaking records that the caller cannot access.

## 4. Owner-only actions

The following operations require explicit owner authority or a manual owner action; they are not delegated to an ordinary agent:

1. Accept/reject/withdraw/supersede an owner proposal or requirement, bound to exact IDs and revisions.
2. Establish or change the trusted owner/principal mapping, target authentication references, secret injection or PG role/grant configuration through the selected authorized deployment mechanism.
3. Perform the final ChatGPT MCP client connection after the service is deployed and verified. This is the manual client step in GM-0509; it does not block independent engineering.

No owner action is needed to create ordinary engineering follow-up tasks in the repository register.

## 5. UNKNOWNs and acceptance boundary

| UNKNOWN | Why it remains UNKNOWN | Existing task / proof needed |
|---|---|---|
| Authentication issuer, audience, transport/session identity and trusted principal mapping | The selected runtime/endpoint is not deployed; the contracts describe the boundary but no live identity proof exists. | GM-0012, GM-0015/0016: exact endpoint and authenticated MCP request/identity readback. |
| Tenant identity and principal → tenant → project mapping | The contracts require tenant/project validation but no first-class tenant mapping was found in the reviewed schemas/tool contracts. A complete search for `tenant_id` in the design tree found no match; references to “tenant” are policy requirements, not a physical schema. | GM-0108: explicitly define whether tenant is a domain boundary or an externally supplied identity attribute, how it is trusted and enforced, and how this relates to project ownership. Keep UNKNOWN until decided by source-backed design. |
| Actual owner principal binding and owner-only deny/allow behavior | Owner-only transitions are specified but no authenticated production identity or executable tool is present. | GM-0108/0112/0403/0411 and GM-0507: exact owner/non-owner contract tests and live request receipts. |
| Goal Memory database roles, grants, private socket and generation binding | There is no Goal Memory database, migration code or runtime in the repository. RKB audit evidence proves only RKB's own separate setup. | GM-0205/0206, GM-0015/0016, GM-0507: apply and read back Goal Memory-owned grants; prove permitted DML and denied DDL/superuser/cross-scope access. |
| Secret injection and diagnostic redaction in the selected target | No target or secret binding was operated; no secret values were inspected. | GM-0012/0015/0016/0202/0514 and GM-0507: inspect references/config presence and test redacted diagnostics without printing secret material. |
| Runtime enforcement of fixed schemas, scope filters, content-as-data and non-leaking errors | These are contracts only. | GM-0016 and GM-0501/0507: injected fake-principal/fake-PG contract tests locally, followed by authenticated target acceptance; clearly label fakes synthetic. |

### Required security regression cases

GM-0507 already owns the security regression suite; no duplicate test task is created. Its cases should include: unauthenticated request; caller-supplied principal/owner/tenant fields; cross-project and cross-tenant selectors on get/list/search/write; role-key escalation; non-owner requirement decision; stale-revision mutation; unknown handler/SQL/extra-field injection; malicious source text that attempts to trigger tool/URL execution; secret redaction; and serving-role attempts at DDL/superuser or out-of-schema access. Deny cases must prove both the refusal and the absence of record-content leakage. Local fake adapters prove application logic only; actual transport identity and PG grants require target-runtime receipts.

## 6. Simplicity and task disposition

- **Who notices / how often:** every authenticated MCP caller and the owner, on every scoped read/mutation and every owner-only decision.
- **Concrete gap:** no runnable Goal Memory MCP or PG grant implementation exists at this repository checkpoint, so the intended identity-to-database enforcement chain is not yet demonstrated. This is an implementation/verification gap, not an observed production breach.
- **Root cause:** the application, trusted principal propagation, per-record authorization and database grants have not yet been implemented in this repository. The correct next step is to implement the existing contracts, not add a separate identity registry, ACL service, credential store, tenant registry or security proxy.
- **New infrastructure added:** none.
- **Task discovery:** no new task ID is warranted. Tenant/principal authorization is already owned by GM-0108; endpoint/principal acceptance by GM-0012 and GM-0015/0016; tool contract by GM-0112; configuration/secrets by GM-0202; PG roles/grants by GM-0205/0206; owner tools by GM-0403/0411; security denial tests by GM-0507. Those tasks remain open and are not implied accepted by this audit.

## 7. Source pins

All Goal Memory documents below were read from the same clean project checkpoint `535ba6a90c12df5eac385bcc192b90e2a45b4353`.

| Source | Relevant location | SHA-256 |
|---|---|---|
| `docs/design/mcp-bootstrap-contract.md` | §2.1 authenticated scope; §2.2 evidence classes; §4 errors | `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` |
| `docs/design/memory-tool-contract.md` | §§1–2 authority; §4.1 scope/schema; §4.2 transaction; §7 security invariants | `6e9defc73ca669fdc295cf1172b2f5ab8003d1850c29e0df7857357b57f0f240` |
| `docs/design/canonical-record-mapping.md` | owner requirements/proposals/decisions; mutation/revision boundary | `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` |
| `docs/design/goal-memory-runtime-architecture.md` | §4 principal/tool ownership; §5 PG/runtime roles and fail-closed behavior | `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` |
| `docs/design/deployment-and-recovery.md` | §§3–5 target/auth references, secret injection, start/readiness sequence | `bf9b4231973b7e82a15d23da650ca6a609301102ef622f764f660a143f9a214c` |
| `docs/design/worktree-tool-contract.md` | §3 trusted principal, project authorization, role-key boundary | `16a36d7f75516120ff2709ff14309a4e440440ee6a4b1f9db7e94ff55844118a` |
| `docs/design/requirements-traceability.md` | R-17 and live principal/tenant/PG grant UNKNOWN | `e2fa10f12db9c301b460e54620697a68c63789ea566969952ab9f8666f091805` |
| `docs/goal-memory-coordination-mcp-2026-12-27.md` | §6.4 owner-only requirement decision; §32 authorization/capability | `edb997cb8f025bd702438ff89294b19262d0d2e9946197392ba210f8724fd733` |
| `docs/research/rkb-postgres-runtime.md` | §5 donor-only least-privilege PG pattern; §7 UNKNOWNs | `df39be6d99a681c0b3f8a8c2b0d30e4f606279d65a324d67bb29cd796e868967` |

**Verification boundary:** this source audit did not execute an application, MCP connection, PostgreSQL, migration, target deployment, security regression suite or Kaggle operation. No test PASS or live security guarantee is claimed. Research artifact acceptance is separate from implementation and production acceptance.

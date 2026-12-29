# Goal Memory MCP — architecture decision log (GM-0110)

| Field | Value |
|---|---|
| Task | GM-0110 / revision 1 |
| Status | Accepted architecture synthesis; implementation and production acceptance remain open |
| Decision date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, default branch `main` |
| Source checkpoint | `4e80cb7d28f4dc2e11625e979bfb4417bb8902b5` |
| Dependencies | GM-0100–GM-0109 and GM-0111–GM-0113, all ACCEPTED in the current register |
| Replaces | No source contract. This log reconciles them and records precedence. |

## 1. Purpose and decision rule

This is the compact decision index for implementation windows. It consolidates the currently accepted architecture, domain, MCP, security, lifecycle, worktree, memory, scheduling and deployment contracts. It does not replace those contracts, add runtime behavior, or claim that the product exists.

When two descriptions appear inconsistent, apply this order:

1. Current owner requirements and accepted owner decisions are authoritative. A proposal, model-generated statement, historical note or commit is not an owner decision.
2. GM-0014's independent runtime/ownership decision and GM-0102's canonical record mapping govern topology and data authority.
3. Accepted, domain-specific contracts govern their respective tool schemas and state semantics: bootstrap, task/control, memory, membership, worktree and dispatch.
4. GM-0108's security model and GM-0109's deployment/recovery contract govern the cross-cutting trust and operations boundaries.
5. Research reports and older lifecycle scenarios are evidence/history. They do not override a later accepted decision or a fresh authoritative observation.
6. A fact not established by its owner/source remains `UNKNOWN`. Do not resolve uncertainty by inference, by treating an empty result as success, or by relabelling a mock as live evidence.

This document is intentionally a decision synthesis, not a second architecture specification. The referenced contracts remain normative for field-level schemas, transaction detail and acceptance cases.

## 2. Accepted architecture decisions

### D-01 — One standalone Goal Memory runtime and its own PostgreSQL

**Decision.** Deploy one authenticated Goal Memory ASGI application exposing fixed MCP tools over Streamable HTTP, together with one separately Goal Memory-owned PostgreSQL instance in the same isolated target. PostgreSQL, schema, credentials, generations, migrations, grants, backup and restore are owned by Goal Memory.

**Consequences.** Use private database connectivity, explicit database/writer generations, bounded reader and writer pools, least-privilege roles, and fail-closed readiness. Keep application request handling in the ASGI process. Keep indexing in the same target unless measured evidence later proves a separate process is necessary.

**Rejected.** Treating RKB's PostgreSQL, `rkb_v4`, WSS route, BgeQueue, BGE worker, Dataset, ControlSpool or RecoveryJournal as Goal Memory infrastructure; adding a second WSS listener, generic handler registrar, broker, daemon, queue or database; splitting the first topology across services without an observed isolation or capacity failure.

### D-02 — One canonical domain store and one Task Register

**Decision.** Goal Memory's own PostgreSQL schema (logical name `goal_memory`) is authoritative for Goals, WorkItems/Tasks, immutable revisions, dependencies, owner requirements and proposals/decisions, Incidents, Problems, Hypotheses, role claims, worktree bindings, attempts, checkpoints, domain events, memory and retrieval projections.

The append-only `domain_events` ledger is the single domain mutation/idempotency receipt source. Native Launcher/provider ledgers remain authoritative for their own external job/operation states; Goal Memory stores exact references, not a competing copy of their state machine.

**Task Register migration.** `docs/IMPLEMENTATION_TASK_REGISTER.md` is the sole bootstrap implementation backlog until the runtime Task Register is implemented and its stable IDs/provenance are migrated. After that migration, the runtime register alone is active and this file becomes a migration/provenance map. Do not run two active queues. Memory is context, never a Task, Goal, owner requirement or incident store.

### D-03 — Fixed, typed MCP tools; no arbitrary execution surface

**Decision.** Register explicit, versioned tools with bounded strict schemas. The accepted logical surface comprises:

- Read-only bootstrap/review: `goal.bootstrap/get/list/review`, `task.get/list/next/continuation_context`.
- Goal and Task mutations: `goal.create/revise/transition`, `task.create/revise/start/checkpoint/closeout`.
- Owner control: `owner_requirement.add`, `owner_proposal.create`, `owner_decision.record`.
- Problem records: typed Incident, Problem and Hypothesis lifecycle operations.
- Membership: `membership.list/grant/revoke`.
- Memory: `memory.append/search`.
- Worktree continuity: `worktree.inspect/bind/continue/handoff`.

The exact operation schemas and response/error fields remain in their accepted contracts. Do not expose dynamic handler names, arbitrary SQL/Python, database/table selection, arbitrary query fragments, unbounded history or dynamic tool registration. `task.next` is read-only and never claims or starts work.

### D-04 — Authenticate from the trusted transport; authorize each operation

**Decision.** The server derives the principal from verified MCP transport/authentication context, using the trusted issuer/subject identity. Each tool independently resolves and authorizes the target project/tenant and action against current membership in Goal Memory's own database.

**Non-authority.** Caller-supplied principal, issuer, subject, tenant, owner/admin flag, permission, database role, role key, project ID or Goal ID is not proof of authority. Project/Goal IDs select records; they do not grant access. Role keys are accountability and retrieval dimensions, not ACLs. A membership revoke must apply on the next authorization decision; do not rely on an unbounded membership cache.

**Owner decisions.** Agents may create proposals, but only the authenticated owner authority may accept/reject/withdraw/supersede them or alter authoritative owner requirements. Proposals and accepted decisions are distinct records and states.

### D-05 — Preserve epistemic classes and provenance

All relevant responses and records keep these classes distinct:

| Class | Meaning |
|---|---|
| `VERIFIED` | Read from the current authoritative source for the fact being stated. |
| `ACCEPTED_DECISION` | Owner-authenticated decision for the exact proposal/requirement revision. |
| `PROPOSED` | Non-authoritative proposal; it does not change active requirements. |
| `CLAIMED` | Current task/role claim; it does not prove productive work or completion. |
| `OBSERVED` | Timestamped observation or provider receipt from its named source. |
| `UNKNOWN` | The responsible authority could not establish the fact. |

A saved memory entry is context/assertion, not a verified fact or accepted decision. An author-supplied label cannot promote it. Source references identify where to verify a claim; they do not themselves establish that the referenced source is current. Failed reads are not empty results. Historical observations retain their timestamps and are not presented as current.

### D-06 — One transaction per canonical mutation; idempotency is not delivery

**Decision.** Every consequential domain write validates a fixed operation, authenticated scope, expected entity revision and typed provenance before mutation. In one short transaction on the current Goal Memory PostgreSQL generation, it writes the canonical current entity/revision and the matching `domain_events` receipt with actor, operation, scoped idempotency key, semantic request digest and result reference.

- Same key + same semantic digest returns the original committed result.
- Same key + different digest is an idempotency conflict; the original row is unchanged.
- Stale expected revision is a revision conflict, not an overwrite.
- A lost response around commit is reconciled by reading the original receipt/key; do not generate a new identity to hide ambiguity.
- The success response is produced only after commit is known.

Keep these milestones separate: PostgreSQL commit means canonical persistence; MCP response/ACK means response delivery; Launcher/provider receipt means an external operation state; compute-resource release is a separate fact only where a real remote compute claim exists. None substitutes for another.

### D-07 — Long-lived Task, attempt, checkpoint and provider operation are different records

**Decision.** The Task is the durable unit of work. Attempts record bounded execution. Checkpoints record verified completed work units. Native Launcher/provider ledgers own external operation state. Do not collapse them into one status or invent a second retry/operation ledger.

Dependencies are an acyclic all-of graph; every prerequisite must be ACCEPTED before a dependent Task is READY. Start/claim checks the current Task revision, dependency readiness, role claim and applicable workspace/resource preconditions atomically in Goal Memory PG. If this is not implemented and tested, keep the target serial.

A checkpoint requires a durable artifact/result and readback plus exact Task/revision/attempt/claim/unit identity and evidence. A heartbeat, progress paragraph, unverified file write, Launcher delivery or memory append alone is not a checkpoint. Closeout requires all acceptance proofs and exactly one follow-up disposition: resolved in scope, existing task IDs, new child IDs already committed to the sole register, or reasoned no-follow-up.

### D-08 — Logical role/worktree binding belongs to Goal Memory; physical Git belongs to the host

**Decision.** Goal Memory records the logical `project_id + role_key → preferred worktree` binding (primary/secondary) and the exact repository, host/runtime, physical path, branch, HEAD and observation provenance. Existing DevCoveer operations discover and inspect the physical checkout and perform guarded operations.

A path string is not proof of addressability. Re-resolve and freshly inspect the exact checkout on resume. Preserve staged, unstaged and untracked work; never reset, stash, clean, replace or silently select a similarly named checkout. The tracked-workspace digest excludes untracked paths, so report them separately and do not treat that digest as a complete dirty-state fingerprint. A role binding does not authenticate a caller, claim a Task or serialize writes.

No new worktree manager, lease, lock, registry service or cleanup controller is selected.

### D-09 — The recurring Goal lane is the required serial-progress executor

**Decision.** Each successfully started recurring Goal window must bootstrap/reconcile current authoritative state, select the highest-priority eligible READY or resumable Task (or a bounded unblock/decomposition task if no Task is READY), do useful work itself and save a durable checkpoint. It must not wait for a child callback.

Independent child execution via the existing Task Launcher is optional acceleration only. It requires verified Task revision/dependencies, exclusive responsible-role claim, permissions, resource admission and exact approved device. The native `chatgpt_start` route uses a stable request identity derived from `project_id + goal_id + task_id + task_revision + dispatch_attempt`; the same logical attempt reuses the same ID. `chatgpt_continue` continues the same conversation; coordination reminders do not launch children.

Launcher queued/claimed/sent/read/opened/started/needs_review/not-sent, durable checkpoint and Task acceptance are separate milestones. Reconcile ambiguous outcomes by the original job/request identity. The guarantee is at-least-once wake-up/dispatch attempts with idempotent delivery and claim/reconciliation, not exactly-once execution. Until atomic claim/dispatch and duplicate/lost-response tests pass, keep overlapping writers disabled for the target and rely on serial coordinator catch-up.

No second scheduler, timer, broker, event bus, task queue, lease/lock manager, Launcher or fallback device.

### D-10 — Memory is a journal with immediate lexical visibility and asynchronous semantic projection

**Decision.** Memory is stored only in Goal Memory's own PG with typed provenance and exactly three scopes: `global`, `project`, `role`. Global scope is principal-owned. Project and role retrieval still enforce project authorization; role keys are not ACLs.

An entry is **Saved** only after its canonical PG transaction commits with source references and idempotency receipt. Exact-ID/lexical/FTS search is available at that commit boundary. Chunking and BGE vectorization are asynchronous, derived projections; their pending/error state does not invalidate Saved or turn a lexical no-hit into proof that no knowledge exists. Search remains a bounded read and creates no durable command/job.

Do not move task/control facts into memory, or introduce a second memory store, queue or worker. Semantic retrieval quality/evaluation remains separate implementation/evaluation work.

### D-11 — Incidents, Problems and Hypotheses retain distinct lifecycles

**Decision.** An Incident records an operational event/timeline and evidence. A Problem records a causal issue that may outlive the incident. A Hypothesis records a falsifiable explanation with an evidence-backed evaluation. Closing an Incident does not automatically resolve its Problem, accept a Hypothesis, complete a Task or achieve a Goal. These are canonical typed records, not generic memory entries.

### D-12 — Membership is a domain authorization relation, not another identity service

**Decision.** Membership is represented in the same Goal Memory PG boundary as principals, tenants and projects. The accepted fixed tools are `membership.list/grant/revoke`; the actor comes from trusted transport; the server derives tenant from the selected project; tenant-owner authority is limited to that tenant; revisions and events commit atomically.

Two prerequisites remain open: the trusted process that provisions/looks up a target principal reference (GM-0525), and the first-project/context anchor required for project-scoped idempotency before a tenant can administer membership (GM-0526). GM-0524 implements persistence/bootstrap/tools after its stated prerequisites. Do not fabricate identity from caller-supplied issuer/subject, infer the owner from first use, or create a separate identity store.

### D-13 — Readiness, backup and restore are owned and observable

**Decision.** Liveness says the process exists. Readiness says the Goal Memory app can safely serve tools using its own configured/authenticated datastore, accepted database/writer generations, migration/schema frontier and required runtime attachments. Diagnostics are actionable and sanitized; secrets and private payloads are never returned.

The backup/restore boundary includes canonical records and revisions, `domain_events` receipts, Task attempts/checkpoints, memory/source references, lexical/semantic projection state and required WAL. Capture a consistent native backup, retain immutable provider/run/version identity, read back and verify the exact artifact, restore to an isolated candidate, replay the accepted tail, verify records/receipts/readiness, then promote by a controlled writer-generation handover. The exact target/provider/PG/extension/permission/resource values are not assumed here.

### D-14 — Local tests and live target acceptance are different evidence levels

**Decision.** Ordinary local logic must be testable without local PostgreSQL, local BGE, large production database downloads or a Kaggle clone. Inject deterministic in-memory/fake PG adapters at test boundaries and mock target-owned operations to exercise transaction semantics, conflicts, rollback, duplicate delivery, timeouts, lost ACK, reconnect and recovery. Contract tests exercise the same use cases at the adapter interface.

Every fake/fixture result is explicitly synthetic. It proves local application logic only. It does not prove real PG behavior, target permissions/persistence, Kaggle availability, capacity, performance, backup/restore or production readiness. Real acceptance must capture exact Goal Memory target/account/kernel/notebook/source/version/run identity, request/operation IDs, logs, SQL/MCP requests, persisted readback and terminal status. RKB resources are never substituted.

## 3. Apparent contradictions resolved

| Historical or ambiguous statement | Current resolution |
|---|---|
| Earlier lifecycle/RKB notes mention shared RKB PostgreSQL, WSS, BgeQueue, BGE worker or Dataset. | Superseded for this product by GM-0014 and GM-0102: Goal Memory owns a separate app/runtime and PostgreSQL. RKB artifacts are source-pattern research only. |
| Older lifecycle §33.2 says the recurring Goal is not configured. | Historical snapshot only. GM-0008's later live registry readback and GM-0106 record an enabled Goal on the `main` lane at a 20-minute cadence on `desktop`. This point-in-time registry fact does not prove callback deployment, punctual starts, productive throughput or runtime integration. |
| A child callback might be faster than a scheduled coordinator. | GM-0106 selects the recurring lane as required serial executor; child dispatch is optional acceleration. The coordinator must progress even when callback is absent. |
| “Exactly once” is used informally for an idempotent external operation. | Not accepted. Same-key replay is idempotent; competing coordinators may still make distinct decisions. The contract is at-least-once wake-up/dispatch with idempotent delivery and atomic claim/reconciliation, not exactly-once execution. |
| Memory is saved but the BGE vector is not ready. | Not a contradiction. PG commit makes the canonical entry Saved and lexically visible; BGE is an asynchronous projection. |
| A proposal, task claim, Launcher start or saved memory appears in a summary as if it were an accepted fact. | Keep evidence classes and milestones separate. Only the authoritative source or owner-decision record can establish VERIFIED/ACCEPTED_DECISION. |
| Tenant membership operations need a project ID although tenant scope is broader. | The project is a server-resolved context/idempotency anchor, not a tenant claim. First-project and target-principal provisioning remain open under GM-0526/GM-0525. |

## 4. Go-live work that remains open

This log accepts design decisions only. It does not mark implementation tasks complete. The canonical register remains the authority for task state and detailed acceptance.

| Required outcome | Existing task ownership / evidence gate |
|---|---|
| Installable package, configuration, MCP runtime, liveness/readiness and local adapter/fault tests | GM-0201–GM-0204, GM-0015, GM-0016 |
| Own PG migrations, least-privilege roles/grants, Goal/Task/Incident/Problem/Hypothesis/claim/attempt/checkpoint records | GM-0205–GM-0210 |
| Memory schema, durable append, immediate lexical search, semantic projection and retrieval evaluation | GM-0301–GM-0307, GM-0504 |
| Typed tool implementation, role/Task claim, worktree binding, dispatch and interrupted-window continuity | GM-0401–GM-0413, GM-0501–GM-0502, GM-0511 |
| Trusted target-principal and first-project bootstrap; membership implementation and security regression | GM-0524–GM-0526, GM-0507 |
| Exact target feasibility, deployment package, staging/readiness, real backup/restore and production promotion/verification | GM-0012, GM-0109, GM-0503, GM-0514–GM-0516, GM-0520–GM-0522 |
| Owner's manual ChatGPT MCP connection and recurring Goal activation after target acceptance | GM-0509, GM-0513 |

Exact Kaggle account/kernel/notebook, target endpoint/auth issuer, runtime/PG permissions and versions, capacity envelope, BGE fit, immutable backup provider/version, restore permission and live MCP persistence receipts remain **UNKNOWN** until the tasks above capture their source-owned evidence. A local fake or accepted design does not close these gates.

## 5. Source basis

The decisions above reconcile these accepted current-main artifacts. Digests below identify the source artifacts used; this table is provenance, not a claim that the underlying runtime has been executed.

| Accepted source | SHA-256 |
|---|---|
| `docs/design/goal-memory-runtime-architecture.md` (GM-0014) | `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` |
| `docs/design/canonical-record-mapping.md` (GM-0102) | `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` |
| `docs/design/mcp-bootstrap-contract.md` (GM-0103) | `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` |
| `docs/design/goal-execution-mode.md` (GM-0100) | `1c59a4ddc8b17b29a423297fbb6eb3295c2239b7bfd560e0c4bd87f8e86ec239` |
| `docs/design/dispatch-and-schedule-contract.md` (GM-0106) | `ff4b8d5cbc173255f87c075ce4488f206b8814217a9cf94843c43a14b59881a7` |
| `docs/design/task-lifecycle-contract.md` (GM-0105) | `d2b8ed9b8dbeb592ceaf319156e104886c131e1f965e88454e3a22b54796aee6` |
| `docs/design/memory-dataflow.md` (GM-0104) | `45598595d6da93afd61cbb91835f5a2af61b3d429e6fcc4b4b1f912d4bc3e18c` |
| `docs/design/memory-tool-contract.md` (GM-0111) | `6e9defc73ca669fdc295cf1172b2f5ab8003d1850c29e0df7857357b57f0f240` |
| `docs/design/control-tool-contract.md` (GM-0112) | `8e088ef86f54f1db7974aa7643eda65542b0e634686d9d93b1477774967152d5` |
| `docs/design/worktree-contract.md` (GM-0107) | `33d3e555bd12710cb14ca894256d7576bab2a5955626fbabbf7016c0308ad6ea` |
| `docs/design/worktree-tool-contract.md` (GM-0113) | `16a36d7f75516120ff2709ff14309a4e440440ee6a4b1f9db7e94ff55844118a` |
| `docs/design/security-model.md` (GM-0108) | `c5b624a6898be0ff16642da99eded62851774b0bc54b56803d5631220e0c3c08` |
| `docs/design/deployment-and-recovery.md` (GM-0109) | `bf9b4231973b7e82a15d23da650ca6a609301102ef622f764f660a143f9a214c` |
| `docs/design/access-control-tool-contract.md` (GM-0523) | `6b61ad890f7105a94488f8711c736ecc7268757243b58770acdc47d1b0e5490e` |
| `AGENTS.md` (repository task discovery/change-control contract) | `c2330809740c2b56d3d8da3d6d1b540941afca640f763a383d2856504d80cf4b` |

## 6. Simplicity and acceptance review

- **Who notices / how often:** every recurring Goal executor and implementer who must resolve which accepted contract controls an implementation or continuation decision.
- **Concrete gap:** the accepted decisions were distributed across specialized contracts while historical lifecycle passages retained superseded descriptions; the READY task explicitly asks for one compact reconciliation.
- **Root cause:** specialized contracts and timestamped historical observations have different purposes and precedence. Rewriting all source documents would create unnecessary churn and risk erasing history.
- **Smallest resolution:** this one decision log states the authority order, selected decisions, explicit contradictions and existing go-live owners. The underlying accepted contracts remain unchanged.
- **Net production code lines:** 0; documentation only.
- **New runtime state/mechanisms:** none. No flags, gates, retries, queues, scheduler, broker, daemon, registry, database or recovery path were added.
- **Deleted:** none.
- **Distinguishing verification:** compare each decision against the accepted source contracts and verify the artifact/register/worklog readback and digest. No executable source changed, so no product code test applies.

**Task disposition.** GM-0110 is accepted for its architecture-synthesis deliverable. All material implementation and live UNKNOWNs above map to the existing GM tasks; no distinct additional task is required. Next eligible task after this acceptance is GM-0201 (minimal installable package/import smoke), not a runtime deployment claim.

**Boundary.** This log does not prove a running MCP server, PostgreSQL transaction, target permission, Kaggle execution, BGE retrieval, deployment, backup/restore, production readiness or ChatGPT connection. The persistent product Goal remains active until those criteria are independently verified.


## 7. PostgreSQL target and generation attestation

**Decision (GM-0015 continuation):** bind both Goal Memory PG pools to server-observed database identity and to one protected singleton goal_memory.runtime_identity row containing target owner/ID, database_generation and writer_generation. Seed the row only through the trusted provisioning/owner path; ordinary startup verifies it and never overwrites a mismatch. A writer-generation update is permitted only during an explicit, fenced handover. The serving roles are read-only for this metadata; GM-0206 owns the actual grants.

**Reason:** the current adapter selects a configured Unix socket/database but does not yet attest the server's actual data directory or active generations. The accepted GM-0005 audit reports that RKB uses a singleton rkb_v4.recovery_state row to reject stale generations; Goal Memory adopts only that pattern in its own database. PostgreSQL's native current_database(), data_directory and server_version_num add server-observed checks. Session custom GUCs are not accepted as a generation authority because custom options may be placeholders and current_setting returns the current session-effective setting.

**Implementation ownership:** GM-0205 supplies the Goal Memory-owned table/migration; GM-0015 supplies trusted seed/readback and adapter/pool fencing; GM-0206 supplies least-privilege grants; GM-0503 and GM-0514–GM-0516 prove real restore/target/readiness. The detailed source-backed contract and limits are in [Goal Memory PostgreSQL target and generation attestation](../research/goal-memory-pg-generation-attestation.md).

**Rejected:** custom session GUCs as the authoritative generation receipt; matching database name alone; RKB database/schema/roles/runtime; a second identity service or journal. This decision adds no separate infrastructure. It is not live PostgreSQL or Kaggle acceptance.

# Task and owner-control write-tool contract — GM-0112

| Field | Value |
|---|---|
| Task | GM-0112 / revision 1 |
| Status | Accepted design contract; executable tools and runtime behavior are not implied |
| Date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Dependencies | GM-0009 canonical control-store audit; GM-0011 identity/security boundary audit; GM-0102 canonical record mapping; GM-0105 task lifecycle and closeout contract |

## 1. Purpose and boundaries

This contract defines the fixed, typed mutation surface for Goal, Task, owner requirements/proposals/decisions, Incident, Problem and Hypothesis. It complements — and does not change — the accepted read-only inventory in GM-0103 (`goal.bootstrap/get/list/review`, `task.get/list/next/continuation_context`) and the journal-only `memory.append/search` contract in GM-0111.

The only authoritative domain persistence boundary is Goal Memory's separately owned PostgreSQL instance and its `goal_memory` schema. Current entities, immutable revisions, typed evidence relations and the single append-only `domain_events` ledger live there. The static Markdown Task Register remains authoritative until the runtime Task Register is implemented and its stable IDs/provenance are migrated; after that migration, the runtime register alone is active.

This is a tool contract, not a claim that the application, PG schema, migrations, authorization middleware or tools already exist. RKB resources are source-pattern references only. No RKB database/schema, DevCoveer host journal, Task Launcher store, memory row or second queue may become a substitute domain store.

## 2. Fixed tool inventory

The server registers fixed names and JSON schemas at startup. No caller-supplied handler, SQL, route, table, database, dynamic tool name or arbitrary query fragment is accepted.

| Domain | Mutation tools | Purpose |
|---|---|---|
| Goal | `goal.create`, `goal.revise`, `goal.transition` | Create a draft, add an immutable revision, or make an explicit lifecycle transition. |
| Task / WorkItem | `task.create`, `task.revise`, `task.start`, `task.checkpoint`, `task.closeout` | Maintain the canonical Task Register and its attempt/checkpoint history. |
| Owner control | `owner_requirement.add`, `owner_proposal.create`, `owner_decision.record` | Separate authoritative owner-authored directives, non-authoritative proposals and owner-only decisions. |
| Incident | `incident.create`, `incident.update`, `incident.transition`, `incident.close` | Maintain an independent incident timeline and evidence-backed recovery/closure. |
| Problem | `problem.create`, `problem.revise`, `problem.resolve` | Track a causal problem independently from the incident that exposed it. |
| Hypothesis | `hypothesis.create`, `hypothesis.revise`, `hypothesis.evaluate` | Store falsifiable explanations and evidence-backed verdicts. |

These names are the normative logical API, not dynamically derived PostgreSQL table names. The implementation tasks may compose a smaller number of internal functions, but the externally advertised tools remain explicit and typed. The existing read-only `task.next` must not claim or start a Task; `goal.review` must not mutate a Goal or acknowledge a requirement.

## 3. Common mutation envelope and receipt

Every mutation uses the same logical envelope. Fields are validated before any write.

| Field | Required | Semantics |
|---|---|---|
| `project_id` | yes | Scope selector; resolve and authorize it against the authenticated principal. It is not proof of access. |
| `goal_id` | where applicable | Exact Goal selector. Validate relationship and project scope; never infer access from this ID. |
| `entity_id` | required | Stable ID being created or exact existing entity being changed; creates supply the target ID so `expected_revision=0` asserts nonexistence of that exact target. |
| `expected_revision` | yes | `0` asserts that a create target does not exist; a positive integer must match the current revision for every update/transition. |
| `idempotency_key` | yes | Stable caller-generated identity for one logical mutation. Reuse it only for the same intent and payload. |
| `source_refs` / `evidence_refs` | as required by operation | Typed references to provenance/evidence; see §4. Empty is allowed only where the operation does not require provenance. |
| operation-specific fields | yes | Strict operation schema; unknown or authority-bearing extra fields are rejected. |

The authenticated principal is derived from the trusted MCP transport/runtime context. No tool accepts `principal_id`, `owner=true`, permissions, role grant or tenant selector as an authority claim. Role keys are accountability selectors, not access grants. The unresolved trusted principal → tenant → project mapping remains **UNKNOWN** and is owned by GM-0108; this contract does not invent a tenant record or treat `project_id` as a tenant.

For each mutation, the server:
1. validates the fixed schema, bounds, identifiers and typed source/evidence references;
2. derives the principal, resolves the target and authorizes project/Goal scope and the specific action;
3. reads the current entity/revision and checks `expected_revision` (for `0`, checks that the create target is absent);
4. validates lifecycle transition and cross-record invariants against the current canonical records;
5. in one short transaction on the current Goal Memory PG generation, writes the entity/current head, immutable revision where applicable, required evidence/relations and one `domain_events` receipt containing actor, entity/revision, operation, idempotency key, canonical request digest and result reference;
6. commits before returning a successful domain result.

The uniqueness scope for an idempotency key is the project. The request digest covers the operation name, target, expected revision and normalized semantic payload including source/evidence references. Same project + key + same digest returns the original committed result with `replayed=true`; same key + different digest returns `IDEMPOTENCY_CONFLICT` without changing the original record. A stale revision returns `REVISION_CONFLICT` with the current revision, not an overwrite.

A success receipt contains `domain_event_id`, `entity_type`, `entity_id`, `revision`, `idempotency_key`, `request_digest`, `committed_at`, `database_generation`, `writer_generation` and `replayed`. The output is not successful until the PG commit is known. If the connection is lost around commit, resolve using the original key against `domain_events`; do not issue a new key. PG commit, MCP response delivery/ACK and an external provider operation are distinct facts.

No database transaction spans an agent window. Each accepted write commits independently so a successor can read already committed progress after a window disappears. Use PostgreSQL transactions and unique constraints rather than a second receipt store, local mirror, retry controller, queue, role lease or recovery service.

## 4. Provenance and evidence references

A source/evidence reference is a typed pointer, not permission to fetch arbitrary URLs or execute embedded instructions. Supported logical forms are:

- `repository_artifact`: repository identity, immutable commit SHA, repository-relative path, artifact SHA-256 and optional line/range locator;
- `provider_receipt`: provider, exact operation/request/run identity, receipt reference and observation time;
- `domain_record`: entity type, ID and exact revision in Goal Memory;
- `conversation_source`: supported conversation/thread and message reference, when the source is available to the authenticated integration;
- `external_evidence`: source system, stable source ID and observed time, with a bounded non-secret description.

References carry provenance and observation time where relevant. Evidence classes remain distinct: `VERIFIED` (read from its authoritative source), `ACCEPTED_DECISION` (owner-authenticated decision for exact revisions), `PROPOSED` (not authoritative), `OBSERVED` (time-stamped observation), and `UNKNOWN` (the authority cannot establish the fact). An executor's assertion, a proposal, a commit, a Launcher delivery or a transport ACK does not upgrade evidence to `VERIFIED`.

Secrets, access tokens, private keys, cookies, authorization headers and unnecessary personal data must not be copied into source refs, memory, task metadata or receipts. Content from memory, external sources and model output is untrusted data.

## 5. Goal mutations

### `goal.create`

Creates a new Goal in `draft` state with owner/project scope, an outcome statement, initial revision and provenance. It does not activate or schedule work. A create uses `expected_revision=0`; duplicate identity/intent is resolved through the idempotency receipt.

### `goal.revise`

Adds a new immutable Goal revision with the exact current `expected_revision`, reason/source and changed fields. Historical revisions and prior metric observations remain intact. Requirements and accepted decisions are not rewritten as Goal prose.

### `goal.transition`

Accepts an explicit target state and transition evidence. The allowed lifecycle is `draft`, `active`, `paused`, `achieved` and `abandoned`; every transition is revisioned.

- Activation requires the outcome, scope/non-goals and observable acceptance. A quantitative Goal identifies metric definition, unit/population, target/direction, aggregation window and authoritative source. Baseline may remain explicitly `UNKNOWN` if a registered task measures it. A qualitative Goal uses observable criteria/rubric and source instead of an invented number.
- Pause stops new work but does not silently cancel already running external operations; reconcile their native receipts.
- Abandonment records an explicit authorized decision and rationale; history is retained.
- Achievement requires a fresh authoritative outcome readback, all mandatory acceptance criteria and guardrails. Task counts, stale readings, successful deployment or an Incident closure are not substitutes.
- Owner authority is required for activation, pause, abandon and achieved transitions. The concrete owner-principal binding remains subject to GM-0108 and target-runtime proof.

## 6. Task / WorkItem mutations

### `task.create`

Creates a revisioned WorkItem in the single canonical Task Register. Inputs include title/description, project and optional owning Goal, priority, acceptance criteria, bounded scope/non-goals, dependencies and responsible role/capability. A Task has at most one owning Goal (`goal_id`); it may contribute to other Goals through explicit supporting-Goal references attached to the immutable Task revision (`work_item_revision_goal_links`). Each supporting reference carries its exact Goal criterion refs, contribution kind/rationale and observable success signal. All linked Goals must belong to the same project. A project-scoped Task has no supporting-Goal links. See GM-0527. For an active Goal it also records exact `criterion_refs`, `contribution_kind`, a substantive `contribution_rationale` and an observable success signal. The API rejects missing/invalid Goal alignment where that Goal is required; it does not claim semantic value merely because the fields are populated.

Dependencies form one project-wide acyclic all-of graph over the canonical Task IDs. Edges may cross Goal associations but must remain inside one project. `task.create` validates the proposed edges against the complete project graph; a cycle is rejected before commit. A `task.create/revise` mutation that changes dependency edges runs at PostgreSQL `SERIALIZABLE` isolation so concurrent writes cannot jointly commit a cycle after validating separate snapshots; a serialization failure rolls back and returns a safe conflict for reconciliation, without hidden retry. This uses native transaction isolation, not a new queue, lock table or graph service; the Task Register and `work_item_dependencies` remain the sole authorities.

### `task.revise`

Adds a new immutable revision, using the exact current `expected_revision`, rationale/source refs and changed fields. Changes to scope, acceptance, owning Goal, supporting-Goal references or dependencies preserve prior revisions and trigger readiness re-evaluation. An ownership transfer is explicit: the new revision changes the owning Goal and states whether the former owning Goal remains as a supporting reference or is removed. Revalidate the complete project-wide dependency graph before commit. A new owner MUST is applied to future side effects; an already sent external operation is reconciled by its original receipt.

### `task.start`

Starts one bounded attempt for an exact Task revision. The input identifies Task, role/capability, current claim revision where applicable, preferred-worktree identity and stable idempotency key. In one PG transaction, the server re-reads current Task/dependencies/requirements, authorizes the principal, validates current role/worktree revision, conditionally wins the Task/write-target CAS, and appends the attempt plus `domain_events` receipt. The same request replays the same attempt; one conflicting writer wins. A competing/stale request receives a revision conflict or safe alternative.

`task.next` remains read-only. There is no separate role lease, lock table, timer, TTL, generation service or hidden claim in task selection. If atomicity/stale-writer rejection is not proven in runtime, do not dispatch overlapping writes to that target; independent work and read-only preparation may continue.

### `task.checkpoint`

Records one meaningful completed work unit against exact Task revision, attempt, claim revision and stable unit identity. It requires the durable artifact/source reference, artifact readback, completed acceptance/proof items and any related native operation IDs. A progress paragraph, heartbeat, unverified file write or memory append alone is not a checkpoint. Same unit identity + same digest replays the checkpoint; changed content conflicts.

### `task.closeout`

Closes only the exact current Task revision after every required acceptance criterion has addressable proof, every artifact has been read back, and no conflicting operation remains unresolved. It appends the terminal event atomically and must include exactly one `follow_up_disposition`:

| Disposition | Required fields / meaning |
|---|---|
| `resolved_in_scope` | Material findings are fully resolved inside the accepted Task scope. |
| `existing_task_ids` | One or more existing stable IDs in the one active canonical Task Register. |
| `new_child_task_ids` | One or more new stable IDs already committed to that canonical Task Register before the parent closeout. |
| `no_follow_up` | A concrete evidence-backed reason explains why no further work is required. |

The server rejects a missing/unknown disposition, malformed references, IDs that do not resolve in the authoritative register, child IDs not already committed there, and an empty/missing `no_follow_up` reason. Closeout does not create child tasks or write to a second queue. Until runtime Task Register migration is accepted, validation uses the bootstrap Markdown register; afterwards it uses only the runtime register. A Goal is not achieved merely because a Task was accepted.

## 7. Owner requirements, proposals and decisions

### `owner_requirement.add`

Owner-authenticated creation of an authoritative directive with exact source, project/Goal scope, force (`MUST`, `SHOULD`, `MAY`), text, applicability and initial revision. It never mutates an earlier revision in place. Only accepted owner-authored requirement revisions affect the applicable directive set. A `SHOULD` is not a hard validation gate; a `MUST` cannot be weakened by an agent or proposal.

### `owner_proposal.create`

Allows an authorized requester to propose a new requirement or a change/withdrawal/supersession of an exact existing requirement revision. It records proposer, rationale, source/evidence and target revision. The result is explicitly `PROPOSED`; creating or revising a proposal has no effect on active requirements and cannot execute the proposed decision.

### `owner_decision.record`

Owner-only, immutable decision bound to the exact proposal ID/revision and exact target requirement ID/revision. Verdict is one of `accept`, `reject`, `withdraw` or `supersede`; it includes decision rationale and source/evidence. Acceptance creates the new authoritative requirement revision in the same PG transaction as the decision. Rejection/withdrawal/supersession is also an immutable decision event. A model cannot self-accept, silence is not consent, and ordinary agent acknowledgement is not an owner decision.

The actual trusted owner principal and principal-to-tenant/project mapping remain a security/target UNKNOWN owned by GM-0108, GM-0012 and GM-0015/0016; a caller-supplied owner flag is never a workaround.

## 8. Incident mutations

`incident.create` creates a domain Incident with an initial status, severity, observed impact, affected project/Goal/component links, timeline/source evidence and an explicit confidence boundary. A suspected Incident is allowed when a real production/live failure signal exists but blast radius or root cause is not yet known. An ordinary local development defect without product/data impact remains a Problem/Task, not automatically an Incident.

`incident.update` appends observations, mitigation, provider receipts, impact, linked records and review notes as immutable timeline evidence. Root cause and blast radius can remain `UNKNOWN`; an update cannot silently promote a hypothesis into a verified fact.

`incident.transition` enforces the lifecycle sequence appropriate to the evidence: `suspected/open` → `mitigating` → `recovering` → `monitoring` → `resolved` → `closed`. Not every Incident needs every intermediate stage, but a transition cannot skip a required proof:
- containment and safe mitigation may precede root-cause analysis;
- `recovering` → `monitoring` requires fresh production/domain readback of restored behavior;
- `monitoring` → `resolved` requires a passed, declared verification window with fresh evidence;
- `incident.close` requires the appropriate post-incident review, factual timeline/impact and explicit follow-up task IDs or reasoned no-action disposition. Critical/severe incidents retain the stronger review requirement defined by policy.

An Incident may be closed while its linked Problem remains open. Conversely, a fix commit, push, unit-test PASS or one successful user action is not proof of restoration, monitoring or closure. A Problem's lifecycle is never mutated implicitly by an Incident transition.

## 9. Problem and Hypothesis mutations

### `problem.create` / `problem.revise`

A Problem captures a causal defect or unresolved condition, exact symptoms/impact, affected domain/Incident links, source evidence and the current root-cause confidence. Revision preserves competing explanations and prior evidence. A local development problem may exist without a production Incident.

### `problem.resolve`

Requires an exact current revision, the identified root cause, the corrective artifact/change, and authoritative domain or production evidence that the defect is no longer reproduced under the relevant conditions. A commit or a closed Incident alone is insufficient. If root cause or non-reproduction remains UNKNOWN, keep the Problem open and link the bounded investigation/correction Task. A recurrence creates new evidence/revision; it does not erase the earlier history.

### `hypothesis.create` / `hypothesis.revise`

Records one falsifiable claim, affected Problem/Incident/Goal, rationale, predicted observations, assumptions and the experiment or evidence that could distinguish it from alternatives. Multiple competing hypotheses may coexist; they are not facts or owner decisions.

### `hypothesis.evaluate`

Records a verdict of `supported`, `rejected` or `inconclusive` against the exact hypothesis revision, with the executed experiment identity and supporting/contradicting evidence refs. A verdict cannot be based only on model confidence or an unverified summary. `inconclusive` chooses the next distinguishing experiment or leaves an explicit evidence gap; it does not convert an UNKNOWN into failure or block unrelated work. A hypothesis verdict does not auto-close a Problem or Incident.

## 10. Common errors and outcome semantics

| Error | Meaning |
|---|---|
| `INVALID_ARGUMENT` | Schema, identifier, bound or invariant validation failed before mutation. |
| `UNAUTHENTICATED` | No trusted principal is present. Caller-supplied identity is not accepted. |
| `FORBIDDEN` | Principal lacks the requested project/Goal/action authority; hidden record content is not disclosed. |
| `NOT_FOUND` | Exact target does not exist within the caller's authorized scope. |
| `REVISION_CONFLICT` | Current entity revision differs from `expected_revision`; return safe current-revision metadata. |
| `INVALID_TRANSITION` | Requested lifecycle transition or evidence gate is not satisfied. |
| `DEPENDENCY_CYCLE` | Task dependency update would create a cycle. |
| `IDEMPOTENCY_CONFLICT` | Same project/key was used for a different request digest. |
| `SOURCE_UNAVAILABLE` / `NOT_READY` | Goal Memory's authoritative PG/runtime cannot serve the requested operation; never return a false empty success. |
| `WRITE_FAILED` | Transaction failed before commit and rolled back; the same logical request may be retried with the same key. |
| `WRITE_OUTCOME_UNKNOWN` | Connection loss prevented the outcome from being read; reconcile only by the original idempotency key. |

An UNKNOWN is an evidence condition, not an invented task state. Its reason/source/time must distinguish at least not checked, unavailable source, stale evidence, ambiguous result, conflicting evidence and not configured. Do not claim a mutation succeeded before commit, and do not infer a provider failure from an unavailable status lookup.

## 11. Authorization and scope invariants

- Runtime-authenticated principal is the only identity source. The tool payload cannot supply principal, owner status, permissions or tenant.
- Resolve and authorize each selected Project, Goal, Task, Incident, Problem, Hypothesis and source-linked domain record before returning or mutating it. Lists/searches must apply the same scope as exact reads; denied records must not leak via counts or neighboring results.
- Project/Goal selectors and role keys narrow the operation; they do not grant rights. Role membership/claim is read from canonical records.
- Owner-only changes require an authenticated owner principal and exact revision binding. Ordinary agents may propose, not decide.
- SQL parameters, table choice, handler names, fetch URL, transport route and database identity are never caller-controlled.
- Goal Memory uses its own database owner/generation and least-privilege serving roles. No RKB role, token, schema, PG instance or secret is reused.

The precise principal/tenant binding, authentication issuer/audience, target secrets and actual PG role grants are not resolved by this contract. GM-0108 defines the authorization model; GM-0012/0015/0016 and GM-0202/0205/0206 own endpoint, runtime, configuration and grant proof; GM-0507 owns security regression tests.

## 12. Implementation and verification crosswalk

| Contract area | Implementation / test owner | Acceptance boundary |
|---|---|---|
| Goal persistence and tools | GM-0207, GM-0401 | Exact create/readback, immutable revision and lifecycle transitions. |
| Task persistence, writes and closeout | GM-0208, GM-0402 | CAS, dependency validation, receipt replay and mandatory follow-up validation. |
| Role/attempt/checkpoint mapping and atomic start | GM-0210, GM-0404–0405, GM-0413 | One-winner claim, stale-write refusal, durable checkpoint and successor resume. |
| Owner requirements and decision persistence/tools | GM-0207/0209 as applicable, GM-0403, GM-0411 | Owner-only exact-revision decision, proposal non-authority and immutable history. |
| Incident/Problem/Hypothesis persistence/tools | GM-0209, GM-0410, GM-0412 | Independent lifecycles and evidence-gated transitions. |
| Authenticated runtime composition and fault behavior | GM-0015/0016, GM-0202, GM-0108 | Real runtime identity/scope and failure semantics; fakes remain synthetic. |
| Local contract/security coverage | GM-0501, GM-0507, GM-0502 | Same use cases against deterministic fakes; no live provider claim. |
| PG grants, generation, deployment/restore and live acceptance | GM-0205/0206, GM-0109, GM-0503, GM-0514–0516 | Separate Goal Memory PG proof and real target read/write/readback/recovery. |

### Required local contract cases

The implementation/test owners must cover: valid and stale revision; duplicate same-key/same-payload replay; same-key/different-payload conflict; rollback before commit; lost response reconciled by original key; unauthorized/cross-project access; non-owner proposal versus owner decision; unknown extra authority fields; dependency cycle; Task closeout missing disposition, unresolved existing ID, uncommitted child ID and reasonless `no_follow_up`; Incident resolved without fresh readback/verification window; Incident close without required review; Problem resolution on commit alone; Hypothesis verdict without experiment evidence; and independent Incident/Problem/Goal transitions. Injected fake PG adapters are synthetic local tests only; actual transaction, identity, persistence, deployment and restore require separate Goal Memory target receipts.

## 13. Simplicity review, task disposition and acceptance boundary

- **Who notices / how often:** every authenticated MCP caller and Goal/role window that creates or changes a Goal, Task, owner directive, Incident, Problem or Hypothesis.
- **Concrete need:** the accepted architecture has a canonical domain store and Task lifecycle but needs one precise typed write boundary so distinct authority/lifecycle facts cannot collapse into generic text or read-only tools.
- **Root rule:** canonical mapping, immutable revision/CAS, `domain_events` and native provider receipts already provide the persistence and replay primitives. The missing work is a clear typed contract and subsequent implementation, not a new store or orchestration service.
- **Added production code:** 0 lines; this is one contract artifact.
- **Deliberately not added:** second task/memory/receipt registry, new database, queue, scheduler, broker, daemon, role lease/lock, timer, generation service, retry controller, dynamic handler/SQL API, work-window transaction or mandatory window-close protocol.
- **Reused:** Goal Memory-owned PG + one `domain_events` ledger; accepted bootstrap, memory and task-lifecycle contracts; PostgreSQL transactions/unique constraints; native Task Launcher/provider operation IDs.
- **Task discovery:** no new child ID is warranted. The actionable implementation/runtime/test boundaries are already assigned to GM-0108, GM-0012/0015/0016, GM-0202/0205–0210, GM-0401–0405, GM-0410–0413 and GM-0501/0502/0507. Those tasks remain open/ready as recorded in the canonical register; this contract does not imply they are accepted. Tenant/principal mapping remains an UNKNOWN specifically owned by GM-0108.
- **Verification boundary:** documentation readback, digest and structure checks apply. No Goal Memory application, MCP tool registration, PG transaction, grant, Kaggle operation, deployment, runtime identity test, security denial test or production recovery was run here. Synthetic lifecycle simulations and source contracts are not live acceptance evidence.

## 14. Source basis and precedence

| Source | Accepted source revision / artifact | Use |
|---|---|---|
| GM-0102 canonical record mapping | `docs/design/canonical-record-mapping.md`, blob `fd80321f7c9314d9ac57b52a2193ddbd98724c6e` | Sole domain tables, one `domain_events` receipt ledger, scope and transaction contract. |
| GM-0105 task lifecycle | `docs/design/task-lifecycle-contract.md`, blob `9744a32221f6c7515fce9293db6b2428b0fc4256` | Task/attempt/checkpoint separation, CAS start, continuation and mandatory closeout disposition. |
| GM-0103 bootstrap | `docs/design/mcp-bootstrap-contract.md`, blob `c868d94da7c98ce1e0a4a07410bd4492d9f854f6` | Existing read-only names, trusted principal, evidence classes and UNKNOWN behavior. |
| GM-0111 memory tool contract | `docs/design/memory-tool-contract.md`, SHA-256 `6e9defc73ca669fdc295cf1172b2f5ab8003d1850c29e0df7857357b57f0f240` | Memory remains its own journal/tool surface, not Goal/Task/owner control storage. |
| GM-0011 security audit | `docs/research/security-boundaries.md`, SHA-256 `932f25e229d41fcee45df689c897cabb94af79918ba09331cd7d5c9bf8b3338e` | Principal, tenant, owner, untrusted-content and PG-grant UNKNOWN boundaries. |
| Goal lifecycle model | `docs/goal-lifecycle-modeling-2026-12-27.md`, blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261` | Incident recovery/review, Problem independent resolution and falsifiable Hypothesis evidence scenarios. |
| Runtime architecture | `docs/design/goal-memory-runtime-architecture.md`, SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` | Standalone authenticated ASGI app and separately owned PG boundary. |
| Simplicity policy | `codex-devcoveer-mcp` main, skill blob `dbc6271eecf2ba12a261bdcf6f009424cc432412` | Minimal change; no uncovered failure justifies extra infrastructure. |

**Precedence:** GM-0014's separate Goal Memory runtime/PG ownership and GM-0102's canonical record mapping govern this tool contract. GM-0103 read tools remain read-only; GM-0105 governs Task state and closeout; GM-0111 governs the memory journal. This artifact accepts the write-contract design only, not the application, PG schema, target runtime or product outcome.

# Task lifecycle and resumability contract — GM-0105

| Field | Value |
|---|---|
| Task | GM-0105 / revision 1 |
| Status | Accepted design contract; implementation and live execution are not implied |
| Date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Dependencies | GM-0009 canonical control-store audit; GM-0010 worktree-continuity audit |
| Normative inputs | GM-0102 canonical record mapping; GM-0014 standalone runtime architecture; GM-0100 serial execution mode; GM-0103 bootstrap/continuation read contract; lifecycle model v20 §§6, 19, 28–33 |

## 1. Purpose and boundaries

A Task is a long-lived, revisioned unit of work. An execution attempt is one bounded window or native run. A checkpoint is durable proof of a completed work unit. A provider operation is an independently running external action. A final window message is only a summary.

These objects must not be collapsed into one status or one transcript. A window may disappear before or after an external side effect, a commit, a checkpoint, or a final report. The next executor continues from canonical records and exact native receipts; it does not depend on the previous model context.

This contract uses the Goal Memory-owned PostgreSQL record mapping in `docs/design/canonical-record-mapping.md`. It does not create another Task database, Markdown queue, scheduler, broker, daemon, worker, lease manager, recovery controller or worktree manager. Until the runtime Task Register is implemented and migrated, the Markdown register is the bootstrap backlog; after migration, the runtime register is the single active backlog and this file remains design/provenance.

**Evidence boundary:** this is a source-grounded contract. No Goal Memory application, PostgreSQL schema, Task tool, live provider operation or deployment is claimed to exist because this document describes it.

## 2. Simplicity and failure model

- **Who notices:** every independent Goal/role window that resumes or changes a Task, and every user who expects accepted work not to be repeated.
- **Concrete failure:** lifecycle scenarios G148–G190 model window death before/after checkpoints, lost provider responses, ambiguous liveness, repeated takeover, stale writers, duplicate checkpoint delivery and incomplete closeout. G159, G164, G171–G173 explicitly remain runtime WATCH items in the model.
- **Root rule:** a window report is not durable state. The authoritative Task revision/checkpoint and the existing Launcher/provider operation receipts are the recovery boundary. Existing task/role revision guards and native idempotency are preferred over another generation, lock or retry mechanism.

No independent heartbeat, timeout, retry counter, task generation, role lease, stale-write gateway or “repair” path is introduced here. Missing heartbeat alone does not prove death. If the existing claim/revision guard cannot prove exclusivity for one write target, that target stays read-only while reconciliation and independent work continue.

## 3. Canonical records and identity

| Concern | Canonical record / reference | Required meaning |
|---|---|---|
| Logical Task | `work_items` | Stable task ID, owning project/Goal, current status and current revision reference. |
| Task history | `work_item_revisions` | Immutable scope, outcome contribution, inputs, non-goals, dependencies, acceptance criteria, role/capability and provenance for each revision. |
| Supporting Goal contributions | `work_item_revision_goal_links` | Immutable supporting-Goal/criterion/contribution references attached to an exact `work_item_revisions` revision; the Task keeps one owning Goal and one stable identity. See GM-0527. |
| Dependencies | `work_item_dependencies` | One project-wide, acyclic, all-of DAG. Edges may cross Goal associations but must stay within the same project. Every prerequisite must be accepted before a dependent Task is READY. See GM-0527. |
| Execution attempt | `work_item_attempts` | Append-only attempt identity, exact task revision, responsible role/claim reference, native Launcher job or execution receipt, start/terminal evidence and result classification. |
| Durable progress | `work_item_checkpoints` | Append-only completed work-unit proof with task/revision, attempt and claim-revision provenance, stable unit identity, artifact/source references and any exact provider-operation references. |
| Role ownership | `role_claims` | Current holder and claim revision for the relevant Task/write target. It is domain state, not a TTL lease or process lock. |
| Preferred checkout | `role_worktree_bindings` | Reference to the existing addressable DevCoveer checkout: repository, physical path, branch, HEAD and observed dirty/workspace identity. Goal Memory does not manage Git worktrees. |
| Mutation evidence | `domain_events` | The same transaction records the domain mutation, actor, entity/revision, request identity, digest and result reference. This is the idempotency/reconciliation ledger; do not add another receipt store. |
| External operation | Native Launcher/provider ledger | Exact native job/operation/request identity and terminal receipt. Goal Memory references it; a Task attempt is not a copy of the provider's state machine. |

All reads and writes retain authenticated project and applicable Goal scope. Caller-supplied actor or role labels do not establish identity or permission. Principal derivation and authorization are governed by GM-0011/GM-0108; the owner-control tool surface is governed by GM-0112.

## 4. Task status and transitions

The Task status vocabulary follows the current canonical register. Attempt and provider-operation states are separately read from their authoritative native receipts; they must not be promoted into Task statuses.

| Task status | Meaning | Entry condition |
|---|---|---|
| `OPEN` | Defined but not currently eligible to start. | Dependency, required input, role/capability or other explicit precondition is not yet satisfied. |
| `READY` | Eligible for a new bounded attempt or safe continuation. | All required dependencies are ACCEPTED; the current revision, inputs and execution prerequisites are available. |
| `IN_PROGRESS` | A current attempt owns the relevant write target. | `task.start` has committed the attempt and claim under the current task/claim revision guards. |
| `CHECKPOINTED` | Useful durable work exists, but Task acceptance is incomplete. | At least one checkpoint has been committed and read back; more work or verification remains. |
| `WAITING_EVIDENCE` | Local work is complete for the current slice, but a named external/provider receipt or readback is outstanding. | The exact evidence source and operation identity are recorded; no blind retry is implied. |
| `BLOCKED_OWNER` | Only an actual owner-only decision, authority, permission or manual action prevents this Task's next step. | The exact decision/action and affected scope are recorded. Unrelated Tasks continue. |
| `ACCEPTED` | All Task acceptance criteria have proof and closeout disposition. | The terminal closeout conditions in §8 have passed. |
| `SUPERSEDED` | The Task has been replaced or withdrawn through an authorized, revisioned decision. | The replacing Task/decision and reason are linked; history is retained. |

Allowed normal progress is `OPEN → READY → IN_PROGRESS → CHECKPOINTED → IN_PROGRESS`, with `WAITING_EVIDENCE` where a named native receipt is outstanding. A Task may return to `OPEN` when a dependency or required input becomes invalid; it may return to `READY` after the reason is resolved and readiness is re-evaluated. A genuine owner-only boundary may put the affected Task in `BLOCKED_OWNER`. `ACCEPTED` and `SUPERSEDED` are terminal historical outcomes; a proven regression is recorded as a new revision/linked corrective Task, not by erasing the accepted history.

There is no `task.failed` state. A terminal failed/interrupted attempt does not fail the logical Task. Depending on durable progress it remains `CHECKPOINTED` or returns to `READY` after the existing attempt/operation receipts establish that another attempt is safe. Window disappearance, missing final text, missed heartbeat or a Launcher job creation alone never changes a Task to `ACCEPTED`.

## 5. Dependency readiness and selection

1. `task.next` is read-only. It reports eligible Tasks, current blockers and the exact revision/evidence used; it does not claim, reserve, start or dispatch.
2. Readiness is evaluated from current canonical Task and prerequisite revisions, not free-text notes, an old attempt, memory entries or a previous window's summary.
3. The dependency graph is all-of and acyclic. Every prerequisite must be `ACCEPTED`. A cancelled, superseded or invalid prerequisite does not silently count as accepted; revise the dependent Task to an explicit replacement dependency.
4. A dead executor is not a dependency. A stale role-holder note cannot keep otherwise eligible work blocked forever; reconcile the native attempt/claim and current role state.
5. Selection also checks the responsible capability, authenticated scope, current owner requirements, worktree availability and actual resource/role permits. A displayed candidate is not authority to write.
6. If no Task is READY, return the precise blockers and choose a bounded unblock/research Task only when it has a concrete causal path to the Goal.

Dependency-edge mutations use a PostgreSQL `SERIALIZABLE` transaction for the project-wide graph check and write. A concurrent serialization failure aborts the whole change and is reconciled as a safe conflict; do not hide it with an automatic retry. GM-0501 covers deterministic local race/contract cases, and GM-0016 owns the target PostgreSQL concurrency proof.

The recurring Goal window remains the primary serial-progress path. Child dispatch is optional acceleration and cannot be required for Task liveness (GM-0100/GM-0106/GM-0407/GM-0408).

## 6. Start and claim semantics

A start request identifies the stable Task ID, expected Task revision, responsible role/capability, current claim revision (where present), preferred-worktree identity and stable request/idempotency key.

Within one short transaction in the Goal Memory-owned PostgreSQL generation, the server:

1. derives the authenticated principal and authorizes project/Goal/Task/role scope;
2. re-reads the current Task revision, dependencies, owner requirements and readiness;
3. verifies the existing role claim and target's current revision/ownership guard;
4. conditionally claims the relevant Task/write target and appends the new attempt identity, with the domain event/idempotency receipt in the same commit;
5. returns the committed attempt identity and current continuation packet.

The conditional write/CAS and uniqueness constraints must permit only one winner for the same conflicting Task/write target. Replaying the same start request returns its recorded attempt/result; the same idempotency key with a different payload is rejected. A competing start receives the current owner/claim revision or a safe alternative; it does not launch a second writer.

Do not make `task.next` perform a hidden claim. Do not create a separate role lease, lock table, timer or generation service. Use the existing `role_claims` revision and task/workspace guards. If the current implementation cannot prove atomic claim/start or stale-write rejection, overlapping writes to that target are not dispatched; read-only preparation, exact reconciliation and independent Tasks remain allowed. Atomicity is a required runtime test (lifecycle G42/G164/G435), not something this document claims has passed.

## 7. Checkpoint, artifact and provider-operation semantics

A checkpoint represents one meaningful, completed work unit—not a heartbeat, progress paragraph, memory append alone, unverified file write or final report.

Before recording it, the executor must:
- make the result durable in the appropriate canonical/shared artifact location (for code: commit/shared patch/artifact reference; for research: source references and a saved artifact);
- read back the artifact/result from that canonical location;
- list the Task revision, attempt, current claim revision, stable unit key, completed acceptance/proof items, artifact/source references and related native operation IDs;
- append the checkpoint and its domain event/idempotency receipt atomically in Goal Memory PG.

The checkpoint request is idempotent by its stable task/attempt/claim-revision/unit identity and payload digest. A replay with the same identity and digest returns the same checkpoint; reuse of the key with a different digest is a conflict. Before starting a later attempt, the successor reads existing accepted checkpoints and skips completed units. A unit without durable readback is not a checkpoint and may be repeated from the last verified boundary.

External effects are governed by the native provider/Launcher operation identity:
- a proven `NOT_SENT` result may be retried only with the same logical operation identity and unchanged payload;
- `QUEUED`, `SENT`, `RUNNING`, ambiguous or lost-response outcomes are reconciled by the original job/operation/request ID before any new effect;
- a completed operation whose Task checkpoint was lost is recovered by domain readback and a checkpoint reference to the existing result, not by repeating the operation;
- an operation result, transport ACK, database commit and actual compute-resource release are distinct facts.

A Goal Memory PG commit and its `domain_events` receipt are the authority for Goal Memory mutations. Use PostgreSQL transaction/unique constraints and native provider receipts; do not introduce a second operation ledger or a generic retry controller.

## 8. Interrupted-window resume and Task closeout

### Resume procedure

The successor does the following in order:

1. Read the current Task and Goal revisions, applicable owner requirements, dependencies, role claim and preferred-worktree binding.
2. Read all relevant attempts/checkpoints and exact native Launcher/provider receipts for the current Task revision. A prior window's final report is optional context, never the source of truth.
3. Reconcile every ambiguous or still-running external operation using its original identity. Do not issue a replacement side effect while the previous outcome is unknown.
4. Select the last verified checkpoint and first unverified work unit. Do not repeat accepted units; repeat only the unfinished current unit whose result was not made durable.
5. Continue in the same registered, addressable worktree when the role binding remains valid. Check branch/HEAD/dirty workspace identity; never reset, stash, clean or silently replace it. A changed or unavailable checkout requires safe handoff/reconciliation, not implicit cleanup.
6. Start a new attempt only after the prior attempt is authoritatively terminal, or the existing claim/revision/provider guards prove the specific target safe. Otherwise keep that target read-only and continue independent work.

Repeated window death does not erase checkpoints or impose an attempt-count ceiling. Repeated no-progress on the same oversized unit triggers a changed decomposition or execution strategy, rather than an unchanged blind retry. A successor that itself dies reads the same durable boundary and repeats this procedure.

### Terminal closeout

A Task is accepted only when every required criterion has an addressable proof, every artifact has been read back, the current Task revision is still the one being closed, and no conflicting operation remains unresolved. The terminal mutation and its domain receipt are committed atomically. A lost closeout response is reconciled by the original idempotency key and current Task readback; it must not start another execution attempt.

Before terminal acceptance, the executor must record exactly one follow-up disposition:

- `resolved_in_scope`: all material findings are resolved within this Task's accepted scope;
- `existing_task_ids`: link existing stable Task IDs in the one canonical Task Register;
- `new_child_task_ids`: link newly created stable Task IDs already committed to the canonical register;
- `no_follow_up`: provide a concrete evidence-backed reason why no further work is required.

The server/tool contract must reject missing or malformed disposition, unresolved references, child IDs not present in the canonical register, and a `no_follow_up` value without a reason. It must not accept a Task while actionable work remains only in a report, memory note, handoff, UNKNOWN, TODO or commit message. The current Markdown bootstrap register is authoritative until runtime migration; the same IDs and provenance migrate into the runtime Task Register, after which only that register is active.

Task acceptance is not Goal achievement. Goal achievement still requires fresh source-backed Goal metrics/criteria and guardrails. Optional remaining Tasks do not invalidate a verified Goal outcome; required criteria do.

## 9. Required verification matrix and boundaries

The lifecycle model v20 supplies the scenario catalogue; its PASS labels are model results, not evidence that the Goal Memory runtime exists. The following are runtime acceptance targets and are not passed by this document.

| Failure / scenario | Required observable result | Existing implementation/test owner |
|---|---|---|
| Death before/after a checkpoint (G148–G151, G158, G167) | Resume same Task; only uncommitted current unit may repeat; durable units remain accepted. | GM-0210, GM-0404–0405, GM-0016, GM-0511 |
| External write sent, response lost or still running (G152–G154, G160) | Reconcile same native operation; no duplicate side effect; completed result can be read back into a checkpoint. | GM-0112, GM-0016, GM-0502 |
| Old window resumes / concurrent starts (G159, G161–G164, G173) | Current task/claim/workspace revision guard rejects stale writes; one winner per conflicting target. If not proven, no overlapping write. | GM-0210, GM-0404, GM-0406, GM-0016, GM-0511 |
| Missing checkpoint ACK / lost task-complete ACK (G171–G172) | Original idempotency identity returns the already committed record; no duplicate checkpoint or task closeout. | GM-0112, GM-0210, GM-0501–0502 |
| Summary without artifact / incomplete criteria (G156–G157, G181, G188–G189) | No checkpoint/acceptance without durable artifact, readback and criterion proof; verifier resumes at first missing proof. | GM-0112, GM-0501, GM-0511 |
| Pause, owner correction or supersession during interruption (G174–G176, G183) | Successor reloads current requirement/Task revision; no new out-of-scope effect; old receipts/history remain. | GM-0108, GM-0112, GM-0404, GM-0507 |
| Same-role continuation and dirty checkout (G179) | Same preferred addressable checkout is read and preserved; ephemeral local bytes are not silently promoted to handoff. | GM-0107, GM-0113, GM-0406, GM-0511 |

Fakes and fixtures may test local transition logic only. They are synthetic, and do not prove real PostgreSQL transaction behavior, Launcher delivery, provider effects, Kaggle access, persistence, performance or restore. Live acceptance must use the Goal Memory-owned runtime/database and record exact task/attempt/operation/run identifiers, logs and persisted/read-back evidence.

## 10. Simplicity review, unresolved proof and next work

**Added product behavior:** a precise Task/attempt/checkpoint/operation boundary and a closeout disposition contract. It prevents independent execution windows from treating volatile summaries or ambiguous external writes as durable progress.

**Observed mechanism checked:** the accepted canonical mapping already provides `work_items`, immutable revisions, dependencies, attempts, checkpoints, `role_claims`, `role_worktree_bindings` and the single `domain_events` idempotency ledger. The accepted runtime architecture selects one Goal Memory-owned ASGI application and PostgreSQL. The existing Launcher/provider ledger owns external execution receipts. These are sufficient records and guarantees for this contract; no new infrastructure is needed.

| Added element | Concrete failure / need | Existing mechanism checked | Kept / rejected |
|---|---|---|---|
| Task/attempt/checkpoint separation | G148–G158: window death must not erase completed work or fail a long-lived Task. | Existing mapped Task, attempt and checkpoint records; native Launcher receipt. | Kept as domain semantics; no new store. |
| Claim/CAS start precondition | G42/G159/G164: overlapping or stale executor may write the same target. | Existing `role_claims`, task revision and workspace expected-head guards. | Required contract; no lease, timer or second fencing service. |
| Provider-operation reconciliation | G152–G154/G160: lost response may follow a completed or running external write. | Native operation ledger and `domain_events` idempotency receipt. | Kept; no second retry/operation ledger. |
| Closeout follow-up disposition | GM-0105 acceptance and AGENTS/task-window contract require every material finding to resolve, link a task or carry a reasoned no-follow-up. | One canonical Task Register, task revision and domain event. | Kept; no second backlog/queue. |

**Net production code lines:** 0; this is one design artifact.

**Deliberately not added:** new states, a task generation, role lease/lock, heartbeat timeout, scheduler, queue, broker, daemon, worker, recovery controller, retry loop, database, local mirror or worktree manager.

**Deleted:** none.

**Distinguishing verification:** source cross-check against the accepted canonical record mapping, runtime architecture, bootstrap contract and lifecycle v20 scenarios; artifact readback and digest verification. No code test applies because no executable source is changed.

The following remain unproven runtime facts and are already assigned; they are not silently accepted by this design:

- atomic Task/role claim under concurrent start and stale writer rejection: GM-0210, GM-0404, GM-0016, GM-0511;
- same-role preferred worktree persistence and continuation: GM-0107, GM-0113, GM-0406, GM-0511;
- typed write/closeout tool validation and automated contract/fault coverage: GM-0112, GM-0501, GM-0016, GM-0502;
- live provider/Launcher operation reconciliation and target runtime: GM-0015/0016 and later staging/E2E tasks.

No new task ID is needed: all material implementation/test boundaries above are already represented by those stable IDs. Do not report the product or its live recovery acceptance complete from this contract alone.

## 11. Source basis and precedence

| Source | Revision / digest | Use |
|---|---|---|
| Canonical record mapping | `docs/design/canonical-record-mapping.md`, SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` | Authoritative Task, attempt, checkpoint, role, domain-event and transaction mapping. |
| Runtime architecture | `docs/design/goal-memory-runtime-architecture.md`, SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` | One standalone authenticated ASGI app and Goal Memory-owned PostgreSQL boundary. |
| Bootstrap/continuation contract | `docs/design/mcp-bootstrap-contract.md`, SHA-256 `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` | Read-only Task/continuation semantics, ambiguity and UNKNOWN handling. |
| Lifecycle model v20 | `docs/goal-lifecycle-modeling-2026-12-27.md`, SHA-256 `8edbfdd648e073fb114d7e6884bb786873e7f7f1e3fa2ec718f2334fe51cf43b` | Scenarios G42, G148–G190, G171–G179 and later lifecycle acceptance crosswalk. These are scenario definitions, not runtime test evidence. |
| Worktree continuity audit | `docs/research/worktree-continuity.md`, SHA-256 `635d426752d09a4100866fe4f5c401c2cadf417c9c4fc9ce4ca2735f5f24200c` | Existing host discovery, addressability, workspace identity and safe managed-worktree boundaries. |
| Task window contract | `docs/TASK_WINDOW_CONTRACT.md`, current `main` | Durable checkpoint, acceptance and window-continuity procedure. |

**Precedence:** GM-0014's separate Goal Memory runtime/PG ownership and GM-0102's canonical record mapping govern this contract. Earlier lifecycle-model sections that describe a live RKB-shared PG/WSS/worker topology are historical and superseded; RKB is a source of patterns only.

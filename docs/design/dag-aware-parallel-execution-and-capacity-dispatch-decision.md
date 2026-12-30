# DAG-aware parallel Task execution and capacity-aware Launcher dispatch — GM-0571

**Decision:** reuse-only / no new scheduler, capacity manager, Task queue, lane registry, lease, lock manager or persistent parallelism state.

**Task:** GM-0571 — [ARCHITECTURE] Define DAG-aware parallel Task execution and capacity-aware Launcher dispatch
**Decision date:** 2026-12-30
**Canonical source baseline:** `onedayonemasterpiece/goal-memory-mcp`, `main` at `2d181af1c41ce6d54cf6c4f41f4c03940d236603`.
**Accepted inputs:** GM-0570 analysis; GM-0565 laboratory workflow analysis; GM-0100 execution mode; GM-0105 Task lifecycle; GM-0106 dispatch/schedule; GM-0210 role/attempt/checkpoint mapping; GM-0530 outcome-first decomposition; GM-0532 role suitability; GM-0551 closed-loop execution; GM-0556 dependency-to-outcome audit. GM-0566's integrated lab architecture remains OPEN and is not treated as accepted authority.
**Status boundary:** this document is a source-grounded architecture decision. It does not claim that Goal Memory's Task/claim/dispatch runtime, host capacity reservation, child callback, production concurrency or live target acceptance exists.

## 1. Decision

Keep the existing recurring Goal lane as the mandatory serial-progress and recovery path. Derive a read-only candidate frontier from the canonical project-wide all-of Task DAG. Permit an optional child execution only when the current Task revision and every prerequisite are accepted, a distinct responsible-role/write target is atomically claimed, all relevant worktree and external-resource boundaries are known and non-conflicting, the approved Launcher target is usable, and native dispatch idempotency/reconciliation has passed its tests.

**Do not turn this policy into a new dispatcher or capacity subsystem.** The accepted GM-0100/0106 contracts already define serial coordinator progress, optional child dispatch, one-winner claim semantics, stable Launcher request identity, missed-event catch-up and fail-closed behavior. GM-0570's source and live-activity analysis found no authoritative Launcher-wide/per-device capacity reservation or read interface. The live connector exposes task start, task status, goal schedule and aggregate activity telemetry, not a reservable capacity permit. That is an integration/acceptance gap, not evidence that Goal Memory should manufacture a parallel scheduler or mirror host capacity.

Until the existing host/claim/resource prerequisites are implemented and independently proven, the safe parallel-child allowance for the affected target is **none**. This does not disable or pause serial Goal execution. No new numeric cap, `max_parallel_tasks` field, rollout flag, Goal lane, timer, service or permission is introduced.

## 2. Source and current-state ledger

| Source | Exact source pin | Material fact used |
|---|---|---|
| GM-0100 `docs/design/goal-execution-mode.md` | blob `dcc2cc101cb44825e04fff19e2940a22f44cdbc3` | One recurring serial coordinator; optional children require READY dependencies, distinct role/write target, verified resource permits, exact approved device and tested callback. |
| GM-0106 `docs/design/dispatch-and-schedule-contract.md` | blob `6219023a7ab835060569ded8cf75704e7e28d139` | `chatgpt_start(prompt, device_id, request_id)`; stable dispatch identity; delivery vs model execution; original-job reconciliation; catch-up remains with recurring coordinator. |
| GM-0105 `docs/design/task-lifecycle-contract.md` | blob `95b0331927b61efd01898751953bbad8ed2b2e3b` | One acyclic, project-wide all-of dependency DAG; revisioned Task/attempt/checkpoint and role claim; READY requires accepted dependencies; no separate lease/queue. |
| GM-0210 `docs/design/role-attempt-checkpoint-mapping.md` | blob `7ec9b4293051381a02e2dbe38a63212cfd21bfd9` | `role_claims`, `work_item_attempts`, `work_item_checkpoints` and `domain_events` are the current canonical mutation/claim/idempotency boundaries. |
| GM-0565 `docs/research/goal-memory-laboratory-workflow-gap-analysis.md` | blob `6fb5b65ea548df942417d024009ec346e4e2c26f` | Ordinary Tasks + Problem/Hypothesis + exact artifacts + existing claims/checkpoints are sufficient; logical Task independence is not physical-resource independence; no Lab registry. |
| GM-0570 `docs/research/dag-aware-parallel-execution-and-launcher-capacity-analysis.md` | blob `b56763f6075cd1ffba00bcd7907de8e9e028ba66` | One-window observations showed overlapping model intervals, but no sustained capacity, productive concurrency, reservation or resource-safe-write guarantee. |
| Current MCP runtime `src/goal_memory_mcp/runtime.py` | blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b` | Static server currently registers only `goal.bootstrap`; no executable Task selector/claim/child-dispatch tool surface. |
| Current Goal migration `src/goal_memory_mcp/migrations/0002_goal_records.sql` | blob `fd0547ae6a97eb1053f4b2edcb2877d0338c0785` | Goal/revision/metric/observation/criterion records exist; this migration does not implement Task DAG, role-claim, attempt or dispatch persistence. |

The approved `devserver-simplicity` source was read before this decision: `onedayonemasterpiece/codex-devcoveer-mcp` main, `skills/devserver-simplicity/SKILL.md`, blob `dbc6271eecf2ba12a261bdcf6f009424cc432412`. Applied rule: establish the observed failure, who notices and root cause before adding machinery; prefer existing canonical state and one differentiating test.

## 3. Candidate frontier: a read-only view over one DAG

The coordinator may calculate candidate work from the current canonical Task graph; it must not persist another graph or queue.

1. Pin the active Goal revision, applicable MUST/criterion and plan revisions, project, and the current Task revision.
2. Start from the canonical project-wide `work_item_dependencies` all-of DAG. A required predecessor must be ACCEPTED with the output/input required by the consumer. A stale, superseded or merely CHECKPOINTED predecessor does not satisfy the edge.
3. Filter to Tasks whose current status is READY, required inputs are available, and no active/ambiguous attempt or role claim already owns the same Task/write target.
4. Preserve true AND prerequisites. Candidate OR routes and optional enablers are not silently expanded into all-of dependencies. After an explicit route decision, only the selected required predecessors belong in the canonical DAG. A convergence Task becomes eligible only after all of its required producers are accepted and their exact artifacts/readbacks are available.
5. Rank eligible Tasks by mandatory critical-path urgency, oldest READY age, outcome contribution and safe resumability. Priority changes selection order, not authorization or dependency semantics.
6. Reconcile any active attempt, native job, provider operation or ambiguous write before proposing a second execution. An existing checkpoint is durable work, not permission to start a competing writer.

This frontier is a transient read projection of the canonical Task/Goal revisions. It is not a new materialized queue, lane, scheduler, Milestone DAG or claim. GM-0556 owns the recurring gap/lineage audit; GM-0557/0558 retain their own checkpointed architecture and implementation status. Do not copy their not-yet-accepted design into this contract or run a second unconditional full-graph scan on every dispatch.

## 4. Independence and resource-conflict rule

A pair of candidate Tasks is parallel-safe only when both the logical write target and **every shared physical/external resource** are independently usable or protected by an existing, verified contract.

| Dimension | Parallel only when | Serialize / refuse the affected operation when |
|---|---|---|
| Task dependency | Both current revisions are READY; all required predecessors accepted; downstream joins wait for all required outputs. | A prerequisite is OPEN/CHECKPOINTED/UNKNOWN, an input is stale, or an OR route has not been selected. |
| Role and claim | Distinct responsible-role/write targets; one-winner role-claim + attempt start at the expected Task/claim revisions. | Same role target, stale revision, competing start, unresolved prior attempt or unproven atomic claim. Different Task IDs do not create distinct writers. |
| Repository/worktree | Disjoint files or separate verified worktrees with exact repo, physical path, branch, HEAD, status and untracked inspection. | Same file/branch/generated output, dirty or unknown checkout, shared migration/frontier, or host binding that does not prove exclusivity. A worktree binding is not a mutex. |
| PostgreSQL | Independent transactions and disjoint records/keys with known isolation/constraints, using the same authoritative Goal Memory generation. | Shared mutable row/key, migration frontier, idempotency key with changed payload, unknown generation or uncertain transaction result. |
| Notebook/compute | Distinct verified kernels and output/data paths, or supported read-only sharing. | Same mutable kernel/session, attached Dataset, output directory or scarce accelerator; active/ambiguous external operation. |
| Provider/account/tenant | Separate authorized resources/quotas or a documented host permit for shared capacity. | Shared account state, object, webhook, quota/rate/spend cap, unverified scope or unknown capacity. Read-only calls may still expose private data or consume quota. |
| Identity/secrets | Separate least-privilege authorized principals or an explicit shared-read contract; secrets remain in trusted configuration. | Shared mutable session, uncertain principal mapping, wider scope or borrowed credentials. |

A conflict serializes only the affected resource/operation. It does not suppress independent local research or fake-backed tests. Conversely, different roles, Tasks, chats or worktrees do not imply that Kaggle, PostgreSQL, a provider account or a device has spare capacity.

## 5. Capacity and Launcher admission ownership

Keep three authorities separate:

**Goal policy.** The existing recurring Goal lane is the liveness/catch-up coordinator. A lane is not a Task worker or role claim. `chatgpt_goal_set` currently accepts up to 20 lane descriptors, but all persistent Goal lanes are pinned to Mayak/desktop; the schema has no active-Task reservation or per-Goal concurrency permit. More lanes are not a capacity setting. Do not add a `max_parallel_tasks` Goal field in this decision: no distinct use has been demonstrated that is safe and enforceable without the missing host admission.

**Launcher/device capacity.** `chatgpt_start` creates a new non-book task on Mayak/desktop and accepts a stable `request_id`; it returns a job identity whose delivery/model status is reconciled separately. `chatgpt_task_status` reports a single job; `chatgpt_activity_log` is an observational fleet view. These interfaces do not provide an atomic shared-capacity read, reservation/permit, or per-device admission transaction. Observed concurrent model intervals in GM-0570 are not a reservation API or an SLA. Fregat's book-import slots are not authority for non-book Goal Memory dispatch. No fallback device is allowed.

**Resource-specific permits.** Goal Memory may dispatch only when the existing Task/role claim and the relevant host/provider/database/kernel permit are current and authoritative. A database role claim cannot reserve ChatGPT model capacity; a Launcher job ID cannot prove a PostgreSQL write claim; a lane cannot authorize a role or device.

When host capacity is unavailable, unsupported or UNKNOWN, do not infer availability from an idle-looking activity log, queue depth, historical overlap, run count or configured interval. Keep the affected child undispatched and let the recurring coordinator execute serially. Never increase lane count, create a timer/queue, route to Fregat, or invent a numeric global/per-device cap as a workaround.

## 6. Dispatch, idempotency and recovery sequence

Only after all prerequisites above are implemented and tested:

1. Select one eligible candidate from the read-only frontier and re-read its current Goal/Task/plan/criterion revisions.
2. In one Goal Memory-owned transaction, acquire the exclusive current role claim and append the attempt plus dispatch intent under the existing domain-event/idempotency boundary. The logical identity remains `project_id + goal_id + task_id + task_revision + dispatch_attempt`; derive and persist one stable native `request_id` before invoking Launcher.
3. Verify current worktree/write-target and external-resource admission. Unknown admission fails closed for that child only; unrelated serial coordinator work continues.
4. Invoke the existing `chatgpt_start(prompt, device_id="desktop", request_id=…)` only when the approved device and native callback/adapter path have been verified. Store the returned `job_id` as a reference on the same attempt; do not make a new task or request ID for a timeout.
5. Reconcile `queued/claimed/sent/read/opened/needs_review/blocked/expired/failed` against the original native job. Delivery is not model start. Require the matching started observation, durable Task checkpoint, accepted work-unit evidence and same-run output/domain readback before claiming progress/acceptance.
6. If a callback is absent, delayed or lost, retain the canonical READY/resumable Task and original identity. The next recurring coordinator is the catch-up path; `chatgpt_coordination_set` reminders are not dispatch.

There is no exactly-once execution claim. Native `request_id` idempotency deduplicates replay of the same request; it does not create atomicity between different coordinators. Do not introduce a second receipt store, retry controller, claim/lease system or recovery worker.

## 7. Worked cases

**A. Two independent Tasks.** Task A and B have accepted prerequisites, distinct responsible roles and disjoint worktree paths; their PG/provider/kernel dependencies are either independent or have verified permits. They may enter the candidate frontier. They are *not* launched concurrently until the canonical claim/start transaction and host/resource admission are executable and verified. Until then the serial coordinator takes one; the next window continues the other.

**B. Dependency join.** Producer Tasks A and B feed consumer C. A and B can be considered independently only when each has all of its own prerequisites and isolated write targets. C is not READY until both required producers are ACCEPTED and their pinned artifacts/readbacks are available. An optional alternative producer is not an all-of predecessor unless the chosen route requires it.

**C. Shared write target.** A code Task changes a migration while another Task tests/edits the same migration frontier, or two Tasks write the same PG row/kernel/provider object. Serialize those operations through their existing owner; disjoint parsing/unit tests may continue. Never infer safety from different Task IDs or separate tabs.

**D. Two Goals compete for Mayak.** Both Goals retain their own recurring serial coordinator and canonical Task DAG. The observed Launcher interface has no reservable fleet/device capacity or fair-share contract. Do not claim a capacity share, multiply lanes, or dispatch speculative children. Preserve exact task/job receipts and continue each Goal's serial-progress/catch-up contract. No Fregat fallback.

**E. Parallel laboratory Tasks.** Represent experiments as ordinary bounded Tasks with Problem/Hypothesis, exact source/artifact pins, side-effect envelope and normal attempts/checkpoints. Separate kernels/accounts/worktrees may run independently only after current resource permits and claim behavior are proven. Shared Kaggle kernel, Dataset, PG migration, account quota or output path serializes only that boundary. GM-0565 rejects a Lab registry; GM-0566 remains OPEN and owns the integrated lab/prototype architecture, so no additional Lab entity or competing contract is added here.

## 8. Throughput experiment and acceptance ladder

The first production experiment is **not authorized by this architecture artifact**. After GM-0407/0409/0512 and the canonical claim/resource prerequisites pass, compare a serial baseline with two genuinely independent Tasks on the exact approved device and isolated resources.

Record:
- exact Goal/Task revisions, role/claim and attempt IDs, workspace/resource identities and source pins;
- dispatch request ID, native Launcher job ID, scheduled/sent/started timestamps and terminal status;
- model-overlap intervals separately from local browser/send time and queue wait;
- accepted durable checkpoints/work units per elapsed time, task completion/makespan, READY age, conflict/rework/duplicate counts and resource usage;
- exact same-run artifact/output and domain readback for each accepted unit.

The experiment distinguishes productive concurrency from queued starts: two active/started chats without accepted checkpoint evidence do not count as productive throughput. Stop/rollback optional child dispatch on duplicate writers, incorrect claims, identity/scope violation, ambiguous write replay or increased rework without critical-path benefit. Preserve serial progress.

| Proposed addition | Observed uncovered failure | Decision |
|---|---|---|
| Second DAG, scheduler, queue, timer, broker or worker | None; canonical Task DAG + recurring Goal lane already own readiness and catch-up. | Reject. |
| Lease/lock manager or task-generation state | No evidence that this is needed beyond the existing revision-guarded role claim and attempt. | Reject; test the canonical transaction. |
| Capacity service or copied Launcher capacity table | Launcher connector exposes no reservation interface; a local shadow cannot reserve host capacity. | Reject; treat host capacity as UNKNOWN until the host exposes an authoritative supported contract. |
| Per-Goal numeric concurrency field | No proven product consumer/enforcement independent of host cap; lane count is not concurrency. | Do not add. Revisit only with owner policy plus an enforceable supported admission path and a distinguishing test. |
| New lab state/registry | GM-0565 demonstrates ordinary Tasks + Problem/Hypothesis + artifact/Component provenance suffice for current cases. | Reject; await GM-0566 for its own integrated decision. |
| Fallback to Fregat | Launcher contract routes new non-book tasks to Mayak; book slots are not task authority. | Reject. |

## 9. Ownership and task-discovery disposition

| Requirement / remaining gap | Canonical owner | Disposition |
|---|---|---|
| Candidate frontier, all-of readiness and Task selection | GM-0413, GM-0105, GM-0527, GM-0530 | Already covered; use one canonical DAG/read view. |
| Atomic task/role claim, attempt, checkpoint and one-writer fencing | GM-0210, GM-0404, GM-0501 | Already covered; implementation/fault acceptance remains open. |
| Optional child adapter and stable request identity | GM-0407, GM-0409 | Already covered; extend the existing adapter if needed. |
| Host callback and native delivery reconciliation | GM-0512, GM-0106 | Already covered; live callback/device acceptance remains UNKNOWN. |
| Recurring Goal progress, catch-up, throughput and productive work evidence | GM-0408, GM-0505, GM-0506, GM-0518 | Already covered by existing operational/e2e owners. |
| Physical worktree isolation and role continuity | GM-0107, GM-0113, GM-0406, GM-0511 | Already covered; binding alone is not a mutex. |
| Plan freshness and root-to-outcome trace | GM-0556, GM-0557, GM-0558 | Already covered; GM-0557 remains checkpointed and GM-0558 open; do not duplicate or assume accepted behavior. |
| Laboratory isolation and graduation | GM-0565, GM-0566 | GM-0565 accepted; GM-0566 remains OPEN and owns the integrated decision. |

**No new Task is warranted.** No material finding remains without an existing owner; there is no distinct per-Goal/global capacity feature that can be made safe without an authoritative host permit. GM-0571 therefore creates no implementation/test child. Existing child-dispatch, claim, fault-test, serial-throughput and end-to-end evidence owners remain OPEN/UNKNOWN until their own acceptance. This decision does not mark those tasks done.

## 10. Verification boundary and explicit UNKNOWNs

- Full source readback and this crosswalk are architecture evidence only.
- Current Goal Memory MCP code registers only `goal.bootstrap`; current Goal migration does not yet implement the Task DAG, claims or dispatch intent. These runtime behaviors remain UNKNOWN.
- No atomic Goal Memory Task/role claim, child-dispatch callback, host capacity reservation/read, concurrent target write, real device permission, production PG/Kaggle/provider resource permit, deployment or connected-client acceptance was executed here.
- The observed Launcher overlap in GM-0570 is not a sustained capacity guarantee or proof of productive concurrency.
- No local/contract/fault/load test applies to this no-code architecture decision. GM-0501, GM-0505 and GM-0518 remain the relevant test/acceptance owners.
- The owner's final ChatGPT MCP connection remains a separate manual action; it does not block unrelated implementation.

**Decision:** retain the existing contracts and execution owners; do not add another concurrency/capacity subsystem. Overall Goal remains incomplete: `goal_done=false`.

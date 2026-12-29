# Goal execution mode — GM-0100

**Task:** GM-0100, revision 1
**Status:** accepted decision; implementation and live execution guarantees are not implied
**Decision date:** 2026-12-29
**Canonical start checkpoint:** `onedayonemasterpiece/goal-memory-mcp`, `main` at `d4a2bb2f401cd5fbb2be971860dca05ad4a6c4ad`
**Dependencies:** GM-0008 and GM-0009, both ACCEPTED
**Source-backed design inputs:** [Launcher integration audit](../research/launcher-integration.md) (SHA-256 `59039fc9073b4379aed32ce47bfa0d5310f45814e70bed719df40720b202a4d7`); [canonical control-store audit](../research/canonical-control-stores.md) (SHA-256 `b363e33359c268890a68e9de3550327ffcdce2a7251d01cc1feef2525dfbe649`); [canonical record mapping](canonical-record-mapping.md) (SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726`); [runtime architecture](goal-memory-runtime-architecture.md) (SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68`).

## Decision

**The existing recurring Goal lane is the default productive executor.** Every successfully started window performs its own bootstrap/reconciliation and advances one highest-priority eligible READY or resumable microtask to a durable checkpoint. It does not merely inspect status, wait for a child agent, or depend on an event callback. The static register is the sole bootstrap backlog until the product-owned runtime Task Register is implemented and accepted.

For this Goal, the current Launcher configuration is a 20-minute interval on device `desktop`, lane `main`. A live `chatgpt_goal_status(goal_id="goal-memory-mcp")` read in this window returned `enabled=true`, `state=active`, `interval_minutes=20`, `run_count=12`, `last_job_id=691a467d-6d3d-4beb-8d9a-59f9dcb0152d`, `last_started_at=2026-12-29T04:07:24.850Z`, and `next_launch_at=2026-12-29T04:27:24.850Z`. This is a configuration/registry observation at the read time, not proof of device authorization, uninterrupted cadence, overlap safety, task throughput, or deployed Goal Memory behavior. The interval is owner-configured for this Goal; it is not a product-wide constant or SLA.

The execution budget is **8–15 minutes total**, including context reconstruction, reconciliation, useful work, focused verification and checkpoint; **20 minutes is the hard ceiling**. A window that cannot finish its bounded task records the exact partial checkpoint and next safe action. A normal window `done` never means `goal_done=true`; only the verified whole-product outcome can close the persistent Goal.

## Operating modes

### 1. Required serial-progress path

One canonical coordinator lane is configured per Goal. Its window:

1. Reads current Goal/Task/owner authority and the previous durable checkpoint; it does not treat an old prompt, Worklog or Launcher delivery state as the sole source of truth.
2. Reconciles existing task/attempt/role-claim state and exact Launcher job receipts before repeating an external action.
3. Selects one highest-priority eligible READY task, or resumes the existing interrupted attempt before starting newer work for the same role.
4. Performs the task itself. When no READY task exists, it performs a bounded analysis/decomposition step that resolves an actionable dependency and registers any necessary follow-up in the canonical register.
5. Commits a useful checkpoint and records exact task, attempt, operation/job, source and verification identities.

If the optional host callback/child dispatch path is absent, delayed or loses an event, the next recurring window still discovers the same READY/resumable task from the canonical register and continues it. Periodic catch-up is therefore the liveness path; child dispatch is not a prerequisite.

### 2. Optional parallel child windows

Parallel child execution is an optimization, not the default and not required for serial progress. The single coordinator may dispatch a child only when all of the following hold:

- The task is independently READY at its current revision and all dependencies are accepted.
- The task has a responsible role distinct from any active holder working on the same role target; its project/worktree and shared-resource requirements do not conflict with active work.
- The existing Goal Memory role-claim and task-revision path can safely reserve the logical execution/dispatch identity. A role is an accountability assignment, not a time lease or general-purpose mutex.
- The exact target device, permissions, Launcher integration and resource permits are known and permitted.
- The host callback/adapter is implemented and its duplicate/lost-response behavior has passed the relevant tests.

The current Launcher lane identifier is **not** a role identity. The observed `main` lane exposes no authoritative role ID, capability set, task claim or preferred worktree. Any lane-to-role mapping belongs in Goal Memory's domain records and authorization boundary, not in an inference from the lane name.

Two tasks with the same responsible role are not parallel lanes merely because their task IDs differ. At most one active holder may execute a given role target. Different roles can progress concurrently only when their task dependencies, preferred worktrees and shared resource permits are independent.

### 3. Overlap and duplicate-delivery safety

A 20-minute configured interval and a 20-minute maximum window are not a proof that executions never overlap: delayed starts, retries, or a window at its hard boundary can still create competing coordinators. The design therefore does not assume scheduler-level serialization.

Before allowing overlapping writers for one task/role target, the canonical Goal Memory store must provide a verifiable atomic compare-and-swap/transaction for the current task revision and role-claim transition. A losing coordinator reads the committed claim/attempt and continues with another eligible independent task; it does not create a second writer for that target. If that atomicity is not implemented and tested, keep dispatch for that target serial. Do not compensate with a new lease, lock manager, queue or coordinator.

Each logical child dispatch has a stable native Launcher `request_id` derived from the project, Goal, task, task revision and dispatch attempt. Repeating the same logical request reuses the same ID. A lost response or `needs_review` outcome is reconciled against the original Launcher job; a new request ID is not created just because a call timed out. Native Launcher idempotency deduplicates replay of the same request; it does **not** prove atomicity between two different coordinator decisions.

The guarantee is **at-least-once wake-up/dispatch attempts with idempotent delivery and claim/reconciliation**, not exactly-once execution. Database commit, Launcher job creation, message delivery, model `started`, durable checkpoint, accepted work unit and task completion are separate evidence milestones.

## State and recovery rules

| Observation | Required action |
|---|---|
| Task is READY and no active claim/attempt owns its target | Claim the current revision through the canonical task/role path, then execute or dispatch it. |
| Same task/role already has an active holder or unresolved interrupted attempt | Do not start a competing writer; reconcile its exact attempt/operation receipt and resume it through the existing holder/handoff path. |
| Launcher job is `queued` / `claimed` | Preserve the original job identity and reconcile delivery; not evidence of model start. |
| Launcher job is `sent` but no matching `started` report exists | Reconcile the original job; do not create a duplicate child window based on timeout alone. |
| Launcher job is `needs_review` | Reconcile the original job first; never blind-retry or submit a new chat. |
| Launcher job is proven `blocked`, `expired` or `failed` before send | Use the native retry contract with the original prompt/reference and documented retry semantics. |
| Child callback was missed or unavailable | Leave the task in its canonical READY/resumable state; the next scheduled coordinator performs catch-up with the same logical task and receipt identities. |
| Device, permissions or resource permit is unavailable | Preserve the task and precise blocker; do not silently drop it, switch devices, or invent a local fallback. |

The lifecycle model's §33.2 statement that no Goal Memory lane was configured is a historical snapshot superseded by the later GM-0008 live audit and the current Goal status readback recorded above. Preserve that historical evidence with its timestamp; do not repeat it as the present state.

## Evidence and throughput

Window count and active-window count are not throughput. The operating proof must distinguish:

- schedule lag: coordinator start minus scheduled time;
- READY age, including oldest READY task and p50/p90/p99;
- Launcher delivery-to-model-start lag;
- share of started windows that produce a durable productive checkpoint;
- accepted work units per interval and effective role concurrency;
- missed ticks, blocked/expired/needs_review jobs and time under resource backpressure.

Targets/thresholds are owner-defined per Goal and require real receipts. The observed 20-minute cadence is not a throughput threshold. Do not increase child-window count to mask a bottleneck before separating schedule delay, Launcher delivery, missing role lanes, admission pressure, permissions and task decomposition.

## Rejected alternatives and simplicity review

| Alternative | Disposition | Evidence/reason |
|---|---|---|
| Make event callback the only executor | Rejected | GM-0008 did not establish a deployed Host→Launcher callback; recurring windows already provide the serial progress path. |
| Create a second scheduler, timer, broker, task queue or Launcher | Rejected | Existing Task Launcher already owns recurring wake-up and job delivery; Goal Memory's canonical Task Register owns backlog and task state. |
| Infer role identity from Launcher lane ID/name | Rejected | GM-0008 found the exposed lane has no role/claim/worktree identity. |
| Allow same-role parallel writers and rely on prompt instructions | Rejected | Canonical architecture lines 887–888 require a verified atomic task/role claim path; Launcher request IDs only deduplicate identical calls. |
| Promise exactly-once execution | Rejected | Separate PG commit, Launcher delivery/start and execution checkpoints cannot be collapsed into one claim. |
| Use a lease/lock manager to enforce overlap | Rejected | Canonical record mapping defines role claim as domain accountability state, not a time lease/process lock; use the existing domain transaction/revision path. |
| Treat every scheduled tick as progress | Rejected | A started window must leave a durable checkpoint/work unit; status-only windows do not meet the outcome. |

**Simplicity check:** one person-level outcome is that each recurring Goal window advances one real task. The observed design gap is that current Launcher contracts prove scheduling and delivery primitives but do not prove the product's atomic role/task claim or Host→Launcher callback. The root is the missing verified integration boundary, not a lack of scheduler/queue infrastructure. This decision adds no production code, runtime state, retries, timers, gates, locks, queues or additional service.

## Acceptance and ownership crosswalk

| Requirement | Existing owner and verifiable follow-up |
|---|---|
| Serial progress from each recurring Goal window, without callback | GM-0408 (generic `goal_prompt` and setup); GM-0505 (live serial-progress acceptance with exact task/checkpoint/job receipts and overlap/restart duplicate checks). |
| Task readiness, one deterministic selection per window | GM-0413 (task.next and readiness contract). |
| Role claim, interrupted attempt and checkpoint identity | GM-0105 / GM-0210 / GM-0404. |
| Optional child adapter and stable request identity | GM-0106 / GM-0407 / GM-0409; live callback acceptance GM-0512. |
| Schedule/dispatch UNKNOWNs and lifecycle §33.2 reconciliation | GM-0106; it must use GM-0008's later evidence and distinguish NOT_CONFIGURED from UNKNOWN. |
| Metrics and measured productive concurrency | GM-0505 (serial) and GM-0506 (Goal Memory-owned indexing/resource throughput); no live throughput claim is made here. |

**Task-discovery disposition — no new task ID:** the uncovered overlap/claim/callback conditions are already assigned to GM-0105, GM-0106, GM-0210, GM-0404, GM-0407, GM-0409, GM-0413, GM-0505 and GM-0512. The stale present-tense statement in lifecycle §33.2 is covered by GM-0106's existing `NOT_CONFIGURED vs UNKNOWN` schedule-contract deliverable; this task records the superseding evidence without rewriting historical scenario text. No distinct work item falls outside these tasks. No scheduler, timer, broker, queue, lease, lock manager, fallback device or second Launcher is warranted.

## Verification boundary

- **Artifact:** `docs/design/goal-execution-mode.md`.
- **Source evidence:** current main checkpoint above; GM-0008 and GM-0009 artifacts/digests above; GM-0102 record mapping and GM-0014 runtime decision above; lifecycle model v20 §33 and §34; canonical architecture lines 875–890 (one coordinator lane, optional child dispatch, claim/overlap and periodic catch-up rules).
- **Distinguishing verification:** cross-check the decisions against the live Launcher contract/readbacks and accepted store/runtime decisions. The live `chatgpt_goal_status` readback confirms an active 20-minute Goal configuration for the current window.
- **No code test applies:** this is a bounded source-grounded design decision. No code, runtime, PG, Kaggle, BGE, child dispatch, deployment or ChatGPT connection was changed or tested. Tests G432–G438 and GM-0505/0506 remain acceptance work, not passes.
- **Unresolved UNKNOWNs:** actual atomic claim+dispatch implementation, deployed Host→Launcher callback, overlap fault behavior, sustained productive throughput, runtime/device authorization and real Goal Memory persistence/deployment remain unproven under the linked implementation/live-acceptance tasks.
- **Next P0 READY tasks after GM-0100:** GM-0101, GM-0103 and GM-0104. This task does not complete the Goal.

# Goal Memory schedule and dispatch integration contract — GM-0106

**Task:** GM-0106, revision 1  
**Status:** accepted design decision; implementation, callback deployment and live acceptance are not implied  
**Decision date:** 2026-12-29  
**Canonical source checkpoint:** `main` at `7ea9c62ef2d5b09216b87e4d975bf6f6364f9866`  
**Dependencies:** GM-0008, GM-0009 and GM-0100, all ACCEPTED  
**Primary sources:** architecture `docs/goal-memory-coordination-mcp-2026-12-27.md` (current main blob `cfd82060209497f050b22bedf62bf36e1e7ac55d`, §11.6.1); Launcher integration audit `docs/research/launcher-integration.md` (SHA-256 `59039fc9073b4379aed32ce47bfa0d5310f45814e70bed719df40720b202a4d7`); goal execution mode `docs/design/goal-execution-mode.md` (SHA-256 `1c59a4ddc8b17b29a423297fbb6eb3295c2239b7bfd560e0c4bd87f8e86ec239`); task lifecycle `docs/design/task-lifecycle-contract.md` (SHA-256 `d2b8ed9b8dbeb592ceaf319156e104886c131e1f965e88454e3a22b54796aee6`); lifecycle model v20 `docs/goal-lifecycle-modeling-2026-12-27.md` (blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261`, §§33.1–33.4).

## Decision

**The existing recurring Goal lane is the required serial-progress executor.** Every successfully started coordinator window must bootstrap/reconcile canonical state, select one highest-priority eligible READY or resumable Task (or a bounded decomposition task when no READY Task exists), execute useful work itself and save a durable checkpoint. It must not wait for, or depend on, a child callback.

**Child-window dispatch is an optional low-latency acceleration only.** A committed Task lifecycle transition may start a separate child window through the existing native Task Launcher only when the Task is independently READY, its current revision and dependencies are verified, an exclusive responsible-role claim and resource permits are available, the exact approved MAYAK device is usable, and the callback/adapter plus duplicate/lost-response path have passed their tests. Until those conditions are proven, keep the affected target serial and allow the recurring coordinator to perform the work.

The Task Register remains the one canonical backlog. The persistent Goal lane is not a Task queue. `chatgpt_coordination_set` emits reminders and explicitly does not start agents; it is not a child dispatcher. Do not add a timer, scheduler, broker, event bus, second queue, lock/lease manager, second Launcher or alternate device.

## Current live configuration — observed, not generalized

Read-only Task Launcher observations on 2026-12-29:

| Property | Observed value | Evidence boundary |
|---|---|---|
| Goal | `goal-memory-mcp`, `enabled=true`, `state=active` | Live `chatgpt_goal_status` read |
| Cadence | `interval_minutes=20` | Configured value, not an SLA or proof of punctual execution |
| Coordinator lane | `main`, name “Goal Memory MCP — architecture to working product” | Stable lane identity only; not a role identity |
| Goal run count | 28 | Registry counter, not accepted work units |
| Last scheduled-lane job | `83250f8e-25fe-49cb-a169-d12e645bcec4` | Delivery/job identity; model report/checkpoint are separate evidence |
| Last lane start | `2026-12-29T09:31:40.258Z` | Registry read at 09:43 UTC |
| Next scheduled launch | `2026-12-29T09:51:40.258Z` | Scheduled time, not evidence that a future launch has happened |
| Device | `device_id=desktop`, display name “Маяк” | Live Goal registry and device readback |
| Device state | online; current session heartbeat; commands enabled; runtime integrity `ok`; installed and active revision `5b23ade19170a9890718ba282dbe5adbb5d03910` | Device read at `2026-12-29T09:42:52Z`; point-in-time evidence only |

Therefore the old lifecycle-model §33.2 sentence “GOAL MEMORY SCHEDULE NOT CONFIGURED” is a historical snapshot, not the current state. The recurring Goal is **not** presently `NOT_CONFIGURED`; the current registry proves it is enabled and active. This does not prove that every tick starts on time, that a window is productive, or that the Goal Memory task store is integrated.

The device's event telemetry separately showed all returned event-subscription records as `inactive`, `outbox.pending=0`, one historical outbox error and a latest `job_update` event without a subscriber. These are Launcher notification/subscriber facts. They do **not** identify the producer-side Goal Memory Host→Launcher task-dispatch callback, so they cannot prove that callback is absent.

## Supported dispatch and identity contract

### Coordinator

Use the existing persistent Goal lane (`chatgpt_goal_set` / `chatgpt_goal_status`) as the single recurring coordinator wake-up path. Owner-approved `goal_prompt`, cadence, enabled state, lane and device remain configuration inputs. The coordinator itself performs serial work; do not make scheduled windows status-only.

The authoritative dispatch preconditions come from the Goal Memory task/revision/role/resource records, not from a Launcher lane name or a prompt assertion. The observed `main` lane exposes no role ID, capability set, task claim, preferred worktree or task revision.

### Optional child

For a genuinely new independent Task execution, the supported native action is `chatgpt_start(prompt, device_id, request_id)`. Pin the exact approved `device_id` (`desktop` in the current live observation; display name “Маяк” is descriptive only). Do not invoke a fallback device when it is offline or unauthorized.

Use `chatgpt_continue` only to continue the same task/conversation. Its rollover behavior after five confirmed continuations (or an unknown legacy count) does not make it an independent-task dispatcher. Use `chatgpt_coordination_set` only for coordination reminders, never to claim a child was launched.

### Stable idempotency identity

One logical Task dispatch is identified by the canonical tuple:

`project_id + goal_id + task_id + task_revision + dispatch_attempt`.

The adapter derives one deterministic opaque `request_id` from that tuple and persists it in the existing Task attempt/provider-operation evidence before invoking the Launcher. Every redelivery of the same logical attempt reuses the same ID. The native Launcher response's `job_id` is then read back and attached to that same attempt. Do not create a new request ID merely because the caller timed out, the response was lost, or the job is `needs_review`.

A new dispatch-attempt identity is allowed only after the previous attempt is authoritatively terminal/not-sent (or failed before delivery) and the existing Task lifecycle explicitly begins the next attempt. The stable identity must be derived from existing domain records; it does not justify a separate dispatch registry or queue.

### Delivery is not execution

| Launcher observation | Required behavior |
|---|---|
| `queued` / `claimed` | Keep original job and request identities; delivery is pending. |
| `sent` | Message delivery only; not proof of model start or productive work. |
| `read` / `opened` | Not proof of execution or task progress. |
| Matching `chatgpt_report(status="started", job_id=...)` | Execution-start milestone for that exact job. |
| `sent` without matching start | Reconcile the original job/attempt; do not create another child from timeout alone. |
| `needs_review` | Reconcile the original `job_id`; never blind-retry or submit a new chat. |
| Proven `blocked`, `expired` or `failed` before send | Use native `chatgpt_retry` with the stored prompt/reference and documented semantics; do not invent a fresh request ID for the same attempt. |
| Started / completed window | Still require Task checkpoint and acceptance evidence; Launcher `done` is not domain Task completion. |

The guarantee is **at-least-once wake-up/dispatch attempts with idempotent native delivery and reconciliation**, not exactly-once execution. Database commit, dispatch intent, Launcher job creation, message delivery, model start, durable checkpoint, accepted work unit and Task completion are separate evidence milestones.

## Overlap and claim safety

A 20-minute interval and a 20-minute hard window boundary do not prove non-overlap. Delayed starts, retries and slow UI/transport execution can expose concurrent coordinators.

Before enabling overlapping writers for one Task/role target, the Goal Memory store must provide and test one atomic existing-record transition that:

1. checks the current Task revision and dependency readiness;
2. acquires the exclusive responsible-role claim under the canonical claim semantics;
3. persists/reuses the logical dispatch identity in that Task attempt/provider-operation record; and
4. makes the winning claim/attempt observable to losing coordinators.

Only the winner may issue the external call. A competing coordinator reads the committed claim/attempt and either chooses a different independent eligible Task or leaves that target alone. If this compare-and-swap/transaction path is absent, unverified or fails its concurrency tests, keep that target serial. Do not compensate with a new lease, lock table, manager, queue or coordinator. Independent roles can run in parallel only when task dependencies, role claims, preferred worktrees and shared resource permits are demonstrably independent.

This contract does not claim that request-ID deduplication alone fences two separate coordinator decisions: it deduplicates replay of the same request, not two different IDs created by competing writers.

## Periodic catch-up and recovery

The next recurring coordinator pass is the liveness/recovery path when the child callback is missing, delayed, or loses an event:

1. Read the canonical Task Register and durable Task/attempt/checkpoint/role-claim state.
2. Reconcile exact Launcher jobs and their delivery/model reports by existing `job_id` and stable `request_id`.
3. If an accepted Task event has no dispatch intent, create the intent under the existing atomic Task/claim path. If an intent already exists, reuse its ID; do not create another logical Task or attempt.
4. If the intent exists but the Launcher response is ambiguous, reconcile or repeat only with the same request ID, respecting native `needs_review` and not-sent rules.
5. Keep unavailable/offline device or exhausted resource-permit Tasks visible as READY/resumable with an exact blocker. No hidden drop, fallback target or local side-effect execution is allowed.
6. Continue serially on another independent Task when safe; otherwise preserve the exact checkpoint and retry on the next ordinary coordinator pass.

Periodic catch-up provides a fallback opportunity, not a hard maximum recovery latency: the next tick itself may be delayed or missed, and liveness also requires the Goal to remain enabled, Launcher/MAYAK to be available, permissions to be valid and resources to become available.

## NOT_CONFIGURED versus UNKNOWN

These states must not be conflated:

- **NOT_CONFIGURED** — an authoritative successful Goal registry read explicitly finds no `goal-memory-mcp` Goal/lane, or returns it disabled with no active schedule. That is the right classification for the older §33.2 observation at its historical timestamp.
- **UNKNOWN** — registry read fails/is stale/conflicting; the source does not expose a specific integration; the callback/adapter lies outside the inspected source boundary; or delivery/authorization cannot be proven from available receipts.
- **Current Goal schedule** — neither NOT_CONFIGURED nor UNKNOWN at the observation time: the live registry returned enabled/active, 20-minute cadence, lane `main`, device `desktop`, and a next launch.
- **Host→Launcher callback** — UNKNOWN. GM-0008's inspected DevCoveer bridge and callable surface did not expose a Goal Memory-specific task-transition callback; a separate external adapter was not inspected. Inactive notification subscriptions do not settle this question.
- **Overlap atomicity / dispatch fencing** — UNKNOWN until source-backed implementation and concurrency/fault tests prove it.
- **Exact future device authorization, uninterrupted cadence, productive throughput** — UNKNOWN beyond the read-only point-in-time observations.

Do not rewrite historical §33.2 evidence. The current contract corrects its present-tense interpretation while preserving the original timestamped observation.

## Acceptance matrix and ownership

The lifecycle model's G432–G438 remain acceptance requirements, not passed tests:

| Gate | Evidence still required | Existing owner |
|---|---|---|
| G432 recurring Goal wake-up | Goal-set/config receipt, status, exact next launch, matching started report; window `done` does not stop Goal | GM-0408, GM-0505, GM-0513 |
| G433 child dispatch | Committed Task revision, independent READY state, role claim, exact MAYAK device, stable request ID, one job and matching started report | GM-0407, GM-0409, GM-0512 |
| G434 lost callback | Next coordinator finds the same READY Task and dispatches/reconciles the same logical identity without duplicate | GM-0409, GM-0512 |
| G435 overlapping coordinators | Atomic claim/dispatch intent, one execution, losing coordinator observes winner | GM-0210, GM-0409, GM-0501 |
| G436 ambiguous delivery | Distinguish all native statuses; reconcile `needs_review`; retry only proven not-sent; no duplicate delivered job | GM-0409, GM-0501, GM-0512 |
| G437 device/resource unavailable | Preserve READY state and exact blocker; no fallback device/drop; resume same revision after recovery | GM-0407, GM-0505, GM-0512 |
| G438 productive throughput | Measured schedule lag, READY age, delivered→started latency, durable productive checkpoints, accepted work units, role concurrency and missed ticks | GM-0505, GM-0506 |

Additional task identity/checkpoint semantics are already owned by GM-0105, GM-0210 and GM-0404; deterministic task selection is GM-0413. The inspected event-notification telemetry is not sufficient to create a new callback-infrastructure task; actual Host callback absence/presence and runtime acceptance are already explicitly owned by GM-0407/0409/0512. **No new task ID is necessary.** Keep those tasks OPEN until their independent implementation/live acceptance succeeds.

## Simplicity review

| Element | Concrete gap | Existing mechanism reused | Decision |
|---|---|---|---|
| Recurring coordinator | A serial path must progress even when callback is absent | Existing persistent Goal lane and canonical Task Register | Required; no new scheduler/timer |
| Child dispatch | Optional acceleration for independent READY work | Native `chatgpt_start`, existing Task revision/role-claim path | Reuse only after atomic-claim and callback gates pass |
| Retry/reconciliation | Lost/ambiguous delivery must not duplicate a child | Native Launcher request ID, job status, reconcile and proven-not-sent retry | Reuse; no retry controller or duplicate job store |
| Recovery | Missed callback must not strand READY work | Next recurring coordinator pass plus Task Register/checkpoints | Required catch-up; no event broker/queue |
| Overlap safety | Two coordinators can see the same READY Task | Existing transactional Task revision/role claims | Keep serial until proven; no lease/lock service |
| Device targeting | Wrong/unauthorized device must not execute a child | Exact owner-approved native device ID and read-only device status | Use `desktop` only while current approved config remains so; no fallback |

## Verification boundary

- **Design acceptance:** source crosswalk, live Goal/device readbacks and the explicit status/ownership distinctions above were reviewed against the current main checkpoint and accepted GM-0008/0100/0105 contracts.
- **No executable code changed:** no unit/contract/fault/load test applies to this design-only task. No child `chatgpt_start` was invoked; no Host callback was configured; no concurrency experiment was run.
- **Not proven:** callback deployment, Goal Memory database atomic claim/dispatch integration, overlap safety, missed-tick recovery under failure, sustained throughput, target deployment, PostgreSQL/Kaggle behavior and end-to-end child execution.
- **Next task:** GM-0110 (P0 architecture decision review) becomes eligible after this task is accepted; membership/bootstrap analyses GM-0525/0526 and their implementation dependency GM-0524 remain OPEN. The persistent Goal remains active; this task acceptance does not complete it.

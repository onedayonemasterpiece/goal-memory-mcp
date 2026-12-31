# MC-2026-003 — RKB-INT-001: runtime failure misclassified and integration work lost in orchestration churn

**Case type:** cross-project management / execution-control failure  
**Evidence window:** 2026-12-30 to 2026-12-31 UTC  
**Affected project:** onedayonemasterpiece/rkb-comment  
**Learning repository:** onedayonemasterpiece/goal-memory-mcp  
**Status:** analysis and preventive documentation published; Main /43 remains RUNNING at the latest verified status read and has not been accepted by this case record.  
**Primary task:** [RKB-INT-001](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/docs/operations/tasks/RKB-INT-001-single-runtime-main-dataset-cli-convergence.md)

## Executive summary

RKB-INT-001 is a legitimate complex product outcome: one integrated Main runtime must preserve the monitor/checkpoint loop while using the latest read-only Dataset/PostgreSQL evidence through the shared RKB CLI and native OpenCode tool in the same model turn, returning real passages, source IDs, printed-page locators and provenance. The task accumulated a long series of attempts and coordination events because the implementation scope combined component assembly, runtime diagnosis, remediation and final product acceptance, while the lifecycle instructions used the same word BLOCKED for two different dimensions.

The decisive management error was not simply that the task was “large.” It was that a correctable internal runtime failure was converted into a task-level BLOCKED state. The task selector then treated that state as non-dispatchable and stopped the product investigation, even though the exact correlated receipt showed that the native tool had invoked the CLI and the CLI had returned a concrete TimeoutError. Subsequent work spent disproportionate effort on claims, handoffs, stale context, route reconciliation and repeated scope setup. Some source/test progress was achieved, but it was not consistently converted into the next exact runtime readback.

The correct response is an outcome-preserving parent task with evidence-gated stages: read the already-running Main operation to terminal; only if that exact run proves a remaining internal defect, create one narrowly scoped fix; then use the same-run result as acceptance if it passes, otherwise one genuinely changed Main run and exact readback. Do not pre-create speculative repair tickets or repeat components already proven present.

## Product outcome and invariants

The unchanged RKB-INT-001 acceptance target is one integrated runtime on Main kernel 154177798, not a second PG-Lab product or another data plane:

- The latest attached Dataset zigomaro/rkb-pg-checkpoints is mounted in Main and PostgreSQL is opened read-only.
- The existing shared RKB CLI performs the search; the existing native OpenCode rkb_search tool calls it in the same model turn.
- The model turn receives actual passage content plus source IDs, page/printed-page locators and provenance—not merely a successful tool invocation or an empty result.
- The monitor advances its normal work and produces a same-run checkpoint/outbox without losing existing resumable state.
- PostgreSQL/Dataset remain read-only; VK writes, secret disclosure, credential/ACL changes and unrelated provider requests remain outside this task.
- Gemini/Gemma live same-turn evidence is a separate FIOO-008 obligation. It must not be smuggled into INT-001 or used to hold the Main/OpenCode acceptance hostage.

## Evidence chronology

### 1. Distinct failures were treated as a single sprawling integration journey

Earlier Main attempts exposed different failure surfaces: /39 failed with a NameError involving checkpoint_integrity ordering; /40 reached a separate OpenCode HTTP 403 RegionError. These are not one root cause and should not be collapsed into a generic “integration broken” state. The later /42 run isolated a different result.

### 2. Main /42 proved that major components were already integrated

The exact /42 PG receipt (SHA-256 415d86e244085ba5c18626a2d1dba5688a83f6e33a05faa5ff8fed0cfd8a747c) records the latest Dataset mounted, PostgreSQL 17.11, read-only default enabled, TCP disabled, an 83-row read-only SQL inventory, and zero database/Dataset mutations.

The correlated native OpenCode receipt (SHA-256 b36c3b4e1826aeda3996a205fffea43e37be96d05557173868fd16934f64c2d1) records invocation c6f81730-4ef6-4973-ae57-024892510898 and an actual rkb_search tool call. The correlated CLI result was unavailable, error_type=TimeoutError, evidence=[]. Thus:
- the native tool had called the CLI;
- the CLI call returned a real timeout;
- the search produced no passage evidence;
- provider/model attribution was separately missing and did not erase the CLI invocation.

A metadata field such as providerCall.executed=false was incorrectly treated as if no CLI call had happened, despite the correlated CLI response frame. The right unit of truth was the exact invocation → CLI response correlation, not an isolated attribution field.

The internal fused_search deadline was 2.0 seconds. A separate timing clarification established that the plugin waited for a child CLI ready signal while the child loaded the BGE encoder. The overall ~32-second plugin wait therefore could not be equated with the 2-second search deadline. Only per-stage timing from the same request could localize the slow stage. This distinction had to be tested, not guessed.

### 3. A runtime timeout was converted into task-level BLOCKED

At approximately 20:17 UTC on 2026-12-30, a task claim classified RKB-INT-001 as BLOCKED because provider/model attribution was unavailable. At approximately 20:23 UTC, the task selector stated that BLOCKED was not dispatchable as READY and closed its source investigation without implementation. The exact CLI receipt was clarified later, around 20:49 UTC: the CLI had been invoked and returned TimeoutError; missing provider attribution did not negate that frame.

This was the central control failure. The project already defined task lifecycle BLOCKED as a concrete external/capability boundary, while another runtime-loop paragraph also used BLOCKED to mean “fix the proven failure.” The same token therefore represented both:
1. a task lifecycle status meaning the task cannot proceed because an external authority/capability boundary exists; and
2. a runtime diagnosis meaning the product has a proven failure that should be repaired.

The task selector applied the first meaning to an event described by the second. The timeout was internal, actionable product evidence; it was not evidence that the whole task had no executor, access or authorized route.

Sources: [task claim / BLOCKED classification](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798661832172669), [selector treating BLOCKED as non-dispatchable](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798662220784309), [exact invocation-versus-attribution correction](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798663749912799).

### 4. A useful diagnostic increment was accepted, but not mistaken for product acceptance

Attempt #9 added only the request-local stage_timings_ms pass-through to the existing embedded Main CLI path. It was a diagnostic change, not a search fix: approximately six production lines, preserving the existing 2.0-second timeout and search/transport behavior. The focused test reported 2 passed; an independent sponsor test also passed. The sponsor explicitly accepted this as a diagnostics source increment only, not as integrated-runtime acceptance. The task remained open.

Sources: [attempt #9 change result](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798674736175589), [sponsor acceptance boundary](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798675332298329).

### 5. Coordination overhead and stale context amplified the scope problem

The task history records repeated reservations and attempts, including handoff staging failures, unavailable base commits, a delivered/claimed job with no confirmed model start, and preserved workspaces with untracked artifacts. Some of these were genuine tool/capability or delivery boundaries; others were ordinary engineering failures that required a narrow correction. They should not have been collapsed into one task-wide blocker.

A task-selector review counted 21 task/result/acceptance events, nine no-progress window closeouts, and only one confirmed code/test increment at that point. It also exposed that a selector had read an old Slack root rather than the root named by the current Handoff and therefore missed a later #9 result in the active thread. A subsequent broad attempt again framed the task as bringing together Dataset, PostgreSQL, shared CLI and native OpenCode even though those seams were already present in /42; the owner corrected that scope.

The five-minute Slack heartbeat rule also created a takeover hazard. A missing or delayed Slack heartbeat is a reason to inspect the exact Launcher job, process scan, workspace writes, Git diff/digest and external operation—not proof by itself that the writer stopped. In the recorded attempt history, workspace evidence and untracked changes remained after stale-claim decisions. The safe response is to preserve the workspace and prevent overlapping writes until the old writer and side effect are demonstrably inactive or an explicit handoff occurs.

Sources: [task-selector review and no-progress count](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798675550860369), [parent continuation and current Main action](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798677130293029), [Main state correction to QUEUED/RUNNING](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798677318993739), [RUNNING heartbeat and no-duplicate instruction](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798677453391319), [Global Driver handoff / task remains IN_PROGRESS](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798677504146279).

### 6. The current Main /43 state is intentionally left unresolved

The existing candidate in handoff src_c4564d75bd084a8e02435924 is pinned to Notebook/release bytes of 413,740 bytes / SHA-256 f221cbbe8a1e2f5e521bac337b07748e96fdd173a716b01f17d3cbb3e551856b; the metadata SHA-256 is de298aec2a8ab3e1704556b12306fcc6c50aa87f8f8a6e66fd5a095f42a0a8ed; the embedded CLI SHA-256 is 9a03e8bb37c0b803533afc0ae29fa6437ee3cc030a94d52d8fa0b94b72d5ecd7. The two focused source/pin tests passed.

A current read-only official Kaggle CLI status query for project rkb-comment, profile zigomaro, kernel zigomaro/rkb-vk-comments-monitor returned exit 0 and KernelWorkerStatus.RUNNING. The exact provider run ID, request/push/operation receipt, source-SHA association, terminal outputs, stage timings and checkpoint were not correlated by that status query. This case record therefore **does not claim** /43 succeeded, failed or accepted the product. The required next action is to reconcile this same operation to terminal and read its exact run/output/timing/checkpoint evidence. No duplicate push/run/cancel/retry is justified while it remains active or uncorrelated.

## Root-cause analysis

### Primary cause: overloaded state semantics

Task lifecycle state and runtime health were modeled with the same BLOCKED token but had different meanings and transition rules. The task selector's correct rule—do not dispatch a task in lifecycle BLOCKED—became harmful because the runtime paragraph was allowed to write that same word for a correctable defect. The system lacked a mandatory statement that runtime errors are observations and do not automatically mutate task lifecycle.

### Structural cause: one parent packet contained several independent acceptance gates

RKB-INT-001 combined:
- attaching/qualifying the latest Dataset and opening PostgreSQL;
- confirming the shared CLI;
- registering and calling the native OpenCode tool;
- diagnosing startup versus query latency;
- fixing any measured timeout defect;
- proving actual same-turn passage/source/page/provenance;
- proving monitor/checkpoint continuity;
- running the changed Main version and reading back its output.

These are not all one indivisible implementation unit. Some were already evidenced in /42; some were diagnosis; some were conditional code repair; the rest were final runtime acceptance. A parent outcome is appropriate, but dispatching the whole list as one recurring implementation assignment repeatedly reintroduced already-completed setup.

### Contributing controls failures

1. **No enforced runtime/task-state boundary.** Runtime observations such as timeout, run error, failed test, empty evidence and missing attribution were allowed to drive task lifecycle without a proven external boundary.
2. **No evidence-gated decomposition.** The system did not require a terminal readback of the active run before it reissued a broad “converge components” task.
3. **Stale coordination pointer.** A hard-coded Slack root outlived the active-thread migration; the Handoff had the current root, but the selector did not consistently use it.
4. **Heartbeat treated as a stale-writer test.** A five-minute signal was used too close to an ownership expiry rule without enough weight on exact workspace/process/tool activity.
5. **Status/coordination work displaced the product discriminator.** Multiple closeouts, claims and handoffs were counted as management progress even when the exact terminal runtime output was still the only decision-changing evidence.
6. **Evidence layers were not consistently separated.** A source edit, passing local test, Kaggle push, RUNNING, terminal run, artifact readback, same-turn passages and accepted checkpoint are distinct stages. A receipt at one layer was sometimes used to imply another.

## Correct decision model

### 1. Keep task lifecycle and runtime classification as separate axes

| Axis | Allowed meanings | Rule |
|---|---|---|
| Task lifecycle | Existing task statuses such as READY, DISPATCHED, IN_PROGRESS, VERIFY, BLOCKED, DONE, NO_CHANGE | BLOCKED means a concrete external authority/capability/permission boundary prevents the next required action after supported routes are checked. |
| Runtime condition | ACTIVE/UNKNOWN, RUN-READY, REPAIR_REQUIRED | Describes the exact target run/product; never write it into the task-status field. |

A runtime TimeoutError, internal CLI exception, Kaggle ERROR, failed test, empty search evidence or missing provider attribution is a diagnostic observation. Preserve an actionable task state, localize the failing stage and choose the smallest safe next action. Use task BLOCKED only for an actual external boundary with no supported safe route. An implementation failure is not an owner decision.

### 2. Use evidence gates, not one broad implementation dispatch

- **Gate A — exact run readback:** let the already-running Main operation reach terminal. Correlate request/push/operation/run ID, Notebook/source SHA, terminal status, raw outputs/logs, same-turn CLI/OpenCode invocation, per-stage timings and checkpoint. Distinguish child readiness/BGE initialization from the internal 2.0-second fused_search deadline. The current child is [RKB-INT-002](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/docs/operations/tasks/RKB-INT-002-main-run-terminal-readback-and-timeout-localization.md).
- **Gate B — measured repair, only if needed:** if Gate A proves one remaining internal defect, create one implementation child for that failure only: one falsifiable hypothesis, one main artifact, one regression and one acceptance condition. Preserve the 2.0-second timeout unless exact timings justify changing it. If Gate A passes, record NO_CHANGE for further repair. Do not create a speculative ticket.
- **Gate C — one-runtime acceptance:** the Gate A same-run readback is already acceptance if it satisfies the existing matrix. Otherwise, after the one measured fix and focused test, run one genuinely changed Main version and read back that exact version. Do not create a separate acceptance ticket without an independent deliverable. Gemini/Gemma same-turn proof remains separate under FIOO-008.

### 3. Preserve existing components and ownership

Before creating a task, inspect the exact current baseline and acceptance evidence. Do not reassemble a Dataset/PG/CLI/OpenCode seam already proven present. A missing piece must be tied to a current receipt, not inferred from an old task title. Keep one writer for a shared file/kernel; the Global Driver remains responsible for product integration/acceptance while the task selector manages the task graph/dispatch within its stated scope. A task claim does not itself transfer a role or Main kernel ownership.

### 4. Reconcile writer ownership from multiple evidence sources

A Slack heartbeat at or below five minutes is positive liveness evidence. An older heartbeat triggers reconciliation, not automatic takeover. Inspect the exact Launcher/chat, tool/process operation, workspace process scan, recent file writes/mtimes, Git diff/digest and external action. If any workspace/tool activity is fresh or ownership is uncertain, preserve the incumbent worktree and do disjoint work; take over only after the previous writer is proven inactive/released and the external side effect is terminal or safely reconciled.

### 5. Use one canonical current-context pointer

The task registry and selected packet are read from canonical main; the first CURRENT OVERRIDE in the Handoff identifies the active Slack coordination root. Historical roots are archives, not substitutes for that pointer. Preserve exact links to earlier evidence, but do not use a stale root to infer current ownership or miss a newer result.

### 6. Count outcomes, not coordination activity

A heartbeat, claim, status update, task window, opened chat, staged handoff or local green test is not a product milestone. Progress must identify the exact acceptance gate advanced and its evidence. Keep source/test, remote push, provider run, terminal output, same-turn evidence, checkpoint and sponsor acceptance distinct. A “no change” decision is valid when the exact evidence proves the outcome already holds or no repair is warranted.

## Corrective controls added to RKB instructions

The following changes were published on RKB Comments default main on 2026-12-31:

- AGENTS.md: resolves the active Slack root from the first CURRENT Handoff override; distinguishes task lifecycle BLOCKED from runtime failures; treats a stale heartbeat as a reconciliation trigger rather than proof of a dead writer.
- docs/operations/WINDOW_LIFECYCLE_AND_EXECUTION_RELIABILITY.md: renames the runtime failure classification to REPAIR_REQUIRED and states explicitly that runtime classifications do not change task lifecycle.
- docs/operations/IMPLEMENTATION_TASKS.md: keeps RKB-INT-001 as the parent outcome and registers only the evidence/readback child RKB-INT-002; code repair remains conditional on measured evidence.
- docs/operations/tasks/RKB-INT-001-single-runtime-main-dataset-cli-convergence.md: adds a current decomposition override without deleting prior attempts/history.
- docs/operations/tasks/RKB-INT-002-main-run-terminal-readback-and-timeout-localization.md: records the exact existing Main operation, baseline receipts, scope, non-goals and terminal readback acceptance.

These are documentation/instruction changes only. They do not change RKB code, Notebook, runtime, task scheduler, Launcher settings, provider, Dataset, PostgreSQL, VK or credentials.

## Reusable lessons for Goal Memory

1. Store the facts and the failed management decision as a durable case, rather than only adding a new rule to a prompt.
2. Require the recurring Goal window to consult the case index only when the work matches the failure domain; do not reread every case on every task.
3. Treat case material as historical and advisory. The canonical task register, owner instructions, exact live receipts and access controls remain authoritative.
4. Include deterministic instruction/contract tests for the decision boundary: internal runtime failure remains actionable; only explicit owner-only permission/decision becomes BLOCKED_OWNER. The linked regression baseline is the existing GM-0501 task in [IMPLEMENTATION_TASK_REGISTER.md](../IMPLEMENTATION_TASK_REGISTER.md).
5. Do not create a new runtime table, MCP tool, queue, scheduler, lease or second task registry merely to remember these cases. The case library is a small, version-controlled documentation index; existing Problem/Incident/Task lifecycles continue to own their respective records.

## Owner-requested Task history follow-up (2026-12-31)

After this case was documented, the owner identified a product-design requirement prompted by the continuity failure: keep a complex Task readable as (a) its current постановка, (b) prior versions of that постановка, and (c) an append-only sequence of investigation findings and corrections that survives new scheduled windows. The owner specifically proposed comments that are not edited in place; a correction should be another comment.

This is a design input and linked work, not an assertion that the architecture or runtime already implements Task comments.

The current Goal Memory design already specifies immutable Task revisions in work_item_revisions. Earlier постановка should therefore be preserved through that existing revision model, not through a duplicate version table. The current canonical mapping does not explicitly define a Task-scoped discussion stream. Attempts, checkpoints, domain_events and Memory have different contracts and should not be treated as interchangeable comment histories.

The bounded analysis is GM-0576, with the source-pinned artifact docs/research/task-brief-history-and-append-only-discussion-analysis.md. GM-0577 owns the normative architecture decision; GM-0578 owns conditional implementation only if a real gap is confirmed. Existing regression owners GM-0501, GM-0505 and GM-0518 should be extended rather than creating a second test register. No new Task store, case registry, scheduler, queue, comment service or event ledger is presumed.

This addendum does not change the case chronology or previously recorded evidence. It records the owner's subsequent design requirement and the linked follow-up work.

## Evidence references

- [RKB current lifecycle / execution reliability contract](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/docs/operations/WINDOW_LIFECYCLE_AND_EXECUTION_RELIABILITY.md)
- [RKB current repository instructions](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/AGENTS.md)
- [RKB canonical task registry](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/docs/operations/IMPLEMENTATION_TASKS.md)
- [RKB parent task packet](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/docs/operations/tasks/RKB-INT-001-single-runtime-main-dataset-cli-convergence.md)
- [RKB-INT-002 readback packet](https://github.com/onedayonemasterpiece/rkb-comment/blob/main/docs/operations/tasks/RKB-INT-002-main-run-terminal-readback-and-timeout-localization.md)
- Slack [BLOCKED claim](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798661832172669), [selector closeout](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798662220784309), [invocation correction](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798663749912799), [attempt #9](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798674736175589), [diagnostic-only sponsor acceptance](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798675332298329), [no-progress selector review](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798675550860369), [current Main operation and handoff](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798677504146279).

## Explicit non-claims

- This case does not claim that the /43 Main run reached terminal or met product acceptance; the latest verified status read is RUNNING and exact run/output/checkpoint correlation is UNKNOWN.
- It does not claim the root cause of the /42 timeout is proven. The diagnostic timing pass-through is not itself a fix.
- It does not claim a provider/model attribution defect caused the CLI timeout; those are separate evidence paths.
- It does not claim Goal Memory's production runtime already consumes the case library. Its preventive use is currently enforced through repository instructions, the task-window contract and the existing regression-test backlog, not a new database/tool API.
- It does not authorize rerunning Main, widening the timeout, retrying providers, mutating Dataset/PostgreSQL/VK, reading secrets or changing credentials/ACLs.

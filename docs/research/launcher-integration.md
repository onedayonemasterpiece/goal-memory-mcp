# Task Launcher and recurring-goal integration audit (GM-0008)

**Observed:** 2026-12-29 (all timestamps below are UTC)
**Task:** GM-0008, P0, bounded read-only integration audit
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`, branch `main`
**Canonical source checkpoint:** `213abc1b6537ea26e4324260fbd31c64182cec55`
**Launcher window:** `c79b5307-c0b1-4073-9b30-1457c92fb772`
**Scope:** inspect the currently exposed Task Launcher contract and current Goal/device/job readbacks. No Launcher/host implementation, callback, subscription, recurring Goal or target configuration was changed by this audit.

## 1. Current recurring Goal — observed live state

A current `chatgpt_goal_status()` read returned an active Goal entry:

| Field | Observed value |
|---|---|
| `goal_id` | `goal-memory-mcp` |
| `enabled` / `state` | `true` / `active` |
| `interval_minutes` | `20` |
| `device_id` | `desktop` |
| lane | `main` |
| lane name | `Goal Memory MCP — architecture to working product` |
| `run_count` | `6` |
| latest lane job | `c79b5307-c0b1-4073-9b30-1457c92fb772` |
| latest lane start | `2026-12-29T02:06:34.294Z` |
| next scheduled launch | `2026-12-29T02:26:34.294Z` |
| `last_enqueue_error` | `null` |
| Goal completion | not completed; `done_at=null` |

This corrects the older snapshot in lifecycle-model §33.2 that said no Goal Memory lane was configured. It is an observation of the current Launcher registry, not proof that all recurring launches execute on time or that the product's task store/claims are wired into the lane.

## 2. Device readback

A current `chatgpt_device_status()` read returned:

- Device ID: `desktop`; display name: `Маяк`.
- `online=true`; last seen `2026-12-29T02:08:19.946Z`.
- Runtime integrity: `ok`; commands enabled.
- Manifest version: `0.4.0`.
- Installed revision and active revision both equal `5b23ade19170a9890718ba282dbe5adbb5d03910`.
- Updater state: `current`.

This verifies that the registered desktop device was online and internally consistent at the observation time. It does not by itself prove the host has authorized every future action, that a task-specific claim exists, or that a child-dispatch callback is connected. No fallback device was used or tested.

## 3. Exposed Launcher contracts

The following contracts were present in the callable Task Launcher tool surface during this audit. These are connector/tool contracts; they are not source-code proof of the Goal Memory host adapter.

| Surface | Exposed behavior relevant to Goal Memory |
|---|---|
| `chatgpt_goal_set` | Accepts a generic `goal_prompt`, `interval_minutes`, `enabled`, optional `device_id` and one or more lanes (`id`, optional `name`, optional `initial_chat_url`). Registering a goal starts a new ChatGPT chat for each configured lane and repeats the lane at its interval until `goal_done=true` is reported. |
| `chatgpt_goal_status` | Reads the durable Goal registry, lane state, next scheduled launch and latest job IDs. An omitted `goal_id` enumerates goals. |
| `chatgpt_start` | Starts a new chat. It accepts a stable `request_id` for idempotent retry/reconciliation after a lost response and returns a Launcher `job_id`. |
| `chatgpt_continue` | Continues a known chat. At most five confirmed continuations are delivered to one chat; when the count is five or unknown, the launcher rolls over to a new chat and returns the successor identity. An in-flight/uncertain delivery blocks another continuation. A repeated `request_id` is idempotent. |
| `chatgpt_task_status` | Distinguishes delivery/transport states (`queued`, `claimed`, `sent`, `read`, `opened`, `blocked`, `expired`, `needs_review`, `failed`) from model execution state and exposes the associated chat and job identity. A sent message is not proof of `started` or productive completion. |
| `chatgpt_report` | Records a model-side `started`, `progress`, `done`, `failed` or `blocked` report against the exact Launcher job ID. For persistent goals, `goal_done=true` is the signal that closes the whole lane; ordinary window `done` does not. |
| `chatgpt_reconcile` | Read-only reconciliation for ambiguous or unconfirmed jobs. It inspects the original job and never submits a new chat. It does not treat an incomplete/unreadable answer as proof that the original delivery is complete. |
| `chatgpt_retry` | Retries only a job proven not sent (`blocked`, `expired` or `failed`), using the stored prompt and original reference. It refuses to blindly retry `needs_review` or an already model-confirmed operation. |
| `chatgpt_coordination_set` | Emits coordination reminders when configured agents are idle. Its contract explicitly says it never starts agents; it is not a task-child dispatcher or a substitute for the recurring Goal lane. |

The supported continuation and retry rules protect the transport from obvious duplicate submissions when the same request identity is reused. They do not prove that two different coordinator decisions share one atomic task-claim/dispatch transaction.

## 4. Live execution receipts — useful serial progress

Two consecutive window receipts establish a narrow but useful example:

1. Previous window job `e8f828bd-4b0e-4d52-a819-347c546bc4b2` (GM-0007) has Launcher transport `sent`, `model_status=done` and `execution=done`. Its recorded result accepted the source-backed Dataset/PG recovery audit, updated the register and Worklog, and merged the work to canonical `main` at `213abc1b6537ea26e4324260fbd31c64182cec55`.
2. Current window job `c79b5307-c0b1-4073-9b30-1457c92fb772` has transport `sent`, `model_status=started` and `execution=started`; the Launcher returned chat `6b3315d6-d698-83eb-b500-da03e002b861`, device `desktop`, continuation count `0`.

This is evidence that the current recurring lane has advanced from one productive window to the next without requiring a child callback. It is not a sustained schedule/throughput test, a proof of exactly-once execution, or evidence that every scheduled tick will produce an accepted work unit.

## 5. Stable lane identity versus role identity

The persistent Goal and lane expose stable identifiers (`goal_id` and lane `id`) and a human-readable lane name. The lane contract does **not** expose an authoritative role ID, capability/permission set, task claim, preferred worktree, branch/HEAD, or task revision. Therefore `main` is a stable execution-lane identity, not proof of the product's role-bound claim/worktree identity. The distinction remains assigned to existing tasks GM-0210, GM-0406, GM-0100 and GM-0106.

## 6. Overlap, callback and event boundary

**Recurring schedule:** the live registry reports one enabled lane, 20-minute cadence, latest job and next launch. The previous job reached terminal `done` before this window started. This demonstrates one sequential handoff, but it does not demonstrate how the Launcher serializes two long-running/overlapping instances, how concurrent coordinators fence writes, or whether the underlying task claim is atomic. No overlap/concurrency test was performed.

**Child dispatch:** `chatgpt_start` is available as a generic Launcher action, but the currently exposed surface contains no Goal Memory-specific operation that binds a committed Task transition to an automatic child `chatgpt_start`. `chatgpt_coordination_set` is reminder-only.

**Installed DevCoveer bridge source check:** the trusted host inventory for project `codex-devcoveer-mcp` exposed runtime root `runtime` and runtime file alias `bridge`. Its installed manifest reported version `3.39.0-native-thread-links`, 27 tools, and bridge SHA-256 `3ee12b5efc07b1e92d37ca929f23dda69269a8513d9bb7b7511ab40d5e8d7458`; the registered root file `runtime/codex-chatgpt-bridge.py` independently read back the same SHA, size 311,568 bytes and 6,179 lines. The exact manifest includes `start_task`/`continue_task` for the DevCoveer Codex/OpenCode execution path, but no `chatgpt_start`, `chatgpt_goal_set`, Task Launcher or callback tool. The complete installed bridge file was read in six bounded ranges; no occurrence of `chatgpt_start`, `chatgpt_goal_set`, `mcp__Chatgpt_task_lancher`, “Task Launcher”, “task launcher”, `webhook` or `callback` was found.

The repository source pin is DevCoveer `main` `45ad3a365d761ea81b154cb9a812774ec93b6ae9`. Its `runtime/public_mcp_server.py` blob `114997319a8c3e424ca4530711e5001542904395` loads `codex-chatgpt-bridge.py` from the external `DEVCOVEER_BRIDGE_RUNTIME` path (default `/home/dev/.local/libexec/openai-codex-mcp`); `runtime/direct_ops2_host.py` blob `deb7eb07ff739969b450fe1d876da0a4944ab07f` contains generic host actions but no Launcher callback; `runtime/direct_ops2.py` blob `be4c051425b6b7d0910bc032e74147827d7b456d` exposes generic `job_start` and direct host/project operations, not a ChatGPT Task Launcher call. The checked-in historical bridge blob `0f37bdd7db5730c86f05e48de85a48aeca572e2d` defines `start_task`/`continue_task` as **Codex** tasks, not the ChatGPT Task Launcher API. The dirty local DevCoveer checkout was not modified or used as the source of this finding.

**Boundary:** this proves the specific installed DevCoveer MCP bridge does not expose or implement the inspected Task Launcher callback path at the readback time. It does not rule out a separate external service/adapter outside this registered bridge and checked-in source set. The actual Goal Memory Host→Launcher callback and its transactional boundary therefore remain **UNKNOWN**; no presence or absence is inferred for an uninspected external integration.

**Event telemetry:** the status response showed all returned event-subscription records inactive, `outbox.pending=0`, and `events_without_subscriber=12549`. These fields describe Launcher event-notification/subscriber delivery. They do not identify the producer-side Host→Launcher task-dispatch callback and are not sufficient to conclude that such a callback is absent.

## 7. Acceptance boundary and task disposition

| Claim | Evidence level |
|---|---|
| A recurring Goal lane is registered and active | **LIVE REGISTRY VERIFIED** at the observation time |
| Its configured cadence and target device ID are known | **LIVE REGISTRY VERIFIED**: 20 minutes, `desktop` |
| The registered device was online and runtime-integrity OK | **LIVE DEVICE READBACK VERIFIED** at the observation time |
| At least one prior scheduled window made useful work and a successor window started | **TWO-WINDOW RECEIPT EXAMPLE VERIFIED** |
| Every tick runs one microtask; no missed ticks under load | **UNKNOWN / NOT LOAD-TESTED** |
| Overlapping coordinator windows are fenced against duplicate task claims | **UNKNOWN / NOT TESTED** |
| Committed Goal Memory task events call a deployed Host→Launcher child callback | **UNKNOWN / NOT SOURCE-OR-RECEIPT-VERIFIED** |
| Lane identity is an authoritative role/worktree claim | **NOT PROVIDED BY THE OBSERVED LANE CONTRACT** |
| Product throughput/effective role concurrency | **UNKNOWN / NOT MEASURED** |

**No code test applies:** this is a read-only connector/runtime contract audit. No unit, contract, fault-injection, source-code or load test was run in this window. No Kaggle, PostgreSQL, BGE, runtime deployment, or real child-dispatch operation was invoked.

**Automatic task-discovery disposition — no new task ID:**

- Serial execution policy and overlap semantics are already covered by GM-0100 and GM-0106; live serial progress acceptance by GM-0505.
- Role/claim/worktree mapping is already covered by GM-0210 and GM-0406.
- Optional child adapter and its request-identity/idempotency test are already covered by GM-0407 and GM-0409; live callback acceptance is GM-0512.
- Generic recurring Goal prompt/setup and owner activation are already covered by GM-0408 and GM-0513.
- No separate actionable finding falls outside these scopes. Do not add a scheduler, timer, broker, queue, lease, lock manager, second Launcher or fallback device.

**Next task:** GM-0009 (P0 READY), canonical Goal/Task/Incident/Problem/Hypothesis/owner-requirement store discovery. Keep GM-0014 and the overall product goal OPEN/incomplete; all live callback, overlap, persistence, deployment, Kaggle and manual ChatGPT connection gates remain separate.

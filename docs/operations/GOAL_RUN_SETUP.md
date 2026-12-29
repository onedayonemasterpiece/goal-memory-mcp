# Recurring Goal setup and operations

## Purpose and ownership

Use the existing ChatGPT Task Launcher persistent Goal lane as the recurring coordinator wake-up. Each run must do useful serial work itself: bootstrap, reconcile, execute one bounded microtask, verify and checkpoint. The Goal lane is not the task backlog, and this repository must not create another scheduler, timer, queue, broker, lease service or Launcher.

The canonical task register remains the single backlog until the product's runtime Task Register is implemented and accepted. The next recurring window is the catch-up path if optional child dispatch or a callback is unavailable. Do not make serial progress depend on child dispatch.

## 1. Prepare the owner-specific prompt

1. Copy [GOAL_RUN_PROMPT.md](GOAL_RUN_PROMPT.md).
2. Replace every bracketed placeholder with the exact product outcome, canonical repository, DevCoveer project hint and task-register path. Include measurable completion criteria and required live-evidence boundaries in the outcome statement.
3. Keep the text generic: do not hardcode a project-specific queue, role registry, secondary scheduler or fallback device. The Launcher inserts `goal_prompt` unchanged; placeholders are not substituted by the service.
4. Choose one stable `goal_id` and one coordinator lane (normally `main`). A lane ID is not a role identity.

## 2. Verify the target before configuring a new Goal

The owner must manually establish any required ChatGPT MCP connection after a suitable target deployment. This is a manual owner action; a prepared prompt, successful local tests or a registered Goal do not prove the MCP connection.

For a new Goal, inspect the exact device with `chatgpt_device_status(device_id=...)`. Verify its identity, `online`, current-session heartbeat, `commands_enabled`, `runtime_integrity` and installed/active revision. Confirm that the owner intends this exact device to receive the Goal. Do not infer approval from a display name, use a fallback device, or silently switch targets.

When target approval is not established, register/prepare the Goal disabled and leave activation to the owner. Do not disable or re-register an already active Goal merely to follow this setup example.

## 3. Register or update the persistent Goal

The native action is `chatgpt_goal_set`:

| Argument | Meaning |
|---|---|
| `goal_id` | Stable Goal identifier (maximum 40 characters). Reuse it to update the same Goal. |
| `goal_prompt` | Complete owner-specific plain-text prompt prepared from [GOAL_RUN_PROMPT.md](GOAL_RUN_PROMPT.md), maximum 28,000 characters. |
| `interval_minutes` | Owner-selected cadence, 1–1,440 minutes. This is configuration, not an SLA. |
| `enabled` | Whether the Goal is scheduled. Use false until the owner-approved target is verified for a new Goal. |
| `device_id` | Exact approved Launcher device ID; omit only when intentionally using the documented default. |
| `lanes` | One lane object per coordinator lane: stable `id`, optional display `name`, optional `initial_chat_url`. Keep one serial coordinator lane unless independent role claims and shared-resource permissions are proven. |

Example for a new Goal after target approval:

```json
{
  "goal_id": "[stable-goal-id]",
  "goal_prompt": "[the fully substituted contents of GOAL_RUN_PROMPT.md]",
  "interval_minutes": 20,
  "enabled": true,
  "device_id": "[exact-approved-device-id]",
  "lanes": [
    {
      "id": "main",
      "name": "[short coordinator lane name]"
    }
  ]
}
```

The example's 20-minute cadence is not universal; select the interval explicitly for the Goal. A call to `chatgpt_goal_set` starts a new chat for each configured lane and repeats that lane until it reports `goal_done=true`. Avoid duplicate calls after a timeout or lost response; reconcile the original job/request instead.

## 4. Verify the schedule and each execution

After registration/update, call `chatgpt_goal_status(goal_id=...)` and inspect:

- `enabled` and `state`;
- `interval_minutes`, `device_id` and lane IDs;
- lane run count, last job/start and next scheduled launch;
- `last_enqueue_error` and `done_at`.

For each launched window, use the exact returned Launcher `job_id` with `chatgpt_task_status(job_id=...)`. The job's transport status is separate from the model's execution report:

| Launcher state/evidence | Interpretation |
|---|---|
| `queued` / `claimed` | Delivery has not been confirmed. Preserve the job identity. |
| `sent` | Message delivery only; not proof that the model started. |
| `read` / `opened` | Not proof of execution or task progress. |
| Matching `chatgpt_report(status="started")` | The exact window began. |
| Matching `chatgpt_report(status="done")` | That window ended; the persistent Goal remains active unless `goal_done=true`. |
| `needs_review` or sent without a matching start | Reconcile the original job; never blindly create another chat. |
| Proven `blocked`, `expired` or `failed` before send | Use the native retry action on the same job according to its contract. |

A started/done report is not a completed product task. Require a canonical task checkpoint and acceptance evidence. Do not use `chatgpt_coordination_set` as a child dispatcher: it emits reminders only. Use `chatgpt_continue` only to continue the same task/conversation, not to create an independent task.

## 5. Pause, resume and troubleshoot

- **No upcoming launch:** read `chatgpt_goal_status` first. Distinguish an explicitly disabled/not-configured Goal from an unreadable or stale registry result (UNKNOWN). Do not assume a configuration write succeeded.
- **Device offline or unhealthy:** preserve the exact blocker and task checkpoint. Do not switch to another device without owner approval.
- **Job is `sent` but no matching `started` report:** reconcile the original job ID; do not submit a duplicate.
- **Job is `needs_review`:** reconcile the original job. Never blind-retry it.
- **A window reported done but produced no durable task output:** the window is not an accepted work unit. Resume/reconcile the same task from its last valid checkpoint.
- **Goal must be paused:** update the same Goal ID with `enabled=false`, then read status back. Resume by updating that same Goal ID with `enabled=true` only after the target is again verified and owner-authorized.

Record exact Goal/lane/job IDs, scheduled and actual timestamps, status/report, task/revision, changed paths, commit, test command/output, checkpoint, and all UNKNOWNs. Do not treat run counts or open chat counts as throughput.

## 6. Current repository observation (point-in-time, not a default)

Read-only checks during the 2026-12-29 GM-0408 window confirmed:

- Goal `goal-memory-mcp`: `enabled=true`, `state=active`, `interval_minutes=20`, `device_id=desktop`; one `main` lane; `run_count=34`; last job `08cf7125-1422-48f2-a47b-388bf17a7fda`; next launch `2026-12-29T11:53:22.621Z`.
- Device `desktop` (display name “Маяк”): online; current-session heartbeat; commands enabled; runtime integrity `ok`; installed and active revision `5b23ade19170a9890718ba282dbe5adbb5d03910`. Device readback timestamp: `2026-12-29T11:39:51.269Z`.

This verifies the registry/device observations at those read times only. It does not prove that every scheduled tick will start on time, that the Host→Launcher child callback exists, that overlapping writers are fenced, that a window will produce an accepted work unit, or that Goal Memory's MCP/PG/Kaggle runtime is deployed and connected.

## Related contracts

- [Execution-mode decision](../design/goal-execution-mode.md)
- [Schedule and dispatch contract](../design/dispatch-and-schedule-contract.md)
- [Task window execution contract](../TASK_WINDOW_CONTRACT.md)
- [Canonical task register](../IMPLEMENTATION_TASK_REGISTER.md)
- [Manual ChatGPT connection prerequisites](../research/chatgpt-connection-prerequisites.md)

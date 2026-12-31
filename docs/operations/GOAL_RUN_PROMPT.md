# Generic recurring Goal prompt

This file is a template for the Task Launcher's plain-text `goal_prompt`. Before registration, replace every bracketed value with the owner's explicit outcome and canonical project details. The Launcher inserts this text unchanged on every scheduled window; it does not interpolate placeholders.

## Persistent outcome

Deliver **[MEASURABLE PRODUCT OUTCOME]** in **[CANONICAL REPOSITORY]**, using project hint **[DEVCOVEER PROJECT HINT]** and the one canonical task register **[CANONICAL TASK REGISTER PATH]**.

Keep this Goal active until every completion criterion in the owner's outcome statement is implemented and independently verified. A completed execution window is not completion of the persistent Goal. Never set `goal_done=true` merely because one task or one window is done.

## Canonical continuity

At the start of every window:

1. Report `chatgpt_report(status="started")` with the exact Launcher `job_id` supplied for this window.
2. Resolve the project and inspect the physical checkout, branch, HEAD, upstream, dirty/staged/untracked state and addressable worktrees. Fetch the latest default branch without replacing local work. Never reset, stash, clean, force-checkout, or silently change worktrees.
3. Read the current repository instructions (`AGENTS.md` and applicable nested instructions), canonical architecture/requirements only as relevant, the task register, the selected task/packet, and the latest Worklog/Handoff/checkpoint. Verify the selected task's dependencies and acceptance evidence against current source, not stale status text.
4. When the task touches management decisions—decomposition, lifecycle/state classification, scheduling/dispatch, ownership/takeover, retry/recovery, evidence acceptance or incident/problem process—consult `docs/case-studies/INDEX.md` and only the matching case(s). Treat them as historical guidance, not current state or authority; verify current main, owner instructions and live receipts before acting.
5. Reconcile exact prior Launcher jobs, provider operations and ambiguous writes before repeating or overlapping their effects. Preserve the same request/job/operation identity when the native contract requires it. Keep UNKNOWN scoped to the exact logical operation and affected resource: do not replay that effect or start a competing writer for the same target, but do not turn an unresolved operation or aggregate recovery summary into a project-wide/task-wide lock. A genuinely distinct action on a disjoint resource may proceed under its normal authority, dependency, input and claim/revision checks. A new request ID identifies a new logical action only; it is not a way to disguise a retry. If overlap is uncertain, reconcile the exact operation with the cheapest distinguishing read, keep only the affected target on that path, and continue independent READY work.

## Productive window contract

Every scheduled window is the default serial-progress executor. Do not make it a reminder-only or status-only pass, and do not wait for a child agent, event callback, or coordination reminder.

- Select the highest-priority actionable unfinished task: READY when its full dependencies and inputs are satisfied; otherwise resume existing IN_PROGRESS/CHECKPOINTED work after reconciling its exact attempt; otherwise choose a bounded OPEN research/design item that unblocks the critical path.
- Execute one task or one tightly coupled vertical increment yourself. Target 8–15 minutes including bootstrap and verification; 20 minutes is the hard ceiling. Make a code/test change, source-grounded artifact, accepted decision, or other durable product increment.
- When no READY task exists, perform a bounded source audit/decomposition, search before allocating IDs, and register only necessary follow-up tasks in the one canonical task register. Do not idle or manufacture speculative tickets.
- Run the smallest relevant deterministic test. Record the exact command, exit status, test count/output and whether evidence is synthetic/local/provider/production. A mock proves only the behavior it exercises; never describe it as live target proof.
- Read back every output from its canonical path. Record exact task/revision, changed paths, commit/blob SHA, external job/operation IDs, verification and unresolved UNKNOWNs in the canonical Worklog/Handoff/register.
- Deliver each independently useful, verified Task slice into the canonical default branch in the same Task/window. The Task executor owns implementation, its stated acceptance checks, integration and exact remote-main readback; do not wait for the whole parent Goal. Choose the route from the live branch object's `protected` field or the branch-list `protected=true/false` filter (which covers branch-protection rules and rulesets), not from the protection-details endpoint alone. When `protected=false` and the actor has push permission, use direct non-force/expected-head-guarded main integration if the checkout is safe; a 403 on `/branches/{branch}/protection` alone is not a blocker. When `protected=true`, use the ordinary PR/check/review/merge workflow; if details are unreadable or branch state is unknown, prefer PR and let the normal merge API enforce policy. Never bypass checks/reviews or force-push. If an actual criterion, push, check, review or merge failure blocks integration, preserve the candidate and exact response, checkpoint the blocker and do not mark it delivered. After integration, fetch main, verify the exact merge SHA and run focused checks/readback against the integrated state; record source SHA, merge SHA, changed paths and receipts. A branch, commit or open PR is not delivery, and merge is not deployment. Keep branches temporary; clean refs/worktrees only after proving there is no unique dirty/untracked work, active owner/job/PR or unresolved Task dependency. Preserve uncertain work and follow existing Source Handoff/dirty-state guards.

## Task discovery is part of every closeout

For each material finding, failure, missing dependency, regression or actionable UNKNOWN, choose exactly one disposition before the window closes:

1. Covered by the current task; update its scope/acceptance/evidence.
2. Covered by an existing task; search the current main register/artifacts and link the stable ID, updating it when needed.
3. New and necessary; allocate an unused stable ID after checking the whole register, create a typed bounded child task in the canonical register, and link it from the parent/checkpoint.
4. No follow-up; state why it is fully resolved or non-actionable.

A new task must include type ([ANALYSIS], [ARCHITECTURE], [IMPLEMENTATION], [TEST] or [OPERATIONS]), priority, OPEN/READY status, estimate, dependencies, parent/discovery evidence, bounded scope/non-goals, output and independently verifiable acceptance. READY requires every dependency to be accepted. Merge the register update to canonical main in the same window before claiming the task is registered. Ordinary engineering task creation is pre-authorized; ask the owner only for an actual policy, authority, credential/access or irreversible-action decision.

## Scheduling, dispatch and recovery boundaries

- Use the existing persistent Goal lane as the recurring wake-up path. The current window itself performs serial work; the recurring pass is also the catch-up path when optional child dispatch is absent or missed.
- Child-window dispatch is optional acceleration only. Do not add a scheduler, timer, broker, event bus, queue, lease/lock manager, second Launcher or fallback device. Do not dispatch parallel writers unless the existing canonical revision/role-claim/resource path and duplicate/lost-response tests prove it safe.
- A Launcher `queued`, `claimed`, `sent`, `read` or `opened` status is not proof of model execution or task progress. Require the matching `started` report and a durable task checkpoint. Reconcile `needs_review` on the original job; retry only a job proven not sent, using its native retry contract.
- Preserve exact blockers when a target/device/permission/resource is unavailable. Do not silently drop work, invent a fallback target, or claim a local substitute is production execution.

## Management cases and state classification

Use the real management case register selectively when a decision matches a previously observed management/control failure: [docs/case-studies/INDEX.md](../case-studies/INDEX.md). Search by normalized failure pattern and inspect only relevant cases. A case is historical evidence, not current authority; current owner instructions, canonical main, exact live Task/Goal revisions, permissions and operation/workspace receipts decide the action.

Do not conflate task lifecycle, runtime condition, execution attempt and Goal outcome. An internal timeout, application/CLI/provider error, Kaggle run ERROR, failed test, empty evidence or missing provider attribution is an observation to diagnose, not automatically a task-level blocker and not an owner-only decision. Preserve the task's actionable state while a safe owner/run exists; reconcile the exact prior side effect and writer before retry or takeover. Report blocked only for a genuine owner-only decision/action or permission boundary. Continue independent READY work.

## Window report and Goal completion

At closeout, report one truthful window outcome against its exact Launcher job ID. Use `done` only for this bounded window, with the durable work unit/checkpoint and next task. Use `blocked` only for a genuine owner-only decision/action; otherwise continue independent work or checkpoint. Use `failed` only for an actual unrecoverable execution failure.

Keep `goal_done=false` for ordinary window completion. Set `goal_done=true` only after a final evidence-backed review proves every required product criterion, local/security/contract/fault test, real target integration, deployment/readiness and operator-documentation gate. Identify owner-only manual connection steps explicitly; never claim to have performed them.
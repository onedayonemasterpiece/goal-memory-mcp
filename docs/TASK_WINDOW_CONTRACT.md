# Task Window Execution Contract

**Applies to:** every Goal Memory & Coordination MCP research, design, implementation, review and verification window.  
**Canonical backlog:** [IMPLEMENTATION_TASK_REGISTER.md](IMPLEMENTATION_TASK_REGISTER.md).

## One window, one bounded outcome

A normal window has **8–15 minutes total**, including context reconstruction, and must finish within 20 minutes.

| Activity | Budget |
|---|---:|
| Read task, latest handoff and only required source refs | 2–4 min |
| Perform the bounded task | 4–9 min |
| Focused verification/readback | 1–3 min |
| Commit/checkpoint and update the register | 1–2 min |

The budget is a sizing rule, not a promise that all tasks take exactly that long.

## Required start sequence

1. Read the one assigned task and its dependency/acceptance section in the canonical register.
2. Resolve current `main` SHA and task status. Do not rely on an old prompt or stale status table.
3. Read the last accepted artifact/receipt and only the named source sections necessary for this task.
4. When the task touches management decisions—decomposition, lifecycle/state classification, scheduling/dispatch, ownership/takeover, retry/recovery, evidence acceptance or incident/problem process—consult docs/case-studies/INDEX.md and only the matching case(s). Treat them as historical guidance; reconcile current main, owner instructions and live receipts before acting.
5. Confirm the task is still READY, its inputs are current and no other window is writing the same file/target.
6. Record the task/attempt identity in its worklog or the task's checkpoint.

Do not re-read the entire architecture or working-memory history for every task.

## Required execution sequence

1. Stay inside the task's stated scope and non-goals.
2. Prefer one narrow research artifact, one decision, or one vertical code/test increment.
3. For code, run the smallest relevant test and record the exact command and outcome. For research/design, cite exact files, symbols, commits and line/source refs.
4. Read back the output from its canonical path. A successful write response alone is not enough.
5. Update the task status and evidence in the one canonical register.
6. Name the next READY task(s) and any new UNKNOWN as explicit follow-ups.

## Git publication and remote readback

For every Task whose deliverable changes the canonical repository (product source, tests, operator/design documentation, case index or task register), integration into canonical main is the normal delivery boundary, not an optional follow-up. The Task executor owns implementation, the Task's own acceptance checks, integration and post-merge readback. Merge each independently useful, accepted vertical slice in the same Task/window; do not retain completed work until the whole parent Goal is finished. If a change is too large to meet its criteria safely, decompose it into smaller independently accepted Tasks. Do not merge incomplete or failing work.

Choose the integration route from live branch-policy evidence, not from one ancillary endpoint. Read `GET /repos/{owner}/{repo}/branches/{branch}` or list branches with `protected=true/false`; GitHub's filter covers both branch-protection rules and rulesets ([list branches](https://docs.github.com/en/rest/branches/branches#list-branches), [get a branch](https://docs.github.com/en/rest/branches/branches#get-a-branch)). If the target is `protected=false` and the authenticated actor has `push=true` or collaborator permission `write`/`maintain`/`admin`, use the direct non-force/expected-head-guarded `main` integration route when the exact physical checkout is safe. A `403` from the separate `/branches/{branch}/protection` details endpoint alone is not proof of protection, lack of push permission or an owner-only blocker. That endpoint has a separate Administration-read permission requirement ([get branch protection](https://docs.github.com/en/rest/branches/branch-protection#get-branch-protection)); do not create PR ceremony solely because this details read failed. If the target is `protected=true`, use the existing PR/check/review workflow and the ordinary non-bypass merge operation. If policy details cannot be read, use the normal PR merge API as the enforcement boundary; GitHub must accept or reject the merge under the current rules. If branch policy cannot be established at all, prefer PR over an assumed direct push. Treat an actual push denial, failed required check/review, conflict or normal merge-API rejection as the concrete integration blocker. Preserve the candidate and exact response, do not mark the Task delivered/ACCEPTED, and continue unrelated work. Never bypass required checks/reviews, force-push, invent a sponsor or require a reviewer not specified by policy.

After integration, fetch/read the exact remote main ref and confirm it contains the intended merge. Run the relevant focused tests/readback against that merged state where practical. Record candidate/source SHA, merge SHA, changed paths and exact verification receipts in the existing Task checkpoint/Worklog. A candidate branch, local commit, successful push, open PR or merge response without remote readback is not proof of delivery. Merge is not deployment or production/runtime acceptance.

Feature branches are temporary Task workspaces, not parallel product baselines. Remove local/remote refs and physical worktrees only after proving their unique changes are integrated or explicitly disposed and there is no active PR/job/writer, dirty or untracked unique content, registered owner or unresolved Task dependency. Age, branch name, detached state or an empty PR list is not proof of disposability. Preserve uncertain work and every dirty/untracked byte; never reset, stash, clean, force-checkout or silently replace a checkout.

A Source Handoff is a detached worktree inside a shared Git repository. Do not create or switch to the destination branch inside that Handoff: a sibling linked worktree may already hold the same branch ref. Commit from the detached Handoff and use the existing trusted, non-force publication route. A retry after an ambiguous acknowledgement must reconcile the original Handoff/commit and exact base ancestry; the remote's normal fast-forward rule must remain in force. If the installed tool returns branch_exists for a branch owned by another worktree, preserve both workspaces, classify the publish operation as defective, and use only an already-authorized guarded publication route with exact source and remote-ref readback. Never switch/reset/clean the neighboring worktree, force-push, or create a replacement checkout.

## When the work does not fit

- Stop expanding scope before the 20-minute ceiling.
- Save the partial artifact to the canonical path and record the exact commit, changed paths, completed work units, remaining work and next action.
- Set `CHECKPOINTED`, not `ACCEPTED`, unless all acceptance criteria passed.
- Create a narrowly scoped child task for remaining work. Do not ask the owner to make an ordinary engineering decision that can be resolved by a bounded investigation.
- A successor starts from the checkpoint and must not repeat accepted steps.


## Automatic discovery and task creation — mandatory in every window

This obligation applies to analysis, architecture, implementation, testing, review and operational work. The owner has delegated routine internal decomposition: **do not wait for a reminder or ask permission to create ordinary engineering follow-up tasks.**

Before closing a window, inspect the material findings, failures, new dependencies and actionable UNKNOWNs produced during the work. Give each a disposition:

1. **Already covered:** link the existing task ID and update its evidence, scope, dependency or status when needed. Do not duplicate it. Reopen accepted work only if new evidence disproves acceptance or shows a regression.
2. **New necessary work:** search the current canonical `main` register and relevant artifacts by component, normalized problem, symptoms/root cause and expected outcome. If no task covers it, create a linked child/follow-up task in `docs/IMPLEMENTATION_TASK_REGISTER.md` in the same window, using the next unused stable `GM-XXXX` ID.
3. **No follow-up:** explicitly record why the current task fully resolves the finding or why it is non-actionable. An actionable UNKNOWN must become a bounded analysis task, not remain only prose.

Every new task entry must include a visible type (`[ANALYSIS]`, `[ARCHITECTURE]`, `[IMPLEMENTATION]`, `[TEST]`, `[OPERATIONS]` as applicable), priority, correct `OPEN`/`READY` status, estimate, dependencies, parent/discovery evidence, bounded scope/non-goals, concrete output and verifiable acceptance criteria. Link its ID from the parent closeout/checkpoint. Keep independent analysis, architecture, implementation and testing tasks separate only when their outputs/acceptance are genuinely distinct; do not generate speculative ticket piles.

Update the register and merge it to canonical `main` in the same window before claiming that follow-up work is registered. A branch/PR-only entry is not enough. A parent research task may be accepted for its own finding while linked implementation/test tasks remain OPEN/READY, but those follow-ups must remain visible and must never be implied complete. Do not ask the owner whether to create ordinary follow-up tasks; escalate only real owner-authority, product-policy, access/credential or irreversible-action decisions.

This is part of task closeout, not optional future work. A window is not fully closed while an actionable new requirement is left only in its report, handoff, UNKNOWN, TODO or commit message.

## Continuation and failure rules

- A window ending, timing out or disappearing does not complete or fail its logical task.
- Before any consequential external action, reconcile the exact prior request/job/operation identity. Never retry an UNKNOWN result with a new identity.
- Preserve the same preferred role worktree and dirty state; no automatic cleanup, reset or replacement checkout.
- Keep one writer for a shared file, branch, schema migration or external target. Parallelize across independent research files or disjoint work.
- Use `BLOCKED_OWNER` only for a specific owner-only decision/permission/manual action. Continue independent READY work.
- A memory note, heartbeat, status update or opened chat is not productive progress unless accompanied by an accepted work unit/checkpoint.

## Management cases and runtime/task-state separation

Consult the real management case register only when the current task overlaps its subject: [case index](case-studies/INDEX.md). Search by the current failure pattern and open only the relevant case. Case records are historical evidence, not a source of current task status, permissions, owner intent or live execution truth. Revalidate consequential decisions against current main, the current Goal/Task revisions and exact receipts.

Keep task lifecycle distinct from runtime/attempt observations. An internal timeout, application exception, tool/CLI/provider error, Kaggle run ERROR, failed test, empty result or missing attribution is evidence to diagnose; it is not automatically BLOCKED_OWNER. Preserve the Task's actionable state while a safe owner/run exists; retry or reopen only after reconciling the exact previous side effect and write target. Use BLOCKED_OWNER only for a specific owner-only decision, permission or manual action. Do not invent a new status to label runtime failure, and do not park unrelated READY work behind one blocked external action.

## What counts as complete

A task is `ACCEPTED` only when its acceptance criteria are satisfied and the evidence is addressable: exact commit/blob SHA or provider receipt, changed paths, test/readback result, unresolved UNKNOWNs and next READY tasks.

Do not conflate:
- scheduled coordinator tick;
- Launcher job creation;
- message delivery;
- executor `started`;
- durable checkpoint;
- accepted productive work unit;
- task completion;
- Goal achievement.

These are separate milestones and need separate evidence.

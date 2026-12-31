# Goal Memory MCP — repository instructions

Applies to every recurring Goal window, research/design/implementation task, review, test and delegated executor in this repository. The canonical backlog is `docs/IMPLEMENTATION_TASK_REGISTER.md`; the operational procedure is `docs/TASK_WINDOW_CONTRACT.md`.

## Automatic task discovery and registration — mandatory

The owner has delegated routine internal task decomposition. **Do not wait for a reminder, approval or “пинок” to create an internal task-register entry.** Creating and linking tasks in the repository's existing register is part of the current task's normal closeout, not a separate request.

Whenever analysis, implementation, testing, review or operational evidence reveals material work beyond the current task—such as a missing capability, required design decision, implementation gap, regression, necessary test, recovery/deployment step or actionable UNKNOWN—give it an explicit disposition before closing the current window:

1. Search the current `main` register and relevant packets/artifacts by component, normalized problem, symptoms, root-cause hypothesis and expected outcome.
2. If an existing task already covers it, update that task's scope/evidence/dependencies/status; do not make a duplicate. Reopen accepted work only when new evidence disproves acceptance or shows a regression.
3. If it is distinct, necessary work, create a linked child/follow-up task in `docs/IMPLEMENTATION_TASK_REGISTER.md` in the same window. Allocate an unused stable `GM-XXXX` ID after checking the full register. Do not leave actionable work only in a report, handoff, UNKNOWN, TODO or commit message.
4. Each entry must identify task type (use a title prefix such as `[ANALYSIS]`, `[ARCHITECTURE]`, `[IMPLEMENTATION]`, `[TEST]` or `[OPERATIONS]`), priority, status, estimate, dependencies, parent/discovery source, concrete deliverable, bounded scope/non-goals and independently verifiable acceptance criteria.
5. Link the new task ID from the parent task's closeout/checkpoint and record the evidence that caused it to be created. A research task may be accepted for its own completed finding while its linked implementation task remains OPEN/READY; never imply the follow-up is complete.
6. Set `READY` only when every required dependency is accepted and inputs are available; otherwise use `OPEN`. Use `BLOCKED_OWNER` only for an actual owner-only decision/permission/manual action, not an ordinary engineering unknown.
7. Update the canonical register and merge the change to `main` before claiming the task is registered or relying on it in the next window. A feature branch or PR alone is not the canonical backlog.

If no additional task is warranted, explicitly record why the current task fully resolves the finding or why the observation is non-actionable. Do not create speculative ticket piles: split only materially distinct, necessary deliverables. Analysis, architecture, implementation and testing are separate tasks when they have distinct outputs/acceptance; otherwise keep a focused test inside its implementation task.

This is an automatic responsibility. **Do not ask the owner whether to create an ordinary engineering follow-up task.** Ask only for genuine owner authority, product-policy, credential/access or irreversible-action decisions. Continue independent work when one item is blocked.

## General project safeguards

- Read the canonical register, task packet, this file and the task-window contract before acting; resolve current `main` and preserve dirty/untracked work.
- Keep one canonical backlog; do not create a second queue, registry, scheduler, lease or task database.
- Keep tasks bounded to one inspectable deliverable and one short window where practical. Create a child task when required work cannot fit; preserve an exact checkpoint and next action.
- Do not claim acceptance without the stated artifact/readback and source/test/receipt evidence. Distinguish local, synthetic, provider and production verification.
- Keep product-specific code in this repository. Reuse existing RKB/DevCoveer infrastructure only after source/interface verification; do not invent duplicate runtime components.

## Canonical main and branch lifecycle — mandatory

- Treat the current canonical `origin/main` as the continuously integrated product baseline, not merely the home of the task register. At the start of every Task/window, fetch the latest default branch and inspect its actual implementation before creating or continuing a task branch; the local tracking ref can be stale.
- The executor who owns a Task is responsible for taking its deliverable through the Task's own acceptance criteria and into canonical `main`. Do not add a routine sponsor, team-lead or separate reviewer stage. The Task's stated criteria and repository policy determine whether the result is ready to integrate.
- Merge each independently useful, completed and verified vertical slice in the same Task/window; do not wait for the whole parent Goal or accumulate finished work in long-lived feature branches. When a proposed change is too large to meet its criteria safely, decompose it into smaller independently accepted Tasks first. Incomplete or failing work is checkpointed, not merged just to satisfy a process rule.
- Use direct commit/push to `main` when the repository allows it and the exact checkout is safe. Use an existing PR workflow only when branch protection, required CI/review or repository policy requires it. Never bypass these requirements, force-push, or create a PR/extra reviewer merely for ceremony.
- After merge, read the exact remote `main` ref and confirm it contains the intended merge commit; run the relevant focused tests/readback against that merged state where practical. Record source SHA, merge SHA, changed paths and verification in the existing Task checkpoint/Worklog. A candidate branch, successful push, PR-open state or merge response without remote readback is not delivery evidence. Merge is not deployment or production acceptance.
- Keep feature branches as temporary Task workspaces. When integration is blocked by a failed criterion, conflict or repository-required check/review, preserve the candidate, record the exact blocker and next action, and leave the Task checkpointed/not accepted; continue unrelated work.
- Remove local/remote branch refs or physical worktrees only after proving their unique changes are integrated or explicitly disposed and there is no active PR/job/writer, dirty or untracked unique content, registered owner, or unresolved Task dependency. Age, branch name, detached state or an empty PR list is not proof of disposability. Preserve uncertain work; never reset, stash, clean, force-checkout or silently replace a checkout.
- Keep this lifecycle within the existing Goal/Task/attempt/checkpoint, Worklog, Git and DevCoveer mechanisms. Do not introduce a branch registry, cleanup service, lease, scheduler, queue, role or additional review process.


## Real management case library

Before making a material decision about task decomposition, task/runtime lifecycle, blocker classification, recurring-window scheduling, Launcher dispatch, ownership/takeover, retry/recovery, evidence acceptance or incident/problem management, consult docs/case-studies/INDEX.md and open only the case(s) matching the normalized problem, component and symptoms. Do not read every case for an unrelated task.

Use case records as historical lessons and decision checks, not as current operational truth or authority. Reconcile current canonical main, owner requirements, live Task/Goal revisions, exact Launcher/tool/provider/workspace receipts and permission boundaries before acting. A case never overrides current owner instructions, security/scope checks, access policy or verified live state.

When a material management/control failure has a supported chronology, causal analysis and reusable prevention, create/update its case in docs/case-studies/ and update INDEX.md in the same change. Record facts separately from interpretations, exact source links/IDs/hashes/timestamps where available, UNKNOWNs and non-claims. Link the case to relevant existing Task/Problem/Incident records; do not create a speculative task solely to store a lesson.

The case library is a version-controlled documentation index, **not** another backlog, queue, scheduler, lease or runtime database. Continue using the canonical implementation register for tasks and existing Goal Memory Problem/Incident lifecycles for operational records. No schema, MCP tool or service is implied by adding a case.


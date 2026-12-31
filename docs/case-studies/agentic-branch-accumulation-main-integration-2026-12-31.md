# Agentic branch accumulation and missing continuous integration into main

**Case ID:** MC-2026-004
**Evidence window:** 2026-12-31 UTC
**Project:** Goal Memory & Coordination MCP (onedayonemasterpiece/goal-memory-mcp)
**Purpose:** preserve the management failure pattern in which recurring agent windows leave independently useful work on numerous feature branches while the canonical product baseline remains behind.
**Disposition:** the process gap is confirmed in the current repository instructions and the observed branch/worktree inventory. The operating rule is corrected in the canonical instructions by this case's companion change. Historical branches still require individual evidence-based reconciliation under P0 Task GM-0580; no branch is merged or deleted by this case write-up.

## Product outcome

The canonical main branch must be the continuously integrated product baseline, not merely the authoritative task-register location. A successor agent should be able to continue from current main and find the completed, tested implementation that earlier tasks delivered. Temporary branches, pull requests and Source Handoffs are development and transport mechanisms, not alternative product baselines.

## Owner-reported observation and hypothesis

In the supplied conversation, the owner identified a recurring pattern: many execution windows had created separate branches, but completed and working solutions were not consistently merged into main. That made it difficult for successor windows to locate existing code, encouraged repeated implementation, and allowed divergent versions to accumulate.

The supplied transcript also records the owner's correction to an initially over-complicated proposal: there should be no routine sponsor, team-lead or extra reviewer role. The executor responsible for a Task should carry it through the Task's own acceptance criteria and into main. Direct integration is appropriate when repository policy permits it; use a PR only when existing branch protection, required CI/review or repository policy requires one. Integration is not production deployment.

The transcript reports earlier changes to other repositories and persistent goals. Those historical cross-project changes were not independently inspected in this case and are not represented here as newly verified live settings.

## Current repository observations

At the evidence snapshot on 2026-12-31:

- Canonical repository: onedayonemasterpiece/goal-memory-mcp; default branch: main.
- GitHub branch inventory returned 187 remote branches across two pages (100 + 87). The inventory includes many task-scoped chatgpt/* branches and separate publication-receipt branches.
- DevCoveer reported 79 local branches and 11 physical worktrees: the canonical checkout plus 10 addressable Source Handoff worktrees.
- GitHub returned zero open pull requests at the time of the query. This does not prove that every remaining branch is integrated: branches may represent merged work, unique unfinished work, abandoned candidates, or redundant receipt-only commits.
- The fresh remote main head was f017880081ecbe19b83419c964f01872d3dc16e2. Before an explicit fetch, the local origin/main tracking ref was still 6322828a74efde0a17d780f7a24767cc4176e443. A fetch updated the tracking ref to the remote head without updating the selected checkout.
- The one canonical physical checkout remained on chatgpt/gm0204-health-readiness-20261229, HEAD 946c486d8d6031bdd6d0a246f5ed0b205b5d22ef, with six modified tracked files and four untracked files. It was not switched, reset, stashed, cleaned or edited. This is a concrete preservation constraint, not a cleanup candidate.
- Two older GM-0206 Handoff worktrees contain unique dirty work and were explicitly preserved during the prior window. A Handoff being old or detached is not sufficient evidence that its contents are disposable.

Exact evidence sources:
- GitHub remote branch pages: GET /repos/onedayonemasterpiece/goal-memory-mcp/branches?per_page=100&page=1 and page=2.
- Open PR query: GET /repos/onedayonemasterpiece/goal-memory-mcp/pulls?state=open&per_page=100&page=1 (empty result).
- DevCoveer project_probe: git_state, remote_head, branch_list, worktree_list and source_handoff_list.
- Exact fetched default-branch source checkpoint: f017880081ecbe19b83419c964f01872d3dc16e2.

These counts are a dated snapshot, not permanent expected counts and not proof that each ref is obsolete.

## Existing-rule gap and relation to earlier cases

The current repository had strong safeguards for the task register and physical workspaces, but the delivery rule was asymmetric:

- AGENTS.md required follow-up task/register changes to be merged into canonical main, and required preservation of dirty/untracked work. It did not make main the mandatory integration baseline for every independently accepted product implementation.
- docs/TASK_WINDOW_CONTRACT.md described remote publication evidence and Source Handoff safety. Its publication language was conditional on the Task outcome including publication of a branch or PR; it did not clearly make integration part of normal code-task completion.
- docs/operations/GOAL_RUN_PROMPT.md asked executors to commit and push useful changes, but did not define the Task's acceptance boundary as the merged main state plus post-merge readback.
- The accepted worktree/development contracts (GM-0010, GM-0107, GM-0113 and GM-0544) correctly specify checkout identity, Handoff isolation, revision/dirty-state guards and safe Git operation routes. They do not replace the missing delivery rule.

This is different from MC-2026-002. That case records a specific DevCoveer defect where a detached Source Handoff could not publish because a sibling linked worktree owned the destination branch. It establishes how to preserve the sibling and publish safely; it does not establish when completed Task work must be integrated into main. Do not confuse a publication-route failure with this broader lifecycle omission.

## Causal analysis

The root cause was not that feature branches exist. Branches are useful isolation boundaries. The root cause was that the instructions treated two distinct facts as if they were equivalent:

1. main is the authoritative location of the Task Register; and
2. completed product changes are integrated into main.

The first was explicit; the second was optional or ambiguous. As a result, a Task could accumulate a passing test, commit and branch/PR receipt, then be treated as finished while the product baseline remained unchanged. A later recurring window correctly started from current main, could not see that branch-only implementation, and might repeat or diverge from it. Task-specific receipt branches compounded the branch count without changing the product baseline.

The observed inventory demonstrates the scale of the reconciliation problem, but branch count alone is not root-cause proof and does not identify which branches should be deleted. Some branches still hold unique work; the current dirty checkout and two unique dirty Handoffs prove why indiscriminate cleanup would be unsafe.

## Decision and preventive control

### 1. One Task executor owns implementation through integration

The executor is responsible for the complete Task outcome: implementation, the Task's own acceptance checks, integration into canonical main, and post-merge readback. There is no routine sponsor, team lead or separate reviewer stage. A separate review is used only when an existing repository rule or the Task's explicit acceptance criteria require it.

### 2. Merge independently accepted vertical slices without waiting for the whole Goal

When a Task produces an independently useful slice and its stated acceptance criteria pass, integrate that slice into main in the same Task/window. Do not retain completed work in a long-lived feature branch until the whole parent Goal is complete. If an implementation is too large to integrate as one coherent accepted slice, decompose it into smaller vertical Tasks first. Incomplete or failing work is checkpointed, not merged just to satisfy a process rule.

### 3. Use the least-complex route allowed by repository policy

- Determine effective branch protection from the branch object (`GET /repos/{owner}/{repo}/branches/{branch}`) or the branch list's `protected=true/false` filter. The GitHub filter includes both classic branch-protection rules and rulesets; `protected=false` means the branch is unprotected by either ([GitHub list branches](https://docs.github.com/en/rest/branches/branches#list-branches)).
- When `protected=false` and the authenticated actor has repository push permission, use direct, non-force, expected-head-guarded integration to `main` when the physical checkout is safe. A 403 from `/branches/{branch}/protection` alone is not a blocker: that details endpoint has a separate Administration-read permission requirement ([GitHub get branch protection](https://docs.github.com/en/rest/branches/branch-protection#get-branch-protection)). Do not create PR ceremony or mark `BLOCKED_OWNER` on that response alone.
- When `protected=true`, use the ordinary PR/check/review/merge workflow. If detailed settings are unreadable, the normal merge API is the enforcement boundary; if branch state cannot be established, prefer PR rather than assuming direct push is allowed. Do not bypass administrator protections, required checks/reviews or force-push.
- Treat actual push denial, required check/review failure, conflict or normal merge-API rejection as the concrete blocker; record its exact response and continue disjoint work.
- Keep the existing DevCoveer route contract: resolve the correct physical checkout; use exact HEAD/workspace guards; commit detached from a Source Handoff when appropriate; do not switch, reset, stash, clean or replace a sibling worktree.

**Follow-up evidence (2026-12-31):** the earlier `GET /repos/onedayonemasterpiece/goal-memory-mcp/branches/main/protection` returned `403 Resource not accessible by integration`, but the branch resource itself returned `protected=false`; `branches?protected=true` returned no branches, while `branches?protected=false` included `main`. GitHub's current branch API documentation says the `protected` filter includes both branch-protection rules and rulesets. The authenticated login `onedayonemasterpiece` had repository `admin` permission; repository metadata reported `admin`, `maintain` and `push` permissions. Therefore this 403 was an endpoint-specific read limitation, not a branch protection or write-permission blocker. The exact cause of the endpoint denial was not independently established.

### 4. Verify the integrated baseline, not just the candidate branch

After integration, fetch/read the exact remote main ref and confirm its head contains the intended merge. Run the relevant focused tests/readback against that merged main state where practical. Record the source commit, merge commit, changed paths and exact verification receipt in the existing Task checkpoint/Worklog. A push or a merge response without remote readback is not sufficient evidence. A successful merge is not a deployment, live target run or production acceptance.

### 5. Branches are temporary; cleanup is evidence-gated

Keep a branch only while it contains active, incomplete or blocked work that needs the isolation, and link it to the existing Task/checkpoint. A branch is eligible for cleanup only after confirming that its unique changes are integrated or explicitly superseded/disposed, and that no open PR, active writer/job, registered/active worktree, dirty or untracked unique content, or other Task dependency still owns it. Preserve all uncertain or unique changes until reconciled. Use the existing Git/worktree/Handoff mechanisms; do not add a branch manager, registry, queue, lease, scheduler or cleanup daemon.

### 6. A blocked merge does not stop independent work

When Task criteria fail, a conflict remains, or a required repository check/review is outstanding, preserve the candidate and exact blocker as a checkpoint; do not mark the Task delivered/ACCEPTED. Continue unrelated work that can proceed safely. Do not turn normal repository constraints into a new sponsor-approval process.

## Task disposition

The one-time branch/worktree reconciliation is assigned to GM-0580 (P0 / CHECKPOINTED) in the canonical implementation register. It owns the actual evidence-based inventory, integration of completed unique work, preservation/linkage of unfinished work, and safe removal of obsolete refs/worktrees. This case is guidance and historical context, not a second checklist or execution queue.

## Explicit non-claims

- This case does not claim that all 187 remote or 79 local branches were inspected commit-by-commit, that any branch in the baseline inventory is unnecessary, or that all 11 worktrees are safe to remove.
- No historical feature branch was merged or deleted while writing this case. The one dirty canonical checkout and unique dirty Handoffs were preserved.
- The 40/40 test result recorded in Worklog Entry 0175 is local/fake-backed migration and PostgreSQL contract evidence plus a clean-venv package smoke test; it is not live PostgreSQL, Kaggle or deployment acceptance.
- No deployment, production migration, PostgreSQL role/grant mutation or ChatGPT MCP connection was performed by this case.

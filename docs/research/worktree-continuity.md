# GM-0010 — DevCoveer worktree continuity audit

**Task:** GM-0010 / r1
**Window / Launcher job:** `da0776a4-9716-4707-8067-87755f1c5652`
**Status of this artifact:** accepted source audit; not runtime implementation or end-to-end acceptance.
**Canonical Goal Memory source at audit start:** `main` `cd7d441699b504308cda1b836d2bc1efb4efef90`.
**DevCoveer source pin:** `onedayonemasterpiece/codex-devcoveer-mcp` `main` `45ad3a365d761ea81b154cb9a812774ec93b6ae9` (last commit observed on 2026-12-29).

## 1. Simplicity plan

- **Who notices / how often:** the recurring Goal executor and each operator when a window resumes, resolves a repository, runs a guarded write, or hands work to another window.
- **Concrete failure this audit addresses:** a continuation can resolve the repository name to one physical checkout while the task's checkpoint or intended role belongs to another checkout. A temporary handoff is not a selector for an existing checkout. A managed worktree owned by a native task/thread is not, by itself, the durable preferred checkout for a long-lived Goal role.
- **Root cause / smallest rule:** repository discovery, exact-checkpoint protection, and native-task worktree lifecycle are separate host capabilities. The observed APIs do not expose a persistent Goal `role_key → worktree_id` binding. Reuse the existing typed primitives for identity and protection; keep the missing role binding in the Goal Memory control-state design. Do not add a second worktree manager, registry, queue, lease service, daemon, or recovery controller.

## 2. Goal Memory architecture requirement

The canonical Goal Memory architecture (§§11.1–11.3; blob `cfd82060209497f050b22bedf62bf36e1e7ac55d`) calls for:

- a workspace registration carrying repository identity/root, host/runtime identity, absolute physical path, branch/ref, registered and last-observed HEAD, registration/verification timestamps, and registration provenance;
- a role binding `project_id + role_key → worktree_id`, with primary/secondary semantics;
- fresh dirty/clean observations at resolution time, rather than treating a persisted dirty flag as current;
- inspect/resolve, adopt/register, create-and-register, switch-primary, switch-branch, handoff, unbind and explicitly controlled removal; no implicit stash/commit/reset or destructive cleanup.

This is a logical relationship to add to existing Goal/project control state only after the actual runtime store is available. The architecture explicitly rejects a separate general lease manager and putting worktree state in semantic/BGE memory. Traceability row R-16 maps this requirement to GM-0010, GM-0107, GM-0210 and GM-0406, with acceptance coverage GM-0507/GM-0511.

## 3. Existing DevCoveer capabilities (source-pinned)

All donor facts below were read from GitHub `main` at commit `45ad3a365d761ea81b154cb9a812774ec93b6ae9`. The donor's local checkout was dirty (tracked `runtime/direct_probe_config.json` plus untracked files) and was not edited or used for execution. Source files were fetched directly from the pinned GitHub branch.

| Capability | Source / exact blob | Observed contract |
|---|---|---|
| Physical project resolution | `runtime/workspace_selection.py`, blob `561612770acf57d4f963c84f38a92ce67d8b0a67` | `addressable_project_name` accepts only an existing direct-child physical checkout under `/home/dev/projects`; symlinked checkout directories and paths outside that root are not addressable. |
| Related checkout inventory | Same file; `parse_worktree_porcelain`, `related_addressable_worktrees`, `workspace_context` | Reads Git `worktree list --porcelain -z`; only addressable direct-child checkouts are exposed as project hints. If there are multiple, context returns the list and requires an explicit continuation check. It does not choose another checkout. For one checkout it returns no extra workspace context. |
| Exact repository state | `runtime/direct_probe_project_git.py`, blob `c8c4dcaa453324abdf71873fdf7a573691298aea` | `_git_state` reports physical cwd, branch/detached/unborn state, exact HEAD, staged/unstaged/untracked/conflicts, upstream/ahead/behind, tracked-workspace digest, scan completeness, clean state and whether HEAD/index markers changed during observation. `_worktree_list` returns the Git registrations, HEAD/branch and addressability metadata. |
| Stale-writer guards | `runtime/direct_actions.py`, blob `b44037a8b7aad11ab815baa1fdf4c8fd60ba149f`; tests blob `279afbef597ff1dac4571fbf7f160e9181472b7b` | Guarded mutations accept `expected_head` (40-char commit SHA) and `expected_workspace_digest` (64-char SHA-256 over tracked state). Drift is denied before the action with `workspace_drift`. The digest excludes untracked files, so fresh dirty-state inventory remains separately necessary. |
| Typed operations | `docs/direct-ops-2.md`, blob `162200a96b80ffc098159f471b4d9b0503e40356`; `runtime/direct_ops2.py`, blob `be4c051425b6b7d0910bc032e74147827d7b456d` | `find_projects`/workspace context plus `project_probe.git_state`/`worktree_list` are the discovery/read path; guarded `project_action` operations use checkpoint and digest preconditions. `stage_source_handoff` transports a ChatGPT-authored patch and is not a selector for a pre-existing worktree. |
| Native task worktree lifecycle | `runtime/native_managed_worktrees.py`, blob `3651b28b18b49f810deac55c317ff74a72e26584`; docs blob `92aeba52b6a9b2a1eef416ad9dcda7fe031d4385` | Typed `managed_worktree` supports exact task/thread `create`, `adopt`, `status`, and `finish`. Its owner key is a native UUID/`dvt_…` task/thread reference, not a long-lived Goal role key. Create is idempotent by task identity; adopt validates an exact registered path, `chatgpt/*` branch and feature SHA and refuses another task's ownership. |
| Safe finish and recovery | Same native worktree module/docs | Finish checks task receipt, repository identity, target branch, feature SHA/ancestry, clean target and feature tree, and whether a process is using the worktree. Conflicts, dirty state or use block cleanup and preserve the worktree. The durable per-task receipt makes interrupted create/finish resumable; no force-remove or broad prune is used. Managed directories live under `/home/dev/.codex/worktrees/devcoveer-managed/`, outside the ordinary `/home/dev/projects` direct-child resolver. |

### Guard interpretation

For normal mutations, `expected_head` refers to the exact resolved physical checkout. For `managed_worktree` only, DevCoveer deliberately does not compare the canonical checkout's HEAD to this field: the value is the isolated feature worktree's expected SHA, and the managed-worktree implementation independently validates its Git registration, branch and SHA. This distinction prevents a feature SHA from being misapplied as a canonical-root precondition.

The native managed lifecycle's receipt is keyed by a native task/thread ID. It is not evidence that the Task Launcher `job_id`, a Goal role, and a particular checkout have a durable one-to-one binding.

## 4. Existing test coverage (identified, not executed)

These are source-inspected tests from the pinned donor commit. They use local Git repositories/temp paths and monkeypatched process probes; they are synthetic unit/regression evidence, not live DevCoveer host acceptance. No donor test command was run in this window because the local donor checkout is dirty and not the source of truth.

- `tests/test_workspace_selection.py`, blob `279afbef597ff1dac4571fbf7f160e9181472b7b`: filters non-addressable worktrees; verifies multi-checkout context does not create ambiguity or silently select; verifies single-checkout context stays quiet; checks exact expected-HEAD and tracked-workspace-digest schema/guards.
- `tests/test_native_managed_worktrees.py`, blob `fd92933fefe6e15a65ba9dc35b41d0d3619ba4c2`: create/reuse, exact native task ownership, adopt without a second copy, branch/HEAD/path rejection, dirty/untracked preservation, dirty-target refusal, conflict and in-use blocking, idempotent retry, and interrupted finish/cleanup recovery.
- `tests/test_direct_ops2_worktrees.py`, blob `e0fbbdeff636b72d70e71cf963c88e3b610202c2`: registered-worktree validation, capture receipt/reconcile and drift denial for external detached runtime worktrees.
- `tests/test_stale_worktree_regression.py`, blob `8ed6ea1c7d6c3212f405d8519670745d41680d6f`: prunable unrelated registration does not block valid target comparison; missing, unregistered, symlinked and inaccessible targets remain distinct failures.

## 5. Live Goal Memory checkout observation

At the start of this window, the exact project resolver found one physical checkout, `/home/dev/projects/goal-memory-mcp`, on branch `chatgpt/gm0109-deployment-recovery-contract-20261229`, HEAD `cab9692e16d8acc417b0305c77e29c00b4ee5731`, clean, with tracked-workspace digest `5d8dd09d823c2c6937b9a2785c9342d35677a158dca36a6ed3804b2ebd2597b1`. Fresh remote fetch resolved `origin/main` to `cd7d441699b504308cda1b836d2bc1efb4efef90`. The checkout was clean and unique, so it was safely switched/fast-forwarded with typed `git_switch_ff` (operation `op_3192332c6ac5129367088cb1`, response `changed=true`; no reset/stash/clean). Readback then confirmed branch `main`, HEAD exactly `cd7d441699b504308cda1b836d2bc1efb4efef90`, `origin/main` ahead=0/behind=0, no staged/unstaged/untracked/conflicts, `clean=true`, tracked-workspace digest `4a768c1cafabcd2ad088b2f9a92f99e0d6e2a86d5121f3506760c5b96757ca7f`.

This is a point-in-time single-checkout observation only. It does not establish that the next recurring window or another role will resolve to this checkout.

## 6. Findings, gaps and task disposition

1. **Repository identity and physical state are reusable.** Use the exact resolved checkout, `git_state`, `worktree_list`, `workspace_compare`, `expected_head` and `expected_workspace_digest`. Fresh state must include untracked/dirty paths and observation completeness.
2. **No silent alternative selection is established.** Multiple addressable worktrees trigger explicit context; the project resolver still addresses one exact physical checkout. A temporary source handoff is not a continuation selector.
3. **Native managed worktrees solve task-scoped isolation, not Goal-role continuity.** Their durable ownership key is an exact native thread/task UUID. The inspected contract does not bind that UUID, ChatGPT Launcher job identity, Goal revision and long-lived `role_key` to a persistent preferred checkout.
4. **No extra manager is justified.** The current Goal Memory checkout had exactly one addressable worktree; no present duplicate writer or lost dirty state was observed. The uncovered requirement is the Goal role binding in canonical project control state, as already specified in architecture §11.1, not a new host worktree service.
5. **Current evidence does not prove live recurring continuation.** No second Goal window was used to verify same-role resolution; no cross-host path adapter, concurrent writer/claim behavior, or persisted Goal role binding was exercised.

**Existing-task mapping (no new ID):**
- **GM-0107** — role → preferred checkout registration and dirty-state continuity contract.
- **GM-0113** — typed inspect/bind/continue/handoff tool contract, receipts and stale-writer refusal; depends on GM-0107.
- **GM-0406** — preferred role worktree binding implementation/readback using existing host operations.
- **GM-0511** — end-to-end interrupted Task/worktree resume from another window with same role-bound checkout and dirty state.
- **GM-0105** — Task/attempt/checkpoint/resumability contract; this audit is its newly satisfied GM-0010 dependency.
No separate follow-up task is warranted: the material implementation, contract and end-to-end proof are already registered under these stable IDs. Do not duplicate them.

## 7. Acceptance boundary

- Accepted: source-backed inventory of existing DevCoveer primitives, ownership keys, path boundaries, stale-writer guards, safe failure behavior, test inventory and Goal Memory's remaining role-binding gap.
- Not run: donor unit tests or Goal Memory code tests. This deliverable is a read-only research artifact; no Goal Memory runtime code changed, so no code test applies.
- Not proven: deployed host API behavior beyond the observed project probes, same-role continuation across recurring Goal windows, cross-host workspace access, concurrent claims, Kaggle/PG operation, Goal Memory MCP runtime/persistence, restore or production readiness.
- Safe next implementation path: GM-0107 and GM-0105 should specify the minimal role/workspace and task/checkpoint contracts against the accepted Goal Memory architecture and existing DevCoveer APIs. Preserve one canonical Task Register and one owner for each worktree; never infer readiness from a path or status-only record.

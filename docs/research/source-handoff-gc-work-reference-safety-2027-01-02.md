# Source Handoff GC: Work-reference-aware retention

**Analysis date:** 2027-01-02  
**Analysis task:** Goal Memory MCP GM-0589  
**Parent:** GM-0580  
**Status:** Accepted research finding; implementation is not authorized by this task  
**Canonical Goal Memory base inspected:** `5e3f7f79879a5bb81be5b013a1bd320390f2a2af`  
**External source inspected:** `oned ayonemasterpiece/codex-devcoveer-mcp` main at `5db0939f3106af0a89aa021fd004b04fb40e84c8`

> This is a source-backed design analysis. It contains no production code change, database write, Worktree cleanup, Source Handoff staging/GC, Kaggle action or live deployment claim. Proposed tests below are recipes, not executed tests.

## Finding

Source Handoff retention currently proves only that a worktree is inactive, clean and its HEAD is reachable from a Git ref (or that only metadata remains after a workspace has disappeared). It does not prove that no nonterminal DevCoveer Work still depends on that Handoff. A clean, ref-reachable workspace can therefore be marked `cleanupSafe` and removed while its Work is still `active` or `waiting`.

The authoritative Work records already exist in DevCoveer's existing `process-recovery.sqlite3`. No second registry, queue, lease, database, daemon or service is required. The missing capability is a Work-reference check in the existing Source Handoff lifecycle, followed by a race-safe final check at the single cleanup boundary.

## Exact source pins

All source pins below refer to the current external DevCoveer `main` commit `5db0939f3106af0a89aa021fd004b04fb40e84c8`, read during this analysis.

| Source | Blob SHA | Relevant contract |
|---|---|---|
| `runtime/source_handoff.py` | `bfcec31470d0b44f5e2b23fdc4f466b8051bf010` | `_head_referenced` lines 353–355; `_handoff_row` lines 430–490; `list_source_handoffs` lines 493–540; `gc_source_handoffs` lines 543–581; opportunistic staging cleanup around lines 903–914; final cleanup preflight/removal around lines 1270–1367 |
| `runtime/process_recovery.py` | `70a0c7abda305437c1151fb3fc20f351fd80539a` | existing SQLite `works` and `operations` tables; Work read/write lifecycle; `work_open`, `work_checkpoint`, `work_list`, `work_resume`; schemas |
| `runtime/direct_ops_gateway.py` | `832c75386bf5307844442dcd2d484a3dff6d2222` | canonical project root and project identity are preserved in Direct Ops context while task-bound operations execute in a managed worktree |
| `runtime/direct_actions.py` | `45cd17fe223ad5e128e218cc98313a7ba9aea237` | all exposed Source Handoff mutations route through the existing staging, GC or cleanup functions |
| `docs/source-handoff-lifecycle.md` | `f2eaf3373820891d745dcae407e94ab322f68e75` | current cleanup predicate and lifecycle contract |
| `tests/test_source_handoff.py` | `2107fb0f134a1f610feb1afdb88ff1d025b81a28` | existing clean/ref-reachable cleanup test and cleanup regression fixtures |
| `tests/test_process_recovery.py` | `57dab7afef828779409d53847b8f3ce2067c3045` | synthetic Work persistence/checkpoint/resume fixtures |

Source links:
- [Source Handoff implementation](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/5db0939f3106af0a89aa021fd004b04fb40e84c8/runtime/source_handoff.py)
- [Work persistence and recovery](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/5db0939f3106af0a89aa021fd004b04fb40e84c8/runtime/process_recovery.py)
- [Direct Ops canonical/worktree routing](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/5db0939f3106af0a89aa021fd004b04fb40e84c8/runtime/direct_ops_gateway.py)
- [Source Handoff lifecycle contract](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/5db0939f3106af0a89aa021bf004b04fb40e84c8/docs/source-handoff-lifecycle.md)
- [Existing Source Handoff tests](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/5db0939f3106af0a89aa021fd004b04fb40e84c8/tests/test_source_handoff.py)

## What the current implementation proves — and omits

### Current cleanup path

1. `_head_referenced(workspace)` runs `git for-each-ref --contains HEAD` against local and remote refs.
2. `_handoff_row(...)` marks the row cleanup-safe when the process scan completed, the Handoff is inactive, the worktree is clean and its HEAD is ref-reachable. A missing worktree is also considered cleanup-safe when the process scan completed.
3. `list_source_handoffs(..., safe_only=True)` filters by that predicate.
4. `gc_source_handoffs` selects stale safe rows and calls `cleanup_source_handoff`.
5. `cleanup_source_handoff` rebuilds inventory as a preflight, then removes the Git worktree with `force=False` and removes the metadata directory.
6. `stage_source_handoff` can invoke opportunistic GC after staging when the managed Handoff count reaches its trigger threshold. The automatic path uses its existing one-hour age threshold and bounded removal count.

The explicit `cleanup_source_handoff`, explicit `source_handoff_gc`, and opportunistic staging cleanup paths therefore converge on `cleanup_source_handoff`. The least invasive enforcement point is that existing final cleanup boundary; the read-only inventory should also expose Work ownership so operators do not see a referenced Handoff as a cleanup candidate.

### Existing authoritative Work store

`runtime/process_recovery.py` already owns:

- `DB_PATH = ~/.local/state/openai-codex-mcp/process-recovery.sqlite3`;
- `works(work_id, cwd, project, request_key, goal, next_step, incident_id, revision, status, artifacts, created, updated, delivery_state)`;
- `operations(..., work_id, operation, state, result, ...)`.

The public Work representation maps the JSON `artifacts` column to `artifact_refs`. `work_open` creates an `active` record. `work_checkpoint` revision-checks the supplied revision and updates `next_step`, `status`, and `artifact_refs` in the same SQLite transaction. Its current transaction begins with `BEGIN IMMEDIATE`. The `work_checkpoint` schema admits `active`, `waiting`, or `done`.

The Direct Ops gateway preserves the canonical project root and project ID in its context even when a task-bound action executes in a managed worktree. That is the correct scope for looking up Works: use the canonical project identity/root already present in context, not the incidental Handoff worktree path. The current Work list is a project/cwd view over this same store, not a second registry.

### Current reference shapes found in actual Work records

A fresh DevCoveer `work_list(limit=50)` read returned 17 records with `has_more=false`. The following exact live records demonstrate why a structured-field-only scan is insufficient:

| Work | State | Current reference evidence |
|---|---|---|
| `work_838002d457957c64c8e35480` | `waiting`, revision 4 | `artifact_refs` includes `handoff:src_1c1a86905fe7e6662f1ff235@8750ecfe6e34eb1f352419bd69a11b915260f83f:clean:136same_5diff_3deleted` |
| `work_d0a06aa8fa13973694adf912` | `waiting`, revision 2 | `artifact_refs` is empty, but `next_step` contains `handoff:src_cc9b6ff4fe335434b34b7720` |
| `work_e1b1b8048e90402869122611` | `waiting`, revision 8 | `artifact_refs` contains both `handoff:src_345095e9e20cc27df96ec27d` and `handoff_removed:src_345095e9e20cc27df96ec27d:op_80249626c74d06d8b9226405` |
| `work_def22d1ca94f258888cde974` | `done`, revision 4 | retains a historical `handoff:src_c78c18f185869596555ac56d` evidence ref |
| `work_281b47eddcf870a93e3c0ad2` | `done`, revision 2 | retains a historical `handoff:src_7297fa7d58c3edee4a535b9a` evidence ref |

The first two handoffs were among the 15 IDs removed by GC operation `op_51a4bb78a03576e8e841cd5e` recorded in Goal Memory Worklog Entry 0294. A fresh Handoff inventory later returned 31/31 rows with `complete=true`, `processScanComplete=true`, and `cleanupSafeCount=0`; those two removed IDs were no longer in the inventory while their waiting Work records remained.

The `handoff_removed` string is an observed receipt convention, not a currently validated release protocol: the inspected source does not establish that the referenced operation is completed, that it removed the exact Handoff generation, or that a deterministic Handoff ID has not since been recreated. Do not treat a raw `handoff_removed:<id>:<op>` string as sufficient authority to disregard a live reference.

## Minimal retention contract

### Work-reference detection

Use the existing Work SQLite store and its existing project/canonical-root identity. Do not infer ownership from Git ref reachability, age, directory naming, branch names, task titles or substring matches.

For each Handoff, mark it Work-referenced when at least one Work for the same canonical project has a nonterminal status and any of these holds:

1. Its structured `artifact_refs` contains the exact Handoff reference, including the existing `handoff:<id>@...` form.
2. For legacy compatibility, its `next_step` contains an exact token `handoff:<id>`. Parse the complete Handoff ID with token boundaries; do not match arbitrary occurrences of `src_...` or a prefix collision.
3. The Handoff metadata is explicitly bound to that Work's `work_id` from the existing Direct Ops context. This is the preferred forward path: when a Work is already open, persist its stable `work_id` in the existing `meta.json` at staging/reuse time. This closes the gap between creating a task-owned Handoff and later writing its artifact reference, without a new store or queue.

The Work ID in metadata must be checked against the existing Work record and matching project identity; a missing, mismatched or unreadable owner record is UNKNOWN and must not be interpreted as “unreferenced”. Continue to scan legacy structured refs and exact `next_step` tokens until old records have been reconciled.

A public `work_list` response is not a suitable GC authority by itself: it is bounded (maximum 50) and can expose `has_more`. The retention helper should query the existing Work table for the exact project and relevant rows without treating a truncated page as a complete scan. This is a read path over the existing store, not a new registry.

### Terminal and explicit release semantics

- `active` and `waiting` Works retain every exact Handoff generation they own/reference.
- `done` is terminal under the existing Work lifecycle. Its Handoff refs remain in `artifact_refs` as historical provenance but no longer keep the physical workspace alive.
- Unknown or unexpected Work status, unreadable JSON, a missing/corrupt Work database, incomplete query, project-scope mismatch or lock/transaction failure must fail closed: do not mark the Handoff cleanup-safe.
- An explicit release while the Work remains nonterminal is optional, not needed for the minimum safe model. If the existing `handoff_removed` convention is retained, validate the referenced operation as completed, check its result identifies the exact Handoff and exact Handoff generation, and verify that the generation has not been recreated. The current ID-only string is insufficient for this because Handoff IDs can be deterministic and re-staging the same project/base/patch or task key can recreate the same ID. Prefer the normal revision-checked Work transition to `done` when the task itself is complete.

### Race-safe final cleanup

A read-only Work-reference snapshot can inform `list_source_handoffs`, but it cannot authorize deletion on its own. A Work could be opened or checkpointed after inventory and before filesystem removal.

The final cleanup should therefore:

1. Resolve the canonical project identity/root from existing Direct Ops context.
2. Open the already-existing Work database without silently creating an empty replacement if the store is absent.
3. Begin an immediate SQLite write transaction for one candidate and re-read the exact Work/owner references and status.
4. If any live Work owns the Handoff, or the database/query/transaction is uncertain, abort before filesystem mutation.
5. Keep that transaction held only for the final preflight plus the bounded non-forced Git worktree removal and metadata removal. Existing `work_open`/`work_checkpoint` use the same database and immediate transaction semantics, so they cannot create or change a Work reference in the check/delete gap.
6. Commit/release the transaction after the exact cleanup result is known. A lock timeout or SQLite error is a refusal, not permission to proceed.

Acquire this guard per Handoff at the existing cleanup function, not once for an entire multi-Handoff GC batch. This limits write contention and protects explicit cleanup, explicit GC and opportunistic auto-GC through their already-shared code path. Do not add a queue, lease, cleanup daemon, second lock database or a new owner registry.

The inventory should expose at least `workReferenceScanComplete`, `workReferenced`, and a reason such as `work_referenced` / `work_reference_unknown`. It must set `cleanupSafe=false` unless the existing process/clean/ref checks pass **and** Work-reference scanning completed with no live owner. The final transaction remains mandatory even when the inventory row says safe.

## Distinguishing offline regression recipe

Add the regression to the existing `tests/test_source_handoff.py` suite, using its current temporary Git repository and Handoff fixtures. Point `process_recovery.DB_PATH` at a test-local SQLite file; these are synthetic tests only.

1. Create a temporary repository, stage a Handoff, make a clean commit inside the Handoff, and create a local branch referencing that HEAD. Verify the baseline Git-only predicate would otherwise classify it as clean/ref-reachable.
2. Create an existing Work through the real `process_recovery.work_action` test boundary, then checkpoint it to `waiting` with `artifact_refs=["handoff:<exact-id>"]`. Assert the inventory reports the Work reference and `cleanupSafe=false`; direct cleanup refuses with no filesystem or metadata deletion; GC does not report it as removed.
3. Repeat with the legacy `next_step` token and empty `artifact_refs`; assert it is still retained. Also assert that a partial substring / unrelated Handoff ID does not match.
4. Checkpoint the Work with the expected revision to `done` while keeping the historical artifact ref. Assert the Handoff becomes eligible, cleanup succeeds non-forced, and the Work's historical provenance remains intact.
5. Add negative cases for missing/corrupt/unreadable Work DB, unknown Work status and an immediate-transaction/lock failure; each must leave the Handoff intact and report UNKNOWN/refusal.
6. If explicit live-Work release is implemented, test a generation-bound tombstone against a completed operation receipt, and prove that an old tombstone cannot release a newly staged Handoff that reused the same ID.

A useful concurrency variant starts a Work checkpoint that adds a live reference between inventory and final cleanup. The final transaction must either observe that reference and refuse or serialize the checkpoint until cleanup has completed; it must never delete a Handoff that the completed Work update has already claimed.

No test in this recipe was run in this analysis task. Any future fixture PASS proves only local control-flow behavior, not a live DevCoveer/Kaggle deployment.

## Scope, owner authority and task disposition

This fix belongs in `onedayonemasterpiece/codex-devcoveer-mcp`, which is the development-time operator and owns the Work database and Source Handoff lifecycle. It is not a Goal Memory product-runtime change. The Goal Memory task GM-0589 explicitly excluded edits to that repository. Repository write permission is not itself owner authorization to change this separate shared runtime.

**A separate owner approval is required before implementation in the DevCoveer repository.** The bounded follow-up is GM-0590, P0 / BLOCKED_OWNER, in the Goal Memory canonical register. It will cover the Work-reference snapshot/metadata binding, fail-closed inventory and final transactional cleanup guard, and the synthetic regression above. No DevCoveer source, test, skill, service or deployment was changed as part of GM-0589.

## Sources and evidence level

- Goal Memory parent discovery and GC receipt: [Worklog Entry 0294](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/5e3f7f79879a5bb81be5b013a1bd320390f2a2af/continuations/goal-memory-coordination-mcp/WORKING_MEMORY.md#L6435-L6446).
- Current external DevCoveer main and exact source blobs: links in the source-pin table above.
- Work inventory and Handoff inventory: read-only live DevCoveer Direct Ops responses observed during this execution window. These are current operational observations, not automated test fixtures.
- Suggested regression: future offline synthetic contract coverage only; not run.
- Live target-runtime Work-reference safety after a code deployment: **UNKNOWN / not yet implemented or independently verified**.

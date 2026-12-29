# Goal Memory × Codex DevCoveer: development routing and task-bound workspace analysis

**Task:** GM-0543
**Date:** 2026-12-29
**Disposition:** ACCEPTED analysis; no implementation or live RKB product acceptance claimed.

## Executive conclusion

Goal Memory development work has three distinct workspace routes, not one universal managed-worktree requirement:

1. **Selected checkout + Direct Ops** is the normal route for sequential, deterministic project reads, writes, tests and Git operations when the resolved physical checkout is the intended workspace and its exact state/ownership is understood. Use project probes and the cache-resistant direct_ops_v2 gateway; supply expected_head and, where available, expected_workspace_digest on checkout-sensitive mutations.
2. **Source Handoff** is the supported ChatGPT-authored-patch route and can also create a clean, exact-base detached workspace with an empty patch. It returns a validated handoff:<id> project selector for subsequent operations. The optional workspace_key now provides stable per-executor identity and isolation for equal base/patch inputs; it is not a Task claim, lock or lease.
3. **managed_worktree** is a narrow path for actual parallel native-Codex work. It requires a real native task_ref and the bridge-injected matching work_id. It is not a general precondition for a ChatGPT Task Launcher window.

A denial on one route is not sufficient to mark work BLOCKED. The executor must check the other existing routes and select one only when project identity, workspace ownership/exclusivity, exact base/revision fencing and reproducible evidence remain sound. Never invent task_ref/work_id values or use a dirty root or another task's Handoff.

The key new finding versus the old RKB records is that workspace-key isolation is **already in current DevCoveer main**. PR #195 is merged and current source/schema accepts workspace_key through Direct Ops. The old RKB index still describes PR #195 as OPEN/DRAFT/UNMERGED and says the key is not live; that record is stale. This resolves the old Launcher-vs-native-task-ref workspace-route objection, but does **not** resolve the independent RKB Main project-scoped Node/OpenCode runtime and plugin/test capability blocker.

## Source baseline and provenance

All source reads below were from default-branch GitHub readbacks on 2026-12-29, not old PR refs.

| Repository | Default-branch source pin | Relevant artifacts |
|---|---|---|
| Goal Memory | main 9a857a452637499e13b74d9b68f224c93dc8f9a7 | register blob 8c416e79ddd13f8d4a3792b9b77094cef6ffe495; Worklog blob e0b744a2f80f30280fd18d11b4c173de4261fe21 |
| Codex DevCoveer | main aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8 | runtime/direct_actions.py 34c8b9a48cb248bc6f702650a35c07aff69e5bb4; runtime/direct_ops2.py a180cd8f308dbbf2cc2808edcd60fc9e31d396d4; runtime/source_handoff.py e7796625e6a731c0c9d4d11a1c6891f34dea72f2; runtime/native_managed_worktrees.py 69cc77e19e859518461b42fc62af3eadc6633d67; runtime/process_recovery.py 8553e3c0e160db8ac446be807333c58bc18c97a2 |
| Codex DevCoveer documentation/tests | same main aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8 | docs/source-handoff-p0.md 51c00505ee0fa1534ff9ce3d353e037e2003b22a; docs/source-handoff-lifecycle.md d5a11160e167c70700112e9c54d0ffa39c2a4f20; docs/managed-native-worktrees.md b7cc4e474291f266cc5eeb1e6067055a556139cf; docs/default-opencode-and-source-handoff.md 56d63365f3e5f92a879b2197c44215144811ca41; docs/direct-ops-2.md 162200a96b80ffc098159f471b4d9b0503e40356; tests/test_source_handoff.py 7d58116ab378107154f73fb010bf52f6d4fe859b; tests/test_native_managed_worktrees.py 781216b53ec5f7faac5f6f42fd8f2980422de3e8 |
| RKB Comments (read-only evidence) | main 76ed2888aa9c886b1b439798d998204ef196e124 | docs/operations/IMPLEMENTATION_TASKS.md blob 9db1d0e9cd36d4fd51953e83fb9e9aa906eefcc5; FIOO-007 packet 2d617b4891a0caa52bc65437bd2e11041ef8a407; MAIN-004 packet 2ebbbfbf8e701962fd62dcc57d550b1a27eb3152; RKB_COMMENTS_HANDOFF.md 29bb49d0a3484310cee70964837b6ff04a0e874c |

DevCoveer PR #195, “RKB-OPS-001: scope source handoffs to Launcher workspaces”, was independently read through GitHub and returned state CLOSED with merged=true; its head was a4d68dfe55305a9e213caa130cb3da30fe4f7423. Current DevCoveer main contains the implementation and tests. The analysis does not infer a production runtime rollout solely from a source commit; the Goal Memory window also confirmed the connected Direct Ops stage operation accepted workspace_key and returned a real base-only Handoff receipt (see Worklog).

## Route-selection matrix

| Work shape | Preferred route | Mandatory checks | Do not do |
|---|---|---|---|
| Sequential deterministic read / edit / short test / Git fact | Resolved selected checkout + project_probe / direct_ops_v2 | Resolve exact project and physical worktree; read branch, HEAD, staged/unstaged/untracked state and digest; fence writes with expected_head and expected_workspace_digest when available; confirm the workspace belongs to this task/window | Do not assume the path from an old window still resolves to the same checkout; do not reset, clean, stash or switch a dirty root |
| ChatGPT-authored exact source/documentation patch | Source Handoff with exact base SHA and patch SHA-256 | Patch bytes match SHA-256; base commit exists; use a unique opaque workspace_key for the executor/request; retain returned handoff:<id>; inspect terminal operation receipt and exact pushed HEAD | Do not copy patch files/archives to a second store; do not reuse another task's Handoff; do not interpret Handoff ID as a Task claim |
| Clean isolated sequential workspace needed, but no patch exists | Source Handoff with an explicit empty patch and a unique workspace_key | Helper verifies detached HEAD equals exact base and the index/worktree are clean; confirm the returned Handoff selector and ownership key | Do not use the legacy keyless empty-patch identity for concurrent tasks; do not assume an empty patch makes the workspace exclusive |
| Actual parallel native Codex write task | managed_worktree | Explicit owner authorization for provider=codex; exact native thread task_ref; bridge-injected work_id; same work_id for create/adopt/status/finish; exact expected head at finish | Never derive task_ref/work_id from Launcher job/chat, Goal/Task ID, Handoff ID or copied historical native thread IDs |
| Delegated reasoning/execution where an agent is useful | start_task on the correct project or returned handoff:<id> | No provider argument means OpenCode; preserve the same task/workspace on continuation; record the actual DevCoveer task/work/operation/job references | Do not silently fall back to native Codex; do not delegate ordinary deterministic reads/writes that typed tools already cover |
| No route preserves correct identity, exclusivity and revision fence | Stop before writes; record precise blocker and continue disjoint work | Prove all existing routes unavailable or unsafe, reconcile any uncertain operation first | Do not create a new queue, lease, scheduler, broker or workspace registry to bypass a route mismatch |

## Selected checkout and Direct Ops

The connected project resolver must identify the physical repository/worktree before any write. The operator reads current Git state and uses project_probe for repository/tree/file/diff/remote/CI facts. direct_ops_v2 is the preferred cache-resistant gateway: its client envelope remains stable while the server validates the operation and payload against the current concrete schema. The older typed project_action tools remain useful when their cached schema is current.

Checkout-sensitive actions accept expected_head and expected_workspace_digest. These are optimistic revision fences, not task ownership. expected_head protects against acting on a different commit; the workspace digest additionally protects tracked index/worktree content. It intentionally excludes untracked files, so the caller must still inspect untracked state when it affects safety. A dirty canonical checkout is not automatically disposable or invalid: it may be used only when it is the intended, owned workspace and its exact dirty contents are preserved. Otherwise choose a safe isolated route.

A denied action or lost response must be followed by the existing recovery read, not a blind retry. Direct Ops records mutation operations with operation_id and request_key, and associates work_id/incident context when present. Its read-only recovery_snapshot returns uncertain operations, recent operation receipts, active works and candidate jobs; it proposes readback and does not repeat a side effect. safety_trace is advisory, not an admission gate.

## Source Handoff: identity, isolation, replay and lifecycle

Current source_handoff.py implements:

- stage_source_handoff(project_root, project_id, base_sha, patch, patch_sha256, workspace_key=None); project_root must already have been resolved by DevCoveer. The exact base commit must exist. Patch bytes are SHA-256 checked, validated with git apply --check --index and applied through stdin; the patch is not persisted as a separate file.
- With a non-empty patch, the resulting worktree is a detached exact-base workspace containing the staged patch. With an empty patch, the helper verifies HEAD equals base_sha and the index/worktree are clean before exposing it as baseOnly=true.
- Every successful stage returns a generated handoffId and synthetic project selector handoff:<id>. The subsequent project_probe/project_action operations must use that selector, not the protected canonical root or an arbitrary filesystem path.
- With no workspace_key, legacy identity is deterministic from project_id + base_sha + patch_sha256. Therefore equal project/base/empty-patch inputs reuse the same Handoff ID. That is useful for deterministic replay, but it does not allocate one empty Handoff per Goal Task. Two concurrent tasks using that keyless input can resolve the same workspace; keyless Handoff identity is not exclusive ownership.
- With workspace_key, the ID is derived from project identity plus the SHA-256 of the opaque key. The plaintext key is not stored. _existing_result also checks the stored project ID, key hash, base SHA and patch SHA. Different keys produce separate worktrees for the same base/empty patch; replaying the same key and exact base/patch resolves the same worktree and preserves edits already made there; reusing the key with a different base or patch fails closed with a collision error rather than resetting/replacing the workspace.
- The bridge's live cache-resistant Direct Ops schema includes optional workspace_key. The static typed stage_source_handoff descriptor exposed in this ChatGPT session does not advertise that field, so long-lived clients should use direct_ops_v2 and its server-side schema validation rather than assuming a stale typed-tool schema is current. DevCoveer’s Direct Ops guidance explicitly recommends workspace_key=chatgpt_start.request_id for Launcher request correlation.

The workspace_key isolates a stable executor/request namespace; it is **not** a Goal Memory role claim, per-Task lease, lock or authenticated caller identity. A repeated key deliberately reuses one mutable workspace. Two concurrent writers sharing a key would still conflict. A future Goal Memory contract must derive/store the key once in the existing Task attempt and not make multiple tasks share it; use a different key for an independent attempt while retaining the same key only for a deliberate continuation of the same workspace.

The resolver accepts only the validated handoff:<id> namespace under DevCoveer’s fixed handoff root, checks metadata ID, project binding and exact worktree path, and verifies that the target is a Git worktree. It does not accept arbitrary raw paths. The current Direct Ops dispatcher permits specific project operations in a Handoff, but the Handoff is not a full canonical checkout:

- Writes such as write_text/text_edit and ordinary file operations are routed against the resolved Handoff.
- Direct run/test operations are available through the existing allowlisted tool runner; configured run_profile requires allow_handoff=true. A task must inspect the current project configuration/schema rather than assume every test command is available.
- handoff_commit_push is a distinct constrained operation: the selector must be handoff:<id>, the destination branch must be chatgpt/*, and the remote must match the trusted repository binding. It rejects unstaged changes and untracked files; only the staged source changes are committed/pushed. The exact commit SHA and changed paths are returned.
- Nested Source Handoff, managed_worktree, canonical worktree capture/reconcile, canonical sync/switch actions and host actions are denied from a Handoff. Do not treat all project_action operations as Handoff-capable.

source_handoff_list is the bounded read-only lifecycle inventory. Automatic/explicit GC is conservative: only inactive clean worktrees with HEAD reachable from a Git ref, or already-missing worktrees with metadata remaining, qualify for cleanup. Dirty worktrees remain review-only even when changes appear subsumed. lastUsedAt is refreshed on resolution; opportunistic staging cleanup considers only cleanup-safe entries older than one hour and removes a bounded count. Dirty work is not age-deleted. Keep an accepted/pushed Handoff until no continuation is needed, then use the existing cleanup operation if appropriate.

## Native managed worktrees and provider authorization

native_managed_worktrees.py verifies task_ref by resolving it in the native thread store and requiring its recorded cwd to equal the canonical project root. It obtains work_id from DevCoveer process context and refuses a missing or malformed work ID. The lifecycle receipt binds task_ref, worktree and work_id; create/adopt/status/finish must continue with the same work ID. Create fetches origin’s advertised default branch, verifies the fetched commit against the remote HEAD and creates from that exact base without switching/resetting the canonical checkout. A create request cannot supply an arbitrary expected branch/HEAD; adopt is for an already registered exact Git worktree.

The native thread/work ID checks prove that the provided native session and work context match the project. The native-thread store and work ID do not cryptographically authenticate the MCP caller; only the current bridge-injected identity is valid. Native managed worktrees are therefore appropriate for an explicitly authorized native Codex task that needs parallel task-owned write isolation, not for a Launcher job that has no native thread. A Launcher job/chat ID is not a native thread UUID and must not be copied into task_ref. The connected start_task contract defaults to OpenCode when provider is omitted. provider=codex requires explicit owner task-level authorization, and DevCoveer never silently falls back from OpenCode to native Codex. continue_task continues an existing native thread; it does not create authorization for unrelated work.

## Identity and authority map

| Identifier | Issuer / scope | Meaning | Authority |
|---|---|---|---|
| Goal ID | Goal Memory | Long-lived observable product outcome | Canonical Goal Memory outcome |
| Goal Memory Task ID + revision | Goal Memory | Bounded durable work item and its current specification | Canonical Goal Memory task authority |
| Goal Memory attempt / checkpoint | Goal Memory | One bounded execution window and append-only proof of a completed work unit | Canonical continuity and acceptance evidence |
| Launcher job_id / chat_id | ChatGPT Task Launcher | Delivery/execution window and conversation identity | Launcher execution receipt only |
| Launcher request_id | Task Launcher request | Stable external request correlation / idempotency input | Launcher request namespace only |
| DevCoveer task_ref | Native DevCoveer thread store | Exact native thread UUID bound to one project | Valid only in the native managed-worktree route |
| DevCoveer work_id | Direct Ops process/work context | Durable DevCoveer work context; managed-worktree owner key | DevCoveer execution ownership only |
| Source Handoff handoff_id / handoff:<id> | Source Handoff helper | Resolved isolated Git workspace selector | Workspace reference, not Task/claim/lease |
| Direct Ops operation_id | Direct Ops receipt store | Exact deterministic mutation attempt and readback key | Operator operation receipt |
| DevCoveer job_id | Direct job runner | Long-running command/build/test job | Tool job receipt; not Launcher job_id |
| Git branch / HEAD / workspace digest | Git and Direct Ops probe | Exact source revision and workspace state | Source provenance/revision fence |

Goal Memory’s accepted task lifecycle and control design assign Task/revision and attempt/checkpoint authority to Goal Memory. The proposed logical mapping includes work_items/work_item_revisions, role_claims, work_item_attempts, work_item_checkpoints and domain_events; role_worktree_bindings is the existing logical role-to-preferred-checkout reference, while DevCoveer remains the physical workspace manager. These are design mappings, not proof that all corresponding database tables or runtime tools are deployed. External DevCoveer refs should be stored in the existing attempt/checkpoint and role-worktree binding contracts as provenance, not promoted to Goal Memory Task IDs or mirrored into a second task registry.

The proposed attempt records exact native Launcher/provider operation references without replacing their state machines. Checkpoints retain stable work-unit identity and durable artifact/source refs. A role_worktree_binding may remember the preferred checkout route/ref across windows, but the physical directory and its native ownership remain DevCoveer’s responsibility. Do not add a separate Handoff or DevCoveer workspace registry to Goal Memory.

## RKB Comments failure reconstruction

### RKB-FIOO-007

Its first Launcher one-shot (job 3580d162-36f0-4696-9320-0fede1d43346; chat 6b34148a-5b90-83eb-947f-6ad7c584f881) correctly refused to write to the dirty/protected canonical root or another task’s existing Handoff. It also correctly refused to synthesize a native task_ref from the Launcher chat ID. Those are valid safeguards.

The over-requirement was treating managed_worktree as the only possible write workspace. The same canonical index later states that the FIOO sponsor may use the legacy exact-base stage_source_handoff route and returned handoff:<id>, preserving the native task_ref rule for managed_worktree without applying it to every Launcher task. The index's “workspace_key not yet live” sentence is now stale: current DevCoveer main has the key, the PR that added it is merged, and the source/schema supports it. The RKB task remains an RKB-owned implementation/acceptance responsibility; this Goal Memory analysis did not resume or mutate it.

### RKB-MAIN-004

Its earlier pre-edit failure similarly does not authorize a Launcher ID to become native task_ref. The later RKB handoff explicitly supersedes that task_ref-only blocker with Source Handoff for a future ChatGPT executor. The remaining M004 blocker is separate: the RKB task packet records a complete project-scoped inventory with host_binding=false and runtime(node)/runtime(opencode) denied as target_denied: runtime is not registered, leaving the native OpenCode plugin API/version and focused test command unavailable in that RKB project binding at the recorded observation. This is not proof that OpenCode is globally absent.

The current RKB index and its referenced Handoff contain stale status text for PR #195 (OPEN/DRAFT/UNMERGED) even though a fresh GitHub PR read says CLOSED/merged=true and current DevCoveer main contains the merged code. No RKB live project probe, runtime mutation or source update was made here, so the *current* RKB project runtime binding and whether M004’s runtime blocker has since changed remain UNKNOWN. The RKB owner should reconcile its own evidence/index in that repository; this cross-project stale note is not a Goal Memory implementation task.

## Failure and recovery semantics

Direct Ops wraps mutating project actions in recorded_call. The current process recovery store maintains operation_id, project/cwd, plane, operation, request_key, specification digest, work_id/incident context, start/finish and terminal/uncertain state. It claims the request before effects, caches the completed result after execution and does not hold a lock across the side effect. After a timeout, lost response or interruption, inspect recovery_snapshot and the exact operation/job/worktree receipt; do not invoke the action again merely because the caller did not receive a response. recovery_snapshot is read-only and does not automatically retry.

Long-running run_tool calls use the separate DevCoveer job receipt/result path and expose source state before/after. The job runner's job identity must not be confused with the Launcher job_id. Source Handoff lifecycle inventory and native managed-worktree lifecycle inventory remain separate views; neither is a substitute for Goal Memory attempt/checkpoint history.

## Goal Memory and GM-0544 architecture requirements

The smallest supported contract is to retain Goal Memory as the one product task authority and use DevCoveer as the existing development operator:

1. Select the route before writing, using the matrix above. Record the resolved project, physical workspace route, base SHA, branch/HEAD, dirty/digest observation and why this route preserves the task’s ownership boundary.
2. For Direct Ops, store actual operation_id and any long-running DevCoveer job_id, exact request key, result state and same-operation readback.
3. For Source Handoff, store exact handoff_id/selector, base SHA, optional workspace-key hash/correlation provenance, patch SHA, reused/baseOnly flags, current workspace HEAD/digest and final Git branch/commit. The workspace key must be stable for one continuation and distinct for independent Task attempts; the Handoff ID itself is never an ownership claim.
4. For native managed_worktree, record actual bridge-provided task_ref/work_id and lifecycle receipt only when this route is genuinely used. Absence of native task_ref is normal for a Launcher executor and must not by itself block it.
5. On ambiguous operations, read operation_get/operation_result/recovery_snapshot and exact source state before retrying. Record UNKNOWN until the original side effect is reconciled; do not duplicate or assume success.
6. Continue the same logical Task across recurring windows from Goal Memory's attempt/checkpoint and role_worktree binding; use actual DevCoveer refs as external evidence. Preserve dirty work; do not introduce a second role/workspace queue or lease.
7. Keep this integration on the development/operator side. Nothing in the source audit creates a production requirement for the deployed Goal Memory MCP to embed, proxy or depend on DevCoveer.

GM-0544 must turn these requirements into a normative contract, with sequence diagrams for Direct Ops, ChatGPT patch→Source Handoff→OpenCode, and explicitly authorized native-Codex managed_worktree flows; clean/dirty/parallel/overlap/unknown/recovery cases; the no-false-BLOCKED rule; exact Goal Memory attempt/checkpoint fields; and an explicit backward-compatible decision that avoids a second registry. GM-0406 remains the existing preferred role/worktree continuity implementation; GM-0501 covers route, identity, fencing and collision regressions; GM-0505 covers recurring-window continuity; GM-0518 covers end-to-end evidence trace. No new Goal Memory task is required by these findings.

## Explicit UNKNOWNs and limits

- No current live RKB project host/runtime probe was run. The freshness of the RKB project-scoped Node/OpenCode binding observation after its recorded packet time remains UNKNOWN.
- The current DevCoveer source, dynamic operation schema and this window's accepted base-only workspace_key stage are verified; the source-inspected replay/collision test cases were not rerun in this analysis window.
- No Goal Memory runtime PG migration, Task tool, native provider, Kaggle, BGE, database transaction, deployment/readiness or manual ChatGPT MCP connection was exercised.
- This analysis adds no DevCoveer or RKB code, does not alter provider credentials, host bindings or runtime, and does not claim end-to-end product acceptance.

## Source index

- Codex DevCoveer current main: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/tree/main
- Source Handoff implementation: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/runtime/source_handoff.py
- Direct action schema/guards: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/runtime/direct_actions.py
- Native managed worktrees: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/runtime/native_managed_worktrees.py
- Source Handoff contract: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/docs/source-handoff-p0.md
- Native worktree contract: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/docs/managed-native-worktrees.md
- OpenCode/default provider contract: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/docs/default-opencode-and-source-handoff.md
- RKB Comments current index and task packets: https://github.com/onedayonemasterpiece/rkb-comment/tree/main/docs/operations
- Goal Memory task lifecycle and record mapping: https://github.com/onedayonemasterpiece/goal-memory-mcp/tree/9a857a452637499e13b74d9b68f224c93dc8f9a7/docs/design

## Verification

This is an analysis deliverable; no code-test acceptance applies. Acceptance requires the complete artifact readback, the exact source pins above, and a canonical register/Worklog update on main. The analysis does not turn the source-inspected tests into a claim that they passed in this window.
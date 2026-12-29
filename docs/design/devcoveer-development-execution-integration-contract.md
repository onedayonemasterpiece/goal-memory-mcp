# Goal Memory × Codex DevCoveer — development execution and workspace-binding contract

**Task:** GM-0544 / revision 1  
**Status:** ACCEPTED architecture decision; implementation, runtime and deployment acceptance are not implied  
**Decision date:** 2026-12-29  
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`, default branch `main`  
**Canonical source checkpoint:** `3ea21e101e11e046420eb642e8e1e668a5893772`  
**Dependencies:** GM-0008, GM-0010, GM-0014, GM-0105, GM-0112, GM-0210, GM-0408 and GM-0543; all are ACCEPTED in the current canonical register.  
**Parent / discovery:** GM-0543, accepted analysis at `docs/research/devcoveer-development-routing-and-task-binding-analysis.md`, blob `b1e8d465c21b621bb0928aef2ba20c5cfc8796bd`.

## 1. Decision and scope

Goal Memory is the sole product authority for Goals, Tasks, Task revisions, attempts, checkpoints, claims, owner decisions and their acceptance. Codex DevCoveer is the existing development-time operator used to resolve the correct project/workspace and perform repository reads, writes, tests and Git operations. Native ChatGPT Task Launcher and DevCoveer receipts are external execution evidence. They are never Goal Memory Task IDs, revisions, claims or a second backlog.

Use the smallest of the already supported routes that preserves the correct repository, physical workspace, current Task/claim revision, writer ownership and reproducible evidence:

1. **Resolved selected checkout + Direct Ops** is the normal route for sequential deterministic reads, bounded edits, tests and Git operations.
2. **Source Handoff** is the isolated route for a ChatGPT-authored exact patch, or for an exact clean base-only workspace when isolation is required.
3. **OpenCode through `start_task`** is a delegation choice when work genuinely needs agent reasoning/execution beyond typed operations. It can operate on the selected project or the returned `handoff:<id>` selector.
4. **Native `managed_worktree`** is a narrow exception for explicitly authorized parallel native-Codex work, with a real native `task_ref` and matching bridge-provided `work_id`.

A Launcher window does not need a native DevCoveer `task_ref`. The absence of that ref is normal for ChatGPT-originated windows and is not, by itself, a blocker. A denial on one route is not proof that all routes are unavailable. Conversely, try another route only when its project identity, workspace ownership, revision fence and operation evidence are actually safe.

This is a development/operator contract. Do not embed a DevCoveer client/server in the deployed Goal Memory runtime or make production availability depend on DevCoveer. Goal Memory continues to own its own PostgreSQL database, migrations, runtime, backup/restore and domain lifecycle.

## 2. Simplicity and observed problem

- **Who notices:** every recurring Goal/role window that resumes or changes a Task, and each user who expects a window to continue the same task without overwriting dirty work or repeating an external side effect.
- **Concrete failure:** recorded Launcher attempts in the RKB Comments FIOO-007/MAIN-004 history correctly rejected writing into an unrelated dirty checkout and correctly refused to forge native `task_ref` from a Launcher chat ID. The false blocker was treating native `managed_worktree` as the only possible write route, even though Source Handoff and selected-checkout Direct Ops are supported alternatives. The old note that `workspace_key` was unavailable is stale: it is present in current DevCoveer main.
- **Root rule:** different identifiers and workspace APIs were conflated as if one native thread/worktree model were mandatory for all executors. The existing routes and Goal Memory's existing attempt/checkpoint records already cover the distinct responsibilities.

No new production state, flag, retry, gate, queue, registry, scheduler, lease, lock, worktree manager, broker, daemon or recovery controller is justified by this finding. The existing DevCoveer source and receipt mechanisms are sufficient for the development-time boundary.

## 3. Source-of-truth and provenance

All Goal Memory files below were read from `origin/main` at `3ea21e101e11e046420eb642e8e1e668a5893772` during this task.

| Goal Memory source | Blob / purpose |
|---|---|
| `docs/design/task-lifecycle-contract.md` | `9744a32221f6c7515fce9293db6b2428b0fc4256`; canonical Task, attempt, checkpoint, idempotency, interruption and closeout rules |
| `docs/design/role-attempt-checkpoint-mapping.md` | `7ec9b4293051381a02e2dbe38a63212cfd21bfd9`; logical role/claim/attempt/checkpoint records |
| `docs/design/worktree-contract.md` | `f8e5b82b7c6a8b233826f3de5866c4df198890f2`; logical role binding vs physical checkout ownership and dirty-state rules |
| `docs/design/worktree-tool-contract.md` | `6a30b4283a5b2eaa991684038eb0d8a05f1980de`; existing inspect/bind/continue/handoff tool boundary |
| `docs/design/control-tool-contract.md` | `e2fdecaeabe71012af711d037602a2ffba3eb20e`; typed writes, owner authority and exact revision/idempotency boundaries |
| `docs/design/dispatch-and-schedule-contract.md` | `6219023a7ab835060569ded8cf75704e7e28d139`; serial recurring Goal execution and native Launcher identity |
| `docs/goal-memory-coordination-mcp-2026-12-27.md` | `cfd82060209497f050b22bedf62bf36e1e7ac55d`; §§9, 12, 19, 48–55; outcome, engineering iteration, blocker and evidence rules |
| `docs/goal-lifecycle-modeling-2026-12-27.md` | `6c0cf8b449436d78e6a3b0052102b75f4fff9261`; G242–G300, including window continuity, document-only acceptance and false-blocker cases |
| GM-0543 source analysis | `b1e8d465c21b621bb0928aef2ba20c5cfc8796bd`; exact current execution-route findings |

The following external source was independently confirmed at its current default branch during this task:

- Codex DevCoveer `main`: `aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8`, signed commit `fix(direct-ops): scope source handoffs to launcher workspaces (#195)`.
- `runtime/direct_actions.py`: `34c8b9a48cb248bc6f702650a35c07aff69e5bb4`.
- `runtime/direct_ops2.py`: `a180cd8f308dbbf2cc2808edcd60fc9e31d396d4`.
- `runtime/source_handoff.py`: `e7796625e6a731c0c9d4d11a1c6891f34dea72f2`.
- `runtime/native_managed_worktrees.py`: `69cc77e19e859518461b42fc62af3eadc6633d67`.
- `runtime/process_recovery.py`: `8553e3c0e160db8ac446be807333c58bc18c97a2`.
- Relevant source Handoff/native-worktree docs and tests are listed in GM-0543. The source change that introduced `workspace_key` is merged in main; this is source/API evidence, not a claim that every DevCoveer runtime instance has been deployed or that its tests were rerun in this task.

The mandatory `devserver-simplicity` procedure was read from Codex DevCoveer main, skill blob `dbc6271eecf2ba12a261bdcf6f009424cc432412`. This task changes documentation only; the rule applied is to reuse the existing routes and records and not add a parallel mechanism without an observed uncovered failure.

## 4. Identifier and authority map

| Identifier | Issuer / scope | Meaning | Authority and permitted use |
|---|---|---|---|
| `goal_id` | Goal Memory | Long-lived observable product outcome | Canonical Goal identity |
| `task_id` + Task revision | Goal Memory | Bounded, revisioned work item | Canonical product task and acceptance specification |
| `attempt_id` / checkpoint ID | Goal Memory | One bounded execution attempt / durable completed work unit | Canonical continuation and proof boundary |
| `claim_revision` | Goal Memory | Current claim/ownership revision for the Task or conflicting target | Existing domain write-fencing input; not a TTL lease |
| Launcher `job_id` / `chat_id` | ChatGPT Task Launcher | Delivery/execution window and conversation | External Launcher evidence only |
| Launcher `request_id` | ChatGPT Task Launcher | Stable request/idempotency correlation | External dispatch identity; not Task or workspace ownership |
| DevCoveer `task_ref` | Native DevCoveer thread store | Exact native executor thread UUID | Valid only in the native managed-worktree path |
| DevCoveer `work_id` | DevCoveer process context | Current DevCoveer work context / native worktree owner key | DevCoveer execution evidence; not Goal Memory claim |
| Handoff `handoff_id` / `handoff:<id>` | Source Handoff | Selector for a bounded isolated Git workspace | Workspace reference only; not Task, role claim, lease or caller identity |
| DevCoveer `operation_id` / DevCoveer `job_id` | Direct Ops / command runner | Exact mutation or long-running test/build receipt | External operator evidence; DevCoveer job IDs differ from Launcher job IDs |
| Git branch / HEAD / digest | Git + DevCoveer probes | Source revision and supported workspace-state observation | Provenance and optimistic precondition, not task ownership |

Do not synthesize missing identifiers or copy one namespace into another. In particular, never set native `task_ref` or `work_id` from a Launcher `job_id`/`chat_id`, Goal/Task ID, Handoff ID or a historical thread. Store only refs actually returned by their issuer.

## 5. Route-selection decision table

| Work shape / observed state | Preferred route | Preconditions and required evidence | Refusal / non-goals |
|---|---|---|---|
| Sequential deterministic project read, bounded file edit, short test or Git operation | Resolved selected checkout + `project_probe` / `direct_ops_v2` | Resolve exact project and physical checkout; inspect branch, HEAD, staged/unstaged/untracked/conflict paths, scan completeness and tracked workspace digest; confirm the target is appropriate for this Task. Pass current `expected_head` and, where supported, `expected_workspace_digest` to guarded writes. | Do not assume a remembered path still resolves to the same checkout. Do not reset, clean, stash or silently switch a dirty checkout. |
| ChatGPT-authored exact source/documentation patch | Source Handoff with exact base and patch | Pin exact base SHA and patch bytes/SHA-256; provide an opaque, unique workspace key for this executor/attempt; preserve returned Handoff selector and terminal operation receipt; verify final branch/commit/readback. | Do not save an extra patch archive/store. Do not use another task's Handoff. Handoff ID is not a Task claim. |
| Clean isolated sequential workspace required, with no patch | Source Handoff using an empty patch and a unique workspace key | Exact existing base commit; explicit unique key; verify `baseOnly=true`, HEAD exactly equals base and the initial index/worktree are clean; use returned selector for subsequent project operations. | Do not use legacy keyless empty-patch identity for concurrent tasks: it is deterministic by project/base/patch and can reuse the same Handoff. |
| Work beyond deterministic typed operations needs delegated reasoning/execution | `start_task` on the selected project or returned `handoff:<id>` | Default provider is OpenCode; pass exact selected project/Handoff selector and continue the same Task/workspace; retain actual native DevCoveer task/work/job refs returned. | Delegation is not required for every edit/read. Never silently switch to native Codex. Provider choice does not change Goal Memory Task authority. |
| Genuine parallel native-Codex write work | `managed_worktree` | Explicit owner authorization for `provider=codex`; real native `task_ref` verified for the canonical project; bridge-injected matching `work_id`; same `work_id` for create/adopt/status/finish; verify exact head/result and readback. | Not a universal prerequisite for Launcher windows. Do not invent a task ref or work ID. |
| No existing route preserves project identity, exclusive writer ownership, revision fencing and recoverable receipts | No consequential write on that target | Record the exact failed precondition, tool/resource, error/receipt and alternatives already checked. Reconcile any ambiguous operation first. Keep other independent work moving. | Do not add a new manager, lock, queue, retry loop, transport, service or fallback identity to bypass the evidence gap. |

The choice is based on the work shape and current evidence, not a preference for a provider. The same Task can use different safe execution routes in successive attempts, but every route change is explicit in the attempt/checkpoint and does not erase the previous route's receipts.

## 6. Route contracts and sequence diagrams

### 6.1 Selected checkout + Direct Ops

```mermaid
sequenceDiagram
    participant W as Goal/role window
    participant GM as Goal Memory
    participant DC as DevCoveer project resolver / Direct Ops
    participant Git as Selected physical checkout
    W->>GM: Read current Task revision, claim, attempt/checkpoint
    W->>DC: Resolve exact project; inspect worktree list and Git state
    DC->>Git: Read branch, HEAD, dirty/untracked paths and digest
    Git-->>DC: Exact state observation
    DC-->>W: Project/workspace identity and fresh state
    W->>DC: Guarded operation(expected_head, expected_workspace_digest)
    DC->>Git: Apply exact read/edit/test/Git operation
    Git-->>DC: Result and resulting source state
    DC-->>W: operation_id / job_id and terminal result
    W->>GM: Append attempt/checkpoint evidence against current Task revision
    GM-->>W: Committed domain event / checkpoint identity
```

This is the default for ordinary sequential deterministic work where the resolved checkout is the intended and sufficiently owned workspace. The caller must pass the fresh revision fence to the guarded operation, not a prior-window value.

A dirty primary checkout remains the intended continuation target when its role binding and physical identity are verified. Dirty status alone is not a reason to create a different checkout. The tracked workspace digest does **not** fingerprint untracked files; inspect the untracked path list and scan completeness separately. If an untracked path overlaps the planned write/delete target and no existing guard proves safety, keep that target read-only.

### 6.2 ChatGPT-authored patch → Source Handoff → optional OpenCode

```mermaid
sequenceDiagram
    participant W as ChatGPT Launcher window
    participant GM as Goal Memory
    participant DC as DevCoveer Direct Ops
    participant H as Source Handoff workspace
    participant O as OpenCode (only if needed)
    W->>GM: Read Task revision, attempt and last checkpoint
    W->>DC: Stage exact patch(base SHA, patch SHA, workspace key)
    DC->>H: Validate base and patch; create/reuse keyed workspace
    H-->>DC: handoff_id, baseOnly/reused flags and selector
    DC-->>W: operation receipt + handoff:<id>
    W->>DC: Probe/write/test using handoff:<id>
    opt Delegated reasoning or execution is needed
      W->>O: start_task(project=handoff:<id>, exact bounded packet)
      O->>H: Work only in returned Handoff workspace
      H-->>O: Result / changed files
      O-->>W: Actual DevCoveer task/work/operation refs
    end
    W->>DC: Verify staged result, final branch/HEAD and readback
    DC-->>W: Final commit/result receipt
    W->>GM: Append route and exact refs to Task attempt/checkpoint
    GM-->>W: Committed domain event / checkpoint identity
```

Handoff identity and reuse rules:

- Current DevCoveer accepts optional `workspace_key` for `stage_source_handoff`. The key is bounded and opaque; current code stores its SHA-256, not the plaintext key. For Launcher work, the existing `chatgpt_start.request_id` is the documented correlation input.
- Distinct executor/attempt keys isolate identical project/base/patch inputs. Replaying the same project/key/base/patch returns the same Handoff workspace and preserves edits already made there. Reusing the key with a different base or patch fails closed.
- Without a key, legacy identity is deterministic from project ID + base SHA + patch SHA. Equal inputs can resolve to the same Handoff. This is replay behavior, **not** one-Handoff-per-Task allocation or exclusive ownership.
- The returned `handoff:<id>` must be passed as the project selector for all subsequent Handoff-capable probes/actions/tests. A raw arbitrary path is not a substitute.
- Source Handoff is a bounded transport/workspace, not a full canonical checkout. Host actions, nested Handoffs, managed worktrees, canonical checkout reconciliation/switching and other explicitly denied operations remain unavailable there. Handoff commit/push is constrained to its trusted remote and `chatgpt/*` branch and only accepts the staged patch.
- A Source Handoff remains detached for publication. Do not create or switch to the destination branch locally: Git refs are shared by linked worktrees, so a sibling workspace may already have that branch checked out. Commit from detached HEAD and use the existing trusted, non-force push to the exact remote ref. On replay after an ambiguous acknowledgement, require the exact Handoff baseSha to be an ancestor of the current commit before pushing again; never force-push or rewrite another worktree's branch.
- If the installed runtime returns branch_exists because a sibling linked worktree holds the destination branch, preserve both workspaces and classify the existing publish operation as defective rather than as missing task identity or workspace ownership. Reconcile exact Handoff bytes and remote head; any alternate guarded publication path must preserve the expected old remote SHA and verify the resulting remote ref.
- The 2026-12-29 incident and pending runtime correction are recorded in the Source Handoff publication case study. DevCoveer PR #196 (d0268b076f2778deba041d84aa0b1275bf429b97) passed CI (602 passed, 6 skipped) but remains OPEN/DRAFT/UNMERGED; do not imply that the live runtime already contains it.
- A Handoff used for one patch/attempt does not replace a durable `role_worktree_bindings` entry for an existing dirty physical checkout. Record Handoff references in the corresponding attempt/checkpoint; do not silently promote them to a permanent role binding.

### 6.3 Explicitly authorized native-Codex managed worktree

```mermaid
sequenceDiagram
    participant Owner as Authorized owner
    participant W as Goal Memory executor
    participant GM as Goal Memory
    participant DC as DevCoveer native-worktree API
    participant N as Native Codex thread
    Owner->>W: Explicitly authorize native Codex for this Task
    W->>GM: Read Task revision, claim revision and intended isolation
    W->>DC: Request managed_worktree with real task_ref
    DC->>N: Resolve native thread and verify project cwd
    N-->>DC: Verified task_ref
    DC->>DC: Read bridge work_id; bind lifecycle to same work_id
    DC-->>W: Exact worktree + native receipt
    W->>GM: Record actual task_ref, work_id and workspace refs
    W->>DC: Continue/finish same work_id with exact expected head
    DC-->>W: Final operation/worktree readback
    W->>GM: Checkpoint same Goal Memory Task revision and claim
```

Only the actual native thread store can establish `task_ref`, and only the active bridge process context supplies the matching `work_id`. The same work ID is used for create/adopt/status/finish. Native managed worktrees are for real parallel native-Codex work, not an ordinary Launcher job. `provider=codex` requires explicit owner authorization; DevCoveer defaults to OpenCode when provider is omitted and does not silently fall back.

## 7. Goal Memory attempt/checkpoint evidence

Use existing records, not another execution registry.

| Existing Goal Memory record | Evidence to retain when applicable |
|---|---|
| `work_item_revisions` | Exact Task revision, scope, deliverable, non-goals and acceptance criteria; immutable source/provenance |
| `role_claims` | Exact current claim revision for the conflicting Task/write target; not a TTL lease and not replaced by a workspace key |
| `work_item_attempts` | Attempt ID; Task ID/revision; role key and claim revision; window/provider identity; actual Launcher job/chat/request refs when present; selected route kind; project/repository identity; start/terminal classification; actual DevCoveer refs returned |
| `role_worktree_bindings` | Existing logical project + role → preferred physical checkout pointer: stable worktree ID, repository/root, host/runtime identity, path, branch, registered/observed HEAD and last verified status |
| `work_item_checkpoints` | Stable completed unit key and digest; Task/revision/attempt/claim-revision; artifact/source refs and readback; route/workspace provenance; actual Handoff/native/Git/operation refs used by this unit |
| `domain_events` | The atomic domain mutation, actor, exact entity/revision, request identity/digest and committed outcome used for idempotent reconciliation |

For a selected-checkout attempt, record the actual resolved worktree ID/host identity/path, branch, base and before/after HEAD, current tracked digest, staged/unstaged/untracked/conflict paths, scan completeness and the exact operation/job receipts. A digest that excludes untracked files must never be described as a complete dirty-state fingerprint.

For a Handoff attempt, record the returned Handoff ID and selector, exact base SHA, patch SHA-256, `baseOnly`/`reused` facts, workspace key correlation/hash where available, resulting branch/HEAD and actual final operation/readback. Never store or infer a native task ref from the Handoff.

For a native managed-worktree attempt, record only the actual bridge-provided `task_ref` and `work_id`, plus the lifecycle receipt, exact worktree and finish/readback facts. Do not populate those fields with Launcher or Goal Memory IDs.

Fields are optional by route: omit non-applicable identifiers rather than inventing placeholder IDs. Preserve UNKNOWN with its source/time/reason; do not convert it into a false status or a fabricated successful receipt.

## 8. Continuation, idempotency and ambiguous outcomes

A Task is long-lived; a window/attempt is disposable. A new window reads the current Goal/Task revisions, owner requirements, dependencies, claim, existing preferred-worktree binding, attempts/checkpoints and exact external receipts. It continues the same unfinished work unit and skips accepted units.

For a timeout, lost response or interruption:

1. Identify the exact original request/operation/job/Handoff/native-worktree reference, not a replacement ID.
2. Read the corresponding DevCoveer operation/job/recovery or Handoff/native-worktree lifecycle receipt and current source state. `recovery_snapshot` is a read-only reconciliation view; it does not retry the operation.
3. Reconcile an unknown result before any repeated consequential action. A completed external effect whose Goal Memory checkpoint was lost is recovered by domain/artifact readback and a checkpoint referencing the original result, not by repeating the effect.
4. Revalidate the current Goal Memory Task revision and claim revision, physical workspace identity and supported HEAD/digest preconditions before continuing.
5. If the operation is still queued/running/ambiguous, do not launch a duplicate. Continue independent safe work in other targets.

Use the same stable request/idempotency identity for replay of the same logical operation and unchanged payload. A different payload under the same key is a conflict. An uncommitted local unit may be redone only when the existing receipts establish that no consequential side effect or durable commit occurred. A Goal Memory database commit, domain event, Launcher delivery, model start, provider terminal result, filesystem update and Task checkpoint are distinct evidence facts.

## 9. Failure, overlap and no-false-BLOCKED matrix

| Condition | Required result | Must not do |
|---|---|---|
| Launcher window has no native `task_ref` | Use selected checkout + Direct Ops or a safely keyed Source Handoff, if their conditions pass | Do not synthesize native task_ref/work_id or mark the Task blocked only for missing native identity |
| Canonical checkout is dirty but correctly bound and addressable | Continue there after fresh inspection and safe preconditions | Do not clean/stash/reset/switch merely to get a clean status |
| Tracked digest is current but an untracked path overlaps the write | Keep the affected path/target read-only unless an existing guard proves safety; continue independent work | Do not claim the digest protects untracked content |
| Selected checkout is foreign, wrong project, inaccessible or its ownership is uncertain | Refuse that route before writes; check the supported Handoff route if its exact base/ownership can be proven | Do not write to the wrong checkout or assume same-looking path is the same worktree |
| Two Tasks or windows need the same mutable workspace/key | Require an existing Task/claim/target ownership boundary that proves one writer; use distinct keyed Handoffs only for genuinely separate attempts | Do not share one Handoff key across independent writers or add a new lease/lock |
| Handoff is replayed with same key/base/patch | Continue the same isolated workspace after fresh state/readback | Do not reset/replace the existing workspace |
| Handoff key collides with different base/patch | Fail closed for that Handoff and reconcile the identity; select a new route/key only for a genuinely new authorized attempt | Do not overwrite or silently recycle the Handoff |
| Keyless Handoff resolves equal project/base/patch inputs | Treat it as shared deterministic replay, not exclusive ownership | Do not assume one Handoff per Task |
| Guarded Direct Ops write reports stale HEAD/digest | Re-read the same target and reconcile the mismatch | Do not switch to a different checkout just to pass the guard |
| Direct Ops response is lost / result unknown | Read the original operation/request receipt and artifact state | Do not retry with a new request key or assume the effect failed |
| Native worktree request lacks real task_ref or bridge work_id | Refuse native route; use another proven route if safe | Do not invent IDs or silently fall back to another provider |
| No route preserves correct identity, ownership, revision fence and readback | Keep that target read-only and record the precise evidence gap; continue disjoint work | Do not report the whole Goal blocked or create replacement infrastructure |

A route refusal becomes `BLOCKED_OWNER` only if an actual owner-only permission, decision or manual action is the remaining prerequisite. Tool-schema rejection, missing native thread identity in a Launcher window, dirty status alone or one unavailable route is not an owner blocker. UNKNOWN is an evidence condition stored with source/time/reason, not a new task status that waits for a person.

## 10. Integration with existing contracts and implementation ownership

| Existing contract / task | Required relationship |
|---|---|
| GM-0105 `task-lifecycle-contract.md` | Remains authoritative for Task revision, attempt, claim, checkpoint, lost-ACK reconciliation and closeout disposition |
| GM-0210 `role-attempt-checkpoint-mapping.md` | Remains authoritative for logical record mapping and transaction/idempotency boundaries |
| GM-0107 `worktree-contract.md` and GM-0113 `worktree-tool-contract.md` | Remain authoritative for persistent role-to-physical-checkout binding, inspection, dirty-state continuity and exact tool schemas |
| GM-0106 `dispatch-and-schedule-contract.md` | Launcher job/chat/request refs remain external delivery/execution receipts; recurring Goal remains the serial-progress path |
| GM-0405 | Add only the actual execution route and returned refs to successor packets; do not infer native task/work IDs |
| GM-0406 | Implement/read back the existing preferred role-worktree binding through supported DevCoveer routes; preserve dirty/untracked state |
| GM-0501 | Test route selection, Handoff key collision/replay, Launcher/native identity separation, revision fencing and stale-write refusal |
| GM-0505 | Verify same-role/cross-window continuation with exact workspace and Task/attempt/checkpoint receipts |
| GM-0518 | Assemble the exact execution route, workspace, operation, provider and readback chain into the end-to-end evidence trace |

No new Goal Memory task is created by this architecture. The uncovered implementation and test outcomes already have owners in GM-0405/0406/0501/0505/0518; database/domain implementation remains with the existing GM-0015/0016 and relevant Task/runtime tasks. Their statuses are not changed by this design acceptance. A later source or runtime finding that demonstrates a distinct uncovered product requirement must be registered under the normal canonical task-discovery rule.

## 11. Backward compatibility and migration

This design does not require a DevCoveer API change: the current DevCoveer main already supports the required `workspace_key` in the dynamic Direct Ops schema and routes it to Source Handoff. Do not change the RKB repository, DevCoveer code, a host binding, credentials or runtime as part of this contract.

Implementation is additive over the existing Goal Memory domain records and tool contracts:

1. Continue to accept ordinary Launcher attempts without native task refs.
2. Keep the existing Task/claim/checkpoint authority and append only actual route receipts to the existing records.
3. Preserve existing selected-checkout and Handoff operations; do not reinterpret historical keyless Handoffs as exclusive.
4. Enable native managed-worktree only for an explicitly authorized real native-Codex task.
5. Keep the bootstrap Markdown register as the sole task backlog until the accepted runtime Task Register is implemented and migrated. Do not mirror DevCoveer tasks or create a second work queue.

No new production endpoint, MCP tool, DevCoveer dependency, PostgreSQL table, role/workspace service, Launcher mode or scheduler is required by GM-0544. Any future API addition must first demonstrate a concrete missing property that cannot be represented through the existing attempt/checkpoint and worktree tool contracts.

## 12. Verification boundary and closeout

**Design acceptance:** the full artifact is the canonical deliverable. It is reviewed against GM-0543's current-source evidence and the accepted Goal Memory Task, role, workspace, control and dispatch contracts. This is a document-only capability; the architecture milestone does not require an artificial Kaggle run.

**No code test applies:** this task changes no executable code, package, migration or runtime. DevCoveer source/tests were inspected and current main/source pins were verified, but the source test suite was not rerun here. Do not convert source inspection into a test PASS.

**Not proven by this artifact:** Goal Memory PostgreSQL schema or atomic claims, runtime Task tools, actual cross-window persistence, provider execution, Handoff operation in every runtime, native-Codex deployment, Kaggle/PG availability, production deployment/readiness, real restore/recovery, BGE indexing/search, throughput or the owner's manual ChatGPT MCP connection. Existing tasks own those gates; mocks/fakes, if later used, remain synthetic local evidence.

### Simplicity self-check

| Element | Concrete failure / gap | Existing mechanism checked | Decision |
|---|---|---|---|
| Execution route selection | Launcher windows were incorrectly blocked by a native-only workspace assumption | Current Direct Ops, Source Handoff and native managed-worktree contracts | Reuse the three routes; no new route |
| Workspace identity | Equal keyless Handoffs can be reused; Launcher and native identities differ | Existing `workspace_key`, task_ref/work_id validation and Goal Memory attempt records | Record correct existing refs; no lease/registry |
| Handoff publication | A destination branch can already be checked out in a sibling linked worktree | Existing detached Handoff plus trusted non-force Git push; local branch creation is unnecessary and collides in the shared Git dir | Commit from detached HEAD; validate base ancestry on replay; no new route |
| Stale-write protection | Tracked digest excludes untracked files; stale HEAD can overwrite wrong source state | Existing expected_head/expected_workspace_digest plus untracked enumeration and Task/claim revision guards | Use existing guards; read-only on uncovered overlap |
| Lost response | Repeating an unknown operation can duplicate effects | Existing operation/job recovery and native idempotency receipts | Reconcile original identity; no retry controller |
| Cross-window continuity | A window report is not durable Task progress | Existing Goal Memory attempts/checkpoints and role_worktree_bindings | Persist actual refs there; no journal/backlog |

- **Added production lines:** 0.
- **Deliberately not added:** service/client, queue, registry, second task database, scheduler, lock/lease, retry or recovery controller, native identity fallback, production DevCoveer dependency.
- **Changed executable files:** none.
- **No follow-up task:** all material implementation, test, continuity and evidence-trace gaps have existing owners GM-0405, GM-0406, GM-0501, GM-0505 and GM-0518; no distinct architecture gap was found.

### 12.1. Post-acceptance implementation evidence — 2026-12-29 UTC

The accepted three-route architecture remains valid and still requires no new DevCoveer API/schema or Goal Memory production dependency. A later real RKB executor exposed a defect in the existing handoff_commit_push implementation: it attempted to create a local target branch from a detached Source Handoff, but that branch ref was already checked out in a sibling linked worktree. The exact failure, one-time guarded recovery and candidate fix are recorded in the Source Handoff publication case study.

The narrow correction is DevCoveer PR #196, candidate head d0268b076f2778deba041d84aa0b1275bf429b97. Full CI run 52626061927 completed successfully (602 passed, 6 skipped, 1 warning). At this evidence snapshot PR #196 remains OPEN/DRAFT/UNMERGED; no production deployment or live-host verification is claimed. GM-0501 owns the linked-worktree regression, and GM-0518 owns the publication-to-remote-readback evidence trace. No new Goal Memory task, scheduler, queue, lease, workspace manager or alternate tool route is created by this incident.

## 13. Source index

- Goal Memory current main: https://github.com/onedayonemasterpiece/goal-memory-mcp/tree/3ea21e101e11e046420eb642e8e1e668a5893772
- GM-0543 accepted analysis: https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/3ea21e101e11e046420eb642e8e1e668a5893772/docs/research/devcoveer-development-routing-and-task-binding-analysis.md
- Goal Memory Task lifecycle: https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/3ea21e101e11e046420eb642e8e1e668a5893772/docs/design/task-lifecycle-contract.md
- Goal Memory worktree contract: https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/3ea21e101e11e046420eb642e8e1e668a5893772/docs/design/worktree-contract.md
- Codex DevCoveer current main: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/tree/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8
- Source Handoff implementation: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/runtime/source_handoff.py
- Direct Ops validation/routing: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/runtime/direct_actions.py
- Native managed worktrees: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/runtime/native_managed_worktrees.py
- Mandatory simplicity skill: https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8/skills/devserver-simplicity/SKILL.md

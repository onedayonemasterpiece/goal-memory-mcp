# Worktree MCP tool contract — GM-0113

| Field | Value |
|---|---|
| Task | GM-0113 / revision 1 |
| Status | Accepted design contract; implementation and live continuity are not implied |
| Date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Dependencies | GM-0010 and GM-0107 ACCEPTED |
| Normative inputs | GM-0010 worktree continuity audit; GM-0107 role-bound worktree contract; GM-0105 task lifecycle; GM-0102 canonical record mapping; GM-0103 MCP bootstrap contract |

## 1. Simplicity plan and decision

- **Who notices / how often:** every recurring Goal role executor and the operator when a Task resumes, a role changes its preferred checkout, or work is handed to another window.
- **Concrete gap:** GM-0010 established that existing host tools can discover and protect physical Git worktrees, but their managed-worktree ownership is a native task/thread UUID. They do not persist the Goal Memory `project_id + role_key → preferred worktree` relationship. GM-0010 observed one clean addressable Goal Memory checkout and no current lost-work or duplicate-writer incident; this is a documented continuity capability gap, not a claim that data was lost.
- **Root cause / smallest rule:** physical workspace identity and the long-lived role binding have different owners. Store the logical binding in Goal Memory's existing PostgreSQL control state and reuse DevCoveer's existing Git/worktree operations for physical observations and guarded actions.

The fixed Goal Memory MCP tools are `worktree.inspect`, `worktree.bind`, `worktree.continue` and `worktree.handoff`. They are typed projections/mutations over existing Goal Memory records and existing DevCoveer operations. They do not create a second worktree manager, registry service, lease/lock, queue, scheduler, daemon, cleanup controller, database, or host protocol.

## 2. Ownership and existing mechanisms

Goal Memory's own PostgreSQL records remain authoritative for the logical association and domain evidence:

- `role_worktree_bindings`: primary/secondary preferred-worktree references for an exact `project_id + role_key`;
- the existing project/workspace registration data: stable `worktree_id`, repository identity/root, host/runtime identity, physical path, branch/ref, registered/observed HEAD, verification time and provenance;
- `role_claims`, `work_items`, `work_item_revisions`, `work_item_attempts` and `work_item_checkpoints`: responsibility, Task revision, attempt and continuation evidence;
- `domain_events`: committed binding/checkpoint changes and scoped idempotency receipts.

These are the accepted logical record names from GM-0102/GM-0107, not a claim that the tables or MCP service already exist. Do not copy this domain state into DevCoveer work/operation journals or semantic memory.

The host-side mapping is:

| Need | Existing DevCoveer operation | Boundary |
|---|---|---|
| Discover worktrees | `project_probe.worktree_list` | Returns Git worktree registrations. A path is normally addressable through the project resolver only when it is a direct child under `/home/dev/projects`; the response carries addressability metadata. |
| Fresh checkout state | `project_probe.git_state` | Reads branch, HEAD, staged/unstaged/untracked/conflict paths, upstream/ahead/behind, tracked-workspace digest, scan completeness and whether state changed during observation. |
| Compare an external Git worktree | `project_probe.worktree_compare` | Compares the exact registered worktree with a target ref and can include untracked paths. It is not a generic arbitrary-path reader. |
| Guard local project writes | Existing `project_action` operations | Accept `expected_head` and `expected_workspace_digest`; the latter covers tracked state and excludes untracked files. |
| Preserve dirty current work | `project_action.capture_handoff` | Captures selected paths and optionally untracked files in the existing isolated source-handoff mechanism. |
| Preserve a detached external worktree | `project_action.worktree_capture_handoff` | Captures an exact external Git worktree and records source worktree, HEAD, base and overlay digest. |
| Reconcile a captured external worktree | `project_action.worktree_reconcile` | Existing guarded convergence only; not a normal role-binding or continuation operation. |
| Task/thread-owned isolation | `project_action.managed_worktree` | `create/adopt/status/finish` is keyed by exact native task/thread UUID. It is not keyed by a persistent Goal Memory role. |

**Addressability is a hard precondition, not a label.** A stored absolute path or a matching directory name does not prove that the receiving runtime can open the same filesystem object. A candidate is bindable only after the current host resolver and Git worktree inspection establish the exact repository, host/runtime, physical path, branch, HEAD and addressability. A managed worktree outside the normal project resolver is not automatically a valid role-continuation target.

## 3. Shared rules for every tool

1. The authenticated principal comes from trusted MCP connection/runtime context. No tool accepts `principal_id`, an owner flag, tenant identity or role permissions as caller-supplied proof.
2. The server authorizes the exact project and record before returning data or writing. `role_key` is an accountability selector, not an access-control grant. GM-0011/GM-0108 own the detailed security model.
3. All worktree reads are fresh host observations. A persisted `last_verified_at` is provenance, not current Git state. An observation must include its host/runtime identity and timestamp.
4. Empty path arrays mean verified empty only when the relevant host scan completed. A missing, truncated, inaccessible or changing observation is `UNKNOWN`, never an inferred clean tree.
5. The tracked-workspace digest excludes untracked files. Always return untracked paths and `scan_complete` separately. Never describe that digest as a complete dirty-state fingerprint.
6. No tool silently selects a secondary candidate, changes branch, stashes, commits, resets, cleans, replaces or deletes a checkout.
7. Binding writes use expected entity/binding revisions and the existing scoped idempotency key plus `domain_events` receipt in one Goal Memory PG transaction. Same key + same request digest replays the stored result; same key + different digest is rejected.
8. A PostgreSQL commit, an MCP response/ACK and an external host-operation receipt are distinct facts. After a lost response, reconcile the same key/receipt before repeating anything.

Every successful host observation includes at least:

```json
{
  "host_runtime_id": "verified host/runtime identity",
  "project_hint": "exact resolver name",
  "absolute_path": "exact physical checkout path",
  "repository_identity": "verified repository identity/root",
  "branch": "exact branch or null",
  "head": "40-hex commit or null",
  "staged_paths": [],
  "unstaged_paths": [],
  "untracked_paths": [],
  "conflict_paths": [],
  "tracked_workspace_digest": "64-hex digest or null",
  "scan_complete": true,
  "changed_during_read": false,
  "observed_at": "RFC3339 timestamp",
  "host_receipt_ref": "exact read/operation receipt"
}
```

The example is a shape, not live data or a statement that the Goal Memory runtime exists. Omit a digest when unavailable; do not fabricate one.

## 4. `worktree.inspect` — read-only role binding and candidates

**Input**

```json
{
  "project_id": "exact authorized project ID",
  "role_key": "exact role key",
  "include_secondary": true
}
```

**Behavior**

- Read the current primary/secondary binding revision from Goal Memory PG.
- Resolve each registered binding on its recorded host/runtime; verify repository identity, physical path, current resolver addressability and Git worktree registration.
- Obtain fresh branch/HEAD and dirty/untracked/conflict observations. Use `worktree_compare` when a comparison against the checkpoint/base ref is required and supported.
- Return the primary binding and secondary bindings separately. Return unbound candidates as candidates only; never promote one by ordering, recency, branch name or similarity.
- Preserve the exact reason for an unresolved binding (missing path, wrong repository, wrong host, non-addressable checkout, incomplete scan, ambiguous candidates, or unavailable host).

**Output**

```json
{
  "project_id": "exact project ID",
  "role_key": "exact role key",
  "binding_revision": 4,
  "primary": {
    "worktree_id": "stable worktree ID",
    "binding_kind": "primary",
    "repository_identity": "verified repository identity",
    "host_runtime_id": "verified host/runtime identity",
    "project_hint": "addressable resolver name",
    "absolute_path": "exact physical path",
    "branch": "feature branch",
    "registered_head": "40-hex SHA",
    "observation": {}
  },
  "secondary": [],
  "candidates": [],
  "unresolved": [],
  "observation": {
    "source": "goal_memory_pg + exact host probe receipts",
    "observed_at": "RFC3339 timestamp",
    "freshness": "CURRENT"
  }
}
```

A missing binding is represented as `primary: null`; a verified empty candidate set is distinct from a failed host query. This tool does not register a candidate, claim a Task or mutate a role.

## 5. `worktree.bind` — explicit revisioned binding mutation

**Input**

```json
{
  "project_id": "exact authorized project ID",
  "role_key": "exact role key",
  "action": "bind",
  "binding_kind": "primary",
  "candidate": {
    "project_hint": "exact addressable resolver name",
    "absolute_path": "path returned by inspect",
    "repository_identity": "identity returned by inspect",
    "branch": "branch returned by inspect",
    "head": "HEAD returned by inspect"
  },
  "expected_project_revision": 7,
  "expected_binding_revision": 4,
  "idempotency_key": "stable scoped request key",
  "reason": "short rationale and source reference"
}
```

For unbinding, `action` is `unbind`, `candidate` and `binding_kind` are omitted, and the same expected revisions and idempotency key are required. The exact permission to bind/unbind is governed by the accepted security contract; no tool input can self-declare owner authority.

**Behavior**

- Re-resolve the candidate server-side. Treat all candidate fields as untrusted selectors and require an exact match to the current host/worktree observation. The caller-supplied path is never used as an arbitrary working directory.
- Require the checkout to be addressable by the normal project tool route on the recorded host/runtime. Refuse an otherwise registered Git worktree that the next executor cannot address through that route.
- Require a complete fresh observation and exact repository/path/host/branch/HEAD match before committing the binding.
- Update the existing logical workspace registration and `role_worktree_bindings` with expected-revision/CAS semantics; append the corresponding `domain_events` receipt in the same PG transaction.
- When setting a new primary, retain the previous primary as secondary while its work remains unresolved. Do not erase its registration or contents.
- Never create a checkout as a side effect of a bind request. Task-specific isolation remains the existing `managed_worktree` operation; a resulting checkout may be bound only after it becomes independently addressable and passes the same exact inspection.
- Return the old/new binding, binding revision, exact workspace identity, fresh observation and committed domain receipt. Do not report the binding as committed before the PG transaction commits.

No filesystem deletion, branch switch, stash, commit, reset, clean or worktree creation is part of this tool.

## 6. `worktree.continue` — read-only continuation validation

**Input**

```json
{
  "project_id": "exact authorized project ID",
  "role_key": "exact role key",
  "task_id": "exact Task ID",
  "expected_task_revision": 3,
  "expected_claim_revision": 2,
  "planned_paths": ["src/module.py", "tests/test_module.py"]
}
```

`planned_paths` is optional and project-relative. The current Task revision, active attempt and role claim must match the supplied revisions; obtain these from the existing Task continuation context, not from assumptions about a Launcher lane or chat title.

**Behavior**

- Read the exact Task, current attempt/checkpoint, responsible role and claim revision. This tool never claims, starts, retries, selects or completes a Task.
- Resolve the most recent applicable checkpoint for the same unresolved Task attempt and exact Task revision before choosing a workspace. The checkpoint may carry the existing workspace reference (`worktree_id`) plus the route/receipt identity when the physical route is a Source Handoff or native task-bound worktree.
- **Task workspace takes precedence.** When that checkpoint already names a workspace, resolve that exact registered workspace first. Verify that its registration belongs to the supplied `project_id` and the checkpoint's canonical repository identity/root, and revalidate host/runtime, physical path, branch/HEAD, addressability and fresh Git state. The logical reference is the existing `worktree_id`; a Source Handoff selector/ID is route provenance, not a second Task→workspace registry.
- **Role primary is only the initial fallback.** Resolve the role's primary binding only when the Task has no applicable checkpoint workspace reference. A task checkpoint that does name a workspace must never silently fall back to another role checkout just because its saved workspace is unavailable, dirty, stale or not addressable.
- If a saved Task workspace is missing, inaccessible, belongs to another project/repository/host, or cannot be verified, return a precise refusal for that target and preserve all candidate state. Do not create a replacement checkout, restage a new handoff, or silently switch to the role primary. The caller may continue read-only investigation and unrelated work.
- Return the current `expected_head` and `expected_workspace_digest` that the next guarded project action must use. The caller must pass them through; it must not write through an old path/HEAD/digest.
- Include staged, unstaged, untracked and conflict paths plus the relevant base-to-HEAD / HEAD-to-index / index-to-worktree diff summary when the host source provides it.
- A dirty selected workspace remains the continuation target. If a planned write path overlaps an untracked path, or a required scan is incomplete, mark that target read-only rather than overwriting it based only on the tracked digest.
- A mismatch in Task revision, claim revision, checkpoint HEAD or supported workspace guard returns a refusal for that target. Re-read the same target; do not switch to a different candidate to make the check pass.

**Output**

```json
{
  "can_continue": true,
  "task": {
    "task_id": "exact Task ID",
    "task_revision": 3,
    "attempt_id": "exact active attempt",
    "claim_revision": 2,
    "role_key": "exact role key"
  },
  "workspace": {
    "worktree_id": "stable worktree ID",
    "selected_from": "task_checkpoint or role_primary",
    "repository_identity": "verified canonical repository identity",
    "host_runtime_id": "verified host/runtime identity",
    "project_hint": "addressable resolver name",
    "absolute_path": "exact physical path",
    "branch": "exact branch",
    "head": "40-hex SHA",
    "tracked_workspace_digest": "64-hex digest"
  },
  "diff": {
    "base_ref": "checkpoint/base ref or null",
    "head": "40-hex SHA",
    "staged_paths": [],
    "unstaged_paths": [],
    "untracked_paths": [],
    "conflict_paths": [],
    "scan_complete": true,
    "host_receipt_ref": "exact compare/state receipt"
  },
  "write_preconditions": {
    "expected_head": "same 40-hex SHA",
    "expected_workspace_digest": "same 64-hex digest",
    "read_only_paths": []
  },
  "refusals": []
}
```

`selected_from` records whether the exact workspace came from the Task checkpoint or, only when no Task workspace was saved, the role primary binding. `can_continue=false` must include precise refusal reasons and available candidates, but no replacement selection. The result is a validation projection, not evidence that any write, test, or task progress has occurred.

## 7. `worktree.handoff` — checkpoint exact workspace provenance

**Input**

```json
{
  "project_id": "exact authorized project ID",
  "task_id": "exact Task ID",
  "expected_task_revision": 3,
  "attempt_id": "exact active attempt",
  "worktree_id": "exact bound worktree ID",
  "expected_head": "40-hex SHA",
  "expected_workspace_digest": "64-hex tracked-state digest",
  "source_handoff_ref": "exact src_... receipt or omitted",
  "test_receipt_refs": ["exact test/job receipt IDs"],
  "idempotency_key": "stable scoped request key",
  "summary": "bounded handoff note"
}
```

**Behavior**

- Re-read the bound worktree and refuse if repository identity, host/path, HEAD or tracked digest no longer matches the supplied preconditions.
- Attach the exact workspace snapshot to the existing Task checkpoint/handoff record and append its committed `domain_events` receipt. Do not create a separate handoff registry/table.
- Record branch, HEAD, host/runtime/path identity, fresh staged/unstaged/untracked/conflict paths, scan completeness, diff/base refs, relevant test receipts and whether a source-handoff receipt was actually supplied.
- If a source-handoff was used, store its exact ID/hash; do not claim that it carries unselected paths or proves receiver access.
- Do not silently run `capture_handoff`, create a second snapshot, or move data. Capturing dirty/untracked bytes uses the existing host capture operation explicitly, before this tool, and its exact receipt is attached.
- A handoff does not finish the Task, release its claim, or change the preferred role binding.

The receiving executor must independently call `worktree.continue` and prove it can resolve the same host/runtime, repository and physical path. If it cannot, the checkpoint remains a source-side handoff; do not say that the receiver resumed on an empty or merely similarly named checkout. Record receiver verification in the existing Task checkpoint evidence, not a new coordination service.

## 8. Receipts, diff and HEAD semantics

Keep three receipt authorities separate:

1. **Host observation/capture receipt:** exact physical Git/worktree evidence from DevCoveer, including observation time, path, branch, HEAD, scan completeness, dirty/untracked paths and any diff/capture result.
2. **Goal Memory domain receipt:** the committed `domain_events` row and resulting project/binding/checkpoint revision. This is the authority for whether a domain mutation was saved.
3. **MCP delivery/ACK:** whether the caller received the response. A delivery ACK does not prove PG commit or host resource release.

A usable workspace/diff receipt includes:

- repository identity/root, host/runtime identity, absolute physical path and resolver `project_hint`;
- branch/ref, exact current HEAD and any exact checkpoint/base ref;
- staged, unstaged, untracked and conflict paths, each separately;
- `tracked_workspace_digest` labelled as tracked-only;
- scan completeness, `changed_during_read` and `observed_at`;
- exact host receipt reference for `git_state`, `worktree_list`, `worktree_compare` or capture;
- diff direction and base/target refs, plus the host-provided path/stat/hash summary when available.

The standard project-action `expected_head` means the exact HEAD of the selected physical checkout. `expected_workspace_digest` means its tracked state and excludes untracked files. The `managed_worktree` operation has a different `expected_head` meaning: the exact feature-worktree SHA validated by that task/thread-owned implementation, not a canonical project-root precondition. Never interchange the two.

For an ambiguous host operation result, read its same operation receipt/registration before retrying. For an ambiguous PG commit or lost MCP response, replay/reconcile the same idempotency key against `domain_events`; do not use a new key to bypass uncertainty.

## 9. Refusal and failure semantics

| Condition | Required result |
|---|---|
| Caller lacks project/record permission | Deny before exposing binding or workspace data. |
| No primary binding exists | Return `primary: null` and verified candidates; do not auto-bind. |
| Multiple candidates and no exact binding | Return candidates; do not guess. |
| Bound checkout is missing, wrong-repository, wrong-host or not addressable | `can_continue=false`; preserve the registration and report the exact reason. |
| Checkout is dirty but addressable | Continue against the same checkout; dirty alone is not refusal. |
| Planned write overlaps an untracked path and no existing guard proves safety | Mark the path read-only; do not overwrite/delete it. |
| HEAD or tracked digest differs from checkpoint | Refuse that stale mutation; re-read and reconcile the same target. |
| Git scan is incomplete or changes during read | Do not claim a clean/fresh snapshot; affected write target remains read-only. |
| Host create/capture outcome is ambiguous | Read the same operation receipt; do not create/capture a duplicate. |
| PG response is lost around commit | Query/replay the same idempotency key and return the recorded result. |
| Receiver cannot access the exact physical checkout | Handoff is not receiver-verified; do not substitute a new checkout. |
| A native managed worktree is keyed only by task/thread UUID | Do not treat it as a long-lived role binding without separate addressability and Goal Memory binding evidence. |

These refusals apply to the affected worktree/target; unrelated Tasks and roles continue. Destructive checkout removal is deliberately not exposed by these four tools.

## 10. Verification boundary and existing follow-up ownership

This is a source-grounded tool contract. It does not implement Goal Memory MCP tools, PostgreSQL records, host adapters, role binding, task claims or cross-window resume. No Goal Memory code changed; no product unit/contract/fault test applies to this design-only task.

Existing canonical tasks cover every identified follow-up; no new task ID or infrastructure is warranted:

- **GM-0011 / GM-0108:** identity/security boundary audit and authorization model, including who may bind/unbind a role.
- **GM-0112:** typed Task/owner-control tool contract, mutation preconditions, revision and idempotency semantics.
- **GM-0210 / GM-0406:** role/attempt/checkpoint mapping and preferred-role worktree binding implementation/readback through existing host operations.
- **GM-0511:** interrupted Task/worktree resume from a separate window, proving the same role-bound checkout and dirty state without replay/cleanup/reset.
- **GM-0501 / GM-0507:** local contract/security/regression coverage.

### Simplicity self-check

| Proposed element | Concrete gap handled | Existing mechanism checked | Decision |
|---|---|---|---|
| Four typed Goal Memory `worktree.*` operations | Existing host APIs do not expose a persistent Goal `role_key` binding or a bounded domain handoff projection. | Goal Memory `role_worktree_bindings`, Task checkpoints and `domain_events` own domain state; DevCoveer owns physical Git operations. | Keep as a narrow domain API contract; implementation remains GM-0406. |
| Exact host/HEAD/diff observation in responses | A path/name or stale HEAD alone does not prove same checkout or dirty-state continuity. | Existing `git_state`, `worktree_list`, `worktree_compare` and guarded `expected_head`/digest operations already supply evidence. | Reuse them; add no second digest, lock or scan service. |
| Receiver-side verification | A sender's local path does not prove the next runtime can access it. | Existing project resolver and worktree inspection can verify physical addressability; Task checkpoint stores the evidence. | Keep as an explicit readback; add no handoff registry or transport. |

## 11. Source evidence

Goal Memory sources at the accepted starting checkpoint:

- `docs/design/worktree-contract.md`, SHA-256 `33d3e555bd12710cb14ca894256d7576bab2a5955626fbabbf7016c0308ad6ea` (GM-0107).
- `docs/research/worktree-continuity.md`, SHA-256 `635d426752d09a4100866fe4f5c401c2cadf417c9c4fc9ce4ca2735f5f24200c` (GM-0010).
- `docs/design/task-lifecycle-contract.md`, SHA-256 `d2b8ed9b8dbeb592ceaf319156e104886c131e1f965e88454e3a22b54796aee6` (GM-0105).
- `docs/design/canonical-record-mapping.md`, SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` (GM-0102).
- `docs/design/mcp-bootstrap-contract.md`, SHA-256 `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` (GM-0103); §3.1 explicitly leaves physical worktree inspection to GM-0113.

DevCoveer source pin: `onedayonemasterpiece/codex-devcoveer-mcp`, `main` at `45ad3a365d761ea81b154cb9a812774ec93b6ae9`, independently read as the current default-branch head on 2026-12-29. Relevant source blobs:

- `runtime/workspace_selection.py`: `561612770acf57d4f963c84f38a92ce67d8b0a67` — direct-child addressability and related-worktree selection.
- `runtime/direct_probe_project_git.py`: `c8c4dcaa453324abdf71873fdf7a573691298aea` — exact Git state and worktree listing.
- `runtime/native_managed_worktrees.py`: `3651b28b18b49f810deac55c317ff74a72e26584` — task/thread-owned managed-worktree lifecycle.
- `runtime/direct_ops2.py`: `be4c051425b6b7d0910bc032e74147827d7b456d` — typed direct operations and guarded actions.
- `docs/direct-ops-2.md`: `162200a96b80ffc098159f471b4d9b0503e40356` — external worktree compare/capture/reconcile and durable receipt boundaries.

The current registered operator schema was also inspected in this window. It exposes `worktree_list`, `worktree_compare`, `managed_worktree`, `worktree_capture_handoff` and `worktree_reconcile` with their existing typed inputs. No Goal Memory-specific host operation is assumed.

**Acceptance boundary:** source and tool-interface contract only; no code, local test, PG transaction, provider/Kaggle operation, deployment, receiver-side second-window test or production result is claimed. Implementation and live continuity remain open under the existing tasks above.

# Role-bound Worktree Continuity Contract — GM-0107

| Field | Value |
|---|---|
| Task | GM-0107 / revision 1 |
| Status | Accepted design contract; implementation and live continuity are not implied |
| Date | 2026-12-29 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Dependency | GM-0010 accepted worktree-continuity source audit |
| Normative inputs | Goal Memory architecture §§10.2, 11.1–11.3; canonical record mapping; GM-0010 research; GM-0105 task lifecycle contract |

## 1. Purpose and simplicity plan

Every recurring Goal/role window must resume against the same intended physical checkout, including its branch-local and untracked work. The user notices a continuity failure whenever a window silently selects another checkout, loses access to dirty changes, or writes from a stale view.

The concrete gap established by GM-0010 is that repository resolution and Git-state guards identify and protect a physical checkout, while DevCoveer's managed worktrees are owned by native task/thread UUIDs. Neither capability supplies a durable `project_id + role_key → preferred worktree` binding for a long-lived Goal role. The root rule is therefore to keep that logical binding in Goal Memory's existing project control state and reuse the host's physical-workspace capabilities.

This is a contract, not an implementation. It adds no worktree manager, registry service, second database, lease, lock, queue, scheduler, daemon, cleanup controller, or new host protocol. The exact MCP payloads belong to GM-0113; persistence and host-operation wiring belong to GM-0406; interrupted cross-window acceptance belongs to GM-0511.

## 2. Authority and logical records

Goal Memory's own PostgreSQL control store is authoritative for the logical role/workspace relationship. The checkout remains physically managed by the existing host/DevCoveer Git capabilities. The relationship is not stored in semantic/BGE memory.

The accepted canonical record mapping already names `role_claims` and `role_worktree_bindings`. Treat the following as logical fields and constraints, not a demand to create two new tables before inspecting the actual control store.

### Workspace registration

A registration contains only the facts needed to resolve and verify the same physical checkout:

- stable Goal Memory `worktree_id` and owning `project_id`;
- canonical repository identity/root;
- host/runtime identity on which the checkout physically exists;
- absolute physical worktree path;
- branch/ref;
- registered HEAD and last-observed HEAD;
- registration and last-verification timestamps;
- registration provenance and reason.

The host identity and absolute path are part of the workspace identity. A path string alone is not proof that another runtime can open the same filesystem object. A native task/thread UUID or Launcher job ID is not a substitute for `worktree_id`.

### Role binding

A binding contains `project_id`, `role_key`, `worktree_id`, `binding_kind` (`primary` or `secondary`), bound time, and rationale/source.

- At most one primary binding exists for a given project and role.
- Any number of secondary bindings may exist for isolated parallel tasks or other explicitly retained work.
- One physical worktree may be explicitly bound to multiple roles when those roles intentionally share that checkout.
- A role binding identifies a preferred continuation target; it does not grant filesystem access, authenticate a caller, claim a Task, or serialize writes.
- Role claim/holder and worktree binding are separate facts. The role may remain the same when its preferred worktree changes; a registration does not assign a role or replace its claim.

Do not add a separate binding history service. Use the existing entity revision and domain-event/idempotency semantics defined by GM-0102/GM-0105 for consequential changes.

## 3. Resolve and inspect

Resolution is performed after the authenticated project/role context and current role claim are known.

1. Read the primary binding for the exact `project_id + role_key`; retain secondary bindings as alternatives, not silent replacements.
2. Resolve the registered physical checkout on the current host/runtime. Verify repository identity/root, absolute path, host/runtime identity and Git worktree registration/addressability. Use the existing project/worktree discovery and inspection operations.
3. Obtain a fresh Git observation after resolution: branch, exact HEAD, staged/unstaged/untracked state, conflicts, upstream/ahead/behind where available, tracked-workspace digest, scan completeness and observation time.
4. Return the selected `worktree_id`, exact path/branch/HEAD, primary/secondary role binding, fresh status summary, addressability result and the reason the binding was selected.
5. Refresh the observation at bootstrap/resume and before a consequential checkout mutation. A persisted `last_verified_at` is provenance, not a substitute for current status.

Selection rules:

- A matching primary binding wins only when its repository identity and physical path are verified and the current runtime can actually address it.
- A single project checkout with no binding is not automatically a role binding. It may be shown as an adoptable candidate, but registration is an explicit domain mutation.
- Multiple candidates without a provable role binding are returned with their exact identity/state; do not guess based on a similar name, recent activity, branch label or directory ordering.
- If the preferred path is missing, inaccessible, symlinked where the host resolver rejects it, or belongs to a different repository/host, report that exact failure. Do not claim that a same-named or empty checkout is the same workspace.
- Unregistered dirty worktrees are preserved and reported, never treated as garbage.

## 4. Dirty-state continuity and mutation preconditions

**Dirty does not mean foreign or unusable.** When the registered primary is addressable, staged, unstaged and untracked changes are valid possible work state. Resume in that same path and branch, read the relevant Task checkpoint/handoff, and preserve the changes. Do not create another checkout solely because status is dirty.

For a guarded local mutation, pass the exact `expected_head` and `expected_workspace_digest` obtained from the resolved physical checkout. A mismatch must refuse the mutation before side effects; the caller must re-resolve and reconcile the same target rather than silently switching worktrees.

Important coverage limit: the inspected DevCoveer tracked-workspace digest excludes untracked files. Therefore:

- the fresh status must separately enumerate untracked paths and scan completeness;
- the digest must never be described as a complete fingerprint of dirty/untracked state;
- when an untracked path overlaps the intended write target, do not overwrite or delete it on the basis of the tracked digest alone;
- when the existing Task/claim and host guards cannot prove that a concurrent write is safe, keep that target read-only and continue independent work. Do not add a second fingerprint, lease or generation merely to hide this gap.

For the native `managed_worktree` operation, `expected_head` has a distinct contract: it is the feature worktree SHA validated by the managed-worktree implementation, not a canonical checkout precondition. Do not conflate these two guard meanings.

## 5. Handoff and receiver addressability

A handoff involving local/uncommitted work is complete only when it identifies and preserves the exact workspace state. Its evidence includes:

- checkout/project path and `worktree_id`;
- `project_id + role_key` binding kind and host/runtime identity;
- branch and exact HEAD;
- fresh staged/unstaged/untracked status and changed paths;
- diff/stat and relevant test receipts;
- source-handoff ID/hash when a source handoff was actually created;
- whether the receiving executor runtime has independently demonstrated physical access to this same checkout.

The receiver must resolve and inspect the same physical workspace before continuing. A path existing on one host is not proof of access from another host. If the receiver cannot access it, the handoff remains incomplete; the Task must not be reported as resumed against an empty replacement checkout.

A source handoff is a transport for a captured patch, not a selector or durable identity for an existing dirty worktree. It can transfer explicitly captured content when supported, but it does not prove that uncommitted state outside the captured paths was transferred or that the original physical checkout is now addressable.

## 6. Allowed lifecycle transitions

These operations reuse the existing Git/workspace and Goal Memory control-state mechanisms. Exact tool names and schemas are specified separately by GM-0113.

| Operation | Contract |
|---|---|
| Resolve/inspect | Read the role's primary and secondary bindings; verify exact repository/path/host identity and fresh Git state; do not mutate the binding. |
| Register/adopt | Bind an already-existing checkout only after exact identity, path addressability, branch, HEAD and current dirty/untracked state have been inspected. |
| Create-and-register | Create only for a concrete independent parallel task, required isolation, incompatible branch, or confirmed unavailability/damage of the current workspace. Registration must accompany creation. Reconcile the exact host operation receipt before retrying an ambiguous create; do not create a duplicate tree after a lost response. |
| Switch primary | Change the preferred pointer to an already registered and verified checkout. Preserve the previous primary as secondary/paused while its work remains unresolved; do not delete or rewrite it. |
| Switch branch | Explicitly preflight the exact checkout. Abort when existing changes could be overwritten or invalidated. No automatic stash, commit, reset, clean or implicit branch switch. |
| Retire/unbind | Remove the role association while retaining the directory, registration and all changes. |
| Remove checkout | Separate destructive action, outside ordinary continuation. It requires fresh identity/status/association checks and explicit authorization; dirty, shared or still-bound worktrees are not eligible for implicit removal. |

Every binding transition returns the old/new binding, exact worktree identity, path/branch/HEAD, fresh status and the committed domain operation receipt. A host create/adopt and a Goal Memory binding update are separate ownership boundaries: if the host action succeeds but the domain binding is not confirmed, preserve the host receipt and reconcile it; do not report a completed binding.

## 7. Stale-writer and concurrency boundary

The worktree binding is not a mutex. The role claim is responsibility/accountability state, not a time lease or filesystem lock.

For a consequential write, the runtime must rely on the already-defined combination of:

- current Task revision and claim revision / conditional claim semantics from GM-0105;
- same-target ownership for the conflicting Task/write target;
- stable operation/idempotency identity and the canonical `domain_events` receipt;
- exact resolved checkout identity plus existing `expected_head` and `expected_workspace_digest` guards on host mutations that support them.

A later window must not write through an old path/HEAD/digest merely because it has the same role label. A stale precondition returns a conflict/refusal and triggers read-only re-resolution; it must not be “fixed” by switching to a different checkout.

The inspected host guard protects tracked workspace state but does not include untracked files. The exact same-target protection for untracked-file races and every consequential write path remains a runtime acceptance question, not an assumed PASS. Until GM-0406/GM-0511 demonstrate the relevant guarantees, do not run overlapping writers against an uncertain target. Do not add a global lock/lease or a new execution generation without a concrete test proving that the existing claim/revision and workspace guards miss a real write.

## 8. Required failure outcomes

| Condition | Required outcome |
|---|---|
| Primary binding resolves and the same checkout is addressable | Continue in that exact path after a fresh state read. |
| Preferred checkout is dirty | Preserve and continue there; dirty status alone is not a reason to create a new checkout. |
| Preferred checkout is inaccessible or repository identity differs | Refuse same-workspace continuation; return exact evidence and available registered candidates. |
| Multiple candidates, no authoritative binding | Return candidates and remain unresolved; never select silently. |
| HEAD or tracked digest differs from the saved checkpoint | Refuse the stale mutation; re-read and reconcile the same target. |
| Untracked path overlaps a write/delete target and no existing guard proves safety | Preserve the path and keep that target read-only. |
| Host create/adopt outcome is ambiguous | Read the same operation receipt/registration before any retry; do not create a second worktree. |
| Receiver cannot access the physical checkout | Handoff incomplete; do not substitute an empty worktree or claim resume. |
| Binding is retired | Keep the checkout and all contents; only the role pointer is removed. |

These are terminal, explicit outcomes for the affected target. They must not block unrelated Tasks or roles.

## 9. Verification boundary and follow-up ownership

This document is a source-grounded design contract. No Goal Memory worktree registry, MCP operation, PostgreSQL binding, runtime or cross-window same-role resume is implemented or proven by this artifact. No Goal Memory code changed, so no product unit/contract test applies to this design-only task.

Source evidence:

- Goal Memory architecture `docs/goal-memory-coordination-mcp-2026-12-27.md`, §§10.2 and 11.1–11.3, source blob `edb997cb8f025bd702438ff89294b19262d0d2e9946197392ba210f8724fd733`.
- Canonical control-record mapping `docs/design/canonical-record-mapping.md`, source SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726`.
- Task lifecycle contract `docs/design/task-lifecycle-contract.md`, SHA-256 `d2b8ed9b8dbeb592ceaf319156e104886c131e1f965e88454e3a22b54796aee6`.
- GM-0010 audit `docs/research/worktree-continuity.md`, SHA-256 `635d426752d09a4100866fe4f5c401c2cadf417c9c4fc9ce4ca2735f5f24200c`; its DevCoveer source pin is `45ad3a365d761ea81b154cb9a812774ec93b6ae9`. Key inspected blobs: `workspace_selection.py` `561612770acf57d4f963c84f38a92ce67d8b0a67`; `direct_probe_project_git.py` `c8c4dcaa453324abdf71873fdf7a573691298aea`; `direct_actions.py` `b44037a8b7aad11ab815baa1fdf4c8fd60ba149f`; `native_managed_worktrees.py` `3651b28b18b49f810deac55c317ff74a72e26584`.

Existing task disposition: GM-0113 owns exact inspect/bind/continue/handoff tool contracts and operation receipts; GM-0406 owns preferred-role binding implementation/readback through existing host operations; GM-0511 owns interrupted Task/worktree resume from another window with same role-bound checkout and dirty state. GM-0105 owns Task/attempt/checkpoint/claim semantics. No new task or infrastructure is required by this finding.

Acceptance for GM-0107: this artifact defines the logical records, role/claim separation, resolution and addressability rules, dirty/untracked continuity, handoff proof, lifecycle transitions, existing stale-writer guards, refusal behavior, source pins and explicit boundaries. It does not claim implementation or live acceptance.

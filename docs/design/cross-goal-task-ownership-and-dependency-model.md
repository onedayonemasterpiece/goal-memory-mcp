# Cross-Goal Task ownership and project-wide dependency graph

| Field | Value |
|---|---|
| Task | GM-0527 / architecture decision |
| Status | Accepted design contract; implementation and runtime acceptance are not implied |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Source checkpoint | `main` `ee5527b33227ef4059266c4f3fbdcfcce91e1eb1` |
| Date | 2026-12-30 |

## 1. Decision

A Task is one canonical project-scoped WorkItem. It has **at most one owning Goal** and may explicitly contribute to zero or more additional Goals in the same project. A shared deliverable is represented once; do not clone a Task for each Goal.

Dependencies form **one project-wide, acyclic, all-of Task graph**. Goal links are membership/contribution references, not separate dependency graphs. Cross-Goal dependency edges are valid inside one project and are checked together with every other edge in that project's graph.

This is a relational extension of the existing Goal Memory-owned Task Register, not another register, graph service, queue, scheduler, task database or lifecycle. Exact DDL and adapter/tool changes remain implementation work.

## 2. Why this is necessary

Lifecycle scenario G40 says one technical Task can benefit two active Goals and explicitly calls for a canonical owning Goal plus supporting-Goal references or an explicit transfer. Scenario G111 requires cycle detection across Tasks in different active Goals using their common project wait graph. Both are still marked WATCH because the contracts did not define the persistent link representation or project-wide cycle boundary.

The current contracts already establish the building blocks:
- `work_items` is the stable Task identity; `work_item_revisions` preserve immutable scope, Goal contribution, dependencies and acceptance.
- `work_item_dependencies` is the canonical all-of dependency relation; Task start/readiness uses current Task and prerequisite revisions.
- `domain_events` is the sole mutation/idempotency receipt ledger.
- Authorization is based on a server-derived principal and current project membership. Goal and Task selectors are not grants.
- `task.create` already accepts an optional Goal; `task.revise` preserves prior revisions and re-evaluates readiness.

What is missing is a revisioned way to say “this same Task also contributes to Goal B” and a rule that dependency validation must not stop at the current Goal filter.

## 3. Canonical association model

### 3.1 Owning Goal

Keep the existing owning-Goal relationship on the canonical `work_items` identity and snapshot it in each immutable `work_item_revisions` revision.

- A Task may be project-scoped with no Goal (`goal_id = NULL`), for genuinely project-wide maintenance or bootstrap work.
- A Goal-linked Task has exactly one `owning_goal_id` in its current revision. The owning Goal is its canonical coordination/maintenance home; it does not exclusively own the work outcome.
- The owning Goal and the Task must belong to the same `project_id`.
- Do not infer Goal ownership from Task text, a criterion mention, an executor role or a memory record.

### 3.2 Supporting-Goal references

Represent supporting contributions as typed rows attached to the immutable Task revision, logically named `work_item_revision_goal_links`. This is a relation inside the existing Task revision model, not an independent current-state register.

Each row contains, at minimum:
- the exact Task revision and supporting `goal_id`;
- the supporting Goal's exact `criterion_refs` (which may be empty only when the Task is a legitimate general enabler);
- `contribution_kind`, a substantive `contribution_rationale` and an observable success signal;
- source/evidence references required by the existing mutation envelope.

The revision's owning Goal is not repeated as a supporting link. Enforce uniqueness of each supporting Goal per Task revision and reject a link back to the owning Goal. Composite project-scoped foreign keys (or equivalent transactional validation) must prove that the Task, owning Goal and every supporting Goal belong to the same project.

Adding, changing or removing a supporting Goal creates a new immutable Task revision and a `domain_events` receipt. Older revisions and their link rows remain readable. The current revision alone determines current associations; do not delete or rewrite historical links. A support link is explicit, never automatically inferred from a similar task description or shared keyword.

### 3.3 Contribution and acceptance semantics

A supporting link explains how the one Task contributes to the supporting Goal. It does not create another Task, a second attempt, a second closeout or a second copy of the artifact.

One accepted Task may provide evidence to several linked Goals. Each Goal independently evaluates its own acceptance criteria and outcome evidence. Task acceptance never marks any Goal achieved; Goal achievement still requires the Goal's own fresh outcome readback and mandatory criteria.

## 4. Ownership changes and Goal lifecycle

### 4.1 Explicit transfer

Transfer changes the single owning Goal through `task.revise` against the exact current Task revision. The new owning Goal must be in the same project. The revision records the rationale and source refs. The caller must pass the existing Task-revision CAS, project authorization and idempotency checks.

The transfer request explicitly states what happens to the former owning Goal:
- retain it as a supporting Goal with its own contribution mapping; or
- remove its current contribution link.

Do not silently reassign ownership because a Goal was paused, achieved or abandoned. Previous ownership remains visible in immutable revisions and `domain_events`.

### 4.2 Pause, achievement and abandonment

Goal lifecycle transitions do not delete Tasks, cancel attempts or mutate Task ownership implicitly.

- A paused Goal stops new work from being selected **through that Goal**. An already-running native operation is reconciled under its original receipt. A Task with a separately recorded active supporting Goal may still be selected through that other active Goal; this does not resume or override the paused Goal.
- An achieved Goal retains its Task links as evidence. Do not add new product work to an achieved Goal; a genuinely new requirement needs the normal Goal revision/review path.
- An abandoned Goal retains its history and Task links. It does not implicitly abandon, delete or accept any linked Task. Continuing shared work requires another already-active supporting Goal or an explicit Task ownership revision/transfer.
- If no linked Goal is active, a Goal-linked Task is not returned as ordinary product work by `task.next`. It remains in the canonical register with its current status and history until an authorized revision/transition resolves it. Project-scoped Tasks without a Goal follow the existing project-task policy.

A Goal's state affects selection through that Goal; it does not create a second per-Goal Task status. A Task's own lifecycle remains canonical and independent.

## 5. One project-wide dependency DAG

### 5.1 Graph definition

The graph's nodes are canonical `work_items`; its edges are `work_item_dependencies` prerequisite references. The graph boundary is `project_id`, not `goal_id`.

- Every edge joins two different Tasks in the same project.
- All dependencies are AND/all-of. Every prerequisite must be `ACCEPTED` before the dependent Task can be `READY`.
- A prerequisite may be owned by another Goal or be project-scoped. The Goal association does not weaken or bypass the dependency.
- A Task's owning/supporting Goal links do not themselves create dependency edges.
- Cross-project and cross-tenant dependencies are rejected, even when both projects share a tenant. There is no cross-tenant graph.

### 5.2 Cycle validation

On `task.create` or `task.revise`, validate the proposed edge set against the complete current graph for that project, not only the selected Goal's subgraph. A cycle that crosses Goal boundaries is still a project dependency cycle.

Reject a self-edge or any edge set that closes a path from the dependent Task back to its prerequisite. Return the existing `DEPENDENCY_CYCLE` error with a bounded exact Task-ID cycle path where available. Do not partially commit the Task revision, Goal links, dependency rows or receipt.

The check and write occur in the same Goal Memory PostgreSQL transaction/generation, with the current Task revision guard and existing idempotency envelope. A mutation that adds or removes dependency edges runs at PostgreSQL `SERIALIZABLE` isolation: two concurrent writers must not each validate an acyclic snapshot and jointly commit a cycle. A serialization failure rolls back the entire mutation and is returned as a safe conflict for the caller to reconcile against the current graph; there is no hidden retry. This uses the existing database transaction contract, not a new lock table or coordination service. Use the existing `work_item_dependencies` relation and `domain_events`; do not materialize a second wait graph, cache, graph database, cycle worker or lock service.

### 5.3 Readiness and `task.next`

`task.next` remains read-only. When called with a Goal context, it first identifies candidate Tasks whose current revision is owned by that Goal or has a current supporting link to it. It then evaluates each candidate's prerequisites against the **whole project graph**.

- A candidate is eligible only when every prerequisite, including prerequisites owned by other Goals, is currently `ACCEPTED` and all existing role/capability, claim, worktree, resource and authorization predicates pass.
- Filtering the candidate list to one Goal must never hide an unmet cross-Goal prerequisite or turn a blocked Task into `READY`.
- The response includes exact blocker Task IDs and current statuses within the caller's authorized project scope. It must not disclose a Task, Goal or source outside that scope; if the authoritative blocker cannot be safely resolved, return `UNKNOWN`/unavailable rather than a false-ready result.
- Independent runnable branches remain eligible. A blocked prerequisite does not block unrelated Tasks in the same project.

No hidden claim or dispatch is added to `task.next`. Atomic start and one-winner claim remain governed by GM-0105/GM-0112 and their existing implementation/tests.

## 6. Authorization and integrity

Reuse GM-0108 and GM-0523; do not add a Goal-membership ACL or a new identity system.

- Every request derives its principal from the verified transport context, resolves the exact project/Goal/Task and applies current tenant/project membership and the existing action permission matrix.
- A `project_id`, `goal_id`, Task ID, supporting link or role label is a locator, not evidence of access or authority.
- All Goal references on a Task revision must resolve to the same authorized project. Never trust a caller-supplied tenant, principal, owner or permission field.
- Existing permissions remain: project reader for Task get/list/next; contributor for Task create/revise/start/checkpoint/closeout; maintainer or tenant owner for Goal create/revise/transition and owner-only decisions.
- The common transaction validates expected revisions, all related project/Goal/Task references, dependency acyclicity and authorization before committing the new Task revision/link rows/dependency rows and its single `domain_events` receipt.
- Idempotent replay returns the same committed result; same key/different digest conflicts. A lost response is reconciled against the original `domain_events` key, never by creating a second Task or retrying under a new identity.

## 7. Worked cases

| Case | Canonical representation | Required behavior |
|---|---|---|
| One Task for one Goal | One `work_items` row, one owning Goal, no supporting links | Normal Task lifecycle and Goal criterion mapping. |
| One deliverable serves Goals A and B | One Task owned by A; current Task revision has one supporting link to B with B's criterion/contribution mapping | Both Goal views may show the same Task; one attempt/artifact/closeout. |
| Explicit transfer A → B | New Task revision changes owning Goal to B; old A is explicitly retained as support or removed | Old revision remains immutable; no automatic transfer or duplicate Task. |
| Cross-Goal dependency | Task X in Goal A depends on Task Y in Goal B | X is not READY until Y is ACCEPTED; B's Task remains one project-graph node. |
| Cross-Goal cycle | X(A) depends on Y(B), while Y(B) depends on X(A) | Reject the mutation with `DEPENDENCY_CYCLE` and the cycle path; no partial commit. |
| Concurrent cross-Goal edge writes | Two transactions concurrently add A→B and B→A in one project | `SERIALIZABLE` graph-write transaction prevents both from committing; the aborted request re-reads current state and returns a conflict/cycle result, with no partial receipt. |
| Supporting Goal pauses | Task remains linked in history; pause affects selection through that Goal | It may still be selected through another active linked Goal; paused Goal itself is not resumed. |
| Owning Goal abandons | Ownership/history remain; no Task is auto-cancelled | Continue only with an active supporting Goal or explicit transfer/revision; otherwise no ordinary product selection. |
| Different project/tenant | Attempted support link or dependency crosses `project_id` | Reject before commit; a shared tenant does not make projects one graph. |

## 8. Required implementation and test mapping

| Existing task | Required consumption of this decision |
|---|---|
| GM-0208 — Task persistence | Preserve one Task identity and owning Goal; persist revision-scoped supporting-Goal contribution links and same-project constraints. |
| GM-0402 — Task tools | Expose the fixed typed create/revise contract; change owner/support links only in an immutable revision with CAS, idempotency and provenance. |
| GM-0413 — `task.next` / readiness | Evaluate the project-wide dependency DAG, including cross-Goal prerequisites; keep `task.next` read-only and preserve independent branches. |
| GM-0501 — contract/security tests | Test one Task shared by two Goals, transfer, paused/abandoned Goal behavior, cross-project denial, cross-Goal cycle rejection, filtered-Goal readiness with an external prerequisite and concurrent opposite-edge requests (at most one may commit). Use explicitly synthetic fixtures for local tests. |
| GM-0518 — evidence trace | Keep the one Task/revision/attempt/receipt identity while showing every Goal contribution and the full project dependency path. |
| GM-0016 — runtime integration/fault tests | Prove on the actual Goal Memory PostgreSQL target that concurrent dependency-edge mutations use `SERIALIZABLE`, do not commit a cycle, leave no partial Task/dependency/event rows on serialization failure and can be reconciled by the original idempotency identity. This target property remains UNKNOWN until that run. |

These are existing registered owners. GM-0208, GM-0402, GM-0413 and GM-0501 cover persistence, typed tools, readiness and local contract regression; GM-0016 owns the separate target PostgreSQL concurrency proof. GM-0518 preserves the end-to-end Task/Goal evidence trace. No duplicate follow-up Task is required.

## 9. Simplicity and alternatives

**Selected:** one owning Goal plus explicit revision-scoped supporting-Goal links; one project-wide DAG over canonical Task IDs.

**Rejected alternatives:**
- Duplicating one Task per Goal: forks scope, attempts, receipts and closeout; creates inconsistent completion and repeated work.
- Making a Task have multiple owners: ambiguous canonical home, authorization and transfer semantics.
- Maintaining a separate DAG per Goal: misses G111 cycles that cross Goal boundaries and can report false readiness after filtering.
- A second association registry, dependency service, graph database, wait graph, queue, scheduler, lease or materialized status projection: the existing Task revisions, `work_item_dependencies`, `domain_events` and Goal lifecycle already own the required facts.
- Automatic ownership transfer or Task cancellation on Goal lifecycle changes: silently rewrites authority and can destroy active shared work.

No independent runtime failure justifies extra infrastructure. The new association relation is only the minimum durable representation of a requirement already present in G40; the dependency algorithm uses the existing relation.

## 10. Source precedence and verification boundary

Normative source pins read from the same current canonical main checkpoint:
- GM-0102, `docs/design/canonical-record-mapping.md`, blob `fd80321f7c9314d9ac57b52a2193ddbd98724c6e`.
- Final synchronized record-mapping readback: `docs/design/canonical-record-mapping.md`, blob `87ff34b5495dd38023a1febc9a9cff059f1d6d60` (commit `0d750b35ce9a5b6ce72ab03904cb9bd6b3ff0dc2`).
- GM-0105, `docs/design/task-lifecycle-contract.md`, blob `9744a32221f6c7515fce9293db6b2428b0fc4256`.
- Final synchronized Task lifecycle readback: blob `95b0331927b61efd01898751953bbad8ed2b2e3b` (commit `486804c9b8ebddbaacf70a3dbfc6c313dd160870`).
- GM-0112, `docs/design/control-tool-contract.md`, blob `e2fdecaeabe71012af711d037602a2ffba3eb20e`.
- Final synchronized control-tool readback: blob `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143` (commit `41cac36cd2d8e093668dfd7f49878371ac5bc694`).
- GM-0108, `docs/design/security-model.md`, blob `77f80a6ecd40b962a763973c38880fe2933a16f0`.
- GM-0523, `docs/design/access-control-tool-contract.md`, blob `dfc749f4ea1571c32e982d3d84170bb32d35721d`.
- Goal lifecycle model, `docs/goal-lifecycle-modeling-2026-12-27.md`, blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261` — scenarios G40 (line 206) and G111 (line 438).
- Master architecture, `docs/goal-memory-coordination-mcp-2026-12-27.md`, blob `cfd82060209497f050b22bedf62bf36e1e7ac55d`, including Goal lifecycle, project/Goal scope, existing store and simplicity rules.

**Design acceptance only.** This artifact defines the contract; it does not assert that `work_item_revision_goal_links`, the Goal Memory PostgreSQL schema, Task tools, project-wide cycle checks or production authorization already exist. No code changed and no code test applies. Implementation and synthetic regression tests remain with the tasks in §8. In particular, PostgreSQL's actual concurrent `SERIALIZABLE` behavior is UNKNOWN until GM-0016's target run and same-run readback. Kaggle, deployment and restore remain unverified under their separate registered tasks.

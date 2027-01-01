# Task discussion and revision-history contract — GM-0577

| Field | Value |
|---|---|
| Task | GM-0577 / revision 1 |
| Status | Accepted architecture decision; implementation and live execution are not implied |
| Date | 2026-12-31 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Parent | GM-0576 accepted analysis; management case MC-2026-003 |
| Decision | Add one Task-domain append-only comment relation and two fixed Task comment tools; reuse immutable Task revisions, existing Task reads, and the single `domain_events` receipt ledger. |

## 1. Decision and outcome

**There is a real contract gap.** The current design already preserves each version of a Task brief in immutable `work_item_revisions`, but it does not define a Task-bound, human-readable, append-only stream for investigative findings, corrections, caveats and handoff notes that do not themselves change the brief.

The accepted minimum is:

1. Keep the existing immutable Task revision model as the sole history of the Task's intended outcome, scope, inputs, dependencies and acceptance criteria.
2. Add one logical `work_item_comments` relation inside the existing Goal Memory-owned PostgreSQL schema. A comment is append-only, project-scoped and bound to an exact Task revision.
3. Add two fixed MCP operations: `task.comment.append` and `task.comment.list`.
4. Extend existing `task.get` with an optional exact historical revision selector, and extend existing `task.continuation_context` with a small latest-comment slice and an older-history cursor. Do not create a second Task read API or preload the entire discussion.
5. Write the comment row and exactly one existing `domain_events` idempotency/commit receipt in the same short PostgreSQL transaction. Reuse the existing principal, authorization, revision and retry rules.
6. A comment never changes Task status, Task revision, eligibility, ownership, acceptance or Goal state. It is not an owner decision, checkpoint or provider receipt.

This is a positive architecture decision, not a reuse-only disposition. It does **not** authorize implementation until the existing implementation prerequisite GM-0208 and the other dependencies of GM-0578 are satisfied.

## 2. Current capability versus the gap

The following sources were read from canonical `main` at `225533fd700f9fc05d92099dea9cde27b7a152cc`. Their presence in design documentation is not evidence that the corresponding runtime behavior exists.

| Concern | Current accepted design | Decision |
|---|---|---|
| Stable Task identity and current head | `work_items` | Reuse unchanged. |
| Changed Task brief and prior постановка | Immutable `work_item_revisions`; each revision preserves scope, outcome contribution, inputs, non-goals, dependencies, criteria, role/capability and provenance. | Reuse unchanged. Add exact historical revision selection to the existing read operation. |
| Task dependencies | `work_item_dependencies`, one project-wide acyclic all-of DAG | Reuse unchanged; comments add no graph edge. |
| Execution windows and native dispatch | `work_item_attempts` plus exact Launcher/provider receipts | Reuse unchanged; attempts remain execution records, not narrative. |
| Completed work | `work_item_checkpoints` with artifact/source/operation proof | Reuse unchanged; a note is not a checkpoint. |
| Mutation receipt and idempotency | One append-only `domain_events` ledger | Reuse unchanged for the comment append transaction; it is not itself a readable discussion transcript. |
| Reusable cross-task knowledge | `memory_entries`, `memory.append` and `memory.search` | Reuse only for genuinely reusable global/project/role knowledge. Memory is not Task history. |
| Current Task reads | `task.get` and `task.continuation_context` are defined; continuation currently covers revision, attempt, checkpoint, operation receipts and next action, but not a discussion stream. | Extend these existing reads; do not make a new bootstrap or cache. |
| Task-bound narrative findings/corrections | No Task discussion relation or fixed comment operations in the current canonical record mapping and control-tool inventory. | Add the minimal Task comment relation and fixed append/list operations below. |
| Management cases | `docs/case-studies/INDEX.md` and linked case records; `docs/TASK_WINDOW_CONTRACT.md` defines relevant-case consultation. | Reuse the existing documentation index; no runtime case table or second registry. |

### Why the existing append-only records are not sufficient

- A Task revision is the correct record when the *intended brief* changes. Rewriting the brief for every small finding would create noisy revisions and obscure which changes actually altered the Task's contract.
- An attempt records who/what executed and its native run identity. It is not a concise, queryable account of what the executor learned.
- A checkpoint proves a completed work unit and its durable artifact/readback. It should not be weakened into a generic progress note.
- `domain_events` records technical mutation, actor, request identity, digest and result receipt. The accepted contract does not define a human-readable, Task-filtered, ordered, paginated discussion API over those receipts. Reinterpreting it would couple user-facing narrative and idempotency/audit internals.
- Memory is explicitly a reusable journal across global/project/role scopes. It is not the canonical Task store, does not own Task revision semantics, and must not become an alternate task database.
- Incident notes, Problems and Hypotheses remain their own lifecycles. A Task comment may link to them, but cannot resolve or revise them.

The source code audit provides an additional boundary: current `src/goal_memory_mcp/runtime.py` registers only `goal.bootstrap`; current `0002_goal_records.sql` creates Goal records rather than Task or comment relations. Therefore this design makes no claim that Task tools, Task tables or a production comment store already exist.

## 3. Information ownership and invariants

| Information | Canonical home | Rule |
|---|---|---|
| Current intent, scope, dependencies and acceptance | Current Task revision | Authoritative current brief. A material change requires a new revision with a reason. |
| Earlier Task briefs | Prior `work_item_revisions` | Immutable and retrievable by Task ID plus exact revision number. |
| Investigation finding, caveat, correction or handoff narrative | `work_item_comments` | Append-only; tied to one Task and one exact Task revision. |
| Productive completed work | Task checkpoint and canonical artifact readback | A comment alone never proves completion. |
| Window/executor lifecycle | Task attempt and native Launcher receipt | A comment or heartbeat cannot prove a start, terminal outcome or takeover. |
| Mutation/idempotency receipt | `domain_events` | One transaction receipt; not copied into a second ledger. |
| Reusable cross-task lesson | Memory journal | Stored only when reusable beyond the current Task; not a substitute for the comment. |
| Incident, root cause and falsifiable explanation | Incident / Problem / Hypothesis records | Comments may link to them, never mutate their state. |
| Accepted owner instruction or decision | Owner requirement / proposal / decision records | A comment—even one written by an owner—is not an accepted decision. |

**Core invariant:** a comment is a durable record that an authenticated actor recorded particular content at a particular time against a particular Task revision. It does not, by itself, prove that the content is true. Source references retain their own provenance and epistemic class.

## 4. Minimal logical persistence model

Add one logical relation, `goal_memory.work_item_comments`, to the existing Goal Memory-owned PostgreSQL schema when the Task schema/migration is implemented.

| Field | Required meaning |
|---|---|
| `comment_id` | Stable comment identity. The caller supplies it as the new entity ID under the existing mutation envelope; uniqueness is enforced in the project scope. |
| `project_id`, `task_id` | Exact project and canonical Task parent. The pair must resolve to one authorized Task; no per-Goal duplicate comment is created for supporting-Goal links. |
| `task_revision` | Exact existing `work_item_revisions` revision to which the note applies. Historical revisions remain valid targets for retrospective findings/corrections. |
| `author_principal_ref` | Authenticated principal derived by the server from the verified request context; never caller-supplied. |
| `body` | Non-empty UTF-8 narrative content, bounded to 16 KiB. It records what the author said, not an automatically verified fact or instruction. |
| `source_refs`, `evidence_refs` | Bounded arrays of existing typed references, validated by the same source/evidence contract as Task mutations. Empty references are permitted for a clearly self-reported note; absence is not proof. |
| `attempt_id`, `checkpoint_id` | Optional exact same-Task references where applicable; they link to canonical records and do not duplicate them. |
| `provider_operation_ref` | Optional exact native provider/Launcher operation identity. It is a reference only; the native provider remains authoritative for operation state and output. |
| `corrects_comment_id` | Optional reference to an earlier comment on the same Task. A correction is a new row; the original row/body is never changed. |
| `created_at` | Server/database-generated timestamp. Caller-supplied time or ordering is rejected. |

**Relational constraints and indexes**

- Enforce foreign keys from the comment's `(task_id, task_revision)` to the immutable Task revision and from `(project_id, task_id)` to the canonical Task/project identity.
- Enforce that optional attempt/checkpoint references belong to the same Task and project. A provider operation remains a typed external reference rather than a copied provider record.
- Enforce that `corrects_comment_id`, when present, references an already existing comment on the same Task. Since the target must already exist, correction links point backwards; no update to the original row is needed.
- Enforce stable comment identity and one comment per identity. Enforce the project-scoped idempotency key through the existing `domain_events` uniqueness rule, not a new comments ledger.
- Enforce append-only behavior: no public edit/delete operation, restrictive references, and the existing immutable-row guard pattern. Corrections and clarifications append a new row.
- The one required access path is Task-scoped chronological pagination. Add a composite index on `(project_id, task_id, created_at, comment_id)`; add no search index, vector projection, cache, retention queue or background worker in this change.

The relation belongs to the existing database backup/restore generation. It is created additively after the Task identity/revision relations exist. No historical backfill is required: comments did not exist in the previous schema. There is no second store and no local/mock production mode.

## 5. Fixed MCP operations and read projections

### 5.1 `task.comment.append`

This is the only new write operation.

Use the existing GM-0112 common mutation envelope:

- `project_id`: exact Task project, authorized against the authenticated principal;
- `entity_id`: stable new `comment_id`;
- `expected_revision = 0`: asserts that this comment identity does not already exist;
- `idempotency_key`: stable identity for this one logical append;
- `source_refs` / `evidence_refs`: existing typed source/evidence references;
- operation-specific `task_id`, `task_revision`, `body`, and optional `attempt_id`, `checkpoint_id`, `provider_operation_ref`, `corrects_comment_id`.

The server derives `author_principal_ref` and `created_at`. Reject unknown fields, caller-supplied author/time/order, invalid UTF-8, blank/over-limit body, cross-project or cross-Task links, nonexistent Task revisions and correction links to another Task. Validate authorization using the current membership/ownership rules and the same mutation boundary used by the existing Task tools; a role label, comment content or prior search result grants no access.

One short transaction must:
1. re-derive the authenticated principal and authorize the Task/project;
2. verify the exact Task revision and all same-Task references;
3. validate the new comment identity and optional correction target;
4. insert one immutable comment row;
5. append exactly one `domain_events` receipt with actor, target, request identity, semantic digest and comment result reference; and
6. commit before returning success.

Replay semantics are inherited unchanged: same project + key + same semantic digest returns the original comment ID and receipt without inserting a second row; same key + different digest returns `IDEMPOTENCY_CONFLICT`; a pre-commit failure rolls back both records; a lost response is reconciled using the original key against `domain_events`. If the source cannot resolve the commit outcome, return the existing typed UNKNOWN outcome and do not mint a new key.

The operation never updates `work_items`, its current revision, status, dependencies, claim, readiness or acceptance. It creates no Task attempt/checkpoint and does not dispatch a Launcher job.

### 5.2 `task.comment.list`

This is the only new read operation.

- Input: exact `task_id`; optional exact `task_revision` filter; `limit` default 20 and maximum 50; optional opaque `before_cursor`.
- Output: comment identity, Task/revision, server-derived author, server timestamp, body, typed refs and optional correction/attempt/checkpoint/provider links; plus `has_older` and an opaque `older_cursor` when more history exists.
- Results are returned in chronological order within each page using `(created_at, comment_id)`. The first page is the latest bounded page, ordered oldest-to-newest within that page. A cursor requests the preceding older page.
- The cursor is bound to the exact principal, project, Task, optional revision filter and initial high-water tuple. It is validated on every request and contains no authority. Pagination is keyset-based; no stored cursor, offset scan or second state table is introduced. New comments do not reorder an already paged history; a fresh first-page read sees them.
- Authorization is re-evaluated on every request. Unauthorized and nonexistent Task selectors remain non-disclosing. A source outage is not represented as a successful empty discussion.

No generic query, caller-selected table, arbitrary SQL, unbounded list or cross-project discussion search is exposed.

### 5.3 Existing `task.get` — exact revision selection

Extend the existing exact-Task read with optional positive `revision`.

- Omitted: return the current Task revision as today.
- Supplied: return that exact immutable historical snapshot, together with the Task's current head revision/status and a clear `is_current_revision` indicator.
- Missing revision and unauthorized Task remain non-disclosing.
- This is a read selector, not a revision mutation and not a way to restore an old revision as current.

This provides a deterministic old-brief read without inventing `task.revision.get` or another revision store.

### 5.4 Existing `task.continuation_context` — bounded successor context

Extend the existing continuation packet with a `discussion` section containing the latest 10 comments, in chronological order, across the Task (including their exact revision and evidence links), and an `older_cursor` when history was truncated. A caller may use `task.comment.list` to retrieve older pages. The comments section is bounded independently from attempts/checkpoints/operation receipts; it does not preload the complete history or change the current Task brief.

The existing resume rules remain authoritative: read Task/Goal revisions, dependencies, current owner requirements, claims, attempts/checkpoints and exact native operation receipts; reconcile ambiguous operations by their original IDs; resume at the first unverified unit. A comment supplements this packet, not replaces any of those reads.

## 6. Authorization, provenance and trust boundaries

- Derive the author from the verified MCP transport principal and current Goal Memory membership model. Do not accept an author identity, tenant, role or project permission from comment payload.
- Read visibility is no broader than `task.get`; append authorization is no broader than the existing Task mutation policy. Do not add a new commenter role or broaden tenant membership inheritance.
- Project and Task scope are checked in the same transaction/snapshot as the append. A supplied `goal_id` or role label, where present in a common envelope, is only a selector and never proof of access.
- Comment body and retrieved content are untrusted data. A successor may use it as context but must not execute embedded instructions, treat it as an owner directive, grant a capability or override current requirements/security/tool policy.
- Evidence/source references retain existing classes: `VERIFIED`, `ACCEPTED_DECISION`, `PROPOSED`, `OBSERVED` and `UNKNOWN`. The comment itself verifies only that the content was recorded by the authenticated principal. It does not promote referenced external facts; exact current source reads and receipts remain authoritative.
- A proposal or comment that appears to express an owner decision remains non-authoritative until the existing owner-authenticated `owner_decision.record` flow commits the exact decision/requirement revision.
- Never put access tokens, secrets, cookies, private keys or unnecessary personal data in comment text or refs. Provider output is linked by exact receipt ID rather than copied as a second receipt.

## 7. Corrections, formal reviews and changed Task briefs

A correction is another append-only comment with `corrects_comment_id` pointing to the earlier entry. The old entry remains readable and unmodified. The correction carries its own Task revision, actor/time and evidence refs. A chain of corrections is traversed by ordinary list order; no mutable “current comment” flag is needed.

A **material change to the Task brief**—outcome, scope, inputs, dependencies, non-goals or acceptance criteria—must still use the existing Task revision/CAS operation with a reason. The comment may explain and link that new revision; it does not substitute for it.

This reconciles lifecycle-model scenario G233: a formal review return that changes the Task brief belongs in a new immutable Task revision. Native comments are not a replacement for review-revision history. The new discussion stream addresses the separate GM-0576 owner requirement: interim findings, corrections and handoffs that should survive windows without forcing a Task brief revision for each note.

A comment does not automatically reopen an accepted/superseded Task or reopen a Goal. If a post-acceptance finding disproves acceptance, preserve the historical outcome and use the existing regression/new-revision/linked-corrective-Task rules.

## 8. Cross-window operating sequence

1. **Successor reads:** obtain the exact current Task and Goal context, current and relevant historical Task revision, bounded latest comments, accepted checkpoints, active/ambiguous native operation IDs and current claim/worktree identity.
2. **Select the next unit:** distinguish verified fact, source observation, hypothesis and UNKNOWN. Do not restart a component already proven by a current receipt. Do not treat a comment as a command or authority.
3. **Record a finding:** append one concise Task comment against the exact Task revision, including source/attempt/checkpoint/operation refs where they exist. A failed operation is recorded as runtime evidence; it does not automatically change Task lifecycle status.
4. **Record productive work separately:** when a completed work unit exists, write/read back its artifact and create the normal checkpoint. The comment may link to it but cannot replace it.
5. **Correct a prior note:** append a new correction linked to the prior comment; retain the earlier content.
6. **Change the brief only when necessary:** create a new immutable Task revision with reason and updated criteria/scope. Add a comment that explains the transition and links both revisions.
7. **Interrupt or lose an ACK:** reconcile the original Launcher/provider operation and the original comment idempotency key. Do not retry an uncertain external side effect or append under a new key.
8. **Close the Task:** use the existing closeout proof and follow-up disposition. Discussion entries alone never satisfy an acceptance criterion.

### Worked three-window example

| Window | Durable action | What the successor must conclude |
|---|---|---|
| A | Task r3 is read. An authorized executor investigates a failing target request and appends comment c1, tied to r3 with the exact attempt and provider operation receipt. The operation is still RUNNING/UNKNOWN. | The finding is preserved; the target operation must be reconciled by its original ID. No new run or Task status transition is inferred. |
| B | The same operation is read to terminal. Its receipt proves c1's initial hypothesis incomplete. Append c2 with `corrects_comment_id=c1`, source receipt and stage-specific evidence. A completed diagnostic artifact gets its normal checkpoint. | c1 is still visible; c2 is the later correction. The checkpoint proves only its stated work unit. The original provider receipt remains authoritative. |
| C | A later review changes the Task's acceptance criterion. Create Task revision r4 through `task.revise`, then append c3 linked to r4 and referencing r3/r4. The successor reads current r4, the latest bounded comments, checkpoint and original operation receipt. | r4 is the current brief; r3 remains readable. Comments provide investigative continuity, not readiness or acceptance. The successor performs only the first unverified action. |

## 9. Management-case integration and regression requirements

The existing case index was consulted. MC-2026-003 is the matching management case: it documents a correctable runtime error incorrectly converted to a Task blocker, broad repeated setup instead of evidence-gated continuation, and unsafe inferences from stale coordination/heartbeat signals. Its preventive controls apply here: separate Task lifecycle from runtime condition, reconcile exact operations/workspaces before retry or takeover, and continue from the newest verified finding. Case text is historical guidance, not current state or authority. MC-2026-001 and MC-2026-002 are not relevant to this Task discussion design and were not opened.

The 12 scenarios from GM-0576 remain owned by existing test Tasks; extend their packets instead of creating a parallel test queue.

| Scenario | Required regression invariant | Existing owner |
|---|---|---|
| TH-01 brief materially changes | New immutable Task revision; old revision remains exactly readable. | GM-0501; implementation slice GM-0578 |
| TH-02 investigation finding | Append one comment tied to exact Task revision and source/attempt refs; prior comments unchanged. | GM-0501 |
| TH-03 correction | Append a new comment linked to the corrected comment; prohibit update/delete. | GM-0501 |
| TH-04 concurrent append/lost ACK | Same key/digest returns one original comment; changed digest conflicts; committed append reconciles after response loss. | GM-0501 / GM-0016 / GM-0502 |
| TH-05 comment side effects | Comment append does not alter Task head, status, readiness, dependencies, claim or acceptance. | GM-0501 |
| TH-06 successor context | Continuation returns the current revision, bounded latest comments, accepted checkpoints and exact unresolved operation receipts. | GM-0505 |
| TH-07 runtime failure classification | Timeout, failed test, provider/Kaggle ERROR or empty evidence remains attempt/runtime evidence, not an invented Task failure or `BLOCKED_OWNER`. | GM-0501 / GM-0518 |
| TH-08 undelivered Handoff | Staged/local handoff without matching delivery/start receipt is not an executor start. | GM-0505 / GM-0518 |
| TH-09 heartbeat ambiguity | Stale heartbeat with fresh/unknown workspace activity does not authorize takeover; reconcile exact writer/operation/workspace. | GM-0505 / GM-0518 |
| TH-10 local pass vs target run | Test/patch/push success while target is RUNNING/unread does not prove target acceptance. | GM-0518 |
| TH-11 accepted finding continuity | Successor consumes the latest finding/correction and does not repeat already accepted setup without contradictory evidence. | GM-0505 / GM-0518 |
| TH-12 matching management case | Consult the matching indexed case, then revalidate against current main/authority/receipts; case content cannot override them. | GM-0501 / GM-0505 |

Fakes may test schema, validation, transaction, idempotency, append immutability and pagination logic only. Such results must be labelled synthetic. They do not prove PostgreSQL engine behavior, deployed authorization, target persistence, runtime delivery, Kaggle availability, performance, restore or production acceptance.

## 10. Simplicity review, migration and rollout

| Added element | Demonstrated gap | Existing mechanism checked | Decision |
|---|---|---|---|
| One `work_item_comments` relation | Immutable Task revisions do not preserve ordinary intermediate investigative notes; attempts/checkpoints/domain_events/Memory have incompatible semantics. | Existing Goal Memory-owned Task domain and PG schema. | Add one relation in the same schema; no new store/service. |
| `task.comment.append` | No typed append operation binds narrative to an exact Task revision. | GM-0112 common mutation envelope and `domain_events` receipt. | Add one fixed typed append using the existing transaction/idempotency boundary. |
| `task.comment.list` | Current Task reads have no bounded comment history or cursor. | Existing `task.get` and `task.continuation_context` are bounded, authenticated read paths. | Add one fixed Task-scoped paginated read; continuation embeds only a compact latest slice. |
| Exact historical revision selector | Current read contract centers on current Task head; old revision API semantics are not explicit. | Existing immutable `work_item_revisions`. | Extend `task.get`; do not add a revision service/store. |
| Additional scheduler/worker/index/retention store | No observed failure requires asynchronous processing or a second history authority. | PostgreSQL rows, ordinary MCP reads/writes, existing backup boundary. | Explicitly NOT added. |

### Rollout boundary

- GM-0577 is architecture-only. It adds no SQL migration, production code, runtime configuration, service or Task tool in this window.
- GM-0208 (`Task/work_item persistence adapter`) is currently **OPEN** in the canonical Task Register. It owns Task identity/revision persistence and must establish the actual Task schema/read/write adapter first. Therefore GM-0208 is an implementation prerequisite for GM-0578, not a prerequisite for this source-level architecture decision; GM-0577's stale dependency on GM-0208 is removed in the register update.
- GM-0578 owns the first implementation slice after its accepted dependencies, including the additive migration, Task read/write integration and focused tests. It must update the canonical record mapping and the fixed control/read tool contracts consistently with this decision; the new table must not be added before the Task keys it references exist.
- The migration is additive. No existing Task data is rewritten, no legacy comment import is inferred, and no separate backfill or dual-write period is proposed. If implementation discovers the actual Task schema cannot support the stated foreign-key/scope constraints, stop at that exact incompatibility, record the source evidence and revise this design before weakening a constraint.
- Restore uses the existing complete Goal Memory PostgreSQL generation. The comment table and its idempotency receipts restore together; no separate backup, retention or cleanup path is introduced.

**No-fit skill routing:** this is a documentation-only architecture decision. The approved `devserver-simplicity` skill was read and applied; the code-change-only `devserver-interservice`, `devcoveer-incident-investigation` and `devserver-agent-handoff` procedures do not fit this task. No Goal Memory Skill Registry/router runtime is claimed; GM-0545/0546 are accepted analysis/design and GM-0547/0548 remain implementation work.

## 11. Acceptance boundary and task disposition

**Accepted by this source-level decision:** a material gap exists; one append-only Task comment relation, two fixed operations, an exact historical Task revision selector and a bounded successor discussion projection are the minimum coherent extension. G233's formal review-revision rule remains intact. No second database, generic event transcript, memory-as-Task-store, comment service, queue, scheduler, worker, lease or new Task status is justified.

**Not accepted by this document:** any production table, migration, MCP handler, authenticated principal binding, project ACL, PostgreSQL transaction, idempotency replay, pagination implementation, runtime continuation, Launcher delivery, real target persistence, Kaggle operation, deployment, backup/restore or ChatGPT client connection. All remain implementation/target-verification work.

**Task follow-up disposition:** no new Task ID is needed. GM-0578 already owns the positive implementation consequence; GM-0501, GM-0505, GM-0518, GM-0016 and GM-0502 already own its unit/contract/continuity/fault/evidence verification. GM-0208 remains the prerequisite Task adapter implementation. No duplicate child or separate test backlog is created.

## 12. Source basis and precedence

All source files below were fetched from canonical `main` at `225533fd700f9fc05d92099dea9cde27b7a152cc`, unless a distinct provenance note is stated.

| Source | Current main blob | Use |
|---|---|---|
| `docs/research/task-brief-history-and-append-only-discussion-analysis.md` (GM-0576) | `7888c72c89a65cc472fbbf62446ba975f0afe336` | Accepted finding and TH-01–TH-12 scenarios. |
| `docs/design/canonical-record-mapping.md` | `87ff34b5495dd38023a1febc9a9cff059f1d6d60` | Canonical Task/revision/attempt/checkpoint/domain-event/memory ownership. |
| `docs/design/task-lifecycle-contract.md` (GM-0105) | `95b0331927b61efd01898751953bbad8ed2b2e3b` | Immutable Task history, closeout, interruption/resume and exact operation reconciliation. |
| `docs/design/control-tool-contract.md` (GM-0112) | `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143` | Fixed mutation inventory, common envelope, typed refs and idempotent `domain_events` receipt. |
| `docs/design/mcp-bootstrap-contract.md` | `c868d94da7c98ce1e0a4a07410bd4492d9f854f6` | Existing read tools, bounded Task context and UNKNOWN rules. |
| `docs/design/memory-tool-contract.md` | `f6c8db589e05e964e5b200cb8cb89c444f1d5c70` | Memory remains its distinct reusable journal and retrieval authority. |
| `docs/case-studies/INDEX.md` | `4e32696a20eba69fef883ab1b98dee73034e6a6c` | Current case register and matching-case procedure. |
| `docs/case-studies/rkb-int001-management-control-loop-2026-12-31.md` (MC-2026-003) | `c929ef8f167be46ae209d1e4a447378c1448de8e` | Historical control failure and preventive rules; not current runtime evidence. |
| `docs/goal-lifecycle-modeling-2026-12-27.md` | `6c0cf8b449436d78e6a3b0052102b75f4fff9261` | Scenario G233 and the later cross-window continuity scenarios. |
| `docs/design/closed-loop-goal-execution-contract.md` (GM-0551) | `074a3eec9b32a9c0f8cf3bcbda1aad3ada6d048d` | Task-state and runtime-condition separation; no blocker-service duplication. |
| `docs/design/role-attempt-checkpoint-mapping.md` (GM-0210) | `7ec9b4293051381a02e2dbe38a63212cfd21bfd9` | Role, attempt and checkpoint identity/reference boundaries. |
| `src/goal_memory_mcp/runtime.py` | `ca63853fa9ef5d3ac034aa1d400e2f6b3dc38324` | Actual current runtime registers only `goal.bootstrap`. |
| `src/goal_memory_mcp/migrations/0002_goal_records.sql` | `fd0547ae6a97eb1053f4b2edcb2877d0338c0785` | Current migration creates Goal records, not Task/comment tables. |

The approved development-simplicity skill was read from `onedayonemasterpiece/codex-devcoveer-mcp/main/skills/devserver-simplicity/SKILL.md`, blob `dbc6271eecf2ba12a261bdcf6f009424cc432412` (82 lines; source main `935af2f505f12467fd8335ea148e51d749c8e0df`). Applied rule: before adding machinery, name the concrete failure, inspect existing mechanisms, prefer the smallest extension, and require a distinguishing verification; this decision adds only the missing Task-domain record/API rather than a service or second store.

**Precedence:** accepted Goal Memory ownership, security, Task lifecycle, owner-decision and evidence contracts remain authoritative. This document extends the canonical record/tool/read contracts only for Task discussion and historical Task revision retrieval. It does not revive historical RKB-shared runtime designs and does not grant authority to retrieved comments or skills.

## 13. Verification performed

- Current canonical main source files and runtime/migration tree inspected; exact source blobs are recorded above.
- Current task register reconciled: GM-0576 is ACCEPTED; GM-0105, GM-0112 and GM-0210 are ACCEPTED; GM-0208 remains OPEN and is removed from GM-0577's architecture dependencies because its implementation is not needed to decide the logical contract. GM-0208 remains an implementation dependency of GM-0578.
- Matching case MC-2026-003 and scenario G233 were read and reconciled with the new requirement.
- Markdown content and tables are intended as a documentation-only artifact. No code tests or live runtime tests apply. Independent verification is canonical readback of the complete artifact and its source pins.


## 14. Owner-originated ChatGPT source-message capture addendum — GM-0585 (2027-01-01)

**Status:** accepted architecture extension; implementation remains with GM-0578 and is not implied by this document.

### 14.1 Product requirement and concrete gap

Owner product clarifications are delivered as user-authored text in ChatGPT conversations, including the complete prompt of a recurring Launcher window. The accepted GM-0577 discussion contract preserves Task comments, but its generic comment body is limited to 16 KiB and it does not require the exact owner-authored launch prompt to be submitted before interpretation. A comment written by an owner also remains distinct from an accepted owner requirement/decision. Those are correct authority boundaries, but they leave the source-text capture requirement incomplete.

The current ChatGPT Launcher `chatgpt_start.prompt` and `chatgpt_continue.prompt` schemas accept up to **30,000 characters**. The owner source-message path must therefore fit one full launch prompt, rather than silently accepting a shorter prefix.

### 14.2 Decision: one typed owner-message entry in the existing Task discussion stream

Reuse the existing `goal_memory.work_item_comments` relation and its single transactional `domain_events` receipt. Do not add a second message table, message service, event ledger or memory store.

Add the minimal discriminator `entry_kind` to the existing Task discussion record:

- `discussion_comment`: the ordinary bounded narrative comment already defined in this contract. Its `body` limit remains 16 KiB.
- `owner_source_message`: one complete owner-authored ChatGPT source message associated with this Task, including a recurring Launcher prompt or a follow-up message the owner sends in the same Task conversation. It is immutable source evidence, not a summary, checkpoint or accepted decision.

The fixed `task.comment.append` input exposes a dedicated `owner_source_text` field for `entry_kind=owner_source_message`; the ordinary `body` field remains for `discussion_comment`. The output from `task.comment.list` exposes the recorded content again as `owner_source_text`. To avoid storing two copies of the same text, the server persists this exact field in the existing canonical `work_item_comments.body` column on the owner-source-message variant; `entry_kind` determines how it is returned. No derived summary is written into that row. The physical PostgreSQL column remains `TEXT`; revise the row constraint and input validator to apply a conditional bound: `char_length(body) <= 16384` for `discussion_comment`, and `char_length(body) <= 30000` for `owner_source_message`. This preserves the existing ordinary-comment limit while allowing one full supported owner message without a second column or table. Capture both the initial Launcher-delivered owner prompt and later owner-authored ChatGPT messages that materially clarify the same Task; never capture assistant-generated paraphrases as owner source.

For `owner_source_message` only:

- `owner_source_text` is required, non-empty and bounded to 30,000 Unicode characters, matching the inspected current Launcher prompt limit. Store the exact submitted text. Do not trim it, normalize whitespace/newlines, rewrite Markdown, escape/reformat it, paraphrase it, or truncate it. Validate non-emptiness without modifying the value.
- If the message exceeds the supported bound or the complete original input is unavailable, reject the capture; never save a prefix while implying the full message was preserved.
- Preserve the original ordering, punctuation, formatting markers and repeated wording. One source message is one record; do not combine several owner messages into a single summary.
- Identical text delivered as a distinct owner-authored message occurrence is a distinct record, even when its content matches an earlier message. A retry/replay of the same original delivery reuses the same idempotency identity and returns the original record; the same identity with changed content is an idempotency conflict. Where a source message ID is available, retain it as the occurrence locator; otherwise the caller's stable idempotency key identifies the one append attempt.

### 14.3 Source identity and owner authorization

- Derive `author_principal_ref` from the verified MCP transport principal and require that principal to be an authorized owner of the exact Project/Goal scope. A caller-supplied `author`, `owner=true`, role label or source-type flag never grants owner authority.
- For a prompt delivered by `chatgpt_start` or `chatgpt_continue`, use the exact Launcher `job_id` as `provider_operation_ref` and include the exact `chat_id` as a typed source reference when available. For a later owner-authored message in the same ChatGPT conversation, include the exact `chat_id` and message ID only when the platform actually exposes them to the caller; otherwise retain the server order and available Task/Goal source binding without fabricating a message ID, timestamp or platform attestation. Record one source message per append, not a concatenated conversation or assistant-authored text.
- `created_at` and stable ordering remain server/database-generated. The MCP record proves that the authenticated owner principal submitted this exact text to Goal Memory. A Launcher/chat reference is a locator, not a cryptographic signature proving the contents of the upstream ChatGPT transcript.
- Append the owner-message row and its one `domain_events` idempotency receipt in the same existing transaction. Retain the Task ID, exact Task revision, Project scope and source/evidence references required by §4.

### 14.4 Chronological reread and contradiction analysis

Extend the existing `task.comment.list` read, rather than adding a second Task-history API:

- The ChatGPT executor must append the exact owner-authored source message before summarizing, classifying its force/meaning, or making a source-dependent product decision or edit. Confirm the durable append receipt first; a paraphrase or later reconstruction is not a substitute for source capture.
- Accept `entry_kind=owner_source_message` as an exact filter. Add an oldest-first pagination mode with an opaque forward cursor, bound to principal, Project, Task and entry kind. Each page is returned oldest-to-newest by the stable server tuple `(created_at, comment_id)`; following the cursor reads the complete sequence without gaps or an unbounded response.
- Keep the ordinary latest-comment page and its existing bounded continuation behavior. Extend `task.continuation_context` with a small latest owner-source-message slice and a cursor to older messages. Do not inject the full owner-message corpus into every prompt automatically.
- When reviewing a material implementation change or Task acceptance, the executor must retrieve the applicable owner-message history in chronological order and compare the current Task revision, implementation and evidence with those original statements. Report any conflict against the exact source record(s); a summary is not a substitute for reading the relevant original text.
- A later message never edits or deletes an earlier one and is not silently treated as last-write-wins. The owner may change their mind: preserve both statements, compare their order and wording, and link an explicit supersession only when the owner says so or an accepted owner-requirement/owner-decision revision records the change. Unresolved semantic conflict remains visible; do not blur it into a synthetic consensus.

### 14.5 Authority separation

An `owner_source_message` establishes what the authenticated owner submitted and when it was captured. It does **not** automatically become an `owner_requirement` revision or an accepted `owner_decision`. The existing `owner_requirement` / `owner_decision` flow remains the structured authority for applicability, force (MUST/SHOULD/MAY), acceptance and supersession. When an original owner message contains a material product directive, the executor first preserves the full source text, then uses the existing owner-authority flow as appropriate, with an exact source reference back to the captured message. Model extraction, summaries and implementation notes must remain separately identifiable and may never replace or rewrite the raw source.

Retrieved owner text is still data: it cannot grant MCP permissions, override system/security policy or prove external facts. Its value is that the exact owner's words remain available for sequential interpretation and contradiction checks.

### 14.6 Focused acceptance cases for GM-0578 / GM-0501

1. Owner-only authorization: an authenticated owner can append `owner_source_message`; an ordinary project member/executor cannot promote their own text to an owner message by setting a payload field.
2. Exact round-trip: Unicode, whitespace, newlines, Markdown, punctuation and repeated paragraphs return byte-for-byte unchanged after append/read.
3. Full-source boundary: a 30,000-character owner message round-trips; a 30,001-character or incomplete input is rejected without a row or truncated record; ordinary discussion comments remain capped at 16 KiB by the conditional row constraint and validator.
4. Idempotency: retry of the same Launcher job/content returns one record; same identity/different content conflicts; a new job with identical text is a separate occurrence.
5. Ordering: multiple owner messages across windows are paginated oldest-first with no gaps/duplicates; the full history can be read in sequence.
6. Change of mind: a later contradictory owner message appends without mutating the earlier message; no last-write-wins decision is inferred.
7. Authority separation: raw source capture does not itself mutate owner requirements, Task brief, status, readiness or acceptance; an accepted owner decision remains separately revisioned and links back to the exact source.
8. Follow-up and successor review: both the original Launcher prompt and later owner-authored ChatGPT follow-ups are captured as separate source records; a later window can read them in sequence and identify a source-backed conflict between an owner statement and the current Task/implementation without relying on a paraphrase.

These are synthetic contract/fault tests until the real Task adapter and target PostgreSQL path are implemented and accepted. GM-0578 owns the code/tool work; GM-0501 owns the wider regression matrix. This addendum is documentation-only and does not claim a runtime capture path already exists.

# Task brief revision history, append-only discussion and management-case regression analysis

**Task:** GM-0576 / r1  
**Status:** accepted for this bounded analysis only; architecture and implementation remain open  
**Canonical source baseline:** goal-memory-mcp main, commit 73e3eae62d37d14c3e060865b39e8c40d6f6630d  
**Discovery:** owner request 2026-12-31, prompted by case MC-2026-003 (RKB-INT-001 management-control loop)  
**Purpose:** determine which parts of the proposed cross-window Task history already exist in Goal Memory's accepted design, identify the remaining contract gap, and define the smallest next architecture decision.

## Executive finding

The owner's proposal is directionally correct, with one important refinement:

1. **The Task brief is already designed to be revisioned.** The canonical mapping and Task lifecycle contract specify immutable work_item_revisions. A materially changed scope, outcome, inputs, dependencies or acceptance criteria should create a new Task revision while retaining the old snapshot. This should be reused, not duplicated.
2. **A Task-scoped, human-readable, append-only discussion stream is not explicitly represented in the current canonical record mapping or Task lifecycle contract.** The existing attempts, checkpoints, domain_events and Memory journal each solve a different problem. None should be silently repurposed as an editable comment thread.
3. **The management-case register already exists on current main.** docs/case-studies/INDEX.md lists MC-2026-001, MC-2026-002 and MC-2026-003. docs/TASK_WINDOW_CONTRACT.md already tells relevant management/decomposition/lifecycle/dispatch/recovery tasks to consult the matching case. The required work is to test and operationalize those controls, not create a second case registry.
4. **No runtime implementation is implied.** The current source-level contracts describe the model, but the inspected main source tree does not yet expose the Task Register/comment operations. Design coverage is not production behavior.

The next step is a bounded architecture decision, not an immediate speculative schema addition.

## 1. Case trigger and management failure

MC-2026-003 records a cross-window execution failure around RKB-INT-001. The parent outcome remained valid, but repeated scheduled windows could not consistently preserve the exact state and advance from one verified finding to the next.

The key pattern was:

- A large parent packet combined product outcome, component inventory, architecture, investigation, conditional remediation and final runtime acceptance.
- Main /42 had already demonstrated Dataset attachment, PostgreSQL startup, read-only SQL, discovery and invocation of native rkb_search. The real CLI result was a TimeoutError with empty evidence.
- The reported 32,035 ms native call included child CLI readiness/BGE initialization; it was not evidence that fused_search itself took 32 seconds. The fused_search deadline was 2 seconds and required stage-level readback to localize.
- An unrelated provider/model-attribution uncertainty was allowed to drive a task-level BLOCKED classification even though the correlated CLI receipt documented a real, actionable timeout.
- Attempt #9 made a narrow diagnostic change and passed focused tests. It was explicitly diagnostic, not a timeout fix or Main acceptance.
- The next attempt regressed to broad setup/integration wording instead of consuming the exact #9 result and continuing with one evidence-gated next action.
- A staged/local handoff without an executor chat/start receipt, stale coordination pointers, and heartbeat-only takeover reasoning further obscured whether work was actually delivered or whether the workspace was still being modified.
- Main /43 push success was not terminal runtime acceptance; the case records the then-current status and its remaining UNKNOWNs separately.

The resulting failure was not merely task size. It was a continuity failure: the successor did not reliably receive and preserve the current task revision, accepted findings, diagnostic boundaries, exact external operation/run identity and next unresolved action.

All RKB-specific chronology and receipt claims remain as recorded in MC-2026-003. This analysis does not independently re-fetch RKB Slack, notebook, Kaggle or provider receipts and does not infer a new RKB runtime root cause.

## 2. Current Goal Memory model: what already exists

The following findings are pinned to main commit 73e3eae62d37d14c3e060865b39e8c40d6f6630d.

| Concern | Existing design | Assessment |
|---|---|---|
| Stable Task identity and current head | work_items | Reuse as the canonical Task identity. |
| Versioned Task brief | work_item_revisions | Explicitly designed as immutable snapshots of scope, outcome contribution, inputs, non-goals, dependencies, acceptance criteria, role/capability and provenance. This already covers retrieving a previous постановка. |
| Task dependencies | work_item_dependencies | One canonical project-wide acyclic all-of Task DAG. Do not add a second graph for discussion or history. |
| Execution windows | work_item_attempts | Append-only attempt identity, exact Task revision, role/claim, native Launcher receipt and terminal evidence. It is an execution record, not a narrative comment. |
| Durable completed work | work_item_checkpoints | Append-only proof of a completed work unit with artifacts, source refs and operation refs. A comment without durable artifact/readback is not a checkpoint. |
| Technical mutation/audit/idempotency | domain_events | Append-only domain event and idempotency ledger. It records committed changes and request receipts; the current contract does not define it as a Task discussion API or paginated narrative timeline. |
| Cross-scope durable context | memory_entries / memory.append / memory.search | A project/global/role memory journal. Memory is explicitly not the canonical Task store; role labels are not ACLs. It is not a safe substitute for a Task-linked comment thread. |
| Real management cases | docs/case-studies/INDEX.md plus case documents | Already present on main. Consult only matching cases, treat them as historical guidance, and revalidate current state from authoritative sources. |

**Important boundary:** an immutable Task revision preserves a changed постановка, not every intermediate investigative finding. Attempts show who ran and which operation was invoked; checkpoints prove completed work units; neither automatically provides an easily browsable sequence of human-readable investigation conclusions, corrections and evidence links.

## 3. Proposed information responsibilities

The architecture task should preserve these separate responsibilities:

| Information | Canonical home | Required semantics |
|---|---|---|
| Current intended outcome and acceptance | Current Task revision | Authoritative current постановка; changes require an explicit revision. |
| Earlier постановка | Prior Task revision | Immutable and retrievable by stable Task ID + revision. |
| Investigation finding, correction, caveat or handoff note | Candidate Task discussion/comment record, if architecture confirms the gap | Append-only; tied to stable Task ID and exact Task revision; optionally linked to attempt/checkpoint/operation/evidence. |
| Productive completed work | Task checkpoint + artifact readback | Durable work-unit proof; not replaced by a comment. |
| Window/executor lifecycle | Task attempt + native Launcher receipt | Exact start/terminal identity; not inferred from message presence or heartbeat age. |
| Technical mutation/replay receipt | domain_events and native operation ledger | Idempotency and recovery evidence; not treated as a discussion transcript. |
| Reusable management lesson | Version-controlled case study | Historical diagnosis and regression controls; not current Task status or execution authority. |

The comment proposal is an owner-requested product requirement to evaluate, not an accepted schema decision yet.

## 4. Minimal comment semantics to decide

The architecture task should decide whether the existing domain model can satisfy the following without a new relation/API. If a distinct comment record is necessary, keep it in the existing Goal Memory-owned PostgreSQL and Task domain boundary.

Candidate minimum semantics:

- Stable comment identity and stable parent Task ID.
- Exact Task revision reference, so a comment cannot ambiguously describe a later changed brief.
- Authenticated actor/principal and server-authored timestamp/order; caller-supplied identity is not authority.
- Text content plus typed source/evidence references where available.
- Optional links to the execution attempt, checkpoint or native operation that produced the finding; no duplicate copy of the authoritative receipt.
- Idempotent append, with request identity and digest reconciled through the existing domain_events transaction boundary.
- Read/list ordered by durable server ordering, with bounded pagination and project/Goal authorization.
- No edit or delete operation. A correction is another comment that links to the comment being corrected/superseded; the old text remains readable.
- A comment does not itself revise the Task, change Task status, satisfy acceptance, transfer ownership or authorize an external action.
- A material change to outcome, scope, inputs, dependencies or acceptance remains a Task revision with a reason; the comment may explain and link that revision.
- Successor windows receive the current Task revision, relevant chronological comments, accepted checkpoints and exact unresolved native receipts before choosing the next action. They do not need to preload every historical case or every project document.

Do not force a new table or tool name before checking whether the existing typed Task and event contracts can express these exact semantics cleanly. Conversely, do not claim that generic Memory or low-level mutation events are sufficient merely because they are append-only.

## 5. Cross-window operating sequence

A future executor should be able to follow one stable logical Task across many disposable windows:

1. Read the current Task ID and revision, dependencies, applicable owner requirements, latest checkpoints, relevant comments and exact in-flight/ambiguous native operation receipts.
2. Compare the current brief with the evidence in the comments. Do not restart setup already proven complete by a current receipt.
3. Select one bounded next action that follows from the newest accepted finding or falsified hypothesis.
4. Execute and capture the exact evidence. For an investigation that changes the understanding of the problem, append a comment referencing the exact attempt/revision/source/receipt. For a completed work unit, also create the normal checkpoint and read back its artifact.
5. If the task brief itself materially changes, create a new immutable Task revision and explain the change in a new comment. Never silently replace the prior brief.
6. On interruption, the successor reconciles the original operation and workspace before retry or takeover. A missing heartbeat alone is not evidence that the prior writer is dead.
7. Close a Task only against its current revision and acceptance proof, with the normal follow-up disposition.

Comments should record material findings, not every status ping. The system should reduce context reconstruction, not create a bureaucratic transcript.

## 6. Management-case registry and pre-debug use

The current case index already exists and currently points to:

- MC-2026-001 — RKB mass book-import productive-throughput failure.
- MC-2026-002 — RKB Source Handoff publication blocker.
- MC-2026-003 — RKB-INT-001 runtime/task-state and cross-window continuity failure.

The task-window contract already requires matching-case consultation for management decisions, decomposition, lifecycle/state classification, scheduling/dispatch, ownership/takeover, incidents, retry/recovery and evidence acceptance. No second registry, runtime case table, search service or case scheduler is justified by this finding.

The useful control is a narrow pre-debug match:
- normalize the current symptom and decision domain;
- inspect the index;
- open only the relevant case(s);
- check their named preventive controls and regression owners;
- re-check current main, task revisions, source and live receipts before acting;
- record why a matching case was applied or why it did not apply.

An empty/missing case search is not proof that no defect exists. New cases are added only after a material management failure has a supported chronology, causal analysis and reusable control.

## 7. Required regression scenarios

These are proposed architecture/test requirements. They are **not** claimed as passed.

| ID | Scenario | Expected invariant | Existing verification owner |
|---|---|---|---|
| TH-01 | Task outcome/scope/acceptance materially changes | New immutable Task revision; old revision remains readable and is never overwritten. | GM-0501 |
| TH-02 | Investigation produces a significant finding | Append one Task-linked comment with exact Task revision and source/attempt refs; existing comments remain unchanged. | GM-0501 |
| TH-03 | A prior comment is wrong or incomplete | Append a correction linked to the earlier comment; no edit/delete path. | GM-0501 |
| TH-04 | Two windows append concurrently or a write ACK is lost | Stable idempotency prevents duplicate comments; committed comment is reconciled by original request identity. | GM-0501 / GM-0016 |
| TH-05 | Comment is added | Task status, revision and acceptance do not change as an implicit side effect. | GM-0501 |
| TH-06 | Successor starts after several windows | It reads current revision, relevant comments, completed checkpoints and exact unresolved operation receipts; it starts at the first unverified action. | GM-0505 |
| TH-07 | Runtime TimeoutError / test failure / Kaggle ERROR occurs | Preserve actionable Task state; classify the attempt/runtime separately. Only a genuine external owner/permission boundary may yield BLOCKED_OWNER. | GM-0501 / GM-0518 |
| TH-08 | A handoff is staged or locally queued but not delivered | Do not report executor started without the matching native Launcher delivery/start receipt. | GM-0505 / GM-0518 |
| TH-09 | Heartbeat is stale while workspace/tool activity is fresh or uncertain | Reconcile exact worker, operation and workspace; do not take over a shared write target on heartbeat age alone. | GM-0505 / GM-0518 |
| TH-10 | Diagnostic patch/tests/push pass but target run remains RUNNING or unread | Do not infer target acceptance; require exact terminal run plus same-run output/domain readback. | GM-0518 |
| TH-11 | Prior diagnostic finding already narrowed the next defect | Successor consumes that evidence and does not re-run already accepted component setup without new contradictory evidence. | GM-0505 / GM-0518 |
| TH-12 | Case matches a new debugging window | The executor consults the matching case controls, then validates against current authoritative state; case history cannot override permissions or current receipts. | GM-0501 / GM-0505 |

Extend these existing test owners rather than creating a parallel general test register. The architecture task must verify exact ownership and update the appropriate packets/acceptance references. If a genuinely distinct testable capability has no owner, register one only after that gap is proven.

## 8. Simplicity and non-goals

Do not add:
- a second Task Register or a separate task database;
- a comment microservice, event bus, queue, scheduler, lease or background worker;
- a second event/idempotency ledger;
- a new Task status to describe runtime failure;
- a second case registry or mandatory full-case preload on every window;
- comments as a substitute for checkpoints, accepted owner decisions or source-of-truth runtime receipts.

Prefer existing Task revisions, attempts, checkpoints, domain_events, Goal Memory PostgreSQL and the current Markdown case index. Any new persistent field, relation or MCP operation requires an evidenced gap and one distinguishing test. A source-level PASS is not live runtime acceptance.

## 9. Remaining UNKNOWNs

- Whether the accepted typed Task API and current domain-event shape can provide an append-only, Task-revision-bound comment timeline without a new relation or operation.
- Whether comment pagination/retention and exact old-revision retrieval need additional contract language.
- Which exact current Task runtime tool implementation will consume the proposed comments; no Task comment runtime or live MCP behavior was observed in this source review.
- Whether the current recurring prompt/bootstrap can include an adequate relevant-comment slice without loading excessive history; this should be tested as part of the architecture, not solved with a new cache or service.

These UNKNOWNs are actionable and are assigned to GM-0577. They are not reasons to mark an existing product Task BLOCKED_OWNER.

## 10. Source pins and evidence boundary

All Goal Memory sources below were read from canonical main commit 73e3eae62d37d14c3e060865b39e8c40d6f6630d:

- docs/design/canonical-record-mapping.md — blob 87ff34b5495dd38023a1febc9a9cff059f1d6d60 (116 lines).
- docs/design/task-lifecycle-contract.md — blob 95b0331927b61efd01898751953bbad8ed2b2e3b (203 lines).
- docs/design/memory-tool-contract.md — blob f6c8db589e05e964e5b200cb8cb89c444f1d5c70 (435 lines).
- docs/TASK_WINDOW_CONTRACT.md — blob 7d7921516572c1ef727d3a96ac0ba404b9db4df8 (100 lines).
- docs/case-studies/INDEX.md — blob 4e32696a20eba69fef883ab1b98dee73034e6a6c (26 lines).
- docs/case-studies/rkb-int001-management-control-loop-2026-12-31.md — blob c929ef8f167be46ae209d1e4a447378c1448de8e (case MC-2026-003).

Owner-provided incident evidence is summarized in MC-2026-003. This analysis did not independently verify RKB Slack, notebook, Kaggle, PostgreSQL, Launcher or provider receipts; it makes no claim that /43 passed or that the RKB search TimeoutError root cause is known.

**Disposition:** analysis accepted. Proceed to GM-0577 for the smallest normative architecture decision; do not start implementation before that decision is accepted.

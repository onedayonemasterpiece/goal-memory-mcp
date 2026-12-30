# Recurring Goal gap analysis and dependency-to-outcome trace contract

| Field | Value |
|---|---|
| Task | GM-0557 / P0 / [ARCHITECTURE] |
| Status | Architecture candidate; independent review, runtime implementation and target acceptance remain separate |
| Date | 2026-12-30 |
| Canonical repository | `onedayonemasterpiece/goal-memory-mcp` |
| Design base | `main` at `bf6f99487ac0d63433616f25646e4daf534b47ce` |
| Parent analysis | GM-0556, `docs/research/recurring-gap-analysis-and-outcome-traceability-audit.md`, blob `65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1` |
| Normative architecture | `docs/goal-memory-coordination-mcp-2026-12-27.md`: historical design-base blob `0683197431d0da9801d1af89e0454e15a4deef20`; current `main` readback blob `dd0b671a4e897ac5ca6e1da366a28785027b5e0f` (2026-12-30). §§9, 10.6 and 48–56 are text-identical between these blobs; current §10.7 is separately addressed below. |
| Existing contracts | GM-0530 blob `bbb88ab72521f9357d95dcb447f42329a2b048ab`; GM-0551 blob `a85149b4e5c69eb2359891f736da2a6d4f5b7a13` (§3.1 periodic-review source); lifecycle v7 blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261`; GM-0560 instruction-layer design candidate blob `de5a10b3cfd9b6d6d90c2de3cc17c062ea413202` (still CHECKPOINTED, not yet accepted). |
| Active cadence evidence | Launcher `chatgpt_goal_status` readback on 2026-12-30: Goal `goal-memory-mcp`, lane `main`, active, `interval_minutes=20`, prompt `updated_at=2026-12-30T19:09:15.982Z`, `run_count=125`; the active prompt states “Periodically reprioritize the backlog (at least every 3 completed windows...)”. This prompt readback plus GM-0551 §3.1 is the cadence authority; the generic template is not. |
| Primary consumers | Recurring Goal executor, Goal Integrator/Prioritizer, Task executor and verifier |
| Next implementation owner | GM-0558, gated on GM-0557 acceptance, GM-0560 acceptance for instruction-layer integration, and its existing runtime prerequisites |

## 1. Decision

Implement **one composite, bounded Goal review-analysis Task** for each due review. It has two mandatory, separately reported sections produced from the same authorized source snapshot:

1. **Outcome/criterion gap analysis:** determine whether every active mandatory outcome, criterion and guardrail has an executable Task path and the appropriate terminal evidence.
2. **Dependency-to-outcome lineage:** trace prerequisite roots forward through dependent Tasks to each applicable capability/milestone and mandatory criterion, and trace every mandatory criterion backward to its required Tasks, prerequisites and evidence.

Do not create two independent review Tasks by default. The two sections use the same Goal, criteria, decomposition, Task graph and evidence snapshot; separating them would permit inconsistent conclusions and duplicate review work without a distinct consumer or verification boundary. A later source-backed implementation finding may justify a separate Task only if it demonstrates that the two outputs have materially different inputs, consumers or acceptance.

Use the existing **recurring Goal lane** for wake-up and serial progress, the existing Goal/Task lifecycle and project-wide Task DAG for work, and existing domain-event/idempotency receipts for writes. The full analysis is not run on every 20-minute wake-up. Each wake-up performs a cheap read-only freshness/due check; the composite Task runs only when a defined trigger is due. There is no new scheduler, timer, service, worker, queue, lease, gap registry, milestone store, review database or second DAG.

The smallest integration is an enriched **read-only `goal.review` projection** plus the existing Task flow:

- `goal.review` supplies domain-source freshness, material-change triggers, the bounded coverage/lineage projection and exact evidence pins. It never writes, creates work, claims or accepts anything.
- The recurring executor evaluates the owner-configured periodic cadence from its own native Launcher receipts. This host-side decision is not a Goal Memory MCP runtime feature and must not be implemented by embedding a Launcher/DevCoveer client in the product.
- Existing `task.create` creates the composite review Task when due; existing `task.next`, `task.start`, `task.checkpoint` and `task.closeout` execute and close it under their current guards.
- The recurring Goal executor itself remains the default serial worker. After creating a due Task it can select that Task through `task.next`; it does not depend on an optional child-window callback.
- The analysis Task records findings and their explicit dispositions in its normal artifact/checkpoint/closeout. Missing prerequisites are created through the normal Task creation path before closeout.

**Implementation boundary:** the source audited by GM-0556 exposed only `goal.bootstrap` in the executable fixed tool registry; its server test asserted the same. Goal/Task persistence, `goal.review`, `task.next` and this analysis are therefore target capabilities for GM-0558 and the existing Goal/Task owners, not capabilities claimed to exist today.

## 2. Authority and source snapshot

### 2.1 Sources of truth

The review operates on the following existing authoritative records:

| Information | Authority used |
|---|---|
| Desired product result, owner, scope and current Goal revision | Canonical Goal and immutable Goal revision |
| Owner MUST/SHOULD/MAY directives and accepted decisions | Existing owner-requirement/decision records and their exact active revisions |
| Mandatory criteria and guardrails | Existing Goal criterion/guardrail records and revisions |
| Applicability and outcome-first plan | Versioned Goal decomposition artifact, including its exact digest and linked criterion refs |
| Work identity, contribution and dependencies | Canonical Task/WorkItem records, immutable Task revisions, project-wide all-of `depends_on` graph, owning Goal and supporting-Goal links |
| Task acceptance | Canonical Task closeout, criterion-to-evidence refs and artifact/source readback |
| Runtime or provider result | Original native request/job/run/operation ID, provider-owned terminal receipt and same-run output/domain readback |
| Execution continuity | Existing claim, attempt, checkpoint, worktree binding and domain-event/idempotency records |\n| Effective instruction context | Once GM-0560 is independently accepted, the exact standard-library release, Project/Goal instruction-set revisions and targeted override provenance governing the review Task. These are procedural context, not owner MUST/decision records or authorization grants; this contract does not create or duplicate their store. |
| Periodic wake-up/completion | Owner-authorized external Goal/Launcher control plane; the recurring executor reads its native receipts. The Goal Memory MCP runtime has no Launcher client dependency. |

The Markdown implementation register remains the only bootstrap backlog until the runtime Task Register has been implemented, populated with stable IDs/provenance and accepted. Once migrated, the runtime register alone is authoritative. A report, memory note, Launcher prompt or derived trace is not a second Task store.

Owner proposals remain `PROPOSED`; only an owner-authenticated accepted decision for the exact revision changes active requirements. A model assertion, recommendation, Task status, commit or Launcher delivery does not become an owner decision or a verified product fact.

### 2.2 One coherent review snapshot

Read Goal, active requirements/decisions, criteria/guardrails, decomposition metadata, relevant Tasks and dependency edges under one authorized, coherent Goal Memory database snapshot. The returned projection must identify:

- Goal ID and immutable revision;
- active owner requirement/decision IDs and revisions;
- criterion and guardrail IDs/revisions;
- decomposition artifact revision/digest and its Goal/criterion lineage;
- every included Task ID/revision, owning Goal and supporting-Goal links;
- exact dependency edge set and the snapshot/read boundary;
- accepted Task/checkpoint/evidence refs and the relevant source revisions;
- review trigger, scope and the last accepted review Task/artifact reference;\n- where the accepted GM-0560 model is available, the exact effective instruction context (standard-library source/package revision, Project and Goal instruction-set revisions, rule/override IDs and revisions, author/scope/provenance) used for the review Task.

A deterministic digest may summarize the included Task nodes/edges and source revisions, but it is a computed snapshot identifier, not a new persisted DAG or registry. The normal review Task stores the source refs/digest and read time in its artifact/checkpoint.

Native provider and Launcher receipts do not share a PostgreSQL transaction snapshot. Pin each by its exact native ID, source/target, terminal state, artifact/output reference and observation time. Do not imply distributed atomicity. A receipt that cannot be read or whose source pin is stale is `UNKNOWN`.

Authorization is resolved for the authenticated principal against the current project/tenant membership snapshot. Do not accept caller-supplied owner or role flags, expose inaccessible project or Task counts, or treat a cross-Goal supporting link as an access grant. If authorization or any required source is incomplete, report the exact `UNKNOWN` and next safe read/probe; never return a partial graph as an empty successful result.

## 3. Due policy: cheap check each wake-up, bounded analysis only when triggered

### 3.1 Due triggers

| Trigger | Decision |
|---|---|
| Goal activation or first review; no accepted analysis covers the active Goal revision | Full composite analysis is due |
| Material change to outcome, consumer, scope, owner MUST, mandatory criterion, guardrail or technical constraint | Reanalyse the changed criterion/path and affected dependent paths |
| Material change to the decomposition artifact, its component/source pins or milestone applicability | Reanalyse the affected capability/milestone paths and shared prerequisites |
| Material change to the project Task graph, Task goal-alignment, ownership/supporting links or relevant Task revision | Reanalyse the changed nodes/edges, their ancestors and downstream consumers |
| Target/runtime/provider failure, falsified hypothesis, incompatible API/source revision or terminal run evidence that invalidates a prerequisite or sequencing assumption | Reanalyse the affected path and its alternatives; preserve unrelated accepted paths |
| Acceptance of a capability/milestone or Task when it changes the remaining critical path or evidence coverage | Reanalyse the affected remaining path |\n| Material change to an effective instruction that governs this review's scope, method or evidence contract (under GM-0560 after acceptance) | Refresh the review procedure/provenance and reanalyse only the affected scope; do not promote procedural instructions into owner requirements or automatically change Goal criteria |
| Existing owner-configured periodic outcome-review boundary | Full current-Goal composite analysis is due even when no material revision was observed |
| No applicable trigger and all required source watermarks are current | Not due; return the authoritative comparison that supports this decision |

### 3.2 Periodic boundary and wake-up rule

The current active persistent Goal prompt for `goal-memory-mcp` / lane `main` requires backlog reprioritization at least every three completed windows (exact `chatgpt_goal_status` readback 2026-12-30; Goal record `updated_at=2026-12-30T19:09:15.982Z`). Accepted GM-0551 §3.1 (blob `a85149b4e5c69eb2359891f736da2a6d4f5b7a13`) interprets that active owner prompt as periodic outcome review/reprioritization and explicitly says not to infer the cadence from the generic Goal template. This is the source-backed periodic boundary for the composite gap/lineage review; it is not an interval invented by GM-0557:

- On **every** normal Goal-lane wake-up, perform only the bounded read-only freshness/due comparison.
- A full composite analysis must run on activation/first review, a material trigger above, or no later than the third completed Goal window after the last accepted composite analysis.
- The recurring Goal executor counts completed windows from the native Launcher job/report receipts for this Goal lane and compares them with the exact `review_through_job_id` recorded by the last accepted composite analysis Task. The executor must reconcile ambiguous jobs by their original IDs. A queued/sent/read job is not a completed window; only a matching terminal window report counts. Store the exact receipt IDs establishing a periodic trigger in the review Task's provenance; do not introduce a local counter, timer or scheduler.
- A 20-minute interval is the wake-up configuration, **not** a new 20-minute deep-analysis cadence or a service-level guarantee.
- The Goal Memory MCP runtime does not call the Launcher or DevCoveer. The recurring executor supplies the exact current/periodic Launcher receipt reference when it creates a due review Task, classified as an external observation (`OBSERVED`), not as a verified Goal Memory product result. `goal.review` remains independent of the Launcher and reports only current domain-source freshness and material-change triggers.
- If the executor cannot read/reconcile relevant native receipts, periodic due is `UNKNOWN`, not `NOT_DUE`. First resume any existing review Task with an unresolved cadence episode. The episode anchor is stable across windows: derive it from the last accepted analysis watermark (`review_through_job_id`, or the exact last accepted analysis Task revision when no watermark exists) plus the earliest exact unresolved Launcher receipt ID after that watermark. If no unresolved receipt ID can be read, use the stable last-accepted analysis watermark/Task revision plus the canonical source-snapshot digest and a fixed `cadence-unknown` discriminator. Persist this anchor in that review Task's existing artifact/checkpoint and its normal idempotency envelope; subsequent windows reuse the same anchor, append observations and reconcile the same original receipt IDs. **Never use each successive current Launcher job ID as a new trigger anchor.** Create one bounded review Task for that unresolved episode only; a distinct periodic intent begins only after the prior episode is resolved and a later qualifying boundary is established. This preserves UNKNOWN without converting every window into a new Task.

The read projection returns domain-source freshness, material trigger(s), exact source revisions compared, last accepted analysis Task/revision, affected paths and next safe read/probe. The external recurring executor combines that result with its native periodic-cadence decision. Neither a normal window nor a heartbeat, wording edit or Task completion that leaves the causal/evidence path unchanged alone invalidates the plan.

### 3.3 Full versus targeted review

- **Full review:** activation/first review, periodic due boundary or a change that invalidates the overall source/plan baseline. Check all active mandatory criteria, all applicable milestone sections (or the direct Goal→Task path), relevant project-wide dependencies, shared roots, Goal ownership and evidence paths.
- **Targeted review:** a material change confined to a criterion or branch. Walk backward through the changed branch's necessary prerequisites and alternatives, then forward through its dependent Tasks/capabilities. Include shared prerequisite roots and run a consistency/orphan check against all mandatory criteria so the targeted pass cannot hide a new dangling path.
- **Cheap wake-up check:** compare authoritative revisions, artifact pins, relevant Task/edge watermark and material evidence to the last accepted review. Do not fetch every Task packet or provider log when no source changed.

The review projection explains whether the plan is stale and which paths are affected. It does not silently revise a Goal, rewrite a decomposition, invalidate accepted evidence or change Task state.

## 4. Composite analysis Task lifecycle and idempotency

### 4.1 Creation and selection

When `goal.review` returns `DUE`, the recurring executor:

1. Uses the exact review snapshot, trigger and affected paths returned by `goal.review`.
2. Searches current Tasks for the same review intent and source snapshot. If one is IN_PROGRESS, CHECKPOINTED or WAITING_EVIDENCE, reconcile and resume that exact Task/attempt/operation; do not create another writer.
3. Otherwise creates one bounded composite analysis Task through existing `task.create`. Its goal alignment points to the owner Goal and the mandatory criteria/capabilities it reviews. Its acceptance requires both report sections, source pins, a full/targeted coverage check, explicit finding dispositions and a next safe action.
4. Uses existing `task.next` for selection and existing `task.start` for the guarded attempt/claim. `goal.review` itself does not claim or start the analysis Task.
5. Saves the evidence artifact and readback as an ordinary Task checkpoint. The closeout follows GM-0551 and accepts only when both sections and every finding disposition are present.

If multiple recurring windows overlap, the same source snapshot/trigger must resolve to one logical Task/create receipt through the existing project-scoped idempotency envelope. Use a stable key derived from the Goal ID, analysis kind, canonical source-snapshot digest and trigger anchor (exact material revision set or periodic Launcher receipt identity). Same key and same payload returns the original Task/receipt; same key with changed payload is an idempotency conflict. A later distinct material revision or periodic boundary is a new review intent. Do not introduce a review ledger, mutex, lease or retry controller.

If a task or commit response is lost, read/reconcile the original Task/domain-event idempotency key and operation ID before any retry. The review Task must not duplicate a live provider action or treat its window ending as proof that the Task failed.

### 4.2 Task status and interruption

Use the existing GM-0105/GM-0551 Task status vocabulary without adding a review-specific status:

- `OPEN`: an explicit required source/input or prerequisite is unavailable or invalid.
- `READY`: all required dependencies/inputs are satisfied; executor suitability and resource availability are reported separately.
- `IN_PROGRESS`: the exact attempt/claim owns the review Task's write target.
- `CHECKPOINTED`: at least one report section/source path is durably read back, but required analysis or dispositions remain.
- `WAITING_EVIDENCE`: an exact already-submitted native operation's terminal receipt/output is outstanding.
- `BLOCKED_OWNER`: only a real owner authority/decision/manual action prevents the next consequential step and no authorized route exists.
- `ACCEPTED` / `SUPERSEDED`: terminal historical outcomes under the existing closeout/revision rules.

`UNKNOWN` remains epistemic data in a finding or source result, never a Task status. An interrupted analysis resumes from its exact checkpoint and first unverified source path. A lost window does not fail the logical Task, free a claim, or authorize a duplicate. The next Goal wake-up reconciles the original attempt and receipt.

### 4.3 No-progress and findings disposition

The composite Task is useful only if it produces a checked coverage/lineage result or a specific, falsifiable next action. An unchanged source snapshot plus an unchanged previous conclusion does not justify repeating the same analysis indefinitely. If a probe is inconclusive, record what it did and did not establish, select a genuinely distinguishing next probe, or continue an independent READY Task.

Every material finding is dispositioned in this same closeout:

1. `resolved_in_scope` — the current analysis conclusively establishes that the suspected gap is not a gap or resolves it within its bounded scope;
2. `existing_task_ids` — one or more exact canonical Tasks already own the necessary work; link them and update only their evidence/dependency/status where required;
3. `new_child_task_ids` — a materially distinct necessary Task has already been created and committed to the one canonical Task Register; list its stable ID(s);
4. `no_follow_up` — evidence explains why no additional work is actionable.

An actionable `UNKNOWN` is not a fifth terminal disposition. Link an existing bounded investigation or create one through the existing Task path, with exact unavailable source, impact, falsifiable question, cheapest safe probe and acceptance. A source outage cannot be represented as zero gaps or a successful empty graph. Do not ask the owner to authorize ordinary internal task creation.

`task.closeout` does not itself create children. A new child must exist in the canonical Task Register before the parent closeout references it. During bootstrap that means the main-branch Markdown register; after runtime Task Register migration it means the runtime store only.

## 5. Typed gap and lineage projection

The review result is read-only and bounded. It is a response projection/artifact schema, not a new persistent record family.

### 5.1 Top-level review envelope

| Field | Meaning |
|---|---|
| `goal_ref` | Goal ID, immutable revision, owner scope and active outcome/guardrail refs |
| `domain_freshness` | Whether Goal/decomposition/Task evidence is current, materially stale or UNKNOWN; exact source revisions, changed paths and read reason |
| `snapshot` | Authorized database observation boundary, Goal/requirement/criterion/decomposition revisions, Task/edge digest and read time |
| `scope` | `FULL` or `TARGETED`, affected criteria/capabilities/Tasks and reason |
| `applicability` | Formal milestones apply, or direct Goal→Task with the concise GM-0530 rationale |
| `coverage` | Mandatory criteria/guardrail and per-milestone/direct-plan coverage |
| `lineage` | Task nodes, prerequisite→dependent edges, relevant roots, forward consumers and backward paths |
| `evidence` | Task acceptance refs, artifact/source pins, native operation/run IDs, terminal status and same-run readback |
| `findings` | Gaps/orphans/integrity errors/UNKNOWNs, evidence and next safe probe |
| `independent_paths` | READY work/capability branches that remain executable despite one blocked prerequisite |

The response must say whether a section is complete, partial or UNKNOWN in its evidence, and must identify omitted/truncated paths. Do not make a partial response look like a complete graph.

### 5.2 Coverage semantics

For every active MUST criterion and guardrail, report:

- exact criterion/guardrail ID and revision;
- linked capability/milestone section and its Goal-decomposition artifact revision, or the direct Goal→Task applicability reason;
- contributing Task IDs/revisions and their owning Goal/supporting-Goal links;
- required prerequisites and the path through the project-wide DAG;
- acceptance/evidence refs at the required verification level;
- one evidence conclusion: covered, a concrete gap, or UNKNOWN, with reason and exact source.

When milestones apply, produce a separate coverage line for **each** mandatory milestone and each mandatory criterion. One well-covered milestone cannot mask an uncovered one. A shared prerequisite may appear in multiple paths but retains one Task identity and one canonical owner. Optional enablers and alternative implementation routes are labelled as such in the versioned Goal decomposition; they do not dilute mandatory coverage.

When milestones do not apply, do not manufacture them. Trace each criterion directly to its Tasks, dependencies and terminal evidence, and return the GM-0530 reason that direct Goal→Task is adequate.

### 5.3 Dependency direction and roots

The canonical Task field `depends_on` retains its existing all-of semantics. For analysis only, display each dependency as a directed edge:

`prerequisite Task → dependent Task`.

A root is a Task with no incoming prerequisite edge in the selected relevant subgraph. It is not automatically the most important Task or a Task without a Goal contribution. For each criterion/milestone, walk backward from contributing Tasks through every required prerequisite to its root set. For each root, walk forward through all dependent Tasks to the criterion/milestone/Goal contribution it unlocks.

- All required `depends_on` predecessors must be accepted before a dependent Task is eligible; do not encode OR semantics by weakening the DAG.
- Genuine alternatives and optional branches live in the Goal decomposition. Show which alternative is selected/required and why; a not-selected optional branch is not a mandatory gap.
- Merge shared prerequisite roots in the report while retaining their downstream paths to every consumer.
- Preserve parallel branches; do not flatten them into one chain or block an independent path because another prerequisite is unresolved.
- A root that directly completes a mandatory criterion may be its own terminal work path. It is not orphaned merely because no further Task depends on it.
- A root is an orphan only when it has neither a downstream dependent path nor a direct, explainable Goal/criterion contribution or other accepted consumer.
- A Task must have one canonical owning Goal and explicit contribution. Supporting Goals link to the same Task identity; they do not duplicate work or grant cross-project visibility.
- A cycle, dangling/stale reference or invalid cross-Goal edge is an integrity finding even if the Task status text says READY. The canonical mutation path must reject invalid project-wide DAG updates; the review reports observed corruption/UNKNOWN rather than repairing it implicitly.

### 5.4 Evidence path and proof level

A complete path ends in the evidence level the criterion actually requires:

| Evidence class | Sufficient only for |
|---|---|
| Canonical document/artifact plus independent review when required | A documentation/architecture deliverable |
| Exact source revision plus focused local test output | The tested local software contract |
| Real participating components and integration receipt | The stated integration boundary |
| Exact target and source pins, native request/operation/run ID, terminal success and same-run output/domain readback | A runtime-dependent capability |
| Measured/user-visible product output with source, denominator/freshness and guardrails | The corresponding semantic or user outcome |

Task ACCEPTED, commit SHA, provider push/queued/running status, local fake PASS or file existence is not automatically evidence for a later level. Preserve the exact source pin and same-run result. Do not turn a provider operation into a second Goal Memory lifecycle; store its native reference and evidence only.

## 6. Failure, security and continuity behavior

| Condition | Required behavior |
|---|---|
| Goal/Task/criteria source unavailable, authorization incomplete, truncated query or stale source pin | Return `UNKNOWN`, exact source/error/time and next read/probe; no empty-success or “zero gaps” claim |
| Native Launcher receipts unavailable for periodic calculation | Periodic due is `UNKNOWN`; reconcile the exact lane/job receipts, not an invented count |
| Duplicate overlapping wake-up with same trigger/snapshot | Existing idempotency receipt returns the same review Task; no second attempt/write target |
| Same idempotency key but changed source snapshot or payload | Conflict; read the authoritative Task/domain-event record and use a genuinely new trigger identity only when the intent is actually different |
| Window ends during analysis | Resume the same Task/attempt/checkpoint after reconciling active/ambiguous native operations |
| A source changes during review | A pinned coherent snapshot remains a valid historical observation, but cannot prove current coverage if a relevant source changes before closeout. Mark affected conclusions stale/UNKNOWN, keep the Task CHECKPOINTED, acquire a new coherent snapshot and rerun/extend the affected paths. Accept only when every mandatory section/path is current against its pinned source revisions; keep unaffected path evidence only where its source pins remain valid. External receipts remain separately pinned by source, native ID, terminal state, output reference and observation time. |
| A prerequisite is blocked | Report exact path and reason; keep unrelated READY paths visible and executable |
| Static graph is acyclic but criterion alignment/evidence is absent | Report uncovered outcome evidence; graph connectivity alone is not acceptance |
| Repeated unchanged analysis makes no new observation | Do not spawn duplicate Tasks or repeat the failed experiment; choose a different distinguishing probe or continue independent work |
| A real owner-only decision is necessary | Use existing proposal/decision authority and `BLOCKED_OWNER` only for that precise action; analysis itself cannot make the decision |

The full review uses current project/tenant authorization and the same bounded incident context semantics as GM-0551. It must not leak inaccessible project IDs, names, node counts, edge counts or source contents through summaries, errors or orphan diagnostics. `role_keys`, supporting-Goal refs and model-proposed ownership do not grant access. Recheck membership on every new request under the accepted access-control contract.

No mutation is performed by `goal.review`. Goal/decomposition changes, Task creation/revision, claim/start, checkpoint and closeout remain separate authorized mutations with expected-revision and idempotency checks. Opposite dependency-edge writes and cycle prevention remain the responsibility of the existing project-wide SERIALIZABLE Task mutation boundary (GM-0402); review is not a substitute for that guard.

## 7. Worked lineage examples

### 7.1 A small Goal correctly skips milestones

A single consumer needs one bounded export with an obvious CLI invocation as its verification. The Goal revision states one result and its acceptance criterion. `goal.review` records why formal milestones add no value; it maps the criterion directly to the export Task, its prerequisites (if any), and the exact output/test evidence. A task directly satisfying the criterion may be a root and a terminal node. The report does not invent a “build”, “test” or “release” milestone merely to group activities.

### 7.2 A multi-capability Goal with shared and parallel prerequisites

A substantial Goal has mandatory capabilities A and B. A single prerequisite Task R is needed by both; A also needs Task A1, and B has independent Task B1 and B2 alternatives recorded in the Goal decomposition. The Task DAG edges are R→A1 and R→B1 (or the selected B2 route), and each criterion has its own terminal evidence requirement.

The report shows R once as a shared root with two forward consumers. It shows the backward path for each criterion/milestone separately. It does not force A1 and B1 into a serial chain. If B1 becomes blocked, A's READY path remains visible. The unselected B2 option is not a second required dependency; if the selected B1 fails and evidence justifies switching, the Goal decomposition and affected Tasks are revised with immutable history before tracing the new route. A, B and R retain their canonical Task identities and owning/supporting Goal links.

## 8. Compatibility and implementation crosswalk

| Existing owner | Contract responsibility |
|---|---|
| GM-0207 / GM-0208 | Persist/read the authoritative Goal and Task revisions/links used by the projection; no memory table as a Task database |
| GM-0401 | Implement `goal.review` read projection, including applicability, domain-source freshness/material triggers, criterion coverage, affected paths, same-snapshot incident context and bounded gap/lineage response; no Launcher client |
| GM-0402 | Existing Task create/revise/closeout boundary, project-wide DAG validation and explicit child-task disposition; no closeout shortcut |
| GM-0413 | Read-only `task.next` selection against current Goal/decomposition/Task revisions and the existing DAG; preserve independent branches |
| GM-0408 | Existing recurring Goal prompt/setup and serial-progress wake-up; its executor reads native cadence receipts outside the MCP runtime; no Launcher client or second scheduler in Goal Memory |
| GM-0530 | Goal decomposition applicability, milestone sections, backward necessity and forward consistency; no separate milestone record |
| GM-0551 | Existing Task status, nonterminal reason/owner/next action, outcome-review triggers, blocker and failure semantics |
| GM-0501 | Synthetic unit/contract/fault regressions for projection completeness, graph semantics, authorization, idempotency and stale revisions |
| GM-0505 | Real recurring-window due/catch-up, overlap/interruption and multi-window continuity receipts |
| GM-0518 | End-to-end trace from Goal outcome/criterion through Task/attempt/run to terminal same-run output/domain readback |
| GM-0560 / GM-0561 | Supply the approved effective standard/Project/Goal instruction context for recurring analysis execution once accepted/implemented. Record exact instruction provenance; do not duplicate the store or promote instructions into owner requirements/permissions. GM-0557 is gated on GM-0560 acceptance because current master §10.7 requires this model to be accounted for before architecture acceptance. |

GM-0558 is the implementation task for the first executable vertical slice. It must use the existing Goal Memory runtime and fake PG/operation adapters only at test boundaries. The fake-backed tests must be labelled synthetic and do not prove live PG, provider/Kaggle, database ownership, permission, durability, restore, performance or deployment. The runtime registry and production target acceptance are currently incomplete; exact live properties remain UNKNOWN until their own native receipts/readbacks exist.

## 9. Simplicity audit and rejected alternatives

| Candidate | Concrete need / existing gap | Decision |
|---|---|---|
| One recurring composite analysis Task | GM-0556 established two required analyses over the same snapshot; one coherent artifact has one consumer and one closeout | Keep one Task with two mandatory sections |
| Two independent analysis Tasks | No separate consumer, input boundary or proof boundary; risks contradictory snapshots and duplicate work | Reject by default |
| Due check on each recurring wake-up | Existing Goal lane already wakes the serial executor; domain freshness must be reconciled without status-only windows | Use a cheap read-only comparison inside existing `goal.review`; periodic cadence remains host-side |
| Periodic full review | Owner's current prompt requires outcome/backlog review at least every three completed windows; static revision changes alone cannot reveal every stale assumption | Reuse external Goal-lane receipts in the recurring executor; no Launcher client, clock or counter in Goal Memory |
| New review scheduler, timer, queue, worker, lease or registry | No uncovered failure requires another runtime component; existing recurring Goal lane, Task DAG, Task lifecycle and idempotency envelope cover execution | Reject |
| New milestone table or dependency graph | GM-0530 and GM-0413 already own versioned Goal decomposition and one project-wide all-of DAG | Reject |
| Persist a second gap/lineage store | The canonical Task artifact/checkpoint and source refs preserve the result and revision | Reject |
| Full Task-packet/provider-log scan on every window | High read cost without new evidence; current source/receipt watermarks are enough to detect due paths | Reject; read only affected packets/receipts after the due comparison |

The only extra work product is the ordinary accepted analysis Task artifact and its existing checkpoint/closeout evidence. The report is derived from canonical records; it does not become a new authority.

## 10. Verification and open boundaries

This is a documentation/architecture deliverable. The acceptance checks are: exact source-pinned decision and sequence; one composite Task; no new execution infrastructure or data store; the owner-configured three-completed-window cadence grounded in the live Goal prompt and GM-0551; a stable unresolved-cadence episode anchor; typed two-section output; correct forward/backward edge direction and root handling; all-of versus optional/alternative semantics; cross-Goal visibility; direct Goal→Task case; target evidence ladder; exact coherent-snapshot closeout behavior; effective-instruction integration boundary from §10.7/GM-0560; failure/UNKNOWN/overlap/interruption behavior; implementation and verifier crosswalk.

No code test, Goal Memory PostgreSQL transaction, Kaggle operation, deployment, restore, live MCP client discovery or ChatGPT connection was performed for this document. It does not claim `goal.review`, Task tools, automatic analysis, dependency lineage or periodic execution is implemented. The final ChatGPT MCP connection remains a manual owner action and does not block engineering.

**Remaining implementation:** GM-0558 plus its existing Goal/Task persistence/tool prerequisites. Current main §10.7 also makes accepted GM-0560 the prerequisite for accepting this architecture; GM-0560 remains CHECKPOINTED, so GM-0557 cannot yet be marked ACCEPTED even after this revision is independently reviewed. Local contract tests are synthetic; target PG/runtime/restore/deployment and same-run product evidence remain separate acceptance gates. No additional task is created by this architecture: the discovered implementation work is already registered as GM-0558, and regression/continuity/evidence verification belongs to GM-0501/0505/0518.

# Closed-loop Goal execution contract: Task liveness, outcome review and blocker unblocking

| Field | Value |
|---|---|
| Task | GM-0551 / r1 / P0 / [ARCHITECTURE] |
| Status | Architecture contract; implementation, target acceptance and Goal achievement are not implied |
| Date | 2026-12-30 |
| Canonical repository | onedayonemasterpiece/goal-memory-mcp |
| Source checkpoint | main at 2f3fa22b43119835846e8120d9e524bef7be8c49 |
| Parent analysis | GM-0550, docs/research/closed-loop-goal-execution-gap-analysis.md, blob 4fc00ba8ba1390f240b561955d517d71c2e3ea4b |
| Primary consumers | recurring Goal executor, Goal Integrator/Prioritizer, Task executor and verifier |
| Scope | Integrate already accepted Goal, Task, Problem/Hypothesis, Incident, Memory, Component and Launcher contracts into one evidence-backed operating sequence |

## 1. Decision

Adopt one closed-loop operating procedure over the existing Goal Memory domain records and the existing recurring Goal lane. The procedure has three connected responsibilities:

1. **Task liveness:** every current nonterminal Task state has an evidence-backed reason, a responsible boundary and one deterministic next safe action. The logical Task lifecycle remains separate from execution-attempt and native provider/Launcher lifecycles.
2. **Outcome review:** the recurring Goal executor periodically checks whether the current outcome-first plan still covers the active Goal revision, mandatory criteria and guardrails. It revises only affected paths when material evidence requires it; ordinary windows do not trigger wholesale re-planning.
3. **Blocker unblocking:** a reported obstacle is validated against an exact source and current revision, existing Memory/components/tools and authorized alternatives are searched, competing explanations are tested with the cheapest distinguishing experiment, and the same Problem/Hypothesis records are updated. One bounded unblock Task is created only when a distinct deliverable is necessary.

The recurring Goal lane is the wake-up and serial-progress path. Existing read tools, domain mutation tools, current Task DAG, role claims, Goal revision/evidence links, native Launcher/provider receipts and canonical records remain the only authorities. This contract does not add a service, tool family, scheduler, timer, queue, role, lease, status registry, blocker table, experiment registry, milestone store or second Task Register.

**Implementation boundary:** this is a cross-contract architecture decision. It does not claim that goal.review, task.next, Task lifecycle tools, Problem/Hypothesis tools or the recurring review behavior are implemented. The current executable tool surface identified by GM-0550 remains goal.bootstrap only.

## 2. Authority and lifecycle invariants

### 2.1 Preserve the existing authority boundaries

- Goal Memory's independently owned PostgreSQL database and canonical records are authoritative for Goals, Task Register records, immutable revisions, owner requirements/decisions, Problems, Hypotheses, Incidents, claims, attempts, checkpoints and domain mutation receipts.
- The Markdown implementation register is the sole bootstrap backlog until the runtime Task Register has been implemented, migrated with stable IDs/provenance and accepted. After that migration, the runtime register alone is active.
- A Goal is the owner-scoped observable outcome, mandatory criteria, guardrails and outcome evidence. A milestone is a useful, independently verifiable capability slice only when the Goal warrants one. A Task is one bounded artifact/change/experiment/review. An attempt or window is disposable execution. An engineering iteration is the evidence loop from observation through a differentiating experiment/change to terminal evidence and same-run readback.
- An accepted owner decision is not a proposal. A verified fact is not a model hypothesis. A role recommendation is not a claim. A Launcher delivery or provider response is not a Task checkpoint.
- Native Launcher/provider ledgers remain authoritative for their own job/operation state. Goal Memory stores exact references and evidence, not a second copy of their state machine.
- The only task dependency graph is the existing project-wide, acyclic, all-of Task DAG. Goal membership, milestone grouping and supporting-Goal links are not additional dependency stores.

### 2.2 Keep Task, attempt, checkpoint and provider operation separate

| Object | What it describes | Authoritative evidence |
|---|---|---|
| Task / WorkItem | Long-lived bounded deliverable, current revision, persisted lifecycle status and acceptance | Canonical Task and immutable Task revision |
| Attempt | One bounded execution window/run against one exact Task revision | Append-only attempt and exact native execution reference |
| Checkpoint | A durable completed work unit within an attempt | Checkpoint plus canonical artifact/source readback and domain event receipt |
| Provider/Launcher operation | An external action that may continue after the executor window ends | Original native request/job/operation ID and its provider-owned receipt |

Do not use a Task status to describe an attempt or provider operation. Do not infer completion from an agent message, elapsed time, missed heartbeat, job creation, Launcher delivery, source commit, local test count or memory note. A lost response is reconciled by the original request/idempotency/operation identity, not by issuing a replacement side effect.

### 2.3 Authority, proposals and UNKNOWN

Authentication, project scope and owner authority are derived from the accepted transport/security and owner-control contracts. Caller-supplied role names, owner flags, principal IDs, permissions, claims or availability do not establish authority.

Use the existing evidence classes and semantics:

- **VERIFIED:** observed from the current authoritative source at the stated revision/generation.
- **ACCEPTED_DECISION:** owner-authenticated decision for the exact proposal/requirement revision.
- **PROPOSED:** pending proposal; it does not change active requirements.
- **CLAIMED:** canonical claim exists; it does not prove productive work.
- **OBSERVED:** time-stamped external observation/receipt from its exact source.
- **UNKNOWN:** the authoritative source did not establish the fact.

UNKNOWN is epistemic data, never a Task status, Problem verdict, Incident status, owner decision, empty-success result or generic manual-wait state. Keep the source, last observation, reason for uncertainty and next safe read/probe. UNKNOWN blocks only the consequential action whose safety or acceptance depends on that fact; unrelated authorized work remains runnable.

## 3. Task-state liveness contract

### 3.1 Normative status vocabulary

Use the eight existing Task lifecycle values from GM-0105. No additional Task status is introduced.

| Persisted Task status | Entry condition and meaning | Minimum evidence/reason to expose | Responsible boundary | Deterministic next safe action |
|---|---|---|---|---|
| **OPEN** | Defined, but not currently eligible. A dependency, required input or other explicit Task precondition is unsatisfied or invalid. A role/capability requirement recorded on the Task may be an explicit prerequisite; lack of a recommended role or available holder alone is computed selection evidence, not an automatic status transition. | Exact Task revision; unsatisfied dependency/input/precondition; authoritative source revision and observation; distinguish verified failure from UNKNOWN. | The actual dependency Task, input/source owner, capability boundary or owner requirement that is unsatisfied. | Resolve/verify that exact prerequisite, or perform the single named investigation Task that makes it satisfiable; keep independent READY work available. |
| **READY** | Persisted Task status means all required dependencies are ACCEPTED and current revision, inputs and explicit execution prerequisites satisfy GM-0105. It does not by itself prove a suitable executor, available holder, claim, target permit or resource slot. | Exact Task revision; current project-wide dependency snapshot; applicable owner requirements; current input/precondition evidence. Computed suitability, holder availability, claim and resource results are reported separately. | The current Task revision and the authorized executor/claim boundary. | Ask task.next for the highest-priority eligible candidate. Only after current suitability/authority/claim/worktree/resource gates pass may task.start create an attempt; no candidate is not a Task status rewrite. |
| **IN_PROGRESS** | A current attempt owns the relevant write target under the existing Task/claim/worktree revision guards. | Task revision; attempt ID; current claim/claim revision; exact responsible role; write-target/worktree identity; original native operation IDs where applicable; latest durable checkpoint. | That exact attempt/claim plus its native Launcher/provider operation where applicable. | Continue the same safe attempt; after interruption, reconcile original attempt/operation/checkpoint receipts before starting another writer. |
| **CHECKPOINTED** | At least one useful work unit is durable and read back, but Task acceptance is incomplete. | Exact Task revision, attempt and checkpoint IDs; stable unit identity; artifact/source refs and readback; remaining acceptance criteria. | The current Task revision, latest verified checkpoint and attempt. | Resume at the first unverified unit after the last accepted checkpoint. Do not repeat already verified units. |
| **WAITING_EVIDENCE** | A named external/provider/Launcher receipt or same-run readback is outstanding for an already identified operation. This is not a generic wait or manual-review state. | Exact original request/job/operation ID, provider, target and source pin; last authoritative receipt and time; requested terminal/readback evidence still missing. | The authoritative provider/Launcher/source receipt boundary, not a generic “waiting” state. | Read/reconcile that exact operation and source; retry only when the original native evidence establishes a safe retry under the same idempotency identity. |
| **BLOCKED_OWNER** | A specific owner-only decision, authority, permission or manual action is the sole remaining prerequisite for this Task's next consequential step. | Exact decision/action, affected scope and source; why no already-authorized alternative route can satisfy it; safe independent work that remains. | The authenticated owner/authority boundary. | Present the exact decision/action to the owner; continue independent Tasks and safe preparation. Do not use for ordinary missing evidence or unverified capability claims. |
| **ACCEPTED** | Every required Task criterion has addressable proof, artifacts have been read back, the current revision is the one being closed and no conflicting operation remains unresolved. | Exact accepted revision; criterion-to-evidence links; artifact readback; terminal closeout event and one valid follow-up disposition. | Canonical Task closeout transaction and domain_events receipt. | Terminal historical state. Do not reopen or repeat accepted work. A proven regression is represented by a corrective revision/Task with linked history. |
| **SUPERSEDED** | An authorized revisioned decision has replaced or withdrawn this Task. | Exact superseding Task/decision and reason; preserved old Task/revision/evidence. | The superseding Task/decision and immutable history. | Terminal historical state. Continue through the linked replacement, if any; never silently revive the superseded Task. |

For every **nonterminal** Task projection, provide a concrete status reason, responsible boundary and one next safe action, linked to the exact authoritative source/revision/receipt that supports it. Where an applicable source cannot be read, mark that fact UNKNOWN and identify the bounded next probe; do not make up a reason or report an empty successful result. Map these semantics onto the accepted GM-0103 response shapes rather than inventing a parallel task-status API.

Persisted status and computed readiness remain distinct. A Task satisfying GM-0105's persisted READY entry condition remains READY even when a current selection gate finds no suitable/available executor or cannot establish a claim/resource permit. Report selection outcomes separately using existing GM-0532/GM-0413 values such as `NO_SUITABLE_EXECUTOR`, `OWNER_DECISION_REQUIRED`, `TASK_NOT_READY` or `UNKNOWN`; do not demote READY merely because a suitable role is busy or unavailable. A role recommendation is advisory and does not assign or claim the Task.

### 3.2 Legal transition rules

| From | To | Required condition |
|---|---|---|
| OPEN | READY | Every required all-of dependency is ACCEPTED; required inputs and applicable permissions/resources are current; project-wide DAG and Task revision validate. |
| READY | IN_PROGRESS | Existing task.start commits the attempt and conditional Task/write-target claim under current revision guards and a stable idempotency identity. |
| IN_PROGRESS | CHECKPOINTED | One meaningful work unit is durable, its canonical artifact/source has been read back, and the checkpoint plus domain event is committed. A heartbeat or progress message is insufficient. |
| CHECKPOINTED | IN_PROGRESS | The successor re-reads current Task/Goal/requirements, claim, attempt, checkpoint and native receipts, then safely resumes the first unverified unit. |
| IN_PROGRESS | READY or CHECKPOINTED | The attempt is authoritatively terminal/interrupted and no native operation remains active or ambiguous. Preserve any durable checkpoints: use CHECKPOINTED when one exists; otherwise return to READY only after current readiness is re-evaluated. |
| IN_PROGRESS or CHECKPOINTED | WAITING_EVIDENCE | A named external effect has already been submitted and its terminal receipt/output is not yet established. The exact original native operation identity is recorded. |
| WAITING_EVIDENCE | CHECKPOINTED | The original operation is terminal-successful; the same-run output/domain result is read back and recorded as a durable checkpoint, while further Task acceptance work remains. |
| WAITING_EVIDENCE | READY or CHECKPOINTED | The original operation is authoritatively terminal and unsuccessful/expired/cancelled; its outcome is reconciled, existing checkpoints are preserved, and a new attempt is safe under current guards. READY is appropriate only when no resumable checkpoint remains. |
| IN_PROGRESS or CHECKPOINTED | OPEN | A required dependency/input/authorization prerequisite became invalid; the exact cause is recorded and the Task cannot safely continue. |
| IN_PROGRESS, CHECKPOINTED or WAITING_EVIDENCE | BLOCKED_OWNER | Evidence proves one exact owner-only action is the sole remaining prerequisite and no authorized alternative is available. |
| BLOCKED_OWNER | OPEN or READY | The owner decision/action is recorded in its authoritative source; requirements and affected dependencies are re-read; eligibility is recomputed. |
| Any eligible nonterminal state | ACCEPTED | Only the existing task.closeout gate after complete criterion proof, artifact readback, current-revision check, no unresolved conflicting operation and exactly one valid follow-up disposition. |
| Any nonterminal state | SUPERSEDED | Only an authorized revisioned supersession/withdrawal with a linked reason and replacement/decision reference. |

An interrupted attempt is not a failed Task. When the exact native operation is still active or ambiguous, retain WAITING_EVIDENCE and reconcile it. When the prior attempt is authoritatively terminal, retain CHECKPOINTED if durable progress exists or return to READY after readiness is recomputed. Never infer that a claim is free from a missing heartbeat, elapsed time, closed chat or absent final message.

ACCEPTED and SUPERSEDED are terminal historical outcomes. Do not mutate them back into active work. A later correction uses the existing revision/task model and preserves the earlier accepted record and evidence.

### 3.3 Required read and write behavior

- `goal.bootstrap` retains its existing GM-0534 Incident projection.
- `goal.review` includes the same bounded `incident_context` in its read-only risk/blocker basis, from the same authorized observation snapshot as Goal, requirement, criterion, Task and Problem/Hypothesis data.
- `task.next` is strictly read-only and returns at most one highest-priority eligible READY candidate with task revision, satisfied/unsatisfied dependencies and selection basis. With no candidate it returns bounded blocked candidates and their reasons. It includes relevant bounded `incident_context` for the selected candidate, or the bounded blocked-candidate context when none is READY. It does not claim, reserve, create an attempt, open a worktree or dispatch Launcher.
- `task.continuation_context` is a separate read-only call for an exact `task_id` and optional exact `attempt_id`; it returns the selected attempt/checkpoint/claim/worktree/native-operation continuation and relevant bounded `incident_context`. If multiple attempts could be current, report the candidates and ambiguity/UNKNOWN rather than selecting one.
- `task.start` is the only start/claim boundary described here. It re-reads the current Task revision, dependencies, owner requirements, role claim and worktree guards, conditionally wins the write-target claim and appends the attempt plus its domain event in one Goal Memory PG transaction. It also resolves and returns relevant `incident_context` with exact snapshot/evidence references under the same authorization and current Task/claim/attempt preconditions; do not make a separate post-commit read look as though it shared the transaction snapshot.
- `task.checkpoint` requires the exact Task revision, attempt and claim revision, stable work-unit identity, durable artifact/source reference, readback and proof items. Same identity and digest replays the prior result; a changed payload conflicts.
- `task.closeout` requires complete evidence and exactly one of: `resolved_in_scope`; `existing_task_ids`; `new_child_task_ids` already committed to the one canonical Task Register; or `no_follow_up` with an evidence-backed reason. Closeout does not create child tasks.
- All mutations use the existing expected-revision and project-scoped idempotency envelope. Same key and same digest returns the original committed result; same key with changed intent/payload is an idempotency conflict. On lost commit response, resolve by the original key/domain_events record; do not issue a new key.
- Task dependency edge changes validate the complete project-wide acyclic all-of graph at SERIALIZABLE isolation; conflicts roll back and are surfaced, not hidden by automatic retries.
- If claim/start/worktree exclusivity is not proven for a target, keep that target read-only and continue independent work. Do not compensate with a new lease, watchdog, lock, role registry or scheduler.

## 4. Outcome-first review and affected-path re-planning

### 4.1 When a review is due

The recurring Goal executor reviews current Goal/plan evidence on these triggers:

1. Goal activation and first review.
2. A material change to the Goal outcome, consumer, owning scope, owner MUST, mandatory criterion, guardrail or constraint.
3. A runtime, security, capacity, provider or integration failure that changes a component boundary or dependency.
4. A falsified hypothesis or target run that invalidates a prerequisite, component/interface assumption or execution sequence.
5. A component/API/source-version/ownership change incompatible with the current plan.
6. Acceptance of a milestone/capability when it changes the remaining critical path.
7. The existing recurring Goal review cadence when source evidence indicates that the plan may have become materially stale.

The active persistent Goal prompt reviewed during GM-0550 specifies periodic review/reprioritization at least every three completed windows, alongside material-event triggers. Reuse that owner-configured prompt cadence; do not infer a guarantee from the generic repository template alone. The goal-run template and setup document the recurring lane/configuration/report boundary, but neither proves that each scheduled window actually starts or invokes an implemented goal.review. A normal window with unchanged inputs, an ordinary heartbeat, wording edit or small fix that leaves the path unchanged does not by itself trigger wholesale re-planning.

### 4.2 Applicability: direct Goal-to-Task or milestones

Use direct Goal → Task tracking when there is one clear externally observable result (or a small tightly coupled result set), one obvious consumer, few dependencies, low material uncertainty/risk and a direct verification path. Record why formal milestones would add no sequencing, ownership, risk or proof value.

Use outcome-first milestones only when they expose real independently useful capability boundaries or materially reduce risk: multiple consumers/capabilities, shared or parallel prerequisite branches, cross-component contracts, unverified assumptions that can change architecture/order, or runtime/security/persistence/restore/resource constraints that require proof at a named boundary.

For a complex Goal, work backward from the final outcome and every mandatory criterion/guardrail, retain only necessary or materially risk-reducing prerequisites, merge shared prerequisites, preserve genuine AND/OR and parallel branches, then make a forward consistency pass from verified current state. Refine the nearest actionable horizon, not every distant branch. A milestone is a criterion-linked section in the versioned Goal decomposition artifact; it has a consumer/value, exact deliverable, criteria/guardrails, component/interface pins, dependencies, accountability, verification ladder and run recipe where applicable. It has no separate mutable status row.

### 4.3 goal.review read projection

goal.review is read-only and uses one authorized, coherent snapshot for Goal, requirements, criterion/guardrail links, the current decomposition artifact, relevant Tasks and linked evidence. It reports:

- exact Goal ID/revision, owner, outcome and current primary metric/observation with freshness;
- the GM-0534 `incident_context` projection from this same authorized observation snapshot: `projection_status` (`CURRENT` or `UNKNOWN`), bounded `items`, exact stored Incident `status` and revision, `matched_by`, `truncated`, `omitted_count` and `unknowns`. `CURRENT` with `items=[]` is verified-empty only after a successful authorized query; unavailable/stale/inaccessible sources remain `UNKNOWN`, never a fabricated empty result.
- mandatory criterion and guardrail coverage, including orphan or unverifiable criteria;
- whether milestones apply, or the concise reason the Goal uses direct Goal → Task tracking;
- the decomposition artifact revision/digest and whether it is current for the active Goal, requirement, criterion, guardrail and constraint revisions;
- the review trigger and why review is or is not due;
- affected criteria, components, capability sections and dependent Task paths;
- accepted evidence that remains valid, evidence invalidated by the material change and explicit UNKNOWNs with source refs;
- the nearest incomplete capability and next safe proof boundary, including the closest necessary Task prerequisite;
- independent READY branches that can continue without waiting for a blocked target.

A plan is stale only when compared with authoritative changed revisions, incompatible component/source pins, stale material observations or run evidence that changes its premises. A new execution window or Task completion is not sufficient by itself. goal.review describes whether targeted re-planning is required; it does not rewrite the Goal/decomposition, create/revise Tasks, change statuses, claim work or acknowledge an owner decision.

### 4.4 Targeted re-plan procedure

When review establishes a material change:

1. Capture the old and current Goal/requirement/criterion/guardrail/constraint revisions and the exact source evidence that caused the change.
2. Identify the mandatory criterion/outcome and the smallest prerequisite branch whose validity changed.
3. Walk backward only through the necessary affected prerequisites, shared dependencies and genuine alternatives; then walk forward through affected dependent capability/Task paths.
4. Preserve every unaffected accepted Task, milestone section, artifact, run and criterion proof whose source/revision remains valid. Do not invalidate evidence merely because the plan version changes.
5. Revise, split, merge or supersede only affected open work through existing Goal/Task revision tools; preserve old revisions and the reason for change. Validate the complete project DAG.
6. Re-run the coverage/orphan check against every mandatory criterion and guardrail and verify that an end-to-end causal path to the Goal outcome still exists.
7. Leave independent READY branches available. Do not make a blocked prerequisite a global Goal barrier.
8. Return to task.next using only current Goal, plan and Task revisions.

No plan write occurs as a side effect of goal.review. No wholesale rebuild occurs for a non-material event. No new milestone table, milestone ID field, phase machine, iteration counter, progress percentage or queue is introduced.

### 4.5 When a bounded analysis Task is warranted

A normal analysis Task is appropriate when a material fact is unknown or contradicted and the answer can change the required architecture, dependency, target proof boundary or acceptance path. It must state one falsifiable question, current source/revisions, competing hypotheses where they genuinely exist, predicted supporting/rejecting observations, the cheapest safe distinguishing probe, a concrete artifact/result and the Goal criterion/path it unblocks.

Do not create a broad “investigate more” task for routine uncertainty. First inspect current source, exact provider receipts, approved Memory/components/tools and authorized routes. Reuse an existing Task or Problem/Hypothesis where the intent matches. Create one new bounded Task only after checking the canonical register and proving no existing task covers the deliverable. Analysis does not itself mutate Goal requirements or mark an owner decision accepted.

## 5. Proactive blocker review and unblocking

### 5.1 A blocker is a sourced claim about one step

A blocker report must identify:

- the exact Task/attempt/operation and current Goal/Task revision affected;
- the concrete step or expected observable that cannot proceed;
- the authoritative source, exact tool/account/resource/path/version/operation and observation time;
- the verified precondition or failure signal, including whether the fact is VERIFIED, OBSERVED, PROPOSED or UNKNOWN;
- the scope of impact and why the condition prevents this specific next action;
- the cheapest next safe read/probe or distinguishing experiment;
- the responsible boundary and any independent work that remains runnable.

An executor's statement that there is “no access”, “no tool”, “no data”, “no permission” or “the provider is down” is a hypothesis, not a verified blocker, until the exact current identity, scope, permission, tool schema, target, manifest/version/path and provider evidence have been checked. A missing file claim requires checking the exact target/run/version/manifest/path. A 403 is meaningful only with its exact account/principal, resource, action, time and response evidence.

### 5.2 Search existing capability before creating a blocker or new component

Use the existing authorized sources in this order as relevant to the claim:

1. **Memory-first on friction:** capture the exact expected-versus-observed symptom, then query existing `memory.search` before declaring a blocker, asking the owner or creating duplicate diagnostic work. The currently accepted GM-0111 request contract supports only (a) an exact `project_id`, whose default set is the caller's authorized global + that project's project + role Memory, or (b) no `project_id`, which searches only authorized global Memory; `role_keys` further narrows role hits and never grants access. A successful empty result means only that no hit matched that exact authorized query/scope, not that no applicable knowledge exists elsewhere. Preserve exact memory IDs, source refs, scope and freshness. A Memory hit is experience/evidence, not a Task, owner decision or current provider fact.

   **Material contract mismatch — keep it explicit:** the normative master architecture §56 C208–C211 requires diagnostic retrieval across global + project + role Memory in *all* projects accessible to the authenticated principal/tenant, without an implicit current-`project_id`, role-key, Goal or time restriction; GM-0111's accepted schema cannot express that behavior. Until follow-up **GM-0552** revises the one canonical Memory search contract and GM-0305/0306 implement it, a current-project/global search is only a partial probe. Mark cross-project diagnostic retrieval `UNKNOWN`; do not claim that all available Memory was searched, and do not infer that no reusable solution exists from a scoped no-hit. Do not bypass project membership or tenant authorization. This is a contract gap, not permission to add a second search service or store.
2. Current repository source, instructions, package/runtime configuration and registered tool schemas.
3. Existing Component Catalog cards via the existing component.search/component.get surfaces, with exact compatible source/interface/version pins where available. These are typed capability records, not narrative Memory entries; they do not grant permission or prove semantic fit.
4. Existing role/accountability/capability and role.recommend evidence. Recommendations are read-only and advisory; they do not assign, claim or grant.
5. Exact current provider/Launcher operation receipts and permitted read-only target/runtime probes.
6. Already authorized alternative execution routes, with explicit scope/permission and the expected evidence boundary.

If a source or capability is unavailable, state that exact UNKNOWN. Do not infer that the system lacks a capability from a search that was not run or a partial/truncated listing. Do not add a new registry or service to make discovery appear complete.

### 5.3 Reuse Problem, Hypothesis and Incident records

- A **Problem** is the durable identity of a causal defect or unresolved condition. Revisions preserve symptoms, impact, current root-cause confidence, affected Goal/Task/component/provider links and evidence history.
- A **Hypothesis** is one falsifiable explanation linked to the relevant Problem/Incident/Goal. It records rationale, assumptions, predicted observations and the experiment/evidence that distinguishes it from alternatives. Multiple competing hypotheses may coexist.
- An **Incident** is a separately evidenced live product/data failure timeline. A local development defect without product/data impact is a Problem/Task, not automatically an Incident. An Incident does not automatically close or resolve its linked Problem or Goal.
- A proposal or model hypothesis never becomes an accepted owner decision or verified fact merely by appearing in review, Memory or an execution report.

Reuse the same Problem identity when later evidence concerns the same unresolved intent. Revise it with exact new observations; do not create a new Problem for every window or failed attempt. Use Incident update for relevant new timeline/impact/mitigation/provider evidence. Preserve immutable revisions and exact links.

A Problem is resolved only when its current revision identifies the root cause and corrective artifact and authoritative domain/production evidence shows non-reproduction under the relevant conditions. A commit, local test PASS, closed Incident or model confidence alone is insufficient. A Hypothesis verdict is one of supported, rejected or inconclusive against its exact revision, with the executed experiment identity and supporting/contradicting evidence refs. A verdict alone does not close a Problem or Incident.

### 5.4 Select the cheapest distinguishing experiment

For each material unresolved Problem:

1. Read the current Problem/Hypothesis revisions, exact Task/attempt/checkpoint, relevant Incident timeline and original native operation receipts.
2. State the competing explanations only where they are genuinely distinguishable.
3. Predict the observation that would support and the observation that would reject each explanation.
4. Select the least costly safe probe that distinguishes the alternatives and is authorized in the current scope.
5. Record tested source/artifact revision, exact target/account/resource, input/payload and environment/version as applicable.
6. Execute through the already authorized route. Use deterministic local tests for local logic; use real target operations only where the property depends on that target.
7. Capture the exact test/tool/provider invocation, request/operation/run ID, terminal result, relevant logs and same-run output/domain readback.
8. Evaluate the exact Hypothesis revision as supported, rejected or inconclusive; update the same Problem and only the affected Goal/dependency path.

Do not rerun an experiment that produced the same failure when its relevant source, input, identity, target, permission and environment are unchanged. Change the premise or choose a different experiment. If an external operation is active, lost-response or ambiguous, reconcile its original native ID before any new effect. An inconclusive observation is useful evidence: choose the next differentiating probe; do not invent a Task status or block the whole Goal.

### 5.5 Create one unblock Task only when necessary

After source/capability search and experiment planning:

- If an existing Task already owns the required deliverable, update/link that Task; do not duplicate it.
- If the issue is resolved within the current Task scope, close it with the resolved_in_scope disposition and proof.
- If no further work is required, use no_follow_up with a concrete evidence-backed reason.
- If one distinct deliverable is necessary, create or revise exactly one bounded unblock Task in the canonical Task Register. It links the Problem/Hypothesis/Incident and parent Goal/criterion, has one artifact or experiment outcome, exact dependencies, suitable existing accountability, and independently verifiable acceptance. Allocate a new stable ID only after searching the full current register. Keep it OPEN until every required dependency is accepted.
- If the next action is exclusively owner-authorized, preserve the exact owner decision/action and use BLOCKED_OWNER only for that Task. Do not make unrelated Tasks wait.

The Task Register remains the sole backlog. task.next remains read-only. task.closeout verifies the follow-up disposition; it never creates children or treats an unmerged branch/PR as a registered Task.

## 6. Recurring execution sequence

The following sequence runs inside the existing recurring Goal lane. It adds no scheduler, callback, timer, review service or separate permanent review role.

### 6.1 On each Goal window

1. Report the exact Launcher window as STARTED. Resolve the project and preserve the physical workspace. Fetch/reconcile current main, task register, selected Task/packet, Worklog/Handoff/checkpoint and exact relevant Launcher/provider receipts.
2. Read current Goal, owner requirements/decisions, Goal/Task/decomposition revisions and relevant evidence. Reconcile ambiguous provider operations by their original IDs. Do not create a duplicate writer for a live or uncertain target.
3. Determine whether a material review trigger exists. Use goal.review when implemented; until then the review behavior is not product-available and must not be simulated as a successful MCP tool call. Use the existing source/receipt inspection procedure for the current manual execution window.
4. If review is due, perform the coverage/applicability and affected-path decision in §§4.2–4.4. Keep review read-only until an authorized Goal/Task mutation is actually needed.
5. Query read-only `task.next` against current Goal/plan/Task revisions. Use only its highest-priority eligible READY candidate and exact selection basis, or its bounded blocker/`NO_SUITABLE_EXECUTOR`/`UNKNOWN` result. If the current window is resuming known work or `task.next` returns no READY candidate, call `task.continuation_context` for the exact Task/attempt identity and reconcile its claim, checkpoint, worktree and native operation receipts before resuming; do not infer continuation from the task.next response or choose an arbitrary attempt. Only when no safe resumable attempt and no eligible READY Task exist, perform the bounded unblock/analysis procedure in §5.5 and register a new Task only when that procedure proves a distinct causal deliverable is necessary. Independent runnable branches remain eligible.
6. Validate any material blocker against its exact source. Search existing Memory/components/tools/authorized routes before proposing a new component. Reuse or revise the existing Problem/Hypothesis/Incident record and select the cheapest differentiating probe.
7. Execute one bounded work unit in the exact safe workspace/target. Capture its durable artifact and readback; for a native external action, preserve the original operation ID and observe it through terminal status and same-run output/domain readback where applicable.
8. Persist the checkpoint/Task evidence through the existing mutation receipt path when implemented. Record any follow-up Task in the canonical register before closeout; do not leave actionable work only in a report or Memory note.
9. End with the exact Launcher window status and a truthful task outcome, durable artifact/checkpoint, verification, UNKNOWNs and next actionable Task. A window report is not a Task acceptance or Goal achievement.

### 6.2 Periodic cadence and stale-plan rule

The active owner-configured Goal prompt's periodic cadence (recorded in GM-0550 as at least every three completed windows) is the periodic revalidation point; material events may trigger review sooner. Read the actual schedule/prompt receipt rather than assuming this cadence from GOAL_RUN_PROMPT.md alone. At a due review, compare current source revisions and evidence freshness against the Goal plan. If nothing material changed, retain the accepted plan and continue the next work unit. If a material source/criterion/assumption/constraint changed, apply the targeted re-plan in §4.4. The number of windows, Tasks, commits, messages or heartbeats is never a substitute for outcome progress.

The periodic review is not an excuse to pause implementation for a full audit. Read the compact authoritative state and only expand the branch affected by a material trigger. Independent runnable work continues throughout.

## 7. Failure, concurrency and recovery cases

| Case | Required behavior | Evidence / owning contract |
|---|---|---|
| Two windows target the same Task or file | One writer only. Use task/claim/worktree revision guards and exact current attempt. If exclusivity is unproven, make that target read-only and continue disjoint work. | GM-0105/0112; GM-0210; GM-0404–0406; GM-0016; GM-0501/0505/0511 |
| A prior window disappears before/after checkpoint | Read exact Task revision, attempts, checkpoints and native operation receipts; resume same Task from last verified unit; never infer death from missing heartbeat. | GM-0105; GM-0404/0405; GM-0505/0511 |
| Launcher message is sent/claimed but model has not started | Treat delivery and model execution as separate facts. Require matching started receipt and durable work evidence before describing productive execution. | GOAL_RUN_PROMPT; GM-0505 |
| Provider call response is lost or operation is still running | Reconcile original request/job/operation ID and payload digest; no replacement side effect while outcome is unknown. | GM-0105/0112; native provider ledger; GM-0016/0502/0511 |
| Provider operation completed but checkpoint/report was lost | Read exact provider result and same-run domain output; attach existing result to the Task/checkpoint using original operation identity. | GM-0105/0112; GM-0502/0518 |
| Claim/heartbeat/holder is missing or stale | Missing heartbeat/elapsed time does not release a claim. Reconcile current claim revision, exact attempt and provider state; transfer only through existing guarded operation. | GM-0105; GM-0532 |
| No Task is READY | Report exact unmet dependencies/inputs/authority, keep independent branches visible, and create one bounded unblock Task only when a real causal deliverable is missing. | GM-0103/0105/0413; GM-0530 |
| “No access/tool/data” is reported without a precise probe | Keep it as a Hypothesis/UNKNOWN, inspect exact permission, tool schema, identity, resource, manifest/path and authorized alternatives. | GM-0530; lifecycle G277–G280 |
| Same unchanged experiment fails again | Do not blindly retry; change a relevant premise or choose a different distinguishing experiment. | GM-0112; GM-0530; lifecycle G282–G285 |
| Experiment is inconclusive | Record inconclusive against exact Hypothesis revision and choose the next distinguishing probe; unrelated Tasks continue. | GM-0112; GM-0530 |
| One target/prerequisite is externally blocked | Limit the conflict to that Task/operation; preserve other independent READY work. | GM-0527; GM-0530; lifecycle G286 |
| Material Goal or criterion changes | Preserve valid accepted evidence; revise only affected paths; rerun complete criterion/guardrail coverage and forward causal-path check. | GM-0530/0542; lifecycle G269 |
| A commit/local test passes but target-dependent behavior is unverified | Keep only local evidence accepted. A runtime-dependent capability requires exact target/source pins, operation/run ID, terminal status and same-run output/domain readback. | GM-0530; lifecycle G245–G266, G289–G300 |

## 8. Acceptance and verification boundaries

### 8.1 Document-level acceptance for this architecture

This architecture artifact is accepted only when:

- it defines the finite eight-value Task status vocabulary and legal transitions without adding states;
- every nonterminal state has a precise reason/responsible boundary/next safe action and references the proper authoritative receipt;
- UNKNOWN is kept in evidence, not promoted to a Task/Incident/Problem status or false empty result;
- it composes the existing goal.review/task.next read projections with the Goal recurring lane and accepted milestone applicability/partial-replan contract;
- it defines blocker validation, existing Memory/component/tool/route discovery, competing hypotheses, cheapest distinguishing experiments, exact operation reconciliation and follow-up disposition;
- it addresses overlap, interruption, stale holder, no-progress, ambiguous operation and independent branch behavior;
- it maps runtime implementation and verification to existing Task IDs and does not invent a duplicate subsystem;
- the canonical artifact is fully read back from main and receives an independent architecture review.

No Kaggle/PG run is required for this documentation-only architecture decision. No code change is made by this task, so no code unit test is claimed. Independent review checks logical consistency and conformance to the accepted source contracts; it does not promote implementation or target behavior to PASS.

### 8.2 Implementation and proof crosswalk

| Existing task | Contract responsibility | Required next evidence level |
|---|---|---|
| GM-0208 | Task/work_item persistence adapter, stable identity, immutable revision, project-wide dependencies and persisted status | Canonical Goal Memory PG create/readback with revision/provenance; no replacement backlog |
| GM-0401 | goal.get/list/review, current metric/criterion/guardrail coverage, applicability, freshness and affected-path review projection; include GM-0534 incident_context in the coherent read snapshot | Focused schema/contract tests; coherent PG snapshot integration; live authorized readback where target-dependent |
| GM-0402 | Task get/list/create/revise/closeout, revision and canonical follow-up disposition | Typed validation/idempotency/transition tests; real PG mutation/readback |
| GM-0404 | Role claim, Task attempt and checkpoint operations with current Task/claim/worktree revision CAS; no stale holder write | Same-transaction claim/attempt/checkpoint receipts; duplicate start, changed payload, stale holder and target guard tests |
| GM-0524 | Shared authenticated project membership/authorization and project-scoped domain_events/idempotency receipt prerequisite used by Task-bound mutations; does not own Task lifecycle logic | Real PG membership/readback, same-key replay/conflicting-digest and immediate authorization re-check; target proof remains separately required |
| GM-0412 | Problem/Hypothesis create/get/revise/review/evaluate and evidence-backed verdicts | Falsifiable hypothesis and same-experiment evidence tests; real record/readback |
| GM-0209 / GM-0410 | Canonical Incident/Problem/Hypothesis persistence, exact links, Incident timeline/read and evidence-backed lifecycle; preserve GM-0534 stored status, match reasons, freshness and UNKNOWN/verified-empty distinction | Real Goal Memory PG relation/freshness/authorization tests; independent Incident and Problem closure proof |
| GM-0413 | Project DAG readiness and read-only task.next: at most one eligible READY candidate or bounded blocked reasons; relevant incident_context must use exact matching against the same snapshot | Cycle/concurrency/readiness tests; exact current-revision selection/readback; no hidden claim/start/continuation |
| GM-0210 | Accepted architecture mapping for role_claims, work_item_attempts, work_item_checkpoints, role_worktree_bindings and domain_events; design authority, not runtime proof | Artifact review only; implementation remains with the owning implementation tasks below |
| GM-0405 | task.continuation_context resume packet and GM-0534 incident projection: exact Task/attempt/checkpoint/operation/worktree refs, relevant incident_context and explicit UNKNOWNs | Separate successor-window readback with no full-history replay or duplicate attempt; relevant Incident freshness and truncation tests |
| GM-0406 / GM-0511 | Preferred role_worktree_bindings and cross-window physical workspace continuity; interrupted Task resume preserves dirty/untracked state | Exact project/workspace route, branch/HEAD/digest and same attempt/checkpoint readback across a successor window; no auto-clean/reset |
| GM-0407 / GM-0408 / GM-0505 | Optional child dispatch; accepted recurring prompt/setup; actual recurring serial progress/review cadence and continuation | Exact schedule/start/report/job/task/checkpoint receipts and multi-window successor readback; no reliance on a child callback |
| GM-0539 / GM-0540 | Component Catalog discovery and advisory role recommendation | Bounded authorized search and no role invention/assignment/claim tests |
| GM-0303 / GM-0305 / GM-0306 / GM-0504 | Source-grounded Memory append/search, diagnostic scope, provenance and retrieval evidence used during blocker escape; GM-0305 now depends on GM-0552's accepted scope contract | Authorized cross-project scope, provenance/idempotency/lexical retrieval tests; measured retrieval evaluation where required |
| GM-0552 | Reconcile GM-0111's fixed memory.search scope with master architecture §56 C206–C223; define authorized all-project global/project/role diagnostic retrieval without implicit project/role/Goal/time narrowing or ACL bypass | One revised canonical Memory contract, exact authenticated scope semantics, schema examples and security/no-hit/unavailable acceptance; downstream code proof stays with GM-0305/0306/0309/0310 |
| GM-0501 | Unit/contract/security coverage for states/transitions, explicit reason/responsible boundary/next-action, persisted status versus computed suitability, incident_context same-snapshot/empty-versus-UNKNOWN, review triggers/affected-path preservation, blocker/hypothesis/experiment decisions and follow-up disposition | Deterministic synthetic local fixtures explicitly labelled synthetic |
| GM-0507 | Authentication, tenant/project scope, owner-only authority, membership/revocation, least-privilege and prompt/tool-injection security regression boundaries | Synthetic local deny-path tests with exact principal context; separate live authorization receipts where applicable |
| GM-0505 | Recurring/multi-window continuation, review cadence, interruption and durable checkpoint continuity | Actual recurring invocation/receipt and successor readback; no reliance on a window count |
| GM-0518 | Unified source-to-Goal/Task/attempt/checkpoint/provider/run trace including incident evidence refs and revision/snapshot provenance | Exact target/run receipts, terminal status and same-run output/domain readback |
| GM-0016 / GM-0502 | PostgreSQL transaction, idempotency, fault, lost-ACK, replay and reconnect behavior | Contract/fault tests plus real target PostgreSQL/runtime proof where applicable |

A mock/fake proves only the local logic that it exercises. It does not prove real PostgreSQL transactions, serving-role grants, Kaggle availability, provider permissions, persistence, performance, restore, deployment or cross-window live acceptance. Runtime acceptance must be tied to the exact Goal Memory target, source/artifact pin, native request/operation/run ID, terminal state and same-run output/domain readback. A release/deployment gate and the owner's manual ChatGPT MCP connection remain separate; this contract does not perform that owner action.

### 8.3 Explicit UNKNOWNs after this design

This document does not establish that:

- goal.review, task.next, task lifecycle writes or Problem/Hypothesis/Incident tools exist in executable source or are served by a live MCP target;
- any Goal Memory-owned production PostgreSQL instance, serving identity, complete schema, Task records, Problem/Hypothesis records or domain_events receipts are currently available;
- blocker claims have been validated by a real live provider/account/target probe, or any of the proposed experiments has a real terminal receipt;
- overlap, lost-ACK, provider reconciliation, recovery, security, backup/restore, deployment or semantic Memory retrieval has passed against the actual target.

The accepted GM-0550 analysis records the observed implementation gap and these UNKNOWNs. The architecture decision does not upgrade any of those evidence levels.

## 9. Simplicity and task-discovery disposition

| Candidate addition | Existing mechanism checked | Decision |
|---|---|---|
| Task-state/status registry | GM-0105 lifecycle + canonical Task/attempt/checkpoint records + GM-0112 mutation/domain_events envelope | Reject; use the existing eight states and sources. |
| Goal review scheduler/timer | Existing persistent Goal lane and its periodic/material-event cadence | Reject; call the read projection from the existing window. |
| Milestone table/status/queue | Versioned Goal decomposition artifact, Goal criterion refs, Task DAG and evidence | Reject; milestones are derived capability sections, not mutable rows. |
| Blocker/experiment service or registry | Existing Problem/Hypothesis/Incident records, Task attempts/checkpoints and native provider receipts | Reject; update the same records with exact evidence. |
| New owner approval/wait queue | Existing owner requirement/proposal/decision records and BLOCKED_OWNER boundary | Reject; escalate only a real owner-only action. |
| New role/accountability registry | Existing role charters, role_claims and advisory role.recommend | Reject; suitability is not assignment or authority. |
| Second backlog or memory-based task journal | Canonical static register until migration, then the runtime Task Register; Memory is narrative/search only | Reject; one active Task Register. |
| All-authorized-project diagnostic Memory search | Master architecture §56 C208–C223 versus the accepted GM-0111 fixed `memory.search` input scope | New, distinct architecture follow-up GM-0552; revise the existing Memory contract, preserve principal/tenant/project authorization, and make GM-0305/0306 depend on that accepted decision. Do not add a second search service, index or store. |

**Finding dispositions:** the five independent-review findings are resolved in this artifact: same-snapshot GM-0534 Incident projection, explicit persistence/claim/receipt/worktree owners, separate `task.next` and `task.continuation_context` calls, an explicit responsible-boundary column, and persisted READY versus computed suitability. The additional GM-0111/master-§56 mismatch is not resolved here and is assigned to the linked architecture Task **GM-0552**; its precise scope and acceptance are committed in the canonical register with this artifact. Existing implementation gaps remain with GM-0208/0401/0402/0404/0405/0406/0412/0413, GM-0209/0410/0524, GM-0303–0306, GM-0539/0540 and GM-0501/0507/0505/0518. No implementation child is spawned before its accepted design.

## 10. Source basis and precedence

All sources below were fetched from the canonical default branch main at source checkpoint 2f3fa22b43119835846e8120d9e524bef7be8c49, except where another source is stated. The blob IDs are exact Git object identities.

| Source | Blob / revision | Contract use |
|---|---|---|
| AGENTS.md | 4a141198c2aec531f0ab02b781ee700efbe7bc6c | Canonical register, mandatory task discovery and repository safeguards |
| docs/TASK_WINDOW_CONTRACT.md | 6a439ee048a8a8aeb587fdfa43071efde03f2e53 | Productive window, exact receipts, checkpoint, follow-up and Goal/window distinction |
| docs/design/mcp-bootstrap-contract.md (GM-0103) | c868d94da7c98ce1e0a4a07410bd4492d9f854f6 | Fixed read surface, authenticated scope, coherent observation, goal.review/task.next semantics |
| docs/design/task-lifecycle-contract.md (GM-0105) | 95b0331927b61efd01898751953bbad8ed2b2e3b | Eight Task statuses, transitions, attempts, checkpoints, claims, native operations and closeout |
| docs/design/control-tool-contract.md (GM-0112) | e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 | Typed writes, revision/idempotency receipts, Task/Problem/Hypothesis/Incident lifecycles |
| docs/design/goal-milestone-and-run-coverage-contract.md (GM-0530) | bbb88ab72521f9357d95dcb447f42329a2b048ab | Outcome-first applicability, decomposition, goal.review/task.next projection and evidence ladder |
| docs/design/role-suitability-and-coverage-contract.md (GM-0532) | a20adcb46292693ebbe568b9e2d2b6e4ea42b5f1 | Advisory recommendation, suitability/continuity/availability/authority separation |
| docs/design/incident-aware-execution-context.md (GM-0534) | c04d020f4366949b4097084a5d262a45da4860d9 | Exact Incident relevance, freshness, UNKNOWN and non-closure boundaries |
| docs/design/memory-tool-contract.md (GM-0111) | a07e8aad8c300e3898336a806ca53f4f88ecaf60 | Existing memory.append/search inputs, authorized scope, provenance, source references and honest empty/unavailable semantics |
| docs/design/component-discovery-and-solution-reuse-contract.md (GM-0531) | 4740a7a07fca6ce3de849ca6ba3215404433e99e | Component Catalog typed discovery vs narrative Solution Memory and fixed component.search/get surfaces |
| docs/goal-memory-coordination-mcp-2026-12-27.md | cfd82060209497f050b22bedf62bf36e1e7ac55d | Normative master architecture §§9, 12, 19, 48–56; component/Goal/blocker/hypothesis/accountability and memory-first retrieval model |
| docs/goal-lifecycle-modeling-2026-12-27.md | 6c0cf8b449436d78e6a3b0052102b75f4fff9261 | Lifecycle scenarios G242–G300, especially G277–G286 and G289–G300 |
| docs/operations/GOAL_RUN_PROMPT.md | da0118b6b43c8fb8c1025acb88ccfa45506bb860 | Generic recurring Goal window, continuity and report/Goal-completion boundary |
| docs/operations/GOAL_RUN_SETUP.md | 655d52214841ebc77d632b654b0594940c1cd97a | Owner-configured schedule/interval, exact Launcher state and delivery-versus-execution verification boundaries |
| docs/research/closed-loop-goal-execution-gap-analysis.md (GM-0550) | 4fc00ba8ba1390f240b561955d517d71c2e3ea4b | Designed/implemented/local/integration/live coverage matrix, UNKNOWNs and existing implementation crosswalk |

**Precedence:** GM-0014's separate Goal Memory application/PostgreSQL ownership, GM-0102/GM-0527 canonical record and project-DAG mapping, GM-0103 read semantics, GM-0105 Task lifecycle and GM-0112 write/authority/idempotency contract govern this document. GM-0111 is the current accepted Memory request contract but is narrower than master §56 C206–C223; GM-0552 owns reconciliation and revision. GM-0530/GM-0542 govern milestone applicability and targeted re-planning; GM-0531 governs Component Catalog versus Solution Memory; GM-0532/GM-0534 refine advisory role and Incident context only. Lifecycle-model PASS labels are scenario-model outcomes, not implementation or target acceptance.

## 11. Closeout boundary

This Task is complete only as an architecture artifact after full canonical main readback and independent architecture review. Acceptance of GM-0551 does not close the parent Goal, mark implementation tasks done or prove any live runtime behavior. The next execution continues the existing implementation critical path and the mapped implementation/test tasks above. Keep the overall Goal open and goal_done=false until every owner-defined product, security, fault/recovery, target integration, deployment/readiness and operator-documentation criterion has been implemented and independently verified.

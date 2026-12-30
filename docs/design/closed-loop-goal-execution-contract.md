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

   **Current contract and implementation boundary (GM-0552):** canonical `memory.search` contract revision 2 is accepted on `main` (blob `0c2b4326d488dccbe5514811aab5b35bf017ec71`). Its no-`project_id` diagnostic scope is the authenticated principal's global Memory plus project/role Memory across all projects currently accessible to that principal, without implicit project, role, Goal or time narrowing; every project is re-authorized for the request, and explicit filters only narrow. This supersedes the earlier GM-0111 schema-mismatch note above. **The runtime implementation is still not established:** the current MCP runtime registers only `goal.bootstrap`; until GM-0305/0306/0309 and the relevant integration/security tests make this read path executable, record Memory coverage as unavailable/UNKNOWN rather than claiming that a search ran. A successful scoped no-hit proves only that exact authorized query and scope. Never query another principal's global Memory or bypass tenant/project membership. No second search service or store is permitted.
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
5. Query read-only `task.next` against current Goal/plan/Task revisions and preserve its exact selection basis, or bounded blocker/`NO_SUITABLE_EXECUTOR`/`UNKNOWN` result. If resuming known work, call `task.continuation_context` for the exact Task/attempt and reconcile claim, checkpoint, worktree and native operation receipts before resuming. **In parallel with normal Task selection, when a due/material-triggered Goal review finds a validated material blocker on a mandatory criterion, critical path or shared prerequisite, apply the Goal-wide inventory/selection rules in §12.** Reuse or create one distinct bounded unblocker Task and dispatch an independent child window only when every GM-0571 dependency, claim, write-target and authoritative resource-admission condition is implemented and proven. Do not wait for all unrelated READY work to disappear. If child dispatch is not safe or its capacity/host permit is UNKNOWN, do not launch a child; keep the blocker Task in the canonical DAG and let the existing recurring coordinator continue its ordinary safe READY/resumable work and catch up later. This does not create a second scheduler or make the Goal wait globally.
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

**Precedence:** GM-0014's separate Goal Memory application/PostgreSQL ownership, GM-0102/GM-0527 canonical record and project-DAG mapping, GM-0103 read semantics, GM-0105 Task lifecycle and GM-0112 write/authority/idempotency contract govern this document. GM-0552 supersedes GM-0111 with the accepted cross-project diagnostic Memory contract (blob `0c2b4326d488dccbe5514811aab5b35bf017ec71`); its runtime implementation remains unproven and is not upgraded by this architecture. GM-0530/GM-0542 govern milestone applicability and targeted re-planning; GM-0531 governs Component Catalog versus Solution Memory; GM-0532/GM-0534 refine advisory role and Incident context only. Lifecycle-model PASS labels are scenario-model outcomes, not implementation or target acceptance.

## 11. Closeout boundary

This Task is complete only as an architecture artifact after full canonical main readback and independent architecture review. Acceptance of GM-0551 does not close the parent Goal, mark implementation tasks done or prove any live runtime behavior. The next execution continues the existing implementation critical path and the mapped implementation/test tasks above. Keep the overall Goal open and goal_done=false until every owner-defined product, security, fault/recovery, target integration, deployment/readiness and operator-documentation criterion has been implemented and independently verified.


## 12. Goal-wide blocker inventory and autonomous unblocking windows — GM-0574

**Task boundary:** this section is the GM-0574 architecture extension to this accepted closed-loop contract. It defines a bounded, read-only view and a conditional execution policy. It does not claim that the tools, stores, Launcher dispatch, PostgreSQL records or parallel capacity are already implemented.

### 12.1 Consumer, value and architecture decision

The consumer is the authenticated Goal Integrator / recurring Goal executor and the authorized reviewer at `goal.review`. The value is earlier detection and removal of verified factors that threaten a mandatory Goal criterion or necessary dependency path, without pausing unrelated work that can already advance the Goal.

**Decision: extend the existing read-only `goal.review` projection.** `goal.review` is sufficient as the single Goal-wide inventory surface; it returns a coherent Goal/Task/plan view and a bounded blocker inventory with source-coverage/freshness metadata. It reuses the existing Goal revision, MUST/criterion/guardrail refs, optional decomposition/milestone artifact, project-wide Task DAG and supporting-Goal links, Problem/Hypothesis/Incident records, current role/claim/attempt/checkpoint refs, and source-owned external receipts. `incident_context` remains the GM-0534 projection within the same authorized read context. The recurring Goal prompt remains the wake-up and serial catch-up path.

This adds no `blocker.*` tool family, blocker entity/table, second Task graph, queue, scheduler, timer, service, worker, lease, role, status, registry, milestone store or durable diagnostic counter. The inventory is a computed read projection over existing domain state and evidence. A review finding without an existing durable Problem/Incident/Task identity is transient until the normal typed Task/Problem operation records the required deliverable.

### 12.2 Coherent observations, source coverage and honest completeness

Canonical Goal, criterion/decomposition, Task/DAG, Problem/Hypothesis and Incident records that share Goal Memory PostgreSQL are read under one authorized database snapshot. The response carries the existing observation envelope: exact project/Goal and record revisions, database/writer/schema generation, snapshot reference, observed-at time and freshness. Incident links/timeline follow GM-0534's same-snapshot, exact typed-link and non-disclosure rules.

External and cross-system evidence is **not** falsely folded into that PostgreSQL snapshot. Memory search, Component/Skill/source readers, Launcher/device activity, provider operations, Kaggle kernels/Datasets, worktree state and host/resource telemetry retain their own source identity, exact revision/operation/job reference and `observed_at`. The inventory records each source's scope and observation time; it never claims cross-system atomicity. A stored historical receipt is evidence of that past operation, not a current health/capacity statement.

The logical response shape is:

```json
{
  "blocker_inventory": {
    "coverage": "complete | partial | unknown",
    "observed_at": "RFC3339 timestamp",
    "canonical_snapshot_ref": "exact Goal Memory snapshot reference",
    "source_coverage": [
      {
        "source": "task_dag",
        "status": "complete | partial | stale | unavailable | not_configured | not_applicable | not_inspected",
        "source_revision": "exact revision or UNKNOWN",
        "observed_at": "RFC3339 timestamp or UNKNOWN",
        "scope_ref": "authorized scope/source reference",
        "reason": "bounded reason or UNKNOWN"
      }
    ],
    "items": [
      {
        "source_ref": "existing Problem, Incident, Hypothesis, Task or evidence ref",
        "affected_goal_revision": 1,
        "criterion_refs": ["exact mandatory criterion/guardrail refs"],
        "task_refs": ["exact current Task revisions on the affected path"],
        "kind": "dependency | incident | problem | access | capability | resource | external | continuity | evidence",
        "epistemic_state": "VERIFIED | OBSERVED | PROPOSED | UNKNOWN",
        "impact": "mandatory criterion, critical path, shared prerequisite or independent branch",
        "next_safe_action": "bounded authorized read, experiment, correction or owner action",
        "evidence_refs": ["typed exact evidence references"]
      }
    ],
    "truncated": false,
    "omitted_count": 0,
    "verified_empty": false
  }
}
```

This is a logical extension of the existing response envelope, not a new stored schema or Task/Incident status. Its field contract is fixed as follows; references use the existing typed GM-0112 evidence-reference union and source-owned identifiers, not model-generated free text.

| Field | Type / allowed values | Constraint / invariant |
|---|---|---|
| `coverage` | string enum: `complete`, `partial`, `unknown` | Computed from all applicable source-coverage rows; never caller-set. |
| `observed_at` | RFC3339 timestamp | Time of this Goal review observation, not a claim that every external source was read simultaneously. |
| `canonical_snapshot_ref` | non-empty typed snapshot reference | Required only when the canonical Goal Memory read snapshot is established; otherwise overall coverage is `unknown`. |
| `source_coverage` | bounded array of source records | Server-owned limit inherited from GM-0103 response bounds; no caller-controlled limit. One row per applicable source domain; no duplicate source/scope/revision tuple. |
| `source` | fixed source key: `goal_criteria`, `task_dag`, `problem_hypothesis_incident`, `memory`, `components_skills_tools`, `identity_membership`, `resource_admission`, `external_operations`, `continuity_evidence` | Unknown source keys are rejected; a source domain can be `not_applicable` only with an evidence-backed reason. |
| `status` | string enum: `complete`, `partial`, `stale`, `unavailable`, `not_configured`, `not_applicable`, `not_inspected` | `stale` means a bounded source read succeeded but its exact observation is no longer current under that source's own freshness contract; `complete` requires a successful bounded read that is current; `not_applicable` requires a source-backed reason; all other states prevent overall `complete`. |
| `source_revision`, `scope_ref` | exact typed source/revision/scope refs or `UNKNOWN` | Never infer a revision, project membership, host permit or source scope. |
| `observed_at` within source row | RFC3339 timestamp or `UNKNOWN` | Preserve source-local observation time and freshness. |
| `reason` | bounded sanitized text or `UNKNOWN` | No credentials, raw provider payloads or foreign-scope existence details. |
| `items` | bounded array of blocker projections | Server-owned limit inherited from GM-0103; truncation and omitted count are mandatory when the source response exceeds bounds. |
| `source_ref` | exact existing domain/evidence reference | One existing Problem/Incident/Hypothesis/Task/attempt/checkpoint/provider/run/source reference; use GM-0112's typed provenance variants. No synthetic blocker identity. |
| `affected_goal_revision` | positive integer | Must match the reviewed Goal revision. |
| `criterion_refs`, `task_refs`, `evidence_refs` | bounded arrays of exact typed references | Preserve exact record revisions; no title-based or substring matching. |
| `kind` | string enum: `dependency`, `incident`, `problem`, `access`, `capability`, `resource`, `external`, `continuity`, `evidence` | Classification only; not a new domain record or lifecycle. |
| `epistemic_state` | string enum: `VERIFIED`, `OBSERVED`, `PROPOSED`, `UNKNOWN` | Must follow the authoritative evidence; UNKNOWN is not a Task status. |
| `impact`, `next_safe_action` | bounded sanitized descriptions | Explain exact affected path and next authorized action; no authority or state transition implied. |
| `truncated`, `verified_empty` | booleans | `verified_empty=true` only when items are empty, coverage is complete and no source is truncated. |
| `omitted_count` | non-negative integer | Count only items omitted from the authorized bounded result; never reveal counts from unauthorized scope. |

Every array and string reuses the accepted GM-0103/GM-0112 server-side limits and sanitization rules; this extension adds no new limit parameter or enlarged disclosure surface. If any source cannot be read within its declared bound, the projection says partial/unknown rather than silently dropping it.

Coverage rules:

- `complete` means the canonical Goal/Task/DAG/Problem/Hypothesis/Incident reads succeeded at the stated snapshot and every applicable source dimension was either read successfully within its declared scope/bounds or was source-backed as `not_applicable`. Each non-database source has its own current observation and scope. It does not mean every possible external system on the Internet was searched.
- `partial` means some known items are available but at least one applicable source is truncated, stale, not inspected, not configured or unavailable. The response must name the affected dimension and reason, keep already verified items, and mark conclusions that depend on the missing source UNKNOWN. Use the per-source `stale` status when the source was read successfully but is outdated; use `partial` for a source result that is incomplete for another reason or when a bounded composite source read mixes current and missing/truncated evidence.
- `unknown` means the required canonical Goal/Task snapshot or authorization context could not be established, so a coherent Goal-wide inventory cannot be asserted. Return the existing sanitized error/projection outcome; never fabricate `items: []` as success.
- A verified empty inventory is allowed only when the relevant bounded reads completed, all applicable source coverage is complete, the response is not truncated, and there are no material blocker items. `items: []` by itself is not proof of no blockers.
- `stale` is distinct from `unavailable`, `not_configured`, `not_inspected`, `not_applicable` and truncation: it means the source returned an observation, but the source's own revision/freshness contract says that observation is no longer current. Preserve its exact revision, `observed_at` and source-native reason; do not invent a global age threshold. A stale source makes overall coverage `partial`, and conclusions depending on it remain UNKNOWN. A partial read or Memory no-hit over a narrower scope cannot be described as a complete search. For Memory, apply accepted GM-0552 cross-project authorization; until its runtime search implementation exists, mark that source unavailable/UNKNOWN.
- Do not disclose foreign project/tenant existence, identifiers, counts, snippets or private evidence when authorization fails. Report only a safe denial/coverage reason within the caller's known authorized scope.

### 12.3 Inventory coverage and what counts as a blocker

The projection examines these bounded dimensions where they apply to the Goal and current authorized scope:

1. **Outcome and acceptance coverage:** mandatory MUST/criterion/guardrail lacking a supported evidence path; an accepted milestone/criterion whose proof has become stale or invalid; unsupported acceptance claims; missing consumer, output or target-run recipe. For a simple Goal, retain direct Goal→Task coverage and do not invent milestones.
2. **Dependency and DAG:** unaccepted all-of prerequisites, a join waiting for one producer, blocked descendant paths, missing or stale required outputs, a dangling/cyclic/invalid edge, a root prerequisite without a downstream consumer, or optional/OR alternatives incorrectly treated as mandatory. Use the one canonical project-wide DAG and its supporting-Goal relations.
3. **Problem, Hypothesis and Incident:** verified recurring failure or regression, unresolved causal Problem, active/monitoring/recovering Incident, contradictory evidence, rejected/inconclusive Hypothesis, missing root-cause evidence, or recovery awaiting its declared verification condition. Preserve independent lifecycles.
4. **Capability and knowledge:** unavailable or unproven tool/API/model/runtime, incompatible or missing Component revision, missing procedure/approved Skill, partial source search, or an unsuitable/unverified responsibility fit. Skill text, Memory and Component hits are guidance/evidence only, never permission or owner authority.
5. **Authorization and access:** exact principal, tenant/project membership, resource scope or permission that prevents the next action; missing credential configuration (never the secret value); or a reserved owner-only decision. Distinguish a real current denial from an untested access hypothesis.
6. **Resource and capacity:** conflicting writer, shared worktree/file/branch, same database row/migration generation, Notebook/kernel/Dataset/output collision, provider account/quota/rate cap, device/host admission or missing resource permit. Configured maximum, observed availability and productive concurrency are different facts.
7. **External dependency:** unavailable/upstream API or data, third-party approval, exact endpoint/project access, deployment/staging prerequisite, pending or ambiguous provider/Launcher operation, or absent terminal output/readback.
8. **Execution and continuity:** repeated no-progress with exact task/attempt evidence, stale role/worktree binding, interrupted checkpoint, dispatch not started after delivery, missing successor context, active/ambiguous native operation, or repeated identical failing experiment.
9. **Evidence quality and freshness:** missing/truncated/unavailable source, stale revision, inconsistent pins, incomplete receipt, absent same-run output/domain readback, unsupported model assertion, or a gap between accepted artifact and the currently deployed/runtime source.

A blocker is always scoped to a concrete next action and affected Goal criterion or dependency path. A model statement such as “no access”, “the provider is down” or “the tool is missing” remains a proposed hypothesis until the current principal, resource, action, tool schema, source/version and authoritative result are checked under the relevant source contract. A failed source read is not proof of absence.

Each item reports only evidence-backed fields: exact source identity/revision, affected Goal/criterion/Task/attempt/operation, observation time/freshness, epistemic state, actual or hypothesized impact, responsible boundary, safe next action and which independent branches remain runnable. An item without a durable Problem/Incident/Task identity remains a transient finding; never mint a blocker ID or parallel lifecycle just to label it.

### 12.4 Outcome-leverage selection without an invented score

Selection is an ordered, explainable decision, not a magic numeric score. First prioritize a validated blocker that prevents a mandatory criterion or its critical path; next a blocker on a shared prerequisite with multiple dependent paths; next a recurring verified failure/no-progress pattern that risks repeated rework; then lower-impact or optional improvements. When impact is comparable, prefer a safe, low-cost distinguishing probe over a broad speculative change.

For the chosen item, state separately: mandatory/critical-path impact, shared descendants, evidence confidence (`VERIFIED`, `OBSERVED`, `PROPOSED`, `UNKNOWN`), freshness, probe cost/risk, responsible capability and safe alternative branches. Priority affects ordering only; it does not grant authorization or bypass Task dependencies. Preserve valid independent READY work; do not serially chain parallel branches or turn optional enablers into hard prerequisites.

Do not add `blocker_score`, `blocker_age_sla`, `progress_percent`, an iteration counter, arbitrary threshold or stored dashboard counters. Existing revisions, evidence timestamps and DAG relations are sufficient for a bounded read-time explanation. Any later product metric/threshold requires an owner-defined outcome/guardrail and measured baseline, not an architecture guess.

### 12.5 Broad discovery, source-grounded hypotheses and owner boundary

Before creating a new component or escalating to the owner, the unblocker uses the accepted GM-0551 §5.2 discovery sequence within its authenticated scope: exact repository/source/config/tool schema; accepted `memory.search` with GM-0552 cross-project scope when implemented; exact `component.search` then `component.get` revision; owner-approved Skill sources and current instructions; advisory `role.recommend`; exact native Launcher/provider/runtime receipts; and every already-authorized alternative execution route. Record sources actually inspected, exact revisions/queries and observed times. A failed/unavailable source is an UNKNOWN, not a no-hit. Do not fetch arbitrary URLs or treat an unapproved skill as authority.

Reuse the same Problem identity for the same unresolved causal condition. Keep genuinely competing falsifiable Hypotheses under that Problem with predicted supporting/rejecting observations. Select the least expensive safe experiment that distinguishes them, pin the exact tested source/input/identity/target/environment, and capture the native request/operation/run ID, terminal state and same-run output/domain readback. An unchanged failure with unchanged relevant premises is not repeated; change the premise or choose a new experiment. An inconclusive result remains useful evidence and does not globally freeze the Goal.

“Broad capabilities and powers” means broad **investigation and use of already-authorized capabilities**, not privilege escalation. The unblocker cannot grant membership, borrow credentials, reveal secrets, bypass a denied route, invent a role, claim a foreign resource, change a role/claim outside the existing guarded mutation or perform an owner-only decision. Memory, Skills, Component cards, recommendation and task packets never grant tool permission. Use `BLOCKED_OWNER` only for the exact action that genuinely requires owner authority; all safe preparation and independent work continue.

### 12.6 One broad-context unblocker Task per distinct deliverable

After evidence validation and authorized discovery:

- If an existing Task already owns the same deliverable and scope, link/revise that Task and its exact Goal/criterion/Problem/Hypothesis/Incident refs; do not create a duplicate.
- If the current Task resolves the finding with verified evidence, close it under the normal `resolved_in_scope` path. If no follow-up is necessary, record a concrete evidence-backed `no_follow_up` reason.
- Otherwise create or revise exactly one bounded canonical Task per distinct correction, probe or artifact—not one Task per window, symptom, Hypothesis or retry. It is a normal Task on the single project DAG with a stable ID/revision, specific deliverable, owner/capability, exact dependencies, acceptance criteria, guardrails and immutable source/evidence references. Never silently add DAG edges; required prerequisites use the existing task.create/task.revise dependency input and SERIALIZABLE validation.
- The Task must link its owning Goal and exact mandatory criterion / affected milestone or direct Goal→Task path, relevant Problem/Hypothesis/Incident, triggering evidence, and the blocker item’s safe next action. It remains OPEN until its actual dependencies are accepted and the existing readiness/claim rules say it is executable.

The unblocker packet is a compact, source-pinned extension of the normal Task/resume packet, not a second registry. It carries: current Goal and owner MUST/criterion/guardrail revisions; decomposition applicability and affected path; relevant project DAG predecessors/dependents and independent READY branches; exact blocker claim and source coverage/UNKNOWN; linked Problem/Hypothesis/Incident revisions and competing predictions; inspected Memory/Component/Skill/tool/route refs with freshness; authorized capabilities and explicit exclusions; responsible role recommendation (advisory only); current Task/attempt/claim/checkpoint/worktree and original provider/Launcher operation refs; resource-conflict/admission facts; one deliverable with acceptance and next-safe-step recipe. Include only content the authenticated principal is permitted to read; do not copy credentials, full private logs or unbounded history.

### 12.7 Parallel dispatch while normal work continues

A material blocker may justify a distinct unblocker Task/window even while unrelated Tasks remain READY. The ordinary recurring Goal coordinator continues its normal critical-path/resumable/serial work. The inventory must report both the selected blocker path and independent runnable branches; a blocker on one branch never creates a whole-Goal pause.

**Dispatch is conditional, not currently presumed available.** An unblocker child may be launched only when the canonical Task revision is READY; every all-of prerequisite and required input is accepted/current/readable; the Task/role claim and attempt are acquired by the existing one-winner guarded mutation; the write target/worktree and every shared physical/external resource are proven non-conflicting; the approved existing Launcher target/adapter and native idempotency/reconciliation path are implemented and tested; and current authoritative admission for the relevant host/provider/database/kernel/device is established. Use the stable existing project/Goal/Task/revision/attempt request identity and retain the original native `request_id`/`job_id` for reconciliation.

GM-0571 establishes a reuse-only decision and currently finds no authoritative Launcher-wide/per-device reservation or admission API. Its current safe child-dispatch allowance for this target is therefore **none** until the existing host/resource and adapter prerequisites are independently proven. Do not infer free capacity from an idle-looking activity log, queue depth, historical overlap, run count, Goal interval or another lane; do not use Fregat book-import capacity for non-book Goal work. No numeric concurrency cap, extra lane, fallback device, capacity mirror, queue or retry controller is introduced.

If child admission is missing, denied, conflicting or UNKNOWN, do not send a child or report dispatch. Keep the canonical Task and original identity unchanged; let the recurring coordinator continue safe READY/resumable work and select/catch up the blocker Task through the ordinary Task path when eligible. A sent/claimed Launcher message is not a started model, and a started model is not a productive checkpoint. Require the exact `started` receipt plus a durable accepted work unit/checkpoint; runtime-dependent completion additionally requires the native terminal result and same-run output/domain readback. On lost response, reconcile the original dispatch/job/operation; never create a second identity to “retry” an ambiguous side effect.

### 12.8 Review triggers and continuity

Use only the existing active recurring Goal lane, its owner-configured review cadence and existing material-result triggers. Refresh the bounded inventory at Goal activation/first review; when the current active prompt says a periodic review is due; or after a material criterion/outcome/consumer/guardrail/plan/Task dependency/role/resource/permission/source revision change, a verified incident/provider failure, a falsified Hypothesis, a repeated no-progress pattern, an accepted prerequisite that changes the critical path, or evidence that invalidates a prior conclusion. Read the actual current schedule/prompt receipt; do not infer cadence from a historic prompt or add a new timer.

Do not perform a full deep scan on every window or every tool call. Reuse GM-0558's due/revision snapshot and GM-0556's forward/backward lineage analysis. The inventory is a bounded read projection; expand only the affected material path and relevant source domains. Preserve accepted evidence and unaffected branches. Recompute the affected outcome path backward to necessary prerequisites and forward through dependents, then check the complete criterion/guardrail coverage and earliest viable proof boundary. A successor reconciles the exact Task/attempt/checkpoint/Launcher/provider IDs; a missing heartbeat or window death does not itself release a claim or duplicate work.

### 12.9 Worked decision cases

| Case | Inventory / decision | Required behavior |
|---|---|---|
| One mandatory criterion is blocked by a verified shared prerequisite while an unrelated Task is READY | Both paths are visible; blocker has exact Problem/Task/evidence refs and higher outcome leverage. | Reuse/create one blocker Task; continue the unrelated READY path. Dispatch a child only after every GM-0571/Launcher/claim/resource prerequisite is proven. |
| Memory cross-project search is not implemented or cannot enumerate the authorized project set | Memory source coverage is unavailable/UNKNOWN, not empty. | Record the exact source limitation; continue code/docs/components/other authorized discovery; do not claim broad Memory search or create a memory replacement service. |
| Incident exists in the same project but no exact Goal/Task/component/operation link is available | Similar title or semantic text is not an authoritative match. | Preserve source UNKNOWN/no exact match; use GM-0534 typed links and source refs; do not disclose out-of-scope Incidents. |
| Two logically independent Tasks use the same mutable kernel, PG key, provider quota or repository file | DAG independence does not prove physical resource independence. | Serialize only the conflicting operation; keep unrelated local/read-only work runnable; no new lock/capacity system. |
| Host capacity or child-dispatch permit is absent/UNKNOWN | GM-0571's current safe child allowance is none. | Do not launch a child or invent a cap; recurring Goal serial progress and ordinary Task selection remain active. |
| Prior dispatch/operation response is lost or still active | Original native request/job/operation outcome is ambiguous. | Reconcile that exact identity and payload; attach its result/checkpoint or keep UNKNOWN; never send a duplicate side effect. |
| The same blocker/problem appears in several windows | Existing Problem and deliverable identity already represent the same intent. | Revise/reuse the same Problem/Hypothesis/Task refs; do not create one Problem/Task per window or hypothesis. |
| Only one action requires owner authority | The rest of the causal path has safe independent work. | Mark only that action BLOCKED_OWNER with exact decision and evidence; continue safe preparation and independent branches. |
| All applicable sources were read completely and no material blocker is present | Coverage is complete, non-truncated and current; no items remain. | Return an explicit verified-empty inventory; do not infer completeness from an empty list with partial sources. |

### 12.10 Measures and acceptance

The projection reports source coverage/freshness, mandatory criterion and critical-path coverage, exact blocker/UNKNOWN refs, selected action and still-runnable branches using existing source revisions and timestamps. Do not persist a second counter or claim improvement from task/window/commit counts. Evaluate the integration against a declared denominator and exact evidence: whether required sources are honestly covered; whether all mandatory criteria and affected paths are accounted for; whether one Problem/Task is reused for one deliverable; whether unrelated READY work remains eligible; whether unsafe resource conflicts suppress only the child effect; whether ambiguous operations reconcile by original ID; and whether a dispatched unblocker produces a matching started receipt, productive checkpoint and accepted source/output readback.

Local contract/fault fixtures may be synthetic and must be labelled as such. They can test complete/partial/unknown/verified-empty coverage, exact authorization/non-disclosure, source freshness/truncation, competing hypotheses, duplicate Task suppression, independent READY branches, claim/overlap/resource conflicts, lost ACK and same-ID replay. They do not prove live PG transaction/ACL behavior, Launcher host capacity, provider permissions, Kaggle availability, persistence, performance, restore, production deployment or productive parallel dispatch.

For runtime-dependent acceptance, pin the Goal Memory source/artifact and target, authenticated principal/scope, exact Task and attempt/claim revisions, original Launcher `request_id`/`job_id` and provider operation/run IDs, terminal status, durable checkpoint, and same-run output/domain readback. A local PASS, mock, architecture review, push, Launcher delivery or window `done` cannot promote the capability to live PASS or close the Goal.

### 12.11 Existing implementation and verification ownership

| Existing owner | Responsibility for this extension |
|---|---|
| GM-0401 | Add the bounded read-only blocker inventory/source-coverage/freshness and affected-path projection to `goal.review`; use one coherent Goal Memory snapshot and expose partial/unavailable honestly. |
| GM-0208 / GM-0402 | Canonical Task identity/revision, exact Goal/criterion links, create/revise/closeout and deduplication through the existing Task store/mutation path. |
| GM-0209 / GM-0410 / GM-0412 | Canonical Problem/Hypothesis/Incident records, typed links, competing explanations, evidence revisions and independent lifecycles; preserve GM-0534 Incident projection. |
| GM-0413 / GM-0527 / GM-0530 | One project-wide all-of DAG, current readiness/selected path, cross-Goal contribution refs, outcome-first critical path and independent READY branches. `task.next` remains read-only. |
| GM-0404 / GM-0210 | Existing atomic role claim, Task attempt, checkpoint, current revision and write-target guard at task.start/checkpoint; no new lease. |
| GM-0407 / GM-0409 / GM-0512 / GM-0106 | Existing optional child Launcher adapter, stable request identity, native start/delivery reconciliation and event/catch-up behavior. Parallel child start remains disabled until its real admission prerequisites pass. |
| GM-0552 / GM-0305 / GM-0306 / GM-0309 / GM-0310 | One authorized cross-project diagnostic Memory search contract and its implementation/retrieval evaluation; no duplicate search store or crawler. |
| GM-0531 / GM-0539 / GM-0532 / GM-0545 / GM-0546 | Existing Component revision discovery, advisory role suitability and owner-approved Skill discovery/routing; no implicit selection, role assignment or permission grant. |
| GM-0556 / GM-0557 / GM-0558 | Existing dependency-to-outcome lineage, due/cadence and material-change review. Reuse its coherent review snapshot; do not create a second gap-analysis loop. |
| GM-0571 | Reuse-only DAG/resource-conflict/capacity/Launcher admission policy. No parallel child without authoritative host/resource admission; no Goal Memory capacity shadow. |
| GM-0501 / GM-0507 | Local synthetic unit/contract/security cases for projection schema, completeness, ACL, UNKNOWN, source freshness, selection, dedup and authority boundaries. |
| GM-0505 / GM-0518 | Recurring-window continuity and unified Task/attempt/Launcher/provider/target evidence trace, including productive unblocker checkpoint and successor readback. |
| GM-0016 / GM-0502 | PostgreSQL transaction, idempotency, interruption/lost-ACK/reconnect fault tests and real Goal Memory target integration. |
| GM-0575 | The single implementation integration Task: connect the inventory, one unblocker Task and conditional child-window route through the above existing owners after GM-0574 acceptance and all actual prerequisites. |

GM-0575 is the only distinct implementation child required by this finding and already exists in the canonical register as P0 OPEN. GM-0501, GM-0505, GM-0518 and GM-0016 already own cross-cutting test/continuity/live evidence; no duplicate test or operations task is created. No other material finding from GM-0574 remains unassigned. If independent review reveals a materially new defect, search and update these owners first; create a further Task only when the defect is demonstrably distinct and required.

### 12.12 Source pins, trade-offs and simplicity check

| Source | Exact canonical-main pin | Rule applied |
|---|---|---|
| GM-0573 blocker coverage analysis | `docs/research/goal-wide-blocker-coverage-and-unblocking-loop-gap-analysis.md`, blob `e4732e765a5d5c4d49c2ef72cdd53f900135517c`; source baseline `c0e6d8715adf5d97278f1294108d746a533e4cbf` | Establishes the distinct gap: Goal-wide inventory plus blocker windows while unrelated READY work progresses. |
| GM-0551 closed-loop contract | this file's prior accepted revision, blob `a85149b4e5c69eb2359891f736da2a6d4f5b7a13` | Reuse blocker evidence, Problem/Hypothesis, cheapest experiment, one unblock Task, owner boundary and recurring Goal path; explicitly amend its old no-READY-only trigger. |
| GM-0571 DAG/capacity decision | `docs/design/dag-aware-parallel-execution-and-capacity-dispatch-decision.md`, blob `32657034cca4f4a1bcf53cca647f208e6d5ea65c` | Existing read-only frontier, physical resource conflicts, no authoritative host capacity permit and no duplicate scheduler/capacity subsystem. |
| GM-0530 outcome/milestone contract | `docs/design/goal-milestone-and-run-coverage-contract.md`, blob `bbb88ab72521f9357d95dcb447f42329a2b048ab` | Criterion/guardrail coverage, critical path, partial re-plan, accepted evidence preservation and direct Goal→Task for simple Goals. |
| GM-0532 role suitability | `docs/design/role-suitability-and-coverage-contract.md`, blob `a20adcb46292693ebbe568b9e2d2b6e4ea42b5f1` | Recommendation is advisory and separate from claim/authority/availability. |
| GM-0534 Incident context | `docs/design/incident-aware-execution-context.md`, blob `c04d020f4366949b4097084a5d262a45da4860d9` | Same-snapshot canonical Incident projection, exact typed relevance, truncation and UNKNOWN/verified-empty semantics. |
| GM-0552 diagnostic Memory | `docs/design/memory-tool-contract.md`, blob `f6c8db589e05e964e5b200cb8cb89c444f1d5c70` | Cross-project global/project/role retrieval only within current authenticated membership; accepted for source-level architecture only, not runtime implementation or live acceptance. |
| GM-0556 dependency trace | `docs/research/recurring-gap-analysis-and-outcome-traceability-audit.md`, blob `65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1` | Forward/backward criterion/root/dependent lineage, freshness, orphan and evidence coverage. |
| Master Goal Memory architecture | `docs/goal-memory-coordination-mcp-2026-12-27.md`, current source blob `fa1abd618f60ba45302d9cef6946815a741a9892`, §§48–55 | Milestone applicability, real target/run evidence, blocker evidence, hypotheses, no arbitrary counters and simplicity audit. |
| Lifecycle model v7 | `docs/goal-lifecycle-modeling-2026-12-27.md`, blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261`, scenarios G242–G300 | Window ≠ engineering iteration; no false target acceptance; one distinguishing experiment; preserve independent work and owner-only boundary. |

**Trade-off:** putting the inventory on `goal.review` gives a single source-grounded Goal-level view and reuses the existing authorization/observation envelope; the cost is that non-PostgreSQL sources remain separately observed and can make coverage partial/UNKNOWN. This is preferable to a falsely atomic cross-system snapshot or another monitoring service. Optional child dispatch gives earlier blocker throughput only after host/claim/resource admission is proven; until then the safe value is a transparent blocker Task plus continued serial progress, not simulated parallelism.

**Rejected additions:** standalone blocker API/table, Task status, registry, queue, timer, review daemon, role, capacity counter/manager, second DAG or automatic privilege escalation. Existing Goal review, Task DAG/lifecycle, Problem/Hypothesis/Incident, Memory/Component/Skill discovery, claims/attempts/checkpoints and Launcher remain the only authorities.

**Verification boundary:** this is a design-only addendum. No code test applies. Static document checks and independent read-only architecture review are required before GM-0574 is ACCEPTED. No live Goal Memory MCP, PG, Launcher child dispatch/capacity, provider/Kaggle, deployment, backup/restore or owner ChatGPT MCP connection is claimed by this document.
# Request-level Role-versus-Task action-selection contract — GM-0554

| Field | Value |
|---|---|
| Task | GM-0554 / r1 / P0 / [ARCHITECTURE] |
| Status | Architecture candidate; acceptance requires independent review and complete canonical readback |
| Date | 2026-12-30 |
| Canonical repository | onedayonemasterpiece/goal-memory-mcp |
| Source checkpoint | main at d53673c81626af06f63ff487f3f38c04fb520edd |
| Parent analysis | GM-0553, docs/research/role-vs-task-action-selection-analysis.md, blob ab9e7b1e16225d0def3bea058dc48032e8cf1362 |
| Owner requirement | docs/goal-memory-coordination-mcp-2026-12-27.md §10.5 |
| Consumers | recurring Goal executor, Task executor, accountable Role holder and verifier |
| Scope | One authenticated request-level choice that returns exactly one Role or Task packet, without changing the existing Task DAG or role/claim authority |

## 1. Decision

Adopt one fixed, read-only MCP operation named **action.next** as the general request-level Role-versus-Task decision boundary. For a general request, the server—not the agent—chooses exactly one packet kind:

- **Task packet:** one existing canonical Task and revision, selected from the project-wide Task DAG and linked forward to the Goal outcome/criterion it advances.
- **Role packet:** one bounded contribution within an existing Goal-level Role charter/accountability revision, only when that contribution is not already represented by a suitable bounded Task.

The operation may instead return one precise no-packet outcome when an existing lifecycle or authority boundary requires it: the Goal is already achieved or not active, an owner decision is required, a necessary Task must first be registered through the existing Task-write flow, or critical source evidence is UNKNOWN. These are response outcomes, not new persisted Goal or Task states.

This is the smallest coherent public seam supported by the source audit. The existing specialized operations keep their established meanings:

- goal.review remains a read-only Goal outcome, criteria, plan-freshness and blocker review.
- task.next remains a read-only Task-only selector over the canonical Task DAG.
- task.continuation_context remains the exact Task/attempt resume projection.
- role.recommend(task_id) remains an advisory recommendation for an already selected Task; it neither chooses packet type nor claims work.
- task.start/checkpoint/closeout remain the Task mutation path.
- role-only work uses the same canonical claim/attempt/checkpoint/event records through the narrow typed extension in §9; it is not disguised as a Task.

The existing tool inventory does not contain a general packet selector: current runtime registers only goal.bootstrap. Reinterpreting task.next, role.recommend or goal.review would violate their accepted contracts. Extending goal.bootstrap is not justified: bootstrap assembles context and is not specified as a next-action request. One fixed action.next tool is preferable to a second service, dispatcher, registry, queue, scheduler, lease or DAG.

## 2. Normative distinctions

| Concept | Meaning | What it does not mean |
|---|---|---|
| Goal | Owner-scoped observable outcome, mandatory criteria and guardrails | A work packet or a queue |
| Task packet | A read-only projection of one canonical Task revision and its dependency/value path | A claim, attempt, dispatch or Role review |
| Role packet | A read-only projection of one existing Role's bounded Goal-level accountability contribution | A Task, a new Role, a role census, a role assignment or a permission grant |
| role.recommend(task_id) | Advisory fit/continuity/availability for a Task already selected | The Role-versus-Task choice |
| Role claim | Revisioned ownership of a specific Goal/Role accountability target | A recommendation, lease, heartbeat or proof of progress |
| Task attempt / Role attempt | One bounded execution against one exact target revision and claim revision | The long-lived Task or Role charter |
| Checkpoint | Durable, read-back evidence of a completed work unit | A status paragraph, heartbeat, prompt or unverified file write |

A packet is a selection result. Ownership begins only through the appropriate atomic start/claim mutation. A packet response, recommendation, Launcher delivery or provider response is never proof that work started or progressed.

## 3. Request and evaluation sequence

For a general request, action.next performs this sequence under authenticated project/Goal scope:

1. Derive the principal from the trusted MCP transport. Resolve the exact Goal and current project membership; caller-supplied principal, tenant, owner, role, capability and permission fields are not accepted as authority.
2. Read one bounded, coherent Goal Memory snapshot: current Goal revision/state; active owner requirements and accepted decisions; mandatory criteria/guardrails and current outcome evidence; decomposition applicability/freshness; relevant Incident/Problem/Hypothesis context; Task summaries and project-wide dependency edges; existing Role charters/accountability revisions; current claims, attempts and checkpoints; and only the relevant resource/worktree facts.
3. Reuse the goal.review semantics for the outcome/criteria/applicability portion and the task.next semantics for Task readiness and DAG selection. Reuse role charter/claim evidence for the Role branch. These are shared internal projections over the same read snapshot, not nested public MCP calls and not independent competing selectors.
4. If the request is a continuation of an exact packet previously returned by action.next, resolve that exact packet reference first. Re-read its current revisions and ownership. Never replace a stale or ambiguous continuation with a different packet kind or a different Task.
5. For a general request, find the next value-critical incomplete Goal criterion or applicable milestone/capability boundary. Keep persisted Goal/Task state separate from computed freshness, readiness, suitability, claim availability and UNKNOWN.
6. Determine whether the next useful unit is already a bounded Task in the canonical DAG. If so, follow the Task branch in §5. Only when no suitable bounded Task represents the needed contribution may the server consider the Role branch in §6.
7. Return one packet union member, or one precise no-packet outcome from §7. Never return both a Task and a Role packet, a list of competing packets, or a request for the agent to choose the packet kind.

The database-owned portion of this read uses one snapshot so Goal criteria, dependency edges, charters and claims are not mixed across inconsistent revisions. External Launcher/provider receipts remain separately sourced observations with their own observed_at and operation identity; do not describe them as part of the PostgreSQL snapshot. If the required source set cannot be made coherent enough to decide, return UNKNOWN rather than a partial or empty success.

## 4. Decision table

| Current request and authoritative evidence | Result | Required behavior |
|---|---|---|
| Exact Task continuation reference | Task packet | Preserve its exact Task ID/revision and attempt/checkpoint identity. Do not review or substitute Role work. |
| Exact Role continuation reference previously issued by action.next, with matching current Goal/charter/claim/attempt | Role packet | Resume that exact Goal/Role/attempt and last durable checkpoint. Do not rotate or start a second writer. |
| General request; the next value-critical criterion/capability has a suitable bounded Task whose required dependencies are satisfied | Task packet | Return that one Task with its Goal/criterion link and current readiness basis. |
| General request; the value-critical downstream Task is not READY, but a necessary upstream prerequisite is actionable | Task packet | Traverse the existing all-of DAG backwards and return the nearest necessary prerequisite that has a safe bounded action; retain the downstream Task and Goal links. |
| The nearest prerequisite is itself blocked by another required prerequisite | Task packet | Continue backwards until the nearest necessary actionable prerequisite is found. Do not choose an unrelated READY Task merely because it is READY. |
| A necessary prerequisite has no canonical Task record | TASK_REGISTRATION_REQUIRED outcome | Return the exact missing prerequisite and a bounded Task-create brief for the existing authorized task.create flow. action.next remains read-only and does not create an unregistered Task. |
| No suitable bounded Task represents the next useful unit, and an existing Goal/Role charter contains the necessary accountability | Role packet | Return one concrete, bounded Role contribution with its Goal/criterion, charter revision, verifiable output and progress boundary. |
| A Task exists but needs a suitable responsible Role | Task packet | Keep the Task selected. role.recommend(task_id) may be called separately for advisory fit evidence; it does not become a Role packet. |
| The only next step requires owner authority | OWNER_DECISION_REQUIRED outcome | Return exactly one owner action, its affected scope and the authoritative requirement/decision refs. Never route it to a Role. |
| Goal status is already ACHIEVED and current goal.review evidence confirms mandatory criteria | GOAL_ALREADY_ACHIEVED outcome | Report the persisted Goal state and its evidence. Do not infer achievement from an empty Task list or mutate the Goal. |
| Goal is DRAFT, PAUSED or ABANDONED under its current lifecycle state | GOAL_NOT_ACTIVE outcome | Preserve the existing Goal state and identify the existing authorized next boundary. Do not issue execution work against an inactive Goal. |
| Critical Goal, dependency, charter, membership, claim, checkpoint or source evidence is stale, incomplete or unavailable | UNKNOWN outcome | Identify the exact source, last observation, reason and next safe read/probe. Do not infer a free claim, suitable Role, empty backlog or completed outcome. |

A selected Task remains the correct packet even when role suitability or availability is UNKNOWN. If the existing Task readiness contract yields NO_SUITABLE_EXECUTOR or another explicit blocker, expose it with the Task and its exact next safe action; do not convert the Task into Role work to bypass its execution boundary.

## 5. Task packet and dependency routing

The Task branch preserves both directions of the outcome path:

- **Forward value:** exact owning Goal and revision; applicable mandatory criterion/guardrail and, when milestones apply, capability/milestone/run boundary; any supporting-Goal criterion contribution refs.
- **Backward necessity:** exact Task revision, all-of dependency path, unsatisfied prerequisite and the reason it is necessary to the selected Goal outcome.
- **Current execution:** persisted Task status, computed eligibility, current claim/attempt/checkpoint, required inputs, responsible role/capability and native operation refs. These are distinct fields, not one synthesized status.

Selection rules:

1. Start from the current authorized Goal outcome, mandatory criteria and guardrails. Use the accepted Goal decomposition contract when milestones apply; otherwise use direct Goal→Task tracking.
2. Identify the nearest incomplete value/capability boundary and its existing Task links. Use the canonical Task Register/summary and dependency indexes for broad discovery; do not deep-read every nonterminal Task packet.
3. If the chosen Task is READY, return that Task. If it is not READY, traverse the current project-wide acyclic all-of DAG backwards. Select the nearest necessary prerequisite with an executable bounded next action; if that prerequisite is blocked, continue upstream until one is actionable.
4. Include the downstream Task and criterion this prerequisite unblocks, the intervening dependency path, exact unsatisfied edges and evidence freshness. Persisted Task status is never rewritten by selection.
5. If a necessary prerequisite does not exist in the canonical register, return TASK_REGISTRATION_REQUIRED with a Task-create brief. Only the existing authorized task.create/closeout path may register it. The selector never creates a hidden Task or bypasses its normal revision, dependency and provenance checks.
6. Keep unrelated independent branches visible/runnable under the existing DAG. They may be selected by a later request when they independently advance the Goal, but they are not substituted merely because the value-critical branch has an unsatisfied dependency.

An explicit Task continuation is stronger than general selection: the packet must preserve the same task_id, task revision and attempt_id/checkpoint references. If the Task revision or attempt has changed, return a precise stale/ambiguous continuation outcome and next safe read. Do not silently resume a different Task, start a new attempt or switch to Role.

The Task packet does not contain a Role census, rotation instruction or unrelated Role responsibilities. The selector may read only the Role evidence needed to determine Task feasibility and current ownership. The Task executor follows the Task brief, acceptance and dependency path; it does not perform ROLE REVIEW. Any role.recommend(task_id) call remains a separate advisory step, and task.start rechecks current authorization, dependency readiness, claim revision and workspace guards.

## 6. Role packet and accountability boundary

A Role packet is valid only when all of the following hold:

1. The current Goal outcome/criterion requires a goal-level accountability contribution.
2. No suitable bounded Task already represents that contribution. If the contribution is a distinct deliverable/change/experiment with its own acceptance, it belongs in the canonical Task Register, not in an implicit Role packet.
3. An existing Role charter/accountability revision expressly covers the contribution. The selector does not invent a Role, permanent fifth responsibility, agent identity, capability taxonomy or permission.
4. The packet identifies one bounded substantive action, one expected contribution and one independent verification method or evidence reference.
5. The packet states why a Task is not the better unit, the Goal/criterion it advances, the evidence that makes the work timely, the stop condition and one next safe action.
6. The work is not merely a census of Roles/holders, heartbeat polling, idle rotation, repeated known-blocker reporting, relinquish/handoff administration or status-only review. A known blocker can be revisited only when the packet identifies new evidence, a new authorized route or a distinguishing experiment that could change the next conclusion.

Role packet minimum:

- exact Goal ID/revision and mandatory criterion/capability contribution refs;
- exact existing role_id and immutable charter/accountability revision;
- packet reference and its revision basis;
- bounded action, non-goals, expected contribution/artifact and verification condition;
- rationale for Role rather than Task, including the relevant Task coverage/DAG snapshot;
- current Role claim/claim revision, attempt and last durable checkpoint when present;
- relevant role-worktree binding and exact addressability observation when code work is required;
- source refs, observed_at/freshness and exact UNKNOWNs;
- one next safe action: start this Role contribution, resume the same attempt, reconcile an original operation, or stop at a precise owner/source boundary.

A Role packet is not an implicit Task. It has no task_id, Task status, dependency edge or hidden Task Register entry. If work uncovers a distinct bounded deliverable, register it through task.create and continue under that exact Task. The Role packet cannot make the Goal achieved, change a requirement, accept a proposal or grant authority.

For a currently claimed Role target, action.next returns a resumable packet only when the authenticated principal is the current holder and the existing attempt/claim/worktree/provider evidence supports continuation. A different holder is not displaced by elapsed time, missing heartbeat or a closed model window. Do not issue a competing Role packet for the same target; surface the exact current claim and safe independent work/owner boundary instead.

## 7. Typed MCP response contract

### Request

action.next accepts one required exact goal_id and an optional continuation_ref previously returned by action.next. It accepts no caller-supplied principal, tenant, role, capability, permission, holder, availability, task priority or arbitrary query/filter language.

The continuation_ref is a typed identity reference, not a credential. The server re-resolves and re-authorizes its target and checks current Goal/Task/charter/claim/attempt revisions. A reference does not reserve work. A stale or inaccessible reference returns a safe conflict/UNKNOWN response and is never replaced with another packet.

### Packet response

A packet response has result PACKET and exactly one packet object. The packet kind is TASK or ROLE; exactly one corresponding payload exists.

~~~json
{
  "result": "PACKET",
  "packet": {
    "kind": "TASK",
    "packet_ref": {
      "kind": "TASK",
      "task_id": "task-123",
      "task_revision": 7,
      "attempt_id": null
    },
    "goal": {
      "goal_id": "goal-1",
      "revision": 4,
      "criterion_refs": ["criterion-2"]
    },
    "selection_basis": {
      "decision": "TASK_PATH",
      "reason": "The selected Task is the nearest necessary actionable prerequisite.",
      "downstream_task_refs": ["task-987"],
      "dependency_path": ["task-123", "task-456", "task-987"]
    },
    "task": {
      "task_id": "task-123",
      "revision": 7,
      "persisted_status": "READY",
      "computed_readiness": "READY",
      "deliverable": "One bounded implementation change",
      "acceptance_refs": ["acceptance-1"],
      "claim_ref": null,
      "attempt_ref": null,
      "checkpoint_ref": null
    },
    "next_action": "task.start",
    "provenance": ["task-revision-ref", "dependency-snapshot-ref", "goal-criterion-ref"],
    "unknowns": []
  },
  "outcome": null,
  "observation": {
    "source": "goal_memory_pg",
    "observed_at": "RFC3339",
    "database_generation": "exact-generation",
    "writer_generation": "exact-generation",
    "schema_revision": "exact-revision",
    "snapshot_ref": "opaque-read-snapshot",
    "freshness": "CURRENT"
  }
}
~~~

A Role packet uses the same envelope with kind ROLE and a role payload; it has no Task payload or task_id.

~~~json
{
  "result": "PACKET",
  "packet": {
    "kind": "ROLE",
    "packet_ref": {
      "kind": "ROLE",
      "goal_id": "goal-1",
      "goal_revision": 4,
      "role_id": "existing-role-2",
      "charter_revision": 3,
      "attempt_id": null
    },
    "goal": {
      "goal_id": "goal-1",
      "revision": 4,
      "criterion_refs": ["criterion-4"]
    },
    "selection_basis": {
      "decision": "ROLE_ACCOUNTABILITY",
      "reason": "The contribution is part of an existing Goal-level charter and is not represented by a suitable bounded Task.",
      "task_coverage_snapshot_ref": "exact-task-summary-ref"
    },
    "role": {
      "role_id": "existing-role-2",
      "charter_revision": 3,
      "accountability_ref": "charter-item-5",
      "bounded_action": "Resolve one named cross-component integration uncertainty.",
      "expected_contribution": "A source-backed conclusion with a verifiable evidence reference.",
      "verification": "Independent readback of the cited source/result.",
      "stop_condition": "Stop when the uncertainty is resolved or a distinct bounded Task is required.",
      "current_claim_ref": null,
      "current_attempt_ref": null,
      "last_checkpoint_ref": null
    },
    "next_action": "role.start",
    "provenance": ["goal-revision-ref", "role-charter-revision-ref", "task-coverage-snapshot-ref"],
    "unknowns": []
  },
  "outcome": null,
  "observation": {
    "source": "goal_memory_pg",
    "observed_at": "RFC3339",
    "database_generation": "exact-generation",
    "writer_generation": "exact-generation",
    "schema_revision": "exact-revision",
    "snapshot_ref": "opaque-read-snapshot",
    "freshness": "CURRENT"
  }
}
~~~

The examples are illustrative schema shapes, not live records or evidence that the handlers/adapter exist. A real response uses exact IDs, revisions, source refs and freshness values read from the authorized target.

### No-packet outcomes

When no packet is safe or appropriate, result is OUTCOME, packet is null and outcome contains exactly one code, reason, affected scope, evidence refs, UNKNOWNs and next safe action.

Allowed codes are:

- GOAL_ALREADY_ACHIEVED — the persisted Goal state is ACHIEVED and current goal.review evidence confirms mandatory criteria; no state transition occurs here.
- GOAL_NOT_ACTIVE — the persisted Goal state is DRAFT, PAUSED or ABANDONED; preserve that lifecycle state.
- OWNER_DECISION_REQUIRED — the exact next action is owner-only; return one precise decision request and its authority/proposal/requirement refs.
- TASK_REGISTRATION_REQUIRED — a necessary prerequisite has no canonical Task record; return a bounded creation brief for the existing task.create flow, without writing it.
- UNKNOWN — one or more critical sources are missing, stale, inaccessible, inconsistent or unavailable; return the source, last observation and next safe probe.

Do not invent Task statuses, Goal statuses, a ROLE_REVIEW result, a generic manual-wait state or a synthetic “success with empty packet”. An inaccessible object must not be disclosed through the outcome. A verified empty Task page is not proof that the Goal is achieved.

## 8. Freshness, authority, overlap and recovery

### Security and provenance

- Derive the principal from the trusted authenticated connection. Authorize the exact Goal/project before revealing Task, Role, claim, holder, dependency, coverage, incident or artifact data.
- Role keys and charter names are accountability selectors, never access grants. A current Role claim does not grant project or owner authority.
- Apply the same non-disclosure rules as existing Goal/Task reads. Do not reveal whether an inaccessible Task, Role, claim or holder exists.
- Record exact source refs and revisions for Goal, criteria, decomposition, Task/dependency, charter, claim, attempt and checkpoint evidence. Preserve provider/Launcher operation refs and their own observed times separately.
- A proposal remains PROPOSED until an owner-authenticated accepted decision exists. A verified fact remains distinct from an estimate, inference or UNKNOWN.

### Freshness and failure

- The Goal, criteria, dependency, role charter and claim data used for one selection must be coherent in one Goal Memory PG read snapshot.
- Freshness of external Launcher/provider/worktree/resource facts is reported against their own authoritative receipts; a PostgreSQL snapshot does not make an external observation atomic.
- If a material source is not readable at the required revision/generation, return UNKNOWN or the exact existing typed source error. Never coerce unavailable into empty, ready, unclaimed or no-suitable-role.
- A selection whose packet basis has changed before start is revalidated by task.start or role.start. The start operation rejects stale revisions/claim/worktree guards; selection never reserves or bypasses that check.

### Overlap and idempotency

action.next is read-only and creates no idempotency receipt or ownership. Two overlapping requests may return the same candidate. This is safe only because task.start and role.start use the existing atomic revision/CAS claim and domain-event idempotency boundaries; one writer wins and the other receives the current claim/attempt or a safe conflict. Do not add a selector lease, timer, reservation row, queue or retry controller.

Start/checkpoint/closeout mutations reuse stable actor/project/target/attempt/unit keys and canonical request digests. Same key plus same digest reconciles to the original committed result; same key plus a different digest conflicts. A lost ACK is resolved from the original domain_events identity and domain-row readback, never by inventing a new key.

### Interruption and recovery

1. Re-read the current Goal/Task/charter and claim revisions, exact attempt/checkpoint refs, preferred worktree identity and relevant owner requirements.
2. Reconcile any ambiguous Launcher/provider operation by its original native ID and current authoritative receipt before another side effect.
3. Resume from the last read-back checkpoint. Repeat only a unit whose durable result is absent; link a completed external operation whose ACK/checkpoint was lost instead of repeating it.
4. Do not infer that a claim is free from elapsed time, missing heartbeat, a closed window or absent final text.
5. If the original target cannot be proven safe, keep it read-only and continue a genuinely independent Task/Role path.
6. Restore claims, attempts, checkpoints and domain_events together as part of the same Goal Memory database generation. Native Launcher/provider ledgers and physical DevCoveer worktrees remain external and must be reconciled from their original identities.

## 9. Role-only durable progress: minimum canonical-record extension

### Observed gap

GM-0210 maps role_claims, work_item_attempts and work_item_checkpoints primarily to a Task/write target. It explicitly does not establish a physical Role-only attempt or checkpoint model. A Role packet cannot be made durable by pretending it has a hidden task_id, writing a memory journal entry as a task database, or keeping progress only in the Launcher/chat transcript.

The accepted canonical records are still sufficient as the storage boundary. The minimal extension is a typed target discriminator on the existing claim/attempt/checkpoint model—not a parallel Role-work store:

| Existing canonical record | Task target (unchanged) | Minimal Goal/Role target extension |
|---|---|---|
| role_claims | Current holder and claim revision for the exact Task/write target | Add a target kind for GOAL_ROLE and bind it to exact project + goal_id + role_id + role charter revision. A GOAL_ROLE claim has no task_id. Keep CAS/revision and current-holder semantics. |
| work_item_attempts | Append-only attempt for exact Task revision and responsible role/claim revision | Permit a GOAL_ROLE target with exact Goal revision, role_id and charter revision, plus the same holder/claim revision, start/terminal evidence and native operation refs. A Role attempt has no task_id or Task status. |
| work_item_checkpoints | Append-only Task work-unit proof | Permit a GOAL_ROLE checkpoint tied to the exact Role attempt/claim/charter revision, stable unit identity, artifact/source refs and provider-operation refs. |
| domain_events | Atomic mutation and idempotency/reconciliation receipt | Reuse unchanged for role claim/start/checkpoint/closeout. The event names the typed target and exact Goal/Role/charter/attempt/checkpoint refs. |
| role_worktree_bindings | Existing role-to-preferred-checkout reference | Reuse for code contributions; still require live addressability and exact branch/HEAD/dirty identity readback before writing. |

Keep one canonical set of claim, attempt, checkpoint and event records. At the logical contract level add a mutually exclusive target shape: TASK has task_id + task_revision; GOAL_ROLE has goal_id + role_id + charter_revision. The Task shape is the backward-compatible default for historical rows. Physical column names, backfill, partial uniqueness and CHECK constraints belong to the migration/implementation tasks; this architecture does not invent unverified DDL. Keep all records in the same Goal Memory-owned PostgreSQL schema and backup/restore generation.

Minimum Role-only mutation semantics:

- role.start atomically validates current Goal and charter revisions, derives and authorizes the principal, checks the current GOAL_ROLE claim revision, confirms no conflicting live attempt/ambiguous provider operation, then writes the claim/attempt and domain_events receipt in one transaction. One active holder wins for the exact Goal/Role target. The caller cannot supply a principal or permission. Same-key replay returns the original attempt; conflicting digest or stale revision is rejected.
- role.checkpoint revalidates the Goal/charter/claim/attempt target and appends a completed contribution only after its artifact/source has been made durable and read back. The checkpoint and domain_events receipt commit atomically. Same unit/key/digest replays the original checkpoint; conflicting content is rejected.
- role.closeout terminalizes the bounded Role attempt with a read-back contribution/evidence ref and domain receipt. It does not change Goal status or create/accept a Task. The ongoing Role claim remains until an authorized existing relinquish/handoff/transfer transition changes it; completing one contribution does not imply the accountability ended.
- A current Role holder resumes through the exact Role packet reference and current attempt/checkpoint. A stale/other holder cannot take over by age or heartbeat; use existing reconciliation and revision-guarded handoff/takeover semantics.
- If the contribution becomes a distinct bounded deliverable, register a normal Task and use task.start/checkpoint/closeout. Do not keep a parallel hidden Role backlog.

This is a minimal extension of GM-0210's existing relational authority, not a new store. GM-0404 remains the base claim/attempt service; the Role-only target support is a linked implementation increment. GM-0205/0206 remain authoritative for migration order and least-privilege grants. No new role registry, work queue, lease, scheduler, worker, broker, daemon, journal or database is introduced.

## 10. Compatibility and implementation crosswalk

| Existing contract / task | Compatibility decision and owner |
|---|---|
| GM-0103 — bootstrap, goal.review, task.next, task.continuation_context | Keep all existing read contracts. Add action.next as one general Role-or-Task projection; task.next remains Task-only and task.continuation_context remains exact Task resume. |
| GM-0105 — Task lifecycle and dependency DAG | No new Task status or DAG. Persisted status, computed readiness, attempt and provider state remain distinct. Task continuation never changes packet kind. |
| GM-0112 — fixed control/write tools | Keep task.create/revise/start/checkpoint/closeout and owner proposal/decision paths. action.next is read-only; role.start/checkpoint/closeout are narrowly scoped Role-target mutations reusing the existing authority/idempotency envelope. |
| GM-0210 — claim/attempt/checkpoint mapping | Extend its existing canonical record target shape to TASK or GOAL_ROLE; preserve atomic mutation, same-generation storage and complete restore boundary. |
| GM-0530 — outcome-first decomposition | Use its applicability gate and Goal→criterion/capability→Task path. No second milestone/DAG model. |
| GM-0532 / GM-0540 — role suitability and role.recommend | Keep role.recommend(task_id) separate and advisory after Task selection. It does not emit a Role packet or mutate ownership. |
| GM-0534 — Incident-aware context | Reuse only relevant same-snapshot incident facts, freshness and exact operation references; no Incident status inference or duplicate projection. |
| GM-0551 — closed-loop Goal execution | Reuse its Task liveness, partial re-plan and blocker-unblocking semantics. A Role packet must have an evidence-backed contribution and next action; no new Task lifecycle state. |
| GM-0401 / GM-0402 | Implement Goal review/decomposition and Task CRUD/closeout; action.next composes them without changing their write authority. |
| GM-0404 | Existing owner of role-claim/attempt/checkpoint services. After GM-0554 is independently accepted, extend this implementation slice to support the GOAL_ROLE target shape alongside Task targets. GM-0557 is not the owner: it is a separate recurring gap-analysis architecture task. Create a distinct child only if the accepted design review proves the extension cannot fit GM-0404; do not begin implementation before acceptance. |
| GM-0413 | Own Task readiness, project-wide DAG validation and task.next. action.next uses this Task-only capability for its Task branch. |
| `action.next` orchestration — conditional implementation owner | No current Task explicitly owns the request-level selector/handler. After GM-0554 receives independent ACCEPT, create one linked `[IMPLEMENTATION]` Task to implement the fixed read-only Role/Task/no-packet union, exact Task continuation, coherent source snapshot, and deterministic packet selection. It composes GM-0401 Goal/outcome projection, GM-0413 Task-only readiness, GM-0404 Role-only claim/attempt services and the existing authorization/runtime boundary; it does not absorb their domain mutations or change `goal.review`, `task.next`, `task.continuation_context` or `role.recommend`. The child owns only the `action.next` request schema, selection/orchestration and typed results. Its dependencies must include only the then-accepted Goal Memory runtime/principal/membership and component-owner tasks required by the final implementation path. GM-0501 owns selector contract/security regressions; GM-0505 owns overlap/window continuity; GM-0518 owns the evidence trace. Defer creation until GM-0554 design acceptance; do not pre-create or fold the selector into narrower GM-0404/GM-0413 scopes. |
| GM-0540 | Own role.recommend(task_id); keep advisory role suitability distinct from packet selection. |
| GM-0501 | Own deterministic schema/auth/state/idempotency/security and selection contract regressions for both packet variants and no-packet outcomes. |
| GM-0505 | Own multi-window continuation/overlap/restart tests proving one claim holder and no packet-type drift. |
| GM-0518 | Own the end-to-end evidence trace across Goal, Task or Role target, claim, attempt, checkpoint, operation, publication and same-run readback. |

## 11. Required verification matrix

These are future implementation acceptance cases, not claims that the current package passes them.

| Case | Required result | Existing verification owner |
|---|---|---|
| Generic Goal request where one value-critical Task is READY | One TASK packet with exact Task revision, Goal/criterion forward link and dependency snapshot | GM-0501 |
| Downstream Task OPEN with one or more required upstream prerequisites | Nearest necessary actionable prerequisite TASK packet; exact forward/backward path; no unrelated substitution | GM-0501 |
| Explicit Task continuation with changed Task revision or ambiguous attempt | Exact conflict/UNKNOWN; never a Role or alternate Task packet | GM-0501 / GM-0505 |
| General request where no bounded Task represents the required charter contribution | One ROLE packet with existing charter revision, bounded action and verification condition | GM-0501 |
| Existing Role claim/attempt belongs to the caller | Same Role target/attempt/checkpoint is returned for continuation | GM-0501 / GM-0505 |
| Existing Role claim belongs to another holder | No competing start/claim; exact safe conflict/independent path, no age-based takeover | GM-0501 / GM-0505 |
| Overlapping role.start requests for one Goal/Role target | At most one claim/attempt commits; loser reads current holder/attempt | GM-0501; target PG proof GM-0016 |
| Lost ACK after role.start/checkpoint/closeout | Original idempotency key and domain_events/domain-row readback recover the same result; no duplicate effect | GM-0501 / GM-0502 |
| Role checkpoint artifact not durable/read back | No checkpoint commit or successful response | GM-0501 |
| Role charter or Goal revision changes between selection and start | Revision-guarded start rejects; new selection uses current snapshot | GM-0501 / GM-0505 |
| Missing membership/claim/charter/dependency source | UNKNOWN or sanitized non-disclosure, never empty success/free claim | GM-0501 / GM-0507 |
| Role work discovers a distinct deliverable | It is registered via task.create and leaves the Role-only target path | GM-0501 |
| Task-only executor has a Task continuation | No Role census, rotation or ROLE REVIEW is injected | GM-0501 / GM-0505 |
| Multi-window Role contribution | Exact role target/claim/attempt/checkpoint is resumed; completed units are not repeated | GM-0505 / GM-0518 |
| Target deployment/restart/restore | Same database-generation claim/attempt/checkpoint/events and original external receipts are reconciled | GM-0016 / GM-0503 / GM-0516 |

All fake-backed local cases must label fixtures synthetic. They prove local logic only. Live PostgreSQL transaction isolation, generation ownership, Kaggle runtime persistence, provider receipt reconciliation, deployment/restart/restore and final ChatGPT MCP connection remain UNKNOWN until their owning tasks capture exact target/run receipts and same-run readback.

## 12. Non-goals and acceptance boundary

Non-goals:

- changing accepted Role charters or Goal/Task authority;
- redefining task.next, task.continuation_context, goal.review or role.recommend;
- a second Task Register/DAG, Role registry, milestone store or accountability backlog;
- dynamic tools, arbitrary SQL/query handlers or caller-selected packet type for a general request;
- a selector reservation, lease, timer, queue, scheduler, worker, broker, daemon or retry controller;
- heartbeat timeout or automatic stale-holder takeover;
- converting a Role packet into a hidden Task;
- adopting the RKB pilot's role names, heartbeat cadence, interval, status vocabulary or rotation rule;
- claiming implementation, test, PostgreSQL, Kaggle, deployment, recovery or ChatGPT connection acceptance from this architecture document.

GM-0554 is accepted only when the normative sequence/decision tables, fixed response union, packet distinctions, dependency routing, Role-only durability boundary, security/provenance/fault/continuity cases, compatibility crosswalk, independent review and complete canonical readback are all satisfied. This artifact alone does not implement action.next or the Role-only mutation path.

## 13. Source pins

The following sources were read from canonical main at d53673c81626af06f63ff487f3f38c04fb520edd unless a source-specific accepted checkpoint is shown:

| Source | Blob / checkpoint | Contract used |
|---|---|---|
| docs/goal-memory-coordination-mcp-2026-12-27.md | blob 20f558395abaa09b1f0fa3f91c4c4fb73bd9ddea | §10.5 owner requirement; existing Goal/Role/Task boundaries |
| docs/research/role-vs-task-action-selection-analysis.md | blob ab9e7b1e16225d0def3bea058dc48032e8cf1362 | GM-0553 source analysis and rejected alternatives |
| docs/design/mcp-bootstrap-contract.md | blob c868d94da7c98ce1e0a4a07410bd4492d9f854f6 | goal.review, task.next and task.continuation_context boundaries |
| docs/design/task-lifecycle-contract.md | blob 95b0331927b61efd01898751953bbad8ed2b2e3b | Task status/readiness, DAG, start, checkpoint, resume and recovery |
| docs/design/role-attempt-checkpoint-mapping.md | blob 7ec9b4293051381a02e2dbe38a63212cfd21bfd9 | Current claim/attempt/checkpoint/domain_events/worktree mapping and Role-only gap |
| docs/design/control-tool-contract.md | blob e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 | Fixed typed write envelope, authority, idempotency and separate Task start/closeout |
| docs/design/goal-milestone-and-run-coverage-contract.md | blob bbb88ab72521f9357d95dcb447f42329a2b048ab | Outcome-first Goal applicability, forward value and backward prerequisites |
| docs/design/role-suitability-and-coverage-contract.md | blob a20adcb46292693ebbe568b9e2d2b6e4ea42b5f1 | role.recommend(task_id), charter/fit/availability/claim distinctions |
| docs/design/closed-loop-goal-execution-contract.md | blob a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | Task liveness, Goal review, blocker unblocking and continuity |
| src/goal_memory_mcp/runtime.py | blob 0468698095d2ee5ffc23864b26e73461c5c6bc4b | Current executable registry is goal.bootstrap only |
| tests/test_mcp_server.py | blob 266b23a0e8ccd44ddad2eac0cf709ab6686c7710 | Exact fixed registry assertion |
| docs/IMPLEMENTATION_TASK_REGISTER.md | blob a400d856a31303ba468450b6a5850997e0f33073 | Current task owners, statuses and dependency graph |

The two owner-supplied RKB transcript identities and their previously reviewed synthesis are recorded in Worklog Entry 0114 and GM-0553. The original transcript bytes were not re-read in this task; no new line-level transcript attribution is claimed. Goal Memory's accepted contracts govern the design. RKB contributes only the transferable failure patterns already traced by GM-0553.

No code, migration or production runtime changed in GM-0554. No unit test or live PG/Kaggle/deployment operation applies to this document-only architecture task. The next implementation work is registered only after this design has passed independent review and canonical acceptance.

# Role suitability, recommendation and coverage contract — GM-0532

| Field | Value |
|---|---|
| Task | GM-0532 / revision 1 |
| Status | Accepted architecture contract; implementation and live behavior are not implied |
| Date | 2026-12-29 |
| Canonical source baseline | `onedayonemasterpiece/goal-memory-mcp`, `main` at `4d49df4ac778eb4f5d2155c85f42e723e4a39bfe` |
| Output | This document; implementation follow-up GM-0540 |

## Decision

Implement role suitability as a **read-only advisory projection over existing Goal, Task, role-claim, attempt/checkpoint, worktree and provider state**. The fixed logical operation is `role.recommend(task_id)`. It recommends an already-defined role/accountability and explains the evidence, current holder, coverage and safe next action. It neither selects an agent identity nor assigns, claims, starts, grants or reassigns anything.

The model has separate dimensions that must not be collapsed:

1. **Suitability:** does an existing role's current charter/accountability and evidenced capabilities match the Task's actual needs?
2. **Ownership/continuity:** is there a current role claim or a resumable Task attempt that already owns this work?
3. **Availability:** do authoritative workload, resource and native-operation receipts show that a new start is safe?
4. **Coverage:** which Task-relevant accountabilities have current owned work and evidence, are at risk, are uncovered, or cannot be assessed?
5. **Authority:** is the requested action permitted to an executor, or does it require an owner decision?

A role can be suitable but busy. A missing heartbeat can make holder availability unknown, but cannot make a claim free. A Task can have no suitable role even when other roles are available. An owner-only action is an authority gap, not an invitation to invent a new role.

This is a projection over existing canonical records—not a Role Registry, capability registry, queue, scheduler, lease manager, worker, or new persistence store.

## 1. Evidence inputs and provenance

The server takes only the exact `task_id`; caller-supplied actor, principal, role, holder, claim status, capability assertion or availability flag is not trusted. Authentication and project/Goal scope are derived from the existing verified MCP principal and authorization path.

Read the following from the current canonical sources, preserving exact IDs, revisions and timestamps:

- **Task and Goal:** current Task revision, persisted status and computed all-of readiness; work type; statement/purpose; scope/non-goals; expected deliverable and acceptance criteria; linked component/workstream refs; Goal outcome/criteria and current owner MUST/SHOULD/MAY instructions.
- **Capability basis:** explicit capability requirements when they are already recorded on the Task or referenced component contract. Otherwise derive only a bounded, inspectable basis from the Task's work type, scope, deliverable, acceptance criteria and component refs. Mark inferred needs as inferred. If those fields do not support a reliable requirement, return UNKNOWN rather than fabricate a taxonomy or a required-capability field.
- **Role definitions:** the current project/Goal's existing role IDs and immutable charter/accountability revisions. A role label or historical memory entry is not a charter.
- **Ownership and continuation:** the current revision-guarded `role_claims` record; relevant Task attempts and durable checkpoints; exact HANDOFF/RELINQUISH/TAKEOVER events; native Launcher/provider job and operation receipts. The native provider/Launcher remains authoritative for its own operation status.
- **Execution feasibility:** existing active Tasks of each role, declared resource/admission permits and exact preferred-worktree binding/readback. A path string alone is not proof that the current host can open the worktree.
- **Activity evidence:** the latest substantive task/attempt/checkpoint contribution and any meaningful heartbeat evidence. Message count, prompt count, polling, bootstrap and heartbeat alone are not work completed.

Every material observation in the response includes its source reference, source revision/claim revision and observed time where available. Freshness follows an existing explicit Goal/owner cadence or source contract. Do not invent a universal heartbeat timeout, recency window or workload capacity.

If a required source is missing, stale or inaccessible, preserve the gap as UNKNOWN. A partial snapshot must not be rendered as a corpus-wide absence, a free claim, or proof of executor unavailability.

## 2. Suitability and selection policy

Evaluate hard constraints before preferences.

1. **Scope and readiness.** The exact Task must belong to the authenticated project/Goal scope. Re-read its current revision, dependencies, owner requirements and readiness. If it is not READY, return `TASK_NOT_READY` with exact blockers; role recommendation cannot bypass dependencies or owner requirements.
2. **Authority.** If the requested operation is owner-only, return `OWNER_DECISION_REQUIRED` with one exact decision/action and its scope. Do not route it to a role or silently elevate a role's permission.
3. **Charter and capability fit.** Compare required work and acceptance evidence with existing charter/accountability and capability evidence. A strong fit must be supported by both; a generic role name, available runtime or familiarity with a technology is not sufficient. A partial fit is explicitly qualified and may identify a prerequisite or independent reviewer.
4. **Continuity before reassignment.** If the same Task has a valid resumable attempt/checkpoint under an existing role claim, recommend that continuation before opening another writer. Do not create a second holder to make a task appear more available.
5. **Holder and capacity.** Report the existing holder and claim revision. If the role is suitable but held, recommend continuation by that holder; show independent READY Tasks the holder can work on where available. Do not interpret an elapsed interval, missed heartbeat, closed window or absent final message as proof that the claim is free. Reclaim or transfer only through the existing revision-guarded claim/handoff operation after authoritative reconciliation.
6. **Worktree and resource constraints.** Use the existing role-to-worktree binding and current addressability/readback. Dirty or untracked state is not itself a reason to replace a workspace. An unavailable or ambiguous worktree/resource makes start feasibility UNKNOWN or blocked; it does not justify silently creating another checkout or a new permit/lock service.
7. **Coverage and tie-breaks.** Show only accountabilities relevant to this Task/Goal. Prefer a demonstrably under-covered responsibility only after charter fit, hard capability, authority, continuation and safe availability are satisfied. Do not use a hidden weighted score. Stable current priority and readiness rules remain authoritative; reprioritization requires changed evidence and a revisioned rationale.

The recommendation is advisory. The actual owner of work is established only by the existing atomic `task.start` / revision-guarded role-claim operation. `task.next` remains a separate read-only operation that selects eligible READY work; it does not claim, reserve, start or launch. Neither recommendation output is authorization.

## 3. Coverage and rotation semantics

Coverage is qualitative and evidence-backed, not an agent activity score. For each relevant existing accountability, return one of:

- `covered`: a current Task/attempt is explicitly owned and has current, relevant evidence or the responsibility's required result is accepted;
- `at_risk`: owned work exists, but it is blocked, stale, lacks a next executable step, or its evidence/continuation needs reconciliation;
- `uncovered`: the Goal/Task requires the responsibility and no current owned work/evidence covers it;
- `unknown`: the relevant Task, claim, source or execution state cannot be verified.

A role being active does not mean every responsibility in its charter is covered. A recently active role is not automatically more suitable than the role with the correct charter. Recent substantive contributions can inform coverage and continuity; raw counts of messages, heartbeats, windows or completed Tasks cannot substitute for capability or outcome evidence.

Rotation is a tie-break, not a hard gate. Apply a recent-window rule only if that rule is explicitly part of the current Goal/owner policy. In particular, the RKB-comments pilot's least-covered-among-the-last-three-window-starts rule and its approximately five-minute heartbeat/takeover convention are pilot-specific; they are not defaults for other Goals. Without an explicit rule, use current coverage evidence and explain the choice without inventing a cadence.

Role definitions remain independent rotating accountabilities. The four RKB pilot roles—Global Driver, PG Steward, FIOO and FQO—retain their accepted non-substitutable charters; they are examples, not mandatory roles for every project. Goal-level prioritization belongs to an existing accountability selected for that Goal. Solution Architect/Decomposer, Verifier/Reviewer and other responsibilities may be combined with an existing role where appropriate, but are not automatically permanent fifth roles. Technology/provider versions belong in execution recipes and component capabilities, not in role identity.

## 4. Fixed response contract

`role.recommend(task_id)` returns one bounded structured response:

```json
{
  "task": {"task_id": "exact-id", "revision": 7, "readiness": "READY"},
  "decision": "RECOMMEND",
  "suggested_role": {
    "role_id": "existing-role-id",
    "charter_revision": 2,
    "fit": "strong",
    "rationale": ["task acceptance requires ...", "charter owns ..."],
    "evidence_refs": ["exact-source-ref"],
    "confidence": "high"
  },
  "current_holder": {
    "principal_ref": "server-derived-ref",
    "claim_revision": 12,
    "task_id": "exact-id",
    "holder_state": "active",
    "last_substantive_evidence": "exact-event-ref"
  },
  "availability": "busy",
  "coverage": [
    {"accountability": "existing-charter-item", "state": "covered", "evidence_refs": ["exact-ref"]}
  ],
  "alternatives": {
    "suitable_existing_role_ids": [],
    "independent_ready_task_ids": ["exact-task-id"]
  },
  "unknowns": [],
  "next_action": "continue_with_current_holder"
}
```

The example is illustrative, not live data. The fixed `decision` values are:

- `RECOMMEND` — an existing role is suitable; availability is separately stated as `available`, `busy` or `unknown`.
- `RESUME` — the exact Task has a durable resumable continuation under the existing role/claim.
- `NO_SUITABLE_EXECUTOR` — no existing role has evidence-backed fit for the required capabilities/accountability.
- `OWNER_DECISION_REQUIRED` — only the owner can authorize the requested action or resolve an explicit charter/authority boundary.
- `TASK_NOT_READY` — the Task is blocked or otherwise not currently eligible.
- `UNKNOWN` — a critical input/source is unavailable, so the system cannot safely decide.

For `NO_SUITABLE_EXECUTOR`, return the same Task identity/revision plus: `code: "NO_SUITABLE_EXECUTOR"`; an empty `suggested_role`; the exact known `missing_capabilities` (or an explicit UNKNOWN marker); the relevant existing roles examined with their evidence-backed exclusion reasons; relevant `uncovered_accountabilities`; safe independent READY Task IDs; and source/freshness UNKNOWNs. Do not return a newly invented role ID or a guessed replacement holder.

For `OWNER_DECISION_REQUIRED`, return exactly one `owner_action` containing the requested decision, affected scope, why no existing role has authority, and the authoritative owner requirement/decision refs. This read-only tool does not create or accept a proposal/decision and does not send an owner notification. The existing proposal and owner-decision operations remain authoritative.

Confidence is categorical and evidence-based: `high` requires a current charter, explicit capability match and fresh authoritative Task/claim/worktree state; `medium` may rely on a clearly labelled partial or inferred capability match; `low` means material supporting evidence is stale or weak; `unknown` means a critical input is unavailable. Never emit a numeric suitability score or conceal missing evidence in a confidence label.

## 5. Required scenarios

| Scenario | Expected result | Prohibited behavior |
|---|---|---|
| One existing role strongly matches a READY Task and is unclaimed | `RECOMMEND`, strong fit, exact charter/capability evidence, available state | Claiming or starting automatically |
| Suitable role already has a current holder | `RECOMMEND` with holder, claim revision and `availability=busy`; show independent READY work if present | Second holder, silent takeover, or treating heartbeat age as claim expiry |
| Same Task has a resumable attempt/checkpoint and valid claim | `RESUME` with exact attempt/checkpoint/claim/worktree refs | New attempt, new worktree or replay of accepted units |
| No existing role satisfies a required capability | Deterministic `NO_SUITABLE_EXECUTOR` payload with examined roles, missing capability, uncovered responsibility and safe next step | Random role assignment, new role/registry, or pretending a partial fit is strong |
| Action requires owner permission | `OWNER_DECISION_REQUIRED` with one precise owner action and source refs | Giving a role extra authority, turning a proposal into an accepted decision, or looping agents between roles |

A separate negative case verifies that stale/missing heartbeat with a non-terminal native attempt returns holder state UNKNOWN and does not release the claim. Another verifies that an unavailable source/worktree is surfaced as UNKNOWN rather than `NO_SUITABLE_EXECUTOR`.

## 6. API, security and implementation boundaries

- Implement one fixed read-only MCP tool; no dynamic handler names, caller-selected roles or arbitrary capability query language.
- Reuse the current Goal/Task projection, immutable role charter references, `role_claims`, attempts/checkpoints, `domain_events` read receipts where already applicable, and existing worktree/Launcher/provider readers. Do not create duplicate state or a role/capability registry.
- Apply authenticated principal and project/Goal authorization before returning task existence, role/holder identity, coverage snippets or alternative Task IDs. Use the same non-disclosure behavior as existing scoped reads.
- Do not expose secrets, raw provider exceptions or unauthorized project/role data. An unavailable or malformed source returns a sanitized error/UNKNOWN with the exact source boundary.
- Do not mutate Task revisions, role claims, owner requirements, worktree bindings, proposals, decisions or provider operations. A later `task.start` re-reads current state and enforces the existing revision/CAS/claim guards; the recommendation is never a reservation.
- Do not add a role lease, heartbeat service, timeout policy, scheduler, background recommender, new database/table, parallel task queue or second authorization path.

## 7. Crosswalk and acceptance

| Existing task/contract | Responsibility after this decision |
|---|---|
| GM-0210 / `role-attempt-checkpoint-mapping.md` | Authoritative claim, attempt, checkpoint and worktree-binding record boundaries |
| GM-0404 | Implement revision-guarded claim/attempt operations; no automatic role assignment |
| GM-0413 | Implement `task.next` readiness/selection and deterministic `NO_SUITABLE_EXECUTOR` when no eligible role/capability exists; consume this policy without claiming |
| GM-0501 | Add deterministic advisory recommendation, owner-only, busy-holder, resumable and no-suitable-executor contract/regression cases |
| GM-0505 | Verify recurring-window continuation uses authoritative claims and does not turn recommendation into dispatch |
| GM-0016 / GM-0507 | Authentication, scope, disclosure and stale-writer/security integration boundaries |

**New implementation follow-up: GM-0540.** The current register has role-claim/attempt work (GM-0404), Task readiness/selection (GM-0413) and broad contract tests (GM-0501), but none owns the separate fixed `role.recommend` MCP read tool and response assembly. GM-0540 owns that bounded implementation; GM-0501 already owns its focused test cases, so no duplicate test task is created.

Acceptance of this document means only that the policy and interface are specified. The repository currently has no implemented `role.recommend` handler and no live role/holder/coverage projection was exercised in this analysis. GM-0540 and the linked runtime/security tests remain open; real PostgreSQL, Launcher/provider, deployment and Kaggle acceptance are not implied.

## Source pins inspected

All repository references below were read from canonical `main` at `4d49df4ac778eb4f5d2155c85f42e723e4a39bfe`:

- `docs/goal-memory-coordination-mcp-2026-12-27.md`, blob `cfd82060209497f050b22bedf62bf36e1e7ac55d`: §3 role accountability table; §§10.1–10.2 role recommendation, claim and worktree separation; §45 prioritization policy; §52 accountability mapping and independent verifier boundary.
- `docs/goal-lifecycle-modeling-2026-12-27.md`, blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261`: G41 (no suitable role) and G119 (role/capability/authority gap) scenarios.
- `docs/design/task-lifecycle-contract.md`, blob `9744a32221f6c7515fce9293db6b2428b0fc4256`: read-only `task.next`, readiness and revision-guarded claim/start.
- `docs/design/control-tool-contract.md`, blob `8e088ef86f54f1db7974aa7643eda65542b0e634686d9d93b1477774967152d5`: read-only selection and separation of role claim from advisory state.
- `docs/design/role-attempt-checkpoint-mapping.md`, blob `7ec9b4293051381a02e2dbe38a63212cfd21bfd9`: role claim, attempt, checkpoint, domain-event and worktree binding invariants.
- `docs/IMPLEMENTATION_TASK_REGISTER.md`, blob `1e34af64a744731660e63ae260d87e8971597d7c`: GM-0404, GM-0413, GM-0501, GM-0505 and GM-0532 task scope/dependencies.

No code or schema changed, so no code test applies. Structural review covers the five required scenarios, fixed response fields, read-only/authorization boundary, confidence/UNKNOWN rules, coverage semantics and existing-task crosswalk. No live Goal Memory MCP, PG, Launcher, Kaggle, claim or deployment call was made.

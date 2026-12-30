# GM-0553 — Request-level Role-versus-Task action-selection analysis

| Field | Value |
|---|---|
| Task | GM-0553 / r1 / P0 / [ANALYSIS] |
| Result | Accepted for the bounded source-analysis deliverable only |
| Date | 2026-12-30 |
| Canonical repository | onedayonemasterpiece/goal-memory-mcp |
| Source checkpoint | main at 2de6b3fd2d44913516cded1bf5a94d37b0853bad |
| Owner requirement | docs/goal-memory-coordination-mcp-2026-12-27.md §10.5 |
| Follow-on architecture | GM-0554 — READY after this closeout; architecture itself remains unaccepted |
| Scope | Decide the smallest evidence-backed integration point for one request-level choice: Role work packet or Task work packet |

## 1. Finding

**Goal Memory needs one request-level decision boundary that returns exactly one work-packet kind: Role or Task.** This is a product requirement, not a claim that a selector already exists. The current source code does not implement that decision: the MCP server registers only goal.bootstrap. The accepted contracts describe its inputs and component behaviors separately, but none owns the final Role-versus-Task choice.

The smallest coherent architecture candidate for GM-0554 is one fixed, authenticated, read-only action-selection operation (or the equivalent existing consumer path if its actual contract is proven). It composes existing Goal review, outcome decomposition, Task DAG/readiness, role charter and claim evidence. It must not become a second task selector, Role registry, dispatch queue, scheduler, lease or worker. The API name and final typed schema remain deliberately undecided here.

The decision rules are:

1. An explicit Task or Task-attempt continuation always stays on that exact Task/revision/attempt. Do not replace it with a Role packet or another READY Task.
2. For a general “what should I do next?” request, choose a Task packet when the next useful unit is a bounded deliverable in the canonical Task DAG. Preserve its forward link to the Goal criterion/capability and trace backward to the nearest necessary unresolved prerequisite.
3. Choose a Role packet only when the useful contribution is Goal-level accountability work that is not already the bounded deliverable represented by an appropriate Task. Require an existing role charter and a concrete, verifiable contribution—not a census, rotation, heartbeat check, repeated blocker report or handoff-only action.
4. role.recommend(task_id) is a later advisory selection of an existing accountable Role for an already selected Task. It is not the request-level Role-versus-Task dispatcher.
5. Packet selection is not a claim, attempt start, Launcher dispatch, owner decision or evidence of progress. Existing mutation, claim, attempt and provider-receipt authorities remain separate.

## 2. Source set and provenance

The analysis uses the following canonical source pins. “Designed” below means an accepted contract describes behavior; it does not mean the behavior is coded or live.

| Source | Exact pin | Relevant evidence |
|---|---|---|
| Goal Memory current main | commit 2de6b3fd2d44913516cded1bf5a94d37b0853bad | Current repository checkpoint used for this analysis. |
| Owner requirement | docs/goal-memory-coordination-mcp-2026-12-27.md, blob 20f558395abaa09b1f0fa3f91c4c4fb73bd9ddea, §10.5 | Requires MCP itself to choose one Role or Task packet; preserves explicit Task identity and forbids task-only ROLE REVIEW. |
| GM-0103 bootstrap/read contract | docs/design/mcp-bootstrap-contract.md, blob c868d94da7c98ce1e0a4a07410bd4492d9f854f6 | Defines goal.review, task.next and task.continuation_context as separate read projections. task.next returns only Task candidates and is read-only. |
| GM-0105 lifecycle contract | docs/design/task-lifecycle-contract.md, blob 95b0331927b61efd01898751953bbad8ed2b2e3b | Defines canonical Task identity/status, project-wide all-of DAG, continuation, evidence and next-safe-action semantics. |
| GM-0210 record mapping | docs/design/role-attempt-checkpoint-mapping.md, blob 7ec9b4293051381a02e2dbe38a63212cfd21bfd9 | Maps Task, role_claims, attempts, checkpoints and domain_events; task.start owns the guarded Task-claim/attempt transaction. |
| GM-0112 control tools | docs/design/control-tool-contract.md, blob e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 | Existing fixed Goal/Task mutation surface; task.next remains read-only; task.start/claim and owner decision are separate. |
| GM-0530 outcome-first decomposition | docs/design/goal-milestone-and-run-coverage-contract.md, blob bbb88ab72521f9357d95dcb447f42329a2b048ab | Supplies criterion/capability value ordering and the nearest necessary prerequisite while preserving parallel Task DAG branches. |
| GM-0532 role suitability | docs/design/role-suitability-and-coverage-contract.md, blob a20adcb46292693ebbe568b9e2d2b6e4ea42b5f1 | Defines role.recommend(task_id) as a read-only advisory projection after Task selection; preserves charter, claim, fit, availability and UNKNOWN distinctions. |
| GM-0551 closed-loop execution | docs/design/closed-loop-goal-execution-contract.md, blob a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | Defines nonterminal Task liveness, outcome review and proactive blocker unblocking; explicitly does not claim these tools/behaviors are implemented. |
| MCP runtime | src/goal_memory_mcp/runtime.py, blob 0468698095d2ee5ffc23864b26e73461c5c6bc4b | _REGISTERED_TOOL_NAMES is exactly ("goal.bootstrap",); the only registered domain tool is goal.bootstrap. |
| MCP server contract test | tests/test_mcp_server.py, blob 266b23a0e8ccd44ddad2eac0cf709ab6686c7710 | test_fixed_registry_and_bootstrap_call_use_injected_adapters asserts tools/list == ["goal.bootstrap"]. |
| Current task register | docs/IMPLEMENTATION_TASK_REGISTER.md, blob 67e233e6113507764b1520c25782111a34b7acd6 | GM-0401/0402/0404/0413/0540 and GM-0501/0505/0518 are the existing implementation/verification touchpoints; GM-0554 owns the architecture decision. |

### Owner-supplied RKB evidence

Two transcripts were supplied and reviewed in the preceding canonical Worklog Entry 0114. That entry records the exact source identities:

- Вставленный текст.txt — 281 lines; SHA-256 1e6b7c3f9427026a55ee002ff770ce5de0954891430206127a623e5115310e48.
- Вставленный текст (2).txt — 173 lines; SHA-256 0d4ad2ea2cf4c1b5e45da0bbbf12b527090d02daa046108e21f9105a53b78673.

The original transcript bytes were not available in the current conversation file surface and a Library lookup by both exact hashes returned no match during this window. Accordingly, the transcript findings below are attributed to the prior reviewed synthesis in Worklog Entry 0114, not represented as a fresh line-by-line re-read or direct quotations. That source synthesis records the shared operating lessons; it does not preserve per-file line attribution.

## 3. What the existing contracts already decide

There is no normative conflict among the accepted contracts once their separate responsibilities are kept distinct:

- goal.review describes Goal outcome, criterion coverage, plan applicability/freshness, blockers and evidence gaps. It does not choose an executor packet, claim work or dispatch.
- task.next is a read-only Task selector. It can select at most one currently eligible Task candidate and expose current dependency/readiness evidence. It cannot return a Role packet or start the Task.
- task.continuation_context resumes one exact Task/attempt and must not silently switch identity.
- role.recommend(task_id) evaluates whether an existing Role/accountability fits a Task, including continuity, suitability, availability, authority and relevant coverage. It is not a generic action selector.
- task.start and the existing revision-guarded role-claim operation establish execution ownership and create the Task attempt. A recommendation or packet is not a claim.
- GM-0530 orders Task work through Goal criteria/capabilities and necessary prerequisites; the project-wide Task DAG remains the only executable dependency graph.
- GM-0551 requires each nonterminal Task projection to expose its exact reason, responsible boundary and next safe action. UNKNOWN is evidence state, not another Task status.

The owner requirement adds one missing composition rule above those existing operations: a generic action request must select exactly one packet kind. It does not supersede their authority boundaries.

## 4. Transcript-derived failure patterns and required behavior

The accepted Entry 0114 synthesis of the two RKB transcripts exposes these concrete failure patterns. Goal Memory should learn the general rule, not copy the RKB deployment's role labels or cadence.

| Failure pattern | Why it is unproductive or unsafe | Required Goal Memory behavior |
|---|---|---|
| A Task-focused executor is diverted into reviewing role coverage, holders, rotation or heartbeat instead of its assigned deliverable. | The work packet changes type mid-execution; the Task’s acceptance and dependency path are abandoned for administrative activity. | An explicit Task continuation remains Task-only. Do not inject a role census/rotation duty into a Task packet. |
| A Role-level window repeats a known blocker, status observation, relinquish or handoff without new evidence, an alternative route or a concrete contribution. | Window activity is mistaken for work; no independently verifiable outcome advances. | A Role packet must name substantive bounded work and its expected contribution. A known blocker alone is not a reason to issue another Role packet. |
| A downstream Task is OPEN because an upstream prerequisite is unsatisfied, while an unrelated Task is READY. | Blindly taking any READY Task loses the causal path to the intended Goal outcome and can starve the blocked branch. | Trace the requested/value-critical Task backward through the existing DAG and choose its nearest necessary prerequisite; retain unrelated independent branches as runnable, but do not substitute one merely because it is READY. |
| The role recommendation is treated as if it answers whether the next action should be Role work or Task work. | It assumes a Task has already been selected and collapses recommendation, accountability and packet selection. | Decide packet type first. Call role.recommend(task_id) only when a selected Task needs advisory role-fit evidence. |

The pilot-specific RKB roles, its timing/heartbeat conventions, DRAFT state and its tactical two-goal layout are not Goal Memory requirements and must not be copied.

## 5. Request-level decision table

This is the recommended analysis-level policy for GM-0554 to formalize. The exact public schema and operation name remain an architecture decision.

| Request and current evidence | Selected packet | Required handling |
|---|---|---|
| Explicit Task ID, or an exact resumable Task/attempt supplied by the caller | Task | Preserve Task ID, revision and attempt/checkpoint identity. Reconcile ambiguous provider operations by their original IDs. Never switch to Role or another Task. |
| General request; the Goal’s nearest incomplete capability/criterion has an existing bounded Task whose prerequisites are satisfied | Task | Return that one Task packet with its forward Goal/criterion contribution and exact current readiness basis. |
| General request; the value-critical downstream Task is not READY, but a necessary upstream/root prerequisite exists | Task | Return the nearest necessary prerequisite Task, with the downstream link and exact blocker. Do not label the branch unexecutable or jump to unrelated READY work. |
| General request; a required prerequisite has no canonical Task yet | Task | Create/register only through the existing authorized Task create/closeout flow, as one linked bounded prerequisite. The selector itself must not write or invent an untracked work item. |
| General request; useful work is an integral Goal-level accountability contribution not already represented by a suitable bounded Task, and an existing charter supports it | Role | Return one Role work packet with the exact charter revision, Goal/criterion contribution, bounded action and verifiable output. Do not run a census or create/assign a Role. |
| A selected Task exists but needs a suitable responsible Role | Task remains selected | Invoke role.recommend(task_id) as a separate advisory projection; retain the Task packet and do not conflate recommendation with ownership. |
| Critical Goal/DAG/charter/claim/source evidence is missing, stale or inaccessible | No inferred replacement | Return the existing UNKNOWN/error semantics with the missing source, last observation and next safe probe. Do not fabricate a Role, Task, free claim or empty success. |
| The only next step requires owner authority | Existing owner-decision path | Expose the exact owner decision and affected scope; do not route the action to a Role or silently elevate permissions. |

### Task packet minimum

The packet must preserve one canonical Task ID and exact revision; owning Goal and supporting Goal/criterion references; deliverable and acceptance; dependency path and readiness snapshot; explicit blocked prerequisites; latest durable checkpoint and current attempt/claim/operation refs where a continuation exists; provenance and freshness; one next safe work unit. It is a read projection, not a claim or start.

### Role packet minimum

The packet must identify an already-existing Role and exact charter/accountability revision; the Goal outcome and mandatory criterion/capability it advances; why a bounded existing Task is not the better unit; a specific, bounded substantive action; expected contribution/artifact and how it can be verified; relevant current claim/availability/authority evidence and UNKNOWNs; one next safe action. It must not invent a permanent fifth Role, Role registry, agent identity, permission or claim.

A Role packet must have an explicit evidence/progress boundary. The current GM-0210 mapping ties attempts/checkpoints/role_claims primarily to Task/write-target ownership. It does not yet prove how independent Role-level work is durably claimed, resumed and checkpointed without manufacturing a Task or adding a parallel execution store. GM-0554 must explicitly map Role packet progress to an already accepted canonical mechanism—or identify the minimal required extension and register its implementation only after design acceptance. It must not assume that a prompt or ephemeral response is durable progress.

## 6. Dependency routing: backward necessity plus forward value

The Task branch should compose existing accepted semantics, not implement a second DAG:

1. Start from the current authorized Goal revision, mandatory criteria/guardrails and latest authoritative outcome observation.
2. If milestones apply, use the accepted Goal decomposition to identify the nearest incomplete value/capability/run boundary. Otherwise use the Goal criteria directly.
3. Find the existing Task(s) linked to that criterion/capability and inspect their current revision, persisted status, dependencies, required inputs and acceptance evidence.
4. If the intended Task is not executable, traverse the existing project-wide all-of DAG backward. Select the nearest unsatisfied necessary prerequisite that has a safe, bounded next action. If no such Task exists, register one through the existing Task write path; do not fabricate an unregistered packet.
5. Make the forward link explicit: explain which downstream Task, capability and Goal criterion this prerequisite unblocks.
6. Keep other independent branches runnable. A blocked prerequisite on one branch is not grounds to suppress all other Goal work, but an unrelated READY Task is not a substitute for the selected value-critical path.
7. Deep-read the selected Task and only the relevant dependency path. Use canonical register/summary projections for broad scanning; do not load every nonterminal Task packet on every request.

Persisted Task status and computed readiness remain distinct. A Task marked READY is not demoted solely because an executor/Role is unavailable; suitability, claim, target/resource feasibility and UNKNOWN remain separate selection facts.

## 7. Recommended integration point and alternatives for GM-0554

**Recommended seam:** one fixed request-level action-selection boundary above the existing Goal/Task/Role read projections. Internally it should compose the authoritative Goal review/decomposition, task.next/DAG and existing Role charter/claim evidence under one authorized coherent snapshot, then return exactly one typed Role or Task packet. Keep the existing specialized operations intact for callers explicitly asking for Goal review, Task selection/continuation or Task-to-Role recommendation.

This is the smallest semantic boundary because no current operation owns the generic request decision:

- Reinterpreting task.next as a Role-or-Task union would violate GM-0103/0105: task.next is Task-only and read-only.
- Reinterpreting role.recommend(task_id) would violate GM-0532: it presupposes a selected Task and is advisory.
- Making goal.review decide/claim/dispatch work would violate its review-only contract.
- Adding a new dispatcher service, scheduler, Role registry, Task queue, lease, worker or second DAG has no demonstrated need; the one decision can be a fixed MCP operation and pure composition over existing domain services.
- Extending goal.bootstrap is an alternative only if GM-0554 proves that the existing bootstrap call is already the canonical general “what next?” request path for its clients. The current contract describes bootstrap as context assembly, not action selection, so this is not established by source evidence.

GM-0554 should choose the thinnest compatible public surface after checking actual consumers. This analysis does not pre-empt the final operation name, input schema or response union.

## 8. Implementation, test and live-evidence coverage

| Capability | Current evidence | Status |
|---|---|---|
| Owner requirement that MCP chooses Role or Task | Architecture §10.5, owner-approved change | ACCEPTED REQUIREMENT / designed |
| Goal outcome/criterion and milestone applicability | GM-0103 and GM-0530 contracts | DESIGNED; implementation not established here |
| Task readiness, continuation and dependency routing | GM-0105, GM-0413 acceptance scope, GM-0530 | DESIGNED; task.next implementation not found in the current executable MCP surface |
| Advisory Task-to-Role matching | GM-0532 contract and GM-0540 implementation task | DESIGNED; current runtime registration not found |
| Request-level Role-versus-Task decision | §10.5 plus this analysis | REQUIRED; no accepted architecture contract yet (GM-0554) |
| Executable MCP code | runtime.py registers only goal.bootstrap | NOT IMPLEMENTED for the selector |
| Local automated selector tests | test_mcp_server.py verifies the fixed registry contains only goal.bootstrap | NOT IMPLEMENTED; no selector contract/fault tests were found in the inspected suite |
| Real target PG, authorization, claims, Launcher, Kaggle or deployment behavior | No target receipts inspected or produced by this analysis | UNKNOWN / NOT TESTED |

Mocks/fakes were not run for this research task. The synthetic bootstrap test proves only its stated MCP shell boundary; it is not evidence for Role/Task selection. No real PostgreSQL, principal/membership, Task DAG, Launcher, Kaggle, BGE, deployed endpoint or ChatGPT connection operation was run.

## 9. Existing task ownership and follow-up disposition

No new GM task is required by this analysis. The material work has current owners:

| Existing Task | Required contribution to the eventual product |
|---|---|
| GM-0554 | Accept the single request-level Role-or-Task architecture; settle packet identity/provenance, API compatibility and durable Role progress/continuity boundary. |
| GM-0401 | Goal get/review implementation; consume current criterion, outcome and decomposition applicability/freshness. |
| GM-0402 | Canonical Task read/create/revise/closeout tools and durable revisioned packets. |
| GM-0404 | Existing revision-guarded role claim, Task attempt and checkpoint authority; stale-holder safeguards. |
| GM-0413 | Project-wide DAG readiness and Task-only task.next implementation; nearest necessary prerequisite and forward criterion link. |
| GM-0540 | Separate read-only role.recommend(task_id) projection for a Task already selected. |
| GM-0501 | Synthetic unit/contract/security regression tests, including exactly-one-packet, explicit Task continuation, no Task→ROLE REVIEW diversion, no idle Role packet, dependency backtracking and UNKNOWN behavior once GM-0554 defines the schema. |
| GM-0505 | Multi-window serial progress and identity continuity; prove Role/Task packet work is not accepted from window/dispatch counts alone. |
| GM-0518 | Unified evidence trace from Goal/criterion to Task or Role packet, revision/attempt/checkpoint, operation and required terminal/readback evidence. |

GM-0553 is accepted for its source-analysis result only. GM-0554 becomes the next READY architecture task after this closeout. Its acceptance should require a concrete disposition of the independent Role-progress issue above. Implementation/test children must be created only after GM-0554 is accepted, as its current register row already requires. No competing Task Register, role registry, selector service, queue, scheduler, timer or lease is justified.

## 10. Simplicity, scope and remaining UNKNOWNs

The current approved DevCoveer simplicity guidance was read from codex-devcoveer-mcp main commit 935af2f505f12467fd8335ea148e51d749c8e0df, skills/devserver-simplicity/SKILL.md, blob dbc6271eecf2ba12a261bdcf6f009424cc432412. Applied rule: prefer the smallest existing domain seam; every added state/tool/gate/retry/queue needs an observed uncovered failure and a distinguishing test. This was a documentation/research task, so no code change or code-test plan applies.

The following remain UNKNOWN rather than inferred:

- Whether a production Goal Memory database already contains the accepted Goal/Task/role-charter/claim records and coherent snapshot/query adapter required by this selector.
- How a Role-only work packet is durably claimed, resumed and checkpointed without representing it as a Task; GM-0554 must resolve this against the canonical record model.
- Whether clients have an existing general “next action” MCP request path beyond the described bootstrap/review/Task-specific tools; no such path was found in the inspected runtime.
- Exact deployed MCP client compatibility, target credentials/principal mapping, PostgreSQL transaction guarantees, Task DAG behavior, Launcher dispatch/readback, Kaggle ownership and deployment.
- Per-transcript line-level attribution, because the original supplied bytes were not retrievable in this window; the exact file identities and prior reviewed synthesis are retained in Entry 0114.

These UNKNOWNs do not block acceptance of this bounded source analysis. The implementation and target proofs remain assigned to the listed tasks. They are not represented as passed.

## 11. Closeout

- Artifact: this file, complete canonical-main readback required after publication.
- Code changes: none.
- Tests: no code test applies; source inventory and contract cross-check only.
- Task discovery: all actionable findings are covered by GM-0554, GM-0401/0402/0404/0413/0540 and GM-0501/0505/0518; no new task created.
- Next action: execute GM-0554, resolving one fixed action-selection contract and the durable Role-packet progress boundary before creating implementation/test children.
- Goal achievement: NOT COMPLETE. This analysis does not prove a running product, durable target state, live recovery, deployment or manual ChatGPT MCP connection.

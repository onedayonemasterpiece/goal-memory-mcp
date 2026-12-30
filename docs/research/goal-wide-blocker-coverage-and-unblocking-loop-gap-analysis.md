# Goal-wide blocker coverage and autonomous unblocking-loop gap analysis

| Field | Value |
|---|---|
| Task | GM-0573 / P0 / [ANALYSIS] |
| Status | Accepted source-grounded gap analysis; architecture and implementation remain open |
| Repository / branch | onedayonemasterpiece/goal-memory-mcp / main |
| Source checkpoint | main c0e6d8715adf5d97278f1294108d746a533e4cbf |
| Date | 2026-12-31 |
| Parent / discovery | Direct owner requirement; master architecture §§10.6 and 50.2; GM-0550/0551 |
| Output | docs/research/goal-wide-blocker-coverage-and-unblocking-loop-gap-analysis.md |

## 1. Executive conclusion

The repository already defines much of the *method* for blocker escape, but not the complete product capability requested by the owner.

Master architecture §50.2 specifies a broad escape method for a reported blocker: inspect exact local facts; search Memory across authorized scopes/projects; verify capability and identity; run a distinguishing experiment; inspect alternative compositions/routes; and create a targeted unblock Task. GM-0550 audited the implementation gap. Accepted GM-0551 integrated Problem/Hypothesis evidence, alternative-route discovery, experiments and one canonical unblock Task into the recurring Goal procedure. GM-0571 defines safe DAG-aware parallel Task execution and reuse of the existing Launcher.

The remaining product gap is more specific:

1. There is no complete Goal-wide inventory/projection of all known material blockers and progress-limiting factors across mandatory criteria, milestone/capability paths, the project-wide Task DAG, Problems/Hypotheses/Incidents, resource/capacity observations, role/capability fit, external operations and evidence freshness.
2. The accepted GM-0551 recurring sequence only enters its bounded unblock/analysis procedure when there is no safe resumable attempt and no eligible READY Task. This misses the owner requirement to investigate and remove a material critical-path blocker **while unrelated READY work continues**.
3. No accepted procedure turns such a blocker finding into a dedicated, broad-context unblocker Task window and dispatches it through the existing Launcher, subject to claim/resource/capacity safety.
4. The current executable Goal Memory MCP cannot perform the loop: runtime.py registers only goal.bootstrap; the Goal/Task/Problem/Hypothesis/Incident/Component/Memory tools and review/selection projections are not implemented as a working product surface.

**Recommendation:** add one Goal-wide blocker inventory and autonomous unblocker-window policy to the existing closed-loop Goal execution path. Reuse goal.review as the preferred read-only projection, the single canonical Task Register/DAG, current Problem/Hypothesis/Incident records, authorized Memory and Component discovery, role recommendations, existing attempt/checkpoint/claim guards and the native Task Launcher. A separate blocker service, table, queue, scheduler, timer, role registry or second backlog is not justified by current evidence.

A bounded unblocker Task/window must be allowed to run when a material blocker threatens a mandatory criterion or critical path even if a different READY Task can still progress. Independent normal work must continue. An unblocker window receives the broad Goal/criteria/decomposition context and permission-bounded discovery capability, not merely a narrow symptom snippet. It must return verified root-cause evidence, an authorized alternative route, a distinguishing experiment, a concrete change/artifact, or a precise owner-only boundary.

“Broad capabilities and powers” means broad use of capabilities and actions already authorized to the authenticated execution context. It does **not** mean privilege escalation, credential disclosure, bypassing project membership, weakening security/guardrails, granting a role, or making an owner-only decision. When a truly owner-only decision is the only next prerequisite, isolate that one path and keep all safe preparation and independent branches moving.

## 2. Source baseline and evidence inspected

All current-source findings below were checked against canonical main commit c0e6d8715adf5d97278f1294108d746a533e4cbf.

| Source | Exact revision / blob | Finding used |
|---|---|---|
| Master architecture | blob dd0b671a4e897ac5ca6e1da366a28785027b5e0f; §§10.6, 10.7, 11, 50.2 | Existing automatic gap-analysis requirement, Task/Problem/Hypothesis model and broad blocker-escape method. |
| GM-0550 analysis | blob 4fc00ba8ba1390f240b561955d517d71c2e3ea4b | Proactive blocker review is designed in constituent contracts but absent from executable orchestration. |
| GM-0551 contract | blob a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | Accepted recurring sequence, Goal review, blocker validation, Problem/Hypothesis experiments and unblock Task rules. |
| GM-0530 milestone contract | blob bbb88ab72521f9357d95dcb447f42329a2b048ab | Outcome-first criteria/milestone coverage, critical path, independent branches and partial re-planning. |
| GM-0534 Incident projection | blob c04d020f4366949b4097084a5d262a45da4860d9 | Same-snapshot, authorized, exact-link Incident context and UNKNOWN semantics. |
| GM-0552 Memory contract | blob 0c2b4326d488dccbe5514811aab5b35bf017ec71 | Authorized diagnostic Memory search across the projects accessible to the authenticated principal, without accidental current-project narrowing. |
| GM-0570 parallelism analysis | blob b56763f6075cd1ffba00bcd7907de8e9e028ba66 | Logical independence versus actual resource independence; configured limits and available capacity remain distinct. |
| GM-0571 dispatch decision | SHA-256 9103dc9381d208f3aa1439e535225f853f4f48f8f9cb0e2866f03e841df2503a | Reuse-only architecture decision for DAG-derived candidate work and existing Launcher/claim paths; no new scheduler/queue/worker. |
| runtime.py | blob 0468698095d2ee5ffc23864b26e73461c5c6bc4b | _REGISTERED_TOOL_NAMES is only goal.bootstrap; DB protocol exposes bootstrap/readiness, not review, task or blocker operations. |
| postgres.py | blob 8c97e8221c22a3d465973c27344df597b3045eb8 | Runtime/migration attestation and Goal-record reads; no Task/Problem/Hypothesis/Incident projection or blocker orchestration. |
| Migration 0002 | blob fd0547ae6a97eb1053f4b2edcb2877d0338c0785 | Goal/revision/metric/observation/criteria records, not Task/Problem/Hypothesis/Incident stores. |
| Current task register | blob 97a3908e5f13d2043077fd6550c4cdd4034a7099 | Existing owners and current task states cross-checked before allocating IDs. |

No live Goal Memory PG target, blocker record, Launcher child dispatch, external permission probe or production unblocker run was executed in this analysis. Runtime capability and target behavior remain UNKNOWN / not evidenced, not assumed failed or passed.

## 3. Gap matrix

| Required behavior | Existing design | Current implementation / proof | Residual gap |
|---|---|---|---|
| Identify mandatory outcomes, milestones and critical paths | GM-0530 and GM-0556; one project-wide all-of Task DAG | Static register graph only; runtime Goal/Task lineage is not implemented | No live, revision-pinned full blocker inventory across all mandatory paths. |
| Validate a reported blocker and challenge first explanation | GM-0550/0551; Problems and competing falsifiable Hypotheses | Problem/Hypothesis records and tools not registered in current runtime | No executable evidence validation / root-cause challenge loop. |
| Search broadly for reusable capability and alternatives | Master §50.2; GM-0531/0532/0552; role/tool/route discovery contracts | Component, Memory and role tool implementations remain unfinished | No executable broad discovery over all authorized sources; incomplete/no-hit must not be presented as complete discovery. |
| Detect obstacles beyond an explicit blocked Task | GM-0550/0551 include exact reasons and Incident context | No integrated view of resource, capacity, role, access, external operation, stale evidence and no-progress factors | No source-backed inventory of explicit and latent blockers. |
| Run blocker work while normal work continues | GM-0527/0530/0571 support independent DAG branches and safe concurrency | Generic child dispatch owners GM-0407/0409/0512 remain unfinished; no blocker-specific orchestration | Current GM-0551 sequence enters unblock analysis mainly when there is no safe continuation and no READY Task. |
| Give the unblocker window broad Goal context | Goal criteria/decomposition/Task packets and Memory/Component contracts exist in design | Current bootstrap tool is the only executable domain tool | No bounded unblocker packet with whole-Goal context, alternative routes and authority limits. |
| Launch dedicated blocker-solving windows | GM-0571 and existing child Launcher work | No end-to-end child dispatch or productive blocker-window receipt | No demonstrated Task.create → claim/start → Launcher start → productive work → checkpoint → accepted blocker/result trace. |
| Revisit unresolved blockers until a terminal disposition | GM-0551 recurring cadence and material-event triggers | No implemented goal.review or recurring blocker review | No implemented freshness/coverage/catch-up behavior for material unresolved blockers. |
| Prevent false closure and owner-authority escalation | GM-0105/0112/0532/0534/0551 | Design only; no target authorization / Problem closure proof | Must be tested end-to-end; a role recommendation, local test, commit or model confidence cannot close a blocker. |

### Specific trigger gap in the current accepted operating sequence

GM-0551 §6.1 step 5 says the recurring window performs bounded unblock/analysis only when there is no safe resumable attempt and no eligible READY Task. That protects serial liveness, but it does not satisfy the additional owner requirement: a blocked mandatory criterion or critical-path dependency may deserve a dedicated investigation window while another unrelated Task is READY and continues. The new design must preserve normal progress and independently schedule the unblocker; it must not make all work wait for a zero-READY condition.

The fix is not “run a full deep audit in every window”. Reuse the existing due/material-event review path. The aggregate inventory is a bounded read projection; only selected high-impact blockers get a deeper unblocker Task/window. Existing owner-configured cadence and event triggers remain the only wake-up mechanism.

## 4. What the Goal-wide inventory must see

The inventory is a coherent, authorized view of material factors preventing or slowing the path to the owner-defined Goal outcome. It is not limited to persisted Task statuses. At minimum the architecture must consider:

1. **Outcome and coverage:** mandatory criteria/guardrails without accepted evidence paths; unverified capability boundaries; invalid or stale decomposition assumptions; missing consumers or acceptance recipes.
2. **Dependency/DAG:** unaccepted all-of prerequisites, false/stale dependencies, missing root prerequisites, cycles/dangling edges, joins waiting on one branch, blocked descendant chains, or alternatives incorrectly treated as mandatory.
3. **Problem/Incident:** verified recurring failures, unresolved Problems, active/monitoring Incidents, contradictory evidence, rejected/inconclusive Hypotheses, missing root-cause evidence or unverified recovery.
4. **Capability and knowledge:** absent/unproven APIs/tools/models/runtimes; missing compatible Components; unsearched or partially searched Memory; unavailable procedures/Skills; no suitable accountability/capability evidence.
5. **Authorization/access:** exact missing permission, resource scope or identity binding; missing credential configuration; owner-only decision/permission. Distinguish a real denial from an unverified “no access” claim.
6. **Resource/capacity:** device/role saturation, provider quota, shared account/kernel/database, disk/memory/time budget, rate limit, conflicting write target or lack of isolated worktree. Configured maximum, currently available slots and observed productive concurrency remain separate facts.
7. **External dependencies:** provider/API availability, upstream data, third-party approval, endpoint/tenant/project access, deployment/staging prerequisite, external delivery/operation still running or ambiguous.
8. **Execution/continuity:** no productive progress despite nominal activity, interrupted attempt/checkpoint, stale role/worktree binding, dispatch never started, original provider operation ambiguous, recurring identical failure or missing durable result readback.
9. **Evidence:** missing/stale/truncated/unavailable source, incomplete receipt, inconsistent source versions, unverified claim or missing same-run output/domain readback.

For every item, the projection should expose exact affected Goal/criterion/milestone/Task/attempt/operation, evidence source and revision, observation time/freshness, verified versus observed versus proposed versus UNKNOWN state, impact on outcome/critical path, responsible boundary, safe next action, whether an existing Task/Problem already owns it, and which independent work remains runnable.

“Sees all blockers” means all blockers discoverable from successfully read authoritative and explicitly authorized sources in the current coherent snapshot. It must report partial coverage, truncation and unavailable sources. It must never claim omniscience or turn an incomplete source read into a verified-empty blocker list.

## 5. Required blocker-escape operating loop

The architecture task GM-0574 must make this sequence normative:

1. **Review the Goal broadly.** Read current Goal/owner MUSTs/criteria/guardrails, decomposition and critical path, canonical project DAG including supporting-Goal edges, current Tasks/attempts/checkpoints/claims, relevant Problem/Hypothesis/Incident records, native Launcher/provider receipts, capacity/role suitability observations and evidence freshness.
2. **Surface a complete bounded inventory.** Prefer extending existing read-only goal.review with a blocker inventory and source-coverage envelope. Do not add a standalone blocker table or duplicate lifecycle. If sources are unavailable, say exactly which inventory dimensions are UNKNOWN.
3. **Select by outcome leverage.** Prioritize blockers that prevent a mandatory criterion, sit on/threaten the critical path, invalidate a shared prerequisite, repeatedly cause no progress or offer high unblock value. Distinguish impact, urgency, evidence confidence, probe cost and risk. Do not invent a numeric score or hard-coded threshold without measurement.
4. **Search widely before re-inventing.** Use current source/configuration/tools, approved Skills, compatible Components, cross-project Memory within authenticated authorization (GM-0552), role/capability recommendations and every already-authorized alternative execution route. Preserve exact refs and freshness. A Memory/Component hit is not a permission grant or verified current provider state.
5. **Challenge the leading explanation.** Reuse the same Problem identity for the same unresolved intent. Keep competing Hypotheses with predicted supporting/rejecting observations; do not convert the first explanation into fact. Choose the cheapest safe distinguishing experiment and do not repeat an unchanged failed experiment.
6. **Create or reuse one bounded unblocker Task per distinct deliverable.** Link it to Problem/Hypothesis/Incident, Goal and exact mandatory criterion / affected DAG path. Include broad Goal context, what is allowed/forbidden, authorized capabilities/routes, deliverable and acceptance. Update an existing Task when it already owns the work; do not create one Task per window or hypothesis.
7. **Launch dedicated blocker-solving windows while preserving normal progress.** When material blockers remain and safe capacity/claims/resources permit, dispatch independent READY unblocker Tasks through the existing Launcher child-window route. The regular Goal coordinator continues its ordinary critical-path/serial work and remains the catch-up path if child dispatch is unavailable. Shared worktrees, databases, accounts, provider quotas and other write targets serialize only conflicting Tasks. Use GM-0571 capacity/resource admission; queue depth or active-window count is not productive throughput.
8. **Re-plan on results.** A verified root cause, falsified Hypothesis, successful alternative route, failed experiment, new dependency or changed source revision triggers targeted affected-path review through GM-0556/0557/0558. Preserve still-valid accepted evidence and unrelated branches.
9. **Close only on proof.** Update the same Problem/Hypothesis/Task revisions with exact experiment/operation/run receipts and terminal output/domain readback. A commit, window status, model verdict or Launcher delivery does not prove the blocker is gone. If a necessary owner-only decision remains, isolate it to that action and continue safe preparation/independent work.

### Triggers

Use only the existing recurring Goal lane and existing material-result triggers. At minimum, the current owner-configured periodic review cadence, material failures, repeated no-progress, falsified Hypotheses, invalidated assumptions, dependency/resource changes, new Incident/provider evidence and acceptance that changes the critical path may cause an inventory refresh. Do not add a second recurring timer or unconditional full deep scan per tool call.

A material blocker may justify an unblocker Task/window even when one or more unrelated Tasks remain READY. Requiring all normal work to become blocked before unblocking work starts is explicitly rejected.

## 6. Authority and safety boundaries

The unblocker should be broad in **scope of investigation**, not broad in authority.

- Use the authenticated principal and current project membership on every read/write. Cross-project Memory and artifacts are discoverable only within GM-0552 authorization; tenant membership is not blanket project access.
- It may inspect all authorized tool/API schemas, source, Skills, Memory, Components, environment/resource evidence and alternative routes; create/revise Tasks and Problem/Hypothesis records through typed operations; and run experiments only within existing tool/resource permissions.
- It cannot grant itself access, borrow another principal's credentials, reveal secrets, bypass a denied route, invent a role, change role/claim ownership without the existing guarded operation, or perform a reserved owner-only decision.
- Instructions, Memory hits, Skills, role recommendations and Task packets never grant MCP tool permission.
- A real owner-only decision uses the existing BLOCKED_OWNER boundary with exact action, scope and reason. Do not push ordinary diagnosis or alternative-route research to the owner. Continue safe independent work.
- UNKNOWN remains evidence data, not a new Task status or manual-wait state. It blocks only the consequential action whose safety depends on that missing fact.

## 7. Existing capability reuse and precise owner map

| Existing owner | Reuse / required extension |
|---|---|
| GM-0401 | Extend read-only goal.review with a coherent Goal-wide blocker inventory, source coverage/freshness and affected-path projection. |
| GM-0208 / GM-0402 | Persist/reuse canonical Task and create/revise/closeout unblocker Tasks with exact Goal/criterion/Problem links and acceptance. |
| GM-0209 / GM-0410 / GM-0412 | Reuse typed Incident/Problem/Hypothesis identity, evidence, revisions, relations and verdicts; no duplicate blocker record. |
| GM-0413 | Keep read-only DAG readiness and expose independent READY branches plus exact prerequisite paths the blocker Task intends to unblock. |
| GM-0404 / GM-0407 / GM-0409 | Use existing claims/attempts and optional Launcher child adapter with stable task/revision/request identity and lost-response idempotency. |
| GM-0512 | Keep event-driven child dispatch optional; it accelerates but never becomes the only liveness path. |
| GM-0558 | Own periodic gap/lineage execution; share its due/revision snapshot rather than creating a second review scheduler. |
| GM-0571 | Supply safe DAG frontier, resource-conflict and available-capacity admission policy; no duplicate dispatcher/capacity manager. |
| GM-0501 / GM-0505 / GM-0518 | Extend existing synthetic contract/security tests, recurring-window continuity tests and unified evidence trace with blocker-inventory/unblocker-window cases. |
| GM-0016 / GM-0502 | Preserve real PostgreSQL transaction, idempotency, interruption and native-operation fault proof as separate target/integration acceptance. |

This analysis found one distinct integration capability not explicitly accepted by the current task map: **proactive Goal-wide blocker inventory → independent unblocker Task/window selection/dispatch while ordinary READY progress continues**. The domain entities, broad discovery method and safe Launcher/capacity foundations already have owners. A single bounded implementation integration Task is justified, subject to the architecture decision; no new tool family, table, queue, role, DAG or Task Register is assumed.

## 8. Decomposition and status

| ID | Type / priority / status | Deliverable | Dependencies / relation |
|---|---|---|---|
| GM-0573 | [ANALYSIS] / P0 / ACCEPTED | This source-grounded gap analysis | GM-0550/0551/0553/0570/0571 and accepted Goal, Incident, Memory and DAG contracts. |
| GM-0574 | [ARCHITECTURE] / P0 / READY | Normative Goal-wide blocker-inventory and autonomous unblocker-window contract or evidence-backed reuse-only disposition | GM-0573 and accepted GM-0551/0571/0530/0532/0534/0552/0556. |
| GM-0575 | [IMPLEMENTATION] / P0 / OPEN | Implement the minimal blocker inventory → unblocker Task/window orchestration in the existing Goal/Launcher path | GM-0574 plus existing Task/Problem/Goal/Launcher foundations; no premature implementation. |

GM-0572 remains untouched because the existing GM-0563 packet explicitly reserves that ID for its conditional implementation follow-up. The three IDs above were checked against the complete current register and its supplemental packets.

## 9. Evidence boundaries and acceptance

This analysis is accepted as source-grounded task decomposition only. It does not claim that a blocker-inventory tool, Task store, Problem/Hypothesis store, child dispatch, parallel unblocker execution, target PostgreSQL behavior or production Goal progress exists.

No code changed and no code test applies. Future acceptance remains under GM-0574/0575 and existing owners: independent architecture review; local contract/fault tests; live PG persistence and same-snapshot authorization; real Goal review output; atomic Task/role claims; Launcher dispatch/start receipts; productive blocker-window checkpoints; exact hypothesis/operation terminal evidence; successor-window recovery; measured improvement in critical-path progress/blocker age without increasing duplicates or rework.

## 10. Simplification check

The added capability is a missing orchestration/projection outcome, not a reason to create a new subsystem.

| Candidate addition | Existing mechanism checked | Disposition |
|---|---|---|
| New blocker service/table/registry | Problem/Hypothesis/Incident, Task, Goal criteria and domain records | Reject; derive a bounded view from existing records. |
| New blocker queue or scheduler/timer | Existing recurring Goal lane, canonical Task DAG and native Launcher | Reject; reuse current wake-up and Task dispatch path. |
| New blocker role | Existing role charters, role suitability, claims and attempt records | Reject; use existing accountability and recommendation. |
| New status such as STALLED/NEEDS_UNBLOCK | Eight-value GM-0105 Task lifecycle and evidence UNKNOWN | Reject; keep blocker reasons and freshness in review projection/evidence. |
| New global permission/owner bypass | Authenticated principal, membership, owner requirement/decision contracts | Reject; broad discovery within current authorized scope only. |
| New Task per review/window | Existing Problem/Hypothesis identity and canonical Task dedup/revision model | Reject; one Task per distinct deliverable. |
| Dedicated blocker-window orchestration | Existing goal.review + Task create/start + optional child Launcher adapter currently does not dispatch proactive blockers alongside normal READY work | Keep as one bounded integration gap, pending GM-0574 architecture and GM-0575 implementation. |

Mandatory simplicity source read before planning: codex-devcoveer-mcp/main skills/devserver-simplicity/SKILL.md, blob dbc6271eecf2ba12a261bdcf6f009424cc432412. No code change, service, queue, timer, role or record type is proposed by this analysis.

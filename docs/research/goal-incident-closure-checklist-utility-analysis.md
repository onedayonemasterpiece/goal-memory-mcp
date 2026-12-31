# Goal and Incident closure-readiness: checklist utility and evidence coverage

**Task:** GM-0581 / r1 / P1 / [ANALYSIS]
**Date:** 2026-12-31
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`, default branch `main`
**Source checkpoint:** `cbf919c792d73d0a96c8088bf0b09e9c3bba20fd`
**Output:** `docs/research/goal-incident-closure-checklist-utility-analysis.md`
**Purpose:** decide whether Goal and Incident closure need a separate checklist, and map every material implementation/proof gap to its existing owner.

## 1. Decision

**Do not add a separately persisted closure checklist, checklist entity, status registry, table, queue, scheduler, or second source of authority.** The current accepted contracts already define the required evidence and independent lifecycle gates. The useful missing capability is an executable, source-grounded, read-time projection over those records.

Reuse two distinct views:

1. **Goal readiness:** extend the existing read-only `goal.review` projection (GM-0401) with criterion- and guardrail-level outcome coverage, applicability, freshness, source evidence, accepted milestone/Task contribution and remaining blockers. Reuse GM-0530's versioned Goal decomposition where it applies, GM-0558's affected-path/lineage review and GM-0574's source-coverage/blocker projection. A simple Goal continues to use direct Goal→Task coverage; it is not forced into milestones.
2. **Incident closure readiness:** use the canonical Incident read/review and lifecycle transition/close path (GM-0410), with persisted Incident revision/timeline/evidence from GM-0209 and the same-snapshot, authorized `incident_context` projection from GM-0534 where it is relevant. The closure decision is evaluated against Incident-specific restoration, monitoring, verification-window and post-incident-review evidence. It is not a Goal-achievement decision.

The views may cross-reference each other, but neither view changes lifecycle state. `goal.review` remains read-only. Incident transitions remain explicit, revisioned mutations. Closing an Incident does not resolve its Problems or achieve its Goal; accepting a Task or milestone does not close an Incident or achieve a Goal.

This is not a proposal for a universal Boolean `ready_to_close`. A single Boolean would hide whether a result concerns Goal achievement, milestone acceptance, Task closeout, Incident resolution/closure or Problem resolution. Return the per-gate evidence and the exact missing/uncertain reason instead.

## 2. Lifecycle and authority boundaries

| Object | What completion means | Required proof / authority | What does **not** complete it |
|---|---|---|---|
| Goal | The final externally observable outcome has been achieved for the current Goal revision. | Fresh authoritative primary-outcome readback; every applicable mandatory acceptance criterion and guardrail met; owner-authorized `achieved` transition. | Task/commit/window counts, an accepted milestone alone, stale metric, successful deployment alone, or Incident closure. |
| Milestone | A material capability/value slice is available to its named consumer. | Versioned Goal-decomposition section linked to exact criterion/guardrail refs; deliverable and consumer; all mandatory milestone criteria/guardrails; applicable verification ladder. Runtime-dependent capability requires exact target run and same-run output/domain readback. | A milestone status field, Task count, source commit, local mock PASS or provider push/QUEUED/RUNNING. |
| Task / WorkItem | One bounded artifact, change, experiment or verification unit satisfies its own current revision's acceptance. | Exact Task revision, accepted artifact, readback, required proof, resolved operation ambiguity and one explicit follow-up disposition. | A completed execution window, a status label, a commit without the artifact, or a Goal outcome inferred from Task progress. |
| Incident | Production impact has been restored, monitored and the Incident review is complete. | Fresh production/domain restoration readback; declared verification window passed with fresh evidence; appropriate post-incident review, factual timeline/impact, and explicit follow-up Task IDs or reasoned no-action. Critical/severe incidents retain the stronger policy review. | Fix commit, push, unit-test PASS, one user action, or a monitoring period that has not passed. |
| Problem | The causal defect or unresolved condition is understood and corrected. | Exact current Problem revision, identified root cause, corrective artifact/change and authoritative production/domain evidence of non-reproduction under relevant conditions. | Closing the linked Incident, a plausible hypothesis, or a fix commit alone. |
| Hypothesis | One falsifiable explanation has been evaluated for its exact revision. | Executed distinguishing experiment identity and supporting/contradicting evidence; verdict `supported`, `rejected` or `inconclusive`. | Model confidence or an unverified narrative. `inconclusive` selects the next experiment; it does not close a Problem. |
| Owner requirement / decision | The active directive set has changed only by the owner-authorized decision path. | Exact requirement/proposal IDs and revisions; immutable owner decision and rationale/source; accepted new requirement revision when applicable. | An agent proposal, silence, acknowledgement, ordinary Task closeout or model-generated waiver. |

**Goal state and evidence are separate.** The accepted Goal lifecycle is `draft`, `active`, `paused`, `achieved` and `abandoned`. Achievement is a consequential owner-authorized transition, not a computed consequence of task completion. A read-time readiness projection may say that the evidence currently satisfies every gate; it must not write `achieved`.

**Incident state and evidence are separate.** The accepted Incident sequence is `suspected/open → mitigating → recovering → monitoring → resolved → closed`, with intermediate stages omitted only when their evidence is not required. In particular:
- `recovering → monitoring` requires fresh production/domain readback of restored behavior;
- `monitoring → resolved` requires a passed, declared verification window with fresh evidence;
- `incident.close` requires the appropriate post-incident review, factual timeline/impact and explicit follow-up Task IDs or reasoned no-action;
- a critical/severe Incident retains the stronger review requirement; severity UNKNOWN is not a reason to downgrade review;
- Incident close does not mutate a linked Problem or Goal.

These boundaries come from the accepted control-tool contract, not from a new checklist policy.

## 3. Read-time closure evidence model

### 3.1 Goal criterion and guardrail rows

For each current mandatory Goal criterion and guardrail, `goal.review` should return a bounded derived row with at least:

| Field | Meaning |
|---|---|
| `goal_id`, `goal_revision` | Exact Goal identity and immutable revision evaluated. |
| `criterion_ref`, `criterion_revision` | Stable criterion/guardrail identity and exact revision; never identify a criterion by free-text title alone. |
| `kind`, `force`, `applicability` | Success criterion vs guardrail; MUST/SHOULD/MAY as defined by the owner contract; applicable, not applicable or UNKNOWN with its source-backed basis. |
| `coverage_path` | Direct Goal→Task path for a simple Goal, or exact versioned decomposition/milestone → Task → run/evidence refs for a complex Goal. This is a projection over existing records, not a new graph. |
| `evaluation` | `met`, `unmet`, `UNKNOWN`, `stale`, `unavailable` or `not_applicable`; this is a derived evidence result, not a persisted lifecycle status. |
| `evidence_class` | `VERIFIED`, `OBSERVED`, `ACCEPTED_DECISION`, `PROPOSED` or `UNKNOWN`, following the source's actual authority. |
| `source_refs`, `source_revision` | Exact typed domain/evidence references and source revision; a prose summary is not a substitute. |
| `observed_at`, `freshness`, `snapshot_ref` | Source-native observation time/freshness and the coherent Goal Memory read snapshot. Non-database sources retain their own observation boundary. |
| `verification_ref` | Exact target/run/verification-window and same-run output/domain readback when the criterion requires runtime proof. Omit only when not applicable under the criterion contract. |
| `task_refs`, `milestone_ref` | Contributing current Task revisions and optional versioned decomposition section; no orphan criterion or unsupported contribution claim. |
| `remaining_reason`, `next_safe_action` | Exact unmet/unknown/stale/unavailable reason and a concrete safe next read, experiment or existing Task. |

The overall Goal projection should keep primary-outcome evidence, mandatory criterion/guardrail coverage, planning applicability/freshness, relevant Incident context, blocker/source coverage and independent runnable branches distinct. It must not report “complete” when an applicable source is stale, unavailable, uninspected, truncated or not configured. A complete inventory means the required bounded sources were actually read at their authoritative scope; it does not mean every external system was searched.

### 3.2 Evidence result semantics

| Derived result | Required interpretation | Goal effect |
|---|---|---|
| `met` | Fresh authoritative evidence satisfies this exact current criterion revision and its declared population/window. | This criterion is covered; all other applicable criteria and guardrails still need evaluation. |
| `unmet` | Current authoritative evidence establishes that the threshold/rubric or guardrail is not satisfied. | Goal cannot be achieved. Keep the concrete gap visible and route it to the existing Task/Problem path. |
| `UNKNOWN` | The current authority cannot establish the fact, authorization/snapshot is incomplete, the run is ambiguous, or evidence conflicts. | Not a PASS and not a FAIL. Preserve reason/source/last observation; choose a safe probe. |
| `stale` | A source returned an observation, but its own revision/freshness rule says it is no longer current. Retain the source revision and observation time. | Not current evidence for achievement. Re-read the authoritative source. Do not invent a global age threshold. |
| `unavailable` | The bounded authoritative read failed or the source is inaccessible/not yet deployed. Distinguish from a verified empty result and from stale. | Dependent conclusions stay UNKNOWN; unrelated safe work can continue. |
| `not_applicable` | The current Goal revision and accepted applicability/owner-decision evidence establish that this criterion/source does not apply. | Exclude only from this revision's denominator with the exact rationale/ref. Never infer from missing data or silently omit an orphan criterion. |

A verified empty result is a successfully executed, authorized, bounded query at the reported snapshot with zero matching records. Query failure, missing schema, incomplete membership or stale-only data must not be encoded as empty success. The GM-0574 source-coverage vocabulary (`complete`, `partial`, `stale`, `unavailable`, `not_configured`, `not_applicable`, `not_inspected`) remains the per-source coverage vocabulary; criterion evaluation above is a derived interpretation over that evidence and does not create another registry.

### 3.3 Incident closure evidence rows

The Incident review/close path should expose a separate, Incident-revision-pinned set of gates:

1. **Impact/timeline:** current factual timeline, known/unknown impact, severity source, affected project/Goal/component links and immutable evidence refs.
2. **Restoration:** production/domain readback from the actual target/source, exact release/target/database or runtime pins as applicable, same-run output evidence and the declared restoration condition.
3. **Monitoring:** declared verification-window definition, start/end, measured signals, source-specific freshness and exact evidence demonstrating pass/fail/incomplete. A single convenient sample is not a completed window.
4. **Resolution:** whether the source-backed reproducer is absent under relevant conditions and every applicable acceptance gate passed. No source receipt means UNKNOWN, not “not reproduced”.
5. **Post-incident review:** proportional review for severity, factual chronology/impact, lessons/causal assessment where known, exact corrective/preventive Task IDs, or an evidence-backed no-action rationale.
6. **Independent links:** related Problems/Hypotheses/Goals and their own revision/evidence status. Display them; do not transition them as a side effect of Incident close.

The view should report gate-by-gate `met/unmet/UNKNOWN/stale/unavailable/not_applicable` with the supporting references and next safe action. The transition handler is the authority that validates the required gate set and appends the Incident timeline/domain-event receipt. A displayed ready projection is not itself a close receipt.

### 3.4 Snapshot, authorization and non-disclosure

- Derive the principal only from the trusted authenticated MCP transport. Re-check current tenant/project membership on each request. A caller-supplied project, Goal, Incident, Task, role or operation ID is a selector, never authority.
- Resolve the selected Goal/Incident to its canonical project before projecting linked records. Do not disclose whether an out-of-scope Incident or Problem exists; preserve the existing `FORBIDDEN` / `NOT_FOUND` non-disclosure boundary.
- Read Goal, Task/DAG, criterion/decomposition and same-database Incident/Problem/Hypothesis records on one coherent authorized Goal Memory snapshot. Carry its exact database/writer/schema generation and snapshot ref. External evidence carries its own source-native revision and observation time.
- Use GM-0534's exact typed relevance links (project, Goal, Task, component/version or exact provider operation/request/run identity). Similar titles, role names, text similarity or old Memory hits are not a relationship.
- If one source is unavailable, preserve other verified rows but set source coverage partial and dependent conclusions UNKNOWN. Do not label the aggregate current/complete or claim incident-free/closure-ready.
- Do not let an unrelated UNKNOWN suppress independent safe work. Apply an action-specific authorization/safety boundary only to the side effect that actually depends on the missing fact.

## 4. Worked cases

The following cases are illustrative contract evaluations, not observations of a live Goal Memory target.

### Case A — simple Goal with one obvious output

A Goal has one clear deliverable, one primary outcome and a few independent criteria. The applicability review records why formal milestones are unnecessary. `goal.review` evaluates each exact current criterion directly against the Goal and its contributing Task/release evidence. A task may be accepted while the primary outcome remains unmet; once the fresh authoritative outcome and every mandatory criterion/guardrail are met, the Goal may be eligible for an owner-authorized achieved transition. No artificial milestone section or checklist store is added.

### Case B — multi-milestone Goal with independent branches

A Goal has several capabilities and shared/parallel prerequisites. Its current versioned decomposition groups criteria into value-bearing milestone sections; existing project-wide Task DAG and run receipts provide the dependency/proof path. One accepted milestone proves only its own capability and unlocks its named consumer. Another milestone can remain open/UNKNOWN without invalidating the accepted evidence, but the Goal cannot be achieved while any mandatory final criterion or guardrail remains unproven. A later window continues the same milestone from its existing artifact/run refs; window count does not reset or complete it.

### Case C — primary metric passes but a guardrail conflicts

The primary metric meets target, but a mandatory data-integrity/security/resource guardrail is violated or lacks required proof. The guardrail row is `unmet` or UNKNOWN respectively. The Goal is not eligible for achievement. Do not average the violation into a high primary metric, downgrade the guardrail, or turn the missing proof into `not_applicable`. Resolution requires a correction and fresh evidence, or a legitimate owner-authorized change to the governing requirement/Goal revision where the owner has authority.

### Case D — partial Incident recovery

A fix is committed and local tests pass, but production/domain readback is missing or only part of the declared restoration condition is established. The Incident does not enter `monitoring` on commit/test evidence alone; the required fresh production/domain readback is absent, so the state remains on the appropriate recovery path and the restoration gate is UNKNOWN/unmet. The declared verification window has not passed, so `resolved` is unavailable. Independent non-conflicting Tasks continue.

### Case E — Incident closed while a linked Problem remains open

Production restoration, its declared verification window and the required proportional post-incident review are proven; the Incident may be closed. The linked Problem still lacks identified root cause or authoritative non-reproduction evidence, so it remains open with its own next investigation/correction Task. The Incident close transaction must not close that Problem. If the Goal still depends on the unresolved defect's criterion, Goal readiness independently remains unmet/UNKNOWN.

### Case F — critical/severe Incident

The Incident's recorded severity invokes its stronger applicable review requirement. The closure view shows the actual policy/review evidence, timeline/impact and follow-up disposition. An unknown severity or unreadable policy does not silently select the lighter review. If the stronger policy source is unavailable, closure eligibility is UNKNOWN until the authoritative requirement can be read. No new universal review checklist or guessed mandatory field set is introduced; the exact severity policy remains authoritative.

### Case G — stale or unavailable source

The last available metric/provider/Incident observation is old under that source's own freshness contract, or the current source cannot be read. Label it stale or unavailable respectively, retain the exact last-observed revision/time and source reason, and mark dependent conclusions UNKNOWN. Do not claim a verified-empty Incident list, successful verification window or achieved Goal from a missing response. Re-read the original authoritative source; do not create a replacement receipt or repeat an ambiguous external operation under a new ID.

### Case H — owner-authorized requirement change or reasoned no-action

An agent proposes withdrawing a MUST; the proposal is `PROPOSED` and does not change the active criteria. Only the owner decision bound to the exact proposal and requirement revision may accept, reject, withdraw or supersede it. Acceptance creates the new authoritative requirement revision; the affected Goal revision/applicability is then recomputed and the change is retained in history. This is not a generic agent-controlled waiver of any internal guardrail.

Separately, an Incident's proportional post-incident review may conclude that no corrective/preventive Task is warranted. A reasoned no-action disposition can satisfy the Incident closeout requirement when it is supported by the factual review. It does not resolve a linked Problem, waive a Goal criterion or make the Goal achieved. If a distinct necessary correction is identified, use its existing Task ID or create the normal canonical Task before closeout.

## 5. Design, implementation and proof coverage

| Capability | Designed / accepted | Present in current source | Local / synthetic evidence | Target/live evidence |
|---|---|---|---|---|
| Goal identity, immutable revision, metric and criterion/guardrail records | Canonical record mapping and GM-0530 decomposition contract accepted. | Migration DDL and project-filtered Goal head/details read functions exist. Goal read/write and complete owner/membership authorization are not accepted end-to-end. GM-0207 remains P0 OPEN. | GM-0207 records focused fake-backed migration/adapter/projection tests. They prove those local contracts only. | Real Goal insert/readback, target ACL/grants and deploy are UNKNOWN; see GM-0015/0016/0206/0514–0516. |
| Goal outcome/criterion review and achievement gate | Master §§9, 48–55, GM-0530 and GM-0551 define it. | README states the fixed runtime registry currently contains only read-only `goal.bootstrap`; `goal.review` and the Goal achievement transition are not yet exposed as an executable completed path. GM-0401 remains P0 OPEN; GM-0207 remains OPEN. | GM-0501 remains P0 OPEN. Its register cites a historical 85/85 full-suite run on an earlier source tree; that was synthetic/local and is not closure-projection coverage or a full-suite result for current `cbf919c`. | No authenticated target Goal review/achievement readback is evidenced. |
| Milestone applicability and criterion/run coverage | GM-0530 accepted; direct Goal→Task for simple Goals and versioned decomposition for complex Goals. | The decomposition is a versioned design artifact; no milestone status/store exists by design. goal.review projection is still GM-0401 implementation work. | Lifecycle v7 G242–G300 and later scenarios are a simulator/design model, not actual target acceptance. GM-0501 owns the local regression matrix. | No runtime milestone/readback path has been target-verified. |
| Incident typed records and exact relevance links | GM-0102/GM-0534 define canonical Incident revisions, timeline, typed links, exact same-snapshot context and UNKNOWN/non-disclosure. | GM-0209 is P1 OPEN; the accepted Incident projection explicitly states that it is not implemented. Host/DevCoveer Incidents are not a substitute for Goal Memory domain Incidents. | GM-0501 owns exact-match, lifecycle-filtering, stale/empty/unavailable and cross-project security fixtures. | No real Goal Memory Incident relation/timeline or target PG authorization readback is evidenced. |
| Incident monitoring/resolution/closure tools | Control-tool contract and GM-0410 define revisioned lifecycle gates and independent Problems/Goal. | GM-0410 is P1 OPEN; no completed live Incident lifecycle tool/close path is evidenced. | Contract-level cases and the v7/later lifecycle simulator are design/test-harness evidence only; not live lifecycle behavior. | No real monitoring window, restoration receipt, Incident close or post-incident review receipt for Goal Memory is evidenced. |
| Problem/Hypothesis independent closure | Control-tool contract; GM-0412. | GM-0412 is P1 OPEN; canonical typed runtime path remains unfinished. | GM-0501 includes synthetic hypothesis/closure regressions; full acceptance remains open. | No target non-reproduction or live hypothesis experiment receipt is evidenced. |
| Goal-wide source coverage, blockers and lineage | GM-0551/GM-0574 accepted; reuse one read-only goal.review surface, source freshness and partial/UNKNOWN. | GM-0558 and GM-0575 remain P0 OPEN; GM-0401 is the read-projection integration owner. | GM-0501 and GM-0507 own local synthetic contract/security tests. | Live PG snapshot, ACL and external-source observation proof is not present. |
| Final Goal/release closure | Master acceptance requirements and GM-0520. | GM-0520 remains P0 OPEN; the product cannot be declared achieved from this analysis. | No separate checklist implementation/test has passed. | Release readiness, independent restore, deployment and full outcome evidence remain UNKNOWN. |

**Important evidence qualification:** a source-design contract marked accepted is accepted as design only. A source function or migration is not an implemented MCP capability until it is registered, authorized, invoked and read back through the intended runtime. A historical local synthetic test pass does not prove PostgreSQL behavior, permissions, persistence, performance, restore, deployment or any live target. The last located 85/85 suite receipt predates current main `cbf919c`; no full-suite pass on that exact head is asserted here.

## 6. Existing implementation and test ownership

| Existing task | Disposition of finding |
|---|---|
| **GM-0207 — Goal record persistence (P0 OPEN)** | Owns Goal identity, outcome, immutable revisions, metrics, observations and criterion/guardrail persistence/readback. Keep the existing Goal schema; do not add checklist rows as a new authority. |
| **GM-0209 — Incident/Problem/Hypothesis mapping (P1 OPEN)** | Owns typed Incident/Problem/Hypothesis persistence, exact affected-project/Goal/Task/component-version/provider-operation links, revisions and evidence refs required by GM-0534. |
| **GM-0401 — Goal tools and review (P0 OPEN)** | Owns `goal.get/list/create/review`, current metric/criterion/guardrail coverage, direct-vs-milestone applicability, affected-path review and integration of GM-0534/GM-0574 into the coherent read snapshot. This is the natural consumer for the Goal criterion-readiness projection. |
| **GM-0410 — Incident lifecycle tools (P1 OPEN)** | Owns Incident create/get/update/review and evidence-backed monitoring/resolved/closed gates, preserving independent Problem/Goal lifecycles. This is the natural consumer for the Incident closure-readiness projection and explicit close mutation. |
| **GM-0412 — Problem/Hypothesis tools (P1 OPEN)** | Owns independent Problem and Hypothesis read/revise/evaluate/resolve evidence, including causal proof and non-reproduction. |
| **GM-0501 — unit/contract/security tests (P0 OPEN)** | Owns local synthetic regressions for criterion/guardrail coverage, direct-vs-milestone applicability, freshness/UNKNOWN, verification windows, owner decisions, severity review, no-action, independent lifecycle transitions, authorization and closeout dispositions. Existing broad test suite evidence does not close this matrix. |
| **GM-0520 — release readiness and Goal closure (P0 OPEN)** | Owns final release/Goal review against every mandatory requirement, security, restore, throughput and end-to-end evidence. It must not be replaced by a checklist status or accept partial implementation. |
| **GM-0558 — recurring Goal gap analysis and outcome lineage (P0 OPEN)** | Owns due/revision-aware backward/forward coverage and targeted affected-path re-review using existing Goal/Task/decomposition/run evidence. |
| **GM-0575 — Goal-wide blocker review and unblocking (P0 OPEN)** | Owns the blocker inventory integration and safe unblocker work over existing DAG/Problem/Incident/claim/Launcher mechanisms, gated by its accepted dependencies. It reuses GM-0574/GM-0558 review state rather than a second checklist scheduler. |

The supporting accepted architecture owners are GM-0105 (Task lifecycle), GM-0112 (control/mutation evidence), GM-0530 (outcome-first milestones), GM-0534 (Incident-aware context), GM-0551 and GM-0574 (closed-loop/blocker review). They define contracts but do not imply their runtime owners are complete.

## 7. Worked integration recommendation

Implement the smallest change in the **existing** read surfaces:

1. In GM-0401, make `goal.review` return per-current-criterion and guardrail evidence coverage, primary outcome freshness, applicability rationale and source coverage from one authorized snapshot. Reuse the same Goal decomposition and Task DAG; add no milestone table and no closure checklist persistence.
2. Include GM-0534's compact `incident_context` and GM-0574 source coverage/blocker rows in that same read projection, preserving exact relevance, truncation and UNKNOWN semantics. An Incident context summary is not itself permission to close the Incident.
3. In GM-0410, make the Incident review/transition/close path evaluate the Incident-specific restoration, declared verification-window and post-incident-review gates from GM-0209's authoritative revisions/timeline/evidence. Record the chosen close disposition in the existing immutable Incident timeline/domain-event transaction.
4. In GM-0412, keep Problem resolve and Hypothesis verdicts independent. In GM-0520, combine their verified evidence only where a current Goal criterion or release guardrail requires it.
5. Add the missing local synthetic cases to GM-0501; use GM-0016 for target transaction/ACL/integration proof and GM-0518 for the exact end-to-end evidence trace. Do not report the design projection as live until exact authenticated target calls return the same-revision evidence and durable readback.
6. Continue GM-0558/GM-0575 on their own accepted dependency paths. Do not implement a separate closure scheduler or require an all-project blocker scan on every window.

**No new Task is warranted by this analysis.** The material gaps discovered are already owned by GM-0207, GM-0209, GM-0401, GM-0410, GM-0412, GM-0501, GM-0520, GM-0558 and GM-0575. The smallest recommendation is an integration of those owners, not another queue or ticket. This is an evidence-backed no-duplicate disposition; the implementation Tasks remain OPEN and are not implied accepted.

## 8. Sources and exact revisions

All repository sources below were fetched from canonical `main` after the fresh fetch to `cbf919c792d73d0a96c8088bf0b09e9c3bba20fd`.

| Source | Current Git blob SHA | Clauses used |
|---|---|---|
| `docs/goal-memory-coordination-mcp-2026-12-27.md` | `fa1abd618f60ba45302d9cef6946815a741a9892` | §§9 (Goal criteria/guardrails), 11.8 (Goal review), 12 (engineering iteration), 19 (MVP/integration), 26 (Incident lifecycle), 30 (Incident-aware workflow), 48–55 (outcome-first milestones, debug-run evidence, blocker/acceptance/simplicity). §60.5–60.7 supplies the concrete separation of recovery, Incident closure, Problem resolution and Goal achievement. |
| `docs/goal-lifecycle-modeling-2026-12-27.md` | `6c0cf8b449436d78e6a3b0052102b75f4fff9261` | v7 §21 scenarios G242–G300 and §21.3 (simulated decomposition/run/coverage/owner-boundary invariants); §29.8 and later Incident closure scenarios. Scenario results are design/simulator evidence only. |
| `docs/design/goal-milestone-and-run-coverage-contract.md` | `bbb88ab72521f9357d95cdb447f42329a2b048ab` | Goal applicability, versioned decomposition, criterion/guardrail identity, milestone acceptance, goal.review/task.next derivation and evidence ladder. |
| `docs/design/control-tool-contract.md` | `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143` | Goal transition/achievement (§5), owner proposal/decision (§7), Incident transitions/close (§8), Problem/Hypothesis resolution/evaluation (§9), UNKNOWN and mutation receipts. |
| `docs/design/incident-aware-execution-context.md` | `c04d020f4366949b4097084a5d262a45da4860d9` | Exact Incident relevance links, lifecycle filtering, same-snapshot read semantics, verified-empty vs UNKNOWN, non-disclosure and existing owner crosswalk. |
| `docs/design/closed-loop-goal-execution-contract.md` | `074a3eec9b32a9c0f8cf3bcbda1aad3ada6d048d` | §§4–6 (read-only Goal review, partial replanning, Problems/Hypotheses/Incidents); §12 (GM-0574 source-coverage and blocker projection, existing owners and no-new-store decision). |
| `docs/design/mcp-bootstrap-contract.md` | `c868d94da7c98ce1e0a4a07410bd4492d9f854f6` | Evidence classes, authorization, coherent observation/freshness, fixed read-only tool inventory and verified-empty/UNKNOWN semantics. |
| `docs/design/task-lifecycle-contract.md` | `95b0331927b61efd01898751953bbad8ed2b2e3b` | Task/attempt/checkpoint/provider distinction and evidence-backed Task closeout. |
| `docs/design/security-model.md` | `77f80a6ecd40b962a763973c38880fe2933a16f0` | Trusted identity and per-request tenant/project membership boundary; no selector-as-authority shortcut. |
| `docs/IMPLEMENTATION_TASK_REGISTER.md` | `b7b5e5be83402c22ae4a8110cdcbeb5bdb4db8c0` | Current task status and stable implementation/test/deployment crosswalk. |
| `README.md` | `55ed0bb75da930ba81a3bf3e47a43d76602f56be` | Actual current tool registry, explicit production adapter seam, health/readiness and synthetic-vs-live caveats. |
| `src/goal_memory_mcp/server.py` | `e44b012a3239c45a32ace60a695caed02b4fe0f0` | Console entrypoint fails closed until trusted adapters are injected. |
| `src/goal_memory_mcp/runtime.py` | `2fa643c5fd800c064ff1ba85a7b97ebb22c58388` | Runtime adapter/composition boundary; current read ports do not imply completed Goal/Incident tool inventory. |
| `src/goal_memory_mcp/postgres.py` | `2255d822055a45a4bfed28ea6846f8feffb3dbb1` | Generation-bound PostgreSQL pool and existing Goal-read accessors; not a complete Goal/Incident closure runtime. |

The repository's case-study index `docs/case-studies/INDEX.md` was read. MC-2026-003 concerns RKB-INT-001 runtime/task-state misclassification; MC-2026-004 concerns Git branch-to-main integration. Neither is evidence for changing Goal/Incident closure semantics. They remain historical controls only; no new case is justified by this source analysis.

## 9. Acceptance boundary and closeout

- **Research result:** reuse/no-new-checklist decision is supported by the existing accepted contracts; eight requested cases and the implemented/tested/live evidence ladder are mapped above.
- **Code test:** not applicable; this Task creates a source-analysis document and no executable code/schema. Do not turn a documentation-only deliverable into an artificial PostgreSQL/Kaggle run.
- **Document verification:** the saved canonical file must be read back in full; check its eight cases, two distinct closure projections, all lifecycle/UNKNOWN boundaries, current task crosswalk and source pins.
- **Task discovery:** no new implementation/test task is required because all material gaps have existing stable owners listed in §6. The current Task is accepted only for its analysis artifact; implementation, target acceptance and final Goal achievement remain open.
- **Not claimed:** no Goal Memory production target, real PG ACL, external provider, live verification window, deployed tool, independent restore or ChatGPT MCP client connection was exercised. The final ChatGPT MCP connection remains a manual owner action.
- **Overall Goal:** active/incomplete. This analysis does not set `goal_done=true`.

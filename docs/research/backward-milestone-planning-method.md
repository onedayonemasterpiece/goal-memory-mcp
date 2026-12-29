# GM-0542 — Lightweight backward outcome-first milestone planning and scope-change method

**Task:** GM-0542 / P0 / [ANALYSIS]
**Status of this artifact:** research finding; architecture implementation remains GM-0530.
**Canonical source baseline:** Goal Memory main e27698fa12912be705b5f927ec9521167bb94a39.
**Dependencies:** GM-0014, GM-0102, GM-0105 and accepted GM-0541.
**Purpose:** define a proportionate method that starts from the intended product outcome, maps only necessary or materially risk-reducing predecessor capabilities, checks the resulting dependency graph in both directions, and revises only the affected part when scope or evidence changes.

## 1. Decision

Use a **three-part method** rather than adopting one planning framework wholesale:

1. **Outcome/precondition reasoning** from Theory of Change to discover causal necessities: start at the externally testable result and ask, one level at a time, what must already be true for the result above it to happen.
2. **Predecessor/successor logic** from reliable schedule-network practice to represent real sequencing, shared dependencies and parallel branches. A graph may contain AND prerequisites and OR alternatives; it must not be forced into one chain.
3. **Rolling-wave detail** to keep the near-term proof path executable while distant work remains at summary level. Detail the next actionable horizon more precisely as evidence arrives; do not hide facts that are already known or defer the first useful experiment.

Add an **applicability/proportionality gate** before constructing milestones. A small Goal with one bounded output, few dependencies and an obvious verification path should use direct Goal→Task tracking. Formal milestones are useful when the outcome spans several meaningful capabilities, multiple dependency branches, material uncertainty, non-obvious proof or significant runtime/security/resource risk. This is a product-specific decision rule informed by proportionality guidance; it is not a claim that the cited public-sector methods mandate software milestones.

The selected combination is: **backward for causality and necessity; forward for feasibility and coverage; rolling wave for detail; targeted re-planning for material change.**

## 2. What the sources contribute — and what they do not

| Practice | Source-backed contribution | Appropriate transfer to Goal Memory | Boundary |
|---|---|---|---|
| Theory of Change / preconditions | USAID defines a pathway from outputs/outcomes to a goal, distinguishes preconditions from assumptions, and describes building a ToC from the Goal down through conditions that need to exist before higher outcomes. It says to continue identifying preconditions backwards until reaching an intervention output or a condition outside the activity's control. [1] | A disciplined way to ask why a capability is necessary, merge common preconditions, and keep external conditions visible as assumptions rather than tasks. | A program theory is not itself a delivery backlog. The method must still identify product consumers, technical deliverables, owners and verifiable software evidence. |
| Predecessor/successor logic | GAO distinguishes serial and parallel paths and explains that dependency links model the effect of delay or acceleration on later work. It also cautions against convoluted, circular or redundant logic. [2] | A dependency DAG that shows which outcome depends on which predecessor, which branches can proceed independently, and which work is genuinely on the critical path. | A schedule network orders work; it does not prove that the chosen milestone is valuable or causally necessary. The backward necessity test comes first. |
| Rolling-wave planning | NASA describes progressive elaboration: near-term work is planned in discrete detail, future work remains at summary/planning-package level, then is refined as it approaches. Known risks and meaningful detail should not be deferred. [3] | Keep the entire required path visible, but refine only the nearest actionable horizon and the next proof boundary. | NASA's months-long schedule horizons and earned-value details are not copied as fixed Goal Memory time rules. Goal Memory uses its own short execution windows and target-run boundaries. |
| Proportionate planning and delivery plan | HM Treasury advises scaling analysis with scale, cost, complexity and risk, and says an outline delivery plan is built up progressively to integrate outcomes, outputs, milestones, dependencies, timescales and resourcing. [4][5] | Justify when a formal milestone model earns its overhead; record who delivers what, for whom, and what dependencies/evidence apply. | This is public-sector business-case guidance, not a software lifecycle standard. Its proportionality principle is transferred; its governance ceremony is not. |

### Research synthesis

Theory of Change is the strongest source for the backward question, “what must be true before this outcome can be achieved?” It also supplies a crucial distinction: an assumption is an external/contextual condition outside the activity's control, not an ordinary implementation task. Its diagrams are expected to show rationales and assumptions, and to be revisited when new evidence or context changes the hypothesised pathway [1].

GAO contributes the graph discipline: show predecessor/successor logic accurately, distinguish serial from parallel relationships, and avoid circular or redundant links [2]. The graph should be as simple as possible while still representing every necessary relationship. It should not grow into a detailed schedule for work whose dependencies are not yet understood.

NASA's rolling-wave guidance provides a way to control detail without pretending the future is fully known: near-term work is decomposed into discrete, measurable activities; distant work stays visible at summary level and is elaborated as it enters the actionable horizon. NASA explicitly warns against using rolling-wave as an excuse to omit detail that is already known [3]. For Goal Memory, “near-term” means the next actionable capability/proof slice and its immediate dependencies, not NASA's calendar horizon.

HM Treasury's proportionality guidance supports adjusting analysis to scale, cost, complexity and risk, and keeping that judgement under review as a proposal changes [4]. Its delivery-plan guidance reinforces the need to identify what, when, by whom, and with which milestones/dependencies, while progressively integrating the plan [5].

## 3. The practical agent procedure

Apply these steps only after checking that the current Goal, its mandatory criteria and guardrails are authoritative and current.

### Step A — Decide whether milestones are warranted

Use direct Goal→Task tracking when all of the following are true:

- The Goal has one clear externally observable result or a small set of tightly coupled results.
- There is one obvious consumer and one bounded deliverable.
- Dependencies are few, linear or already embodied in the existing Task DAG.
- The verification path is direct and the material risk/uncertainty is low.
- Adding intermediate capability labels would not improve sequencing, ownership, risk reduction or proof.

Use outcome-first milestones when one or more of the following materially affects delivery:

- Several distinct capabilities or consumers must compose into the final result.
- There are shared prerequisites, parallel branches, external dependencies or non-obvious causal links.
- A wrong assumption about security, data ownership, provider/runtime, capacity or delivery boundary would cause substantial rework.
- The result cannot be accepted by one local task/test and requires separate integration, target-runtime or same-run output evidence.
- Scope or acceptance is likely to evolve and completed evidence must be preserved while only affected paths are revised.

This is a qualitative gate, not a score, mandatory count or fixed-depth rule. Do not invent milestones merely because the Goal is important or has many Tasks.

### Step B — State the final result before decomposing work

Write a short outcome statement that names:

1. The real-world/product state that must become true.
2. The actual consumer who will use or observe it.
3. The mandatory acceptance criteria and guardrails.
4. The authoritative evidence that would prove achievement, including any target-runtime and same-run output/domain readback.
5. The current verified state and the material unknowns.

Do not start from the existing backlog and relabel its rows as milestones. The backlog is evidence about work; it is not proof that the work is necessary.

### Step C — Work backwards one result at a time

For the final outcome, ask: **what must already be true immediately before this result can be achieved and consumed?**

For each candidate predecessor, record the observable condition/result, not an activity phrase. Then apply the necessity test:

- **Necessary:** without this condition, the result above cannot be achieved under the current Goal and constraints. Keep it on the required path.
- **Alternative route:** this is one way to create the required condition, but another viable route exists. Represent the OR alternatives or selected assumption; do not make every alternative mandatory.
- **Risk-reducing enabler:** the final result is achievable without it, but it materially reduces a named critical risk or validates a key assumption. Keep it optional or as a supporting experiment, not as a required milestone.
- **External precondition/assumption:** it is outside the product/Goal's authority or control. Record its source, confidence, impact and validation/contingency; do not disguise it as an internal Task or milestone.
- **Implementation activity:** it has no independent consumer/value boundary. Keep it as a bounded Task under the milestone it helps deliver.

Repeat the backward question for each necessary predecessor until its own prerequisites are known or the chain reaches an existing verified capability, an external assumption, or a separately owned dependency. Record why a predecessor is necessary; a plausible association is not enough. Where several conditions must jointly exist, express an AND dependency. Where either of several routes can satisfy the condition, express an OR choice. Merge shared prerequisites rather than duplicating them in multiple branches.

Promote a predecessor to a **milestone** only when it represents a meaningful capability/value result with an actual next consumer, an exact deliverable and independent acceptance evidence. The mere fact that something must happen first does not make it a milestone; it may be a Task, constraint check or external assumption.

### Step D — Make a forward consistency pass

Starting from the current verified state, walk forward through the proposed graph and check:

- Every mandatory Goal criterion and guardrail reaches at least one milestone/Task/evidence path.
- Every milestone has a real consumer, value, deliverable, owner/verifier and acceptance test.
- Each dependency is causal and correctly classified as AND, OR, internal, external or optional.
- The graph is acyclic; no circular or redundant dependency has been added.
- Independent branches remain parallel where possible; a serial edge exists only when the successor genuinely needs the predecessor's result.
- Every critical component has a defined owner, interface, source/version pin and relevant constraint.
- The earliest safe, runnable vertical slice is executable now or has one explicit, bounded prerequisite; do not wait for the distant plan to be polished.
- Runtime-dependent claims have a target/run recipe and exact terminal output/domain readback. A document, mock, commit, queued job or task status does not substitute for that evidence.

If backward reasoning creates an elegant graph that cannot be executed from the current state, revise the affected edge or assumption. If the forward pass finds an orphan criterion or capability, reconnect it to an outcome or explicitly disposition it as optional/out of scope.

### Step E — Detail the next horizon, not the entire future

For the nearest actionable milestone(s), define the exact deliverable, criterion refs, owner/verifier, source pins, dependencies, first experiment or implementation slice, guardrails, verification ladder and next run recipe.

For distant milestones, retain enough information to show their consumer, value, likely deliverable, required dependencies and proof boundary, but leave implementation detail coarse until the relevant assumption or interface is known. When the next milestone enters the actionable horizon, elaborate it to bounded Tasks and executable proof.

Do not use rolling-wave planning to hide a known dependency, postpone a cheap distinguishing experiment, omit a target-runtime boundary, or keep a vague summary item when enough evidence exists to define it. The earliest safe target/debug run should be designed and executed as soon as its minimum prerequisites are met.

### Step F — Re-plan only after a material change

Review the current decomposition when:

- The Goal outcome, consumer, mandatory criterion, guardrail or scope materially changes.
- A dependency, external constraint, provider/runtime boundary, security/resource limit or critical component changes.
- A hypothesis is falsified or a run shows that a prerequisite or causal link was wrong.
- A milestone is accepted and its verified output changes what remains necessary.
- The existing plan has become stale under the normal Goal review cadence.

For a material change, compare the previous and new Goal/criterion revisions. Re-run backward necessity reasoning from the changed outcome/criterion, then follow forward dependencies only through affected downstream paths. Preserve accepted milestones and their proof when their outcome remains relevant and valid. Revise, split, merge or supersede only affected open milestones/Tasks, recording the reason and immutable history. Finally, run a whole-path coverage check so that no new mandatory criterion or orphan component has been introduced.

Non-material wording cleanups, ordinary execution windows, heartbeats, small Task completions and unrelated fixes do not trigger wholesale re-planning. Do not add a separate timer or scheduler; use the existing Goal review/recurring review flow.

## 4. Applicability and decision table

| Situation | Planning treatment | Reason |
|---|---|---|
| One bounded output, one consumer, few dependencies, direct test | Direct Goal→Task | Milestone overhead adds no new sequencing or proof value. |
| Several capabilities with shared prerequisites | Backward milestones + AND graph | Reveals required composition and avoids duplicating prerequisites. |
| Parallel capability branches with one integration outcome | Backward milestones + DAG | Preserves independent progress while defining the integration consumer and gate. |
| External dependency or unknown runtime/security condition | Record assumption/constraint and a bounded validation Task; milestone only if it yields a valuable capability | Separates owner-controlled delivery from conditions outside control. |
| One of several viable routes can satisfy the outcome | OR alternatives; select or validate one route | Prevents every possible enabler becoming mandatory. |
| Far-future work is uncertain, near-term boundary is known | Rolling wave | Keeps path visible without fabricating detail. |
| New evidence invalidates one assumption or requirement changes | Targeted partial re-plan | Preserves still-valid accepted evidence and limits churn. |

## 5. Worked examples

### Example A — a Goal that should skip formal milestones

**Goal:** Add a CSV export for one existing report, preserving the current authorization boundary.

**Observable outcome and consumer:** An authorized report user can request the CSV and open the resulting file.

**Criteria:** Correct rows and headers; authorization is unchanged; export errors are returned through the existing API; a deterministic test compares the export to the report result.

The prerequisite path is obvious: the existing report query and authorization already exist; one new export action transforms the query result; one focused test verifies output and denial behaviour. There is one consumer and one tightly coupled deliverable. Use two ordinary Tasks if needed (implementation and test), linked directly to the Goal. Do not invent “CSV subsystem”, “export capability”, and “release-readiness” milestones when none creates a separate consumer/value boundary. This is the intended proportionality stop case.

### Example B — a multi-capability, multi-branch Goal where milestones help

**Goal:** Deliver a securely connected, deployable Goal Memory MCP that lets the owner manage Goals/Tasks, append and retrieve durable source-grounded memory, and recover interrupted work.

**Final consumer/result:** The owner connects ChatGPT to the deployed endpoint and can use native tools to create/read Goal and Task state, retrieve persisted memory with provenance, and resume after an interrupted operation.

Working backwards from that result reveals several necessary capability outcomes rather than one long implementation chain:

| Candidate milestone | Value and consumer | Key predecessor/evidence boundary |
|---|---|---|
| Authenticated target and Goal bootstrap | The MCP client can authenticate to the actual service and read the correctly scoped Goal bootstrap; the first real consumer is ChatGPT/tool discovery. | Goal Memory-owned runtime identity, configured auth/principal mapping, target deployment/readiness. Earliest run: authenticate, call goal.bootstrap, and read back the exact Goal/criterion data in that same target run. |
| Durable Goal/Task control state | Native tools can create/revise/start/checkpoint/close Tasks while preserving owner decisions, revisions and idempotency; the next consumer is the coordinator and every successor window. | Goal Memory-owned PG schema/roles/migrations, authorized scope, Task DAG/claim and domain-event transaction behaviour. Evidence includes a real transaction/readback at the target, not a fake adapter alone. |
| Durable memory append and source-grounded retrieval | A model can append memory and immediately retrieve the accepted text/provenance; the next consumer is Goal/Task reasoning. | Same Goal Memory-owned store, scope/ACL, idempotent append, lexical indexes and bounded retrieval. Semantic/BGE projection is a separate capability where required by the accepted architecture and can be developed on an independent branch after canonical append works. |
| Interrupted operation recovery and cross-window continuity | A successor resumes from the last accepted checkpoint without duplicating an uncertain write; the consumer is the next execution window. | Existing Task/claim/checkpoint records, operation receipts, preferred workspace binding and real restart/reconnect/readback tests. |
| Release and owner connection | The owner can connect to the target and use the integrated product. | The previous required paths are integrated, target readiness and operational runbook are verified, and the owner performs the manual ChatGPT connection/verification step. |

The Goal is not one linear list. Auth/target readiness, durable control records and memory persistence have shared infrastructure but distinct consumers; once their real prerequisites are satisfied, control-state and memory slices can progress in parallel. Recovery consumes the canonical Task/operation evidence across them. The earliest useful real run is deliberately small—authenticated goal.bootstrap plus same-run PG readback—not a wait for the full BGE pipeline, all tools or all documentation. Later milestone acceptance still requires its own applicable integration/target/output evidence; the first run does not accept the whole Goal.

This graph also exposes what is not a milestone: choosing an SDK, adding one migration, writing one unit test, or opening a Launcher window are Tasks/implementation activities or execution attempts. They do not independently deliver a capability to the next consumer.

### Example C — a material scope change and a partial re-plan

**Original scope:** Goal Memory supports one owner/project scope on the target. Authenticated bootstrap, PG migration packaging, lexical memory retrieval and the basic Goal/Task tool contract have accepted evidence.

**Change:** The owner makes cross-project tenant isolation a mandatory acceptance criterion for the same deployed service.

This is material because the consumer/guardrail changes: every read, search result and mutation must be confined to the authenticated tenant/project, and denial must not disclose cross-scope existence.

Re-plan only the affected graph:

1. Revise the Goal/criterion revision with the new isolation statement and observable denial/readback tests.
2. Work backwards from “no caller can observe or mutate another tenant's Goal, Task or memory”. Identify the necessary principal→tenant mapping, membership/revocation source, DB query/write scoping, memory retrieval filter and owner-control authorization. Keep unknown target grants or row-security behaviour as bounded validation work, not assumed facts.
3. Update the Auth/authorization and PG isolation milestones plus their dependent Task/contract-test/target-run edges. Add the cross-tenant positive/negative same-run readback.
4. Preserve still-valid evidence for packaging, protocol, service liveness and features that are demonstrably scope-independent. Do not re-open them merely because the Goal revision changed.
5. Supersede or revise only affected open acceptance items with reasons and history. Re-check the whole Goal graph for coverage and orphan paths before proceeding.

A non-material edit to the wording of an unchanged CSV criterion, by contrast, does not justify a decomposition revision.

## 6. Rules for Goal Memory and requirements handed to GM-0530

GM-0530 should formalize the method in the existing versioned Goal decomposition/architecture artifact and existing cross-Goal Task DAG:

1. Record the applicability/skip decision and rationale; do not force milestones on a simple Goal.
2. For applicable Goals, begin with the external outcome, actual consumer, mandatory criteria and guardrails; challenge each predecessor for necessity or material risk reduction.
3. Separate required outcomes from Tasks/activities, external assumptions, optional enablers and alternative routes; merge shared prerequisites and retain true parallel branches.
4. Validate backward causality and forward feasibility, coverage, ownership, constraints and earliest runnable slice; reject cycles and orphan criteria/components/Tasks.
5. Represent milestones as structured sections linked to existing criterion refs, Task goal_alignment and native run receipts. Derive acceptance from evidence; do not add a milestone table/store/status, new scheduler/queue, iteration counter, progress percentage or milestone_id copied into each Task.
6. Keep distant milestones coarse and refine the nearest actionable horizon; do not postpone the earliest safe target/debug run.
7. Define material-change triggers and targeted partial-replan semantics. Preserve still-valid accepted evidence; retain superseded history; do not rebuild unaffected branches.
8. Have goal.review report applicability, plan freshness, trigger and affected paths; have task.next follow the existing DAG while leaving independent READY paths runnable.
9. Keep the verification ladder explicit: document/review, local, integration, target run, same-run output/domain readback and semantic acceptance are distinct evidence levels.
10. Cross-link GM-0527 for project-wide DAG semantics and existing GM-0401/0413/0501/0505/0518 for Goal/Task/review, contract tests, multi-window continuity and evidence trace. No new method registry, milestone store or experiment service is needed.

## 7. Finding, limitations and task disposition

**Finding accepted for GM-0542:** a lightweight, product-usable method is the combination of (a) backward outcome/precondition reasoning, (b) explicit predecessor/successor DAG logic, (c) a forward consistency/coverage pass, and (d) proportionate rolling-wave detail and targeted re-planning. The applicability gate is essential: milestones exist only where they expose a real capability/value boundary or materially reduce risk; a small direct-output Goal should remain Goal→Task.

**Limits:** the cited USAID, GAO, NASA and HM Treasury material is drawn from development-programme, public-sector schedule, aerospace programme and government business-case contexts. These sources support the individual reasoning practices, not a universal software-milestone standard. The algorithm and the direct-Goal→Task stop rule are the synthesis for Goal Memory and must be formalized/accepted in GM-0530, not treated as an already implemented runtime feature.

**No new Task required:** the architecture consumer is GM-0530; project-wide DAG semantics are GM-0527; tests, continuity and evidence-trace gaps are already assigned to GM-0501, GM-0505 and GM-0518. This analysis creates no distinct implementation or test requirement beyond those existing owners. GM-0542 is accepted for its own research deliverable only. GM-0530 remains OPEN until its own architecture artifact is written, read back and accepted. GM-0015 and other runtime work remain independently CHECKPOINTED/OPEN; this research does not imply live PG/Kaggle/deployment acceptance.

## 8. Sources and provenance

1. **USAID Office of Food for Peace**, *Policy and Guidance for Monitoring, Evaluation, and Reporting for Development Food Security Activities, v2.0*, May 2020, Chapter 2 §2.1.1–2.1.2, printed pp. 17–18. Definitions of pathways, preconditions, outputs, outcomes, rationale and assumptions; backward identification of preconditions from Goal; review when new evidence or context changes assumptions.
   https://pdf.usaid.gov/pdf_docs/PA00WM4H.pdf
2. **U.S. Government Accountability Office**, *Schedule Assessment Guide: Best Practices for Project Schedules*, GAO-16-89G, December 2015, Best Practice 2 “Sequencing All Activities”, “Predecessor and Successor Logic”, printed pp. 26–28. Covers dependency logic, serial/parallel paths, external dependencies and avoiding circular/redundant logic.
   https://www.gao.gov/assets/gao-16-89g.pdf
3. **NASA Office of the Chief Financial Officer**, *NASA Schedule Management Handbook*, Revision 2, effective 15 March 2024, §5.5.11 “Schedule Detail” / “Rolling Wave”, printed pp. 94–95. Defines progressive elaboration, near-term discrete detail, distant summary/planning packages, and the warning not to defer detail that is already known.
   https://www.nasa.gov/wp-content/uploads/2024/09/schedule-management-handbook-20240315-update.pdf
4. **HM Treasury**, *Proportionality: Guidance for business cases*, published 28 October 2026, §§1.1–2 and §10 “Keep proportionality under review”. Effort should reflect scale, cost, complexity and risk; revisit the judgement as more becomes known.
   https://www.gov.uk/government/publications/developing-proportionate-business-cases/proportionality-guidance-for-business-cases
5. **HM Treasury**, *Guidance on developing business cases for projects and programmes*, updated 30 June 2026, Action 22 “Prepare the outline plan for delivery” and Actions 23–25. The outline plan is progressively integrated and covers outcomes, milestones, dependencies, sequencing, resources and change management.
   https://www.gov.uk/government/publications/guidance-on-developing-business-cases/guidance-on-developing-business-cases-for-projects-and-programmes

**Goal Memory source alignment:** master architecture §§48–54; lifecycle model v7 scenarios G242–G300; accepted GM-0541 artifact (blob 8ddb36f9fcc793d6216d219dbbc7911dbf18eb02); canonical Task DAG semantics GM-0527; existing Goal/Task/attempt/checkpoint and control contracts. These remain the normative product authorities; external sources are method inputs, not replacements.

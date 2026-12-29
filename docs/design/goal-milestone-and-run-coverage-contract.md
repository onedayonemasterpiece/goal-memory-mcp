# Goal decomposition, outcome-first milestone graph and engineering-iteration contract

| Field | Value |
|---|---|
| Task | GM-0530 / P0 / [ARCHITECTURE] |
| Status of this artifact | Architecture decision; implementation, target acceptance and Goal achievement are not implied |
| Canonical repository | onedayonemasterpiece/goal-memory-mcp |
| Canonical branch and source checkpoint | main / 6fbc44ac61f4e50a0fe49ffbf05d84e24155192f |
| Date | 2026-12-30 |
| Parent inputs | GM-0541 source/coverage analysis; GM-0542 backward-planning research; GM-0527 project-wide Task DAG; GM-0531 component discovery/reuse |
| Normative authority | Current Goal Memory architecture and lifecycle model, plus accepted Goal/Task/attempt/control contracts |

## 1. Decision

Adopt a proportionate, outcome-first decomposition for Goals whose delivery has multiple meaningful capability boundaries, non-obvious dependencies, material uncertainty, or significant runtime/security/resource risk. Do not impose milestones on every Goal.

For a Goal that warrants milestones, use this sequence:

1. State the final externally observable outcome, actual consumer, mandatory criteria and guardrails.
2. Work backwards from that outcome, asking what must already be true for each predecessor result to be achieved. Keep only necessary or materially risk-reducing capabilities.
3. Represent real AND prerequisites, OR alternatives, shared prerequisites and parallel branches in the existing project-wide Task dependency DAG.
4. Make a forward consistency pass from the verified current state. Confirm causality, feasibility, ownership, proof, constraints and a viable path to the earliest useful vertical slice.
5. Keep the whole critical path visible but refine only the nearest actionable horizon. Do not delay the first safe target run while polishing distant design.
6. Re-plan only affected paths after material outcome, scope, criteria, constraint, dependency or evidence changes; preserve still-valid accepted evidence and immutable history.

This combines backward necessity reasoning, predecessor/successor graph discipline, forward completeness checking, proportionality and rolling-wave detail. It does not adopt a universal project-management framework or fixed milestone hierarchy.

The canonical representation is a versioned Goal decomposition artifact, linked to the existing Goal revision, acceptance-criterion/guardrail references, canonical Task revisions and native execution receipts. Milestones are structured sections in that artifact. They are not a second Task backlog or a new runtime subsystem.

## 2. Keep the concepts distinct

| Concept | Meaning | Not equivalent to |
|---|---|---|
| Goal | Owner-scoped final outcome, scope, mandatory criteria, guardrails and authoritative outcome evidence | A Task list, milestone or release |
| Milestone | An independently verifiable capability/value slice with a real consumer and a defined proof boundary | A bundle of activities or a fixed calendar phase |
| Task / WorkItem | One bounded artifact, code change, experiment, review, test or operational action | The Goal or milestone itself |
| Execution attempt / window | A disposable worker run that may complete only part of a Task and may disappear | A Task or engineering iteration |
| Engineering iteration | Observe → falsifiable hypothesis → smallest differentiating change/experiment → applicable checks → target run where required → terminal evidence and same-run output/domain readback → next conclusion | A chat window, commit, test count or status report |
| Phase | Optional broad roadmap grouping | A required milestone level |
| Release | A separately evidenced delivery/deployment boundary | Proof that the Goal is achieved |

Multiple Tasks and multiple windows may contribute to one milestone. A Task may support more than one Goal only through the existing revision-scoped Goal-link model (GM-0527); it remains one canonical Task, one attempt lineage and one artifact. Neither Task completion nor milestone acceptance automatically marks the Goal achieved.

## 3. Applicability: when to use milestones

### 3.1 Direct Goal → Task is the default for a small Goal

Skip formal milestones when all of the following hold:

- one clear externally observable result or a small set of tightly coupled results;
- one obvious consumer and one bounded deliverable;
- few dependencies, with an obvious path already represented by the Task DAG;
- a direct verification path and low material uncertainty/risk;
- intermediate capability labels would not improve sequencing, ownership, risk reduction or proof.

Record a concise applicability decision and why direct Goal → Task is sufficient. Do not invent a milestone merely to make the plan look complete.

### 3.2 Use outcome-first milestones when complexity changes delivery

Milestones are justified when one or more of these materially affects the path:

- several independently useful capabilities or consumers must converge;
- multiple prerequisite branches, shared dependencies or cross-component contracts exist;
- an unverified assumption can change architecture or sequence;
- runtime, identity, security, persistence, restore, artifact-size, resource or provider constraints must be proven at a specific boundary;
- no single Task or direct test can establish the final outcome.

The number of tasks, repository size, number of agents or duration of the Goal is not by itself a reason to create milestones. The test is whether a milestone exposes a real value/capability boundary or materially reduces risk.

## 4. Backward-then-forward decomposition procedure

Apply this procedure only after resolving the authoritative current Goal revision, owner criteria and guardrails.

### Step A — State the end condition

Write one falsifiable outcome statement and identify:

- who consumes the result and what they can do when it exists;
- the primary observable outcome/metric, measurement source, population and freshness where relevant;
- each mandatory criterion and its authoritative source/revision;
- negative constraints and guardrails, including security, privacy, data integrity, resource and cost boundaries;
- what is explicitly outside the Goal.

Do not use a count of Tasks, commits, windows or milestones as the Goal metric.

### Step B — Walk backwards one result at a time

For each result in the path, ask: “What must already be true for this result to be achieved?” Continue until reaching the verified current state, a bounded external assumption, or a separately owned dependency.

For every candidate predecessor, ask whether the outcome could be achieved without it. Keep it only when it is:

1. a necessary precondition for a mandatory outcome/criterion; or
2. an alternative or enabling route that materially reduces a named risk, cost or time-to-proof.

Classify each item explicitly:

- **Required capability/outcome:** independently useful result consumed by a later component or criterion.
- **Task/activity:** a bounded action that creates or tests something; not a milestone unless its output itself is a capability boundary.
- **Assumption/external condition:** outside the Goal team's direct control; make the uncertainty and distinguishing probe visible, not a fictional implementation Task.
- **Optional enabler:** useful but not required; do not put it on the mandatory critical path.
- **Alternative route:** a genuine OR path; preserve the choice and its selection evidence instead of treating both alternatives as mandatory.
- **Shared prerequisite:** one capability consumed by multiple branches; model it once and link each consumer.

Do not convert every plausible activity into a milestone. Merge common prerequisites. Retain true independent paths.

### Step C — Build the dependency graph

Use the existing project-wide, acyclic, all-of Task DAG for Task prerequisites. Goal membership is not a dependency edge. Use GM-0527 semantics:

- one canonical Task has at most one owning Goal and may have explicit revision-scoped supporting-Goal links within the same project;
- a shared deliverable is not cloned per Goal;
- dependency edges are project-wide, including cross-Goal edges;
- every prerequisite must be accepted before its dependent Task is eligible;
- cycles and cross-project edges are rejected by the existing graph contract;
- independent runnable branches remain eligible when another branch is blocked.

The decomposition artifact explains capability-level causal relationships. Task dependencies remain authoritative for executable ordering. Do not add a second milestone DAG or duplicate task queue.

### Step D — Make a forward consistency pass

Starting from verified current state, check that:

- every mandatory Goal criterion and guardrail maps to at least one milestone or direct Task;
- every proposed milestone has a real consumer/value, deliverable and acceptance boundary;
- every critical component has a current source/version pin, interface/data contract, owner and prerequisite;
- every critical dependency is represented and the graph is acyclic;
- every material NFR/constraint is attached to the earliest boundary where it can be tested;
- every critical uncertainty has a falsifiable hypothesis and the cheapest useful distinguishing experiment;
- every runtime-dependent milestone has an executable target/run recipe and same-run output/domain readback;
- each accepted milestone unlocks a concrete next capability or completes a mandatory Goal criterion;
- no critical component, mandatory criterion, Task or proof boundary is orphaned from the final outcome.

A plan is incomplete when it contains a valid-looking DAG but no causal path from its first capability to the final Goal outcome. Conversely, do not force optional cleanup or unrelated maintenance onto that path.

### Step E — Refine the nearest useful horizon

Keep distant required capabilities at summary level, with known constraints and dependencies retained. Define the next actionable slice precisely enough to execute: deliverable, consumer, dependencies, owner, distinguishing test, safe run boundary and evidence readback.

Do not hide already-known details behind “rolling wave”. Do not wait for the full future plan before delivering the earliest safe vertical slice. A short real run that can falsify the riskiest assumption is often more valuable than another broad design pass.

### Step F — Re-plan only when material evidence warrants it

A targeted decomposition review is required on:

- Goal activation / first review;
- a material change to outcome, consumer, scope, owner MUST, criterion, guardrail or constraint;
- a new runtime/security/capacity/provider failure that changes a dependency or component boundary;
- a falsified hypothesis or target run that invalidates a prerequisite or sequencing assumption;
- an incompatible component, API, source revision or ownership change;
- acceptance of a milestone when it changes the remaining critical path;
- the existing Goal review cadence when the current plan has become materially stale.

A wording correction, ordinary execution window, heartbeat, small test fix or Task completion that leaves the path unchanged does not trigger a wholesale rebuild.

For a material change: compare old and new Goal/criterion revisions; identify the changed outcome/criterion; walk backwards to its necessary prerequisites and forward through affected dependent milestones/Tasks; preserve unaffected accepted evidence; revise, split, merge or supersede only the affected open work; retain old revisions and reasons; then re-run the full coverage/orphan check. Never silently rewrite an accepted result or re-open unrelated branches.

## 5. Canonical milestone representation

A milestone is a structured section in the immutable/versioned Goal decomposition artifact. The artifact is linked to the applicable Goal revision and existing criterion, guardrail, Task and run evidence references.

Each milestone section contains:

| Field | Required content |
|---|---|
| Value / capability | What working capability or proven precondition becomes available |
| Consumer | The next component, role or user who can use the result |
| Deliverable | Exact source/artifact/configuration/data/output, with revision or digest where applicable |
| Criteria | Observable acceptance criteria and negative guardrails, linked to authoritative Goal criterion refs |
| Composition | Existing component/version pins, adapters, interface/data contracts and any justified new code |
| Dependencies | Necessary preceding capability outcomes and canonical Task prerequisite refs; distinguish AND from genuine alternatives |
| Cross-cutting constraints | Earliest applicable auth/identity, security, privacy, data, size, runtime, resource, backup/restore and rollback constraints |
| Accountability | One accountable owner for the capability, suitable implementers and verifier; use existing roles and permissions |
| Verification ladder | Exact local distinguishing test, integration test, target-runtime run and same-run output/domain readback as applicable |
| Run recipe | Target identity, source/artifact pin, safe inputs, expected observable, operation/request identity, terminal receipt and exact readback |
| Next consumer | The capability or mandatory Goal criterion that this result enables |

### 5.1 Identity and state

- The Goal revision and exact decomposition artifact revision/SHA identify the plan used for a decision.
- Existing criterion/guardrail refs are the coverage identity. The same refs are used by Task goal_alignment and by the milestone section.
- Existing Task IDs/revisions, attempt/checkpoint records and native operation/run receipts remain the execution identity.
- Milestone progress/acceptance is derived from those linked records and evidence. It is not a separate mutable status row.
- A plan change must have an immutable revision and a reason. Keep the prior artifact and its accepted evidence addressable.

Do not introduce a milestone table/store, milestone.status, milestone queue, milestone scheduler, iteration registry, run-planner service, independent milestone tool, new role registry, or milestone_id copied into every Task. Do not create a second backlog. If a later implementation audit proves the existing Goal revision and evidence references cannot express a necessary link, extend the existing canonical record minimally and update its contract; do not create a parallel authority.

### 5.2 Acceptance rule

A milestone is accepted only when its defined deliverable is available to its named consumer and all mandatory criteria, guardrails and applicable verification steps have authoritative evidence.

- Document/architecture-only capability: canonical artifact readback plus the independent review required by its risk/acceptance contract. Do not invent a Kaggle run.
- Local software contract: focused test/format/type/lint result against exact source revision.
- Integration capability: real components interact in the stated isolated/test environment.
- Runtime-dependent capability: exact target/source pin, operation/run identity, terminal successful status and same-run output/domain readback.
- Semantic/user outcome: the resulting records, passages, decisions or user-visible artifact meet the stated meaning/quality criterion, not merely exist.

A pushed commit, queued/running provider operation, generic COMPLETE status, local mock PASS or file-exists check is not a substitute for the applicable later evidence level. Synthetic fixtures must be labelled synthetic and never represented as live PostgreSQL/Kaggle/provider proof. Missing or contradictory evidence remains UNKNOWN in the evidence/reason; do not invent a milestone terminal success or a manual-wait status.

## 6. Engineering iteration and real run boundaries

Each consequential increment follows the same evidence loop:

1. Read the latest authoritative source, Task/attempt/checkpoint and operation/run receipt relevant to the hypothesis.
2. State the problem and falsifiable hypothesis; include alternatives only when they genuinely compete.
3. Predict what observation would support and what would reject the hypothesis.
4. Make the smallest differentiating change or experiment.
5. Run the relevant local and integration checks.
6. For runtime-dependent capability, run the exact safe target operation through its authorized existing route.
7. Reconcile the original operation identity; obtain terminal provider/application status and read back output/domain records from that same run.
8. Update the hypothesis conclusion, Task evidence and only the affected plan path; identify the next differentiating change/run.

The verification ladder is cumulative, not interchangeable:

| Level | What it proves | What it does not prove |
|---|---|---|
| Local | Code/contract works for the checked input and synthetic boundary | Real target permissions, PG persistence, provider availability or deployment |
| Integration | Real components connect and satisfy the stated test boundary | Production target readiness or final user outcome |
| Target runtime | Exact real target executed the pinned source/artifact and reached terminal state | Semantic correctness of outputs unless read back |
| Same-run output/domain readback | Exact operation produced the expected records/files/passages and provenance | Goal achievement unless all mandatory outcome criteria are met |

For a runtime-dependent milestone, define the smallest safe run early. Capture target identity, source/artifact revision, request/operation/run ID, relevant log/receipt references, terminal status, exact output/manifest/domain-record readback and hypothesis conclusion. If a window disappears after dispatch, the successor reconciles and reads the original run; it does not start a duplicate merely to create activity.

Problem/Hypothesis records and the existing Task/attempt evidence own experiment history. Do not add an Experiment Registry or blocker service. An inconclusive run is a result: choose a different distinguishing experiment. Repeat only when a relevant input/source/target premise changed.

## 7. Derived behavior for goal.review and task.next

### 7.1 goal.review

The read-only review projection should report, from one authorized snapshot:

- Goal identity/revision, owner, current outcome, primary metric/observation freshness and mandatory criterion/guardrail coverage;
- whether formal milestones apply, or the concise reason the Goal uses direct Goal → Task tracking;
- exact decomposition artifact revision/SHA and whether it is current for the Goal/criterion/constraint revisions;
- the material review trigger, if any, and affected criteria, milestones, components and dependent Task paths;
- accepted evidence that remains valid, evidence invalidated by the change, and unresolved UNKNOWNs with authoritative references;
- the nearest incomplete capability and next safe proof boundary, including the closest necessary Task prerequisite;
- independent READY branches that can continue without waiting for a blocked target.

A plan is not stale merely because another window ran or a Task completed. Freshness is assessed against authoritative Goal/criterion/guardrail revisions, component/source compatibility and material run evidence. Report whether targeted re-planning is required; do not silently rewrite the plan in a read operation.

### 7.2 task.next

The existing task.next operation remains read-only and selects only canonical Tasks that pass the existing project-wide DAG, status/revision, authorization, role/capability, claim and resource rules.

When the Goal has a milestone plan, use the decomposition as an ordering/value projection:

- prefer the nearest necessary prerequisite to the next incomplete capability/run boundary on the critical path;
- do not flatten all milestones into one serial chain;
- retain valid independent branches and do not let a blocked prerequisite suppress them;
- evaluate project-wide prerequisites, including cross-Goal dependencies, under GM-0527;
- return the exact Task/revision and the criterion/capability it advances, the unresolved prerequisite(s) and why it is next;
- after a material Goal/decomposition change, select only against current Goal, artifact and Task revisions.

When milestones do not apply, select directly against the Goal criteria and canonical Task DAG. task.next does not claim milestone acceptance, start provider operations, auto-create roles or create a second queue.

## 8. Accountability without role bureaucracy

Use existing project role charters, permissions and recommendation/claim contracts. Do not create permanent agents or a parallel Role Registry.

| Accountability | Responsibility |
|---|---|
| Value Owner / Goal Sponsor | Owns outcome, scope, MUST criteria, metric and guardrails |
| Goal Integrator / Prioritizer | Maintains a coherent path to value, critical path and next runnable proof |
| Solution Architect / Decomposer | Ensures causal/forward completeness, interfaces, NFRs and targeted re-planning |
| Component / Workstream Owner | Delivers the component contract, tests and evidence feed |
| Builder / Runtime Operator | Executes the bounded change and authorized target run |
| Verifier / Reviewer | Checks the exact artifact/revision and the applicable acceptance boundary |

One role may perform several accountabilities on a small reversible Goal. For a consequential architecture or target milestone, verifier independence is preferred where practical. The Value Owner's authority is not delegated to an executor; an executor cannot convert a proposal into an accepted owner decision.

## 9. Goal Memory product graph and existing Task ownership

The current product Goal is: deliver a securely connected, deployable Goal Memory MCP through which the owner can manage Goal/Task/control state, append and retrieve durable source-grounded memory, and recover interrupted work.

The actual graph is capability-based, not one linear sequence:

| Capability boundary | Consumer/value | Existing task and evidence owners | Earliest meaningful proof |
|---|---|---|---|
| A. Authenticated target and Goal bootstrap | A real MCP client can authenticate to the Goal Memory-owned target and read correctly scoped Goal/criterion data | GM-0015/0016 (runtime/auth integration); GM-0204/0205/0206 (health, PG generation/migrations/serving identity); GM-0514/0515/0516 (target and staging readiness); GM-0401 (Goal tools) | Authenticated initialize/list-tools + goal.bootstrap against the actual target, followed by same-run Goal/criterion readback |
| B. Durable Goal and coordination control state | Owner and coordinator can create/revise/review Goals, enforce owner decisions, create/read Tasks, validate the project DAG and continue attempts/checkpoints | GM-0207/0208/0209/0210; GM-0401–0406; GM-0410–0413; GM-0527/0528; GM-0501 | Actual Goal/Task transactions and exact readback, followed by claim/attempt/checkpoint and dependency/reconnect acceptance |
| C. Durable memory and lexical retrieval | A role can append accepted source-grounded memory and immediately retrieve it with exact scope/provenance | GM-0301–0306; GM-0502/0503/0510; GM-0533; GM-0501 | Same-transaction append commit/ACK plus immediate lexical search/readback of the exact memory/source IDs |
| D. Semantic projection and measured retrieval quality | The consumer receives improved semantic/hybrid recall without losing lexical or scope correctness | GM-0307–0310; GM-0504/0506/0517; GM-0531/0539 as applicable | Targeted indexing and blind cross-window retrieval evaluation on an authorized corpus, with metrics and source IDs |
| E. Cross-window continuity and interrupted-write recovery | A successor resumes from durable evidence without duplicating an uncertain operation or losing accepted work | GM-0304/0306; GM-0404–0408; GM-0502/0503/0505/0511/0518 | Interrupt/reconnect/replay test against the actual store and exact Task/operation receipts; no duplicate mutation; readback from successor context |
| F. Release, operations and owner connection | Owner can operate and manually connect the deployed service; health, recovery and runbooks are truthful | GM-0508/0509; GM-0514–0522; GM-0516/0518 | Exact release/source/runtime pins, health/readiness and operator smoke; owner performs the final ChatGPT connection and verifies tool discovery/call |

Boundaries A/B/C have shared Goal Memory-owned PostgreSQL, identity and release prerequisites but distinct consumers. B and C can proceed in parallel once their own prerequisites are satisfied; D depends on durable canonical memory, not on completion of every coordination tool. E consumes durable Task and operation evidence across B/C. F integrates the required paths. The first target proof must not wait for full BGE/hybrid retrieval or every tool.

### 9.1 Current executable baseline

At the canonical source checkpoint listed above, the repository contains a real Python package and small authenticated MCP application shell, with goal.bootstrap as its only registered domain tool. Configuration, sanitized errors, liveness/readiness contracts, ordered/checksummed migrations, a Psycopg migration adapter and runtime-identity migration exist. The README and GM-0541 analysis explicitly distinguish their synthetic/local test boundaries from real target behavior.

Goal/Task persistence and native tools, owner decision handling, canonical memory append/search, BGE indexing, production identity/PG composition, deployment and real target acceptance remain unfinished. The static Markdown register remains a bootstrap backlog, not the runtime Task Register.

The immediate product-critical work must therefore finish and verify the existing Goal Memory-owned PG identity/migration/adapter foundation, then compose the actual Goal/criterion and Task slices and prove the first authenticated target bootstrap/readback. The current register shows GM-0015 and GM-0205 as CHECKPOINTED, not accepted; their exact checkpoint work must be reconciled and resumed rather than restarted or inferred complete. The physical checkout observed for this window is on a different branch with dirty and untracked migration/PG files; those changes are preserved and are not evidence of canonical-main acceptance. No live Goal Memory PostgreSQL/Kaggle/deployment proof is claimed here.

### 9.2 Existing Task mapping — no duplicate work items

| Existing Task | Required use of this contract |
|---|---|
| GM-0207 — Goal record persistence | Persist the canonical Goal identity, owner, outcome, immutable revision, metric definitions/observations and criterion/guardrail mapping. Store/refer to the versioned decomposition with the Goal revision; no milestone table. |
| GM-0401 — Goal tools | get/list/create/review expose the authoritative Goal/metric/criteria state, applicability decision, plan freshness and affected paths. A trivial Goal remains direct Goal → Task. |
| GM-0208 / GM-0402 — Task persistence/tools | Preserve one Task identity and immutable revisions; map Goal criteria through the existing goal_alignment mechanism and the GM-0527 owner/supporting-Goal links. |
| GM-0413 — task.next | Use the project-wide DAG and the decomposition's nearest necessary proof boundary while keeping independent paths runnable. |
| GM-0501 — contract/security tests | Test coverage/orphan detection, direct-Goal applicability, backward necessity vs optional enablers, forward consistency, material partial re-planning, evidence preservation, no false milestone acceptance and target-readback distinctions. |
| GM-0505 — recurring continuity | Prove multiple windows can advance one milestone through distinct accepted work units; verify only material evidence changes trigger review and no window/task count accepts a milestone. |
| GM-0516 — staging endpoint/readiness smoke | Supply the exact authenticated target smoke/readiness evidence for the runtime-dependent deployment boundary. |
| GM-0518 — unified evidence trace | Link Goal/decomposition revision, criterion, component, Task/revision, attempt/checkpoint, operation/run receipt and same-run output/domain readback without conflating IDs or evidence levels. |
| GM-0016 — target PG integration/fault tests | Prove actual Goal Memory PostgreSQL transaction, rollback, concurrency, reconnect and recovery behavior; local fakes remain synthetic. |

These are existing owners in the canonical register. The contract does not create another implementation or test task. Any later observed uncovered requirement must be searched against the current register and linked there before closeout.

## 10. Worked examples

### Example A — a Goal that should skip milestones

**Goal:** Add one validated export command that converts an existing canonical record to a documented JSON format.

There is one user, one CLI consumer, one bounded output, an established serializer and a direct set of validation tests. The Goal can remain direct Goal → Task. Acceptance is the exact CLI invocation and output contract, including negative validation cases. Creating separate milestones for parser, serializer, docs and unit tests would label activities rather than deliver independently useful capabilities.

### Example B — a complex Goal with parallel branches

**Goal:** Deliver a securely connected, deployable Goal Memory MCP that supports native Goal/Task/control tools, durable source-grounded memory and interrupted-work recovery.

The required capability paths are those in §9:

- authenticated target/Goal bootstrap;
- durable Goal/Task/control state;
- durable memory append and lexical retrieval;
- semantic projection/evaluation after canonical memory works;
- recovery and cross-window continuity consuming the canonical state;
- integrated release/runbook and owner connection.

The Goal Memory-owned PG/identity and deployment constraints are shared prerequisites. Control-state and memory slices are separate branches after those prerequisites. The earliest safe target run is authenticated goal.bootstrap plus same-run Goal/criterion readback, not a full BGE deployment. Subsequent memory, Task, recovery and end-to-end proofs are distinct milestones. A local fake may unblock ordinary code/tests but cannot accept a target-dependent boundary.

### Example C — a material scope change and partial re-plan

**Original scope:** one owner/project scope on the target, with authenticated bootstrap, Goal/Task tools and source-grounded memory.

**Change:** tenant isolation becomes a mandatory criterion for the same deployed service.

The new negative acceptance is that a caller cannot observe or mutate another tenant's Goal, Task or memory. Revise the Goal/criterion revision, then work backwards from that requirement to principal→tenant mapping, membership/revocation source, PG transaction/query scope, memory filters and owner-control authorization. Update only the affected authorization, persistence, memory and target-test paths. Add positive and negative same-run readback. Preserve packaging, protocol and unrelated feature evidence only where inputs/authority remain unchanged. Supersede affected open acceptance items with reasons and re-check the complete Goal graph for coverage and orphans. A non-material wording correction with unchanged semantics does not trigger a plan revision.

## 11. Simplicity and alternatives

The person-level value is clear: the owner and each successor window need to see the shortest verified path to a working capability and avoid repeatedly building isolated pieces that cannot be used. The observed product gap is that substantial accepted architecture exists while most domain/runtime capabilities and target proof remain unimplemented; the owner explicitly requires milestone coverage and genuine run/readback boundaries. The root is a missing operational connection between Goal outcomes, criterion coverage, component prerequisites, Tasks and target evidence — not a lack of another task database.

| Candidate element | Existing mechanism checked | Decision |
|---|---|---|
| Structured milestone sections | Versioned Goal artifact, criterion refs, Task goal_alignment and native run receipts | Keep only as the minimal decomposition artifact |
| Task prerequisite ordering | Existing project-wide work_item dependency DAG (GM-0527) | Reuse; no milestone DAG |
| Attempt/run trace | Existing Task/attempt/checkpoint and provider operation receipts | Reuse; no execution-window or iteration registry |
| Hypothesis/experiment history | Existing Problem/Hypothesis and Task evidence | Reuse; no Experiment Registry |
| Progress/acceptance | Existing Goal criteria, Task DAG and run/output evidence | Derive; no milestone status, progress percent or count-based acceptance |
| Goal change review | Existing Goal revision and goal.review contract | Add the specified projection behavior to GM-0401; no new scheduler or review service |
| Critical-path next work | Existing project DAG/task.next plus derived decomposition view | Add the specified selection behavior to GM-0413; no run planner or queue |
| Additional role/lease/agent | Existing role, authorization, claim and worktree contracts | Do not add permanent roles, leases or worktree manager |

### Explicitly rejected alternatives

- A formal milestone hierarchy for every Goal.
- A separate milestone table, status, queue, scheduler, service, tool or ID on every Task.
- A second Task register or duplicate Task per Goal.
- A separate Goal-specific dependency graph that bypasses GM-0527.
- A persisted progress percentage, iteration counter, blocker-age SLA or next-run counter.
- A full multi-year detailed schedule before the first safe vertical slice.
- Treating tests, commits, provider dispatch or completed windows as runtime or Goal acceptance.
- A manual approval/wait queue for normal engineering work.

The necessary structured artifact and its link to existing records satisfy the product requirement. No observed failure justifies another stateful mechanism.

## 12. Coverage and acceptance traceability

| Mandatory product outcome / guardrail | Capability boundary | Existing Task/proof owner | Acceptance boundary |
|---|---|---|---|
| Repeatable authenticated installation/start and truthful health/readiness | A, F | GM-0204/0205/0206, GM-0015/0016, GM-0514–0516 | Real configured target, authenticated MCP discovery and health/readiness |
| Native Goal/Task/control tools with owner authority distinction | A, B | GM-0207/0208/0209/0210, GM-0401–0413, GM-0501 | Typed authorized operations, immutable revisions and exact readback |
| Durable scoped memory with provenance and idempotent append/ACK | C | GM-0301–0306, GM-0502/0503/0510 | Actual Goal Memory PG commit, ACK semantics and immediate lexical readback |
| Source-grounded retrieval and meaningful evaluation | C, D | GM-0306–0310, GM-0504/0506/0517, GM-0533 | Exact memory/source IDs, scope correctness and blind evaluation |
| Reconnect, reconciliation, recovery and multi-window continuity | B, C, E | GM-0304/0306, GM-0404–0408, GM-0501/0502/0503/0505/0511/0518 | Original operation identity, terminal/readback evidence and successor continuation |
| No RKB-owned runtime/store substitution; narrow verified reuse | A–F | GM-0004–0007, GM-0013/0014, GM-0531, GM-0015 | Independent Goal Memory ownership, source-pinned compatibility and target evidence |
| Unit/contract/fault/security/regression and real target acceptance | A–F | GM-0016, GM-0501–0507, GM-0516–0518 | Synthetic/local vs target evidence explicitly separated |
| Setup, runbook, recovery/troubleshooting and owner-only ChatGPT connection | F | GM-0508/0509, GM-0519–0522 | Documented reproducible steps; manual owner connection remains owner action |

No mandatory outcome in this trace is left without an existing Task owner. No orphan implementation branch is created by this architecture. The static task register remains the bootstrap backlog until the canonical runtime Task Register is implemented and accepted.

## 13. Open UNKNOWNs and evidence boundaries

This architecture does not resolve or claim:

- the exact production Goal Memory target, credentials, token issuer/verifier or provisioned principal mapping;
- real Goal Memory PostgreSQL role/grant, generation, migration and restore behavior;
- target service deployment, endpoint exposure, runtime health/readiness or client compatibility;
- real memory persistence/search, BGE worker execution or retrieval quality;
- target fault-injection, reconnect, lost-ACK, cross-window and full same-run evidence trace;
- the owner's manual ChatGPT MCP connection.

These gaps already have owners in GM-0015/0016, GM-0201–0206, GM-0301–0310, GM-0501–0522 and the relevant Goal/Task tasks listed above. They remain UNKNOWN until exact target receipts and readbacks exist. No additional task is warranted by this architecture alone.

## 14. Source pins and precedence

All repository artifacts below were read from the canonical Goal Memory main tree at commit 6fbc44ac61f4e50a0fe49ffbf05d84e24155192f. Owner corrections and current Goal Memory contracts take precedence over external method sources and historical LADENO/RKB examples.

| Source | Exact source pin | Use |
|---|---|---|
| Master Goal Memory architecture, §§9, 12, 19, 48–55, 58 | docs/goal-memory-coordination-mcp-2026-12-27.md; blob cfd82060209497f050b22bedf62bf36e1e7ac55d | Normative Goal outcome, run/readback, milestone, simplicity, separate runtime ownership |
| Goal lifecycle model v7, G242–G300 | docs/goal-lifecycle-modeling-2026-12-27.md; blob 6c0cf8b449436d78e6a3b0052102b75f4fff9261 | Interruption, evidence, coverage, dependency, target-run and Goal convergence scenarios |
| GM-0541 source/coverage analysis | docs/research/goal-milestone-and-engineering-iteration-analysis.md; blob 8ddb36f9fcc793d6216d219dbbc7911dbf18eb02 | Actual implementation/evidence baseline and existing task ownership |
| GM-0542 backward-planning method | docs/research/backward-milestone-planning-method.md; blob 78366fa9ec0d78b04b8ed18f860f90edabee6495 | Applicability gate, necessity test, forward pass, rolling wave and partial re-plan |
| GM-0527 cross-Goal Task/DAG contract | docs/design/cross-goal-task-ownership-and-dependency-model.md; blob f6f5a33935ffcb1e1943271775289f5a2ad1f690 | One canonical Task, supporting-Goal links and project-wide acyclic DAG |
| GM-0531 component discovery/reuse contract | docs/design/component-discovery-and-solution-reuse-contract.md; blob 4740a7a07fca6ce3de849ca6ba3215404433e99e | Existing component reuse/catalog boundary; no duplicate component/solution registry |
| Canonical implementation register | docs/IMPLEMENTATION_TASK_REGISTER.md; blob e9bab5159de29e1b5f9656d8ab98fe365c45f7d0 | Existing task IDs, status, scope and owners |
| Devserver simplicity skill | codex-devcoveer-mcp main, skills/devserver-simplicity/SKILL.md; blob dbc6271eecf2ba12a261bdcf6f009424cc432412 | Avoid mechanisms without an observed uncovered failure; prefer existing canonical stores and one distinguishing test |

External research sources are inputs to GM-0542's synthesis (USAID Theory of Change/preconditions, GAO predecessor/successor logic, NASA rolling-wave planning, HM Treasury proportionality/delivery planning). They do not override Goal Memory's own architecture or authorize importing their governance structures.

## 15. Task disposition

GM-0530 is accepted for this architecture artifact only after its complete canonical-main readback and traceability review. GM-0207, GM-0401, GM-0413, GM-0501, GM-0505, GM-0516 and GM-0518 remain the implementation, test, continuity, target-smoke and evidence-trace owners; their status is not advanced by this document.

No new follow-up Task is required: all actionable implementation, verification, deployment and manual-connection work identified here maps to existing register entries. The P0 checkpointed PG/migration work (GM-0015 and GM-0205) must be reconciled from its exact existing workspace/evidence, not recreated. GM-0545 remains the separate P1 skill-source analysis. This architecture does not create or pre-empt GM-0546's skill-routing decision.

No code was changed and no unit/runtime/Kaggle/PG test was run for this document task. No production deployment, external MCP connection or Goal achievement is claimed.

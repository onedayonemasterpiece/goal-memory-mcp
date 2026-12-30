# Recurring gap analysis and dependency-to-outcome traceability audit

| Field | Value |
|---|---|
| Task | GM-0556 — [ANALYSIS] |
| Result | Accepted source audit; implementation remains open |
| Canonical source branch | `main` |
| Source checkpoint | `6ef261c9269397edbecc472d88edf0cb73870aaf` |
| Task register blob | `a5cff1869856c2bc948191faec7a25ded46917e0` |
| Date | 2026-12-30 |
| Next task | GM-0557 — recurring gap-analysis and dependency-lineage architecture |

## 1. Executive conclusion

The owner requirement in master architecture §10.6 is **designed but not implemented as an executable product capability**. It requires two views over the same authoritative Goal/Task state: (1) gap analysis from outcome and mandatory criteria to work and evidence, and (2) dependency-to-outcome tracing from prerequisite roots through dependent Tasks to the outcome. It also requires automatic, proportionate recurring review through the existing Goal coordinator, with material-change triggers, bounded analysis Tasks, deduplication/catch-up and explicit finding dispositions.

The current bootstrap task register is structurally healthy: **120 task rows, 460 prerequisite edges, one root (`GM-0001`), zero dangling dependency references and zero cycles**. All 119 other rows are reachable from that root. This proves only that the static register's dependency graph is connected and acyclic. It does **not** prove that the tasks cover Goal criteria, that the root unlocks a product capability, or that accepted outputs have a path to the Goal outcome: the static register has no machine-readable Goal/criterion alignment, task revisions, attempt evidence or milestone instance.

The runtime limitation is unambiguous in current source: `src/goal_memory_mcp/runtime.py` fixes the registered domain tool list to `("goal.bootstrap",)`; the server test asserts the same single-tool registry. Goal record schema/read helpers exist in part, but the Task/work_item store, project-wide Task DAG, `goal.review`, `task.next`, recurring gap analysis and a runtime trace projection are not present on this source checkpoint. No live Goal Memory target, production PG, Kaggle run, deployment or domain readback was exercised in this analysis.

**Recommendation for GM-0557:** design one composite, bounded analysis Task with two separately reported sections (outcome/criterion gaps and dependency lineage), using one coherent source snapshot. Run a cheap due/freshness check on each normal recurring Goal wake-up; perform the bounded full analysis on activation/first review, a material revision/evidence change, or a proportionate periodic due boundary. Reuse the current recurring Goal coordinator, existing Task lifecycle/revisions/attempts and the one canonical Task Register. Do not add a scheduler, timer, queue, registry, milestone store, second DAG or background worker. The exact freshness/due rule must be justified in GM-0557; current evidence does not justify inventing a fixed minute interval.

All actionable findings map to existing tasks GM-0557/0558, GM-0207/0208, GM-0401/0402/0413 and GM-0501/0505/0518. **No new task ID is necessary.**

## 2. Scope, outcome and authoritative requirements

### 2.1 Product outcome and consumer

The accepted Goal/Milestone contract (§9) states the current Goal Memory product outcome:

> Deliver a securely connected, deployable Goal Memory MCP through which the owner can manage Goal/Task/control state, append and retrieve durable source-grounded memory, and recover interrupted work.

The primary consumer is the owner and the recurring Goal coordinator. The capability map in the accepted contract divides the outcome into six real consumer/value boundaries:

| Capability | Consumer/value | Existing task owners | Earliest meaningful proof |
|---|---|---|---|
| A. Authenticated target and Goal bootstrap | An MCP client authenticates to the Goal Memory-owned target and reads scoped Goal/criterion data | GM-0015/0016; GM-0204/0205/0206; GM-0401; GM-0514/0515/0516 | Real target initialize/list-tools + `goal.bootstrap`, with same-run Goal/criterion readback |
| B. Durable Goal and coordination control state | Owner/coordinator create, revise and review Goals; create/read Tasks; validate dependencies; continue attempts/checkpoints | GM-0207/0208/0209/0210; GM-0401–0406; GM-0410–0413; GM-0527/0528; GM-0501 | Actual Goal/Task transactions and readback, followed by claim/attempt/checkpoint and dependency/reconnect acceptance |
| C. Durable memory and lexical retrieval | A role appends accepted source-grounded memory and retrieves it with exact scope/provenance | GM-0301–0306; GM-0502/0503/0510; GM-0533; GM-0501 | Same-transaction append commit/ACK and immediate lexical search/readback of exact memory/source IDs |
| D. Semantic projection and measured retrieval quality | Consumer gets improved semantic/hybrid recall without loss of lexical/scope correctness | GM-0307–0310; GM-0504/0506/0517; GM-0531/0539 as applicable | Targeted indexing and blind cross-window retrieval evaluation on an authorized corpus, with metrics/source IDs |
| E. Cross-window continuity and interrupted-write recovery | Successor resumes from durable evidence without duplicating an uncertain operation or losing accepted work | GM-0304/0306; GM-0404–0408; GM-0502/0503/0505/0511/0518 | Interrupt/reconnect/replay against the actual store and exact Task/operation receipts; no duplicate mutation; successor readback |
| F. Release, operations and owner connection | Owner operates and manually connects the deployed service; health, recovery and runbooks are truthful | GM-0508/0509; GM-0514–0522; GM-0516/0518 | Exact release/source/runtime pins, health/readiness and operator smoke; owner performs final ChatGPT connection/tool discovery |

These are **capability boundaries in an accepted architecture contract**, not persisted runtime milestone records. The project is sufficiently multi-capability, dependency-heavy and runtime-risky to use outcome-first milestones. The small-Goal direct Goal → Task exception remains normative for other Goals and must not be forced into this project.

### 2.2 Requirement crosswalk

| Source | Normative requirement | Finding |
|---|---|---|
| Master architecture §9.1.1–§9.1.4 | Goal is an observable outcome, with versioned criteria/guardrails and source-grounded evidence; every Task has a causal `goal_alignment` | Design accepted; current bootstrap register does not carry a structured Goal/criterion alignment or Task revision |
| Master architecture §10.6 | Two linked analyses, root → dependent → capability/milestone → criterion/guardrail → Goal, and reverse coverage; regular automatic execution; material-change triggers; bounded Tasks and explicit dispositions | Requirement is explicit; executable path not found |
| Master architecture §§48–49 | Milestones are value/capability slices in the Goal decomposition, not a second store; all mandatory criteria and critical components must have a path; runtime milestones require exact target run and same-run output/domain readback | Design accepted; no current Goal decomposition instance or runtime lineage |
| GM-0530, `goal-milestone-and-run-coverage-contract.md` | Outcome-first backward planning, forward consistency, AND/OR distinction, optional branches, simple-Goal exception, targeted re-plan | Accepted design |
| GM-0550 / GM-0551 | Proportionate recurring outcome review and blocker review through existing Goal/Task/Problem/Hypothesis/Incident/Memory/Component mechanisms | Analysis and architecture accepted; source implementation remains open |
| GM-0105 / GM-0112 / GM-0527 | Task lifecycle, all-of dependency semantics, immutable revision/provenance and revision-scoped owning/supporting Goal links | Accepted design contracts; implementation remains open |
| GM-0408 | Recurring Goal prompt/setup and serial progress contract | Accepted documentation/template; it does not implement `goal.review` or the missing runtime Task graph |

The required edge direction for analysis is **prerequisite → dependent Task**. The stored `depends_on` meaning remains “this Task requires those Tasks”; the analysis must invert that relation for forward consumer traversal. A root is a Task with no incoming prerequisite edge in the selected subgraph (equivalently, no `depends_on` predecessors). “Root” does not mean highest priority or primary goal.

## 3. Source and implementation audit

### 3.1 Pinned source facts

| Source | Current-main pin | What it proves |
|---|---|---|
| Repository | `main` commit `6ef261c9269397edbecc472d88edf0cb73870aaf` | Baseline examined in this audit |
| Master architecture | `docs/goal-memory-coordination-mcp-2026-12-27.md`, blob `0683197431d0da9801d1af89e0454e15a4deef20` | Outcome, owner requirements and accepted architecture |
| Lifecycle model | `docs/goal-lifecycle-modeling-2026-12-27.md`, blob `6c0cf8b449436d78e6a3b0052102b75f4fff9261` | Scenarios G242–G300; model results are design/simulation evidence, not production behavior |
| Goal/Milestone contract | `docs/design/goal-milestone-and-run-coverage-contract.md`, blob `bbb88ab72521f9357d95dcb447f42329a2b048ab` | Applicability, graph rules, proof boundaries and capability map |
| Closed-loop gap analysis | `docs/research/closed-loop-goal-execution-gap-analysis.md`, blob `4fc00ba8ba1390f240b561955d517d71c2e3ea4b` | Previous status/review/blocker gaps and their owners |
| Closed-loop architecture | `docs/design/closed-loop-goal-execution-contract.md`, blob `a85149b4e5c69eb2359891f736da2a6d4f5b7a13` | Task status/next-action and periodic review/blocker integration |
| Task lifecycle contract | `docs/design/task-lifecycle-contract.md`, blob `95b0331927b61efd01898751953bbad8ed2b2e3b` | Task vs attempt/checkpoint/provider operation and recovery model |
| Task register | `docs/IMPLEMENTATION_TASK_REGISTER.md`, blob `a5cff1869856c2bc948191faec7a25ded46917e0` | Static bootstrap backlog and current task dependency edges |
| Recurring prompt/setup | `docs/operations/GOAL_RUN_PROMPT.md`, blob `da0118b6b43c8fb8c1025acb88ccfa45506bb860`; `GOAL_RUN_SETUP.md`, blob `655d52214841ebc77d632b654b0594940c1cd97a` | Existing coordinator path, serial catch-up expectations and owner-connection boundary |
| MCP runtime/server | `runtime.py` blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b`; `server.py` blob `e44b012a3239c45a32ace60a695caed02b4fe0f0` | Fixed `goal.bootstrap` registry and fail-closed injected-adapter composition |
| Goal records migration | `0002_goal_records.sql`, blob `fd0547ae6a97eb1053f4b2edcb2877d0338c0785` | Goal identity/revisions, metrics/observations and acceptance-criteria tables |
| Goal record tests | `tests/test_goal_records.py`, blob `0562e650a69d25b2a5cd5d8d2961d1842da4ca56` | Synthetic transaction-double read tests only |
| MCP tests | `tests/test_mcp_server.py`, blob `266b23a0e8ccd44ddad2eac0cf709ab6686c7710` | Synthetic auth/database tests; fixed registry asserts only `goal.bootstrap` |

### 3.2 Implemented surface versus accepted design

**Present in source:**

- An authenticated Streamable HTTP MCP application composition seam and a fail-closed console entrypoint that refuses to serve without injected trusted identity and Goal Memory database adapters.
- A fixed read-only domain tool, `goal.bootstrap`. The runtime constant is `_REGISTERED_TOOL_NAMES = ("goal.bootstrap",)`; the server test expects exactly that tool.
- A Goal-owned migration bundle. Migration 0002 defines `goals`, immutable `goal_revisions`, `goal_metrics`, append-only `goal_metric_observations` and revisioned `goal_acceptance_criteria`.
- A partial `read_goal_record_details` read helper and synthetic tests for project-scoped Goal/revision/metric/observation/criterion reads.
- Synthetic readiness/auth/adapter contract tests. README explicitly says the production adapter composition and actual target readiness are not proven.

**Not present in the inspected canonical source/migration set:**

- A runtime Task/work_item record store and Task revision/Goal-link/dependency projection.
- A project-wide persisted all-of DAG API or its root/forward/backward lineage projection.
- A persisted/current Goal decomposition instance tied to an active Goal/criterion revision; GM-0530 is a design contract, not a runtime milestone engine.
- Registered `goal.review`, `task.next`, Task read/create/revise/closeout, Problem/Hypothesis/Incident or Memory append/search tools.
- An automatic due analysis Task path, freshness decision, duplicate/overlap reconciliation or runtime finding-disposition workflow.

The goal record migration stores Goal revisions and criteria but is not a Task or milestone store. The accepted architecture intentionally keeps milestones inside the versioned Goal decomposition rather than introducing a separate milestone table. The existence of `goal_acceptance_criteria` does not prove that any current Task references a criterion.

### 3.3 Test and target-evidence boundary

The inspected tests use explicitly synthetic principals, tokens, database adapters and transaction doubles. `tests/test_mcp_server.py` proves local auth/composition behavior and the fixed tool registry; `tests/test_goal_records.py` proves the SQL projection shape against a synthetic transaction double. These are not live PG tests.

No test command was run for this documentation-only analysis. The current commit's GitHub combined status response contained no reported checks (`state=pending`, empty statuses); it is not a green CI result. No production Goal Memory database, Kaggle kernel, deployed endpoint, live MCP client, restore run or same-run domain readback was queried. Those properties remain **UNKNOWN / not yet evidenced**, not failed and not passed.

## 4. Current bootstrap Task graph

### 4.1 Structural inventory

The graph was reconstructed from every task row in the canonical register at the source checkpoint above, treating each listed dependency as an all-of prerequisite and reversing it for traversal.

| Check | Result | Interpretation |
|---|---:|---|
| Task rows | 120 | Static bootstrap register, not runtime Task records |
| Dependency edges | 460 | Parsed from `depends_on` column |
| Root Tasks | 1: `GM-0001` | No prerequisite in the complete register |
| Dangling dependency references | 0 | Every referenced GM-ID exists in the register |
| Cycles | 0 | All 120 nodes were topologically processed |
| Root reachability | 119/119 non-root Tasks | Every Task has a dependency path from `GM-0001` |
| Status distribution | 54 ACCEPTED; 61 OPEN; 4 CHECKPOINTED; 1 READY | Register status labels, not runtime execution receipts |

The current selected Task GM-0556 is READY and all four direct prerequisites are ACCEPTED: `GM-0105`, `GM-0530`, `GM-0550`, `GM-0551`.

### 4.2 Exact dependency sample

The following root-to-task paths are present in the static register (each path is one branch; GM-0556 still requires **all four** direct prerequisites):

| Path | Meaning |
|---|---|
| `GM-0001 → GM-0009 → GM-0105 → GM-0556` | Repository baseline → canonical store discovery → Task lifecycle contract → current audit |
| `GM-0001 → GM-0004 → GM-0103 → GM-0530 → GM-0556` | Transport audit → bootstrap/review tool contract → outcome-first decomposition contract → current audit |
| `GM-0001 → GM-0004 → GM-0103 → GM-0550 → GM-0556` | Existing bootstrap/review contract → closed-loop gap analysis → current audit |
| `GM-0001 → GM-0004 → GM-0103 → GM-0551 → GM-0556` | Existing bootstrap/review contract → closed-loop architecture → current audit |

This is a **Task-to-Task prerequisite sample only**. It is not a proven product path from root to Goal outcome: the current register does not hold a machine-readable owning `goal_id`, criterion refs, Task revision, acceptance evidence ref or persisted milestone/capability link for every row. The current product is one repository-level Goal by context, but context is not a durable typed Goal link.

### 4.3 Orphan and edge taxonomy

| Gap class | Current finding | Disposition |
|---|---|---|
| Dangling dependency | None found in the 120-row static graph | Structurally resolved for this register snapshot; preserve validation in GM-0413/GM-0501 |
| Dependency cycle | None found; all nodes topologically processed | Structurally resolved for this snapshot; keep project-wide cycle/concurrent-edge tests in GM-0413/GM-0501 |
| Root with no downstream Task consumer | No such root in the static dependency graph: its sole root has 119 descendants | This says nothing about a capability/criterion/outcome consumer |
| Task without path to Goal/criterion | Cannot be established from the static register: no complete structured Goal/criterion alignment | OPEN implementation/proof gap in GM-0208/GM-0402/GM-0413 and GM-0501/GM-0518 |
| Mandatory criterion without Task/evidence path | Cannot be computed from an active runtime Goal/decomposition; no such current snapshot was found | OPEN in GM-0207/GM-0401/GM-0558 and GM-0501/GM-0518 |
| Milestone/capability without full path | The six capability boundaries exist in the accepted architecture contract, but there is no persisted Goal decomposition instance to evaluate | OPEN in GM-0207/GM-0401/GM-0558 |
| Missing/stale Task revision or acceptance evidence | Static register rows expose stable IDs/status/dependencies, not runtime revisions/attempt/evidence receipts | OPEN in GM-0208/GM-0402/GM-0501/GM-0518 |
| Cross-Goal owner/supporting links | Designed in GM-0527; not represented in the current static graph or runtime source | OPEN in GM-0208/GM-0402/GM-0413 and GM-0501 |
| Optional/alternative paths | Accepted design distinguishes necessary AND prerequisites, OR alternatives and optional enablers; `depends_on` remains all-of | Preserve the distinction in GM-0557/GM-0558; never encode OR alternatives as several mandatory dependencies |
| Blocked/independent branches | Design requires only affected paths to be re-planned while valid parallel paths continue; current runtime selector is absent | OPEN in GM-0413/GM-0501/GM-0505 |

The static graph has no **structural** dangling edge or cycle. It still cannot certify **semantic** coverage. In particular, a root with many descendants can be an administrative bootstrap task unless the downstream chain has a verified consumer and Goal criterion. Likewise, an unlinked Task cannot be classified as a harmless optional branch or an orphan without its Goal contribution.

## 5. Forward and backward outcome trace

### 5.1 Required trace, when milestones apply

For each mandatory outcome/criterion and each applicable capability milestone, the projection must answer:

1. Which exact Goal revision, MUST criterion/guardrail revision and decomposition artifact revision are authoritative?
2. Which capability/milestone consumes or satisfies that criterion, and what is its real consumer/value?
3. Which Task revisions deliver its acceptance criteria, and what is each Task's owning Goal/contribution? Are supporting-Goal links revision-scoped?
4. Which prerequisite Tasks must be accepted (AND), which are true alternatives (OR), and which are optional enablers?
5. Which roots in the relevant subgraph feed each Task path? Which downstream consumers/results does each root unlock?
6. What exact accepted Task, attempt/checkpoint and target/runtime evidence proves each edge and final outcome? For runtime-dependent milestones, include exact target/source pin, operation/run ID, terminal state and same-run output/domain readback.
7. Which branches remain independent and runnable? Which source/evidence is stale, incomplete or unavailable (UNKNOWN)?

When milestones are not applicable, omit the milestone layer and prove the direct chain **Goal outcome/criterion → Task revisions → prerequisite paths → acceptance evidence**. Do not create artificial milestone labels.

### 5.2 Current product-level mapping

The accepted Goal/Milestone contract gives the capability map and existing task owners in §2.1 above. It is not currently possible to populate the required per-capability criterion/task/evidence edges from runtime records. The correct audit result for those missing links is **UNKNOWN / not implemented**, not an empty graph and not a semantic PASS.

Two examples show why the distinction matters:

- The static path `GM-0001 → GM-0009 → GM-0105 → GM-0556` proves that lifecycle-contract work is a prerequisite of this audit. It does not, by itself, prove which externally testable Goal criterion GM-0001 satisfies.
- The accepted `GM-0530` decomposition contract describes six capability boundaries and their proof expectations. It does not create actual milestone instances or connect the open Tasks to a current Goal revision. The six boundaries must not be reported as six accepted runtime milestones.

### 5.3 Root-to-consumer and task-to-goal conclusions

- At the **static DAG layer**, there is one root and a complete dependency reachability tree/DAG with no invalid edges detected. The graph is suitable input to a future lineage projection.
- At the **Goal alignment layer**, there is no complete runtime `goal_id` / `criterion_refs` / contribution mapping in current records; no root-to-final-outcome proof is available.
- At the **evidence layer**, a Task status in Markdown is not an immutable Task acceptance receipt. A local fake/test, Git commit or Launcher delivery state does not establish a target run or semantic output acceptance.
- A missing source or missing runtime table must remain explicit UNKNOWN with an exact next probe. It must not be collapsed into a zero-task or zero-gap success.

## 6. Recurring automatic analysis: trigger and cadence decision

### 6.1 Alternatives considered

| Alternative | Assessment |
|---|---|
| Run both full analyses on every recurring window | Reject. §10.6 explicitly says not to do an expensive full analysis on every tick; duplicate deep reads waste the window and can produce repeated findings without new evidence. |
| Run gap analysis and dependency trace as two independent recurring Tasks | Not the default. They consume the same Goal/criterion/decomposition/Task-DAG/evidence snapshot; separate scans risk duplicate work and contradictory snapshots. Split only if measured cost or genuinely different cadence/ownership later proves that separation valuable. |
| Trigger only on material revisions | Insufficient alone. It misses time-based staleness, missing evidence that has not changed a revision, and missed review after interrupted windows. |
| Add a new scheduler, timer, queue, registry or worker | Reject. The existing recurring Goal coordinator/Task Launcher is already the owner-declared wake-up path; the requirement explicitly forbids duplicate infrastructure. |
| One composite bounded analysis with a cheap recurring due check | **Recommended.** Both analyses share a snapshot and traversal; their findings remain separately identifiable in one artifact/Task closeout. A cheap summary check can avoid full work when nothing is due. |

### 6.2 Recommended trigger policy for GM-0557

Use the existing recurring Goal lane as the only periodic wake-up. On each normal window, do a bounded read of the current Goal/criterion/decomposition/Task graph revision summary and the latest accepted analysis Task/attempt evidence. Do not deep-read every packet just to decide whether a review is due.

A composite analysis becomes due on:

- Goal activation / first substantive review;
- a material change to outcome, consumer, scope, owner MUST, criterion, guardrail, constraint or milestone applicability;
- a Task revision/dependency/owning-or-supporting Goal change that can alter a required path;
- acceptance of a milestone/capability or a target/run result that changes the remaining critical path;
- a falsified hypothesis, incompatible component/source/owner change or failure that changes a prerequisite/sequence;
- the proportionate periodic freshness boundary defined by the accepted Goal cadence and observed review cost.

Ordinary windows, heartbeats, unchanged Task statuses and minor fixes that leave the path unchanged are not full-analysis triggers. A cheap due check each window is not the same as a full analysis each window.

**Do not pick an arbitrary minute interval in this analysis.** The current repository proves that an existing recurring Goal lane/template exists, but it does not provide production cost measurements for a full graph review or a functioning runtime `goal.review`/Task record that stores accepted analysis evidence. GM-0557 must define the minimum periodic freshness rule from the existing Goal interval, graph/source revision changes, and last accepted analysis Task/attempt evidence. It must not introduce a second timer or invent a universal cadence. If no evidence-based age threshold is available, make the first pass due at activation/material change and use the normal recurring lane to establish the freshness/readback path before setting a periodic threshold.

### 6.3 Duplicate, interruption, catch-up and no-progress behavior

These are architecture inputs for GM-0557, not claims about current implementation:

- **One snapshot:** gap and dependency analysis use the same authorized Goal/decomposition/Task/evidence snapshot. Report source refs/revisions so the result can be reproduced.
- **One Task, two outputs:** use one bounded `analysis` Task with separate gap and trace sections by default. It remains a normal Task in the canonical register; analysis itself neither accepts the Goal nor claims/starts product work.
- **Duplicate/overlap:** before creating work, find an existing open/checkpointed analysis Task for the same goal/scope/source revision set. Continue/reconcile that Task/attempt. Do not create another Task merely because a new Launcher window arrived.
- **Changed source:** if the source revision set changes materially, revise/reopen the existing analysis Task with immutable history or create a distinct Task only when the previous analysis is terminal and the new analysis is a genuinely new bounded deliverable. Use existing Task revision/idempotency semantics, not a new registry.
- **Missed windows:** the next normal Goal wake-up performs due/catch-up reconciliation from canonical Task/attempt evidence. Do not require a separate timer or callback. Reconcile an active/ambiguous provider operation by its original ID; do not replay a side effect just because a worker window disappeared.
- **No progress:** an unchanged source snapshot and unchanged failed experiment must not spawn endless duplicate analysis Tasks. Preserve the finding and its reason, choose a genuinely distinguishing probe or continue an independent runnable Task.
- **Source unavailable:** return an explicit UNKNOWN with exact source/read failure and next safe probe; never report “no gaps” from an unavailable/partial graph.
- **Finding disposition:** each material result is resolved in the same Task closeout as (a) addressed within scope, (b) linked to an existing Task, (c) a new necessary Task created through the normal authorized Task path, or (d) evidence-backed no-follow-up. An analysis report is not a substitute for registering required work.

### 6.4 Finding types the composite analysis should expose

At minimum: orphan mandatory criteria; criterion/milestone without an accepted evidence path; Task without a Goal contribution; root without downstream consumer; dangling, stale, missing or cyclic dependency; unsatisfied all-of prerequisite chain; missing Task/attempt/acceptance/run evidence; stale source or decomposition; cross-Goal link mismatch; invalidly encoded OR/optional dependency; blocked chain with independent work available; and source-unavailable/partial snapshot UNKNOWN.

## 7. Exact owner and implementation crosswalk

| Capability/gap | Existing owner | Current status | This audit's disposition |
|---|---|---|---|
| Goal identity/revision/metrics/criteria persistence | GM-0207 | OPEN; Goal DDL and a synthetic read projection exist, full Goal persistence/write/read acceptance does not | Link; no duplicate persistence task |
| Task/work_item identity/revision/dependency/Goal links | GM-0208, GM-0527 | GM-0208 OPEN; GM-0527 design accepted; runtime Task persistence absent | Link |
| Goal get/list/create/review and plan freshness/affected paths | GM-0401 | OPEN | Link; owns `goal.review` projection |
| Task read/create/revise/closeout and canonical DAG mutation validation | GM-0402 | OPEN | Link |
| Task readiness, all-of graph traversal and `task.next` | GM-0413 | OPEN | Link; owns executable DAG/readiness behavior |
| Recurring coordinator prompt/setup | GM-0408 | ACCEPTED documentation/template only | Reuse; do not create another scheduler or claim `goal.review` runs |
| Review/lineage execution contract and due policy | GM-0557 | OPEN; direct successor to this analysis | Primary next architecture task |
| Automatic composite gap/trace execution | GM-0558 | OPEN; gated on accepted GM-0557 and implementation prerequisites | Link; do not pre-empt the architecture |
| Local unit/contract/fault/security cases | GM-0501 | OPEN | Link; synthetic fixtures must be labelled and separated from target proof |
| Recurring progress, overlap, interruption and freshness acceptance | GM-0505 | OPEN | Link; proves repeated-window continuity, not by interval counts |
| End-to-end evidence trace | GM-0518 | OPEN | Link; connect Goal/decomposition/criterion/Task/attempt/run/output with exact IDs |
| Target PostgreSQL, runtime, recovery and release proof | GM-0016 and GM-0514–0522 as scoped in register | OPEN/CHECKPOINTED by their own rows; not verified in this audit | Keep target gates separate; no live proof claimed |

No new task is created. Gap-analysis policy/architecture is already GM-0557; implementation is GM-0558. Persistence, Goal/Task tools, DAG selection and tests are already assigned. A future new Task is justified only by a materially distinct gap demonstrated after those owners deliver their artifacts or code.

## 8. Proof-level matrix

| Layer | Current evidence | Status |
|---|---|---|
| Designed | Master architecture §§9, 10.6, 48–55; accepted GM-0530, GM-0550 and GM-0551; accepted lifecycle scenarios G242–G300 | **DESIGNED** |
| Implemented | Goal migration/read helper and a fixed `goal.bootstrap` tool; no Task store/DAG/review/automatic analysis surface | **PARTIAL** |
| Local-tested | Existing source includes synthetic Goal-record and MCP auth/readiness tests; this window ran no code tests because the task is a source audit | **SYNTHETIC LOCAL CONTRACT EVIDENCE ONLY** |
| Integration-tested | No verified runtime Goal→Task DAG→goal.review/gap-analysis integration receipt found in current repository evidence | **UNKNOWN / NOT EVIDENCED** |
| Target/live | No real Goal Memory PG/Kaggle/deployment/restore or same-run output/domain readback inspected or executed | **UNKNOWN / NOT EVIDENCED** |
| Goal outcome | No complete criterion→capability→Task→terminal evidence chain can currently be read from runtime state | **NOT ACCEPTED** |

The lifecycle model marks G242–G300 as PASS within its model/scenario context. That is valuable design validation, but it is not evidence that the current MCP runtime, database or live target executes those scenarios.

## 9. Inputs and decisions required from GM-0557

1. **Typed trace response:** source-pinned Goal revision, exact criterion/guardrail refs, applicability reason, decomposition revision, Tasks/revisions, owner/supporting-Goal links, all-of prerequisite edges, root set, optional/alternative annotations, evidence refs, gap taxonomy and UNKNOWN reason/next probe.
2. **Traversal rule:** compute criterion/milestone → required Tasks → transitive prerequisite roots and root → downstream consumer/capability/criterion/Goal paths. Report all required AND paths and preserve separate OR alternatives; do not infer OR from a multi-item `depends_on`.
3. **Single coherent read:** define how Goal, decomposition, Task graph, acceptance and evidence are read from one authorized/fresh snapshot. Identify the existing transaction/store owner; do not add another persistence surface.
4. **Applicability:** per-milestone coverage for complex Goals; direct Goal → Task coverage for small Goals; no artificial milestone instance.
5. **Due/freshness rule:** event/material-revision triggers plus a proportionate periodic due check on the existing recurring wake-up; identify the authoritative evidence for the last accepted analysis and a deterministic catch-up path. Do not select an arbitrary fixed interval without measured reason.
6. **Bounded Task semantics:** one composite analysis Task by default, two report sections, dedupe by existing Task identity/revision/attempt and source snapshot; no status-only completion.
7. **Failure and authority:** source unavailable/partial data is UNKNOWN; owner MUST decisions remain owner-owned; analysis cannot change Goal acceptance, authorize a side effect or block unrelated branches.
8. **Task registration:** register missing prerequisites only via existing Task create/revise/closeout semantics with a Goal contribution, criterion refs, causal rationale, acceptance and explicit dependencies.
9. **Compatibility/test plan:** map Goal persistence GM-0207, Task persistence GM-0208, Goal tools GM-0401, Task tools GM-0402, Task DAG/next GM-0413, recurring prompt GM-0408, and test/trace owners GM-0501/0505/0518. Keep live PG/Kaggle/deployment acceptance distinct from local synthetic tests.

## 10. Explicit finding dispositions

| Finding | Disposition |
|---|---|
| Static register dependency graph has no dangling references/cycles and all Tasks are root-reachable | Resolved for source checkpoint `6ef261c`; no follow-up. Preserve project-wide validation in GM-0413/GM-0501. |
| Static graph does not prove Goal/criterion/milestone/evidence coverage | Covered by GM-0207/0208/0401/0402/0413 and GM-0557/0558; no duplicate Task. |
| Runtime exposes only `goal.bootstrap`; recurring review and Task DAG are absent | Covered by GM-0401/0402/0413/0558; tested/trace acceptance is covered by GM-0501/0505/0518. |
| No explicit arbitrary cadence is justified; §10.6 rejects a new fixed cadence without analysis | GM-0557 must choose the minimal evidence-based due policy using existing Goal cadence/receipts; no new scheduler/cadence task. |
| Need one source-coherent combined gap+trace pass | Recommend one analysis Task with two report sections; GM-0557 decides contract, GM-0558 implements it. |
| Live PG/Kaggle/production behavior unavailable in this source audit | Remains UNKNOWN under existing target/integration owners GM-0016/0501/0505/0518 and deployment owners; no new blocker or owner decision is needed. |
| Devserver simplicity skill applicability | No code change, executor prompt or diff review occurred in GM-0556; no skill procedure applies to this documentation-only source analysis. The current approved skill source was checked: codex-devcoveer-mcp `main` commit `935af2f505f12467fd8335ea148e51d749c8e0df`, `skills/devserver-simplicity/SKILL.md` blob `dbc6271eecf2ba12a261bdcf6f009424cc432412`. Read it before any later code-change planning. |

## 11. Acceptance and next action

**GM-0556 is complete as an analysis artifact.** It establishes the current static DAG facts, distinguishes them from missing product-level lineage, source-pins the implementation gap and proof boundary, recommends a composite pass and proportionate due-check approach, and maps every material finding to an existing canonical Task owner. No code change, test pass, live PostgreSQL/Kaggle operation, deployment or Goal achievement is claimed.

**Next actionable Task: GM-0557 (P0 OPEN).** Define the normative recurring gap-analysis and dependency-lineage contract using the inputs in §9, then independently review and read back the canonical artifact. GM-0558 remains OPEN and must not be treated as authorized/accepted implementation until GM-0557 is accepted.

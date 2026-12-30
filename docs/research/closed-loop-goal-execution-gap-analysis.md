# Closed-loop Goal execution: task-state, outcome-review and blocker-unblocking gap analysis

| Field | Value |
|---|---|
| Task | GM-0550 / r1 / P0 / [ANALYSIS] |
| Status of this artifact | Source-grounded analysis; acceptance does not imply implementation or runtime acceptance |
| Canonical repository | onedayonemasterpiece/goal-memory-mcp |
| Branch / inspected source checkpoint | main / caa7e0dcc3dab70a86f3859c23e2be3efaca84dc |
| Date | 2026-12-30 |
| Parent / discovery | Direct owner request, 2026-12-30 |
| Output | docs/research/closed-loop-goal-execution-gap-analysis.md |
| Dependent architecture task | GM-0551; remains OPEN until this analysis is published and read back |

## 1. Executive conclusion

The three requested behaviors are substantially specified across accepted contracts, but they are not implemented as a working Goal Memory MCP execution loop on current main.

1. **Task-state liveness:** GM-0105 defines a finite eight-value Task lifecycle and separates logical Task, attempt, checkpoint and native Launcher/provider operation. GM-0103 and GM-0112 explicitly keep UNKNOWN in evidence, not in the Task status vocabulary. The design has useful next-action and reconciliation rules, but it does not yet provide one exhaustive per-status projection contract that always returns the exact authoritative reason, responsible boundary and deterministic next action for every nonterminal status. More importantly, current source has no Task persistence, lifecycle handler, status validator, attempt/claim writer or Task read projection. The register is a static bootstrap backlog, not an executing Task service.

2. **Outcome-first periodic review:** GM-0530 and GM-0542 define the backward-then-forward decomposition method, simple-Goal exception, material-change triggers and affected-path-only replanning. The active persistent Launcher Goal prompt contains a periodic reprioritization cadence (at least every three completed windows) and material-event triggers. However, the generic accepted Goal run template does not invoke goal.review, the current MCP registers only goal.bootstrap, and neither the Goal review nor recurring review behavior has local, integration or target acceptance. An active 20-minute Launcher schedule is evidence of orchestration configuration, not evidence that the Goal path is actually reviewed on each required trigger.

3. **Proactive blocker review:** GM-0112 specifies typed Problem/Hypothesis lifecycle and evidence rules; GM-0530 and lifecycle scenarios G277–G286 specify source validation, competing falsifiable explanations, alternative-route search, cheapest distinguishing experiments, no unchanged retries and independent-branch progress. GM-0531/0532/0534 provide useful component, role-suitability and incident-context contracts. The missing piece is the integrated proactive review sequence and executable orchestration: current runtime has no Problem/Hypothesis/Incident/Component/Memory tools or records, and no goal.review/task.next/recurring path to perform that work.

**Decision:** do not add another service, status registry, scheduler, queue, role, blocker table, experiment registry or backlog. GM-0551 is the smallest existing architecture integration point. Its implementation and verification crosswalk is already represented by GM-0401, GM-0402, GM-0412, GM-0413, GM-0209, GM-0410, GM-0501, GM-0505 and GM-0518. No new task ID is warranted by this audit.

## 2. Scope, evidence rules and source checkpoint

### 2.1 Source authority

The task was registered by commit 38ccc01788d229ece5ff992fa574e95afa65bf6f. At that commit, GitHub returned register blob 6e2b59ddbd32d6f5de58e632a22074b25116cda2, matching the blob supplied in the task request. Main had subsequently advanced to caa7e0dcc3dab70a86f3859c23e2be3efaca84dc. The current main register blob was a2b3ef1afca2bf6cbb019ec6bd762c0662cd2c0b. The current GM-0550 row was re-read from that newer main and still had status READY; its scope and dependencies remained the registered scope. No stale task row was used as authority. The later main commit b66df71aab687429e5222ad23bf01368bb75825a added only a Worklog edit (continuation/goal-memory-coordination-mcp/WORKING_MEMORY.md); compare confirms none of the register, source, tests or task contracts audited here changed. The publication parent is that newer commit.

The current tree contains no separate GM-0550 packet file. The current register row is the task-specific contract; docs/TASK_PACKET_TEMPLATE.md supplies the common packet/closeout requirements.

The approved devserver-simplicity policy was read before planning from codex-devcoveer-mcp main, skills/devserver-simplicity/SKILL.md, Git blob dbc6271eecf2ba12a261bdcf6f009424cc432412. Material rule applied: use the existing authority and smallest integration point; do not add state, services, timers, queues, retry loops or gates unless an evidenced uncovered failure requires them and a distinguishing test can prove the need. This is a research-only task, so no product code change was made.

### 2.2 Physical project and write-safety evidence

The connected DevCoveer project probe resolved /home/dev/projects/goal-memory-mcp. The only tool-addressable physical checkout was on branch chatgpt/gm0204-health-readiness-20261229 at HEAD 946c486d8d6031bdd6d0a246f5ed0b205b5d22ef, not current main. It had six tracked files with unstaged changes and four untracked files; no staged changes or merge conflicts were reported. The local root AGENTS.md had SHA-256 c2330809740c2b56d3d8da3d6d1b540941afca640f763a383d2856504d80cf4b. The local workspace was not cleaned, reset, stashed, switched or edited. Publication therefore uses the GitHub Git Data API as a fast-forward from the freshly re-read canonical main head; it does not consume, overwrite or silently replace that dirty checkout.

Current main root instructions: AGENTS.md, blob 4a141198c2aec531f0ab02b781ee700efbe7bc6c. Common execution/closeout sources: docs/TASK_WINDOW_CONTRACT.md, blob 6a439ee048a8a8aeb587fdfa43071efde03f2e53; docs/TASK_PACKET_TEMPLATE.md, blob bcacae4f1fb9eaf2a25fb28975a943926ef987e6.

### 2.3 Evidence vocabulary

The matrix distinguishes five claims that must not be collapsed:

- **Designed:** accepted or current normative contract says what must happen.
- **Implemented:** current main executable source actually exposes the relevant record, operation or projection.
- **Locally tested:** checked-in tests exercise current code with local or synthetic adapters.
- **Integration tested:** the real Goal Memory application is composed with the real required adapters and the end-to-end operation is read back. An in-process TestClient with synthetic fakes is not target integration.
- **Target/live verified:** exact live Goal Memory target, PG/runtime/provider/Launcher receipt and same-run output/domain readback establish the property.

A design row, scenario-model PASS, task-register status, local commit, launcher enqueue or current Launcher schedule does not promote a claim to a higher evidence level.

### 2.4 Exact source pins (Git blob IDs)

All source identifiers below are Git blob IDs fetched from canonical main at caa7e0dcc3dab70a86f3859c23e2be3efaca84dc, unless the row explicitly names another repository.

| Source | Git blob |
|---|---|
| AGENTS.md | 4a141198c2aec531f0ab02b781ee700efbe7bc6c |
| docs/TASK_WINDOW_CONTRACT.md | 6a439ee048a8a8aeb587fdfa43071efde03f2e53 |
| docs/TASK_PACKET_TEMPLATE.md | bcacae4f1fb9eaf2a25fb28975a943926ef987e6 |
| docs/design/mcp-bootstrap-contract.md (GM-0103) | c868d94da7c98ce1e0a4a07410bd4492d9f854f6 |
| docs/design/task-lifecycle-contract.md (GM-0105) | 95b0331927b61efd01898751953bbad8ed2b2e3b |
| docs/design/control-tool-contract.md (GM-0112) | e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 |
| docs/design/goal-milestone-and-run-coverage-contract.md (GM-0530) | bbb88ab72521f9357d95dcb447f42329a2b048ab |
| docs/design/role-suitability-and-coverage-contract.md (GM-0532) | a20adcb46292693ebbe568b9e2d2b6e4ea42b5f1 |
| docs/design/goal-memory-runtime-architecture.md (GM-0014) | 99149bdab79550d2ab88a6e0f77e9d32645f92ff |
| docs/design/canonical-record-mapping.md (GM-0102 / GM-0527) | 87ff34b5495dd38023a1febc9a9cff059f1d6d60 |
| docs/design/devcoveer-development-execution-integration-contract.md (GM-0544) | 7d63143ff0c88f77a67219e82c2db859dcee6c87 |
| docs/design/incident-aware-execution-context.md (GM-0534) | c04d020f4366949b4097084a5d262a45da4860d9 |
| docs/goal-memory-coordination-mcp-2026-12-27.md | cfd82060209497f050b22bedf62bf36e1e7ac55d |
| docs/goal-lifecycle-modeling-2026-12-27.md | 6c0cf8b449436d78e6a3b0052102b75f4fff9261 |
| docs/research/goal-milestone-and-engineering-iteration-analysis.md (GM-0541) | 8ddb36f9fcc793d6216d219dbbc7911dbf18eb02 |
| docs/research/backward-milestone-planning-method.md (GM-0542) | 78366fa9ec0d78b04b8ed18f860f90edabee6495 |
| docs/operations/GOAL_RUN_PROMPT.md | da0118b6b43c8fb8c1025acb88ccfa45506bb860 |
| docs/operations/GOAL_RUN_SETUP.md | 655d52214841ebc77d632b654b0594940c1cd97a |
| src/goal_memory_mcp/server.py | e44b012a3239c45a32ace60a695caed02b4fe0f0 |
| src/goal_memory_mcp/runtime.py | 0468698095d2ee5ffc23864b26e73461c5c6bc4b |
| src/goal_memory_mcp/postgres.py | 946ed9329056ad26d1e3e638c8aeab29abe20380 |
| src/goal_memory_mcp/migrations.py | 8b52c3636e92538511cbf9cfa33b03aaecec8b8d |
| src/goal_memory_mcp/migrations/0001_runtime_identity.sql | d5047d772332612801e0b35d697083118a508bec |
| src/goal_memory_mcp/migrations/0002_goal_records.sql | fd0547ae6a97eb1053f4b2edcb2877d0338c0785 |
| tests/test_mcp_server.py | 266b23a0e8ccd44ddad2eac0cf709ab6686c7710 |
| tests/test_goal_records.py | 0562e650a69d25b2a5cd5d8d2961d1842da4ca56 |
| tests/test_migration_frontier.py | 8dee6a1f9da3719ed782e3ee4cc535206af226a0 |
| tests/test_migrations.py | 0ff9531c72b1cda82c77ed8b356c253d58afa315 |
| tests/test_postgres.py | 52212a2dcfb4765c050b638d0755e0c14b489da4 |

The source/test symbols that establish the negative implementation finding are exact: runtime.py contains _REGISTERED_TOOL_NAMES = ("goal.bootstrap",), the create_server goal_bootstrap tool registration, and the GoalMemoryDatabase protocol with read_bootstrap/read_readiness only; server.py main refuses to run without injected RuntimeAdapters; postgres.py has read_goal_record_head/read_goal_record_details but no Task/Problem/Hypothesis projection; migration 0002 defines only goals, goal_revisions, goal_metrics, goal_metric_observations and goal_acceptance_criteria.

Relevant checked-in test functions: tests/test_mcp_server.py::test_streamable_http_rejects_bad_tokens_and_resolves_verified_identity, test_liveness_is_independent_of_unready_database_and_worker, test_readiness_reports_only_sanitized_generation_schema_and_tool_state, test_readiness_sanitizes_adapter_errors, test_entrypoint_requires_adapters_instead_of_serving_empty_registry and test_entrypoint_uses_loopback_streamable_http_with_injected_adapters. tests/test_goal_records.py covers current-revision/project scoping, missing/cross-project rows, metric/observation/criterion provenance and skipping detail reads when the Goal is missing/out of scope. The migration/frontier and PostgreSQL test files cover migration integrity, connection/attestation and generation fencing using synthetic adapters. None tests Task status or the three closed-loop behaviors.

### 2.5 Precedence when reconciling master-architecture §§33–38 and 42–56

The master document is read in its current main revision, blob cfd82060209497f050b22bedf62bf36e1e7ac55d, but several early placement statements are historical context rather than a safe substitute for later accepted decisions. In particular, §34's in-Goal-only dependency graph is superseded by the canonical project-wide acyclic DAG in GM-0102/GM-0527; §§35–37's MAYAK-only per-task window/active-holder dispatch assumptions must not be copied as an invariant for the current recurring Goal lane; and §43's old “only on Kaggle” placement is not a reason to block provider-independent local research/tests or use RKB-owned infrastructure. GM-0014 now defines one standalone Goal Memory application and one Goal Memory-owned PostgreSQL target; it names a dedicated Goal Memory Kaggle target only as a candidate, with provider/endpoint/deployment acceptance still UNKNOWN. The live recurring Goal read in this task reports device desktop, not the old MAYAK-only path. The current prompt and GM-0544 route contract use DevCoveer for bounded development operations, distinct from the deployed Goal Memory runtime.

The durable requirements from §§33–38 and 42–56 remain relevant: typed Task/review work, no overlapping write owner, stable native operation identities, evidence-bearing closeout, explicit priority, read-only task.next with real blocker reasons, complete task.list, action dispositions after substantive work, and no new scheduler/queue/worker/review service. GM-0105/0112/0530/0534 are the current normative refinements.

## 3. Source-pinned coverage matrix

### 3.1 Behavior 1 — defined Task state and executable next action

| Evidence level | Current evidence and finding |
|---|---|
| Designed / contracted | **Strong but not fully operationalized.** GM-0105 defines OPEN, READY, IN_PROGRESS, CHECKPOINTED, WAITING_EVIDENCE, BLOCKED_OWNER, ACCEPTED and SUPERSEDED, with entry conditions and allowed progress. It explicitly rejects task.failed and says interruption/missed heartbeat/Launcher creation do not equal acceptance. GM-0103 requires task.get/list/next and continuation context to distinguish persisted status, computed readiness, blockers, reasons and next safe action. GM-0112 requires typed mutations, immutable revisions, idempotency receipts and explicit error semantics. |
| Implemented on current main | **Absent for Task state.** runtime.py registers only goal.bootstrap; GoalMemoryDatabase has only bootstrap/readiness read ports. postgres.py contains Goal-record reads, not Task/attempt/checkpoint/claim reads or writes. Migration 0002 creates Goal, Goal revision, metric, metric observation and acceptance-criteria tables only. No Task status enum/constraint, Task table, attempt, checkpoint, Problem or Hypothesis record is present in the two shipped migrations. |
| Locally tested | **No Task lifecycle tests exist in current source.** tests/test_mcp_server.py has six in-process tests for authenticated bootstrap, liveness/readiness and entrypoint behavior; it explicitly expects the registered tool list to be [goal.bootstrap]. tests/test_goal_records.py tests synthetic scoped Goal/metric/observation/criterion reads. tests/test_migrations.py and tests/test_migration_frontier.py use fake transactions for migration and frontier behavior. None validates Task statuses, per-status next action, claims, attempts, provider reconciliation or closeout. |
| Integration tested | **UNKNOWN / not evidenced.** No real Task/Goal review composition, live PG Task record or Task tool was found. The current server entrypoint fails closed when production adapters are not injected. |
| Target / live verified | **Not verified.** No Goal Memory PG Task rows, Task MCP calls, claim/attempt receipts, Task readback or deployed application were exercised in this analysis. The external Launcher can expose its own delivery/job state, but that is not a logical Task status. |

### 3.2 Behavior 2 — periodic outcome-first review and affected-path replanning

| Evidence level | Current evidence and finding |
|---|---|
| Designed / contracted | **Strong.** GM-0530 and GM-0542 define final externally testable outcome, actual consumer, mandatory criteria and guardrails; necessary predecessor outcomes; optional enablers/alternatives; shared prerequisites and parallel DAG paths; a forward consistency pass; simple-Goal direct Goal→Task applicability; activation/material-change/invalidated-assumption/acceptance review triggers; affected-path-only replanning and evidence preservation. GM-0103 defines goal.review; GM-0401 and GM-0413 are the named implementation owners. |
| Implemented on current main | **Only the operator prompt/routine is partly present.** The current persistent Goal prompt asks for backlog reprioritization at least every three completed windows and immediately after a major finding, failure, dependency change or finished milestone. Its milestone section instructs outcome-first decomposition and material-change partial replanning. The accepted generic GOAL_RUN_PROMPT.md / GOAL_RUN_SETUP.md define bootstrap, reconciliation, one bounded serial unit and work discovery. However runtime.py has no goal.review handler and only registers goal.bootstrap; the Goal DB adapter has no review projection. No executable versioned decomposition or affected-path replan is implemented. |
| Locally tested | **No review/replan tests.** Goal record tests verify synthetic Goal, metric and criterion reads only. Current MCP server tests confirm bootstrap is the only registered tool. GM-0501 and GM-0505 are OPEN and explicitly own the missing contract and recurring-review tests. |
| Integration tested | **UNKNOWN / not evidenced.** No run shows the persistent Launcher window invoking goal.review, reading the current decomposition/criterion graph and persisting a partial replan. No same-run Goal/plan/Task readback exists. |
| Target / live verified | **Only the Launcher cadence is live-observed.** At the time of this audit, the persistent Goal goal-memory-mcp was enabled/active, on lane main, interval 20 minutes, run_count 97; recorded last_started_at was 2026-12-30T09:33:45.091Z and next_launch_at was 2026-12-30T09:53:45.091Z. This verifies schedule configuration/status only. It does not show that any specific window called goal.review or completed backward coverage/replanning. No live MCP or PG evidence exists. |

### 3.3 Behavior 3 — proactive evidence-based blocker review and unblocking

| Evidence level | Current evidence and finding |
|---|---|
| Designed / contracted | **Substantial constituent contracts; orchestration incomplete.** GM-0112 defines Problem/Hypothesis create/revise/resolve/evaluate semantics, competing falsifiable explanations, exact experiment identity and evidence-backed supported/rejected/inconclusive verdicts. GM-0530 defines the hypothesis/experiment loop. GM-0531 defines Component Catalog discovery and Solution Memory boundaries; GM-0532 defines advisory role/capability suitability and exact no-fit output; GM-0534 defines a bounded, fresh, scoped Incident context projection. Lifecycle G277–G286 and G291–G293 cover capability-denial verification, searching/reusing existing tools, alternative authorized routes, competing hypotheses, cheapest distinguishing experiments, no unchanged retries and continuing independent branches. |
| Implemented on current main | **Absent as an integrated Goal Memory capability.** runtime.py exposes only goal.bootstrap. postgres.py and the shipped SQL contain no Incident/Problem/Hypothesis/Component/Memory records or projections. No component.search/get/record, memory.search/append, incident.*, problem.* or hypothesis.* handler is registered. No recurring blocker-review orchestration exists in the source. |
| Locally tested | **No blocker workflow tests.** tests/test_mcp_server.py and tests/test_goal_records.py do not exercise blocker evidence, hypothesis alternatives, authorized-route search, experiment selection or Problem/Hypothesis updates. GM-0501 is OPEN for relevant synthetic contract/security cases. |
| Integration tested | **UNKNOWN / not evidenced.** No composed MCP + Goal Memory PG + component/memory/source adapters were exercised to validate a blocker, compare alternatives, conduct an experiment and update one canonical Problem/Hypothesis/Task chain. |
| Target / live verified | **Not verified.** No target blocker record, live evidence probe, alternative provider/tool route, experiment receipt, or persisted/read-back Problem/Hypothesis/unblock Task was examined in this window. |

## 4. Behavior 1 detail — state vocabulary is not enough

### 4.1 Keep four lifecycles separate

| Object | Authority | What it answers | Must not be presented as |
|---|---|---|---|
| Logical Task | Goal Memory Task Register / current Task revision | What work remains, its acceptance criteria, dependencies and stable status | A window status, provider state or UNKNOWN |
| Epistemic evidence | Exact authoritative source + observation/freshness metadata | What is known, unknown, stale, unavailable, ambiguous or conflicting, and why | A Task status such as UNKNOWN or FAILED |
| Execution attempt | Task attempt record with Task revision, claim and native execution reference | Which bounded window/run tried to advance the Task and what durable work it produced | The Task itself or the provider's state machine |
| Launcher/provider operation | Native Launcher/provider ledger and original operation/request ID | Whether the external action was not sent, queued, sent, running, terminal, ambiguous or reconciled | A copied Task status or proof that a Task was accepted |

GM-0103 explicitly says UNKNOWN is not a Task status; its reason must distinguish source unavailable, no receipt, stale observation, ambiguous attempt, not configured and not applicable. GM-0112 adds not checked and conflicting evidence. The Launcher task-status contract has its own delivery vocabulary (for example queued/claimed/sent/read/opened/needs_review/expired/failed/blocked). Those labels describe Launcher delivery or provider work, not Goal Memory's logical Task. In particular, needs_review must never be copied into Task.status.

### 4.2 Contract status/next-action crosswalk and remaining precision gap

The following is the interpretation that GM-0551 should make normative in one response matrix. It does not add states.

| Task status | Contract entry / authoritative reason | Responsible boundary | Deterministic next action expected |
|---|---|---|---|
| OPEN | A required dependency, input, capability/role, authority or other precondition is not satisfied. The exact unmet prerequisite and current source/revision must be returned. | The actual dependency Task, input/source owner, capability boundary or owner requirement that is unsatisfied. | Resolve/verify that exact prerequisite, or perform the single named investigation Task that makes it satisfiable; keep independent READY work available. |
| READY | All required dependencies are ACCEPTED and current execution prerequisites are available. | The current Task revision and the authorized executor/claim boundary. | Start or safely resume through task.start using the expected Task/claim revision; task.next itself remains read-only. |
| IN_PROGRESS | A current attempt owns the relevant write target under current Task/claim/workspace revision guards. | That exact attempt/claim plus its native Launcher/provider operation where applicable. | Continue the same safe attempt; after interruption, reconcile original attempt/operation/checkpoint receipts before starting another. |
| CHECKPOINTED | At least one durable work-unit checkpoint has been read back, but acceptance remains incomplete. | The current Task revision, latest verified checkpoint and attempt. | Resume at the first unverified work unit; do not repeat already accepted checkpoint units. |
| WAITING_EVIDENCE | A named provider/source receipt or readback is outstanding; the operation identity is known. | The authoritative provider/Launcher/source receipt boundary, not a generic “waiting” state. | Read/reconcile that exact operation and source; retry only when the original native evidence establishes a safe retry under the same idempotency identity. |
| BLOCKED_OWNER | An actual owner-only decision, permission or manual action is the sole blocker; its exact action and affected scope are recorded. | The authenticated owner/authority boundary. | Present the exact decision/action to the owner; continue independent Tasks and safe preparation. Do not use for ordinary missing evidence or unverified capability claims. |
| ACCEPTED | Every acceptance criterion has addressable evidence, artifact readback and terminal closeout disposition. | Canonical Task closeout transaction and domain_events receipt. | No further action on that revision; later regression is a new revision/corrective Task. |
| SUPERSEDED | Authorized revisioned decision identifies replacement and reason; history remains. | The superseding Task/decision and immutable history. | Follow the replacement Task or reasoned terminal disposition; never revive the old revision silently. |

The lifecycle contract gives status meanings, entry conditions, legal progress and resume semantics. The bootstrap contract calls for exact blockers/reasons and a continuation packet with one next safe action. However neither contract currently pins a complete mandatory field set for every nonterminal state: exact reason/source revision, responsible boundary/owner, next action, whether the action is automatic or owner-only, and the independent-branch disposition. This is a **design-completion gap**, not a reason to create a ninth status. GM-0551 should close it by defining one exhaustive matrix consumed consistently by task.get/list/next/continuation_context and closeout validation.

The most sensitive states are:

- OPEN must not hide a missing prerequisite behind a generic blocked label.
- IN_PROGRESS must be interpreted using attempt/claim/native receipt evidence; a missing heartbeat or lost window is not proof of death.
- WAITING_EVIDENCE must name the source and original operation identity. A transient lookup failure is UNKNOWN, not provider failure and not permission to send a duplicate operation.
- BLOCKED_OWNER is the sole intentional owner-action boundary. It is valid only when the real decision/authority/manual action is exactly identified; normal engineering analysis, evidence retrieval or task decomposition must not be pushed to the owner.
- No task.failed, task.unknown or Launcher-derived Task state is needed. A terminal failed attempt returns the logical Task to CHECKPOINTED or READY only after receipts establish which transition is safe.

## 5. Behavior 2 detail — existing review cadence and actual execution are different

### 5.1 What is already covered

GM-0530's accepted contract defines the decision and data model:
- Start at the externally testable outcome, actual consumer, mandatory criteria and guardrails.
- Work backwards one result at a time; ask whether the outcome can be achieved without each proposed predecessor, retaining only necessary or materially risk-reducing prerequisites.
- Separate required capability from optional enabler, alternative route and unverified assumption.
- Merge shared prerequisites; represent real AND/OR and parallel branches in the existing DAG.
- Make a forward pass from verified current state through causal dependencies, owners, evidence and earliest useful vertical slice.
- Use direct Goal→Task for a small, bounded, clear-output Goal with few dependencies and an obvious verification path; explicitly record why formal milestones were skipped.
- Review on activation/first review and material outcome/scope/consumer/criterion/guardrail/dependency/constraint changes, invalidated assumptions, or acceptance that changes the remaining path. Use existing review cadence when the plan has become stale.
- Recompute only affected predecessor/dependent paths, preserve still-valid accepted evidence, and retain superseded history and reasons. A normal window or non-material wording change is not a whole-plan re-decomposition trigger.

GM-0542 gives the stepwise method and examples. The Goal prompt currently active in the Launcher adds a recurring execution instruction: re-evaluate backlog/critical path at least every three completed windows and immediately after a major finding, failure, dependency change or finished milestone. Its dedicated milestone block tells the executor to apply outcome-first decomposition and material-change partial replanning. GM-0408's accepted template/setup provide serial progress and window recovery; GM-0505 explicitly owns recurring review/multi-window acceptance.

### 5.2 What is missing

The live prompt cadence currently re-evaluates prioritization and blockers, but there is no evidence that the window calls a functioning goal.review endpoint or returns a persisted plan revision/affected-path set. The generic GOAL_RUN_PROMPT.md is a reusable operating template; it does not name a goal.review call or implement the GM-0530 review projection. GM-0103/GM-0530 specify goal.review as a read-only projection, but the code does not register it. The source therefore does not close the chain:

Goal current revision + criteria/guardrails + last material evidence
→ goal.review applicability/freshness/coverage
→ affected predecessor and dependent DAG paths
→ revise only affected open Goal/Task revisions
→ task.next on the current DAG
→ artifact/attempt/target evidence and same-run readback.

No persisted decomposition, criterion-to-milestone link, or Goal→Task alignment is present in the current migrations or current code. GM-0530 is an accepted architecture contract, not a runtime milestone engine. GM-0401 is explicitly OPEN and owns goal.review/applicability/plan freshness/affected paths; GM-0413 is OPEN and owns current-DAG task.next behavior. GM-0505 and GM-0518 are OPEN and own recurring and end-to-end evidence proof.

## 6. Behavior 3 detail — blocker records exist in design, proactive behavior does not

### 6.1 Reuse the accepted record and source contracts

The accepted design already separates the necessary facts:

- Incident: a real observed production/live signal and its timeline/impact/recovery evidence. GM-0534 adds a bounded, authorized, fresh context projection; absence or stale evidence remains UNKNOWN.
- Problem: the causal defect or unresolved condition, exact symptoms/impact, affected domain/Incident links, source evidence and root-cause confidence. Problem revisions preserve competing explanations.
- Hypothesis: one falsifiable claim with rationale, assumptions, predicted observations and the experiment/evidence that distinguishes it from alternatives. Multiple competing hypotheses may coexist.
- Component Catalog: owner-curated versioned cards, exact source/version pins and bounded search/get. The static DevCoveer reuse catalogue is navigation-only, not Goal Memory's typed catalog or narrative Solution Memory.
- Solution Memory: narrative, source-grounded working solutions through the existing Memory append/search boundary; it is not a Task backlog or a second blocker store.
- Role suitability: advisory evidence-based fit/continuity/availability; a role recommendation does not claim a Task or replace an owner decision.
- Native provider/Launcher records: exact request/job/operation IDs and terminal evidence, not a copied blocker status.

The control-tool contract requires evidence-backed Problem resolution; a commit or closed Incident alone is insufficient. Hypothesis evaluation must cite the exact experiment and evidence; inconclusive selects the next distinguishing experiment or retains an explicit gap. GM-0530's engineering iteration loop reads the latest authoritative source and receipt, states a falsifiable hypothesis and alternatives, predicts supporting/rejecting observations, runs the cheapest useful differentiating experiment, records the verdict and changes only the affected path.

Lifecycle G277–G286 are particularly direct: verify an exact capability/auth/resource claim; search for an existing tool/API before declaring it absent; preserve exact 403 evidence and search permitted routes; distinguish absent file from an incomplete manifest/run/path check; maintain competing hypotheses; do not repeat an unchanged experiment; treat inconclusive as a result and select a different experiment; create one narrow unblock Task while independent branches remain runnable. G291–G293 require the new runtime evidence to update the hypothesis and correction Task, reconcile a prior operation instead of duplicating it, and run a changed candidate only against its exact premise/target.

### 6.2 What is missing from the operating loop

The accepted contracts specify records and several read projections, but they do not yet define one proactive recurring sequence that:
1. revalidates the evidence behind every material open blocker before trusting its current story;
2. challenges the first stated root cause rather than anchoring on it;
3. searches existing authorized Memory, Component Catalog, code/tools and alternate routes before concluding no capability exists;
4. records competing falsifiable hypotheses and the least-cost observation that distinguishes them;
5. runs or registers that experiment through an existing authorized path, then updates the same Problem/Hypothesis revisions with the exact receipt and verdict;
6. creates or revises one precise unblock Task only when a distinct deliverable is necessary; and
7. leaves unrelated runnable DAG branches available.

GM-0534 contributes Incident relevance/freshness, not a proactive Problem/Hypothesis workflow. GM-0532 contributes advisory executor suitability, not automatic assignment. GM-0531 defines component discovery, but its implementation GM-0539 is still OPEN. Narrative Memory implementation/search work remains in GM-0303/0305/0306 and is not live. Problem/Hypothesis persistence and tools remain GM-0209/GM-0412 OPEN. No existing runtime tool can yet perform this loop.

## 7. Failure, overlap, interruption and no-progress cases

| Case | Required behavior already designed | Actual evidence / gap |
|---|---|---|
| Window disappears before/after checkpoint | Successor reads current Task revision, attempts, checkpoints and native operation receipts; resumes at first unverified unit; does not repeat durable work. | GM-0105 specifies this; no Task/attempt/checkpoint code or live resume receipt. GM-0405/0406/0511 and GM-0505 own implementation/continuity proof. |
| Provider operation sent, response lost or still running | Reconcile by original operation/request ID. QUEUED/SENT/RUNNING/ambiguous never authorizes a duplicate effect; completed output can be read into a checkpoint. | GM-0105/0112 specify this; runtime does not integrate a provider ledger. The external Launcher lane is live-configured, not proof of Task-level reconciliation. |
| Launcher delivery ambiguous / needs_review / expired | Keep Launcher delivery state in its own ledger. Check the original job/chat/operation identity; do not map it to Task.failed/UNKNOWN or create a replacement effect without safe reconciliation. | Launcher status vocabulary is separate from logical Task; this audit did not query a specific product operation or prove Task reconciliation. |
| Two windows overlap or an old window resumes | One writer per protected target through existing Task/claim/workspace revision guards; stale write rejected. If not proven, target remains read-only; independent work proceeds. | GM-0105 and GM-0112 define CAS/claim/revision semantics. Implementation/test owners GM-0210/0404/0406/0016/0501/0505/0511 remain open. No Task claim code exists on main. |
| No READY Task | Explain exact blockers; choose a concrete unblock/research Task only if it causally advances the Goal; preserve other independent READY work. | GM-0103/0105 define task.next behavior and GM-0413 is open. Current runtime has no task.next. |
| Repeated no-progress on the same unit | Change decomposition or execution strategy; do not blindly retry the unchanged oversized unit or repeat an experiment with unchanged relevant inputs/identity/version. | GM-0105 §8 and lifecycle G283/G285 specify this. No executable no-progress policy or test is present. |
| Blocker claim is “no access/tool/data” | Verify the exact account, identity, permission, resource, path, manifest and source before treating the claim as a blocker; search existing safe routes. | G277–G280 specify the distinguishing checks. No live Problem/Hypothesis or capability-search workflow is implemented. |
| Competing hypotheses or inconclusive evidence | Preserve alternatives and predicted observations; choose a cheap distinguishing probe; inconclusive is not failure and does not stop independent work. | GM-0112/0530 and G282–G285 specify this; no Hypothesis API/experiment orchestration is registered. |
| One real prerequisite remains blocked | Create/update one narrow unblock Task and continue independent branches. | G286, GM-0413, GM-0505 specify this; current Task DAG/selection is not implemented. |
| Material Goal change invalidates one path | Recompute only affected predecessors/dependents; preserve valid accepted evidence and superseded history. | GM-0530/0542 specify this; goal.review/Task revisions are not yet implemented. |

## 8. Smallest integration recommendation for GM-0551

GM-0551 should define the cross-contract operating sequence, not a new subsystem.

**Use the existing recurring Goal lane as the trigger and the existing read/write tools as the work surface:**

1. On activation/first review, on each material outcome/criterion/guardrail/consumer/dependency/constraint or evidence change, after an acceptance that changes remaining work, and at the current proportionate periodic review cadence, the recurring Goal window reads the current Goal/Task revisions and exact receipts.
2. Call the existing read-only goal.review projection (once implemented by GM-0401). It reports Goal outcome/criterion/guardrail coverage; simple-Goal applicability or current milestone/decomposition revision; freshness and material trigger; affected criteria/components/DAG paths; Task statuses/reasons/next actions; current blockers and linked Problem/Hypothesis/Incident evidence; and explicit UNKNOWNs. It must not mutate, claim or dispatch.
3. For each material blocker due for review, validate the original source/receipt and its freshness. Search the already-authorized Component Catalog and narrative Memory APIs where relevant; inspect existing code/tools and authorized alternative routes. Treat access/tool/data assertions as hypotheses until exact probes support them.
4. Keep distinct competing explanations in the existing Problem/Hypothesis records. State predicted supporting/rejecting observations and select the cheapest safe distinguishing experiment. Do not rerun an unchanged experiment; reconcile an ambiguous original provider operation before any new effect.
5. Update the existing Problem/Hypothesis revision with source/operation identity, observation, verdict and next action. When a distinct unblock deliverable is required, create/revise one Task in the single canonical Task Register with exact evidence, owner/capability, dependency and acceptance proof. If the Problem is resolved, close it only after authoritative non-reproduction evidence. Record an explicit no-follow-up disposition when appropriate.
6. Invoke task.next on the current Goal/plan/Task revisions. It must retain the blocked reason and show independent executable branches. The next recurring window continues the existing Task/attempt from durable checkpoints and native receipts.

**Precise architecture outputs GM-0551 should add:**
- one exhaustive Task status/transition/reason/responsible-boundary/next-action matrix, using only GM-0105's existing status vocabulary;
- one read-only goal.review response/trigger decision table that composes GM-0103, GM-0530, GM-0532 and GM-0534, while retaining one coherent evidence/freshness snapshot;
- one proactive blocker-review decision procedure over existing Problem/Hypothesis/Incident/Component/Memory and provider records, including alternative routes, cheapest experiment, same-problem reuse/update and one-unblock-Task rule;
- an explicit cadence/trigger mapping to the already active recurring Goal lane, including normal window, material event, periodic stale-plan review, interruption, no-progress and overlap cases;
- an exact failure/UNKNOWN/owner-only table and proof boundary; and
- explicit crosswalks to existing implementation/test owners below.

**Simplicity constraint:** goal.review stays read-only; task.next stays read-only; mutations use the existing typed Task/Problem/Hypothesis/Incident APIs and one canonical register/PG generation; attempt and provider state stay in their native ledgers. Reuse existing cadence and DAG; do not add a timer, scheduler, blocker service/table, experiment registry, status registry, second queue/backlog, permanent review role or duplicate milestone model.

## 9. Explicit finding dispositions — no new task IDs

| Material finding | Disposition | Exact existing owner / crosswalk |
|---|---|---|
| Task vocabulary and attempt/provider/UNKNOWN separation exist as accepted design but are not implemented. | Covered by existing tasks; architecture integration in GM-0551. | GM-0402 owns Task reads/writes; GM-0413 owns readiness/task.next; GM-0210/0404–0406 own claims/attempts/checkpoints/continuation; GM-0112 defines write semantics; GM-0501 and GM-0518 own contract and trace proof. |
| Per-nonterminal-status exact reason, responsible boundary and one deterministic next action are not yet one normative response matrix. | Covered by dependent architecture task GM-0551; do not create a duplicate lifecycle task. | GM-0105 is the existing lifecycle base; GM-0103 owns read projection; GM-0112 owns mutation/error semantics; GM-0551 closes only cross-contract integration. |
| Outcome-first decomposition, simple-Goal skip, material triggers and partial re-planning are already designed. | Covered; no new architecture/decomposition task. | GM-0530 and GM-0542 are ACCEPTED. GM-0401 implements goal.review; GM-0413 consumes the plan in task.next; GM-0501, GM-0505 and GM-0518 test/trace it. |
| Current recurring Goal cadence is configured, but invocation and behavior of goal.review are not proven. | Covered by existing integration/test owners; no scheduler or new cadence task. | GM-0408 accepts the prompt/setup only; GM-0401 owns review; GM-0505 owns recurring-window acceptance; GM-0518 owns exact end-to-end trace. |
| Problem/Hypothesis lifecycle and falsifiable experiments are designed; records/tools/orchestration are absent. | Covered by existing implementation plus GM-0551 architecture integration. | GM-0209 record mapping; GM-0412 Problem/Hypothesis tools; GM-0112 write/evaluation contract; GM-0501 focused tests; GM-0505 recurring execution; GM-0518 trace. |
| Existing component/memory search and alternative-route discovery must participate before a blocker is declared. | Covered by accepted source/architecture contracts and existing implementation owners. | GM-0531 Component/Memory boundary; GM-0539 Component Catalog implementation; GM-0303/0305/0306 Memory implementation; GM-0532 role suitability; GM-0540 role.recommend implementation; GM-0534 Incident context; GM-0501/0507 authorization and regression tests. |
| Incident relevance/freshness is already designed, but not implemented. | Covered; no new incident projection task. | GM-0209 mapping; GM-0410 Incident tools; GM-0534 accepted projection; GM-0501 tests; GM-0518 trace. |
| Overlap, interruption, ambiguous operation, no-progress and independent-branch behavior have normative scenarios but lack product proof. | Covered by existing implementation/test owners; no duplicate recovery task. | GM-0105/0112 contracts; GM-0210, GM-0404–0406, GM-0413; GM-0016/0502/0511; GM-0501/0505/0518. |

No distinct uncovered product outcome was found that justifies allocating another GM ID. The current register remains the only canonical backlog. No implementation task is spawned from this analysis. GM-0551 remains the only next architecture task for the cross-contract behavior; its implementation children, if any, are to be considered only after that architecture is accepted.

## 10. Explicit UNKNOWNs and acceptance boundary

The following remain UNKNOWN rather than inferred:

- Whether any deployed Goal Memory MCP target currently exists, its endpoint, target identity, database/writer generation, schema frontier or real service principal.
- Whether a production Goal Memory PG adapter implements the complete goal.bootstrap read; the current main MCP protocol is injected and the console entrypoint fails closed without configured adapters.
- Whether Task, Task revision, dependency, attempt, checkpoint, role claim, Problem, Hypothesis, Incident, Component Catalog and Memory records exist in any Goal Memory-owned live database. Current main migrations and source do not define/serve those records.
- Whether goal.review is invoked during any actual recurring Launcher window, whether any versioned decomposition artifact is persisted, and whether a material event caused an affected-path-only replan.
- Whether any current blocker was validated against a live source/account/resource, whether an alternative authorized route was tested, or whether any distinguishing experiment has an exact terminal/readback receipt.
- Whether actual overlapping/restarted Goal windows have passed Task-level claim, idempotency, checkpoint and provider-operation recovery tests.
- Whether the current persistent Goal prompt has been used successfully in every scheduled window. Its current active schedule and run_count are observations of Launcher control-plane state only.

No live PG, Kaggle, BGE, provider mutation, target deployment, restore, production Task, or end-to-end Goal acceptance was attempted or claimed.

## 11. Verification performed for this analysis

- Read current main root instructions, register, common task-window contract and packet template; resolved the exact current GM-0550 row and compared its registered blob with current main.
- Read current GOAL_RUN_PROMPT.md and GOAL_RUN_SETUP.md, then read the live persistent Goal status/prompt. The live read confirmed enabled/active, interval 20 minutes, lane main, run_count 97 and the exact last/next scheduled UTC timestamps recorded above.
- Read GM-0103 bootstrap, GM-0105 Task lifecycle, GM-0112 control tools, GM-0530 outcome-first milestone/run-coverage, GM-0532 role-suitability and GM-0534 incident-context contracts.
- Read accepted GM-0541 source/coverage analysis and GM-0542 backward-planning research.
- Read master architecture §§33–38 and §§42–56, including §§48–51, and lifecycle scenarios G242–G300. Scenario PASS labels were treated as model results, not current code or runtime acceptance.
- Read current source server.py, runtime.py, postgres.py, migrations.py and migration 0002; inspected current tests/test_mcp_server.py, tests/test_goal_records.py, tests/test_migration_frontier.py and tests/test_migrations.py. The source/test inventory confirms that the current executable tool surface is goal.bootstrap only.
- Read the approved devserver-simplicity skill and applied its minimal-integration rule.
- Used connected DevCoveer to resolve the physical project and inspect Git/worktree/instruction state. The dirty selected checkout was preserved.
- Published artifact and register changes from the freshly verified main parent using a fast-forward Git Data commit; canonical-main and exact artifact/register blob readback are recorded in the closeout register entry.

**Code test:** none expected or run. This task changes research documentation and task register only; there is no executable code change to test.  
**Artifact verification:** full canonical-main artifact readback, register readback, branch HEAD and exact blob checks are the acceptance evidence.  
**Runtime acceptance:** not applicable to this analysis; no live PG/Kaggle/deployment proof is claimed.

## 12. Next task

**GM-0551 — [ARCHITECTURE] Integrate closed-loop task-state, outcome-review and proactive blocker-unblocking behavior.** It is the next task after this analysis is accepted. It remains a design-only step: do not spawn implementation before GM-0551's architecture is accepted. Existing implementation/test work remains in the mapped task rows above.

# GM-0541 — Source-grounded milestone and engineering-iteration analysis

**Status:** accepted for this analysis deliverable only  
**Window / Launcher job:** b1471a64-67a1-453f-ad5f-2d24fea31ef5  
**Canonical source baseline:** onedayonemasterpiece/goal-memory-mcp, main, eb3225bf6f6177aa676bc10aacc20ffb1f8c4226  
**Register at start:** blob 14df4097977eda2fe9dd5f63d9acb887a4bac58d; 105 tasks (42 ACCEPTED, 2 CHECKPOINTED, 60 OPEN, 1 READY)  
**Purpose:** recover the Goal Memory-specific intent, audit the actual product implementation/evidence against it, and give GM-0530 concrete architecture inputs. This is not the GM-0530 architecture artifact and does not claim runtime or Goal acceptance.

## 1. Executive finding

The milestone and engineering-iteration model is not a new idea imported from a generic project-management framework. It was present in the original Goal Memory-specific design package transferred from idea-hub, and it is now normative in this repository's own architecture and lifecycle model. The design intent is coherent and detailed. The current executable product, however, has not yet implemented the domain/control and memory capabilities that would make that model operational.

The current main branch contains a real Python package and a small, authenticated MCP application shell. Its only registered native domain tool is read-only goal.bootstrap. The code also contains validated environment configuration, typed/sanitized errors, process liveness and an adapter-defined readiness contract, an ordered/checksummed PostgreSQL migration framework, a Psycopg migration transaction adapter and a singleton runtime-identity migration. The tests exercise these local contracts with explicitly synthetic adapters/fakes.

The major product surfaces remain design-only or task-register work: Goal and criteria persistence/tools; Task/work_item persistence, DAG readiness, claims, attempts and durable checkpoint/recovery; owner requirement proposals/decisions; Incident, Problem and Hypothesis lifecycles; canonical memory append and lexical search; idempotency/reconnect/replay on actual Goal Memory storage; BGE indexing, hybrid retrieval and evaluation; production identity/PG adapter composition; staging/production deployment; restore and target-runtime acceptance. The repository has stable task owners for these gaps. No speculative follow-up task is justified by this audit.

The most important evidence boundary is therefore:

- **Designed:** substantial, accepted canonical architecture and domain contracts exist.
- **Implemented:** package/configuration, one MCP bootstrap tool, auth composition, health/readiness seam and migration/PG-identity primitives exist.
- **Locally tested:** focused SDK, configuration, synthetic migration, PG-adapter and health contracts have historical passing receipts.
- **Live integration / target runtime / same-run domain readback:** not established by this main snapshot. The current entrypoint fails closed unless target-owned adapters are injected; no current-main GitHub CI status or push workflow run was returned; no real Goal Memory PostgreSQL/Kaggle/deployment receipt is recorded here.

This analysis therefore accepts GM-0541's source and coverage finding, not the product. GM-0542 becomes the next P0 READY analysis task after this acceptance. GM-0530 stays OPEN until GM-0527 and GM-0542 are also accepted.

## 2. Source lineage and precedence

### 2.1 Project-specific origin

The repository README records that the initial design package was developed on idea-hub branch chatgpt/goal-memory-coordination-mcp-20261227 and transferred from commit 78e64e41aad601628d56c6386f5c355e6c3ff03e. It explicitly describes this as a project-file migration, not a merge of idea-hub history; only four project-specific artifacts were transferred, and unrelated idea-hub/LADENO materials were excluded.

Source pins inspected:

| Source | Exact revision | What it establishes |
|---|---|---|
| Initial Goal Memory architecture in idea-hub | commit 78e64e41aad601628d56c6386f5c355e6c3ff03e; blob e7d817c080ecc217c735fdd80a3fd529507e37e8 | The project-specific outcome/milestone/engineering-cycle model already existed in the source architecture. |
| Initial lifecycle model in idea-hub | same commit; blob 67e7d7e96a4d5d2c922247b827fdcc8498467826 | The original v7 scenario model includes G242–G300 and explicit run-first, interruption and graph-completeness cases. |
| Current Goal Memory architecture | main eb3225bf6f6177aa676bc10aacc20ffb1f8c4226; blob cfd82060209497f050b22bedf62bf36e1e7ac55d | Normative current design, including §§9, 12, 19 and 48–54. |
| Current lifecycle model | same main; blob 6c0cf8b449436d78e6a3b0052102b75f4fff9261 | Current v7 lifecycle scenarios G242–G300, lines 795–857. |
| Current task register | same main; blob 14df4097977eda2fe9dd5f63d9acb887a4bac58d | Canonical task decomposition and existing owners; not yet the runtime Task Register. |
| Current repository instructions | same main; blob 4a141198c2aec531f0ab02b781ee700efbe7bc6c | One canonical register and same-window follow-up registration rules. |
| Current runtime/package description | same main; README blob efb67f72c980f47e4f48265d9353c5f8303eba9e | Actual install/entrypoint and explicit evidence boundary. |

The initial source is useful to establish intent and provenance, not to override current Goal Memory decisions. Current Goal Memory documents and owner corrections take precedence. In particular, current architecture §58 says Goal Memory owns a separate PostgreSQL instance and its own database/runtime lifecycle. RKB's database, WSS route, roles, BgeQueue, BGE worker, Dataset and recovery machinery are not Goal Memory resources. RKB audits may contribute verified patterns and interface observations; they do not prove that the Goal Memory product is using RKB production infrastructure. The current user request's reuse list remains an audit hypothesis to validate against the chosen Goal Memory target, not permission to silently bind this product to RKB-owned state.

LADENO is a historical related design precedent, not a substitute Goal Memory architecture. Reuse an individual concept only where the current Goal Memory contracts accept it and the source boundary is explicit.

### 2.2 Normative Goal Memory intent

The current architecture has the following relevant sections:

- §9, lines 511 onward: Goal as a versioned, owner-scoped final outcome with criteria, metric definitions/observations, guardrails, owner directives and exact source evidence. A Goal is not a long prompt or a list of Tasks.
- §12, lines 947 onward: every consequential engineering increment follows a real observation/hypothesis/change/verification/run/readback loop. For runtime-dependent work, a commit, test, push or provider queue state is not terminal acceptance.
- §19, lines 1395 onward: phased product introduction, beginning with scopes/corpus and durable lexical memory, then semantic projection and coordination capabilities.
- §§48–54, lines 2723–2988: explicit decomposition into value/capability milestones, exact run boundaries, falsifiable hypotheses, accountability, and convergence based on real product capability rather than counts of Tasks or windows.
- §55, lines 2990 onward: simplicity audit. Milestones belong in the versioned Goal decomposition; milestone state is derived from existing criterion refs, Task DAG and run evidence. No second milestone table/service, scheduler, queue, registry, counter or new role bureaucracy is justified.

The accepted canonical record, bootstrap, task lifecycle, memory and control-tool contracts make these distinctions implementable in principle. They do not themselves implement the handlers or persistence.

### 2.3 Lifecycle-model v7 evidence

The current lifecycle model's v7 table contains scenarios G242–G300 (lines 795–857). Relevant examples include:

- G292: do not repeat the same unchanged target/source run merely to create activity.
- G293: a changed source plus an explicit hypothesis justifies a new exact debug run.
- G294: multiple execution windows may advance one milestone; each leaves a useful work unit, while milestone acceptance depends on accumulated evidence.
- G295–G296: after window death or interruption following a push, reconcile the exact prior run and read its output rather than duplicate the operation.
- G298: Goal achievement requires an accepted end-to-end milestone plus the primary metric/mandatory criteria; optional Tasks do not hold it open.
- G299: cross-cutting size/runtime/auth constraints must be covered at the earliest applicable milestone.
- G300: a graph without a path from the first component to final Goal outcome is incomplete; orphan implementation work must not be launched.

These are modeled scenarios, not proof that the current MCP executes them. They should become targeted contract and runtime acceptance cases under the already assigned GM-0501, GM-0505 and GM-0518 work.

## 3. Concepts that must remain distinct

| Concept | Meaning in Goal Memory | What it is not |
|---|---|---|
| Goal | The final product/system outcome, owner, scope, primary metric or observable acceptance rubric, mandatory criteria and guardrails. | A list of tasks, an execution prompt, a milestone or a release. |
| Milestone | An independently verifiable capability/value slice with an actual consumer, deliverable and acceptance boundary; it connects criteria and components to Tasks and run evidence. | A fixed-size phase, task bundle, status counter or necessarily a user-visible release. |
| Task / WorkItem | A bounded change, artifact, experiment, review or operational action with explicit scope, owner, dependencies and acceptance evidence. | The final Goal outcome or the milestone itself. |
| Execution window / attempt | A disposable worker run that may complete only part of a Task or engineering iteration; its identity/checkpoint/evidence must survive window death. | The Task, external provider operation or engineering iteration. |
| Engineering iteration | Observe the latest relevant evidence → state a falsifiable hypothesis → make the smallest differentiating change/experiment → run local/integration checks → perform the real target run when required → obtain terminal evidence and same-run output/domain readback → update the conclusion and next action. | One chat window, one commit, one test run, or a status/handoff report. |
| Phase | A broad roadmap grouping used to organize distant product work. | A required fixed milestone hierarchy. |
| Release | A delivery/deployment boundary with its own source/artifact/runtime pins and promotion/rollback evidence. | Proof that every Goal criterion is achieved. |

A single milestone can require several Tasks and multiple windows. One Task can also support more than one Goal if the existing project-wide Task DAG and ownership model allow it; the Task must not be duplicated just to create per-Goal copies. Several runtime operations can occur inside an engineering iteration, but each operation retains its own idempotency and receipt identity.

## 4. Current repository and implementation evidence

### 4.1 Canonical main and physical-worktree boundary

At analysis start, the physical checkout resolved to /home/dev/projects/goal-memory-mcp, branch chatgpt/gm0204-health-readiness-20261229, HEAD 946c486d8d6031bdd6d0a246f5ed0b205b5d22ef. It contains modified and untracked files, including files relevant to current migration/PG work. It was preserved; no checkout, reset, stash, clean, replacement or write to that working tree was performed.

A fresh fetch of origin/main returned eb3225bf6f6177aa676bc10aacc20ffb1f8c4226. The fetch operation was op_9cd8c303a24dad7a6d1323b1; checkout_updated=false. All source and backlog inspection in this artifact uses the fetched canonical main, not the stale physical branch.

The main task register has 105 task rows: 42 ACCEPTED, 2 CHECKPOINTED, 60 OPEN and 1 READY. The 351 explicit task dependency references inspected had no missing task IDs; no OPEN row was found with an empty dependency field. This is only a syntactic reference check: it does not prove acyclicity, semantic dependency satisfaction, complete Goal-criterion coverage or a path through a runtime Task DAG. The register is still a bootstrap backlog, not the canonical runtime Task Register.

### 4.2 What the current executable code actually contains

| Area | Source on current main | Verified implementation finding | Evidence class / remaining gap |
|---|---|---|---|
| Installable Python package | pyproject.toml; src/goal_memory_mcp/__init__.py; package import test | Python >=3.11 package, console entrypoint and packaged migration SQL are defined. README documents editable installation. | Package/install shape exists. A fully configured deployment is not proved. |
| Configuration and safe errors | config.py blob ac7fd5e6350ec7b14777121574d12805d4758c50; errors.py blob 3298c4070b01e60f3cd9a8b097e1f3c5a47c7319 | Required target, DB/writer generation, PG, migration, pool and auth settings are parsed; paths/positive integers are validated; credential reference is redacted; errors use sanitized typed envelopes. | Local configuration contract only; real secrets/provider issuer and target values remain unprovisioned/UNKNOWN. Existing owners GM-0202/0015/0514. |
| MCP application shell | server.py blob e44b012a3239c45a32ace60a695caed02b4fe0f0; runtime.py blob 0468698095d2ee5ffc23864b26e73461c5c6bc4b | Uses pinned MCP SDK Streamable HTTP composition with native bearer-auth settings. A fixed tool allowlist contains exactly goal.bootstrap. The tool validates bounded goal/revision hints, obtains SDK-verified access-token context, resolves a provisioned principal and invokes an injected read adapter. | A real application composition seam, not a complete domain MCP. No goal/task/owner/incident/problem/hypothesis/memory mutation/search tools exist in the registry. GM-0015/0016/0401–0413. |
| Executable entrypoint | server.py | Settings are loaded and the entrypoint fails closed when production adapters are absent; with adapters injected it serves Streamable HTTP on loopback 127.0.0.1:8000. | No production verifier, principal resolver or full GoalMemoryDatabase factory is wired into the console entrypoint. Therefore no deployable target startup/connection is established. GM-0015/0514–0516. |
| Authentication | runtime.py; test_mcp_server.py | Native SDK TokenVerifier/AccessToken trust boundary is used; expected requests reject missing/bad/expired/wrong-resource test tokens before DB access. | Tests use an explicitly synthetic verifier/resolver. A production issuer-specific signature/claim verifier and provisioned principal lookup are not demonstrated. GM-0015/0016/0507. |
| Health/readiness | runtime.py; test_mcp_server.py | /health/live is process-only. /health/ready checks configured owner/target/database, connection, DB/writer generations, PG major, schema frontier, extensions, pools, recovery, indexing-worker readiness and fixed tool registry; failures produce sanitized 503. | Adapter contract and synthetic ASGI tests only. No live Goal Memory target readiness evidence. GM-0015/0016/0514–0516. |
| Ordered PostgreSQL migrations | migrations.py blob 8b52c3636e92538511cbf9cfa33b03aaecec8b8d; migrations/0001_runtime_identity.sql blob d5047d772332612801e0b35d697083118a508bec | Ordered UTF-8 migration bundle, exact checksums, contiguous-prefix validation, atomic migration+ledger transaction, rollback and downgrade/drift guards. The only current SQL migration creates the singleton runtime_identity row. | Synthetic transaction contract only; schema grants/seed/readback on an actual Goal Memory DB are not proved. GM-0205/0206/0015. |
| Psycopg adapter | postgres.py blob 04ddc41e556fb68ef6e84e24ba16d4b2dc8a6598 | Psycopg 3 pool adapter implements the migration transaction port; supports trusted runtime-identity seed/readback and a repeatable-read/read-only attestation path over server facts, identity and migration frontier. | It does not implement the complete application GoalMemoryDatabase read_bootstrap/read_readiness path or prove that the normal serving role can read all attestation facts. All current adapter tests use fake connections. GM-0015/0206. |
| Goal and acceptance-criteria domain | architecture §9; canonical-record-mapping; requirements-traceability | Strong design for versioned Goal, owner, outcome, metrics/observations, criteria/guardrails and provenance. | No Goal domain table, persistence adapter, create/revise/get/list/review/activate/transition tool or real record readback. GM-0207/0401; decomposition contract GM-0530. |
| Owner requirements, proposals and decisions | control-tool-contract §7; requirements-traceability | The contracts distinguish immutable owner-authored requirements, proposals and accepted owner decisions. | No runtime requirement/proposal/decision handlers or owner-authenticated decision persistence. GM-0403/0411/0507. |
| Tasks, WorkItems and DAG | task-lifecycle-contract; control-tool-contract §6; GM-0527 design task | Task lifecycle, revisions, closeout and DAG ownership are designed; the static register contains stable bootstrap task IDs. | No canonical runtime work_item persistence or MCP Task tools, goal_alignment, project-wide DAG validation or task.next implementation. The static register is not a runtime Task Register. GM-0208/0402/0413/0527/0528. |
| Role claims, attempts and checkpoints | role-attempt-checkpoint-mapping; worktree contracts | Canonical record mapping and continuity rules are accepted as design. | No durable role/attempt/checkpoint/worktree-binding persistence in this app; no interrupted-window end-to-end proof. GM-0404–0406/0511; tests GM-0501/0505/0518. |
| Incidents, Problems and Hypotheses | incident-aware-execution-context; control-tool-contract §§8–9 | Separate lifecycle and evidence rules are designed; typed current-context projection is documented. | No canonical persistence adapter or native tools. GM-0209/0410/0412/0016/0501/0518. |
| Memory append/search | memory-dataflow and memory-tool-contract | Detailed contract exists for project/global/role scopes, source refs, single-transaction idempotent append, commit/ACK semantics, immediate lexical visibility and reconnect/replay. | No memory schema beyond runtime_identity; no memory entry/source-ref/receipt implementation and no memory.append or memory.search tool. GM-0301–0306/0016/0501/0502/0510. |
| BGE / hybrid retrieval / evaluation | memory-tool-contract and architecture §19 | A lexical-first, asynchronously derived semantic projection model and honest degradation policy are designed. | No indexing worker, chunk/vector schema, BGE route, hybrid search or gold-set evaluation in this repository. GM-0307–0310/0504/0506/0517. |
| Recovery and reconnect | deployment-and-recovery; memory-dataflow §8; task lifecycle; migration rollback tests | Design specifies idempotency and interrupted-operation reconciliation; local migration tests model rollback/drift. | No production DB backup/restore, durable append commit-before-ACK recovery, worker replay or cross-window Task resume receipt. GM-0304/0502/0503/0511/0518. |
| Deployment, operator docs and owner connection | README; deployment-and-recovery; GOAL_RUN_SETUP; chatgpt-connection-prerequisites | Package and early run/setup materials exist; manual ChatGPT MCP connection is explicitly an owner action. | No target deployment, public/secured endpoint, staging smoke, operator runbook complete, or manual owner connection receipt. GM-0508/0509/0514–0516/0519/0520–0522. |
| Recurring Goal/Launcher continuity | operations/GOAL_RUN_PROMPT.md, GOAL_RUN_SETUP.md; actual Launcher goal status | A recurring external Goal lane already exists and is active every 20 minutes. It has a stable main lane/job identity. | This proves Launcher continuity only, not a working deployed Goal Memory MCP. The in-product Goal execution/Task claim/checkpoint/resume loop is still GM-0408/0505/0513/0518 and runtime work. |

### 4.3 Test inventory and test-evidence limits

The current main tree has six test modules and 41 named test methods/functions:

| Test module | Named tests | Main coverage |
|---|---:|---|
| tests/test_package_import.py | 1 | Clean virtualenv installation/import smoke. |
| tests/test_configuration.py | 6 | Required fields, safe errors, redacted credential reference, absolute paths and pool/log-level validation. |
| tests/test_mcp_server.py | 9 | Fixed tool registry/bootstrap, auth denial, bounded revision validation, Streamable HTTP bearer-auth, health/readiness and fail-closed entrypoint. |
| tests/test_migrations.py | 8 | Idempotent apply, checksum/name drift, gaps, rollback, downgrade, non-contiguous ledger and identity singleton. |
| tests/test_migration_frontier.py | 4 | Read-only complete/partial/empty/drift frontier. |
| tests/test_postgres.py | 13 | Synthetic PG pool/transaction, seed/readback, mismatch, repeatable-read attestation and rollback cases. |
| **Total** | **41** | Source inventory, not a statement that all tests passed together on current main. |

Historical receipts recorded in the canonical register/Worklog include:
- GM-0204 focused MCP test: 9 passed, exit 0, DevCoveer operation op_a438190490bd318354bee90b.
- GM-0204 full suite at that source checkpoint: 23 passed, exit 0, operation op_0411426c0ff08288f18b857f, 46.190 s.
- GM-0015 synthetic PG/auth continuation receipts include 13 PostgreSQL-adapter cases and migration-frontier tests; exact historical jobs are recorded in the GM-0015 register row.
- GM-0205 migration suite: 8 passed, exit 0, job job_c85540aa6ea1c7fad8d8bfbf. A subsequent 29-test full run had 28 pass and one clean-venv package-install failure due to disk quota (Errno 122); the packaged migration resource was independently checked in the wheel.
- Current main commit eb3225bf6f6177aa676bc10aacc20ffb1f8c4226 returned no GitHub combined status entries and no push workflow runs. No new test command was run in this analysis window because the only physical checkout is a dirty other branch and this is a documentation-only research task.

Fakes establish local logic and interface behavior only. They are not PostgreSQL, Kaggle, installed-client, permission, performance, persistence, restore or production evidence. A test count must never substitute for the real target-run/readback boundary.

## 5. Product path coverage, gaps and task disposition

The audit uses the final outcome stated in the current Goal prompt: an authenticated MCP client and recurring Goal execution path can create/review the Goal, retain authoritative requirements and decisions, persist and retrieve provenance-backed memory, coordinate bounded Tasks and independent Incident/Problem/Hypothesis lifecycles, resume after interruptions, and demonstrate durable behavior in the Goal Memory-owned target runtime/database. A real external MCP connection is a separate manual owner action. Runtime-dependent acceptance requires exact source/target pins, operation identity, terminal receipt and same-run domain readback.

| Capability boundary / intended value | Design and current source | Implemented / verification level | Existing task coverage; no duplicate |
|---|---|---|---|
| Goal outcome, revision, metrics, criteria and guardrails | Architecture §9; GM-0101/0102/0103; requirements-traceability and canonical-record-mapping | Designed; bootstrap contract exists. No persistent Goal/criterion implementation. | GM-0207 + GM-0401; GM-0530 consumes criterion mapping. |
| Conditional decomposition, milestone graph and run proof | Architecture §§48–54; lifecycle v7 G242–G300 | Normative document/scenario design only; not represented in runtime Goal records or goal.review. | GM-0541 (this analysis), GM-0542 (method), GM-0527 (cross-Goal DAG), GM-0530 (architecture), GM-0401/0413 (review/selection), GM-0501/0505/0518 (verification). |
| Requirements, proposals and accepted owner decisions | GM-0101/0112; control-tool-contract §7 | Designed only; no handlers/persistence. | GM-0403, GM-0411, GM-0507. |
| Task/work_item identity, project-wide DAG, claims, attempts, checkpoints and resume | GM-0102/0105/0112/0210; task/worktree contracts | Design accepted; static backlog is present. No runtime store/tools/task.next/checkpoint continuity. | GM-0208, GM-0402/0404/0405/0406/0413, GM-0527/0528, GM-0501/0505/0511/0518. |
| Incident, Problem and Hypothesis evidence/lifecycle | GM-0102/0112/0534 | Design and incident-aware projection accepted; no persistence/tools. | GM-0209, GM-0410, GM-0412, GM-0016/0501/0518. |
| Durable source-grounded Memory | GM-0104/0111; memory-dataflow and memory-tool-contract | Detailed contract only; no memory rows, append/search tools or real source-backed retrieval. | GM-0301–0306, GM-0015/0016, GM-0501/0502/0510. |
| Lexical availability and memory-search quality | GM-0104/0111; current PostgreSQL design | Designed; FTS tables/queries and an evaluated gold set are absent. | GM-0301/0305/0310/0504. |
| BGE chunk/vector projection and hybrid retrieval | Architecture §19; GM-0111 | Designed only; no worker/model projection or retrieval benchmark. | GM-0307–0310/0506/0517. |
| Durable commit/ACK/reconnect/replay and backup/restore | GM-0104/0109; memory-dataflow §§7–9; deployment-and-recovery | Migration rollback/fault fakes only; no canonical memory receipt, real lost-ACK reconciliation or restored DB readback. | GM-0302–0304, GM-0016/0502/0503/0510/0511/0518. |
| Secure owned target, production PG adapter and readiness | GM-0014/0015/0204/0205/0206; code runtime.py, postgres.py, migration bundle | Local interfaces/auth/identity/migration/readiness contracts exist; app entrypoint fails closed without real owner adapters. | GM-0015/0016, GM-0205/0206, GM-0514–0516, GM-0503. |
| Deployment/release and operator readiness | GM-0109; README; operations docs | Partial local install/run explanation only; no target deployment, deployed version/readiness receipt or complete runbook. | GM-0508/0509/0514–0522. |
| Recurring continuity and real final Goal acceptance | Launcher integration and GOAL_RUN_PROMPT/SETUP | Launcher lane is active; this is outside-product coordination proof, not in-product MCP continuity. | GM-0408/0505/0513/0518/0520. |

### 5.1 Graph and orphan review

The static register has 105 stable task identities and 351 explicit dependency references. Every literal GM dependency ID inspected resolves to an entry. This is useful structural hygiene, but it does not prove:
- there is a complete mapping from every mandatory Goal criterion to one or more milestone/capability nodes;
- every critical component has a real owner, interface, dependency and acceptance boundary;
- the dependency graph is acyclic and semantically sufficient;
- each runtime-dependent branch reaches an exact provider run and same-run output/domain readback;
- task.next can derive an executable path; or
- the Goal can be achieved from the verified current product state.

The code does not yet persist a Goal decomposition, criterion-to-milestone link or Task goal_alignment. The static task register has no active runtime DAG semantics. Thus **no dangling explicit task references were found, but mandatory criterion/path completeness is UNKNOWN and not accepted**. This is exactly the gap GM-0530 must formalize; GM-0527 owns the project-wide Task DAG; GM-0413 and GM-0501 own task selection and graph/contract tests. Do not create a duplicate graph or task database in this analysis.

## 6. Worked capability example: first authenticated target bootstrap

This is an audit example to make the value and proof boundary concrete. It is not a pre-accepted milestone record and does not assign invented Goal criterion IDs. Exact criteria must be linked from the real versioned Goal record once GM-0207/GM-0401 exist and GM-0530 defines the decomposition artifact.

**Final consumer:** an authenticated MCP client/recurring execution window that needs a truthful, current, authorized Goal context before selecting consequential work.

**Capability outcome:** a client can initialize against the selected Goal Memory target, authenticate as a provisioned principal, read one authorized Goal/bootstrap projection from the correct Goal Memory-owned PostgreSQL generation, and distinguish ready, not-ready and unavailable outcomes without leaking secrets or substituting synthetic data.

**Candidate deliverable:** one target-pinned running Streamable HTTP MCP application whose fixed tool registry contains the agreed initial tools; native auth resolves a provisioned principal; health/readiness attests the exact target/database/schema/runtime; goal.bootstrap returns a bounded authorized read from the same Goal Memory database.

**Components/contracts composing the slice:**
- validated immutable Settings and secret-reference boundary (GM-0202);
- pinned MCP SDK Streamable HTTP and native bearer-auth context (GM-0203/0015);
- production TokenVerifier and principal resolver (GM-0015/0016);
- Goal Memory-owned database/readiness adapter with correct owner, target, DB and writer generations (GM-0015);
- runtime identity and checksummed migration frontier (GM-0205); reader/writer grants and least privilege (GM-0206);
- typed Goal/criterion storage and bootstrap projection (GM-0207/0401);
- health/readiness route (GM-0204);
- target deployment and smoke (GM-0514/0515/0516).

**Necessary predecessor logic:** the application cannot provide trustworthy bootstrap unless a trusted principal is established and a single target/database generation is identified; the target cannot be called ready until its schema and runtime dependencies are read back; the bootstrap consumer cannot receive authoritative Goal content until the Goal record has been persisted. These are necessary capabilities, not merely a preferred sequence of activities. BGE indexing, vector quality and cross-project semantic retrieval are not prerequisites for this first bootstrap slice; they are independent later/parallel work for the full Memory outcome. Do not delay the first runtime proof while completing the distant semantic roadmap.

**Verification ladder for this candidate:**
1. Document: accepted interface/architecture and exact versioned source pins.
2. Local: unit/contract tests with synthetic TokenVerifier, PG fake and deterministic transaction faults.
3. Integration: actual adapter/auth composition on the chosen host with exact dependencies and configured service identity.
4. Target run: exact deployed source SHA, target/provider identity, database/writer generations, request/operation/run IDs, logs and terminal status; execute health checks, MCP initialize/list-tools and the safe goal.bootstrap request against the real Goal Memory-owned database.
5. Same-run output/domain readback: verify the exact returned Goal/criterion revisions and source refs against persisted rows in that same target/database generation; verify readiness and no forbidden cross-project data disclosure.
6. Semantic/owner acceptance: owner/verifier confirms that the returned Goal context is useful and truthful for the next execution decision.

A QUEUED/RUNNING/COMPLETE provider state without output readback does not pass steps 4–6. A synthetic fixture cannot substitute. The target/provider, endpoint, exact runtime identity, safe existing Goal ID and operation recipe remain UNKNOWN until GM-0014/0015/0514–0516 resolve them. No target ID, Kaggle kernel, endpoint, operation receipt or result is invented here.

### 6.1 Example engineering iteration within the target-bootstrap path

An evidence-led iteration for the already registered PostgreSQL attestation risk illustrates the intended method:

- **Observation:** current implementation reads current_database(), data_directory, server_version_num, the protected runtime_identity row and checksummed migration frontier in one REPEATABLE READ, READ ONLY transaction. The exact deployed serving-role visibility for data_directory has not been demonstrated.
- **Falsifiable hypothesis:** the normal least-privilege serving role may not be permitted to read current_setting('data_directory') under the chosen PostgreSQL version/role policy.
- **Smallest differentiating experiment:** using the exact proposed target role on the target database, execute only the relevant read-only setting query and record its actual result/permission error; do not broaden privilege preemptively.
- **Local/integration check:** retain the existing synthetic attestation/mismatch tests; add no duplicate generic test task because GM-0016/GM-0501 already own contract/fault validation and GM-0206 explicitly owns the target-role least-privilege check.
- **Target boundary:** run the query under the actual Goal Memory serving role on the pinned target and capture database/role/source/run identity and result. If it fails, evaluate a narrowly scoped owner-controlled read function only after that failure is observed; do not grant pg_read_all_settings/pg_monitor speculatively.
- **Conclusion / next step:** supported, rejected or inconclusive must follow the actual target result. The current repository has no such live receipt, so the property remains UNKNOWN and the work remains with GM-0206/GM-0015. A new execution window is not a new engineering iteration unless it changes the hypothesis/input or produces new evidence.

This example demonstrates how one milestone may span several Task/attempt windows, while a target-runtime iteration ends only with terminal evidence and same-run readback.

## 7. Critical path, parallel branches and next runnable proof

This audit does not replace the formal decomposition task; it identifies the current evidence-backed branches:

1. **Planning/coverage branch:** GM-0541 analysis → GM-0542 reverse-planning method/applicability → GM-0530 architecture; GM-0527 remains an independent P0 prerequisite for project-wide Task DAG semantics. This is the current analysis/design dependency path.
2. **Runtime foundation branch:** resume GM-0015 and GM-0205 checkpointed work without colliding with the dirty worktree; resolve GM-0206 least-privilege target-role requirements. Then the existing deployment and target smoke chain GM-0514→GM-0515→GM-0516 can establish whether a live target is runnable. Planning work must not suppress this independent runtime branch.
3. **Goal/Task domain branch:** GM-0207/0401 for canonical Goal persistence/tools; GM-0208/0402 for Task persistence/tools; GM-0527 for project-wide dependencies; GM-0404/0405/0406/0413 for claims/attempts/resume/readiness. GM-0530 is an architecture input for Goal decomposition and selection semantics, not an excuse to leave other safe work idle.
4. **Memory durability branch:** GM-0301–0306 implement schema, append/idempotency/reconnect/lexical retrieval and scopes. GM-0510 is the first real append-to-FTS target slice; GM-0502 and GM-0503 cover fault/recovery and DB restore. This must use Goal Memory's own DB.
5. **Semantic retrieval branch:** GM-0307–0310 and GM-0504/0506/0517 cover admission, chunk/vector projection, hybrid retrieval, capacity and gold-set/cross-window evaluation. This is downstream of canonical memory and can be developed/tested locally through injected fakes while target capacity is UNKNOWN.
6. **Incident/owner-control/security branch:** GM-0209/0410/0412, GM-0403/0411, GM-0524/0525, GM-0507 implement domain lifecycles and owner authority separation. They must not be reduced to ordinary memory entries or model assertions.
7. **Continuity/release branch:** GM-0408/0505/0513/0518 plus GM-0519/0520/0521/0522 and manual owner step GM-0509 demonstrate recurring operation, recovery, release and external ChatGPT connection. Launcher job delivery alone is not product acceptance.

The first useful target-run boundary should be advanced as soon as the target identity and minimum adapter path are safe: authenticate, attest the owned PG/schema, call goal.bootstrap, and read back the exact Goal/criterion data in that same run. Do not wait for all BGE or multi-tenant features to be complete before attempting this earliest safe vertical slice.

## 8. Exact architecture requirements handed to GM-0530

GM-0530 should formalize the following without redoing the source research or method comparison:

1. **One versioned decomposition artifact:** structured milestone sections in the Goal decomposition/architecture revision, linked to existing Goal criterion/guardrail refs, Task goal_alignment, the cross-Goal Task DAG and native run receipts. Derive milestone status from evidence. Do not introduce a second milestone table, status store, queue, scheduler, registry, iteration counter, progress percentage or milestone_id copied into every Task.
2. **Valid milestone definition:** actual consumer/value; exact capability/deliverable; criterion and guardrail coverage; component composition, contract, version/source pins and interfaces; dependencies/parallel edges; earliest applicable NFR/security/resource/data/size constraints; accountable owner and verifier; evidence ladder; exact next run recipe and terminal/readback proof; next capability unlocked. Activities or arbitrary Task bundles are not valid milestones.
3. **Complete traceability path:** Goal primary outcome and all mandatory criteria → capabilities/components → milestones → Tasks/experiments → target runs → terminal results and same-run output/domain readback → Goal acceptance. Every mandatory criterion is covered; every critical component has owner/interface/dependency; no orphan criterion, critical component or Task is left on the required path.
4. **Distinct evidence levels:** canonical document + independent review for document-only claims; local tests; integration tests; exact target-run receipt; terminal same-run persisted/domain readback and semantic acceptance. Push or provider COMPLETE alone is not runtime acceptance.
5. **Run-first delivery:** identify the earliest safe vertical slice and smallest real debug run that can falsify the riskiest assumption. Do not postpone it until the entire architecture or all parallel branches are complete.
6. **Hypothesis discipline:** use existing Problem/Hypothesis/Task records; state falsifiable alternatives, expected observations, exact inputs/source/target, distinguishing experiment and supported/rejected/inconclusive conclusion. No separate Experiment Registry or blocker service.
7. **Conditional planning applicability:** small Goal with one bounded output, few dependencies and an obvious verification path may use direct Goal→Task tracking. Multi-capability, dependency-heavy, uncertain or materially risky Goals warrant milestones. GM-0542 owns detailed comparison of reverse-planning methods and the stop/applicability rule; do not duplicate it in GM-0530.
8. **Backward and forward consistency:** for applicable Goals reason from externally testable outcome, actual consumer, mandatory criteria and guardrails backwards through only necessary or materially risk-reducing prerequisites; merge shared prerequisites and retain true parallel branches. Then check causality, precedence, ownership, criterion coverage, evidence and earliest runnable slice forward from verified current state.
9. **Rolling-wave detail:** keep distant milestones coarse, refine only the nearest actionable horizon, and avoid fixed milestone count/depth.
10. **Targeted re-planning and immutable history:** review on activation/first review and material outcome/scope/consumer/criterion/guardrail/dependency/constraint changes, invalidated assumptions, or acceptance that changes the remaining path. Non-material edits and routine windows do not trigger wholesale replans. Compare old/new Goal/criterion revisions; recompute only affected predecessor/dependent paths; preserve still-valid accepted milestone evidence; revise/split/merge open items where justified; retain superseded items and reasons.
11. **Existing tool integration:** specify how goal.review exposes applicability, freshness, changed scope and affected paths; task.next follows the project-wide DAG while preserving independent runnable branches. Use GM-0401/0413 and GM-0527, not a second selection engine.
12. **No false completion:** Task, commit, completed window, milestone count or engineering-iteration count is never proof of Goal achievement. Achieved requires authoritative primary outcome and mandatory-criterion evidence; optional work is shown separately.
13. **Crosswalk to existing owners:** map decomposition to GM-0207/0401/0413, graph semantics to GM-0527, contract/security tests to GM-0501, multi-window continuity to GM-0505 and evidence trace to GM-0518. Runtime, memory and target proof remain with GM-0015/0016, GM-0205/0206, GM-0301–0310, GM-0502/0503/0510/0514–0517 and their existing owners.

## 9. Task discovery and explicit dispositions

| Finding | Disposition | Existing owner / reason |
|---|---|---|
| Outcome, criteria, milestones and target-run decomposition not operationalized in the Goal record/review | Existing coverage; architecture detail follows this research | GM-0541 → GM-0530; Goal persistence/tools GM-0207/0401. |
| Backward method, applicability gate and partial re-planning | Existing task | GM-0542 is specifically created for this distinct method research; no new child required. |
| Cross-Goal Task graph and shared Task ownership semantics | Existing task | GM-0527. |
| Task persistence, lifecycle, attempts, checkpoints, worktree continuity and task.next | Existing tasks | GM-0208, GM-0402/0404/0405/0406/0413, GM-0511. |
| Criteria, decomposition, security and follow-up validation tests | Existing tasks | GM-0501; no duplicate test task. |
| Recurring-window milestone continuity and evidence trace | Existing tasks | GM-0505 and GM-0518. |
| Runtime PG identity/grants/migrations and real target acceptance | Existing tasks | GM-0015/0016, GM-0205/0206, GM-0503, GM-0514–0516. |
| Memory append/reconnect/search/BGE retrieval | Existing tasks | GM-0301–0310, GM-0502/0504/0506/0510/0517. |
| Deployment/runbook/manual connection/release | Existing tasks | GM-0508/0509/0514–0522. |
| Static dependency references resolve, but runtime DAG/criterion completeness not proven | Existing owners; no new register | GM-0527, GM-0413, GM-0530, GM-0501. |
| Preloaded job delivery uncertain | Explicitly not retried; no new job/task created | Exact job 84717dba-41fa-4cad-b5e7-299e6c56f5ef returned needs_review, chat_id=null, no user message and “no further submission permitted”. This is a Launcher delivery uncertainty, not a new product engineering gap; the current window continued without duplicating its side effect. |

No new GM-XXXX task is necessary. All material findings are already covered by stable task IDs above. The existing backlog remains the only task registry.

## 10. Acceptance boundary and next step

**GM-0541 finding accepted:** source lineage reconstructed; current normative model separated from historical analogies; repository/source/test inventory checked against the product outcome; designed-versus-implemented and local-versus-live evidence classified; graph/orphan limitations stated; concrete target-bootstrap milestone/iteration example supplied; GM-0530 architecture inputs and follow-up dispositions mapped to existing IDs.

**Not claimed:** no code was changed; no local code test is applicable to this source-grounded analysis; no current-main test suite was run in this window; no real PostgreSQL, Kaggle runtime, BGE worker, deployment, external ChatGPT connection, restore, production retrieval or end-to-end product result was exercised. The current main commit has no GitHub status checks or push workflow run. The product Goal is not achieved.

**Next task:** GM-0542 (P0) becomes READY after GM-0541 acceptance because its dependencies GM-0014/GM-0102/GM-0105/GM-0541 are now accepted. Deliverable: docs/research/backward-milestone-planning-method.md. GM-0530 remains OPEN because GM-0527 and GM-0542 are not accepted. Independently, preserve/resume the existing GM-0015/GM-0205 PG/runtime checkpoints; do not let the planning chain block safe runtime work.

**Simplicity disposition:** no new service, queue, timer, registry, runtime store, worker, scheduler or role has been proposed by this analysis.

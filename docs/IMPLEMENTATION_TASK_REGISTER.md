# Goal Memory & Coordination MCP — Open Implementation Task Register

**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`  
**Canonical branch:** `main`  
**Register status:** OPEN — initial decomposition, v1  
**Created:** 2026-12-29  
**Purpose:** drive the project from source research and design through implementation, integration, deployment, manual ChatGPT connection, and production acceptance using short-lived execution windows.

> This is the bootstrap decomposition register, not a second runtime task database. It is the only project-level implementation backlog until Goal Memory's own Task Register is implemented and accepted. At that point, migrate these stable IDs into the canonical Task Register and keep this file as the migration/provenance map; do not maintain two competing active backlogs.

## 1. Product outcome

Deliver a usable Goal Memory & Coordination MCP that can be manually connected to ChatGPT by the owner and then support long-running multi-agent Goals through persistent project/global/role memory, structured Goal/Task/Incident/Problem/Hypothesis lifecycles, resumable attempts/checkpoints, role-bound worktree continuity, and reliable scheduled/event-driven execution through the existing ChatGPT Task Launcher/MAYAK path.

The default execution strategy for the user's short-window operating model is serial progress: each recurring Goal window performs bootstrap/reconcile plus one bounded READY/resumable task and leaves a durable checkpoint. Multiple lanes or event-driven child windows may accelerate independent work only when claims and runtime capacity permit; child callback is not required for forward progress.

The completed system must:
- use RKB as a source of proven engineering patterns, not as Goal Memory's runtime or storage owner; Goal Memory owns a separate PostgreSQL instance and its own database generations, roles, migrations, runtime, backup and restore lifecycle; no Goal Memory code, schema, data or migrations are added to the RKB repository or RKB database; reuse a generic DevCoveer/platform primitive only after its independent interface and authority are verified;
- make accepted memory writes durable and immediately lexical-searchable after canonical PG commit, with BGE projection asynchronous;
- preserve authoritative owner requirements and map Goal/Task/control records to the canonical stores rather than creating duplicate registers;
- resume interrupted work from exact task revision, attempt, checkpoint, operation and worktree evidence;
- recover missed task dispatch through the recurring coordinator lane while using the existing Task Launcher for child execution;
- prove productive throughput and failure recovery with real receipts, not counts of open windows;
- include design documents, research findings, runnable tests, operator documentation and an explicit manual ChatGPT connection/verification step owned by the user.

## 2. Rules for 5–20 minute execution windows

Each task is sized for **one short window including context collection**, not 5–20 minutes of coding alone.

| Slice | Budget target |
|---|---:|
| Read this task + only its named source refs / latest handoff | 2–4 min |
| Research, design or implementation | 4–9 min |
| Focused verification/readback | 1–3 min |
| Commit/checkpoint and update this register | 1–2 min |
| **Normal total** | **8–15 min** |
| Hard upper bound | **20 min** |

Task sizing rules:
1. One task produces one inspectable artifact or one narrow code/test increment. A task must not say “implement memory”, “finish architecture” or “make the service production-ready”.
2. Estimate includes context reconstruction. A 15-minute coding change is too large if it needs 8 minutes of bootstrap.
3. Prefer a small vertical slice with a focused test over broad edits across many files. Keep one writer per shared file; independent research tasks write separate files.
4. Every task has a bounded scope, non-goals, exact input references, output path(s), acceptance criteria and a next-step hint.
5. The task may end in `ACCEPTED` only with artifact/readback and test/source evidence. A plan, status message or handoff alone is not completion.
6. If it cannot fit, save a durable checkpoint and split the remaining work into a new child task. Do not exceed the window to “finish everything”.
7. If a dependency is unknown, create a small research task that resolves it. Use `BLOCKED` only for a real external authority/permission/owner decision; do not stop because an implementation detail is unknown.
8. The next window must not repeat accepted research. It reads the task, referenced artifact, last accepted commit/receipt and exact next action.
9. Keep tasks independent where possible. A blocked item must not stop unrelated branches of the DAG.
10. The recurring coordinator is a wake-up/reconcile mechanism, not a task queue. The Task Register remains the single backlog; child windows are launched only through the existing Launcher.

The longer architecture, lifecycle model and RKB source references are not required reading for every window. Each task must name the minimum relevant section/file. Bootstrap should resolve the latest commit and task status first.

## 3. Status and transition policy

Allowed status values:
- `READY`: all stated dependencies are accepted and the task can be started now.
- `OPEN`: decomposed and scoped, but waiting on one or more task dependencies.
- `IN_PROGRESS`: one execution attempt is actively working on it; record attempt/window identity.
- `CHECKPOINTED`: useful partial output exists and is addressable; successor can continue it.
- `WAITING_EVIDENCE`: implementation/research is done but a named external/native receipt is outstanding.
- `BLOCKED_OWNER`: only when an explicit owner decision, permission or manual action is essential; record the exact requested decision. Independent tasks continue.
- `ACCEPTED`: acceptance criteria passed with exact evidence.
- `SUPERSEDED`: replaced by another task/decision; preserve a link and reason.

Do not mark a task accepted because a code path exists. Distinguish `CODED`, `UNIT_TESTED`, `LOCAL_INTEGRATION_TESTED`, `PROVIDER_TESTED`, and `PRODUCTION_VERIFIED` in evidence notes where relevant.

## 4. Initial order

### Wave 0 — establish a reliable execution baseline

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0001 | P0 | ACCEPTED | 8–12m | — | **Repository baseline inventory.** Inspect `main`, list actual files/build/test/runtime artifacts, identify what is documentation-only versus executable, and confirm whether any hidden app/server code or existing task store is already present. Write `docs/research/repository-baseline.md`. Acceptance: exact commit SHA, file inventory, test/build status, existing implementation gaps and a concise “first code slice” recommendation; no speculative claims. |
| GM-0002 | P0 | ACCEPTED | 8–12m | GM-0001 | **Task-window operating contract.** Turn §2 of this register into a short agent-facing checklist. Acceptance: `docs/TASK_WINDOW_CONTRACT.md` exists, includes the 20-minute ceiling, context budget, checkpoint, one-writer rule and completion evidence; link it from README. |
| GM-0003 | P0 | ACCEPTED | 8–12m | GM-0001 | **Bootstrap task packet convention.** Define the minimum reusable packet fields for every task: goal, task ID/revision, role, inputs, scope/non-goals, output, acceptance, dependencies, timebox, checkpoint and evidence. Acceptance: a compact template at `docs/TASK_PACKET_TEMPLATE.md`, with one filled example using GM-0004. |

### Wave 1 — source research and implementation grounding

Each research task writes to its own file under `docs/research/`; do not edit the canonical architecture document while doing discovery. Record donor repo commit SHA, file paths, relevant symbols, tests, exact behavior, constraints, reuse recommendation and UNKNOWNs.

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0004 | P0 | ACCEPTED | 8–12m | GM-0001 | **RKB WSS/ASGI transport audit.** Read-only audit against current RKB main `b511a4617f79e496f6acb1e042e40a618608564b`. Deliverable: `docs/research/rkb-wss-transport.md` (SHA-256 `9a76d2a0fd8df28c65624b3063710858b3a23857e5c97aebf0dabc23cc9e8a48`). Records exact source/blob pins, ASGI route and protocol lifecycle, durable/read semantics, reconnect and resource-release distinctions, focused tests, forbidden duplicate infrastructure and UNKNOWNs. Finding: no supported cross-repository WSS/typed-handler registrar established; route is constructed inside RKB bootstrap and Query remains `knowledge_search`-only. Donor tests were identified but not run because its local checkout is 137 commits behind remote main and dirty; remote source read was used and donor checkout left untouched. |
| GM-0013 | P0 | ACCEPTED | 8–12m | GM-0004 | **[ANALYSIS] Host/runtime extension-seam analysis.** Accepted artifact: `docs/research/rkb-goal-memory-extension-seam.md`, SHA-256 `a2dc75440a84c16715f3129c5ebde3ddf6a80796ab3acf7c4765e18924722544`. Source pins: regional-knowledge-base `main` `0330455890973d446295d96180c8175ac4aa793f` and codex-devcoveer-mcp `main` `45ad3a365d761ea81b154cb9a812774ec93b6ae9`. Records fixed DevCoveer bridge loading, RKB typed receiver composition, private WSS route attachment, package/entrypoint boundaries and exact test references. Source finding remains: no supported general cross-repository plugin/handler registrar was established. Owner correction 2026-12-29 supersedes the report's historical RKB-integration recommendation: Goal Memory must own a separate PG/runtime; RKB seams are source patterns only. GM-0014 chooses an independent Goal Memory runtime or a separately verified generic host API. Donor tests were identified but not run; dirty/stale donor worktrees were left untouched. No runtime, PG, Kaggle or deployment acceptance claimed. |
| GM-0005 | P0 | ACCEPTED | 8–12m | GM-0001 | **RKB PostgreSQL ownership-pattern audit (reference only).** Accepted artifact: `docs/research/rkb-postgres-runtime.md`, SHA-256 `df39be6d99a681c0b3f8a8c2b0d30e4f606279d65a324d67bb29cd796e868967`. Source pin: RKB `origin/main` `0330455890973d446295d96180c8175ac4aa793f`. Findings pin RKB's own generation-bound `OwnedPostgres`, fresh-empty vs verified-initialized modes, restore capability, generation fences, private Unix socket, restricted roles, readiness and per-file transactional checksummed migrations with same-generation lost-ACK reconciliation. This is a technical model only: Goal Memory owns a separate PG instance and must implement its own owner/lifecycle; nothing is added to RKB PG/repository. RKB's migration helper is specific to `rkb_v4.schema_migrations`; GM-0205 builds Goal Memory's independent migration ledger. Test sources identified, not executed; no live Kaggle/PG or deployment acceptance. Donor checkout is dirty and 146 commits behind remote main, and was left untouched. |
| GM-0006 | P0 | READY | 8–12m | GM-0001 | **RKB BgeQueue/admission pattern audit.** Trace RKB producer registration, resource permits, fairness/reserve, retries, claims, release receipts and resident encoder lifecycle. Write `docs/research/rkb-bgequeue-admission.md`. Acceptance: exact source/test refs and a bounded Goal Memory design pattern for its own indexing/admission runtime; do not register Goal Memory as a producer in the RKB queue or assume that queue/model is shared. |
| GM-0007 | P0 | READY | 8–12m | GM-0001 | **RKB Dataset/PG recovery pattern audit.** Trace RKB checkpoint, snapshot/version pin, restore, WAL/cursor replay, database_generation/writer_generation and publication/retention. Write `docs/research/rkb-dataset-recovery.md`. Acceptance: extract a source-backed recovery pattern for Goal Memory's own PG/Dataset/backup owner; clearly separate donor behavior from Goal Memory's future independent restore proofs. Do not attach Goal Memory data to the RKB Dataset. |
| GM-0008 | P0 | READY | 8–12m | GM-0001 | **Task Launcher and recurring-goal integration audit.** Inspect `chatgpt_goal_set/status`, `chatgpt_start`, task status, report, retry and reconcile contracts. Verify recurring-window overlap/serialization semantics, whether every scheduled window can do useful task work itself, and whether a lane can carry a stable role identity. Check for an actual host callback without inferring one from connector availability. Write `docs/research/launcher-integration.md`. Acceptance: exact status/idempotency/schedule behavior; configured Goal Memory lane vs connector capabilities; MAYAK device ID status; serial one-task-per-window viability; child-callback availability; UNKNOWNs. |
| GM-0009 | P0 | READY | 8–12m | GM-0001 | **Canonical domain/task store discovery.** Search Goal Memory and independently available generic host/platform interfaces for existing `work_item`, Goal, role claim, owner requirement and event/receipt stores. RKB domain tables/stores are reference-only and cannot become Goal Memory's authority. Write `docs/research/canonical-control-stores.md`. Acceptance: exact schema/table/API mapping if found; otherwise precise UNKNOWN and the minimum Goal Memory-owned extension location. Do not create a replacement backlog. |
| GM-0010 | P1 | READY | 8–12m | GM-0001 | **Worktree continuity audit.** Inspect existing DevCoveer worktree registration, repo identity, branch/HEAD, dirty-tree, path addressability, workspace guards and same-role continuation. Write `docs/research/worktree-continuity.md`. Acceptance: identify reusable APIs, stale-writer protections and gaps; no new worktree manager proposal unless existing capability is insufficient. |
| GM-0011 | P1 | READY | 8–12m | GM-0001 | **Identity and security boundary audit.** Trace MCP caller identity, project/tenant scope, owner principal, tool authorization, secret handling, PG grants and untrusted input handling. Write `docs/research/security-boundaries.md`. Acceptance: threat list, exact enforcement points and explicit owner-only actions; no secrets copied into docs. |
| GM-0012 | P1 | READY | 8–12m | GM-0001 | **Manual ChatGPT connection feasibility.** Inventory the intended MCP transport/deployment requirements and what the owner must do manually in ChatGPT. Write `docs/research/chatgpt-connection-prerequisites.md`. Acceptance: distinguish server readiness, transport reachability, authentication and manual client registration; no assumption that a docs link equals connection success. |

### Wave 2 — design, contracts and architecture closure

| GM-0100 | P0 | OPEN | 8–12m | GM-0008, GM-0009 | **Short-window execution mode decision.** Decide whether one recurring Goal lane executes one READY task per window by default, how multiple lanes claim disjoint roles/tasks, and when child windows add value. Write `docs/design/goal-execution-mode.md`. Acceptance: serial progress works without event callback; 5–20m budget includes bootstrap/checkpoint; overlap semantics are sourced/testable; event-driven child dispatch is optional acceleration, not a liveness prerequisite. |
| GM-0101 | P0 | OPEN | 8–12m | GM-0001 | **Core outcome and MUST traceability.** Map the product outcome, owner MUSTs, scope boundaries and non-goals from architecture §§1, 4, 11 and 13–20 into `docs/design/requirements-traceability.md`. Acceptance: each MUST has an exact source and at least one design/test target; record conflicts/UNKNOWNs without trying to absorb all later solution-memory details into this first pass. |
| GM-0111 | P0 | OPEN | 8–12m | GM-0004, GM-0005, GM-0006, GM-0014, GM-0104 | **Memory tool contract.** Define typed `memory.append` and `memory.search` inputs/outputs, scope filters, source refs, result caps, receipt states and error cases. Write `docs/design/memory-tool-contract.md`. Acceptance: append/read tool semantics match Goal Memory's own transport and PG data flow, using RKB as a protocol-pattern reference; no generic SQL or arbitrary handler names. |
| GM-0112 | P0 | OPEN | 8–12m | GM-0009, GM-0011, GM-0102, GM-0105 | **Task and owner-control tool contract.** Define Goal/Task/owner requirements/Incident/Problem/Hypothesis tool shapes and mutation preconditions. Write `docs/design/control-tool-contract.md`. Acceptance: every write has auth principal, expected revision, idempotency and domain receipt; domain types remain separate. Task closeout must require an explicit follow-up disposition; referenced existing/new task IDs must resolve in the canonical register, and `no_follow_up` must carry a reason. The server rejects a terminal transition that omits this evidence. |
| GM-0113 | P1 | OPEN | 8–12m | GM-0010, GM-0107 | **Worktree tool contract.** Define inspect/bind/continue/handoff operations and their addressability/diff/HEAD receipts. Write `docs/design/worktree-tool-contract.md`. Acceptance: preserve dirty state, no implicit reset, clear stale writer refusal and auditable role identity. |


These tasks convert research into decision documents. Keep them narrow; each produces one decision or one contract.

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0102 | P0 | OPEN | 8–12m | GM-0009 | **Canonical record mapping decision.** Decide where Goal/Task/Incident/Problem/Hypothesis/owner requirements and role claims live, using Goal Memory-owned stores or independently verified generic host stores. RKB domain tables are not candidates for Goal Memory ownership. Write `docs/design/canonical-record-mapping.md`. Acceptance: table/API names, ownership, revision/transaction boundaries and Goal Memory backup/restore inclusion are evidence-backed; no duplicate backlog. |
| GM-0103 | P0 | OPEN | 8–12m | GM-0004, GM-0005, GM-0009 | **MCP bootstrap and review tool contract.** Specify only bootstrap, goal/task review and compact continuation-context tools in `docs/design/mcp-bootstrap-contract.md`. Acceptance: bounded inputs/outputs, authority/freshness semantics and precise UNKNOWN handling; memory, task mutation and worktree tools are separate follow-on design tasks. |
| GM-0104 | P0 | OPEN | 8–12m | GM-0004, GM-0005, GM-0006, GM-0014 | **Memory append/search data-flow contract.** Specify ephemeral query vs durable command, Goal Memory PG commit vs transport ACK vs resource release, lexical visibility, async BGE projection, scope/provenance and reconnect behavior. Write `docs/design/memory-dataflow.md`. Acceptance: flow uses Goal Memory's own PG/runtime and adapts RKB's proven outcome semantics without depending on the RKB database or runtime. |
| GM-0014 | P0 | OPEN | 8–12m | GM-0013, GM-0005, GM-0006, GM-0007 | **[ARCHITECTURE] Goal Memory independent runtime architecture.** Select one deployable Goal Memory-owned topology for its MCP tools, own PostgreSQL instance, transport, compute/admission, backup and restore. RKB audits are technical reference inputs only; no Goal Memory schema, rows, migration, grants, worker or runtime are placed in RKB. Inputs: GM-0013 reference audit `docs/research/rkb-goal-memory-extension-seam.md` (SHA-256 `a2dc75440a84c16715f3129c5ebde3ddf6a80796ab3acf7c4765e18924722544`) and GM-0005 PG-pattern audit `docs/research/rkb-postgres-runtime.md` (SHA-256 `df39be6d99a681c0b3f8a8c2b0d30e4f606279d65a324d67bb29cd796e868967`). Deliver `docs/design/goal-memory-runtime-architecture.md`. Acceptance: sequence/ownership diagram; Goal Memory-owned PG lifecycle/generations/roles/read-write pools/migrations/readiness/backup-restore; transport and compute boundaries; typed allowlisted operations; auth/scope/config propagation; PG commit vs transport ACK vs resource release; reconnect/recovery and rollback. Reuse a DevCoveer primitive only when its generic contract and authority are independently verified. Compare alternatives and explicitly reject binding to RKB's PG instance, `rkb_v4`, TargetRuntime owner, WSS route, BgeQueue, BGE worker or Dataset; identify any required generic platform interface as a separate task; no arbitrary handler/SQL dispatch. |
| GM-0105 | P0 | OPEN | 8–12m | GM-0009, GM-0010 | **Task lifecycle and resumability contract.** Specify Task/attempt/checkpoint/provider operation, dependency readiness, role claim, same-worktree resume and closure gates. Write `docs/design/task-lifecycle-contract.md`. Acceptance: transitions, invariants and recovery for window death are explicit and match lifecycle model; terminal Task closeout requires a follow-up disposition (`resolved_in_scope`, linked existing task IDs, linked new child task IDs, or evidence-backed `no_follow_up` reason) and cannot be accepted while actionable follow-up remains unregistered. |
| GM-0106 | P0 | OPEN | 8–12m | GM-0008, GM-0009, GM-0100 | **Scheduler/dispatch integration decision.** Resolve recurring Goal windows as the primary serial execution path, host callback/child dispatch as optional acceleration, MAYAK binding, request identity, overlap semantics and periodic recovery. Write `docs/design/dispatch-and-schedule-contract.md`. Acceptance: serial progress does not require child callback; one supported route for optional parallel child dispatch; safety/liveness limits; no new scheduler/queue; NOT_CONFIGURED vs UNKNOWN states. |
| GM-0107 | P1 | OPEN | 8–12m | GM-0010 | **Role-bound worktree contract.** Define role→preferred checkout registration, dirty-tree continuity, addressability, handoff and protection against stale concurrent writes. Write `docs/design/worktree-contract.md`. Acceptance: reuse existing capabilities and exact failure/repair behavior; no implicit clean/reset/new worktree. |
| GM-0108 | P1 | OPEN | 8–12m | GM-0011 | **Security and authorization model.** Define authenticated principals, tenant/project scoping, owner-only requirement changes, role permissions, tool trust and least-privilege PG roles. Write `docs/design/security-model.md`. Acceptance: each consequential operation has an explicit principal and server-side authorization rule. |
| GM-0109 | P1 | OPEN | 8–12m | GM-0007, GM-0005 | **Deployment, restore and operational contract.** Define Goal Memory's own deployable target and PostgreSQL owner, migration ordering, readiness, backup/restore gates, version pins, resource limits and rollback. Write `docs/design/deployment-and-recovery.md`. Acceptance: RKB-derived patterns are adapted to independent Goal Memory resources; own PG owner/generations, backup/restore and observable readiness are explicit and a recovery checklist is testable; no dependency on RKB data/runtime. |
| GM-0110 | P0 | OPEN | 8–12m | GM-0100–GM-0109, GM-0111–GM-0113 | **Architecture decision review.** Reconcile the accepted first-pass design notes into a compact decision log. Write `docs/design/architecture-decisions.md`; update canonical architecture only for resolved decisions, in small follow-up tasks where edits are large. Acceptance: no contradictions in the selected decisions; every unresolved issue has an evidence task or explicit go-live gate. |

### Wave 3 — runnable service foundation and persistence

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0201 | P0 | OPEN | 8–12m | GM-0001, GM-0110 | **Minimal Python package skeleton.** Add the smallest installable package/module layout and an import smoke test. Acceptance: clean environment can install/import the package; no server or domain logic is added in this task. |
| GM-0202 | P0 | OPEN | 8–12m | GM-0201, GM-0011 | **Configuration and error contracts.** Add typed runtime configuration, secret references (not values), validation and structured error classes. Acceptance: invalid/missing config fails closed with actionable sanitized diagnostics; unit tests cover required/optional config. |
| GM-0203 | P0 | OPEN | 8–12m | GM-0201, GM-0202, GM-0004 | **MCP server skeleton.** Implement the smallest runnable MCP server/transport supported by the deployment research. Acceptance: protocol initialize/list-tools smoke test and deterministic shutdown; no Goal Memory domain logic yet. |
| GM-0015 | P0 | OPEN | 8–12m | GM-0014, GM-0203 | **[IMPLEMENTATION] Goal Memory runtime adapter.** Implement the smallest Goal Memory-owned module/adapter using the runtime composition selected by GM-0014, and wire it into Goal Memory's own MCP application. Acceptance: clean import/bootstrap registers only allowlisted Goal Memory tools/typed operations; its own PG/transport/compute interfaces are injected; one typed smoke request traverses the actual Goal Memory application composition; auth and configuration fail closed; all product-specific code remains in goal-memory-mcp. Any required generic host-platform change must be tracked separately and cannot be hidden in this task. |
| GM-0204 | P1 | OPEN | 8–12m | GM-0203, GM-0005 | **Runtime health/readiness seam.** Add liveness vs readiness probes for Goal Memory's own PG owner/runtime and report its database/writer generation, schema and tool registration state without exposing secrets. Acceptance: tests distinguish process alive from Goal Memory's own usable datastore/worker attachment; no readiness dependency on RKB PG. |
| GM-0205 | P0 | OPEN | 8–12m | GM-0201, GM-0005, GM-0102 | **Goal Memory-owned PostgreSQL migration framework.** Implement ordered, checksummed migrations against the separate Goal Memory-owned PG instance and its own schema/ledger. GM-0005 confirms the RKB runner is bound to RKB's `rkb_v4.schema_migrations`; it is a pattern reference only and must not be used to migrate or host Goal Memory data. Acceptance: clean apply, repeat/idempotent apply, version readback and refusal on drift; transaction/ledger semantics are compatible with Goal Memory's same-generation owner reconciliation contract. |
| GM-0206 | P0 | OPEN | 8–12m | GM-0205, GM-0011 | **Goal Memory PostgreSQL least-privilege grants.** Create/verify Goal Memory-owned migration, read and write principals/roles and grants on its own database/schema, adapting the RKB least-privilege pattern without reusing RKB roles. Acceptance: allowed operations succeed; cross-schema/superuser/DDL misuse is denied in tests. |
| GM-0207 | P0 | OPEN | 8–12m | GM-0205, GM-0009, GM-0102 | **Goal record persistence slice.** Implement or adapt the canonical Goal identity, owner, outcome and immutable revision mapping. Acceptance: one Goal can be inserted/read back through its authoritative store with exact revision/source; no memory table as a Goal store. |
| GM-0208 | P1 | OPEN | 8–12m | GM-0207, GM-0009, GM-0102 | **Task/work_item persistence adapter.** Map Task identity, revision, dependencies and status onto the canonical work_item/control store. Acceptance: one Task can be created/read back with revision and provenance; do not create a replacement backlog. |
| GM-0209 | P1 | OPEN | 8–12m | GM-0208, GM-0102 | **Incident/Problem/Hypothesis record mapping.** Map existing canonical records first; add typed persistence only for fields proven absent. Acceptance: exact owner/source/revision and independent lifecycle links; no generic memory-table substitution. |
| GM-0210 | P1 | OPEN | 8–12m | GM-0009, GM-0102, GM-0105 | **Role claim/attempt/checkpoint record mapping.** Identify the authoritative existing records for active role holder, task attempt and durable checkpoint. Acceptance: transaction/revision semantics and restore boundary are exact; no new role lease or lock table without evidence. |


### Wave 4 — Project Memory on Goal Memory-owned PostgreSQL/runtime

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0301 | P0 | OPEN | 8–12m | GM-0205, GM-0206, GM-0004, GM-0111 | **Memory schema migration.** Add the first `goal_memory` memory tables/indexes/source refs to Goal Memory's own PostgreSQL instance using the approved contract. Acceptance: its own ordered migrations apply to the pinned Goal Memory database generation; constraints/indexes are covered by focused tests; no objects are created in RKB. |
| GM-0302 | P0 | OPEN | 8–12m | GM-0301, GM-0004, GM-0005, GM-0015, GM-0104, GM-0111 | **Typed durable mutation envelope.** Implement Goal Memory's allowlisted append command on its selected durable transport, adapting RKB DISPATCH/RESULT/ACK semantics where applicable. Acceptance: exact operation identity, Goal Memory claim/database-generation checks and no arbitrary handler/SQL input; no dependency on RKB's durable spool or controller. |
| GM-0303 | P0 | OPEN | 8–12m | GM-0302 | **Canonical memory append transaction.** Implement one atomic PG append with stable idempotency key, source refs, scope validation and domain receipt. Acceptance: replay of same identity yields same memory ID and one row; conflicting payload under same identity is rejected. |
| GM-0304 | P0 | OPEN | 8–12m | GM-0302, GM-0303 | **Commit/ACK/reconnect reconciliation.** Handle commit-before-ACK loss, stale Goal Memory connection/database generation, duplicate result and recovery cursor in its own runtime. Acceptance: fault tests prove no duplicate insert and no false Saved before canonical commit; RKB is a semantics reference, not the live controller. |
| GM-0305 | P0 | OPEN | 8–12m | GM-0301, GM-0004, GM-0015 | **Lexical memory.search.** Implement exact-ID and PostgreSQL FTS read path with scope/time filters and bounded result payloads. Acceptance: immediate search hit after PG commit, before any embedding exists. |
| GM-0306 | P1 | OPEN | 8–12m | GM-0303, GM-0305 | **Memory provenance and lifecycle scopes.** Enforce global/project/role scopes, source fidelity, supersession/freshness and goal_id cleanup semantics. Acceptance: owner requirements are never confused with searchable memory; cleanup leaves persistent rows untouched. |
| GM-0307 | P1 | OPEN | 8–12m | GM-0006, GM-0301 | **Goal Memory BGE indexing/admission.** Implement the bounded producer/admission path for Goal Memory's own indexing runtime, adapting RKB's fairness/permit/release pattern. Acceptance: backlog and resource accounting are visible and bounded; no producer is registered in the RKB BgeQueue and no dependency on its resident model/worker. |
| GM-0308 | P1 | OPEN | 8–12m | GM-0307 | **Chunking and document-vector projection.** Implement coherent chunking and asynchronous vector writes with model-space/version metadata. Acceptance: short entries remain one chunk; input bounds and parent/source identity are tested; lexical reads do not wait. |
| GM-0309 | P1 | OPEN | 8–12m | GM-0305, GM-0308 | **Hybrid retrieval.** Combine lexical and ready dense candidates with bounded fusion/ranking on Goal Memory's own target. Acceptance: lexical-only degradation works; semantic branch joins only after its own vector readiness; provenance survives fusion. |
| GM-0310 | P1 | OPEN | 8–12m | GM-0306, GM-0309 | **Memory retrieval evaluation.** Build a small labeled multilingual gold set from real project questions and compare exact/FTS, dense and hybrid. Acceptance: denominator, Recall@K/MRR, latency, stale-result and cross-scope checks are documented; no unsupported quality claim. |

### Wave 5 — Goal, Task and multi-agent execution control

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0401 | P0 | OPEN | 8–12m | GM-0207, GM-0103 | **Goal tools.** Implement Goal get/list/create/review with typed schemas and exact revision readback. Acceptance: owner/project scope is enforced; no Task operations are added in this slice. |
| GM-0402 | P0 | OPEN | 8–12m | GM-0401, GM-0208, GM-0112 | **Task read/create/revise/closeout tools.** Implement typed Task get/list/create/revise and terminal closeout with current task revision and provenance. Acceptance: exact readback, duplicate-intent detection and structured validation; terminal closeout enforces the lifecycle follow-up disposition from GM-0105/GM-0112 (resolved in scope, linked existing tasks, linked new task IDs, or reasoned no-follow-up); readiness scheduling is separate. |
| GM-0403 | P0 | OPEN | 8–12m | GM-0401, GM-0011, GM-0112 | **Owner requirements read/add tools.** Implement authenticated list/add/review with immutable revisions and exact source/fidelity. Acceptance: ordinary agents cannot overwrite/withdraw requirements; proposal/decision writes are separate follow-up work. |
| GM-0404 | P1 | OPEN | 8–12m | GM-0210 | **Role claim and attempt services.** Implement/read back role ownership, Task attempt identity and durable checkpoint references on the canonical stores. Acceptance: claim transitions are evidence-backed; window death does not terminal-fail Task; no new lease/lock. |
| GM-0405 | P1 | OPEN | 8–12m | GM-0413, GM-0404 | **Resume packet builder.** Build a compact successor packet with last checkpoint, task revision, operation IDs, evidence, dependencies and next safe action. Acceptance: packet avoids full-history replay and marks UNKNOWN distinctly. |
| GM-0406 | P1 | OPEN | 8–12m | GM-0009, GM-0010, GM-0107 | **Preferred role worktree binding.** Implement/read back role→repo/path/branch/HEAD identity and dirty-state continuity using existing host operations. Acceptance: next same-role window receives same addressable checkout; no auto-clean/reset/new checkout. |
| GM-0407 | P1 | OPEN | 8–12m | GM-0008, GM-0106, GM-0413, GM-0404 | **Optional child-window Launcher adapter.** Implement the thinnest adapter at the verified host boundary for independent READY Task → existing MAYAK Launcher. Acceptance: stable request_id, exact task packet and claim/permit guards; no second queue or fallback device. This is a parallelism optimization, not a prerequisite for serial progress by recurring Goal windows. |
| GM-0408 | P0 | OPEN | 8–12m | GM-0008, GM-0100, GM-0106 | **Recurring Goal execution package.** Produce the owner-ready generic `goal_prompt` and setup guide. Every scheduled window must bootstrap/reconcile and complete one READY/resumable microtask itself; use bounded research/decomposition when no READY task exists. Acceptance: `docs/operations/GOAL_RUN_PROMPT.md` and setup guide exist; serial progress does not depend on child callback; do not enable a lane until exact target device/owner approval is verified. |
| GM-0409 | P1 | OPEN | 8–12m | GM-0407, GM-0408 | **Optional child-dispatch idempotency guard.** Test duplicate callback, two coordinator attempts and lost response against existing claim/request identity. Acceptance: one child job per logical dispatch; missing atomicity blocks only parallel child dispatch, not recurring serial task execution. |
| GM-0410 | P1 | OPEN | 8–12m | GM-0209, GM-0405, GM-0112 | **Incident lifecycle tools.** Implement typed incident create/get/update/review with independent evidence-backed closure gates. Acceptance: incident resolution does not close linked Problems or Goal. |
| GM-0411 | P1 | OPEN | 8–12m | GM-0403, GM-0011, GM-0112 | **Owner requirement proposal/decision tools.** Add proposal and owner-confirmed withdrawal/supersession as separate authenticated transitions. Acceptance: exact target revision, authenticated owner principal and immutable decision audit; agent cannot execute the decision. |
| GM-0412 | P1 | OPEN | 8–12m | GM-0209, GM-0410, GM-0112 | **Problem and Hypothesis tools.** Implement typed Problem/Hypothesis create/get/revise/review and falsifiable evidence fields. Acceptance: Problem closure is independent from Incident and Goal; hypothesis verdict has evidence refs. |
| GM-0413 | P0 | OPEN | 8–12m | GM-0402, GM-0404, GM-0112 | **Task readiness and task.next.** Implement acyclic all-of dependency validation, eligible claim/permit filtering and deterministic READY/resumable selection. Acceptance: only executable tasks are returned; cycles and stale revisions are rejected; one task is selected per short window. |

### Wave 6 — test, deployment, manual connection and production acceptance

| ID | Priority | Status | Estimate | Dependencies | Deliverable and acceptance |
|---|---|---|---:|---|---|
| GM-0501 | P0 | OPEN | 8–12m | GM-0203, GM-0205, GM-0303, GM-0401 | **Unit and contract test baseline.** Add focused tests for schemas, auth, state transitions, idempotency, tool errors and task-closeout follow-up validation. Acceptance: tests run locally/CI with exact commands and deterministic fixtures; terminal closeout rejects missing/unresolvable child-task references and accepts a valid evidence-backed no-follow-up disposition. |
| GM-0502 | P0 | OPEN | 8–12m | GM-0016, GM-0302–GM-0305 | **WSS append/search fault tests.** Cover lost ACK, reconnect, old generation, QUERY_RESULT vs RESOURCE_RELEASED and pending/backpressure. Acceptance: no duplicate append, no false resource release and no Saved-before-commit. |
| GM-0016 | P0 | OPEN | 8–12m | GM-0015, GM-0501 | **[TEST] Goal Memory runtime integration and fault tests.** Add deterministic contract/integration tests for Goal Memory module discovery, its selected host/transport composition, authenticated tool registration and typed operation routing. Acceptance: valid/invalid configuration and principal are tested; malformed/unknown operations are denied; exact protocol/database generation is preserved; reconnect and lost ACK retain Goal Memory's semantics; read result and resource release remain separate; durable retries do not duplicate effects; fake PG/queue adapters are injected only at test boundaries and labelled synthetic; RKB services are not used as live dependencies. |
| GM-0503 | P0 | OPEN | 8–12m | GM-0007, GM-0301, GM-0304 | **Goal Memory-owned database recovery proof.** Restore the exact Goal Memory-owned backup/snapshot and verify its own database/schema generation, memory rows, migrations and applied cursor. Acceptance: Goal Memory restore receipt/readback matches its canonical memory and task records; no RKB Dataset is used as the restore source. |
| GM-0504 | P1 | OPEN | 8–12m | GM-0310 | **Retrieval regression tests.** Turn the gold set into repeatable tests for exact identifiers, multilingual paraphrases, freshness and scope boundaries. Acceptance: baseline and thresholds are justified by measured results. |
| GM-0505 | P0 | OPEN | 8–12m | GM-0408, GM-0501, GM-0513 | **Recurring-window serial progress acceptance.** Prove that a configured recurring Goal lane can, in each 5–20 minute window, read the register, safely claim and complete one microtask, checkpoint and continue on the next scheduled run without any child callback. Acceptance: exact scheduled/start/report/job/task/checkpoint receipts and no duplicate work on overlap/restart. |
| GM-0506 | P1 | OPEN | 8–12m | GM-0006, GM-0307–GM-0309 | **Goal Memory resource and throughput test.** Measure productive memory indexing/search under its own target's concurrency and admission limits. Acceptance: fairness, bounded backlog, lexical availability and no starvation are evidenced; cross-product RKB sharing is not assumed. |
| GM-0507 | P1 | OPEN | 8–12m | GM-0011, GM-0206, GM-0403 | **Security regression test.** Verify cross-project scoping, owner-only actions, least privilege, secret redaction and prompt/tool injection boundaries. Acceptance: deny paths tested with exact principal context; no security claim from docs alone. |
| GM-0508 | P1 | OPEN | 8–12m | GM-0201, GM-0203, GM-0205, GM-0401, GM-0501 | **Developer documentation first slice.** Add docs index, local install/run/test commands and architecture-to-code map for the implemented slice. Acceptance: commands work in a clean environment and links point to current source; deployment/runbook docs are a separate final task. |
| GM-0509 | P0 | OPEN | 5–10m | GM-0012, GM-0508, GM-0516 | **Owner manual ChatGPT connection.** Owner adds the deployed MCP in ChatGPT manually. This is an explicit external action, not an engineering blocker for the other tasks. Acceptance: owner confirms visible server/tools and records client/connection evidence; credentials are never committed. |
| GM-0510 | P0 | OPEN | 8–12m | GM-0016, GM-0303, GM-0305, GM-0502 | **Memory append-to-FTS end-to-end slice.** Run one real accepted append through Goal Memory's own deployed runtime and PostgreSQL instance, then read it back lexically immediately after its PG commit. Acceptance: exact operation/memory IDs, one canonical row, PG commit and FTS result with source refs; no RKB DB or BGE wait is part of this task. |
| GM-0511 | P0 | OPEN | 8–12m | GM-0404, GM-0405, GM-0406, GM-0501 | **Interrupted Task/worktree resume end-to-end slice.** Execute one bounded Task, save a durable checkpoint, simulate/observe window loss and resume from a separate window. Acceptance: same task revision/attempt evidence, same role-bound worktree and dirty state, no replay of accepted work and no cleanup/reset. |
| GM-0514 | P0 | OPEN | 8–12m | GM-0109, GM-0201, GM-0202, GM-0203, GM-0204, GM-0205 | **Deployment package.** Prepare the smallest reproducible deployment artifact/configuration using the verified host/runtime route. Acceptance: pinned version, config reference (no secret values), startup/shutdown command and rollback artifact are reproducible; do not deploy in this task. |
| GM-0515 | P0 | OPEN | 8–12m | GM-0514, GM-0206, GM-0301, GM-0401 | **Deploy one controlled staging runtime.** Use the accepted host deployment path and exact pinned artifact for a limited staging/pilot deployment. Acceptance: deployment receipt, deployed SHA/version, selected database/writer generations and migration state are recorded; no broad production rollout. |
| GM-0516 | P0 | OPEN | 8–12m | GM-0515, GM-0204 | **Staging endpoint and readiness smoke.** Verify transport reachability, authenticated MCP initialize/list-tools, liveness/readiness and sanitized diagnostics. Acceptance: exact endpoint, runtime SHA, database/schema readiness and smoke output; process-alive alone is not readiness. |
| GM-0517 | P1 | OPEN | 8–12m | GM-0308, GM-0309, GM-0310, GM-0506 | **BGE semantic cross-window acceptance.** After a canonical entry has vector-ready state, issue a blind semantic query from a separate window. Acceptance: exact memory/chunk/source IDs, model-space identity, retrieval metrics and no lexical/source-scope regression. |
| GM-0518 | P0 | OPEN | 8–12m | GM-0505, GM-0510, GM-0511, GM-0516, GM-0517 | **Unified evidence trace assembly.** Assemble the accepted component receipts into one trace from scheduled Goal window through Task/checkpoint, memory persistence/search and recovery. Acceptance: every hop has exact IDs/SHAs; no unsupported status is inferred; missing links become child tasks. |
| GM-0519 | P1 | OPEN | 8–12m | GM-0508, GM-0514, GM-0515, GM-0516, GM-0505, GM-0506, GM-0507 | **Operator runbook.** Document deploy, health/readiness, migrations, backup/restore, schedule status/reconcile, backpressure, common failures and rollback. Acceptance: each operational command is tested or clearly marked unverified; includes exact source-of-truth links. |
| GM-0520 | P0 | OPEN | 8–12m | GM-0503, GM-0504, GM-0505, GM-0507, GM-0518, GM-0519 | **Release readiness and Goal closure review.** Verify MUSTs, security, restore, throughput and end-to-end receipts; produce release decision and maintenance/rollback handoff. Acceptance: every criterion is accepted or explicitly owner-waived; Goal is not achieved on partial implementation. |
| GM-0521 | P0 | OPEN | 8–12m | GM-0520, GM-0515 | **Production promotion/deployment.** Promote the accepted artifact through the verified production route with rollback pinned. Acceptance: production deploy receipt and exact runtime SHA; no uncontrolled mutable tag or unreviewed migration. |
| GM-0522 | P0 | OPEN | 8–12m | GM-0521, GM-0516 | **Production verification and post-deploy observation.** Verify authenticated tools, exact Goal Memory schema/writer generation, memory read/write smoke and recurring Goal status. Acceptance: production receipts and a bounded stable observation window; roll back or create a precise incident task on regression. |
| GM-0512 | P1 | OPEN | 8–12m | GM-0407, GM-0409 | **Optional event-driven child dispatch acceptance.** Prove committed task events create one child Launcher job with stable identity and exact MAYAK target; test duplicate callback, lost response and needs_review reconciliation. Acceptance: callback path is faster than periodic catch-up and may be disabled without stopping serial Goal progress. |
| GM-0513 | P0 | OPEN | 5–10m | GM-0408, GM-0509 | **Owner activates recurring implementation Goal.** After manual MCP connection and exact device/cadence verification, owner enables the prepared persistent Goal lane. Acceptance: `chatgpt_goal_status` shows enabled state, exact interval, lane and next launch; first real window reports started and completes/checkpoints one READY task. This explicit owner action does not block all preceding engineering work. |

## 5. Initial ready queue

The initial baseline, window contract and packet template have been accepted. GM-0004, GM-0013 and GM-0005 are now ACCEPTED source-grounded audits. GM-0006 (BgeQueue/admission) and GM-0007 (Dataset recovery) remain the next P0 READY inputs to GM-0014; GM-0008–GM-0012 retain their individually recorded READY status. GM-0013 added the host/runtime integration-seam analysis. Each research task writes to its own file so independent audits may run in parallel without shared-file conflicts.

**Current READY work:** GM-0004, GM-0013 and GM-0005 have been accepted as source/pattern audits. The remaining first-wave references are GM-0006 (RKB BgeQueue/admission patterns) and GM-0007 (RKB Dataset/PG recovery patterns). Their findings feed GM-0014's independent Goal Memory runtime design; they do not authorize reuse of RKB's PG, queue, worker or Dataset. The GM-0005 report does not prove a Goal Memory PG instance or deployed behavior.

### Initial execution evidence

| Task | Accepted artifact | Verification |
|---|---|---|
| GM-0001 | `docs/research/repository-baseline.md` | Read-back blob `6f2666df844016f406e97464d583ebbdc5dab413`; baseline commit inspected `f4bb2044a2a7dca49911035ac589204996f2b6c1`. |
| GM-0002 | `docs/TASK_WINDOW_CONTRACT.md` | Read-back blob `896795e88c6571391af9899f4d9b72b8ce19ea11`. |
| GM-0003 | `docs/TASK_PACKET_TEMPLATE.md` | Read-back blob `6ad5235c1291bbea7bd562cdb15465afd11240eb`; includes a bounded GM-0004 example. |

These are accepted documentation/research tasks, not production implementation.

## 6. Dependency and no-stall policy

- Dependencies are AND-gates only when the downstream task could otherwise produce an unsafe or contradictory result.
- Research tasks are short and independently addressable. When one donor source is unavailable, record the exact access failure and create a narrow alternative-source research task; do not block unrelated areas.
- Every design task produces an artifact that later code tasks can consume. Architecture updates happen after the evidence is gathered, not during parallel raw research.
- Every implementation task has a focused acceptance test. Broad integration is split across separate test tasks.
- **Mandatory automatic task discovery:** every material finding, new requirement, regression, implementation/test gap, dependency or actionable UNKNOWN must be dispositioned in the same window without an owner reminder: reuse/update an existing task, create and link a new stable-ID child task in this register, or record an evidence-backed reason why no follow-up is needed. Never leave actionable work only in a report, handoff, UNKNOWN, TODO or commit message. Search first to avoid duplicates; new tasks need type, priority, status, estimate, dependencies, parent/evidence, bounded scope, deliverable and verifiable acceptance. Merge the register update to `main` before claiming the task is registered. Ordinary engineering follow-ups do not require owner approval.
- Keep a visible `next_ready` list current. A coordinator may dispatch several independent READY tasks only when actual role claims, host capacity and resource permits allow it.
- The owner-only manual ChatGPT connection task is intentionally near the end. Its pending state must not block research, architecture, coding, unit tests or provider-independent integration tests.
- External runtime receipts are separate from local tests. Use `WAITING_EVIDENCE` when code is complete but a provider/restore/ChatGPT receipt is unavailable.

## 6A. Mandatory automatic task creation and disposition

The owner has delegated routine internal task decomposition. Every research, design, implementation, review and test window must inspect the work it uncovered before closeout; this obligation does not depend on the owner asking for more tasks.

For every material finding, failed acceptance, regression, new dependency or actionable UNKNOWN:
1. Search the current canonical `main` register and related artifacts by component, normalized problem, symptoms/root-cause hypothesis and expected outcome.
2. If a task already covers the work, link it and update its evidence, scope, dependency or status. Reopen accepted work only if new evidence disproves acceptance or demonstrates regression.
3. Otherwise create a linked child/follow-up task in this register in the same window. Allocate an unused stable `GM-XXXX` ID; do not put actionable work only in notes, a handoff, an UNKNOWN or a TODO.
4. Include a task type in the title (`[ANALYSIS]`, `[ARCHITECTURE]`, `[IMPLEMENTATION]`, `[TEST]`, `[OPERATIONS]` as applicable), priority, status, estimate, dependencies, parent/discovery evidence, bounded scope/non-goals, concrete deliverable and verifiable acceptance criteria.
5. Update the parent task/checkpoint with the child ID and the reason it is needed. A completed research task may be ACCEPTED for its own finding while the linked implementation/test task remains OPEN/READY; never imply that the follow-up is complete.
6. Use READY only when all required dependencies are accepted and the inputs are available; otherwise use OPEN. Mark BLOCKED_OWNER only for a genuine owner-only authority/permission/manual-action boundary.
7. Merge the updated register into canonical `main` in the same window before claiming that the follow-up is registered or relying on it in a successor window. A feature branch or open PR is not the canonical backlog.

If no follow-up is warranted, the parent closeout must explicitly state why the finding is fully resolved or non-actionable. Do not create speculative ticket piles: create tasks only for materially distinct required outcomes. Keep analysis, architecture, implementation and testing separate when they have distinct outputs/acceptance; otherwise include focused tests in the implementation task. Never ask the owner whether to create an ordinary engineering follow-up task; ask only for a real owner-authority, product-policy, credential/access or irreversible-action decision.

## 7. Definition of accepted work

For every accepted task record:
- task ID and revision;
- exact commit SHA and changed paths (or immutable research artifact SHA);
- source refs and versions inspected;
- exact test/command and outcome, or explicit reason no code test applies;
- readback proving the output exists at the canonical path;
- remaining UNKNOWNs and newly created child tasks;
- next READY task(s).

A task closeout without these fields is not acceptance.

## 8. Source-of-truth links

- [Canonical architecture](goal-memory-coordination-mcp-2026-12-27.md)
- [Lifecycle model and scenarios](goal-lifecycle-modeling-2026-12-27.md)
- [Task window execution contract](TASK_WINDOW_CONTRACT.md)
- [Task packet template](TASK_PACKET_TEMPLATE.md)
- [RKB mass book-import case study](case-studies/rkb-mass-book-import-incident-2026-12-28.md)
- [README and repository identity](../README.md)


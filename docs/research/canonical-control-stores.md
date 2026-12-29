# Canonical Goal / Task / control-store discovery (GM-0009)

**Task:** GM-0009 — P0 source audit
**Observed:** 2026-12-29 (UTC)
**Goal Memory repository checkpoint:** `onedayonemasterpiece/goal-memory-mcp`, `main` at start `06c870ff10858dcc5a79c36c43f891cd65947e1e`
**Host source pin:** `onedayonemasterpiece/codex-devcoveer-mcp`, default branch `main`, commit `45ad3a365d761ea81b154cb9a812774ec93b6ae9`
**Method:** read-only source audit of the pinned host main plus scoped live DevCoveer project probes. The local DevCoveer checkout was deliberately not used: it is dirty, on `chatgpt/native-thread-cursor-fix-20261010`, and contains unrelated work.

## Finding

**No inspected generic DevCoveer or Task Launcher interface qualifies as Goal Memory's canonical domain/task store.** Several useful host-level primitives exist, but each has a narrower ownership and data model. Goal Memory still needs its own typed domain persistence on its separately owned PostgreSQL/runtime boundary, unless a future, independently verified generic host API is shown to meet the same authority, scope, revision and durability requirements.

This is a bounded source finding, not proof that no other external service exists. No Goal Memory application or database runtime is present in the inspected repository tree at the current checkpoint; no remote production PG/Kaggle schema was inspected in this task.

## Inspected candidates

| Candidate | Source behavior and evidence | Disposition for Goal Memory |
|---|---|---|
| DevCoveer `works` / `operations` | `process_recovery.py` blob `8553e3c0e160db8ac446be807333c58bc18c97a2`, lines 29–36, 53–105, 112–118, 169–257, 270–310, 340–399. A durable SQLite journal under `~/.local/state/openai-codex-mcp/process-recovery.sqlite3`; generic work checkpoints and operation receipts are scoped to a resolved physical `cwd`. `work_open` captures free-text goal/next-step/incident linkage and request-key idempotency; `work_checkpoint` revision-checks a single work record; operations record request identity, payload digest, work/incident context and outcome. | Reuse as host execution/recovery evidence where its contract applies. It is not a project-wide Goal entity, canonical Task Register/work_item DAG, owner requirement register, Problem/Hypothesis store or role claim. A cwd-scoped process work record must not become a competing backlog or cross-project source of truth. |
| DevCoveer Incident Registry | `incident_registry.py` blob `da3ade3b95b77f5cc44e75ccb3050b8ecb3172a7`, lines 16–25, 57–116, 218–238, 327–396, 398–509. Stores incidents in a host-local JSON v1 file with file locking, atomic replace/fsync and restrictive permissions. Incident records have status/severity, project scope, related incidents and append-like timeline notes; reads and writes enforce project equality. | Useful generic host operational incident history, but not a Goal Memory-owned PG domain store. Do not equate this local host journal with Goal Memory's incident/problem/hypothesis persistence, DB-generation/backup boundary or domain event ledger. Its current project search returned zero records; that is only a scoped host readback. |
| DevCoveer project requirements manifest | `requirements_guard.py` blob `a236e49d3193de73852b077f800fb2bf09e3dd43`, lines 15–20, 35–92, 95–129, 222–270, 282–343. The optional `.devcoveer/requirements.json` is a validated repository-level contract (project + bounded requirement ID/statement/critical/acceptance fields), protected by explicit update authorization and commit checks. | Preserve as a project delivery guard if configured. It is not the authoritative multi-scope owner-requirements register with proposal-vs-accepted decision semantics, source provenance, revision history, withdrawals/supersession and per-Goal applicability required by Goal Memory. Live context for this Goal Memory checkout returned `configured=false`. |
| Managed native worktrees | `native_managed_worktrees.py` blob `3651b28b18b49f810deac55c317ff74a72e26584`, especially lines 24–30, 53–73, 95–144, 211–249; `direct_ops2_worktrees.py` blob `5affddc36bbb323c647da4b0590cb9515a349e0b`; operator guide blob `92aeba52b6a9b2a1eef416ad9dcda7fe031d4385`. Records bind a managed checkout to repository, exact native thread/task reference, branch, base SHA and path; guarded capture/reconcile validates exact worktree and commit. | Reuse for safe per-thread/task code isolation and exact workspace provenance. It does not expose an authoritative Goal Memory role→preferred shared worktree/active holder/role-claim lifecycle. Keep the missing role mapping with GM-0210/GM-0406; do not add another worktree manager. |
| Task Launcher Goal/job records | Existing GM-0008 artifact `docs/research/launcher-integration.md`, SHA-256 `59039fc9073b4379aed32ce47bfa0d5310f45814e70bed719df40720b202a4d7`, audits the live Goal lane and Launcher job/delivery contracts. Its Goal is a recurring execution schedule; task status is delivery/execution transport evidence, not a canonical domain Task record or dependency DAG. | Reuse as the execution/dispatch path. It must not replace Goal Memory's domain Goal and Task Register. Host→Launcher committed-task callback/transaction boundary remains separately UNKNOWN under GM-0407/GM-0409/GM-0512. |
| RKB domain stores and runtime | Goal Memory architecture blob `cfd82060209497f050b22bedf62bf36e1e7ac55d` states (including lines 13, 20, 22 and 1758) that Goal Memory owns a separate PG/runtime/lifecycle and RKB is a source of technical patterns only. | Explicitly excluded as a candidate owner/store/runtime. No Goal Memory schema, code, migration or data is to be placed in RKB. |

## Goal Memory live host probes

The following bounded direct readbacks were taken against the resolved project `goal-memory-mcp` on 2026-12-29:

- `work_list(limit=50)`: `works=[]`, `has_more=false`. This is the DevCoveer host work ledger for this physical checkout, not a scan of external databases.
- `requirements_context`: `configured=false`; manifest path `.devcoveer/requirements.json`.
- `incident_search(query="goal memory", limit=20)`: project `goal-memory-mcp`, `incidents=[]`, `count=0`, `complete=true`.
- GitHub main tree for Goal Memory at `06c870ff10858dcc5a79c36c43f891cd65947e1e` contains design/research documents and `tools/model_goal_lifecycle.py`; it does not contain an application package, tests directory, PostgreSQL migration set or server entrypoint. This corroborates the documentation-only repository checkpoint already recorded in `docs/research/repository-baseline.md`; it does not establish absence of out-of-repository services.

## Minimum product-owned extension point

The current architecture's direction remains coherent: make Goal Memory's own PostgreSQL/runtime the authoritative persistence boundary, with typed, separately modelled records and audited operations for:

- Goal identity, owner, measurable outcome and revisions;
- Task/work_item identity, type, priority, dependencies, readiness, lifecycle, attempts and checkpoints;
- authoritative owner requirements and accepted owner decisions, distinct from proposals;
- Incident, Problem and Hypothesis records with typed links and evidence;
- role accountability/holder and preferred worktree identity, reusing existing guarded workspace mechanics rather than introducing a new lease/lock service;
- append-only domain events/receipts, provenance, scope, idempotency and recovery state.

This report does not pre-empt the exact table/API mapping or runtime topology decision. Those are already assigned to GM-0014, GM-0102, GM-0105 and GM-0112; GM-0205 owns the Goal Memory PostgreSQL migration framework; GM-0207/0208 cover Goal and Task persistence; GM-0209 covers Incident/Problem/Hypothesis mapping; GM-0210 covers role/attempt/checkpoint mapping. The bootstrap static register remains the only project backlog until the runtime Task Register is built and its stable IDs/provenance are migrated; no second queue should be added.

## Evidence limits and UNKNOWNs

- The source pin is the GitHub default-branch commit above; blob SHAs and line ranges are listed per candidate. The DevCoveer local checkout was left untouched because it is dirty on another branch.
- Source test inventories: `tests/test_process_recovery.py` blob `670ab1ad7e31b04e2c8055d703a2def42981897e` includes local synthetic tests for idempotent operation records, checkpoint revision conflict, resume and scope isolation; `tests/test_incident_operations_p1.py` blob `45e5a6943e05a2116a615c639dfa938da77fc0ec` includes incident-store fixtures and project-scope checks. They were **not executed** in this read-only window; fixture results are not live-host proof.
- No Goal Memory PG/Kaggle runtime, external database, schema, role/grant, backup/restore or retrieval path was exercised. The existence and interface of any separate external control service remain **UNKNOWN** outside the inspected DevCoveer main source and available host project probes.
- No application code test applies to this source-discovery task. This audit does not claim implementation, persistence, deployment, provider or production acceptance.

## Task discovery and disposition

**No new child task is necessary.** A search of the current main register and relevant architecture/task scopes found explicit coverage for every material result: GM-0014 (independent runtime architecture), GM-0102 (canonical record mapping), GM-0105 (task lifecycle/role-claim contract), GM-0112 (typed control tools), GM-0205 (own PG migrations), GM-0207/0208 (Goal/Task persistence), GM-0209 (incident/problem/hypothesis mapping), and GM-0210 (role/attempt/checkpoint mapping). The DevCoveer operational work/incident/requirements/worktree primitives are not uncovered implementation needs; their reuse boundaries are captured above and are inputs to those existing tasks. No speculative registry, scheduler, queue, role lock, lease or second database is proposed.

**Next READY task:** GM-0010 (P1) — worktree continuity audit. GM-0014 remains OPEN; all runtime implementation, local suite, own-PG/Kaggle proof, deployment/readiness and manual ChatGPT MCP connection gates remain incomplete.

# Canonical record mapping — GM-0102

**Task:** GM-0102, revision 1
**Status:** decision artifact; implementation is not implied
**Date:** 2026-12-29
**Canonical project:** `onedayonemasterpiece/goal-memory-mcp`
**Design input:** GM-0009, `docs/research/canonical-control-stores.md`, SHA-256 `b363e33359c268890a68e9de3550327ffcdce2a7251d01cc1feef2525dfbe649`

## Decision

Goal Memory's **own PostgreSQL instance and runtime** are the sole authoritative persistence boundary for Goal, Task Register, owner requirements and accepted owner decisions, Incident, Problem, Hypothesis, role claims, execution attempts/checkpoints, domain change receipts and durable memory. Use one owned schema (proposed name: `goal_memory`) within that separately owned instance. The schema name is a design convention; GM-0014 selects the actual deployment/topology and GM-0205 implements the migration ledger.

No inspected DevCoveer or Task Launcher store satisfies the required domain authority, scope, revision and durability contract. RKB's database, schema, runtime, queues, workers, Dataset and recovery machinery are excluded as live Goal Memory infrastructure. RKB is a source of technical patterns only.

This keeps one authoritative store per domain fact. Do not copy domain state into host journals, use memory entries as task rows, or operate a second task queue/register.

## Why this mapping is needed

- **Who notices, and how often:** every independent Goal/role window that needs to resume or change a Goal, Task or owner instruction. Without a domain-owned record it has to reconstruct current authority from separate operational and chat histories.
- **Observed evidence:** GM-0009 inspected DevCoveer work/operation, incident, repository-requirement and managed-worktree stores plus the Task Launcher contract. None qualifies as the canonical Goal/Task/owner-control store. The live scoped host probes found no Goal Memory work or incident records and no configured project requirements manifest. The Goal Memory repository at this checkpoint contains documentation and a simulator, not an application or PG schema.
- **Root cause:** the candidate stores have different owners and semantics (cwd-scoped process recovery, host operational incident notes, optional repository guard, task/thread-bound worktree registration and recurring schedule/delivery). Their data models cannot authoritatively represent a Goal Memory domain revision or its owner decision.

## Canonical mapping

All names below are proposed logical relations in Goal Memory's own `goal_memory` schema, not claims that these tables already exist. Exact DDL, indexes and tool payloads belong to the linked implementation/contract tasks.

| Domain fact | Canonical relations | Authority and key semantics |
|---|---|---|
| Goal identity and outcome | `goals`, `goal_revisions`, `goal_metrics`, `goal_acceptance_criteria` | Goal Memory-owned. Stable `goal_id`; immutable revisions hold owner, outcome, metric definition/target/source, criteria and guardrails. Draft/active/paused/achieved/abandoned transitions are explicit; achieved requires fresh source-backed outcome evidence. |
| Task Register / WorkItem | `work_items`, `work_item_revisions`, `work_item_revision_goal_links`, `work_item_dependencies`, `work_item_attempts`, `work_item_checkpoints` | One canonical project-scoped Task Register. A Task has at most one owning Goal; revision-scoped supporting-Goal links let one Task contribute to other Goals without duplication. Dependencies are one project-wide acyclic all-of DAG and may cross Goal associations, but never project boundaries. Attempts and checkpoints are durable execution state, not a second queue. The current Markdown register is a bootstrap backlog/provenance map until runtime Task Register migration is accepted; it must not coexist as a second active queue. |
| Owner requirements | `owner_requirements`, `owner_requirement_revisions` | Authoritative, owner-authored directives with exact source ref, scope (project/Goal), force (MUST/SHOULD/MAY), revision and applicability. Only accepted revisions affect execution. Historical revisions remain readable. |
| Owner proposals and decisions | `owner_proposals`, `owner_decisions` | A proposal is non-authoritative and never changes the applicable directive set. Accept/reject/withdraw/supersede is an immutable owner decision against an exact proposal or requirement revision, with authenticated owner principal and source/evidence. Acceptance creates or revises the authoritative requirement in the same PG transaction; a model cannot self-accept a proposal. |
| Incidents | `incidents`, `incident_revisions`, `incident_evidence` | Goal Memory domain incidents have their own severity/status/timeline and typed links. Host/DevCoveer operational incidents may be referenced as external evidence, but are not silently promoted into this domain store. |
| Problems and hypotheses | `problems`, `problem_revisions`, `hypotheses`, `hypothesis_revisions`, typed relation/evidence rows | Independent Problem and Hypothesis lifecycles; hypothesis verdicts require falsifiable claims and evidence refs. Incident closure does not close a Problem or Goal. |
| Role accountability and claims | `role_claims`, `role_worktree_bindings` | Goal Memory owns the logical role, current holder/claim revision and role-to-preferred-checkout reference. The checkout itself remains managed by the existing DevCoveer managed-worktree capability; store its exact repository/path/branch/HEAD identity, not a clone or a second worktree manager. A role claim is domain state, not a time lease or process lock. |
| Domain mutation evidence | `domain_events` | Append-only record of committed domain changes, actor/principal, entity/revision, operation/request identity, payload digest, source/evidence refs and result reference. A scoped unique idempotency key in this ledger supports lost-ACK reconciliation; do not create a second receipt database. |
| Shared and role-scoped memory | `memory_entries` plus source-reference/search projection relations | One appendable searchable journal with global/project/role scopes. Role scope is a retrieval dimension, not an ACL. Memory is context/evidence, never the canonical Task, owner requirement or Goal store. |

The entity tables own current state; their revision tables preserve immutable history. Typed evidence/source references are linked to the domain records and events rather than copied as untraceable prose. Foreign keys and every read/write predicate retain project and applicable Goal scope.

## Mutation and revision boundary

Every consequential domain mutation is a **short transaction on Goal Memory's own PostgreSQL connection/generation**:

1. Derive and authenticate the caller principal from the trusted MCP/runtime context; do not trust a caller-supplied principal string.
2. Validate tenant/project/Goal/role scope, the allowlisted operation and the expected entity revision.
3. Enforce optimistic concurrency with a revision compare-and-swap or equivalent row constraint. On a stale revision, return a conflict with the current revision; do not overwrite it.
4. Insert the immutable revision (where applicable), update the current entity head, append the `domain_events` receipt and persist the scoped idempotency key plus request digest in that same transaction.
5. Commit before reporting the domain result as accepted/Saved. A replay with the same key and same digest returns the recorded result; the same key with a different digest is rejected.
6. If the connection is lost around commit, resolve by the same idempotency key against the canonical ledger before retrying. Do not infer success from a transport ACK, and do not infer compute/resource release from a DB commit; these are distinct protocol facts.

For Task mutations that add or remove `work_item_dependencies` edges, run graph read/validation/write at PostgreSQL `SERIALIZABLE` isolation. A serialization failure rolls back the complete mutation and returns a safe conflict for caller reconciliation; do not hide it with an automatic retry. This is native transaction isolation, not a separate coordination service.

No database transaction spans an agent window. One accepted append/update commits independently; an interrupted window leaves its committed history available to the next window. Task attempt/checkpoint state is persisted as ordinary typed records. Role-claim takeover/reconciliation must use a current claim revision and concrete execution evidence; no TTL, timer, lease service or separate lock manager is introduced. GM-0105 and GM-0210 define and test the exact claim/attempt transition and concurrency constraint.

## Typed API ownership

The MCP surface is the only supported domain API; it exposes typed operations, not arbitrary SQL or caller-selected handlers:

- `goal.*` for Goal read/create/revise/transition/review;
- `task.*` for Task Register read/create/revise/next/start/checkpoint/closeout;
- `owner_requirement.*`, `owner_proposal.*` and owner-authenticated `owner_decision.*`;
- `incident.*`, `problem.*` and `hypothesis.*`, each with separate lifecycle tools;
- `role.*` for claim/read/handoff and preferred worktree binding;
- `memory.append` and `memory.search` for the journal only.

Each write carries an authenticated principal, exact target/revision, stable idempotency identity and domain receipt. The server validates the operation and its scope. GM-0108 owns the full authorization model; GM-0105/GM-0112 own lifecycle and tool contracts. This document does not claim those tools or policies are implemented.

## Existing host and donor mechanisms: reuse boundaries

| Existing mechanism | Reuse it for | Do not use it as |
|---|---|---|
| DevCoveer `works` / `operations` | Host process checkpoints and operation receipts scoped to a resolved physical `cwd`; link exact IDs from domain evidence when useful. | Goal or Task Register, owner-requirement authority, Problem/Hypothesis store or project-wide role claim store. |
| DevCoveer Incident Registry | Host operational incident timeline for host/runtime failures; retain project scoping. | Goal Memory domain Incident/Problem/Hypothesis persistence or its PG backup boundary. |
| DevCoveer `.devcoveer/requirements.json` | Optional repository delivery guard when explicitly configured. | Owner instruction register with accepted-vs-proposed decisions, scope/revision history and runtime applicability. It was `configured=false` in the observed Goal Memory project. |
| DevCoveer managed worktrees | Exact thread/task checkout isolation, addressable workspace and HEAD/diff provenance. | Role-to-preferred-worktree authority or a new Goal Memory worktree manager. Goal Memory stores a reference/binding only. |
| ChatGPT Task Launcher Goal/jobs | Recurring window scheduling, child dispatch and transport/delivery receipts. | Domain Goal outcome, Task Register, dependency graph or accepted Task result. |
| RKB PostgreSQL/WSS/BgeQueue/BGE/Dataset | Source-level patterns for ownership, transactions, protocol, admission and restore. | Any live Goal Memory schema, row, role/grant, runtime, worker, queue or backup. |

## Backup, restore and recovery inclusion

Goal Memory's backup boundary is the **complete separately owned PostgreSQL instance/generation**, not a subset of memory tables. A consistent backup/restore must include:

- Goals, all revisions/metrics/criteria and lifecycle history;
- the complete Task Register, dependencies, attempts, checkpoints and task-closeout evidence;
- accepted owner requirements, all revisions, proposals and immutable owner decisions;
- Incident, Problem and Hypothesis records, links, evidence and timelines;
- role claim/current-holder history and preferred-worktree references;
- append-only domain events, idempotency identities and durable command-result references;
- memory entries, provenance and any persisted vector projection;
- the schema migration ledger and exact schema/database generation identity.

Search indexes/projections that are provably derived may be rebuilt from restored canonical rows, but rebuild must preserve source IDs, scope and visibility semantics. The operational protocol for snapshot, WAL, verification, replay, writer-generation handover and rollback is owned by GM-0014/GM-0109/GM-0503. Do not use an RKB Dataset or RKB database as Goal Memory's backup source.

## Boundaries deliberately left to existing tasks

- **Runtime topology, actual PG owner/process/endpoint/generations and deployability:** GM-0014 and GM-0109.
- **Task transition, role claim, interrupted attempt/checkpoint and takeover rules:** GM-0105; exact record mapping and transaction constraints: GM-0210.
- **Authenticated principals, authorization and owner-only transitions:** GM-0108; typed tool input/output contracts: GM-0112.
- **Migration DDL/ledger and least-privilege roles:** GM-0205/GM-0206.
- **Entity persistence:** Goal GM-0207; Task Register GM-0208; Incident/Problem/Hypothesis GM-0209; role/attempt/checkpoint GM-0210.
- **MCP runtime composition and live provider deployment:** GM-0015/GM-0016 and later staging/acceptance tasks.

The audit did not inspect arbitrary external services or an existing Goal Memory database. Whether an independent external control API exists remains UNKNOWN; no such API is assumed. The current repository contains no Goal Memory application, migration or test implementation at this checkpoint. This is a source-backed design decision, not a database deployment or live-read/write acceptance.

## Task discovery and disposition

No new task ID is required. Every material implementation boundary found here is already owned by stable canonical tasks listed above: GM-0014, GM-0105, GM-0108, GM-0112, GM-0205–GM-0210, GM-0109 and GM-0503. Their statuses are not changed by this design artifact; implementation and live acceptance remain open. No duplicate backlog, task queue, owner-requirement registry, role lease/lock or recovery store is proposed.

## Acceptance record

- **Decision artifact:** this file, `docs/design/canonical-record-mapping.md`.
- **Source evidence:** Goal Memory main checkpoint `b2d06258adb07f68d906d1b248470a5023b4e588`; GM-0009 research SHA above; GM-0008 Launcher audit SHA `59039fc9073b4379aed32ce47bfa0d5310f45814e70bed719df40720b202a4d7`; repository owner correction in Working Memory Entry 0039 and canonical README evidence boundary.
- **Verification type:** source-grounded architecture decision/readback; no code test applies. No Goal Memory PG, Kaggle, RKB database, schema migration, backup/restore, runtime, deployment or ChatGPT client connection was exercised.
- **Next critical-path task:** GM-0014 — P0 independent Goal Memory runtime architecture. Its research dependencies GM-0013 and GM-0005/0006/0007 are accepted; promote it to READY in the canonical register. The overall Goal remains incomplete.

# MCP bootstrap, Goal/Task review and continuation-context contract

**Task:** GM-0103 / r1
**Status:** accepted design contract; implementation and live runtime acceptance are not implied
**Canonical source checkpoint:** `onedayonemasterpiece/goal-memory-mcp`, `main` at `7742dbe99711702302ccb1296adac65d4dd2b723`
**Scope:** read-only bootstrap, Goal/Task review and compact continuation context. This document does not define persistence DDL, mutation tools, memory search/append or worktree operations.

## 1. Decision and ownership

The first MCP surface is a fixed, self-describing set of read-only tools. Every response is a bounded projection of current Goal Memory domain state; it is not itself a domain decision, task claim, dispatch receipt or write receipt.

The server is the standalone authenticated Goal Memory ASGI MCP application selected by GM-0014. It reads only Goal Memory's independently owned PostgreSQL instance and its canonical records. RKB's WSS route, PostgreSQL, `rkb_v4`, Dataset, BgeQueue, BGE process and recovery controller are not runtime dependencies. The static Markdown task register remains the bootstrap backlog until the Goal Memory runtime Task Register is implemented and accepted; do not silently combine it with a second active queue.

The bootstrap path is:

```text
authenticated MCP connection
  -> fixed tool and input-schema validation
  -> derive principal from trusted connection context
  -> authorize exact Goal/project scope
  -> read one bounded, coherent Goal Memory PG view
  -> attach source/revision/freshness metadata
  -> return compact result with explicit UNKNOWNs
```

All tools below are read-only. The server must not create/activate/revise a Goal, change requirements, claim/start/complete a Task, dispatch a Launcher job, mutate a role claim, acknowledge a review, or create a checkpoint while serving these calls.

## 2. Authority, identity and freshness

### 2.1 Authenticated scope

- The principal is derived by the authenticated transport/runtime. No tool accepts a caller-supplied `principal_id`, owner flag, role permission or tenant identity as proof of authority.
- A `goal_id`, `task_id` or project filter is a selector only. The server authorizes access to the resolved record and its project before returning content.
- Role keys and role names are accountability/search dimensions, not access-control grants. A role filter never broadens project permissions.
- Unauthenticated calls fail closed. An inaccessible record must not be disclosed through a broader list or bootstrap response.

### 2.2 Evidence classes must remain distinct

| Class | Meaning in these responses | Authority |
|---|---|---|
| `VERIFIED` | Read from the current authoritative source at the reported revision/generation | Goal Memory PG for domain rows; exact source/provider receipt for the external fact it owns |
| `ACCEPTED_DECISION` | An owner-authenticated decision exists for the exact proposal/requirement revision | Owner-decision record in Goal Memory PG |
| `PROPOSED` | A proposal exists but has not been decided by the owner | Proposal record only; it does not change applicable requirements |
| `CLAIMED` | A current role/task claim is recorded | Claim/attempt record; it does not prove productive work or task completion |
| `OBSERVED` | A time-stamped external observation or provider receipt was read | Exact source and observation time; not inferred from a local status label |
| `UNKNOWN` | The authoritative source could not establish the requested fact | No inference from absence, stale cache, proposal text or a transport ACK |

An accepted owner decision and a pending proposal are different records and states. Bootstrap/review returns active requirements from the authoritative requirement register, with exact IDs, revisions, scope, force, source refs and any accepted decision ref. Pending proposals are shown separately as proposals/conflicts; they never suppress or supersede an active requirement.

### 2.3 Freshness envelope

Every successful tool result carries a common `observation` object:

```json
{
  "observed_at": "RFC3339 timestamp",
  "source": "goal_memory_pg",
  "database_generation": "exact generation",
  "writer_generation": "exact generation",
  "schema_revision": "applied schema revision",
  "snapshot_ref": "opaque read-snapshot reference",
  "freshness": "CURRENT"
}
```

The example is illustrative, not a claim that the fields or database exist today. A record also carries its own entity/revision and source refs. The read path must not mix an old cached result with a newer PG row and label the combined result current. If a source is unavailable, the response names it and reports `UNKNOWN`; an empty array must mean a verified empty result, never “query failed”. A last-known observation may be shown only with its original timestamp and an explicit `UNKNOWN` current state.

## 3. Fixed tool inventory

The server registers the following fixed tools. Names and JSON schemas are returned by normal MCP tool discovery; descriptions are concise but normative. Limits are part of validation, not suggestions.

| Tool | Purpose | Side effects |
|---|---|---|
| `goal.bootstrap` | One compact entry point for a known Goal and its applicable project context | None |
| `goal.get` / `goal.list` | Read one Goal or a bounded page of authorized Goals | None |
| `goal.review` | Evaluate current Goal progress, criteria coverage, blockers and evidence gaps | None |
| `task.get` / `task.list` | Read exact Task cards or a bounded page | None |
| `task.next` | Return the highest-priority currently eligible Task candidate and selection basis | None; no claim/start/dispatch |
| `task.continuation_context` | Return a compact, evidence-linked resume packet for one exact Task/attempt | None |

No generic SQL, caller-selected handler name, dynamic tool registration, arbitrary path or unbounded history retrieval is exposed.

### 3.1 `goal.bootstrap`

**Input**

```json
{
  "goal_id": "exact stable Goal ID",
  "known_requirement_revisions": [
    {"requirement_id": "exact ID", "revision": 3}
  ],
  "task_limit": 12
}
```

- `goal_id` is required and exact.
- `known_requirement_revisions` is optional, unique by requirement ID and bounded to 64 entries. It is only a comparison hint; it never grants authority or records an acknowledgement.
- `task_limit` defaults to 12 and is bounded to 1–20. Other collections have server-owned compact caps and explicit truncation metadata.

**Output**

- `goal`: stable ID, project ID, current revision, persisted lifecycle state, owner/source ref, outcome, metric definitions/current observations and acceptance criteria.
- `requirements`: separate project and exact-goal active requirement summaries (ID, revision, MUST/SHOULD/MAY force, source ref, accepted decision ref); revision delta against the supplied comparison hint; pending proposals/conflicts in a separate collection. Return exact text for the initial review or a changed/review-due requirement; otherwise a compact summary is sufficient.
- `task_board`: bounded summaries with stable task IDs/revisions, persisted status, dependencies, computed eligibility, blockers and exact reasons. Persisted status and computed readiness are separate fields.
- `execution`: latest verified product contribution and relevant task/attempt/checkpoint/provider receipt references. A Launcher delivery receipt is not a Task completion receipt.
- `blockers`: linked Problems/Hypotheses and open decisions with their evidence refs and current source state.
- `unknowns`: exact facts that could not be established, the authoritative source that was unavailable or missing, its last observation if any, and the next safe read/probe.
- `observation`: the freshness envelope in §2.3.

Bootstrap is intentionally compact. It does not copy the architecture, full chat history, full task/session logs or entire memory journal. Memory hits are not fabricated or embedded in this tool: memory search is a separate contract (GM-0104/GM-0111). Physical worktree inspection/resolution is also excluded and belongs to the separate worktree capability (GM-0010/GM-0107/GM-0113); a stale path/status snapshot must not be represented as a live observation.

### 3.2 `goal.get` and `goal.list`

- `goal.get` requires one exact `goal_id` and returns the current revision plus a bounded revision summary and source refs.
- `goal.list` accepts optional lifecycle-state filters and a bounded page size (default 20, maximum 50) plus an opaque continuation cursor. It is scoped to the authenticated principal's authorized projects.
- Draft, active, paused, achieved and abandoned are persisted lifecycle states. A draft is never presented as active. A task count, review result or stale metric is never substituted for Goal outcome evidence.

### 3.3 `goal.review`

**Input:** exact `goal_id`; optional `known_requirement_revisions` as in bootstrap.

**Output:** a read-only review projection containing:
- goal revision/state and latest authoritative metric observation with age/source;
- acceptance-criterion coverage (`satisfied`, `unsatisfied`, `unknown`) and evidence refs for each criterion;
- task/dependency summary with persisted status separated from computed eligibility;
- open blockers, linked Problems/Hypotheses, unresolved proposals and requirement delta;
- current verified outcome, remaining gap and explicitly listed UNKNOWNs.

The derived review classification is descriptive (for example `on_track`, `at_risk`, `blocked` or `insufficient_evidence`), not a persisted Goal transition. It must include its basis and observation time. `goal.review` does not claim tasks, start execution, create child jobs or dispatch the Launcher. Serial progress is provided by the existing recurring Goal lane; optional child dispatch is a separate, later capability.

### 3.4 `task.get`, `task.list` and `task.next`

- `task.get` requires an exact `task_id`; returns the current revision, brief, priority, persisted status, dependencies, acceptance criteria, evidence refs, linked records and relevant native Launcher receipt refs.
- `task.list` accepts authorized project/goal filters, role/work-type/status/readiness filters and a bounded page size (default 20, maximum 50). Persisted status and computed readiness are separate. A role filter is not authorization.
- `task.next` accepts an optional exact `goal_id` and optional role selector. It returns at most one highest-priority eligible READY candidate with task revision, satisfied/unsatisfied dependencies and selection basis. With no candidate it returns bounded blocked candidates and their reasons. It is strictly read-only: it does not claim the task, create an attempt, open a worktree or submit a Launcher request.

The actual dependency-DAG and claim eligibility algorithm is owned by GM-0413 and GM-0105. Until that logic is implemented and accepted, a response must identify the readiness source/algorithm revision or report computed eligibility as `UNKNOWN`; it must not present a guessed “next task” as verified.

### 3.5 `task.continuation_context`

**Input:** exact `task_id`; optional exact `attempt_id` when the caller is resuming a known attempt.

**Output:** a bounded continuation packet:
- task ID/revision, persisted status, exact dependency state and acceptance criteria;
- the selected attempt's identity/state, role-claim reference and last durable checkpoint reference;
- operation/job IDs and receipts relevant to the checkpoint, with provider state and observed time kept distinct;
- completed work units/evidence refs, remaining acceptance items, unresolved UNKNOWNs and one next safe action;
- an explicit `resume_recommendation`: resume the same attempt, inspect the original ambiguous operation, select another eligible Task, or no safe continuation.

If no `attempt_id` is supplied and more than one attempt could be the current continuation, return the candidates and an ambiguity/UNKNOWN reason; do not silently choose an arbitrary attempt. Never infer completion from a missing final report. Do not copy entire logs or reconstruct an absent checkpoint from prose. This tool reads existing task/attempt/checkpoint records; writing checkpoints and changing lifecycle state belong to GM-0105/GM-0112 and later implementation tasks.

## 4. Error and UNKNOWN behavior

| Condition | Result |
|---|---|
| Malformed or out-of-bound input | `INVALID_ARGUMENT` with field-level, sanitized detail |
| No authenticated principal | `UNAUTHENTICATED` |
| Principal lacks project/Goal access | `FORBIDDEN` (without leaking record content) |
| Exact authorized-scope ID does not exist | `NOT_FOUND` |
| Goal Memory PG/read source is unavailable or not ready | Tool error `SOURCE_UNAVAILABLE` / `NOT_READY`; never a successful empty result |
| A requested external provider/Launcher fact has no usable receipt | Successful response with that fact marked `UNKNOWN`, source and last observation stated |
| Stale expected revision supplied for a read comparison | Return current revision and mark the comparison stale; do not mutate |

An UNKNOWN is not a new task status and does not stop unrelated reads. Preserve the exact reason: source unavailable, no receipt, stale observation, ambiguous attempt, not configured or not applicable. These are not interchangeable. Do not label `NOT_CONFIGURED` as a provider error or a missing receipt as proof of failure.

## 5. MCP discovery and operational boundary

- `initialize` advertises the fixed server identity/capabilities and concise workflow instructions. `tools/list` returns the fixed names, descriptions and schemas above. The server does not register tools dynamically from client input.
- Tool discovery success proves only that the MCP application exposed its static registry. It does not prove PG readiness, authenticated project access, current Goal data, successful persistence or deployment acceptance.
- A normal tool call uses the Goal Memory-owned reader path and returns a bounded result. These tools do not open writer transactions. The implementation must preserve the database/writer generation and schema metadata needed to make the read provenance interpretable.
- Readiness and sanitized health/diagnostics are a separate contract (GM-0204). Do not turn `tools/list` into a hidden health check or add a new readiness service here.
- The current ChatGPT MCP connection remains an owner-only manual client action after deployment; this contract does not claim that connection has been performed.

## 6. Deliberate exclusions and task boundaries

| Excluded from GM-0103 | Existing owner task |
|---|---|
| Memory append/search, scope/provenance and lexical/dense behavior | GM-0104, GM-0111, GM-0301–0310 |
| Task transitions, claims, attempts, checkpoints and resume-state mutation | GM-0105, GM-0210, GM-0404–0405 |
| Owner requirement add/proposal/decision/review acknowledgement and control mutations | GM-0102, GM-0112, GM-0403, GM-0411 |
| AuthN/AuthZ policy and security enforcement | GM-0011, GM-0108, GM-0507 |
| Goal and Task persistence and write tools | GM-0207–0208, GM-0401–0402 |
| Worktree registration, resolution and role binding | GM-0010, GM-0107, GM-0113, GM-0406 |
| Readiness/health implementation | GM-0204 |
| Dependency eligibility implementation and focused test coverage | GM-0413, GM-0501 |
| Runtime package, MCP transport and live provider composition | GM-0015–0016, GM-0201–0203 |
| Memory-backed retrieval and evaluation | GM-0305–0310, GM-0504, GM-0517 |

Do not add a second server, local database, cache, queue, scheduler, task registry, memory journal, worktree manager or recovery controller. No additional mechanism is justified by this read-contract task.

## 7. Source basis and task disposition

This contract resolves GM-0103's bounded design question against the current canonical source checkpoint:

- Repository instructions and execution rules: `AGENTS.md`, `docs/TASK_WINDOW_CONTRACT.md`, `docs/TASK_PACKET_TEMPLATE.md`.
- GM-0004 `docs/research/rkb-wss-transport.md`: records that the donor's current RKB query protocol is not a Goal Memory API and no supported generic cross-repository typed-handler registrar was established. This contract therefore defines Goal Memory's own fixed tools; it does not route handlers through RKB.
- GM-0005 `docs/research/rkb-postgres-runtime.md`: source patterns only. Its concrete owner, PG roles, socket, migration ledger and restore path are RKB-owned and excluded.
- GM-0009 `docs/research/canonical-control-stores.md` and GM-0102 `docs/design/canonical-record-mapping.md`: Goal Memory's own PG is authoritative for Goals, Task Register, owner requirements/decisions, claims, attempts, checkpoints, receipts and memory; no host work journal or memory row substitutes for those records.
- GM-0014 `docs/design/goal-memory-runtime-architecture.md`: standalone authenticated ASGI MCP application and separate Goal Memory-owned PostgreSQL; fixed typed tools; read, PG commit, transport ACK and actual compute release are distinct facts.
- GM-0100 `docs/design/goal-execution-mode.md`: the recurring Goal lane is the default serial-progress path; `task.next` is read-only and selection does not imply claim/start/dispatch.
- GM-0101 `docs/design/requirements-traceability.md`: owner correction §58 and accepted GM-0014 supersede historical RKB-sharing text; requirements and accepted decisions remain distinct from proposals.

**Task discovery:** no new follow-up task is required. Material implementation and verification gaps found here are already assigned to GM-0105, GM-0108, GM-0111/0112, GM-0204, GM-0207/0208, GM-0401/0402/0405/0413 and GM-0501/0507. Those tasks remain unfinished; this document does not mark them accepted.

**Acceptance boundary:** this is a source-grounded design contract. No MCP server, PG query, database migration, runtime, Kaggle operation, deployment, ChatGPT client connection or automated code test was executed by GM-0103. Those are implementation/live acceptance gates, not inferred successes.

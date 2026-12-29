# Memory append/search data-flow contract (GM-0104)

**Task:** GM-0104, revision 1
**Status:** accepted design contract; implementation is not implied
**Date:** 2026-12-29
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp` (`main`)
**Selected runtime:** standalone Goal Memory ASGI MCP application + separate Goal Memory-owned PostgreSQL instance in the same isolated target (GM-0014)
**Related contracts:** `docs/design/goal-memory-runtime-architecture.md`, `docs/design/canonical-record-mapping.md`, `docs/design/mcp-bootstrap-contract.md`

## 1. Purpose and decision

This contract defines the data flow and evidence semantics for durable `memory.append` and ephemeral `memory.search`. Exact MCP JSON schemas, argument limits, and tool error names remain with GM-0111; migrations and implementation remain with GM-0301–0307 and GM-0501/0502/0504.

The following decisions are normative:

1. Goal Memory's own PostgreSQL instance is the only canonical memory store and durability authority. The MCP application connects to it through its private endpoint and accepted database/writer generations.
2. An append is one allowlisted domain command. Its canonical entry, source references, idempotency receipt/event and the state needed to project it for search are committed atomically in that database.
3. PostgreSQL commit is the only event that makes an entry **Saved**. The committed entry is immediately available to lexical/exact retrieval; model loading, chunking, vectorization and BGE availability are not prerequisites.
4. Dense retrieval is an asynchronous, derived projection of the canonical entry. Its absence or failure never invalidates the append and never turns a lexical no-hit into proof that no knowledge exists.
5. Search is a bounded read, not a durable command. It does not enter a command queue, reserve a remote job or receive an append receipt.
6. Persistence commit, MCP response delivery and actual compute-resource release are distinct facts. The first runtime topology has no remote compute hop for ordinary append/search and must not invent a release receipt for one.
7. Only three memory scopes exist: `global`, `project` and `role`. Role keys are retrieval labels, not ACLs; `goal_id` is an optional lifecycle tag, not a fourth scope.

This artifact is a data-flow contract, not a claim that the service, database, tables, MCP tools, BGE worker or target have been implemented or exercised.

## 2. Ownership and logical records

The selected composition is:

```text
MCP client
  | authenticated MCP Streamable HTTP request
  v
Goal Memory ASGI application
  | fixed memory.append / memory.search handlers
  | principal + project/scope authorization
  | bounded reader / writer pools
  | bounded same-target indexing/admission path
  v
Goal Memory-owned PostgreSQL
  | canonical memory entry + source references
  | append-only domain event / idempotency receipt
  | lexical search projection
  | durable source-to-projection identity/state
  | derived chunk/vector projection
```

The following are logical responsibilities, not a pre-emptive DDL prescription:

| Logical record | Authority and purpose |
|---|---|
| Memory entry | Canonical immutable content, stable entry ID, scope, project association, optional role keys and goal tag, kind, creation/source metadata and content digest. |
| Source references | Separate typed references to the originating artifact/message/operation/commit or other evidence, retaining exact identifiers and revisions where available. Do not hide provenance in unstructured body text or embedding input. |
| Domain event / operation receipt | Append-only actor, operation/request identity, request digest, committed entry/result reference and commit outcome. It is the same canonical transaction/store, not a second receipt database. |
| Lexical projection | PostgreSQL exact-ID and FTS representation whose visibility follows the canonical commit. It may be a generated/indexed representation; the migration task selects the concrete DDL. |
| Semantic projection state | Goal Memory-owned source revision, projection/model identity, chunk identity and progress/result metadata needed for the same-target worker to continue without duplicating derived output. |

Memory is not the Goal, Task Register, owner-requirement, proposal/decision, Incident, Problem or Hypothesis store. Those remain typed canonical records under the mapping in GM-0102. In particular, owner requirements are retrieved from their authoritative register and are not ordinary searchable memory entries.

## 3. `memory.append` — durable command

### 3.1 Validate before writing

The server derives the principal from the authenticated MCP/runtime context. It validates the fixed operation schema, project membership, allowed memory scope, scope-specific fields, source-reference shape and request identity before accepting the mutation. Caller-supplied project IDs, role keys or scope values are filters/data to validate, never proof of authority.

The request carries a stable idempotency key and a canonical semantic request digest. The digest covers the fields that define the requested memory entry and provenance, not volatile transport metadata. The precise JSON shape and canonicalization rules are part of GM-0111/GM-0302.

### 3.2 One canonical transaction

Within one short transaction on the accepted Goal Memory database/writer generation, the application:

1. reserves or resolves the scoped idempotency identity under a database uniqueness constraint;
2. inserts the canonical memory entry once;
3. inserts its typed source-reference rows;
4. records the append event/operation receipt and its request digest/result reference;
5. records the durable projection identity/state needed by the Goal Memory-owned indexing path; and
6. ensures the entry's exact-ID/lexical representation is part of the same committed visibility boundary.

These writes either commit together or roll back together. No memory entry may be reported Saved while its canonical entry/receipt/source provenance is only local, pending in a relay, or uncommitted. No process-local journal, SQLite mirror, DevCoveer store or second database may become an alternate source of truth.

### 3.3 Idempotency and response

The idempotency key is scoped to the authenticated project/operation boundary. Repeating the same key with the same semantic digest returns the original entry ID and recorded outcome; it does not insert a second entry or a second set of source references. Reusing the key with a different semantic digest returns a conflict and leaves the original entry unchanged.

The append response distinguishes:

- **Saved:** the canonical PostgreSQL transaction committed and its exact durable receipt/entry ID exists;
- **BGE projection:** separately reports pending, ready or error for the derived semantic representation;
- **response delivery:** the MCP response was produced/sent on the current request, which is not the persistence authority.

A pre-commit validation or transaction failure is not Saved. If the connection is lost around commit, the client/server resolve the original key against the canonical receipt. They must not invent a new key to hide an ambiguous outcome. The response is returned only after commit or after resolving the already committed receipt.

There is no distinct control-plane “remote-confirmed accepted” persistence stage in the selected single-target ASGI/PG topology. A request accepted by an in-memory handler is not durable, and sending an MCP response before commit is forbidden. If a later architecture introduces a separately owned remote command transport, its intent-delivery receipt must be specified as a separate contract and must not be retrofitted by importing RKB's private WSS/ControlSpool.

### 3.4 Immediate lexical visibility

After the transaction commits, the entry is findable by exact identifier and PostgreSQL lexical/full-text search under the caller's authorized scope. This guarantee does not wait for:

- BGE model startup or inference;
- chunk creation or embedding completion;
- vector-index availability;
- a later memory-search request or explicit “publish” step.

The append response can report lexical availability from the committed contract; it must not issue an automatic second `memory.search` merely to demonstrate the guarantee.

## 4. `memory.search` — ephemeral read

Search validates the authenticated principal and derives the authorized project boundary before applying caller-selected search filters. It uses the Goal Memory-owned PostgreSQL reader path and returns a bounded set of hits. It does not create a durable work item, dispatch request, mutation receipt or replayable command.

### 4.1 Retrieval order and availability

The lexical branch supports exact identifiers and PostgreSQL FTS with scope/time filters. It is available immediately for every committed entry and remains usable during cold start, resource pressure or temporary BGE unavailability.

The dense branch searches only compatible derived projections. Lexical retrieval and query-side encoding/retrieval may run independently within the selected Goal Memory runtime. When compatible vectors exist, the application combines lexical and dense candidates using the accepted retrieval/fusion policy. FTS must not be a prefilter that prevents the dense branch from finding semantic matches.

If BGE is unavailable, the request returns truthful lexical-only results where available and marks the match mode as lexical. It must not label lexical-only output as dense/hybrid, report a synthetic BGE success, or interpret absence of dense results as absence of knowledge.

### 4.2 Result provenance

Each hit includes, within bounded response limits:

- stable memory entry ID and a concise content excerpt;
- `matched_by` = `lexical`, `dense` or `hybrid`;
- scope, project identity and applicable role keys;
- creation/freshness metadata sufficient to distinguish historical context from current evidence;
- exact source references and their revisions/identifiers when present; and
- a stored next step or known failure when that was part of the entry.

Similarity is not authority. A hit does not prove that its content is current, verified or an accepted owner decision. For current runtime state, code, configuration, policy or owner requirements, the caller follows the source reference to the current authoritative record and revision. Conflicting sources remain distinguishable; a memory summary never silently supersedes a newer source receipt.

A no-hit is simply a no-hit for the requested query/filters. It is not proof that no relevant knowledge exists outside the retrieved scope or terms.

## 5. Scope, role labels and provenance

The journal has exactly three scopes:

| Scope | Meaning |
|---|---|
| `global` | Reusable knowledge available across authorized projects. |
| `project` | Durable practices, architecture, findings and decisions for one project. |
| `role` | Work history or procedures associated with one or more roles inside a project. |

For a project-context search, the default candidate set includes authorized global and project entries plus all role entries in that project. An explicit `role_keys` filter narrows the results; it does not establish access control. A record tagged with multiple role keys is stored once. Switching the active role does not move, duplicate or hide the entry from other authorized roles.

`goal_id` is an optional lifecycle tag on eligible project/role entries. It can select current-goal context and support goal-scoped cleanup under the accepted lifecycle rules. It is not a scope and does not create a fourth partition. Goal cleanup must never delete global knowledge, persistent project/role entries without that goal tag, owner requirements or unrelated task/domain records.

Source references are retained as typed relational provenance. They should identify the exact evidence the author relied on (for example a file path plus commit, provider operation/receipt ID, message ID, or external artifact revision). Missing source evidence stays missing/UNKNOWN; the server must not fabricate a URL, source ID, timestamp or verification level. A memory assertion is not promoted to a verified fact merely because it was saved.

## 6. Asynchronous semantic projection

The canonical memory entry is immutable input to the derived indexing path. The Goal Memory-owned worker may chunk long content, encode chunks and persist vectors using a model/index contract selected for Goal Memory. Short entries need not be split into artificial chunks. Chunk rows/vectors retain their parent entry ID and compatible source revision; source references remain relational metadata and are not copied into embedding text.

Projection identity is stable for the source entry revision, chunk and accepted model/space identity. Reprocessing/reconnect reconciles that same identity instead of creating duplicate chunks or vectors. The worker's durable projection state resides in Goal Memory's own PostgreSQL instance. Bounded admission, resource ownership, model pin, chunk sizing and capacity policy are implementation/measurement work under GM-0307 and GM-0506; this contract does not copy RKB's concrete queue, model pins, dimension, limits or worker.

Projection outcomes are independent of persistence:

| Projection outcome | Append/search consequence |
|---|---|
| Pending | Entry remains Saved and lexical-searchable; dense retrieval may not yet return it. |
| Ready | Compatible dense retrieval may return it; source entry and provenance remain canonical. |
| Error/unavailable | Entry remains Saved and lexical-searchable; search degrades honestly to available retrieval. |

No second daemon, broker, scheduler, vectorization queue or local DevCoveer inference fallback is introduced by this contract. The indexing/admission path remains inside the selected Goal Memory runtime composition unless measured evidence and a separate architecture decision justify a change.

## 7. Commit, transport acknowledgement and resource release

These are separate state/evidence dimensions:

| Fact | What it proves | What it does not prove |
|---|---|---|
| PostgreSQL commit + canonical operation receipt | The memory append is durably Saved in Goal Memory's accepted database generation. | That the caller received the response or that any compute resource has been released. |
| MCP response/transport outcome | The server produced/sent a response for this request; a disconnect can still leave the client unsure whether it received it. | Durability before commit, exactly-once network delivery or worker completion. |
| Actual compute-resource release | A real, exact Goal Memory compute claim has ended under its own claim/runtime generation contract. | That the append transaction committed or the MCP caller received its response. |

For normal append/search in GM-0014's first topology, there is no remote compute claim on the request path and therefore no separate compute-release receipt. An asynchronous BGE worker may have its own Goal Memory-owned resource lifecycle; its completion/release is not the append ACK. If a later remote execution boundary is added, release must be proven against its exact claim and generation. A PostgreSQL commit or client cancellation is never a substitute for that evidence.

## 8. Reconnect and interrupted-operation behavior

- **Disconnect before commit:** the transaction rolls back; the request is not Saved. Retrying the same semantic request uses the same idempotency key.
- **Commit succeeds, response is lost:** the retry/reconciliation reads the same canonical receipt by the original key and returns the same entry ID/outcome. It does not append again.
- **Duplicate concurrent delivery:** the database uniqueness constraint and transaction determine one canonical entry; all same-payload deliveries resolve to that result. A conflicting payload under the same key is rejected.
- **Application restart:** the application reconnects only to the accepted Goal Memory database/writer generation, checks the migration frontier/readiness contract, and resolves in-flight append identities from the canonical receipt ledger.
- **Indexing interruption/restart:** the same durable projection identity/state is reconciled by the Goal Memory-owned worker. An uncommitted or failed projection does not roll back canonical memory or disable lexical reads.
- **Generation mismatch or unavailable PG:** the application does not silently retarget another database or claim readiness. It returns a typed unavailable/conflict outcome without presenting an uncommitted entry as Saved.

No transaction spans an agent window. Each committed append remains independently useful after the client/window exits; no mandatory close hook or handoff state is required for durability.

## 9. Contract-level verification targets

These are acceptance targets for the implementation and test tasks, not claims that tests have already run:

| Scenario | Required observable result | Existing implementation/test owner |
|---|---|---|
| First append | One canonical entry, provenance and receipt commit together; exact/FTS search sees it immediately. | GM-0301–0305; GM-0501/0504 |
| Same key + same payload replay | Same entry ID/result; exactly one canonical entry and source set. | GM-0302–0304; GM-0501/0502 |
| Same key + different payload | Conflict; original entry/receipt remains unchanged. | GM-0302/0303; GM-0501 |
| Disconnect/failure before commit | No Saved result and no partial canonical rows; same key can be retried. | GM-0016; GM-0501/0502 |
| Commit before response loss | Lookup by original key returns the committed result; no duplicate insert. | GM-0304; GM-0502 |
| BGE cold, delayed or failed | Append is still Saved; lexical search works and reports lexical mode. | GM-0305/0307; GM-0504 |
| BGE projection replay | Existing source/chunk/model identity is reconciled without duplicate derived output. | GM-0307; GM-0502 |
| Scope/role filters | Authz is server-derived; role labels narrow retrieval only; goal tag is not a fourth scope. | GM-0108/0111/0306; GM-0507 |
| MCP response vs compute release | Neither transport result nor PG commit falsely clears a real resource claim. | GM-0016; GM-0502 |

Fakes and fixtures may prove deterministic local application logic only. They are synthetic and do not prove the real Goal Memory PostgreSQL engine, Kaggle target, model runtime, permissions, persistence, performance or restore. Live acceptance uses the separately pinned Goal Memory-owned target/database, with exact request/operation/run identifiers, logs, persisted/read-back evidence and terminal status.

## 10. Simplicity, boundaries and remaining UNKNOWNs

**Person-level need:** every independent Goal/role window must be able to save a useful finding once and retrieve it before repeating an investigation; an append that reports Saved before commit or waits for BGE makes that context unsafe/unavailable.

**Concrete failure addressed:** transport delivery can be lost around a committed write, while a derived embedding may be delayed or unavailable. Without explicit boundaries, a caller can duplicate an append or mistake an unindexed entry for a failed save.

**Root rule:** canonical PostgreSQL commit and its unique operation receipt are the durability authority; lexical indexing follows that commit; embeddings are derived; MCP delivery and compute release are separate.

No additional runtime state machine, WSS service, daemon, broker, scheduler, queue, recovery controller, database, local persistence mirror or model fallback is introduced. Existing Goal Memory tables/events/receipts, same-target indexing composition and PostgreSQL transaction/uniqueness semantics are sufficient to express this contract. The RKB audits contribute only generic evidence patterns; RKB's PG, WSS, ControlSpool, RecoveryJournal, BgeQueue, worker and Dataset are not dependencies.

Open deployment facts remain UNKNOWN and are already assigned: target/provider/Kaggle access and operational contract (GM-0109); Goal Memory application/transport adapter and local fault contracts (GM-0015/0016); own migrations/grants (GM-0205/0206); indexing/admission/model integration (GM-0307); real own-PG restore (GM-0503); deployment and readiness (GM-0514–0516). This task does not claim any of those live gates.

**Change-control self-check:** net production code lines 0; this is one design artifact. Deliberately not added: a second transport, queue, store, worker, scheduler, retry controller, local database or DevCoveer-side content index. No production code is changed, so no code test applies. The distinguishing contract checks are listed in §9 and remain assigned to the existing implementation/test IDs.

## 11. Source basis and precedence

| Source | Exact input revision / digest | Use |
|---|---|---|
| Goal Memory runtime architecture (GM-0014) | `docs/design/goal-memory-runtime-architecture.md`, SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` | Normative standalone app/own-PG topology, transaction/receipt, FTS/BGE and deployment boundaries. |
| Canonical record mapping (GM-0102) | `docs/design/canonical-record-mapping.md`, SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` | Canonical `memory_entries` and source projections, domain event/idempotency and authority boundaries. |
| MCP bootstrap/review contract (GM-0103) | `docs/design/mcp-bootstrap-contract.md`, SHA-256 `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` | Fixed typed tool boundary and distinction between memory search and other domain state. |
| Canonical architecture | `docs/goal-memory-coordination-mcp-2026-12-27.md`, SHA-256 `edb997cb8f025bd702438ff89294b19262d0d2e9946197392ba210f8724fd733` | Memory semantics, scope, lexical-first retrieval and provenance; older RKB-specific §13.2 transport assumptions are superseded by the selected runtime topology. |
| Lifecycle model v20 §34 | `docs/goal-lifecycle-modeling-2026-12-27.md`, SHA-256 `8edbfdd648e073fb114d7e68894b19262d0d2e9946197392ba210f8724fd733` | Explicitly supersedes historical live RKB PG/WSS/BgeQueue/Dataset assumptions; selects independent Goal Memory runtime. |
| RKB PostgreSQL audit (GM-0005) | `docs/research/rkb-postgres-runtime.md`, SHA-256 `df39be6d99a681c0b3f8a8c2b0d30e4f606279d65a324d67bb29cd796e868967` | Private PG, generation, transaction and lost-ACK patterns only. |
| RKB admission/worker audit (GM-0006) | `docs/research/rkb-bgequeue-admission.md`, SHA-256 `c0dcb04aec5950112aab4d38e48397b967a84b2788b01d49d6b3284665b3cbd9` | Generic distinction between durable result/ACK and actual resource release only; no donor queue/worker reuse. |

**Precedence:** GM-0014 and lifecycle v20 §34 are the selected runtime authority. Earlier architecture text describing a DevCoveer→RKB WSS/DISPATCH→RKB PG/BgeQueue flow is retained historical context and is not the Goal Memory implementation route. The runtime architecture and owner correction prohibit using RKB's concrete database, roles, transport, queue, worker, Dataset or credentials.

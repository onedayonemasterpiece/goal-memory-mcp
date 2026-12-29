# Goal Memory runtime architecture (GM-0014)

**Status:** selected product-owned topology; target-specific deployment and live acceptance remain separate work.
**Decision date:** 2026-12-29
**Canonical owner decision:** architecture §58 in `docs/goal-memory-coordination-mcp-2026-12-27.md`.
**Source inputs:** GM-0013, GM-0005, GM-0006 and GM-0007 (exact report digests are recorded in the implementation task register).

## 1. Decision

Deploy Goal Memory as **one standalone, authenticated ASGI MCP application and one Goal Memory-owned PostgreSQL instance in the same isolated runtime target**. The MCP application is the product server and exposes the standard MCP Streamable HTTP endpoint directly. PostgreSQL is private to that target and is reached over a private Unix socket. The application owns the domain tools and database lifecycle; it does not extend, mount into, or write through another product's MCP server.

The first deployable slice is deliberately one target and one application composition:

- one Goal Memory MCP application, one fixed tool registry and one authentication/authorization boundary;
- one separately owned PostgreSQL cluster/database, private endpoint, database and writer generations, schema/migration ledger, reader and writer pools, readiness and backup/restore lifecycle;
- one bounded application-side execution/admission path for requests and the Goal Memory-owned indexing worker. The worker runs under the same target/runtime supervision and uses the same canonical PostgreSQL store for durable projection state; it is not a second service, broker or database;
- no second WSS listener, external dispatcher, separate task queue, worker registry, scheduler or recovery controller in this first topology.

The selected topology is a product boundary, not a live-host claim. A dedicated Goal Memory Kaggle kernel/run and its own PostgreSQL/Dataset are a candidate implementation of the target because the product's live acceptance requires Kaggle-owned compute. The exact kernel, provider access, endpoint reachability, runtime limits and restore mechanism have **not** been proven by the source audits in this window. They remain deployment/operations acceptance under GM-0109 and GM-0514–GM-0516. No RKB kernel, database, Dataset or credentials may be used to fill that gap. If Kaggle cannot expose the standard MCP endpoint through an independently supported route, the target-specific connectivity decision must be resolved before deployment; this is not permission to attach to the RKB WSS route or invent an unverified relay.

## 2. Ownership and topology

```text
MCP client (ChatGPT / other authorized MCP client)
        |
        | MCP Streamable HTTP + authenticated principal
        v
Goal Memory ASGI MCP application  <---- one product-owned runtime target
  | fixed, typed tool registry
  | authentication / project-scope authorization
  | domain services (Goal, Task, requirements, decisions,
  |                 Incident, Problem, Hypothesis, Memory)
  | bounded reader / writer pools
  | bounded indexing admission + resident Goal Memory BGE worker
  |
  | private Unix socket; no public PostgreSQL listener
  v
Goal Memory-owned PostgreSQL instance
  | goal_memory schema + ordered/checksummed migrations
  | canonical domain rows and immutable revisions
  | idempotency / operation receipts and durable execution state
  | FTS projection + memory chunks / vector projection state
  | backup/WAL frontier and restore metadata

External target backup / immutable versioned snapshot
  (owned by Goal Memory; exact provider route is deployment work)
```

**Ownership table**

| Concern | Owner | Boundary |
|---|---|---|
| MCP endpoint and tool registry | Goal Memory application | Standalone ASGI app; fixed operation names and schemas |
| Principal and project authorization | Goal Memory application | Derive principal from the authenticated connection; enforce project/scope/role rules before every read or mutation |
| Canonical records and operation receipts | Goal Memory PostgreSQL | One owned instance and `goal_memory` schema; no competing local journal or task database |
| PostgreSQL process and generations | Goal Memory runtime | One explicit owner; private socket; non-root service identity; separate reader/writer roles |
| FTS and semantic projections | Goal Memory runtime + its PostgreSQL | FTS visibility follows the canonical commit; vectors are derived and may become ready later |
| Indexing admission and BGE execution | Goal Memory runtime | One bounded, supervised in-target path; durable source/projection identity is in the owned PG |
| Backup and recovery | Goal Memory runtime and its selected provider | Own base backup/WAL or equivalent native snapshot, immutable version pin, restore candidate and writer-generation promotion |
| Recurring Goal windows and child execution | Existing ChatGPT Task Launcher | Scheduling/delivery only; not the domain Goal, Task Register or persistence store |

A runtime restart must not require a second database or an external coordinator. The application reconnects to its own PostgreSQL instance, validates generations and the migration frontier, reconciles existing operation/projection identities and resumes the same durable work. The product Task Register remains the only backlog; execution attempts and operation receipts are not a parallel queue.

## 3. Request and persistence flow

### Read

1. The client establishes an authenticated MCP connection to the standalone Goal Memory endpoint.
2. The server resolves the authenticated principal and authorized project/scope set. Caller-provided scope is a filter, never proof of authority.
3. A fixed read handler validates a bounded request and uses the reader pool.
4. Goal Memory performs the approved domain read or FTS/vector retrieval in its own PG and returns bounded records, revisions and source references.
5. The MCP response completes that request. It is not a database write receipt or a compute-resource-release receipt.

### Durable mutation

1. The client supplies a stable idempotency/request key and the expected target revision/preconditions for a consequential mutation.
2. The server validates the fixed operation schema and authorization; arbitrary SQL, Python handler names or dynamic tool dispatch are rejected.
3. One short PostgreSQL transaction writes the canonical domain mutation/revision and its operation receipt under a unique idempotency key. A repeated key with the same semantic request returns the prior outcome; a conflicting payload under that key is rejected.
4. PostgreSQL commit is the persistence boundary. The server returns the typed result/ACK only after commit.
5. If the connection is lost before commit, the transaction rolls back and the same key can be retried. If the connection is lost after commit but before the response, the caller retries/reconciles with the **same** key and the server reads the receipt. It must not create a second mutation or use a new key to hide ambiguity.

These are deliberately different facts:

- **PG commit / operation receipt:** the canonical mutation is durable under the Goal Memory database contract.
- **MCP response / transport ACK:** the caller received the result; it does not create durability.
- **Resource release:** a separate fact only for an actually dispatched compute claim. The first topology performs normal handlers in the owned runtime, so it does not invent a release receipt for ordinary MCP requests. If a later, independently justified remote compute path is introduced, it must have its own exact claim/generation/release evidence.

## 4. Typed surface and security

The MCP server exposes only explicitly registered, versioned tools. The implementation sequence is:

- bootstrap/review reads for Goal and compact continuation context;
- typed Goal and Task/Register operations;
- owner-requirement proposal versus owner-accepted decision operations;
- Incident, Problem and Hypothesis lifecycle operations;
- durable `memory.append` and bounded `memory.search`.

The final names and JSON schemas remain in the corresponding tool-contract tasks (GM-0103, GM-0111/GM-0112 and their implementation tasks); this architecture does not pre-empt those contracts.

Every mutation has a server-derived principal, an explicit project/scope check, a stable operation identity and the applicable revision/precondition. Only the authenticated owner authority may accept, withdraw or supersede an owner requirement/decision. Agents may create proposals but cannot turn them into accepted owner decisions. Evidence records distinguish verified facts from `UNKNOWN`; a proposal is never silently promoted to a decision and an unverified claim is never rendered as an accepted fact. Tool errors are typed and do not echo secrets or private payloads.

No RKB OAuth issuer, bearer token, database role, credential, service identity or ACL is inherited. A generic DevCoveer authentication/route capability may be used only after its public contract, principal propagation and authority are independently demonstrated. The current source audit did not establish a general product-plugin or handler-registration API, so this architecture does not depend on one.

## 5. PostgreSQL lifecycle and readiness

Goal Memory owns its complete PostgreSQL lifecycle.

- **Provisioning:** create or attach only a Goal Memory-owned cluster/database. Fresh initialization and verified restore are distinct startup paths. Refuse an unexpected existing data directory or an unverified data source rather than adopting it.
- **Isolation:** bind PostgreSQL to a private Unix socket on the target; do not expose a public listener. Run the application as a non-root identity. Use separate least-privilege migration/bootstrap, reader and writer roles; the normal MCP process receives only the read/write rights it needs.
- **Generations:** each accepted database incarnation has a `database_generation`; the active writer has a `writer_generation`. The app and its connection pools are bound to the exact accepted generations. A generation change requires controlled writer handover, not a silent reconnect to another database.
- **Migrations:** use Goal Memory's own ordered, checksummed migration files and ledger in `goal_memory`. A migration is applied transactionally where the migration semantics permit it, with version/checksum conflicts rejected. RKB's migration runner and `rkb_v4.schema_migrations` are not reused.
- **Readiness:** process-alive is not ready. Before serving domain tools, verify the private PG connection, exact database/writer generations, expected schema/migration frontier and required extensions/index state. Startup and readiness diagnostics expose sanitized state only.
- **Pools:** one bounded reader pool and one bounded writer pool share the same database generation. Pool size is a measured deployment parameter, not copied from RKB constants. No second PG service is created for the MCP application.

The MCP application must fail closed for missing/invalid secrets, unsupported schema/generation or unauthorized principals. Health/liveness reports process health; readiness additionally reports whether the owned PG/schema contract is safe to serve.

## 6. Compute and indexing

Control-plane tool handling stays lightweight in the ASGI process. PostgreSQL is the authority for canonical state and immediate lexical retrieval. The canonical entry and its source references are committed before any derived embedding work begins.

FTS is available immediately after the canonical transaction commits. Semantic projection is asynchronous and does not change whether the source entry is Saved. The Goal Memory-owned indexing path has bounded admission and one resident BGE worker in the same target supervision boundary. Its durable progress is linked to canonical memory/source identity in Goal Memory PG; restart resumes or reconciles existing projection identity rather than creating duplicate chunks or embeddings. A vector is returned only when its model/space identity and source revision match the query's accepted index contract.

This is not a mandate for another daemon or queue. Keep admission and the worker inside the selected target composition; use the canonical PG records/projection state and existing lifecycle operations. Do not copy RKB's SQLite BgeQueue, RAM admission controller, BGE process, model pins or resource limits. If measurement later proves a separate process is required for resource isolation, it is a separately justified implementation change with before/after resource evidence and no second durable source of truth.

## 7. Backup, restore and rollback

The backup boundary includes the complete Goal Memory PostgreSQL state needed to restore canonical records and rebuild/continue derived projections: schema and migration ledger, canonical rows and immutable revisions, idempotency/operation receipts, task/attempt/checkpoint state, requirements/decisions, incident/problem/hypothesis timelines, memory/source references, FTS state and indexing frontiers, plus the WAL needed for the selected recovery point.

A backup is not Saved merely because a process exited, an ACK was sent or a provider reports a version. The Goal Memory owner must:
1. capture a consistent native PG base backup/snapshot and its required WAL/tail;
2. publish/store it through a Goal Memory-owned private backup target and record an immutable provider version/run identity;
3. read back the exact artifact/version and verify its manifest/checksum at the untrusted provider boundary;
4. restore into an isolated candidate cluster, replay the required WAL/accepted tail, and verify database generation, migration frontier, row/receipt readback and readiness;
5. promote the candidate by an explicit writer-generation handover only after verification, retaining the previous good generation for rollback.

For a Kaggle-backed target, the Dataset/kernel/runtime and every backup artifact must be Goal Memory-owned and independently pinned; RKB's Dataset publisher, Dataset, runtime or credentials are excluded. The concrete backup provider, cadence, retention and restore commands are selected and tested under GM-0109/GM-0503, not guessed here.

## 8. Alternatives considered

| Alternative | Decision | Evidence / reason |
|---|---|---|
| Put Goal Memory schema/rows in RKB PostgreSQL or `rkb_v4` | Rejected | Explicit owner correction §58 prohibits it; GM-0005 proves RKB's owner and migration runner are product-bound. |
| Register Goal Memory handlers on RKB MCP/WSS/BgeQueue | Rejected | GM-0013 found fixed RKB composition/private route, RKB owner/authority checks and no general external registrar. GM-0004/0006 confirm the channel and queue are RKB-owned. |
| Add Goal Memory as a plugin to the current DevCoveer bridge | Not selected | GM-0013 found a fixed canonical bridge loader, not a product plugin/handler registry. No supported generic API was established. |
| Split the MCP endpoint, remote worker and database across services immediately | Rejected for first topology | No independently verified requirement needs a second transport hop; it increases operational state and recovery boundaries before there is a measured capacity or isolation failure. |
| Put canonical memory/task state in local files or SQLite and later sync to PG | Rejected | It creates a competing persistence source and breaks the accepted single-PG transaction/recovery boundary (GM-0009/GM-0102). |
| One standalone Goal Memory app and its own PG in one isolated target | **Selected** | Smallest topology satisfying independent ownership, typed MCP tools, durable state, private PG and one clear backup/restore boundary. |

## 9. Explicit UNKNOWNs and next proof

These facts were **not** established by this architecture task and must not be inferred from source inspection:

- exact Goal Memory target provider, Kaggle account/kernel/run identity and supported way to expose/authenticate the standalone MCP endpoint;
- target CPU/RAM/GPU/runtime ceilings and whether the resident BGE worker fits beside the ASGI app and PG;
- actual Goal Memory-owned PG startup permissions, available native extensions, private-socket behavior and durable storage semantics in the selected target;
- selected provider's immutable snapshot/version API, WAL transfer limits and restore permissions;
- authenticated MCP initialize/list-tools/read/write/readback and restart/recovery receipts on the target.

The current Goal Memory project host inventory exposes no project-registered service, runtime, log, health alias or deployment root. That is a scoped host-inventory observation, not proof that no external target exists.

These items are already assigned: GM-0109 owns target/deploy/restore operational contract; GM-0015/GM-0016 own the application runtime adapter and its local contract/fault tests; GM-0205/GM-0206 own migrations/grants; GM-0307 owns Goal Memory indexing/admission; GM-0503 owns real restore proof; GM-0514–GM-0516 own deployment and staging readiness. No new queue, service, generic registrar or backlog task is created by this decision.

## 10. Simplicity and change-control review

- **User impact:** every client and future execution window needs one reliable MCP endpoint and one canonical source of durable Goal/Task/memory state; a split or product-bound RKB integration would make setup and recovery depend on an unavailable/unauthorized donor seam.
- **Concrete failure avoided:** the inspected RKB/DevCoveer source does not expose a supported cross-repository product handler registrar, while RKB's PG/WSS/worker/Dataset are bound to RKB-owned identity and data. A design that assumes these interfaces would not be deployable from this repository and would cross the explicit owner boundary.
- **Root cause:** product composition and data/credential ownership are fixed in the donor applications; the gap is not a missing flag or retry around their private route.
- **Net production code lines:** 0. This is an architecture artifact only. No runtime flags, retries, queues, brokers, daemons, gates or second stores are introduced.
- **One distinguishing verification:** source-backed comparison against the exact GM-0013/0005/0006/0007 artifacts; the rejected RKB/DevCoveer binding is contradicted by their audited source contracts and owner correction.
- **Deliberately not added:** second WSS service, dynamic handler registry, new scheduler/dispatcher, separate broker/queue/database, local fallback store, provider-specific Kaggle assumptions, or claims of live deployment/PG acceptance.
- **What remains to be demonstrated live:** standalone MCP endpoint, own PG owner/readiness, real Kaggle/target persistence and restore. These are explicit follow-up task acceptance criteria, not inferred from this design.

## 11. Acceptance crosswalk

| GM-0014 criterion | Evidence in this artifact |
|---|---|
| One deployable topology and ownership diagram | §§1–2 |
| Own PG lifecycle, generations, roles, pools, migrations, readiness, backup/restore | §§5 and 7 |
| Transport and compute/admission boundaries | §§1–3 and 6 |
| Fixed typed allowlist, auth/scope/config propagation | §4 |
| PG commit vs MCP ACK vs resource release | §3 |
| Reconnect, interrupted-operation reconciliation and rollback | §§3, 5 and 7 |
| Alternatives and RKB/DevCoveer reuse exclusions | §8 |
| Separate generic platform interface only if independently proven | §§4 and 9 |
| Exact source evidence, UNKNOWNs and next tasks | §§8–10 |

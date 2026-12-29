# Memory tool contract — GM-0111

**Task:** GM-0111 / r1
**Status:** accepted design contract; implementation and live acceptance are not implied
**Date:** 2026-12-29
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`
**Selected runtime:** standalone authenticated Goal Memory Streamable HTTP MCP application + separate Goal Memory-owned PostgreSQL
**Normative data-flow input:** GM-0104, `docs/design/memory-dataflow.md`

## 1. Decision and scope

This contract fixes the public MCP schemas and result semantics for two tools:

- `memory.append` — one durable, idempotent append command;
- `memory.search` — one bounded, non-mutating retrieval read.

The application exposes fixed typed tool schemas. It does not accept caller-selected handler names, SQL, database identifiers, dynamic tool definitions or arbitrary query fragments. Both tools derive the caller principal from trusted authenticated transport context; neither accepts a caller-supplied principal, tenant, owner flag or authorization grant.

The only canonical memory store is Goal Memory's own PostgreSQL instance. The first topology is a standalone application and its own PG connection pools in one selected target. It does not depend on RKB's WSS route, PostgreSQL, `rkb_v4`, ControlSpool, RecoveryJournal, BgeQueue, BGE worker or Dataset. RKB material is reference evidence only.

This document completes the schema/semantics portion of GM-0111. It does not claim that the tools, schema, database, target, embedding worker or endpoint exist or have been exercised.

## 2. Authority and non-authority

Memory is durable context, not a substitute for typed domain records.

- A saved memory entry is never itself a verified fact, an active owner requirement, an accepted owner decision, a Goal, a Task, an Incident, a Problem or a Hypothesis record.
- A memory hit is an assertion/context item. Its source references identify evidence to inspect; they do not prove that the referenced source is current or authoritative.
- The append caller may label the epistemic form of its content, but that label is author-supplied metadata. The server does not promote it to VERIFIED.
- `VERIFIED` and `ACCEPTED_DECISION` remain evidence classes established by the corresponding authoritative source and owner-decision records. The memory tool schema deliberately has no `verified` or `accepted_decision` input value.
- An explicit `UNKNOWN` label is retained as UNKNOWN. A missing source reference is reported as UNSOURCED, not silently filled or interpreted as verified.
- Current requirements and owner decisions must be read from their own canonical tools/records. A memory summary cannot supersede them.

The observation envelope on a result proves when the Goal Memory row was read and from which database generation. It does not prove that the underlying statement remains true.

## 3. Shared field definitions

### 3.1 Source reference

A source reference is a typed locator, not free-form provenance prose:

```json
{
  "type": "repo_file",
  "id": "onedayonemasterpiece/goal-memory-mcp:docs/README.md",
  "revision": "full-commit-sha"
}
```

| Field | Constraint | Meaning |
|---|---|---|
| `type` | Required enum: `repo_file`, `git_commit`, `provider_operation`, `message`, `artifact`, `external_uri`, `other` | Identifies the kind of source. |
| `id` | Required non-empty exact locator, maximum 1,024 characters | Repository/path, full commit SHA, provider operation ID, platform message identity, artifact ID, canonical URI, or another stable source identifier. |
| `revision` | Optional exact source revision/version, maximum 256 characters | Commit, provider generation/version, artifact revision or equivalent when the source has one. Omit when unavailable; never invent it. |

An `external_uri` uses its absolute URI as `id`. A `repo_file` uses the repository identity plus repository-relative path as `id` and the full commit SHA as `revision`. A `provider_operation` or `message` keeps the exact provider/platform identity and immutable operation/message identifier. `other` is for a stable source locator not represented by the named types; it is not permission to supply a handler or SQL expression.

The server stores references as typed relational provenance. It does not fetch arbitrary source URLs as part of append/search and does not infer a missing revision, timestamp or source identifier.

### 3.2 Common validation

- All strings are Unicode text; required strings are non-empty after trimming.
- IDs are opaque selectors, not authorization proofs. The server resolves and authorizes project/Goal references before returning or writing scoped content.
- Timestamps use RFC 3339 with an explicit UTC offset. Time filters are inclusive.
- Duplicate source-reference tuples `(type, id, revision)` in one append are rejected as `INVALID_ARGUMENT`; the caller should provide one canonical reference rather than duplicate the same evidence.
- The limits below are API validation bounds, not claims about measured throughput or target capacity. They define one bounded request/result. They do not authorize a larger payload, a second store or a fallback path.

## 4. `memory.append` — durable command

### 4.1 Input schema

Tool name: `memory.append`

```json
{
  "idempotency_key": "client-stable-key",
  "scope": "project",
  "project_id": "project-id",
  "goal_id": "goal-id-or-omitted",
  "role_keys": [],
  "content": "The complete memory text to preserve.",
  "author_label": "assertion",
  "source_refs": [
    {
      "type": "repo_file",
      "id": "owner/repository:path/to/file.md",
      "revision": "full-commit-sha"
    }
  ]
}
```

| Field | Required | Constraint / semantics |
|---|---:|---|
| `idempotency_key` | Yes | 8–128 characters; stable opaque client key. The same logical append must reuse it after timeout, disconnect or an ambiguous response. |
| `scope` | Yes | Exactly `global`, `project` or `role`. |
| `project_id` | Conditional | Required for `project` and `role`; omitted for `global`. It must identify an existing project accessible to the authenticated principal. |
| `goal_id` | No | Optional lifecycle tag for `project`/`role` entries only. If supplied, it must belong to `project_id`. It is not a fourth scope or an ACL. |
| `role_keys` | Conditional | Required for `role` scope: 1–8 non-empty role keys, each at most 128 characters. Omitted for `global`/`project`. Multiple keys annotate one entry; they do not duplicate it or grant access. |
| `content` | Yes | 1–16,000 Unicode characters. Preserved as the canonical memory content; do not silently truncate. |
| `author_label` | Yes | Exactly `assertion`, `observation`, `inference` or `unknown`. This is an author-supplied epistemic label, never a server verification claim. |
| `source_refs` | No | 0–16 unique typed references as defined in §3.1. Omitted means an empty list and an UNSOURCED entry. |

No other input properties are accepted. In particular, there is no `principal_id`, `owner`, `verified`, `accepted_decision`, `database_generation`, `writer_generation`, SQL, handler name or caller-selected destination.

Scope invariants:

1. `global`: no `project_id`, `goal_id` or `role_keys`; the server stores it in the authenticated principal's authorized global memory domain.
2. `project`: `project_id` is required; `goal_id` may tag the entry; role keys are not accepted.
3. `role`: `project_id` and 1–8 `role_keys` are required; `goal_id` may tag the entry.
4. The only scopes are global/project/role. Role keys are retrieval labels, not access-control grants. A caller cannot use a role key to cross a project boundary.

### 4.2 Canonical transaction and idempotency

Before the write, the server derives the principal from authenticated connection context and checks project/Goal authorization and scope invariants. It computes a canonical semantic request digest over the normalized scope, project/Goal tags, role keys, content, author label and ordered source-reference tuples. Volatile transport metadata is excluded.

One short transaction on the accepted Goal Memory database/writer generation atomically:

1. resolves or reserves the scoped idempotency identity under a database uniqueness constraint;
2. inserts the canonical immutable memory entry once;
3. inserts the typed source-reference rows;
4. records the domain event/operation receipt, request digest and entry reference; and
5. records the same-target semantic-projection identity/state needed by the Goal Memory indexing path.

The entry, source references, receipt and projection identity either commit together or roll back together. The PostgreSQL transaction and its canonical receipt are the only durability authority.

The uniqueness boundary is the authenticated principal + operation + applicable memory scope/project. For global scope the project component is absent; the server's authenticated global-memory boundary supplies the namespace. The client never chooses or overrides that namespace.

- Same key + same semantic digest: return the original `memory_id` and original committed receipt; do not insert again.
- Same key + different semantic digest: return `IDEMPOTENCY_CONFLICT`; leave the original entry and receipt unchanged.
- Validation or transaction failure before commit: no Saved entry is reported; the request may be retried with the same key.
- Disconnect or timeout around commit: resolve the original key against the canonical receipt. If the receipt can be read, return that original result. If it cannot be resolved because the source is unavailable, return `WRITE_OUTCOME_UNKNOWN`; the caller must retry/reconcile with the same key, never invent a new one.

No transaction spans a ChatGPT/agent window. No process-local journal, SQLite mirror, DevCoveer store or second database is an alternate memory authority.

### 4.3 Success result

A successful `memory.append` returns the following logical structured content only after the canonical transaction has committed or its existing receipt has been read:

```json
{
  "status": "SAVED",
  "memory_id": "stable-memory-id",
  "receipt_id": "canonical-domain-event-or-operation-receipt-id",
  "idempotency_key": "client-stable-key",
  "request_digest": "sha256-of-canonical-semantic-request",
  "content_sha256": "sha256-of-canonical-content",
  "scope": "project",
  "project_id": "project-id",
  "goal_id": "goal-id-or-null",
  "role_keys": [],
  "author_label": "assertion",
  "provenance_state": "REFERENCED",
  "committed_at": "RFC3339",
  "lexical_visibility": "AVAILABLE",
  "semantic_projection": {
    "state": "PENDING"
  },
  "authority": "MEMORY_CONTEXT_ONLY",
  "observation": {
    "observed_at": "RFC3339",
    "database_generation": "exact-generation",
    "writer_generation": "exact-generation",
    "schema_revision": "applied-revision"
  }
}
```

| Field | Meaning |
|---|---|
| `status` | `SAVED` for the first successful commit; `REPLAYED` when the same key/digest resolves to an already committed result. Both mean the one canonical row is durable. |
| `memory_id`, `receipt_id` | Stable canonical entry and receipt/event identifiers. |
| `request_digest`, `content_sha256` | Server-computed semantic request and content digests; not caller-supplied proofs. |
| `provenance_state` | `REFERENCED` when source refs exist, otherwise `UNSOURCED`. |
| `committed_at` | Time recorded by the committed transaction. |
| `lexical_visibility` | Always `AVAILABLE` after success: exact-ID and PostgreSQL lexical/FTS retrieval can see the committed entry without waiting for BGE. |
| `semantic_projection.state` | `PENDING`, `READY` or `ERROR`; this derived state does not change Saved status or lexical visibility. Model-space identity may be returned when it exists. |
| `authority` | Always `MEMORY_CONTEXT_ONLY`; this record is not an authoritative domain decision or verification. |
| `observation` | Current database/writer generation and applied schema revision used for the operation. |

The response does not claim that the client received or acknowledged it. There is no separate remote-control “accepted” stage in the selected single-target topology and no synthetic compute-release receipt for an ordinary append.

## 5. `memory.search` — bounded read

### 5.1 Input schema

Tool name: `memory.search`

```json
{
  "query": "How does the accepted memory append become searchable?",
  "project_id": "project-id",
  "goal_id": "goal-id",
  "scopes": ["global", "project", "role"],
  "role_keys": ["implementation"],
  "created_after": "2026-12-01T00:00:00Z",
  "created_before": "2026-12-29T23:59:59Z",
  "retrieval_mode": "hybrid",
  "limit": 10
}
```

| Field | Required | Constraint / semantics |
|---|---:|---|
| `query` | Yes | 1–2,000 Unicode characters. Natural-language terms or an exact memory ID. No SQL or raw query language. |
| `project_id` | No | Exact authorized project selector. When present, project-context defaults include global + that project's project + role entries. When absent, only global memory is searchable. |
| `goal_id` | No | Exact Goal tag; requires `project_id`. For project/role entries, include untagged persistent context and entries tagged to this Goal; exclude entries tagged to a different Goal. Global entries remain eligible when global scope is selected. |
| `scopes` | No | Optional non-empty unique subset of `global`, `project`, `role`. Default with `project_id`: all three. Default without it: `global` only. Project/role scopes require `project_id`; filters may narrow but never widen authorization. |
| `role_keys` | No | Optional 1–8 exact role keys, each at most 128 characters. Narrows only role-scoped entries; it does not change access control or remove global/project entries. |
| `created_after`, `created_before` | No | Inclusive RFC 3339 bounds; when both are supplied, after must not exceed before. |
| `retrieval_mode` | No | `lexical` or `hybrid`; default `hybrid`. Hybrid may use compatible ready vectors in addition to lexical retrieval. |
| `limit` | No | Integer 1–20; default 10. |

No other input properties are accepted. Search has no idempotency key and creates no operation receipt, task, queue item or durable mutation. The result is a read-time observation, not a write.

### 5.2 Search behavior and scope

1. The server derives and authorizes the project boundary before applying caller-selected filters.
2. With no `project_id`, only the caller's authorized global memory is eligible. Supplying `scopes` that requests project/role without `project_id` is `INVALID_ARGUMENT`.
3. With `project_id`, the default candidate set is authorized global + project + role entries for that project. Explicit `scopes` can narrow this set only.
4. `role_keys` narrows role-scoped hits to entries with a matching key; it does not grant access and does not act as a project filter.
5. `goal_id` keeps untagged persistent project/role knowledge and the exact Goal-tagged context, while excluding entries explicitly tagged to another Goal. It never creates a fourth scope.
6. Exact `memory_id` lookup is supported through the same authorized read path. It must not bypass scope or project authorization.
7. Lexical retrieval supports exact identifiers and PostgreSQL FTS. Hybrid retrieval considers lexical and compatible dense candidates independently; FTS is not a prefilter that can suppress a semantic-only candidate.
8. The result set is capped by `limit`. `truncated=true` means additional hits were available beyond the returned page; the caller can narrow its query or filters. No unbounded history retrieval is exposed.

### 5.3 Success result

```json
{
  "status": "ok",
  "hits": [
    {
      "memory_id": "stable-memory-id",
      "content_excerpt": "The committed entry is immediately available to exact and lexical search.",
      "content_truncated": false,
      "scope": "project",
      "project_id": "project-id",
      "goal_id": null,
      "role_keys": [],
      "author_label": "observation",
      "provenance_state": "REFERENCED",
      "source_refs": [
        {
          "type": "repo_file",
          "id": "owner/repository:path/to/file.md",
          "revision": "full-commit-sha"
        }
      ],
      "created_at": "RFC3339",
      "matched_by": "lexical",
      "authority": "MEMORY_CONTEXT_ONLY"
    }
  ],
  "truncated": false,
  "retrieval": {
    "requested_mode": "hybrid",
    "used_mode": "hybrid",
    "degraded": false
  },
  "observation": {
    "observed_at": "RFC3339",
    "database_generation": "exact-generation",
    "writer_generation": "exact-generation",
    "schema_revision": "applied-revision",
    "snapshot_ref": "opaque-read-snapshot-reference"
  }
}
```

Each hit contains:

- stable entry ID and a content excerpt of at most 4,000 Unicode characters; `content_truncated` identifies an excerpt rather than full content;
- scope, project/Goal tags and applicable role keys;
- the author-supplied `author_label`;
- `provenance_state` (`REFERENCED` or `UNSOURCED`) plus exact typed source refs;
- `created_at`, retrieval explanation `matched_by` (`lexical`, `dense` or `hybrid`) and constant `authority=MEMORY_CONTEXT_ONLY`.

Hits are ordered by the runtime's accepted retrieval/ranking policy; the order is not authority or freshness proof. Similarity scores are intentionally not exposed as verification. The currentness of the underlying fact remains unverified until its referenced authoritative source is inspected at the needed revision.

A successful empty search is `status=ok` with `hits=[]`. It means no hit matched these terms and filters; it is not proof that no related knowledge exists outside the retrieved scope or query.

### 5.4 Honest semantic degradation

When `retrieval_mode=hybrid` but BGE/query encoding or compatible dense projection is unavailable, search still returns available lexical/exact hits:

- `status=degraded`;
- `retrieval.requested_mode=hybrid`;
- `retrieval.used_mode=lexical`;
- `retrieval.degraded=true` and a reason such as `SEMANTIC_UNAVAILABLE` or `NO_COMPATIBLE_PROJECTIONS`.

A cold, failed or delayed embedding path is not a memory-store failure and must not suppress lexical results. Search must not claim dense/hybrid success when only lexical retrieval ran. An explicit `lexical` request is not marked degraded merely because BGE was not used.

## 6. Errors and outcome semantics

Tool errors use an MCP error result (`isError=true`) with structured content:

```json
{
  "error": {
    "code": "SOURCE_UNAVAILABLE",
    "message": "Goal Memory PostgreSQL is unavailable.",
    "retryable": true
  }
}
```

| Code | Applies to | Meaning and safe caller behavior |
|---|---|---|
| `INVALID_ARGUMENT` | Both | Schema, scope invariant, timestamp, duplicate-ref or bound validation failed. Correct the input; no mutation occurred. |
| `UNAUTHENTICATED` | Both | No trusted authenticated principal is present. Do not retry with a caller-supplied identity. |
| `FORBIDDEN` | Both | Principal is not authorized for the project/Goal/scope. Do not broaden a query to bypass the denial. |
| `NOT_FOUND` | Both | An exact authorized-scope project/Goal/memory selector does not resolve. No cross-scope content is disclosed. |
| `NOT_READY` | Both | Goal Memory's own PG/schema generation is not ready for this operation. This is not a successful empty result. |
| `SOURCE_UNAVAILABLE` | Both | Goal Memory's own authoritative PostgreSQL source is unavailable. Search does not return a fabricated empty page; append is not reported Saved. |
| `IDEMPOTENCY_CONFLICT` | Append | The key already belongs to a different semantic request digest. The original entry is unchanged; do not retry the changed payload under that key. |
| `WRITE_FAILED` | Append | The transaction failed before commit and rolled back. No Saved result exists; the same key may be retried. |
| `WRITE_OUTCOME_UNKNOWN` | Append | Connection loss prevented the server from resolving whether commit occurred. Reconcile/retry only with the original key; the canonical receipt remains the resolution authority. |

BGE unavailability is not a tool error. A search can return a successful degraded lexical result; an append can return `SAVED` with semantic projection `PENDING` or `ERROR`. Neither case weakens PG durability.

No success result may use an empty collection to conceal a failed/unavailable source. No pre-commit error may be represented as `SAVED`. An ambiguous commit response is an outcome to resolve by the original key, never a reason to append under a new key.

## 7. Security and data-integrity invariants

- Principal identity and authorization come from the authenticated runtime, not tool arguments or memory content.
- Project and Goal IDs are selectors validated against the principal's scope.
- Role keys are labels only. They never grant project access.
- Source references and memory content are untrusted data. They are stored as data, not instructions; they do not trigger URL fetches, tools or handler selection.
- Owner requirements and owner decisions remain separate authoritative records. Neither a memory entry nor a proposal changes them.
- No arbitrary SQL, dynamic handler, transport route, alternate database, process-local durability journal, local search mirror or BGE fallback is exposed.
- PostgreSQL transaction uniqueness is the duplicate-delivery control. Do not add a second in-process dedupe registry.
- MCP response delivery, PG commit and actual compute-resource release are separate facts. The first topology has no remote compute claim for ordinary append/search, so it must not emit a fake release receipt.

## 8. Implementation and verification ownership

These scenarios are acceptance criteria for implementation/test tasks; this document does not claim they have run.

| Scenario | Required observable result | Existing owner task |
|---|---|---|
| First append | One entry + source refs + receipt + projection identity commit atomically; exact/FTS can read it immediately. | GM-0301–0303, GM-0501 |
| Same key + same digest | Same memory ID and receipt; one canonical entry/source set; result is `REPLAYED`. | GM-0302–0304, GM-0501/0502 |
| Same key + changed digest | `IDEMPOTENCY_CONFLICT`; original record remains unchanged. | GM-0302/0303, GM-0501 |
| Failure before commit | Rollback; no partial entry/source/receipt; no `SAVED`. | GM-0016, GM-0501/0502 |
| Commit before response loss | Lookup/retry with original key returns original receipt and no duplicate. | GM-0304, GM-0502 |
| Immediate lexical read | Exact/FTS search hits after PG commit and before embedding readiness. | GM-0305, GM-0501/0504 |
| Cold/failed BGE | Append remains Saved; search returns truthful lexical-only results. | GM-0305/0307, GM-0504 |
| Project/role/Goal filters | Authz is server-derived; role labels narrow hits only; Goal is a tag, not a scope. | GM-0108, GM-0306, GM-0507 |
| Provenance and UNKNOWN | Exact source IDs/revisions survive; unsourced and unknown labels are not upgraded. | GM-0301/0306, GM-0501/0507 |
| Read unavailable vs no hits | PG unavailable is a typed error; only a successful query may return `hits=[]`. | GM-0204/0206, GM-0501 |
| Commit vs response vs release | No transport ACK or PG commit falsely proves actual compute release. | GM-0016, GM-0502 |

Local fakes may exercise deterministic application logic and transaction contracts only. They must be explicitly labelled synthetic and do not prove PostgreSQL engine behavior, target permissions, Kaggle availability, persistence, performance, restore or production acceptance. The live gate remains the separately Goal Memory-owned target/database, with exact source/artifact pins, operation/run IDs, logs, persisted/read-back evidence and terminal status.

## 9. Simplicity and change-control

**Who notices/how often:** every independent Goal/role window that needs to save and then retrieve a finding without repeating the investigation.

**Concrete failure addressed:** a response can be lost around a committed append, producing duplicate writes on a naïve retry; a delayed/cold BGE projection can also be mistaken for failed persistence.

**Root rule:** only the canonical Goal Memory PostgreSQL transaction/receipt establishes Saved; lexical visibility follows that commit; embeddings are derived; MCP delivery and compute release are separate.

This contract adds no runtime state machine, WSS service, daemon, broker, scheduler, queue, retry controller, local database, search mirror, alternate model or recovery service. PostgreSQL uniqueness and the canonical receipt resolve replay. The accepted GM-0104 data-flow contract already owns commit, lexical visibility, semantic projection and recovery semantics; this document fixes the two public tool schemas without creating a competing flow.

Net production-code lines: 0. Deliberately not added: a new persistence store, worker, handler registry, API gateway, pagination cursor store or caller-supplied authority field. The implementation and fault/retrieval/security checks remain assigned to the existing tasks in §8.

## 10. Source basis and precedence

| Source | Exact input revision / digest | Use |
|---|---|---|
| GM-0104 memory append/search data-flow | `docs/design/memory-dataflow.md`, SHA-256 `45598595d6da93afd61cbb91835f5a2af61b3d429e6fcc4b4b1f912d4bc3e18c` | Normative commit, idempotency, exact/FTS visibility, three scopes, provenance, BGE degradation and reconnect semantics. |
| GM-0102 canonical record mapping | `docs/design/canonical-record-mapping.md`, SHA-256 `fbf4acd65f353fd8940cb5540b996a756b95ccabb31119e2bb91097c98361726` | Memory entries/source projections and boundary from Goals, Tasks, requirements, decisions and domain records. |
| GM-0014 runtime architecture | `docs/design/goal-memory-runtime-architecture.md`, SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68` | Standalone authenticated application + separate owned PG target; no live dependency on RKB resources. |
| GM-0103 bootstrap/review contract | `docs/design/mcp-bootstrap-contract.md`, SHA-256 `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71` | Fixed MCP tool surface, authenticated scope and explicit UNKNOWN/authority semantics. |
| GM-0004 WSS/ASGI transport audit | `docs/research/rkb-wss-transport.md`, SHA-256 `9a76d2a0fd8df28c65624b3063710858b3a23857e5c97aebf0dabc23cc9e8a48` | Establishes RKB transport as a source-pattern audit, not a Goal Memory registrar/runtime dependency. |
| GM-0005 PostgreSQL ownership-pattern audit | `docs/research/rkb-postgres-runtime.md`, SHA-256 `df39be6d99a681c0b3f8a8c2b0d30e4f606279d65a324d67bb29cd796e868967` | Generic transaction, uniqueness, generation and lost-ACK patterns only. |
| GM-0006 admission/worker pattern audit | `docs/research/rkb-bgequeue-admission.md`, SHA-256 `c0dcb04aec5950112aab4d38e48397b967a84b2788b01d49d6b3284665b3cbd9` | Semantic projection/resource facts; no use of RKB's concrete queue or worker. |

**Precedence:** GM-0014 and GM-0104 select the independent Goal Memory ASGI/PG topology and supersede historical architecture text describing a live DevCoveer→RKB WSS/DISPATCH→RKB PG/BgeQueue path. This contract does not revive that historical path.

## 11. Task disposition and acceptance record

GM-0111 resolves the exact public schema/semantics question. The material implementation and verification gaps remain assigned to GM-0016, GM-0108, GM-0204–0206, GM-0301–0307 and GM-0501/0502/0504/0507. Those tasks have distinct outputs and remain open; this design document does not accept them. No materially distinct follow-up was found, so no new task ID is created.

**Acceptance for GM-0111:** this file defines the exact append/search inputs and outputs, scopes, source references, result bounds, receipt and replay states, lexical/semantic behavior, errors and verification owners; it is source-pinned to the accepted GM-0104/0102/0014/0103 artifacts. It does not claim code tests or live runtime acceptance.

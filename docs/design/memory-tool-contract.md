# Memory tool contract — GM-0111

**Task:** GM-0111 / r1 accepted baseline; GM-0552 / r2 accepted revision
**Status:** GM-0111 r1 and GM-0552 r2 are accepted for source-level architecture only. GM-0552's independent read-only architecture review and 17-point checklist acceptance are recorded in Worklog Entry 0135 and the canonical Task Register. Runtime implementation, production behavior and live acceptance are not implied.
**Date:** 2026-12-30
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
| `project_id` | No | Optional exact authorized project filter. When present, project/role hits are limited to that project; caller-global hits remain the caller's own global namespace. When absent, project/role search spans every project currently authorized to the authenticated principal. It is never an authorization grant. |
| `goal_id` | No | Exact Goal tag; requires `project_id`. For project/role entries, include untagged persistent context and entries tagged to this Goal; exclude entries tagged to a different Goal. Global entries remain eligible when global scope is selected. |
| `scopes` | No | Optional non-empty unique subset of `global`, `project`, `role`. Default: all three, with or without `project_id`. Without `project_id`, project/role scopes resolve across all currently authorized projects; with it, they are limited to the exact selected project. Filters may narrow but never widen authorization. |
| `role_keys` | No | Optional 1–8 exact role keys, each at most 128 characters. Narrows only role-scoped entries; it does not change access control or remove global/project entries. |
| `created_after`, `created_before` | No | Inclusive RFC 3339 bounds; when both are supplied, after must not exceed before. |
| `retrieval_mode` | No | `lexical` or `hybrid`; default `hybrid`. Hybrid may use compatible ready vectors in addition to lexical retrieval. |
| `limit` | No | Integer 1–20; default 10. |

No other input properties are accepted. Search has no idempotency key and creates no operation receipt, task, queue item or durable mutation. The result is a read-time observation, not a write.

### 5.2 Search behavior and scope

1. The server derives the principal from the verified transport context on every request. It resolves authorization before exposing or materializing memory rows; caller selectors, role labels and prior search results are not permission proofs.
2. The default `scopes` set is `global` + `project` + `role`, whether or not `project_id` is supplied. Omitting `project_id` is not an implicit global-only restriction. Omitting `role_keys`, `goal_id`, `created_after` and `created_before` likewise means no implicit role, Goal or time narrowing.
3. For an unfiltered project/role search, the server resolves the complete set of projects currently readable by the authenticated principal from the canonical Goal Memory membership model. A project is eligible when the principal has an active project membership with `reader` or higher permission, or is an active `tenant_owner` of that project's authoritative tenant. A tenant `member` alone does not grant project access. Tenant-owner inheritance never crosses its tenant. These are the GM-0108/GM-0524 authorization rules; the query must use the same project/tenant identities that were authorized.
4. Global entries are always restricted to the authenticated principal's own global-memory namespace. They are not shared with other principals or made tenant-wide by project membership. Project and role entries are included only from the complete authorized project set. Role retrieval spans all role keys in those projects unless the caller explicitly supplies `role_keys`.
5. When `project_id` is supplied, the server resolves and authorizes that exact project. Project/role hits are limited to it; global hits, when requested, remain the same principal's private global entries. A missing or inaccessible selector follows the existing non-disclosing `FORBIDDEN`/`NOT_FOUND` behavior and does not reveal whether another project or tenant exists.
6. An omitted `project_id` permits `project` or `role` in `scopes`; the server searches all currently authorized projects rather than rejecting the request. An explicit `project_id`, `scopes`, `role_keys`, time bound or `goal_id` can narrow the eligible set only. No caller-supplied list of project IDs, tenant IDs, principal IDs or permissions is accepted.
7. The authorization predicate is applied inside the database query, before rows or counts are returned. The server must not query a broader corpus and filter unauthorized rows in application memory. It must not expose the resolved membership/project list or unauthorized project counts.
8. `role_keys` narrows only role-scoped hits to matching keys. It neither grants access nor removes otherwise eligible global/project hits. The active executor's role is not a default search filter.
9. `goal_id` remains an optional narrowing filter that requires one exact `project_id`: it includes untagged persistent project/role context and entries tagged to that Goal, while excluding entries explicitly tagged to a different Goal. With no `goal_id`, prior and parallel Goals remain eligible. Global entries remain caller-global and are not partitioned by a Goal tag.
10. `created_after` and `created_before` are applied only when explicitly supplied. They do not form a default recency window. Exact memory-ID lookup follows the same principal, membership and scope checks as every other search; it cannot bypass authorization.
11. Membership resolution and candidate retrieval use one coherent Goal Memory read snapshot. The authorization boundary applied to both retrieval branches is therefore the same boundary represented by the result's existing `observation.snapshot_ref`; the reference does not disclose the project set. A committed membership revoke is reflected by the next request.
12. Lexical retrieval (exact identifiers/PostgreSQL FTS) and dense retrieval (compatible ready vectors) run as independent candidate branches over the same authorized scope and explicit filters. FTS is never a prefilter for dense. Fusion/ranking is across the complete eligible project set, not a separately capped top-N per project.
13. `limit` bounds one returned result set across the eligible search universe. `truncated=true` means additional authorized matching hits exist beyond that result set; it does not mean authorization/search coverage was incomplete. This is not a paging cursor or exhaustive enumeration API; the caller can refine or reformulate the query using the existing filters. The result bound does not cap the number of authorized projects or roles in scope.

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
- scope, project/Goal tags and applicable role keys; global hits carry `project_id=null` and `goal_id=null`, while project/role hits retain the exact authorized `project_id` and any Goal tag;
- the author-supplied `author_label`;
- `provenance_state` (`REFERENCED` or `UNSOURCED`) plus exact typed source refs;
- `created_at`, retrieval explanation `matched_by` (`lexical`, `dense` or `hybrid`) and constant `authority=MEMORY_CONTEXT_ONLY`.

Hits are ordered by the runtime's accepted retrieval/ranking policy; the order is not authority or freshness proof. Similarity scores are intentionally not exposed as verification. The currentness of the underlying fact remains unverified until its referenced authoritative source is inspected at the needed revision.

A complete search with no matching hit returns `status=ok` and `hits=[]` (unless the requested hybrid search is degraded because dense retrieval was unavailable). It means no hit matched the query in the complete authorized scope, snapshot and retrieval branch reported; it is not proof that related knowledge does not exist outside that query. An unresolved/incomplete authorization or unavailable source must return its explicit error, never a successful empty or partial result.

### 5.4 Honest semantic degradation

When `retrieval_mode=hybrid` but BGE/query encoding or compatible dense projection is unavailable, search still returns available lexical/exact hits:

- `status=degraded`;
- `retrieval.requested_mode=hybrid`;
- `retrieval.used_mode=lexical`;
- `retrieval.degraded=true` and a reason such as `SEMANTIC_UNAVAILABLE` or `NO_COMPATIBLE_PROJECTIONS`.

A cold, failed or delayed embedding path is not a memory-store failure and must not suppress lexical results. Search must not claim dense/hybrid success when only lexical retrieval ran. An explicit `lexical` request is not marked degraded merely because BGE was not used.

### 5.5 Cross-project diagnostic retrieval and memory-first use

The same `memory.search` tool also serves the memory-first diagnostic behavior in master architecture §56 (C206–C223). This is a caller behavior and an authorization default for an ordinary fixed tool, not a new tool, flag, scope, index or workflow. The normal `goal.bootstrap` projection remains compact and current-project scoped; diagnostic retrieval is invoked when the work encounters friction and does not widen every bootstrap or every action.

**Trigger and query construction.** Search before concluding that a next step is impossible, asking the Owner for help, or creating a Task whose only purpose is to repeat an earlier diagnosis. Relevant triggers include an unexpected error; expected/actual mismatch; missing tool, file, module or output; permission/provider denial; failed run; repeated no-progress attempt; or a contemplated abandonment of the next action. The executor does not need to label the condition a blocker, create a BlockerClaim or change Task status.

A broad diagnostic request uses the existing fixed schema and simply omits the narrowing selectors:

```json
{
  "query": "The provider run completed, but the expected output artifact is missing; the same-run readback returned no file reference.",
  "retrieval_mode": "hybrid",
  "limit": 10
}
```

Here, omitted `project_id`, `scopes`, `role_keys`, `goal_id` and time bounds mean the complete authorized global + project + role search defined above. There is no `diagnostic` flag or separate search endpoint.

The query should describe the observed phenomenon and the intended result, the difference between expected and actual behavior, the exact affected component/step/boundary, and only the runtime/version/identity/input context that materially distinguishes possible causes. Use the natural language of the source task, relevant technical terms and known synonyms/translations where the corpus is multilingual. An exact error string, symbol or tool name may supplement the query but is not the sole search key. Do not require the donor project name, file path or internal record ID to discover an analogous case.

When no applicable source-backed result appears, reformulate by mechanism, by boundary and by expected/actual outcome. Continue while reformulations add relevant evidence; stop after finding a useful source-backed route or when successive materially different formulations no longer add relevant candidates. The result `limit` is only a response-size bound; it is not permission to stop searching after an arbitrary small number of project/role scopes. No cursor or project-enumeration API is introduced. No fixed project list, role list or blocker-keyword index is introduced.

**How to use a result.** A hit supplies context and provenance, not VERIFIED fact, current configuration or ACCEPTED_DECISION. The executor decides whether an analogy is useful and may reuse, adapt, combine or reject it without a Memory-specific validation, applicability form, approval or extra gate. Existing source/permission checks required by the ordinary target operation still apply; this clause does not weaken consequential-action controls or promote a memory hit to authority.

When a previous result explains the current failure, use or adapt it and avoid repeating the same full investigation without a material difference or new evidence. Recheck only the part that is actually different. If the result reveals a reusable procedure, explanation, negative finding or Owner correction, preserve it through the ordinary `memory.append` command with the existing idempotency and provenance contract. Choose the existing scope by portability: principal-global knowledge as `global`, project-private knowledge as `project`, and role-specific knowledge as `role`. A role label never grants visibility, and no new Solution scope or approval step is added.

**No-hit, degradation and availability.** A complete search with no matching hit is an ordinary no-hit, not proof that the work is impossible and not a blocker by itself. A no-hit is complete only for the full authorized scope and retrieval branch actually requested. If the authorized project set cannot be resolved completely, or the database cannot apply the authorization predicate/read snapshot, return `SOURCE_UNAVAILABLE` or `NOT_READY` as appropriate; never return a misleading successful empty result or a partial subset presented as complete. Inaccessible rows and project membership are not disclosed. If the dense branch alone is unavailable, preserve available lexical results and return the existing truthful degraded result; do not claim that semantic search found no analogues. No-hit or Memory unavailability never stops independent work or substitutes for the normal source/capability check and cheapest distinguishing experiment.

**C206–C223 coverage.** The rules above implement the accepted master requirements as follows:

| Criteria | Contract behavior |
|---|---|
| C206–C207 | Search is triggered by operational friction without requiring a blocker label; query includes expected/actual behavior and the affected boundary. |
| C208–C211 | With no explicit `project_id`, search global + project + role across every currently authorized project and role; no implicit Goal or time restriction. |
| C212–C213 | FTS and dense retrieval remain independent; missing exact phrasing triggers mechanism/boundary/outcome reformulation, including cross-language analogues. |
| C214–C216 | The caller exercises ordinary judgment without a Memory-specific hit-validation gate; existing authority and target controls remain unchanged. |
| C217–C218 | Reuse/adapt a useful route without repeating the full investigation; recheck only when material circumstances differ. |
| C219–C221 | Preserve useful knowledge and negative findings through ordinary `memory.append` with the existing three scopes and provenance. |
| C222–C223 | No-hit/unavailable Memory does not halt independent work; no new service, tool, flag, index, queue, role, status, store or approval workflow is introduced. |

This section supersedes only GM-0111's former implicit global-only default when `project_id` is absent and its former requirement that project/role scopes require that selector. GM-0104's explicit single-project context remains supported by supplying `project_id`; ordinary bootstrap remains project-scoped. GM-0108's current per-request membership rules, GM-0531's global/project/role ownership and GM-0533's source fidelity are preserved.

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
| `NOT_READY` | Both | Goal Memory's own PG/schema or required membership schema generation is not ready for this operation. This is not a successful empty result. |
| `SOURCE_UNAVAILABLE` | Both | Goal Memory's authoritative PostgreSQL source, the current membership/project authorization source, or the coherent read snapshot needed for complete search is unavailable/incomplete. Search does not return a fabricated empty or partial-success page; append is not reported Saved. |
| `IDEMPOTENCY_CONFLICT` | Append | The key already belongs to a different semantic request digest. The original entry is unchanged; do not retry the changed payload under that key. |
| `WRITE_FAILED` | Append | The transaction failed before commit and rolled back. No Saved result exists; the same key may be retried. |
| `WRITE_OUTCOME_UNKNOWN` | Append | Connection loss prevented the server from resolving whether commit occurred. Reconcile/retry only with the original key; the canonical receipt remains the resolution authority. |

BGE unavailability is not a tool error. A search can return a successful degraded lexical result; an append can return `SAVED` with semantic projection `PENDING` or `ERROR`. Neither case weakens PG durability.

No success result may use an empty collection to conceal a failed/unavailable source. No pre-commit error may be represented as `SAVED`. An ambiguous commit response is an outcome to resolve by the original key, never a reason to append under a new key.

For an unfiltered cross-project search, inability to enumerate the complete current authorized project set is an authorization-source failure, not a partial success: return `SOURCE_UNAVAILABLE`/`NOT_READY`, do not return the projects that happened to be readable, their counts, or `hits=[]`. `FORBIDDEN`/`NOT_FOUND` for an explicit selector remain non-disclosing. An ordinary complete no-hit is distinct from a dense-degraded result, truncation, unavailable authorization data and a failed search.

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

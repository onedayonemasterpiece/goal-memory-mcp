# Progressive outcome-flow and inter-Task artifact contract planning

| Field | Value |
|---|---|
| Task | GM-0563 / P1 / [ARCHITECTURE] |
| Status | Candidate architecture checkpoint; independent acceptance, implementation and target acceptance remain separate |
| Source baseline | onedayonemasterpiece/goal-memory-mcp `main` at correction base `dea8d6a1124d37ecbe4b67550c429d5b0cdae635` (2026-12-30) |
| Parent analysis | GM-0562, docs/research/progressive-outcome-flow-and-artifact-contract-planning-analysis.md, blob 23a968cda02aa36f74c861e6b7b643367ed254da |
| Normative source contracts | GM-0105 Task lifecycle 95b0331927b61efd01898751953bbad8ed2b2e3b; GM-0530 Goal decomposition bbb88ab72521f9357d95dcb447f42329a2b048ab; GM-0531 Component catalog 4740a7a07fca6ce3de849ca6ba3215404433e99e; GM-0551 closed-loop execution a85149b4e5c69eb2359891f736da2a6d4f5b7a13 |
| Related planning / evidence sources | GM-0553 ab9e7b1e16225d0def3bea058dc48032e8cf1362; GM-0556 65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1; Task packet template bcacae4f1fb9eaf2a25fb28975a943926ef987e6; runtime.py 0468698095d2ee5ffc23864b26e73461c5c6bc4b |
| Primary consumers | Goal owner/verifier, Goal Integrator/Prioritizer, architect, Task selector/executor, producer and consumer Task owners |
| Decision scope | Authoring and read-only planning contract only; no code, migration or live-target acceptance |

## 1. Decision

Adopt **one optional, versioned artifact-flow boundary embedded in the existing immutable Task revision/brief** when a Task materially produces or consumes an artifact or interface that crosses a Task, Component or operational boundary.

Compose that boundary with four existing views, each retaining its own authority:

1. Goal outcome/capability coverage and candidate routes in the versioned Goal decomposition (GM-0530).
2. The single project-wide, acyclic, all-of Task prerequisite DAG (GM-0105/GM-0551).
3. Reusable Component interfaces and composition manifests (GM-0531).
4. As-built artifact, source and operation evidence in existing Task attempts/checkpoints/closeouts and native receipts.

A linked planning projection may display these views together, but it does not persist another graph or change their semantics. The new boundary exists only as optional structured data within a Task revision. Exact produced artifacts remain in their current canonical locations; checkpoints retain their existing typed references and digests.

This is a **positive but deliberately narrow** extension. Existing Goal decomposition, Task dependencies, Component manifests and checkpoints do not need replacement. They already express outcome contribution, hard prerequisites, reusable interfaces and observed proof. What is missing is one consistently authored, revision-pinned statement of a material producer/consumer handoff: what is produced, what is consumed, which type/version is compatible, whether it is required, and how the consumer accepts it.

Do not force this structure onto every Task. A one-file wording change, standalone analysis or other Task with no material downstream artifact boundary may state `not_applicable` with a short reason. A boundary whose important facts are not yet known remains partial/UNKNOWN; it does not become an invented contract or a universal Goal blocker.

No new public MCP tool is required. Use the existing planned `goal.review` projection for authorized linked coverage/flow views, `task.get/list` for exact Task revisions, `task.next` for the chosen Task and its required inputs, and existing continuation/checkpoint/closeout flows for actual consumption and acceptance. These capabilities are design targets owned by their current Tasks; the current runtime does not yet expose them.

## 2. Consumer value and failure prevented

**Consumer value.** The Goal owner can see whether the mandatory outcome has a feasible path; an architect can determine whether a producer's intended output can satisfy the selected consumer; a Task selector can avoid selecting work with a missing required input; an executor can resume against the exact artifact revision previously produced; and a verifier can distinguish producer completion from consumer acceptance.

**Failure prevented.** A Task DAG and Goal-to-Task map may look complete while the actual handoff remains implicit. The producer may promise a vague file or endpoint, the consumer may rely on an unpinned filename or assumed schema, and a reviewer may mistake the producer's closeout for proof that the consumer could read and use the output. A second failure occurs when alternative producers are all inserted as hard dependencies: because the existing Task DAG has all-of semantics, the consumer waits for every candidate even though one selected route is sufficient.

The extension closes this specific handoff gap; it is not a general-purpose workflow engine, graph query language, artifact repository or task orchestrator.

## 3. Authorities and linked planning views

| View | Question answered | Authoritative source | Semantics |
|---|---|---|---|
| Outcome/capability coverage | Which mandatory criterion is advanced by which capability, milestone or direct Task? | Goal revision, criteria/guardrails, versioned decomposition, Task Goal-alignment links | Outcome contribution; milestone applicability; direct Goal→Task when milestones add no value |
| Executable prerequisite DAG | What must be accepted before this Task may start? | Existing project-wide work_item_dependencies DAG | Hard all-of prerequisite only |
| Artifact/interface flow | Which producer output or external input supplies which consumer input? | Task revision artifact-flow declaration, existing checkpoint refs and Component manifest refs | Producer→artifact→consumer; not a hard dependency unless selected and required |
| Candidate routes | Which alternative provider/approach could satisfy a capability and under what condition? | Versioned Goal decomposition and linked architecture/Task revisions | OR alternatives, conditional routes and optional enablers; not automatically executable dependencies |
| As-built evidence/provenance | What was actually produced, read back and accepted? | Task attempt/checkpoint/closeout, existing artifact/source refs, Component evidence and native operation receipts | Evidence proves only its own scope; it does not create owner authority or a new dependency |

**Composition rule:** a future read-only planning projection may join these views by exact IDs and revisions under one authorized source snapshot. It must label each relation by its source authority and retain its native meaning. It must never write a computed edge into a second store, turn an artifact relation into a DAG edge by inference, or return an inaccessible/stale source as a successful empty graph.

## 4. Optional Task-revision contract

The field is named `artifact_flow` in the immutable Task revision payload. It is one optional, bounded attribute on the existing `goal_memory.work_item_revisions` row, not a new entity or relation. When GM-0208 introduces that revision store, include one nullable `artifact_flow JSONB` column in the same Task-revision table and its normal ordered/checksummed Goal Memory migration path (GM-0205); do not create a second table, artifact registry, migration ledger or separate persistence service. A present value must be a JSON object; its canonical serialized UTF-8 representation is limited to 16 KiB, with at most eight `produces` and eight `consumes` entries. The fixed nested schema has an explicit allowlist (`additionalProperties: false`); string and identifier bounds use the existing typed Task/source-reference limits. Omission/null on an old revision remains absent/unknown: do not backfill synthetic `not_applicable` values. Existing reader/writer privileges from GM-0206 remain authoritative; no new role or broad grant is introduced.

### 4.1 Applicability

The Task author may include one of these explicit declarations once the Task's scope is sufficiently understood:

- `applicability: "applicable"` with one or more material `produces` and/or `consumes` declarations.
- `applicability: "not_applicable"` with a short reason explaining why no material cross-Task boundary exists.

Omitting `artifact_flow` in an early coarse plan means the boundary has not yet been assessed; it does **not** prove that no boundary exists. Apply GM-0562 §§6.1 and 10.1: `not_applicable` is allowed only after the Task scope is sufficiently understood and the author has established that no material cross-Task boundary exists; when a material boundary is possible but its producer, consumer, schema, version or availability is unresolved, record a path-scoped `UNKNOWN` with its source, impact, responsible owner and cheapest distinguishing probe. Do not convert UNKNOWN to `not_applicable`, or invent a Task status such as `provisional`, `artifact_waiting` or `flow_ready`.

### 4.2 Producer output declaration

Each entry in `produces` describes an intended contract, not an artifact instance:

| Field | Requirement |
|---|---|
| `output_key` | Stable key unique within the exact producing Task revision |
| `artifact_kind` | Typed category, e.g. file, dataset, API/schema, event, migration or operational result |
| `format` / `media_type` | Concrete format when meaningful; not a prose-only type such as “document” if a stricter format is known |
| `contract_ref` / `inline_contract` | Exactly one is required: a typed exact source reference when one exists, otherwise a concise bounded inline contract description |
| `version` | Producer contract/version when it is material to compatibility |
| `encoding`, `units`, `protocol` | Required only when they materially affect interpretation or interoperability |
| `availability_boundary` | When and where the real output becomes available (e.g. accepted checkpoint, native operation receipt, external release) |
| `producer_validation` | Producer-side checks and the evidence expected in the existing checkpoint |

The identity of a planned output is the tuple `(producer_task_id, producer_task_revision, output_key)`. It is not a fabricated artifact ID, URI, digest or successful operation. When the producer completes the work, its existing checkpoint records the exact canonical artifact/source reference, content digest or native operation ID, source/contract revision, readback result and observation time. No artifact bytes, secrets, database dumps or large provider logs are copied into a new Goal Memory store.

### 4.3 Consumer input declaration

Each entry in `consumes` describes one intended input binding:

| Field | Requirement |
|---|---|
| `input_key` | Stable key unique within the exact consumer Task revision |
| `source` | Exact selected source identity: Task output (task_id, task_revision, output_key), Component output (component_id, component_revision, output_key) backed by its existing manifest, or an exact existing external source ref |
| `requiredness` | `required`, `optional` or `conditional` |
| `condition` | Required for a conditional input; names the condition and its source/observation |
| `accepted_contract` | Required type/format/schema/version or accepted version range; must be comparable to the source contract |
| `compatibility_rule` | Exact compatibility/transform rule or source ref when direct equality is insufficient |
| `consumer_validation` | Test, parser, query, protocol check or other validation that proves the consumer can use this input |

For a Task-produced input, the consumer pins the exact producer Task revision and `output_key` at plan time. Once the source exists, the consumer's existing attempt/checkpoint records the exact artifact reference it read and the actual consumer-side validation result. For a Component output, link the exact Component revision and reuse the Component manifest's declared interface/version; do not copy it into a Task-local catalog. For external data, use the existing typed source/provenance reference and retrieval/read time.

The producer declaration is authoritative for what it intended to emit; the consumer declaration is authoritative for what it requires and how it validates compatibility. Neither one proves the artifact was actually produced or successfully consumed.

### 4.4 Closed nested JSON schema

The nested payload is a closed, deterministic allowlist. Every object below has `additionalProperties: false`; an implementation MUST reject an unknown key, wrong JSON type, invalid discriminator, missing required field or exceeded bound before committing a Task revision. The application uses the same canonical JSON serialization used for the existing mutation digest when enforcing the 16 KiB UTF-8 limit, so validation is identical before persistence and on readback.

**Top-level object**

- Allowed keys: `applicability`, `reason`, `produces`, `consumes`.
- `applicability` is required and is exactly `applicable` or `not_applicable`.
- For `applicable`: `reason` is forbidden. At least one of `produces` or `consumes` MUST be present and non-empty; the other may be absent. Each present array contains 1–8 entries.
- For `not_applicable`: `reason` is required (string, 1–1,024 characters); `produces` and `consumes` MUST both be absent. Empty arrays are not a substitute for absence.
- All identifiers use the existing canonical Task/Component ID validators; where a new local key is defined below it is 1–128 characters. All text is UTF-8 and bounded as stated.

**Typed source reference**

Where this schema says `source_ref` or `contract_ref`, it means the existing GM-0111 Memory source-reference object, not a new reference type. Its exact closed shape is `{type, id, revision?}`: `type` is one of `repo_file`, `git_commit`, `provider_operation`, `message`, `artifact`, `external_uri` or `other`; `id` is a non-empty exact locator up to 1,024 characters; `revision`, when the source has one, is an exact revision/version up to 256 characters. No other keys are accepted. Omit an unavailable revision; never invent one. An `external_uri` stores its exact absolute URI in `id`; it does not authorize or trigger URL fetching.

**`produces` entry**

- Required keys: `output_key` (string, 1–128 characters), `artifact_kind` (one of `file`, `dataset`, `api_schema`, `event`, `migration`, `operational_result`), `availability_boundary` (string, 1–256 characters) and `producer_validation` (array of 1–8 non-empty strings, each at most 256 characters). `output_key` values MUST be unique within the `produces` array of this Task revision.
- Optional keys: `format`, `media_type`, `version`, `encoding`, `units` and `protocol` (each a non-empty string up to 128 characters); `contract_ref` (the typed source-reference object above); `inline_contract` (a non-empty string up to 2,048 characters).
- Exactly one of `contract_ref` and `inline_contract` is required. They are mutually exclusive. `contract_ref` identifies an existing exact schema/interface/source; `inline_contract` is a concise contract description when no stable source exists yet. The rule does not permit a fabricated artifact URI or digest.

**`consumes` entry**

- Required keys: `input_key` (string, 1–128 characters), `source` (one exact variant below), `requiredness` (exactly `required`, `optional` or `conditional`), `accepted_contract` (object below) and `consumer_validation` (array of 1–8 non-empty strings, each at most 256 characters). `input_key` values MUST be unique within the `consumes` array of this Task revision.
- Optional keys: `condition` (only when `requiredness = "conditional"`) and `compatibility_rule` (non-empty string up to 2,048 characters). A `condition` key is required iff `requiredness = "conditional"`; it is forbidden for `required` and `optional`. Its exact shape is `{description, source_ref}`, where `description` is a non-empty string up to 1,024 characters and `source_ref` is the typed source-reference object above.
- `accepted_contract` is a closed object requiring `artifact_kind` (the same enum as a producer). Its optional keys are `format` (non-empty string, 1–128 characters), `media_type` (non-empty string, 1–128 characters), `version_range` (non-empty string, 1–256 characters) and `contract_ref` (the typed source-reference object). If `version_range` is absent, the source's declared exact `version` must match; compatibility across every declared common field is exact unless `compatibility_rule` names a bounded, testable transformation/compatibility rule.

**Closed `source` discriminator and variants**

`source` is a one-of object whose `kind` enum is exactly `task_output`, `component_output` or `external_source`. Each variant has its own closed key allowlist:

| `kind` | Required keys and types | Optional keys |
|---|---|---|
| `task_output` | `kind` = `task_output`; `task_id` (canonical Task ID); `task_revision` (positive integer); `output_key` (string, 1–128 characters) | none |
| `component_output` | `kind` = `component_output`; `component_id` (canonical Component ID); `component_revision` (positive integer); `output_key` (string, 1–128 characters) | none |
| `external_source` | `kind` = `external_source`; `source_ref` (typed source-reference object above) | none |

No variant accepts fields belonging to another variant. The `task_output` source must resolve to a Task in the same Project; source authorization remains a server-side check and cannot be supplied by these fields. The same canonical ID/revision/key bounds and closed-shape rules apply when these objects are returned in read-only projections.

### 4.5 Compact example

```json
{
  "artifact_flow": {
    "applicability": "applicable",
    "produces": [{
      "output_key": "search-api",
      "artifact_kind": "api_schema",
      "format": "openapi",
      "media_type": "application/vnd.oai.openapi+json",
      "inline_contract": "OpenAPI schema for the search API; the exact file reference will be pinned in the producer checkpoint.",
      "version": "1.0",
      "availability_boundary": "accepted-task-checkpoint",
      "producer_validation": ["schema-validation", "generated-client-smoke"]
    }],
    "consumes": [{
      "input_key": "search-contract",
      "source": {
        "kind": "task_output",
        "task_id": "GM-9001",
        "task_revision": 1,
        "output_key": "search-api"
      },
      "requiredness": "required",
      "accepted_contract": {
        "artifact_kind": "api_schema",
        "format": "openapi",
        "version_range": ">=1.0,<2.0"
      },
      "compatibility_rule": "consumer contract test against the pinned producer schema",
      "consumer_validation": ["tests/contracts/test_search_client.py"]
    }]
  }
}
```

The example is illustrative schema shape only: it is attached to synthetic consumer Task `GM-9002` and consumes the output of distinct synthetic producer Task `GM-9001`. These identifiers are examples only, not live Tasks, accepted owner decisions, an existing tool or a proven file. The inline contract text is a plan, not an artifact or immutable pin; the producer checkpoint records the exact source reference and digest only after the output exists.

## 5. Relation and readiness semantics

| Case | Canonical treatment | Blocking effect |
|---|---|---|
| Mandatory AND prerequisite | Add the existing Task DAG edge only when the producer Task must be accepted before this consumer may start | Existing all-of readiness requires every actual incoming prerequisite to be ACCEPTED |
| Selected required Task output | Consumer pins the exact producer Task revision/output; the mutation request explicitly includes that producer ID in the existing `dependencies` set, persisted in the canonical all-of DAG | Consumer waits for producer Task acceptance and the exact required output to be available/readable |
| OR / alternative producer | Keep alternatives and their selection evidence in Goal decomposition; bind only the selected route in the current Task revision | Unselected alternatives never block and are not added as all-of edges |
| Optional input/enabler | Declare as optional; keep it outside mandatory dependencies | Does not block core work |
| Conditional input | Declarative branch metadata only while it remains `conditional`; the author activates a selected branch by revising the Task to `required` with its exact condition evidence (or deliberately choosing it as a required precondition while evidence remains UNKNOWN) | An unpromoted `conditional` entry never blocks and never adds a DAG edge; after promotion it follows the ordinary `required` rules |
| Parallel independent Tasks | No dependency edge; each retains its own Task and artifact boundary | Both can progress independently |
| Shared producer | One canonical producer Task/output may be referenced by multiple consumers | Only consumers that require that output are gated |
| Cross-Goal support | Reuse the existing revision-scoped supporting-Goal link | It is neither an ACL grant nor an implicit DAG edge |
| Missing/stale required artifact | Report the exact source/revision as UNKNOWN or unavailable; preserve the existing Task lifecycle reason/next action | Affected consumer path only; no false empty result or global freeze |

An artifact relation is **not** automatically a dependency. The existing `task.create` / `task.revise` mutation is the only place where a required Task-output input is reconciled with the canonical DAG. For the request's desired `dependencies` set (persisted as the existing `work_item_dependencies` edges and read as `depends_on`), compute:

```text
R = { c.source.task_id | c in artifact_flow.consumes
      and c.requiredness == "required"
      and c.source.kind == "task_output" }
```

The mutation MUST reject with the existing Task-mutation validation error unless `R` is a subset of the request's `dependencies`. It MUST also reject a Task-output source whose producer belongs to a different Project. Do not silently derive or append edges in a read path. After this consistency check, the complete desired dependency set follows the unchanged GM-0112 mutation transaction: validate the same-Project invariant and the complete acyclic all-of graph before commit at `SERIALIZABLE`; a cycle returns the existing `DEPENDENCY_CYCLE` error. This guarantees every required Task-output producer is visible in the one canonical DAG and prevents an artifact-only cycle from bypassing pre-commit validation. Revising an input from `required` to `optional` or `conditional` does not implicitly delete a DAG edge; removal, when no other prerequisite reason remains, is an explicit `task.revise` change to the requested `dependencies` set and passes the same DAG validation. A Task-output input still declared `optional` or `conditional` never creates an edge. Required Component or external inputs do not invent Task edges, but their exact authorized source/version must be current and available before the consumer is executable. Never alter all-of DAG semantics to express OR, optionality or an unselected route.

A `conditional` input is branch metadata, not an automatically activated dependency: while its declared `requiredness` remains `conditional`, it never blocks and never contributes an edge, regardless of whether the condition is true, false or UNKNOWN. To activate a selected branch, the author creates a normal immutable `task.revise` revision that promotes the entry to `required` and records the exact condition evidence/selection context in the existing mutation `source_refs`/provenance and revision rationale; the `condition` property itself is removed because it is forbidden for a `required` entry. An author may also promote it to `required` while the condition is UNKNOWN when deliberately selecting it as a required precondition; the unresolved source then blocks that consumer path. Once promoted, all ordinary required-input and DAG rules above apply, including membership of a Task-output producer in `dependencies`. No observation or read operation mutates the Task automatically.

Task status and readiness remain exactly as defined by GM-0105/GM-0551. Executable readiness is the conjunction of (a) the existing all-of DAG/status/revision/authorization/role/claim/resource conditions and (b) availability of every selected `required` `artifact_flow.consumes` input under its pinned source and compatibility rule. `task.next` is strictly read-only: it verifies that a required Task-output producer is already present in the canonical DAG and ACCEPTED, and that its exact checkpoint output is available; it also checks that every required Component/external source is current, authorized, compatible and readable. It never writes dependency edges or changes persisted Task status. A missing/stale required input returns the existing nonterminal/blocked-candidate reason, exact source/revision blocker and next safe action for that consumer path. Inputs still declared `optional` or `conditional`, and unselected OR alternatives, do not block. An unrelated UNKNOWN or a missing output on an unselected route does not suppress independent READY work. Do not create a new status, a second dependency graph or a global gate.

## 6. Progressive refinement without a global completeness gate

These are descriptive levels of evidence, not new Task statuses, workflow phases or mandatory transitions:

1. **Coarse capability sketch.** Goal/criterion and plausible route are named; distant producer/consumer details may remain unspecified.
2. **Candidate route.** Several feasible components/providers/strategies remain in Goal decomposition with their selection conditions and trade-offs; no alternative is yet made a hard prerequisite.
3. **Provisional boundary.** Likely output/input kinds and consumer are known, but schema, version, availability or compatibility is unresolved. Record the precise UNKNOWN, its impact and a cheapest distinguishing probe.
4. **Designed boundary.** Selected producer and consumer Task revisions, contract type/version, requiredness, compatibility rule, owner, security/data constraints and consumer validator are explicit.
5. **Execution-ready slice.** The selected Task's required inputs are available and all actual all-of predecessors are accepted under the existing lifecycle; ordinary authorization/resource/claim checks still apply separately.
6. **Observed flow.** Producer checkpoint pins the exact artifact/receipt and readback; consumer checkpoint proves it read that exact pin and passed its own validator. Use the existing Component evidence ladder only when the subject is a reusable Component. Do not invent a second evidence quality scale for Task artifacts.

A single Goal may simultaneously have one observed boundary, one designed boundary and one distant candidate route. That is progressive planning, not an invalid or incomplete global graph. The view must name which criterion/path each gap affects; it must never misstate partial coverage as complete.

## 7. Feasibility, completeness and selection

The linked planning projection should help answer the following without turning theoretical plan completeness into a universal execution gate:

- Does every mandatory Goal criterion/guardrail have an outcome/capability path under the current Goal revision?
- For every selected required Task input, is there an exact compatible producer/Component/external source and a safe path to its availability?
- Are selected hard prerequisites represented in the existing all-of Task DAG, acyclic and accepted before the consumer is reported READY?
- Are alternative, optional, conditional and parallel routes kept distinct from hard dependencies?
- Are source, contract, Task and Component revisions pinned, current and authorized?
- Does the as-built evidence show producer output readback **and** consumer acceptance of the same reference?
- Which unresolved UNKNOWNs affect which criteria/consumer paths, and what exact next probe will distinguish the remaining possibilities?

The projection should report reachability and feasibility by selected route, criterion and Task path, with the evidence level and exact missing facts. It must distinguish: planned vs selected route; declared vs observed output; producer accepted vs consumer validated; local/synthetic evidence vs real target evidence. Do not invent a single Boolean “complete” from missing distant optional contracts, nor average unrelated path confidence into a Goal success claim.

Selection remains owned by the existing `task.next` contract. It may show the chosen Task's required inputs and nearest boundary prerequisite, but it must select only from the canonical Task DAG and preserve independent branches. The artifact-flow view cannot create, claim, rank or start work by itself. A plan review is read-only.

## 8. Revision, invalidation and preservation

- Task artifact-flow declarations are immutable with their containing Task revision. A material schema, version, producer, consumer, requiredness or compatibility change creates a normal Task revision through the existing revise flow.
- A consumer that pins producer revision N does not silently rebind to producer revision N+1. If the interface is incompatible or the old output is superseded, revalidate and revise only the affected consumer paths.
- A Goal/decomposition change invalidates only the affected outcome/candidate routes and boundary selection. Unaffected accepted Tasks/checkpoints and historical pins remain valid.
- A newly produced artifact instance is attached to the existing checkpoint, not written into the planned Task declaration as if it were known earlier.
- A lost create/checkpoint/consumer response is reconciled using the existing request/idempotency and native operation receipts. Do not duplicate external effects or infer acceptance from a transport ACK, branch commit or producer closeout.
- Superseded/retired contract versions remain addressable as history; do not overwrite old evidence.

## 9. Authority, security and failure behavior

- Resolve project/Goal/Task membership and authorization from the authenticated principal on every request under the accepted access-control contract. Task IDs, supporting-Goal links, artifact refs and Component cards are not access grants.
- A Task author may propose a contract but cannot promote it to an accepted owner requirement or decision. Owner MUSTs, accepted decisions and security/privacy constraints retain their existing authority.
- Contract text, schema files, generated code, artifact contents, external metadata and consumer data are untrusted input. They cannot grant tools, permissions, credentials, data visibility or owner authority.
- Do not store tokens, passwords, private keys, signed URLs or other secrets in Task revisions or artifact metadata. Keep artifact bytes and sensitive payloads in their existing authorized stores.
- A stale/unreadable/unauthorized source is an explicit UNKNOWN or authorization failure, never an empty graph, success, inferred absence or not_applicable.
- On partial read failure, name the exact missing source/revision and safe next probe. Do not return incomplete source coverage as a successful complete result.
- Producer and consumer evidence can live in different native systems and cannot be called one atomic transaction. Pin each receipt/artifact/readback independently and preserve exact observation times and source identities.

## 10. Minimal integration — no new public API

| Existing surface/owner | Exact schema, migration or preserved boundary |
|---|---|
| GM-0112 Task mutation contract | Extend the strict `task.create` / `task.revise` revision payload with the optional nested `artifact_flow` allowlist only; reject unknown/authority-bearing keys and preserve the common authenticated revision, `expected_revision`, idempotency and provenance envelope. In the same mutation, require every `required` `task_output` producer ID to be present in the request's `dependencies`; reject cross-Project Task-output sources. Pass the resulting dependency set through the existing same-Project, acyclic, `SERIALIZABLE` validation before commit. Omission remains valid for legacy/unassessed Tasks. |
| GM-0103 read contracts | Add optional, fixed-shape derived `artifact_flow` fields only to the existing `task.get/list`, `goal.review` and selected `task.next` response schemas; keep persisted Task status separate from computed eligibility and label every source/revision. No new tool or caller-selected projection is introduced. |
| GM-0205 / GM-0208 Task persistence | When GM-0208 creates `work_item_revisions`, store the field on that same row as nullable `artifact_flow JSONB`; enforce object type and the 16 KiB bound. Include it in the existing ordered/checksummed Goal Memory migration bundle/ledger owned by GM-0205. No second table, index, registry or migration ledger. Old revisions remain NULL/absent without synthetic values. |
| GM-0206 grants | Preserve the already-defined reader/writer/migration principals and least-privilege model; ensure the existing authorized revision-row SELECT/DML grants cover the new nullable column. No `pg_read_all_settings`, `pg_monitor`, extra login, broader schema privilege or new grant path is justified by this feature. Live target grants remain GM-0206's separate acceptance. |
| GM-0208 Task persistence adapter | Persist and read back the optional field under the exact immutable Task revision; no separate relation/entity table. |
| GM-0402 Task get/create/revise/closeout | Validate the exact §4.4 closed nested schema, applicability/reason, typed source refs, same-Project Task-output sources, `required` Task-output membership in the submitted `dependencies` set, revision fencing and consumer validators; reject extra keys/types and perform the cross-field checks in the normal mutation transaction. Retain normal closeout/disposition. |
| GM-0401 goal.review | Compose outcome coverage, selected route, hard DAG and derived artifact flow as separately labelled linked views under one authorized source snapshot; expose path-scoped UNKNOWNs. |
| GM-0413 task.next | Keep candidate selection on the canonical all-of DAG and remain strictly read-only. Verify every required Task-output producer is already present in `depends_on` and ACCEPTED, then check its exact checkpoint output; also check required Component/external source availability and compatibility. Missing/stale required inputs return the existing blocked-candidate/nonterminal reason, exact blocker and next action without mutating persisted status or writing an edge. Inputs still declared optional or conditional, and unselected-OR alternatives, do not block; a conditional input becomes gating only after an immutable `task.revise` promotes it to required. |
| GM-0530 / GM-0531 | Preserve outcome-first milestone applicability, OR/candidate-route selection, and exact Component revisions/manifests; do not promote one-off Task artifacts to Components. |
| GM-0105 / GM-0551 lifecycle | Preserve existing Task states, all-of dependency semantics, attempt/checkpoint/closeout and non-blocking independent branches. |
| GM-0501 / GM-0507 | Retain their existing test/security responsibilities and priorities (GM-0501 P0; GM-0507 P1) without adding a dependency on this optional P1 capability. Feature-specific synthetic schema/authorization/readiness tests belong to the single GM-0572 follow-up itself; these shared tasks may reuse common fixtures but gain no new acceptance requirement or gate. |
| GM-0505 / GM-0518 | Keep recurring continuity and real end-to-end producer→consumer evidence/readback at their existing target acceptance boundaries; local fixtures do not satisfy them. |

No separate artifact.flow tool, graph API, producer/consumer service, artifact registry, relation table, scheduler, queue, worker, lease, event channel or background completeness scan is introduced. If a later consumer cannot be supported by these existing read projections, it must demonstrate a concrete missing requirement before a new API is proposed.

The current src/goal_memory_mcp/runtime.py source registers only goal.bootstrap. The Goal/Task/Component handlers and read projections in this crosswalk are not implemented or live merely because this document defines their contract. Implementation must compose into the existing application/runtime after its current prerequisites; DevCoveer is not a production dependency.

## 11. Implementation and migration sequence

1. After positive independent architecture acceptance, GM-0572 owns one bounded P1 vertical slice. It depends on the existing base surfaces GM-0208 (Task revision persistence), GM-0401 (`goal.review`), GM-0402 (Task mutation/read surfaces) and GM-0413 (`task.next`). These dependencies are currently unfinished; therefore GM-0572 will be registered OPEN, never READY prematurely, and it cannot gate any P0 task.
2. In the existing GM-0208 Task revision row, implement nullable `artifact_flow JSONB` with the object/16 KiB bound and the eight-entry-per-side limits, using GM-0205's existing ordered/checksummed migration mechanism. Do not add a relation/table/index, artifact store or migration ledger. Legacy revisions remain NULL/absent.
3. Extend GM-0112's strict operation allowlists for `task.create`/`task.revise` and GM-0103's existing typed read-response schemas only as needed for this fixed field. GM-0402 validates the §4.4 closed nested schema, exact typed source/Task/Component revision pins, applicability and consumer validators; unsupported or authority-bearing keys fail closed. For each required Task-output source, the caller's `dependencies` set must explicitly include its producer ID; GM-0112 performs the existing same-Project/acyclic `SERIALIZABLE` validation before commit and returns `DEPENDENCY_CYCLE` for cycles.
4. Extend the existing Task packet template and the existing `goal.review`, `task.get/list` and `task.next` projections. `task.next` is read-only and checks the single all-of DAG plus required-input availability; it verifies (but never writes) that every required Task-output producer is already in `depends_on` and waits for that producer's acceptance. Missing/stale required inputs produce only the affected consumer's existing blocked-candidate/nonterminal reason and next action. A conditional entry remains non-blocking until an immutable `task.revise` promotes it to `required`; the revision preserves condition evidence/selection context in the existing mutation `source_refs`/provenance and rationale (the `condition` key is then forbidden) and, for Task-output sources, explicitly includes the producer in `dependencies`.
5. GM-0572 includes its own focused synthetic unit/contract/security/readiness tests: old revision NULL compatibility; exact per-object allowlists, required keys/types/discriminators and bounds; unknown/authority-bearing key rejection; typed external source-ref compatibility; exact producer/consumer pins; missing `dependencies` rejection; same-Project rejection; mutual required-Task-output cycle rejected with `DEPENDENCY_CYCLE`; required-to-optional revision behavior without implicit edge deletion; conditional non-blocking behavior and explicit revision promotion to required; missing/unaccepted Task-output and stale Component/external source denial; path-scoped UNKNOWN; expected-revision conflict; same-key replay/conflicting digest; independent READY branch remains selectable. Fixtures are explicitly synthetic. GM-0501/0507 remain cross-linked but acquire no new required P0 acceptance.
6. Run fast local format/type/lint/unit/contract/fault gates for this slice and preserve exact commands/results. Real PostgreSQL DDL/permissions, Kaggle target/runtime, restore, performance, deployment and end-to-end source/readback remain distinct acceptance under existing owners; mock fixtures cannot prove them.

This feature is optional and non-blocking to existing P0 implementation. It must not be added as a prerequisite to the Goal's critical path unless a real owner criterion is shown to depend on this capability.

## 12. Worked cases

### 12.1 Simple Goal; no boundary

One Task produces a standalone export for one consumer and no separate Task needs to consume its schema/interface. The Task states artifact_flow.applicability = not_applicable with a brief reason; its normal output is pinned in the existing checkpoint and its Goal criterion maps directly to that Task. No milestone or boundary is invented.

### 12.2 Required migration-to-adapter handoff

A migration Task produces a versioned database contract and a downstream adapter Task consumes it. The producer revision declares the migration/schema output and producer validation. The adapter revision pins the exact producer Task revision/output key, declares its accepted schema/version and names a consumer-side contract test. Its `task.create` / `task.revise` request explicitly includes the migration Task ID in `dependencies`; the normal same-Project and acyclic DAG validation accepts the producer→consumer edge before commit. Because the adapter cannot safely start before the migration result is accepted, that existing Task DAG edge is a real prerequisite. Producer closeout alone does not accept the adapter; the adapter must read the exact checkpoint artifact and pass its own validation. A change to the producer contract invalidates only the adapter path that uses that pin.

### 12.3 Alternative providers without false all-of blocking

A consumer could use Provider A or Provider B. Both remain candidate routes in the Goal decomposition with selection conditions; neither is added as a dependency while unselected. Once Provider A is selected and required before consumer execution, the consumer binds to A's exact Task revision/output and its mutation explicitly includes only A in the existing `dependencies` set as the actual prerequisite. Provider B remains a visible alternative, not a blocker. If A is falsified, update the Goal/dependent Task revision and select B using existing revision and dependency mutations.

### 12.4 Reusable Component output

A Task consumes an output from a reusable Component. It references the exact Component revision and manifest output contract; it does not copy the Component contract into a new artifact catalog. Its existing Task checkpoint pins the component/invocation or output reference and consumer validation. Component evidence levels remain the existing Component evidence ladder.

## 13. Verification and acceptance matrix

| ID | Check | Required evidence |
|---|---|---|
| D1 | Existing authority separation | Review confirms Goal decomposition, Task DAG, Component manifest and Task evidence remain distinct and linked only by exact refs |
| D2 | Optionality/backward compatibility | Existing Task revisions without the field remain valid; small/standalone Task can be not_applicable with reason |
| D3 | Producer/consumer contract | Exact Task revision/output key, artifact kind/format/schema/version, consumer acceptance range/rule and consumer validator are defined |
| D4 | Required vs optional/conditional | Every selected `required` Task-output input is explicitly present in caller-supplied `dependencies`, passes the existing same-Project/acyclic mutation validation and requires producer acceptance; optional inputs, unpromoted conditional entries, unselected OR alternatives and independent parallel Tasks do not block. Promotion from conditional to required is an immutable Task revision and then follows the ordinary required rules |
| D5 | Artifact/evidence identity | Planned contract does not fabricate an artifact instance; producer checkpoint and consumer checkpoint pin the same exact ref |
| D6 | Progressive planning and UNKNOWN | Coarse/partial paths remain visible; unresolved material boundary includes impact/owner/probe; no global completeness gate |
| D7 | Authority/security | Exact membership and source authorization; untrusted contract content; no credential storage or authority escalation |
| D8 | Revision and recovery | Immutable producer/consumer pins, targeted invalidation, existing idempotency/reconciliation and preserved accepted history |
| D9 | Minimal integration | No new public tool, graph, relation table, artifact store, scheduler, queue, worker or lease; implementation map matches existing owners |
| D10 | Worked cases | Simple no-boundary, required AND producer/consumer, alternative OR providers and reusable Component output are covered |
| D11 | Closed nested schema | Top-level applicable/not_applicable rules, required/optional keys and JSON types, all three exact source variants, typed source-ref reuse, conditional object shape, array bounds and canonical 16 KiB enforcement are explicit; unknown keys/discriminators fail closed |

This document is design-only. There is no code test because no code/schema changed. Its acceptance requires full canonical readback and independent architecture review, plus a precise linked implementation task only after the design is accepted. No local or live PostgreSQL, Kaggle, BGE, provider, runtime, deployment, backup/restore or ChatGPT MCP connection result is claimed.

## 14. Simplicity audit

**Planning facts:** the Task author/executor notices the missing handoff while authoring or resuming a Task; the Goal reviewer and selector encounter it at each applicable `goal.review` / `task.next` read. The source-backed failure found in GM-0562 is that a Task brief/checkpoint may name an artifact, but does not consistently pin the producer Task revision/output key, consumer contract/schema/version, requiredness and consumer validator. The root cause is the absence of one bounded, revision-scoped typed handoff on the existing Task revision; the Task DAG and checkpoint refs each work within their own authority but cannot validate this cross-Task contract from structured data.

| Candidate | Existing mechanism checked | Concrete failure it handles (observed) | Decision |
|---|---|---|---|
| Optional Task-revision `artifact_flow` declaration | Task revisions, one all-of DAG, checkpoint refs and Component manifests | GM-0562 identified implicit producer/consumer handoffs where output key/schema, requiredness and consumer validation cannot be resolved from the structured Task revision | Keep only for material boundaries |
| Second artifact registry / relation table | Task revisions, checkpoint refs and Component manifests already own producer/consumer facts | No observed failure requires a second authority; it would duplicate the exact identities the existing records own | Reject |
| Universal graph or replacement DAG | Goal decomposition and the one all-of Task DAG answer distinct questions | No observed failure requires a second graph; current OR-vs-all-of mismatch is avoided by keeping alternatives in Goal decomposition | Reject |
| New OR-edge semantics in `depends_on` | Existing DAG explicitly uses all-of readiness; alternatives belong in Goal decomposition until selected | An unselected candidate producer would become a false prerequisite and block the consumer | Reject |
| New `artifact.flow` MCP tool | Existing `goal.review`, Task read/next/context and checkpoint views can compose the derived projection | No observed read requirement is missing from the existing typed surfaces once their fixed schemas are extended | Reject |
| Global contract-completeness gate | Independent Tasks and unselected routes must continue | An unrelated distant UNKNOWN would freeze an independent READY branch | Reject |
| New scheduler, queue, worker, lease or background scanner | Existing recurring Goal lane and normal Task lifecycle already execute reviews | No observed liveness failure requires another execution controller or persistent queue | Reject |

The only retained addition is optional, revision-scoped Task metadata plus its existing read/validation projection. It adds no new execution mechanism or source of truth. If implementation cannot fit within the existing Task revision and read surfaces, stop and produce a concrete gap analysis before broadening the architecture.

## 15. Source pins and precedence

All design and schema sources below were re-read from canonical `main` at this correction window's exact base `dea8d6a1124d37ecbe4b67550c429d5b0cdae635`. Blob hashes are exact file identities; the current main register is pinned at the same base for the mutable owner/task crosswalk.

| Source | Blob SHA | Use |
|---|---|---|
| Master architecture docs/goal-memory-coordination-mcp-2026-12-27.md | dd0b671a4e897ac5ca6e1da366a28785027b5e0f | Owner outcome, security, simplicity and execution boundaries; relevant §§9, 12, 19, 48–55 and §10.6/§10.7 |
| Lifecycle model docs/goal-lifecycle-modeling-2026-12-27.md v7 | 6c0cf8b449436d78e6a3b0052102b75f4fff9261 | G242–G300: Goal/Milestone/Task/attempt/engineering iteration distinctions, traceability and target acceptance evidence |
| GM-0562 analysis docs/research/progressive-outcome-flow-and-artifact-contract-planning-analysis.md | 23a968cda02aa36f74c861e6b7b643367ed254da | Distinct linked views, explicit producer/consumer boundary gap, progressive planning and no-global-gate evidence |
| GM-0530 docs/design/goal-milestone-and-run-coverage-contract.md | bbb88ab72521f9357d95dcb447f42329a2b048ab | Outcome-first decomposition, milestone applicability, OR alternatives, shared/parallel branches and targeted replanning |
| GM-0105 docs/design/task-lifecycle-contract.md | 95b0331927b61efd01898751953bbad8ed2b2e3b | Immutable Task revisions, one project-wide all-of DAG, readiness, checkpoint and closeout |
| GM-0531 docs/design/component-discovery-and-solution-reuse-contract.md | 4740a7a07fca6ce3de849ca6ba3215404433e99e | Versioned reusable Component contracts/manifests, compatibility and evidence ladder |
| GM-0551 docs/design/closed-loop-goal-execution-contract.md | a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | Non-blocking Task execution, source-grounded review and exact lifecycle evidence |
| GM-0553 docs/research/role-vs-task-action-selection-analysis.md | ab9e7b1e16225d0def3bea058dc48032e8cf1362 | Action selection and preserving independent prerequisite paths |
| GM-0556 docs/research/recurring-gap-analysis-and-outcome-traceability-audit.md | 65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1 | Goal→criterion→Task→root→evidence trace, source freshness and UNKNOWN |
| Task packet template docs/TASK_PACKET_TEMPLATE.md | bcacae4f1fb9eaf2a25fb28975a943926ef987e6 | Current authoring fields and missing consumer/compatibility prompt |
| Runtime src/goal_memory_mcp/runtime.py | 0468698095d2ee5ffc23864b26e73461c5c6bc4b | Current fixed tool allowlist contains only `goal.bootstrap`; design is not live |
| GM-0103 `docs/design/mcp-bootstrap-contract.md` | c868d94da7c98ce1e0a4a07410bd4492d9f854f6 | Fixed read-only response schemas for `goal.review` and Task read/next/context; no dynamic tool or response schema |
| GM-0112 `docs/design/control-tool-contract.md` | e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 | Strict mutation envelope and unknown/authority-bearing field rejection; immutable Task revision writes |
| GM-0111 `docs/design/memory-tool-contract.md` | 0c2b4326d488dccbe5514811aab5b35bf017ec71 | Exact existing typed source-reference object (`type`, `id`, optional `revision`) reused by contract/source refs; no new provenance type |
| GM-0102 `docs/design/canonical-record-mapping.md` | 87ff34b5495dd38023a1febc9a9cff059f1d6d60 | One canonical `work_item_revisions` relation in the sole Task Register schema |
| GM-0205 `src/goal_memory_mcp/migrations.py` | 8b52c3636e92538511cbf9cfa33b03aaecec8b8d | Existing ordered/checksummed migration framework and one migration ledger |
| GM-0205 `0001_runtime_identity.sql` / `0002_goal_records.sql` | d5047d772332612801e0b35d697083118a508bec / fd0547ae6a97eb1053f4b2edcb2877d0338c0785 | Existing ordered schema migrations; Task revision table remains future work under GM-0208 |
| GM-0206 least-privilege checkpoint | 14ff4269afadc4d4e69fdb904d6a1bfe6e3c5959 | Current source-backed reader/writer grant boundary; no broad settings privilege |
| Canonical owner/task register `docs/IMPLEMENTATION_TASK_REGISTER.md` | 5ca0037e5ca7f8fc5a5b52e97ce68741558c858e | Current status and exact scope of GM-0208/0401/0402/0413/0501/0507/GM-0563 at the correction base; mutable owner/task status is pinned to this exact main revision |

Owner-approved requirements, architecture and security precedence supersede this derived planning contract. Earlier accepted decisions and artifact evidence remain immutable. A future Task implementation must fit the current canonical Goal Memory repository and its fixed typed runtime; it cannot create new permissions or external side effects from contract text.

## 16. Closeout boundary

- **Architecture result:** positive but still a candidate, not an accepted decision: one optional Task-revision `artifact_flow` field and derived read-only projections; preserve existing Goal/Task/Component/evidence authorities.
- **Independent review evidence:** OpenCode reviews `dvt_148c80ad175c433a8323e224bbbd7132` (AMEND; evidence SHA-256 `04eeabcbd92006caaeca610ddea61c5f09d52120f1e5ed0c65eb0383e7a0deca`) and `dvt_3c531de5d74d4efe8a359637b11edee7` (REVISE; evidence SHA-256 `9bf2b18058bca6018d7ec73571ec73c12b4dc2b8d02c4ffde37e9decfca63000`) identified prior issues that were corrected before this candidate. Fresh review of the exact prior published blob `13d42bf5efb494da57ad72fc741c7a6747a3b224` returned AMEND as DevCoveer task `dvt_e560563779774d608479d35226db93cf` (evidence SHA-256 `77381eefbf55c38386b948848e267d7777931fc34a9b600f84adfb4d6bf7b56f`), with blocking findings M1 (write-time dependency/DAG consistency), M2 (conditional activation semantics) and M3 (closed nested schema). The following revision addresses those three findings without changing the architecture or creating a new store, tool, DAG or status. All reviews are docs-only; no code or target test is claimed. Acceptance awaits fresh independent review of this exact corrected candidate.
- **No-change decisions:** reject a second graph/store/registry, any new public tool, OR edges in the all-of DAG, mandatory boundary metadata for every Task, and any global completeness gate.
- **Conditional implementation disposition:** after positive independent acceptance only, create exactly one linked P1 `[IMPLEMENTATION]` Task `GM-0572` (OPEN, not READY) for the non-overlapping field/validation/read-projection/template/feature-specific synthetic-test slice. Dependencies: GM-0208, GM-0401, GM-0402 and GM-0413 (all unfinished in this register; the child is therefore not READY). GM-0501/GM-0507 are cross-linked only for shared test harness/security conventions and receive no new P0 acceptance requirement or dependency; no P0 Task is made to wait on this optional P1 feature. Do not create GM-0572 until the design itself is independently accepted.
- **Code test:** NOT APPLICABLE; this is a documentation-only candidate revision.
- **Synthetic/live boundary:** no fake is presented as real; no PostgreSQL, Kaggle, provider, deployment, restore or live MCP acceptance is claimed.
- **Owner action:** ChatGPT's final MCP connection remains a manual owner action and is not a blocker for this design or independent engineering.

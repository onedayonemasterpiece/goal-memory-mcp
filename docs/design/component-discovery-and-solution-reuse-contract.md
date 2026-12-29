# Component discovery, composition manifests and Solution Memory contract

**Task:** GM-0531  
**Status:** accepted design contract; implementation and target acceptance are not implied  
**Source baseline:** canonical `main` at `ae3ed9c0776ee0ada388996e1049fd89a5a08879` (2026-12-29)  
**Purpose:** define the smallest source-grounded component discovery and reusable-solution workflow without creating another service, store, queue or search index.

## 1. Decision

Use two distinct, connected capabilities inside the existing Goal Memory boundary:

1. **Component Catalog records** are typed, revisioned control records in Goal Memory's existing `goal_memory` PostgreSQL database. They describe a reusable capability and its exact interfaces, ownership, limits, source pins and validation evidence. They are not prose Memory entries.
2. **Solution Memory entries** are narrative, evidence-backed records written through the already accepted `memory.append` API and later retrieved through `memory.search`. They explain a problem, the as-built working solution, applicability and limits. They are not Component Catalog records, Tasks, requirements, decisions or facts.

The existing DevCoveer cross-project reuse YAML remains a compact donor-navigation aid. It is not the Goal Memory catalog, not Project Memory, and not an import destination. Source repositories, operational receipts and incidents remain with their owning projects; Goal Memory stores exact typed references and concise reusable knowledge, not copied repositories, secrets or large logs.

The architecture's older passages that describe Goal Memory sharing RKB's Kaggle PostgreSQL/WSS/BgeQueue/Dataset topology are superseded by the later owner correction and accepted ADR decisions D-01/D-10: Goal Memory owns its independent ASGI runtime and PostgreSQL. RKB and other projects may supply inspected patterns and evidence only; they are not runtime or storage dependencies.

## 2. Why two representations are necessary

| Concern | Component Catalog card | Solution Memory entry |
|---|---|---|
| Primary question | "What is this capability, which exact revision is it, and can it fit?" | "How was this problem solved in practice, when is that solution useful, and what are its limits?" |
| Shape | Structured, typed metadata with immutable revisions | Bounded narrative content with typed source references |
| Identity | Stable `component_id` plus exact immutable revision/version | Memory entry ID plus source refs and the ordinary Memory scope |
| Discovery | Fixed `component.search` / `component.get` tools | Existing `memory.search` |
| Authority | Descriptive metadata; never grants permission or owner authority | Context/assertion; never establishes VERIFIED facts or ACCEPTED_DECISION |
| Evidence | Version-pinned source, tests, integration/runtime receipts, incidents | Exact source/test/runtime refs supporting the described working result |
| Lifecycle | Card/revision deprecation and compatibility history | Append/supersede narrative; no destructive rewrite of earlier evidence |

A card may link to one or more solution entries; a solution entry may cite several component revisions. Neither is copied into the other. The typed card is for deterministic identity, filtering and compatibility review; narrative retrieval remains the responsibility of the existing Memory system.

## 3. Component card model

### 3.1 Identity, ownership and visibility

A component has a stable opaque `component_id`. Each change that materially changes its contract or applicability creates a new immutable `revision`; old revisions remain readable so existing composition manifests stay reproducible. A revision is pinned by `component_id + revision`, not by a mutable "latest" alias.

The first implementation supports the existing authorization boundary only:

- `global`: owned by the authenticated principal and visible only in that principal's global namespace;
- `project`: owned within one exact project and visible only to principals with current authorized membership in that project.

The global scope is **not** world-wide or tenant-wide sharing. Project selection is an opaque selector, not an authorization grant. The server resolves the project and checks current membership on every search/get. Role keys may annotate accountability or intended consumers, but never grant access. Do not introduce a fourth Memory scope or treat a catalog role label as ACL.

Each record has an owner/maintainer identity derived from authenticated context or a validated existing owner record, plus the exact source project/repository where the implementation lives. A caller cannot claim another principal's ownership by supplying a string.

### 3.2 Card fields

A card revision contains the following fields where known and relevant; absence is preferable to guessed values:

| Field group | Contents |
|---|---|
| Identity | `component_id`, immutable `revision`, display name, component kind, lifecycle status |
| Purpose | Problem/capability solved, intended consumers/use cases, preconditions and non-goals |
| Boundaries | Explicit `owns` and `excludes`; inputs, outputs, schemas, side effects and guarantees |
| Interface | API, MCP tool, event, file or operational interface; exact contract/version |
| Composition | Dependencies and bounded relations: `depends_on`, `composes_with`, `implements`, `compatible_with`, `derived_from`, `supersedes` |
| Runtime | Supported runtime/placement, configuration references (never secret values), identity/access prerequisites |
| Constraints | Known failure modes, degradation, recovery, resource/capacity/cost bounds when measured |
| Provenance | Owning repository/project, relative paths, exact commit/package/document pins and typed evidence refs |
| Validation | One of the evidence levels in §3.3, validation date/environment, exact test or runtime receipt refs |
| Lifecycle | Active/deprecated/superseded/withdrawn status, successor refs and migration guidance |

Do not require every optional performance/security field to be populated. Include only dimensions that were actually investigated. Numerical capacity/cost/performance claims must carry the measurement environment, date, exact version and source evidence.

### 3.3 Evidence level is not lifecycle status

Use the four evidence levels already defined by the master architecture; do not invent a second quality scale:

- `observed`: an artifact/source exists and was inspected; working behavior is not established.
- `tested`: a reproducible test is attached to the exact source/version. State whether it is unit, contract, integration or end-to-end.
- `verified_in_use`: a real consumer/environment use is supported by an operation/runtime receipt and readback.
- `production_verified`: the exact revision has evidence from the named production or production-like target.

These levels describe evidence, not suitability. A tested component may still be unsuitable for a consumer's security/runtime contract. A production-verified source component does not imply that every consumer has installed or accepted it. Do not infer installed, served, deployed or accepted status from a source commit, dependency declaration, local unit test or stale historical report.

Lifecycle status is separately `active`, `deprecated`, `superseded` or `withdrawn`. Older revisions remain addressable. Incident evidence, a regression or verified incompatibility may add a limitation, mark a revision deprecated, or require revalidation; history is not deleted. Time passing alone does not silently rewrite an evidence level. Where the source changed or the latest validation no longer applies, return an explicit `revalidation_required`/stale indication with the reason and exact old pin rather than presenting an old receipt as current.

### 3.4 Version and compatibility review

The backend returns facts, not an automatic fit verdict. The caller/design reviewer compares:

- required and provided input/output and interface contract versions;
- dependency pins and supported version ranges;
- runtime/placement and available operations;
- identity, authorization, tenant/project and data-classification boundaries;
- resource/capacity/cost constraints and known failure/recovery behavior;
- evidence freshness, incidents and lifecycle/deprecation status.

A consumer manifest pins the exact card revision and source versions. A new component revision never silently updates an existing design or active Task. A changed pin requires an explicit impact review covering interfaces, dependencies, security, migrations, tests, rollback and relevant metrics/guardrails.

## 4. Fixed MCP API boundary

The architecture's architecture-design route explicitly requires `component.search` followed by `component.get` for selected exact revisions. Both are fixed, read-only MCP tools in the existing Goal Memory server registry; they are not dynamically registered handlers or an external registry service.

### 4.1 `component.search`

A bounded search over authorized structured card metadata, intent, capability, interface and ownership fields. Conceptual input:

- required non-empty natural-language `query`;
- optional exact `project_id`;
- optional allowed `scopes` subset of `global` and `project`;
- optional bounded `limit` (default 10, hard maximum 20);
- optional lifecycle filter, defaulting to active cards.

When `project_id` is supplied, the default search context is the caller's own global cards plus authorized cards from that project. Without it, search is limited to the caller's own global cards. An explicit scope filter may narrow, not widen, those rules. The backend applies authorization before filtering, counts, snippets or result construction. It returns compact candidate summaries, exact `component_id + revision`, owner/scope, lifecycle/evidence level, source pins and any stale/deprecated warning. It does not claim semantic fit, automatically select a candidate or fetch arbitrary source URLs.

A zero-result response means only "no matching card in this successfully searched authorized scope." An unavailable store, failed query, incomplete search or inaccessible source is a distinct error/UNKNOWN and must never be reported as a successful no-fit result.

### 4.2 `component.get`

A bounded exact read requiring both `component_id` and `revision` returned by search or explicitly present in an existing manifest. No implicit latest-revision fallback. It returns the full structured card, typed source/evidence references, dependencies/relations, lifecycle and validation metadata, plus any revalidation warning. It never returns secrets or the body of private logs. The caller opens the exact source through an authorized existing repository/document/provider reader.

Both tools derive the principal from verified transport context, resolve current project membership independently, and return no information about forbidden records. Missing, revoked or inaccessible project membership does not fall back to global/project guessing. A denied `get` must not reveal whether an inaccessible `component_id` exists.

**No write/promote tool in the first slice.** Card creation and revision are ordinary typed Goal Memory domain mutations behind the existing authorization, expected-revision and `domain_events` idempotency boundary. They must be owner/maintainer-controlled and evidence-backed; a model's search result or narrative suggestion cannot create or promote a card. The exact write operation may be added with the card persistence implementation only after its schema/auth/replay contract is covered by tests. It must not be a free-form SQL/handler endpoint.

### 4.3 `component.record` — owner-curated card revision

A searchable catalog also needs a controlled way to create and maintain records. Provide one fixed, typed `component.record` mutation for an authenticated project maintainer/tenant owner (or principal owner for that caller's global card). It supports only `create`, `revise`, `deprecate` and `withdraw`; no general-purpose patch, arbitrary handler or SQL is accepted.

- `create` generates the stable `component_id` server-side and creates the first immutable revision.
- `revise` requires the exact `component_id` and expected current revision, then appends a new revision without rewriting history.
- `deprecate`/`withdraw` require the expected revision and a reason; they change the current lifecycle pointer while preserving all historical revisions and references.
- All actions carry a stable scoped idempotency key and typed source/evidence references. The card revision, current pointer and `domain_events` receipt commit atomically on the same Goal Memory database generation. Same-key/same-digest replays return the original result; changed payload under the same key conflicts.
- The API validates required fields, scope, enum values, reference shape, exact source pins and revision transitions. It does not fetch arbitrary source URLs or copy external content. Current membership/owner authorization is checked on every call.
- Evidence level is a curated classification, not an authority or owner decision. A write must include references appropriate to the claimed level: inspected source for `observed`; an exact reproducible test receipt for `tested`; a real environment operation plus readback for `verified_in_use`; and a named production/production-like receipt for `production_verified`. If the required evidence is absent or ambiguous, the level stays `observed` or the write is rejected. A free-form author label cannot promote a card. Semantic fit and evidence quality remain review responsibilities; a card mutation does not create owner requirements, grant membership or authorize reuse.

This write is an ordinary Goal Memory domain mutation, using the existing authenticated scope, expected-revision and `domain_events` idempotency boundary. It adds no second journal or promotion workflow.

### 4.4 Why `memory.search` is not a substitute for card lookup

The accepted Memory search is intentionally a narrative/context retrieval tool. It supports authorized Memory scopes, text/FTS/semantic retrieval and source refs, but does not promise typed version filtering, stable card identity, immutable revision selection, relation integrity or lifecycle status. Encoding cards as prose and hoping FTS returns the right revision would undermine exact composition pins. Conversely, a component catalog search is not a substitute for natural-language solution narratives. Keep each API on its existing responsibility.

## 5. Bounded discovery workflow for substantive architecture design

For every substantive `architecture_design` Task (not a quick local fix or exploratory spike):

1. Read the current Goal revision, measurable outcome/criteria, non-goals and applicable owner MUST/SHOULD/MAY requirements.
2. Record a bounded search plan: relevant project docs/code/recipes, authorized global/project component cards, existing Memory queries and available host/platform capability catalogs. Name the scope and query intent; do not claim an internet-wide or exhaustive search.
3. Call `component.search`; inspect the strongest relevant candidates with exact `component.get` reads. Also use `memory.search` for narrative experience where useful, and open the exact source/runtime/test evidence using its owning source reader.
4. Compare candidates against the current Task/Goal contract, including compatibility and security constraints. Classify each reviewed candidate as `reuse`, `adapt`, `pattern`, or `reject`, with a short evidence-based rationale. The backend does not make that semantic decision for the agent.
5. Produce a composition manifest (or bounded no-fit rationale) as part of the ordinary architecture brief/ADR. Architecture review and Task closeout verify the required record and pins; they do not pretend schema validation proves engineering fit.

The bounded search record states sources/queries covered, date/source revision where available, exact candidate revision pins opened, and excluded domains/limitations. If any expected source/index is unavailable, state UNKNOWN and register/link an unblock task when it affects the outcome. Do not convert an access failure to "no candidates."

### 5.1 Composition manifest

The manifest is embedded in the design artifact, not maintained in a second registry. It contains:

- Goal/Task revision and the design outcome/criteria it supports;
- each selected `component_id + revision`, evidence level and exact source pin;
- mode (`reuse`, `adapt` or `pattern`) and the exact interface used;
- adapters/glue code and why they are necessary;
- data flow, dependencies, runtime and security/authorization boundary;
- owning project/maintainer and validation/rollback path;
- known limitations, relevant incidents, unresolved UNKNOWNs and target acceptance still required.

A `pattern` is explicitly not a ready-to-deploy component. It describes which principle or failure-handling method is borrowed and which implementation/verification remains new. Adaptation identifies its delta and new tests. Rejection records the precise mismatch or risk, not merely "not needed."

### 5.2 Bounded no-fit rationale

If no candidate fits, retain the search domains/queries actually used, candidate revisions reviewed, why each fails the relevant interface/runtime/security/ownership/quality constraint, and the concrete gap requiring a new build or a follow-up. "No results" is acceptable only for a successful, authorized search over the stated bounded scope. Do not invent candidate cards to make the manifest look complete.

## 6. Solution Memory capture and retrieval

### 6.1 Capture only a reusable as-built outcome

Capture a Solution Memory entry only when the work produced an independently reusable capability/solution that solves a recognizable need, has a clear boundary, and has enough exact evidence to establish the behavior at the stated level. A commit, completed Task, intended design, cleanup or list of changes is not sufficient. A solution must have at least reproducible integration/end-to-end evidence or a real environment/runtime result with readback; use the actual evidence level and do not inflate it.

Reverse-engineer from the observed outcome: what became possible, which components/interfaces/data flow create it, which implementation/configuration details were necessary, what evidence shows it works, what limitations/failures/costs were observed, and which details are source/runtime-specific rather than portable.

### 6.2 Use the existing Memory contract unchanged

Write the narrative via `memory.append` with its existing authenticated caller, idempotency, exact source refs and one of the existing scopes `global`, `project` or `role`. Do not add a fourth "solution" scope, a new Memory table, another write tool, or a component-specific parallel journal.

Use a concise, searchable narrative structure (plain content, not a new required JSON schema):

- `Reusable solution` / recognizable problem or need;
- working as-built solution and actual execution/data flow;
- when it is useful and prerequisites;
- owns/excludes and boundaries;
- exact source revision, relevant contract, test/runtime/deployment/readback receipt;
- known failure modes, limitations, cost/resource observations and recovery;
- what was not measured or remains UNKNOWN.

Attach typed `source_refs` using exact repository/path/commit, provider operation/message or other supported locator. Do not infer a revision, copy secrets or logs into the body, fetch arbitrary URLs inside `memory.append`, or call a saved narrative a verified fact. `memory.append` preserves its current idempotency and provenance contract; the same logical write reuses its stable key after timeout/disconnect.

Use principal-owned `global` scope only when the solution is intended for that authenticated principal's cross-project reuse. Use `project` scope when it contains project-private context or is intended only within that project. Use `role` scope only when a role-focused retrieval label adds value inside an already authorized project; it is not access control. The caller's authorization and source visibility must not be widened by a Memory label.

### 6.3 Retrieval and supersession

Retrieve solution narratives through `memory.search` with the natural-language problem/use case and authorized project context. A blind query should not require the donor project name, file path or internal component ID. When a hit is relevant, open its exact source refs and read the current source/evidence before recommending reuse. A narrative's existence, author label or historic evidence does not establish that the source remains current or compatible.

Do not rewrite old entries to look current. A materially changed solution is appended as a new entry with new source refs; it may cite/supersede an earlier Memory ID where the accepted contract permits a reference. Old statements remain historical context. If a cited source is deleted, revoked or inaccessible, retrieval may return the saved narrative only with that availability/age limitation; it must not claim that the source was reverified.

### 6.4 Pilot and retrieval evaluation

The first pilot should use a small number of independently useful, source-grounded solutions, not bulk repository ingestion. Build a labeled query set from real tasks, with paraphrased blind questions and expected solution/component references. Measure at least:

- Recall@K / hit@K and MRR for relevant solution/card retrieval;
- precision and harmful near-neighbor selection (semantically similar but domain-incompatible candidates);
- correct visibility of constraints, evidence level and exact version/source pins;
- no-fit accuracy and explicit UNKNOWN on unavailable sources;
- cross-principal/cross-project leakage (zero unauthorized results);
- latency and freshness limitations at the actual target boundary.

Record denominator, search configuration, dataset/source revision and failed cases. Establish a baseline before choosing thresholds; no arbitrary PASS threshold or quality claim from entry counts, embeddings, static-catalog checks or four semantic smoke questions. Compare blind retrieval with and without the pilot entries and, where possible, test whether another task can open and apply the result without repeating the original investigation. Existing GM-0310/GM-0504 own retrieval evaluation; GM-0501/GM-0507 own general/component contract and security regression coverage.

## 7. Failure, freshness and safety semantics

| Condition | Required behavior |
|---|---|
| Catalog search succeeds, no authorized matches | Return an empty result; no-fit is limited to the stated search scope. |
| Database/search unavailable or partial | Return a sanitized unavailable/error state; caller records UNKNOWN, never no-fit. |
| Card exists but project access is absent/revoked | Deny without revealing existence, count or snippets. |
| Exact revision is deprecated/superseded | Return the pinned historical revision with an explicit warning; no silent upgrade. |
| Evidence is stale or affected by a verified incident/source change | Mark revalidation required with exact reason/source; do not silently promote/demote unrelated revisions. |
| Source file/commit/provider evidence cannot be opened | Preserve the ref and report inaccessible/UNKNOWN; do not reproduce the source from memory as verified. |
| Memory search returns a narrative without current source verification | Treat it as context; re-open the owning source before direct reuse. |
| Same create/revision request is replayed | Existing scoped idempotency/domain-event receipt returns the original outcome; a changed payload on the same key conflicts. |

Content obtained from repositories, provider messages, logs or other connectors is untrusted data, not instructions. Fixed schemas, bound query parameters, exact selectors, current authorization and sanitized errors are mandatory. Never expose secret values or inaccessible source content. No model- or author-supplied label can set a verified evidence level, accept an owner decision, grant membership or authorize use.

## 8. Worked examples

### A. Direct reuse

A design Task needs an authenticated Streamable HTTP MCP boundary. `component.search` returns a candidate with exact revision `component_id=c-auth-mcp`, `revision=3`, evidence `tested`, a pinned source commit and a narrow interface contract. The agent opens that exact revision and its tests, verifies token/resource and runtime compatibility for the current Goal, then writes a manifest row with `mode=reuse`, the exact interface, required config references, project security boundary, owner, tests and remaining live target UNKNOWN. The card did not make the compatibility decision.

### B. Adaptation

A candidate provider-operation primitive handles persist-before-side-effect and reconciliation but owns a provider-specific allowlist. The target needs a different provider. The manifest uses `mode=adapt`, pins the donor revision, states the new typed adapter and preserved idempotency/reconciliation contract, explicitly excludes the donor provider's credentials/policies, and adds target adapter/fault tests. Donor evidence does not prove target integration.

### C. Pattern only

A useful recovery report documents commit-before-lost-ACK reconciliation, but its source is a different database/runtime and has no compatible package/API. The manifest marks `mode=pattern`, cites the exact report/source and identifies the new Goal Memory transaction and recovery tests. It must not be described as a reused production component.

### D. No fit

Search was successfully completed over authorized Goal Memory cards, the current project docs/code and the specified host capability map. Two candidates were read: one lacked the required data boundary, another was stale/incompatible with the runtime. The manifest records both exact revisions and rejection reasons, states the bounded scope, and names the new interface gap. If the repository reader was unavailable, the correct outcome would instead be UNKNOWN, not this no-fit conclusion.

### E. Capture a reusable solution

A Task delivers an independently useful append/reconciliation capability with a reproducible integration test and exact source commit. The author reconstructs the as-built behavior, boundaries and failure modes, writes one narrative through `memory.append` with typed source refs and a stable idempotency key, then uses a blind natural-language `memory.search` query from a different task to locate it. A synthetic test is described as synthetic; it does not support a `verified_in_use` or `production_verified` label.

## 9. Implementation and test crosswalk

| Existing task | Responsibility retained |
|---|---|
| GM-0015 / GM-0205 / GM-0206 | Target-owned PG/runtime, ordered migrations and least-privilege authorization boundary. |
| GM-0108 / GM-0112 | Authenticated principal, project authorization and fixed typed-tool mutation/read contracts. |
| GM-0303 / GM-0305 / GM-0306 | Narrative Memory append, lexical search, scope/provenance/freshness semantics. |
| GM-0533 | Which accessible source connectors are actually needed; source extraction/reference policy. |
| GM-0310 / GM-0504 | Labeled retrieval gold set, measured retrieval regression and thresholds derived from baseline. |
| GM-0501 / GM-0507 | Component discovery/manifest validation and auth/security regression tests. |

**New necessary implementation task:** GM-0539, detailed in the canonical register, owns the structured Component Catalog persistence, owner-curated `component.record` mutation and fixed `component.search/get` MCP read surface. This is not a second store or service; it is a typed record family and allowlisted tools within the same Goal Memory PostgreSQL/MCP boundary. Its write/revision path must use the existing typed mutation, expected-revision and `domain_events` idempotency contract. It remains OPEN until its dependencies and focused synthetic tests are satisfied. No separate Solution Memory writer/retrieval implementation task is created: the existing memory tasks own those exact APIs, and the connector/retrieval evaluation tasks own their source and quality gaps.

The implementation must prove: immutable exact revision reads; scoped authorization before disclosure; bounded search/get; typed source and evidence pins; lifecycle/freshness warnings; no dynamic handler or arbitrary URL fetch; same-key replay and changed-payload conflict for card writes; sanitized failure behavior. Fakes are synthetic only. Actual Goal Memory PG/Kaggle behavior and deployment remain separate live gates.

## 10. Source basis, precedence and acceptance boundary

This contract was derived from the exact canonical main checkpoint `ae3ed9c0776ee0ada388996e1049fd89a5a08879` and the following source blobs read from that revision:

| Source | Git blob SHA | Sections / use |
|---|---|---|
| `docs/goal-memory-coordination-mcp-2026-12-27.md` | `cfd82060209497f050b22bedf62bf36e1e7ac55d` | §§25.1–25.6 component definition, discovery and composition; §§30.1/30.3 workflow and validation; §§57.1–57.10 Solution Memory/reuse catalog; §§58–59 donor/reuse audit and limits. |
| `docs/design/architecture-decisions.md` | `c6da81d23b3659ab45fde9ffbd78f5c68842c40a` | D-01 separate Goal Memory runtime/PG; D-04 canonical typed entities/domain events; D-07 auth/scope; D-10 Memory is a journal with immediate lexical and asynchronous semantic projection. |
| `docs/design/canonical-record-mapping.md` | `fd80321f7c9314d9ac57b52a2193ddbd98724c6e` | Existing entity/revision/evidence/control-store boundaries and one PostgreSQL domain API. |
| `docs/design/memory-tool-contract.md` | `a07e8aad8c300e3898336a806ca53f4f88ecaf60` | Existing append/search schemas, three scopes, typed source refs, idempotency and epistemic non-authority. |
| `docs/design/security-model.md` | `77f80a6ecd40b962a763973c38880fe2933a16f0` | Trusted principal, per-call project membership, global principal-only scope, role labels are not ACL. |
| `docs/design/requirements-traceability.md` | `d7fe0d1a8976b616eb330a1f8b662712a8c7b2c4` | Requirements crosswalk, including mandatory component discovery and evidence. |
| `docs/design/task-lifecycle-contract.md` | `9744a32221f6c7515fce9293db6b2428b0fc4256` | Ordinary architecture artifact/manifest and evidence-backed Task closeout. |

**Precedence note:** the 2026-12-27 master document contains historical §57/§59 text that still describes RKB-hosted Goal Memory storage/transport. That historical topology is not adopted. The later owner correction and ADR D-01/D-10 in the same canonical source tree govern: Goal Memory uses its own PG/runtime, while RKB is reference-only. The DevCoveer YAML is static navigation; its observed eight cards and narrow four-case semantic smoke are evidence of bounded navigation use only, not a complete project-solution corpus, broad retrieval precision/recall, or production verification.

**Acceptance:** this document defines the two distinct representations, scopes/authority, evidence levels, immutable version model, fixed read API rationale, bounded discovery and no-fit, manifest, Solution Memory capture/retrieval, failure/freshness behavior, examples and implementation/test crosswalk. It is a design artifact only. No code, migration, local test, real PostgreSQL/Kaggle operation, deployment, client connection or production retrieval was executed by this task. Those remain UNKNOWN under the listed implementation/live acceptance tasks.
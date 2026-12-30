# Progressive outcome-flow and inter-Task artifact contract planning

| Field | Value |
|---|---|
| Task | GM-0563 / P1 / [ARCHITECTURE] |
| Status | Candidate architecture checkpoint; independent acceptance, implementation and target acceptance remain separate |
| Source baseline | onedayonemasterpiece/goal-memory-mcp main at daf3fd826ab66dae6045ae3f0f0a50411fab6357 |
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

The field is named `artifact_flow` in the versioned Task brief/revision payload. It is not a new database entity or relational table. Its final storage encoding follows the existing Task revision/persistence design owned by GM-0208; do not make a separate schema migration or registry solely for this feature.

### 4.1 Applicability

The Task author may include one of these explicit declarations once the Task's scope is sufficiently understood:

- `applicability: "applicable"` with one or more material `produces` and/or `consumes` declarations.
- `applicability: "not_applicable"` with a short reason explaining why no material cross-Task boundary exists.

Omitting `artifact_flow` in an early coarse plan means the boundary has not yet been assessed; it does **not** prove that no boundary exists. A material unresolved boundary is represented by a specific UNKNOWN finding in the existing Task/Goal review output, with source, impact, responsible owner and the cheapest distinguishing probe. Do not invent a Task status such as `provisional`, `artifact_waiting` or `flow_ready`.

### 4.2 Producer output declaration

Each entry in `produces` describes an intended contract, not an artifact instance:

| Field | Requirement |
|---|---|
| `output_key` | Stable key unique within the exact producing Task revision |
| `artifact_kind` | Typed category, e.g. file, dataset, API/schema, event, migration or operational result |
| `format` / `media_type` | Concrete format when meaningful; not a prose-only type such as “document” if a stricter format is known |
| `contract_ref` | Exact schema/interface/source ref and revision where one exists; otherwise a concise inline contract description |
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

### 4.4 Compact example

```json
{
  "artifact_flow": {
    "applicability": "applicable",
    "produces": [{
      "output_key": "search-api",
      "artifact_kind": "api_schema",
      "format": "openapi",
      "media_type": "application/vnd.oai.openapi+json",
      "contract_ref": {
        "source": "docs/contracts/search-api.openapi.json",
        "revision": "sha256:<planned-schema-digest>"
      },
      "version": "1.0",
      "availability_boundary": "accepted-task-checkpoint",
      "producer_validation": ["schema-validation", "generated-client-smoke"]
    }],
    "consumes": [{
      "input_key": "search-contract",
      "source": {
        "kind": "task_output",
        "task_id": "GM-0572",
        "task_revision": 1,
        "output_key": "search-api"
      },
      "requiredness": "required",
      "accepted_contract": {
        "format": "openapi",
        "version_range": ">=1.0,<2.0"
      },
      "compatibility_rule": "consumer contract test against the pinned producer schema",
      "consumer_validation": "tests/contracts/test_search_client.py"
    }]
  }
}
```

The example is illustrative schema shape only, not a live Task, accepted owner decision, existing tool or proven file. The literal placeholder digest is not a valid artifact receipt and must be replaced with actual source pins before any claimed product result.

## 5. Relation and readiness semantics

| Case | Canonical treatment | Blocking effect |
|---|---|---|
| Mandatory AND prerequisite | Add the existing Task DAG edge only when the producer Task must be accepted before this consumer may start | Existing all-of readiness requires every actual incoming prerequisite to be ACCEPTED |
| Selected required Task output | Consumer pins the exact producer Task revision/output; add the hard dependency if availability requires producer acceptance first | Only this consumer and its real downstream path wait |
| OR / alternative producer | Keep alternatives and their selection evidence in Goal decomposition; bind only the selected route in the current Task revision | Unselected alternatives never block and are not added as all-of edges |
| Optional input/enabler | Declare as optional; keep it outside mandatory dependencies | Does not block core work |
| Conditional input | Record condition, source, accountable owner and distinguishing probe; activate only when the condition is observed and that route is selected | Unknown condition blocks only a Task that selected it as a required precondition |
| Parallel independent Tasks | No dependency edge; each retains its own Task and artifact boundary | Both can progress independently |
| Shared producer | One canonical producer Task/output may be referenced by multiple consumers | Only consumers that require that output are gated |
| Cross-Goal support | Reuse the existing revision-scoped supporting-Goal link | It is neither an ACL grant nor an implicit DAG edge |
| Missing/stale required artifact | Report the exact source/revision as UNKNOWN or unavailable; preserve the existing Task lifecycle reason/next action | Affected consumer path only; no false empty result or global freeze |

An artifact relation is **not** automatically a dependency. A required artifact whose production/acceptance is a genuine precondition must also be represented by the existing DAG. Optional and unselected alternative outputs remain out of `depends_on`. Never alter all-of DAG semantics to express OR, optionality, or a candidate route.

Task status and readiness remain exactly as defined by GM-0105/GM-0551. A Task with an unresolved required input cannot be represented as executable-ready merely because its unrelated DAG predecessors are accepted; use its existing OPEN/nonterminal reason and next action. Do not create a new state machine. An unrelated UNKNOWN or a missing output on an unselected route does not suppress independent READY work.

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

| Existing surface/owner | Required extension or preserved boundary |
|---|---|
| GM-0208 Task persistence | Persist the optional artifact_flow object as part of the existing immutable Task revision; no separate relation/entity table |
| GM-0402 Task get/create/revise/closeout | Validate the bounded field, applicability/reason, exact Task/Component/source refs, revision fencing and required consumer validator; retain normal closeout/disposition |
| GM-0401 goal.review | Compose outcome coverage, selected route, hard DAG and derived artifact flow as separately labelled linked views under one authorized source snapshot; expose path-scoped UNKNOWNs |
| GM-0413 task.next | For the selected Task only, expose required inputs and nearest actual dependency/availability boundary; keep selection and readiness based on the canonical all-of DAG |
| GM-0530 decomposition | Continue to own outcome-first planning, milestone applicability and OR/candidate-route selection; no second milestone record |
| GM-0531 Component Catalog | Reuse exact Component revisions/manifests for reusable interfaces; do not promote one-off Task artifacts to Components |
| GM-0105 / GM-0551 lifecycle | Preserve existing Task states, all-of dependency semantics, attempt/checkpoint/closeout and non-blocking independent branches |
| GM-0501 / GM-0507 | Add synthetic contract, authorization and regression tests at the existing adapter/tool boundaries |
| GM-0505 / GM-0518 | Prove recurring continuity and real end-to-end producer→consumer evidence/readback at their existing target acceptance boundaries |

No separate artifact.flow tool, graph API, producer/consumer service, artifact registry, relation table, scheduler, queue, worker, lease, event channel or background completeness scan is introduced. If a later consumer cannot be supported by these existing read projections, it must demonstrate a concrete missing requirement before a new API is proposed.

The current src/goal_memory_mcp/runtime.py source registers only goal.bootstrap. The Goal/Task/Component handlers and read projections in this crosswalk are not implemented or live merely because this document defines their contract. Implementation must compose into the existing application/runtime after its current prerequisites; DevCoveer is not a production dependency.

## 11. Implementation and migration sequence

1. After this architecture is accepted, extend the existing Task revision payload/validation owned by GM-0208/GM-0402 with the optional field and compatibility-preserving defaults. Keep old Task revisions readable without synthetic values.
2. Extend the existing Task packet authoring template with the conditional assessment rule, concise not-applicable example, and output/input contract fields. Do not require the field for unrelated Tasks.
3. Extend goal.review and task.next projections in their existing owners to expose the linked views and selected Task input requirements. No new public tool is created.
4. Add fake-backed unit/contract/security tests for schema bounds, exact revision pins, no false dependencies, optional/conditional branches, stale sources, consumer validation, idempotent replay and path-scoped UNKNOWNs. Label fixtures synthetic.
5. Run existing fast local gates and regressions. Real PostgreSQL, permissions, target runtime, external provider, backup/restore, performance and deployment remain separate live gates under their existing owners. A synthetic Task or artifact fixture cannot satisfy those gates.

This feature is optional and non-blocking to existing P0 implementation. It must not be added as a prerequisite to the Goal's critical path unless a real owner criterion is shown to depend on this capability.

## 12. Worked cases

### 12.1 Simple Goal; no boundary

One Task produces a standalone export for one consumer and no separate Task needs to consume its schema/interface. The Task states artifact_flow.applicability = not_applicable with a brief reason; its normal output is pinned in the existing checkpoint and its Goal criterion maps directly to that Task. No milestone or boundary is invented.

### 12.2 Required migration-to-adapter handoff

A migration Task produces a versioned database contract and a downstream adapter Task consumes it. The producer revision declares the migration/schema output and producer validation. The adapter revision pins the exact producer Task revision/output key, declares its accepted schema/version and names a consumer-side contract test. Because the adapter cannot safely start before the migration result is accepted, the existing Task DAG contains one real producer→consumer prerequisite edge. Producer closeout alone does not accept the adapter; the adapter must read the exact checkpoint artifact and pass its own validation. A change to the producer contract invalidates only the adapter path that uses that pin.

### 12.3 Alternative providers without false all-of blocking

A consumer could use Provider A or Provider B. Both remain candidate routes in the Goal decomposition with selection conditions; neither is added as a dependency while unselected. Once Provider A is selected and required before consumer execution, the consumer binds to A's exact Task revision/output and the DAG adds only A as the actual prerequisite. Provider B remains a visible alternative, not a blocker. If A is falsified, update the Goal/dependent Task revision and select B using existing revision and dependency mutations.

### 12.4 Reusable Component output

A Task consumes an output from a reusable Component. It references the exact Component revision and manifest output contract; it does not copy the Component contract into a new artifact catalog. Its existing Task checkpoint pins the component/invocation or output reference and consumer validation. Component evidence levels remain the existing Component evidence ladder.

## 13. Verification and acceptance matrix

| ID | Check | Required evidence |
|---|---|---|
| D1 | Existing authority separation | Review confirms Goal decomposition, Task DAG, Component manifest and Task evidence remain distinct and linked only by exact refs |
| D2 | Optionality/backward compatibility | Existing Task revisions without the field remain valid; small/standalone Task can be not_applicable with reason |
| D3 | Producer/consumer contract | Exact Task revision/output key, artifact kind/format/schema/version, consumer acceptance range/rule and consumer validator are defined |
| D4 | Required vs optional/conditional | Only selected required inputs can add a real all-of dependency; alternatives/optional/parallel paths do not block |
| D5 | Artifact/evidence identity | Planned contract does not fabricate an artifact instance; producer checkpoint and consumer checkpoint pin the same exact ref |
| D6 | Progressive planning and UNKNOWN | Coarse/partial paths remain visible; unresolved material boundary includes impact/owner/probe; no global completeness gate |
| D7 | Authority/security | Exact membership and source authorization; untrusted contract content; no credential storage or authority escalation |
| D8 | Revision and recovery | Immutable producer/consumer pins, targeted invalidation, existing idempotency/reconciliation and preserved accepted history |
| D9 | Minimal integration | No new public tool, graph, relation table, artifact store, scheduler, queue, worker or lease; implementation map matches existing owners |
| D10 | Worked cases | Simple no-boundary, required AND producer/consumer, alternative OR providers and reusable Component output are covered |

This document is design-only. There is no code test because no code/schema changed. Its acceptance requires full canonical readback and independent architecture review, plus a precise linked implementation task only after the design is accepted. No local or live PostgreSQL, Kaggle, BGE, provider, runtime, deployment, backup/restore or ChatGPT MCP connection result is claimed.

## 14. Simplicity audit

| Candidate | Existing mechanism checked | Decision |
|---|---|---|
| Optional Task-revision artifact_flow declaration | Task revisions already own purpose, inputs, outputs, acceptance and evidence links; one small gap exists for typed cross-Task compatibility | Keep only for material boundaries |
| Second artifact registry / relation table | Task revisions, checkpoint refs and Component manifests already own producer/consumer facts | Reject |
| Universal graph or replacement DAG | Goal decomposition and the one all-of Task DAG answer distinct questions | Reject |
| New OR-edge semantics in depends_on | Existing DAG explicitly uses all-of readiness; alternatives belong in Goal decomposition until selected | Reject |
| New artifact.flow MCP tool | Existing goal.review, Task read/next/context and checkpoint views can compose the derived projection | Reject |
| Global contract-completeness gate | Independent Tasks and unselected routes must continue | Reject |
| New scheduler, queue, worker, lease or background scanner | Existing recurring Goal lane and normal Task lifecycle already execute reviews | Reject |

The only retained addition is optional, revision-scoped Task metadata plus its existing read/validation projection. It adds no new execution mechanism or source of truth. If implementation cannot fit within the existing Task revision and read surfaces, stop and produce a concrete gap analysis before broadening the architecture.

## 15. Source pins and precedence

All sources below were fetched from canonical main for the current review window. Blob hashes are exact file identities.

| Source | Blob SHA | Use |
|---|---|---|
| Master architecture docs/goal-memory-coordination-mcp-2026-12-27.md | dd0b671a4e897ac5ca6e1da366a28785027b5e0f | Owner requirements §10.6/§10.7, Goal/outcome/criterion authority, simplicity and execution boundaries |
| GM-0562 analysis docs/research/progressive-outcome-flow-and-artifact-contract-planning-analysis.md | 23a968cda02aa36f74c861e6b7b643367ed254da | Distinct linked views, explicit producer/consumer boundary gap, progressive planning and no-global-gate evidence |
| GM-0530 docs/design/goal-milestone-and-run-coverage-contract.md | bbb88ab72521f9357d95dcb447f42329a2b048ab | Outcome-first decomposition, milestone applicability, OR alternatives, shared/parallel branches and targeted replanning |
| GM-0105 docs/design/task-lifecycle-contract.md | 95b0331927b61efd01898751953bbad8ed2b2e3b | Immutable Task revisions, one project-wide all-of DAG, readiness, checkpoint and closeout |
| GM-0531 docs/design/component-discovery-and-solution-reuse-contract.md | 4740a7a07fca6ce3de849ca6ba3215404433e99e | Versioned reusable Component contracts/manifests, compatibility and evidence ladder |
| GM-0551 docs/design/closed-loop-goal-execution-contract.md | a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | Non-blocking Task execution, source-grounded review and exact lifecycle evidence |
| GM-0553 docs/research/role-vs-task-action-selection-analysis.md | ab9e7b1e16225d0def3bea058dc48032e8cf1362 | Action selection and preserving independent prerequisite paths |
| GM-0556 docs/research/recurring-gap-analysis-and-outcome-traceability-audit.md | 65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1 | Goal→criterion→Task→root→evidence trace, source freshness and UNKNOWN |
| Task packet template docs/TASK_PACKET_TEMPLATE.md | bcacae4f1fb9eaf2a25fb28975a943926ef987e6 | Current authoring fields and missing consumer/compatibility prompt |
| Runtime src/goal_memory_mcp/runtime.py | 0468698095d2ee5ffc23864b26e73461c5c6bc4b | Current fixed tool allowlist contains only goal.bootstrap; design is not live |

Owner-approved requirements, architecture and security precedence supersede this derived planning contract. Earlier accepted decisions and artifact evidence remain immutable. A future Task implementation must fit the current canonical Goal Memory repository and its fixed typed runtime; it cannot create new permissions or external side effects from contract text.

## 16. Closeout boundary

- **Architecture result:** positive, optional Task-revision artifact boundary; preserve existing Goal/Task/Component/evidence authorities and derive linked views.
- **No-change decisions:** reject a second graph/store/registry, any new public API, OR edges in the all-of DAG, mandatory boundary metadata for every Task, and any global completeness gate.
- **Implementation:** not started. The P1 follow-up will be created and linked only after independent architecture acceptance. It will remain non-blocking to P0 work.
- **Code test:** NOT APPLICABLE; no executable code, migration or schema changed.
- **Synthetic/live boundary:** no fake is presented as real; no PG/Kaggle/provider/deployment/restore/live MCP acceptance is claimed.
- **Owner action:** ChatGPT's final MCP connection remains a manual owner action and is not a blocker for this design or independent engineering.

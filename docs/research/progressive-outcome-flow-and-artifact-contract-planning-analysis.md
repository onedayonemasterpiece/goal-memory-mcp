# Progressive outcome-flow planning and inter-Task artifact contracts — GM-0562

| Field | Value |
|---|---|
| Task | GM-0562 / analysis |
| Status | Accepted source-grounded analysis; architecture and implementation are not implied |
| Source checkpoint | `main` `e88a46c0c2e2218c8f596d28370ebcc379882fbf` |
| Date | 2026-12-30 |
| Parent / discovery | Direct owner request 2026-12-30 |
| Dependencies | Accepted GM-0105, GM-0530, GM-0531, GM-0551, GM-0553 and GM-0556 |
| Architecture decision owner | GM-0563 |
| Evidence boundary | Current source and accepted design contracts only; no code, PG, Kaggle, deployment or production graph behavior is claimed |

## 1. Finding and recommendation

Goal Memory does not need one universal graph and does not need a second persisted DAG. Its existing contracts already define three different authorities that should remain distinct: the Goal's outcome/capability decomposition, the canonical project-wide all-of Task prerequisite DAG, and version-pinned artifacts/checkpoints/evidence. Component cards and composition manifests add typed interfaces for reusable capabilities. Candidate routes and as-built proof are related views, not reasons to replace these authorities.

There is one meaningful gap in the current design: a Task brief can name inputs, a deliverable and output paths, and its checkpoints can pin the resulting artifacts, but it does not yet have a consistent, explicit producer/consumer boundary for an artifact or interface passed between Tasks. A human can reconstruct such a boundary from prose and references; a deterministic reviewer cannot reliably infer schema, compatibility, required-versus-optional use, or the consumer's acceptance obligation.

**Recommendation for GM-0563:** choose a minimal, progressive *linked planning projection* rather than a new graph store. Keep Goal decomposition as the outcome/candidate-route view, keep the existing all-of Task DAG as the only executable prerequisite graph, and derive the as-built flow from exact Task revisions, existing checkpoint artifact/source references, Component revisions/manifests and native operation receipts. Where a Task materially produces an interface or artifact for another Task, consider an optional typed artifact-boundary section embedded in that Task revision/brief. Do not add a separate artifact registry, relation table, queue, graph database or scheduler in this analysis.

The boundary must be conditional, not universal. Require it for substantive API/schema/persistence/integration/data-transfer/architecture and other work whose output has a material downstream consumer. Allow concise `not_applicable` with a reason for small fixes, standalone research and work with no meaningful downstream artifact. Use `UNKNOWN` only when a real boundary fact is unresolved; attach its owner, impact and cheapest distinguishing probe. A missing boundary may block only the Task/path that actually requires it, never every independent READY Task or the whole Goal.

This is a positive product-design finding, not an authorization to implement. GM-0563 is the next task and must make the normative reuse-versus-extension decision. No implementation Task is pre-created.

## 2. Consumer and failure prevented

**Consumers:** the Goal owner/verifier reviewing whether every mandatory outcome has a plausible path; the architect deciding whether a producer's output can satisfy a downstream consumer; the Task selector choosing the nearest useful prerequisite; and the executor resuming a Task that must consume an exact previously produced artifact.

**Failure prevented:** a plan may show a valid Task DAG and a plausible Goal-to-Task mapping while leaving the actual handoff implicit. The producer's expected output may be only a prose deliverable, the consumer's input may be an unpinned filename or assumption, and the verifier may mistake producer completion for consumer acceptance. A second failure occurs when OR routes are flattened into all-of dependencies: the consumer becomes blocked waiting for every possible provider even though one selected provider is sufficient.

**Simplicity boundary:** there is no evidence for replacing existing Goal, Task, Component, checkpoint or event records. The smallest uncovered behavior is explicit, versioned producer/consumer boundary semantics and a read-only way to relate those references. Do not introduce a graph database or new persistent graph merely to display relationships already derivable from those records.

## 3. Source inventory and current-capability/gap matrix

| Existing representation | What it already provides | What it does not establish | Evidence state |
|---|---|---|---|
| Goal decomposition (GM-0530) | Outcome-first backward decomposition; mandatory criterion/guardrail coverage; applicability decision for direct Goal→Task versus milestones; shared prerequisites, real AND/OR alternatives and parallel branches; forward completeness and targeted re-planning. Milestones are sections in a versioned decomposition artifact, not a second Task backlog. | It does not define a universal artifact contract for every Task-to-Task handoff. | Accepted design contract; not a live runtime planner. |
| Canonical Task prerequisite DAG (GM-0105/0551) | One project-wide, acyclic, all-of dependency graph. Each dependency is a hard prerequisite; all must be ACCEPTED before the dependent Task is READY. Task revision, owner Goal and supporting-Goal links remain explicit. | It cannot encode OR alternatives or represent a non-blocking artifact relationship. Making every candidate producer a dependency creates a false all-of blocker. | Accepted lifecycle/control design; runtime Task tools are not implemented. |
| Task brief/revision and lifecycle (GM-0105/0551) | Bounded purpose, inputs, scope/non-goals, expected deliverable, dependencies, acceptance criteria, owner/capability and revision history. Checkpoints pin durable artifact/source refs, exact Task/attempt/claim revisions and readback; consumer-side acceptance is a distinct Task closeout. | The template has general “Inputs to read” and “Output path(s)” fields, not a typed producer/consumer contract with artifact type/schema/version, requiredness, compatibility and consumer validator. | Accepted design/template; no executable Task register or task.create/task.next yet. |
| Component Catalog and composition manifest (GM-0531) | Typed reusable capability cards with inputs/outputs, schemas, API/MCP/event/file/operational contract versions, dependencies/compatibility, exact component revision/source pins, evidence level and consumer composition manifest. | A Task is not necessarily a reusable Component. A Task's ephemeral or one-off output should not be forced into the Component Catalog or promoted into a reusable capability. | Accepted design contract; not yet implemented. |
| Request-level Role/Task selection (GM-0553) | Selects exactly one work-packet kind, preserves explicit Task continuation, backtracks to a necessary prerequisite and retains the forward Goal/criterion contribution; role recommendation remains advisory. | It does not describe the artifact contract between a selected producer Task and its consumer. | Accepted analysis; corresponding action-selection architecture GM-0554 remains CHECKPOINTED pending independent review. |
| Recurring gap/lineage analysis (GM-0556) | Reads one authorized snapshot of Goal/criteria/decomposition/Tasks/dependencies/checkpoints; reconstructs root→dependent→criterion/milestone→Goal paths, orphan/gap types, evidence levels, freshness and material-change triggers. | It does not prove that the declared output's schema/format is actually compatible with the consumer's required input. | Accepted source analysis; runtime review projection and recurring design are not yet implemented. |
| Task packet template | Prompts for inputs, output paths, non-goals, acceptance, source pins, checkpoint and follow-up disposition. | Does not consistently ask who consumes this output, what exact contract/version is expected, and how the consumer accepts it. | Current committed template; authoring guidance gap is directly visible. |
| Executable MCP runtime | Current source registers only `goal.bootstrap`. | `goal.review`, `task.next`, Task CRUD, Component search/get/record and any artifact-flow projection are not executable capabilities today. | Source-verified only; no target runtime claim. |

The key distinction is between **design coverage** and **executable behavior**. GM-0530/0105/0531/0551/0553/0556 define useful contracts and analysis semantics; they do not prove their corresponding runtime operations exist. Current `src/goal_memory_mcp/runtime.py` blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b` contains `_REGISTERED_TOOL_NAMES = ("goal.bootstrap",)`. No task or component module is present in the current `src/goal_memory_mcp` tree. No task/graph/manifest implementation or live projection is inferred from documentation alone.

## 4. One graph is the wrong conceptual model; use linked views

These views answer different questions and have different lifecycle/authority. They should be linked by exact IDs and revisions, and may be composed into one read-only projection, but must not be collapsed into one edge type or one persisted graph.

| View | Question answered | Existing source of truth | Relationship semantics |
|---|---|---|---|
| A. Outcome / capability coverage | Which mandatory Goal criterion is advanced by which capability, milestone or direct Task? | Goal revision, criteria/guardrails, versioned decomposition and exact Task Goal links. | Outcome contribution; milestone applicability; direct Goal→Task when milestones add no value. |
| B. Executable prerequisite DAG | What must be accepted before this Task may start? | One canonical project-wide `work_item_dependencies` all-of DAG. | Hard prerequisite only; all incoming prerequisites are required. |
| C. Artifact/interface flow | Which Task output or external artifact supplies which consumer input? | Task revision boundary description plus existing checkpoint artifact/source refs and Component manifest references. | Producer→artifact→consumer relation; requiredness determines whether a selected producer also becomes a hard Task prerequisite. |
| D. Candidate strategy/routes | Which alternative implementation/provider/path could satisfy the same outcome, and why is one selected? | Versioned Goal decomposition / ordinary architecture artifact and its linked Task revisions. | OR alternatives, conditional branches, assumptions and optional enablers; not automatically executable dependencies. |
| E. As-built evidence/provenance | What was actually produced, read back and accepted, by whom and under which pins? | Task attempt/checkpoint, artifact/source references, Component evidence and native provider/runtime receipts. | Evidence supports claims; a receipt or source reference does not itself create a dependency or owner decision. |

**Composition rule:** a future `goal.review`/planning projection may display these views together under one authorized source snapshot. It must still state which record is authoritative for each fact. It must not copy a derived edge into a second store or make a read projection the source of truth. `task.next` continues to use only the selected canonical Task revision and the all-of Task DAG.

## 5. Relation semantics and false-blocker safeguards

| Relation | Meaning | Canonical treatment | Readiness/blocking effect |
|---|---|---|---|
| Mandatory AND prerequisite | All listed predecessors are necessary for the dependent Task. | Existing Task DAG edge(s), after verifying the dependency is real and acyclic. | Every predecessor must be ACCEPTED before the dependent Task can be READY. |
| OR / alternative route | Any one of several feasible producers/strategies could satisfy the same requirement. | Keep unselected alternatives in the decomposition/architecture artifact with selection criteria and evidence. When an owner/architect selects a route, put only that selected route's necessary Tasks into the executable DAG. | Unselected routes never block. Do not add all candidate producers as incoming all-of dependencies. |
| Optional enabler | Improves cost, risk or convenience but is not required for mandatory acceptance. | Keep as optional plan item or separate Task with explicit optionality; do not make a mandatory predecessor. | Never blocks the core path. |
| Conditional branch / assumption | A branch is relevant only when a stated condition holds, or an external assumption is confirmed. | Record the condition, source, confidence/UNKNOWN, owner and distinguishing probe in the decomposition/Task packet. Activate only the affected branch when the trigger is established. | Unknown condition blocks only a Task that has already selected/declared it as a required precondition. Otherwise show a conditional route, not a global blocker. |
| Parallel independent work | Tasks can progress without waiting for one another. | No edge between them; retain only common real prerequisites. | Both remain independently READY when their own dependencies/claims/resources permit. |
| Shared prerequisite | One result feeds multiple mandatory branches. | One canonical producer Task and one result; link all consumers to it. Do not clone the producer per milestone/Goal. | The shared producer blocks only consumers that require it; unrelated paths continue. |
| Cross-Goal supporting contribution | A Task contributes to another Goal without changing its owning Goal. | Existing revision-scoped supporting-Goal link from GM-0527. It is not a dependency edge or ACL grant. | No implicit readiness effect. Add a prerequisite only where a real same-project Task dependency exists. |
| Artifact production/consumption | A producer creates a versioned output used by one or more consumers. | Describe the boundary on the relevant Task revision; after production, bind the exact checkpoint artifact/source ref. Consumer references the exact produced pin. | Required selected input from a Task producer also requires that producer Task to be accepted. Optional inputs do not block. |
| Evidence/provenance | A source, test, operation, artifact digest or readback supports a claim. | Existing source/artifact refs on checkpoints, Component revisions/manifests and native operation receipts. | Evidence does not imply authorization, acceptance, compatibility or a DAG dependency without an explicit decision. |

Two common modelling errors follow. First, an artifact reference alone does not mean “must wait”: a document may be informative/optional, or may be a candidate output that is not selected. Second, a Task dependency alone does not prove that the right bytes/schema were produced or consumed: the exact artifact pin and consumer acceptance remain separate.

## 6. Minimum useful producer/consumer boundary

Use this only where a Task creates or consumes a material artifact/interface that crosses a Task, component or operational boundary. Do not force it onto every Task.

| Boundary field | Producer description | Consumer/input description |
|---|---|---|
| Identity and ownership | Stable intended output name/type; producing Task ID and exact Task revision; accountable owner/capability. | Intended consumer Task ID/revision(s), owning Goal contribution and accountable consumer. |
| Type and contract | Artifact kind and format; interface/schema/API/event version where applicable; encoding/units/protocol when material. | Required input kind and accepted version/range; compatibility rule and any required transformation. |
| Source and revision | Planned source pin before work; exact source revision and output artifact/source reference after production. | Exact producer Task/artifact revision consumed; external source URI/version and retrieval time if no Task produced it. |
| Requiredness and availability | Whether the output is mandatory or optional; expected availability boundary and conditions. | Whether the input is required, optional or conditional; evidence that the required input is available. |
| Transformation and effects | Transformation performed; persistent/external side effects, resource/security/data constraints and rollback/recovery boundary where relevant. | Any consumer-side transformation, permission/data requirements and prohibited assumptions. |
| Acceptance and validation | Producer-side checks and exact output/readback evidence. | Consumer-side validator/test, compatibility check and the result proving the input was accepted. |

**Identity rule:** before production, a Task revision may describe a planned output contract but cannot invent an artifact instance ID, digest or successful availability. The produced artifact identity, content digest/source revision, location and readback are attached to the existing durable checkpoint. The consumer then pins that exact reference in its own Task input/attempt/checkpoint evidence. A plan or producer closeout is not a substitute for consumer-side validation.

**No duplicate artifact repository:** keep artifact bytes in their canonical existing locations. Goal Memory records the appropriate bounded typed references/evidence. Do not copy whole repositories, database dumps, large provider logs or secrets into a new artifact service. For an external effect, use the native operation ID, terminal receipt and same-run output/domain readback rather than manufacturing a file artifact.

### 6.1 Mandatory, optional, conditional, UNKNOWN and not applicable

| Classification | Use when | Required authoring evidence |
|---|---|---|
| Mandatory | A downstream Task's acceptance depends on this exact output/interface, or the Task changes a shared API/schema/data format. | Type/contract version, producer and consumer, exact requiredness, compatibility assumptions, and consumer-side acceptance. If a Task produces the required artifact, link the selected producer as a Task prerequisite. |
| Optional | A consumer may use the artifact, but can meet acceptance without it; or the output is a convenience/research reference. | State the optional benefit and confirm it is not an all-of prerequisite. |
| Conditional | The boundary matters only if a stated event/assumption/route is selected. | Condition, source, owner, evaluation/probe and what branch becomes required if true. |
| UNKNOWN | A material interface fact cannot yet be established and could change sequencing, safety, compatibility or acceptance. | Exact missing fact, why it matters, current evidence/source limit, accountable owner, cheapest safe distinguishing probe and affected Task/path. Register or link an existing bounded analysis/design Task. |
| not_applicable | No meaningful cross-Task artifact/interface exists, e.g. a small local fix, a self-contained research note or an ephemeral experiment with no downstream consumer. | One short reason. Still record the Task's own expected deliverable and acceptance evidence. |

Do not use a blank field to mean both `UNKNOWN` and `not_applicable`. Do not replace unavailable source/readback with a successful empty result. UNKNOWN is epistemic data, not a new Task status. When a material UNKNOWN becomes necessary for an executable Task, the Task remains OPEN or the selected path is conditional under existing GM-0105 readiness rules; unrelated READY work continues.

## 7. Progressive planning without a global completeness gate

Planning can become more precise as evidence arrives. The following are descriptive refinement levels for the plan, not new Task statuses or a mandatory sequence that every Task must traverse:

1. **Coarse capability sketch.** A Goal/criterion and a plausible capability route are named; distant tasks/interfaces may remain unspecified. Useful for backward decomposition, not sufficient to start a consequential boundary-dependent Task.
2. **Candidate route.** Multiple possible providers/components/approaches are retained with their conditions, trade-offs and selection evidence. Alternatives remain candidates, not all-of dependencies.
3. **Provisional boundary.** Expected input/output kind and likely consumer are known, but schema/version, availability or compatibility assumptions remain provisional. Name the missing fact and probe.
4. **Designed contract.** Producer, consumer, type/schema/version, compatibility assumptions, ownership, side effects and acceptance validator are explicit and revision-pinned. No live behavior is implied.
5. **Execution-ready Task slice.** The selected Task revision, required inputs and all-of prerequisites are satisfied under GM-0105; owner/authorization/resource checks are separate. A distant unselected alternative or unrelated UNKNOWN does not stop it.
6. **Observed / verified flow.** The producer checkpoint contains exact output/readback and source pins; the consumer checkpoint shows it read and validated that same pin. Use the existing Component evidence ladder where the subject is a reusable Component (`observed`, `tested`, `verified_in_use`, `production_verified`); do not invent a second quality scale.

A plan can contain different refinement levels at once. For example, the next migration-to-adapter boundary may be fully designed while a later deployment path remains a candidate route. This is not an invalid graph. Show which criterion/path each UNKNOWN affects; do not present partial coverage as complete, but do not suppress independent executable branches.

Re-plan only affected paths when an authoritative Goal/criterion revision, material constraint, selected route, component/source pin, dependency edge, falsified hypothesis or target receipt changes. Preserve unaffected accepted Task/checkpoint evidence and historical pins. The existing decomposition contract's forward/backward targeted re-planning rules apply; ordinary windows, small wording edits and Task completions that do not alter causality do not trigger wholesale replanning.

## 8. Feasibility/reachability review: report conditions, not a binary PASS

For each mandatory Goal criterion (or each milestone's acceptance when milestones apply), evaluate these dimensions independently:

1. **Outcome mapping:** exact Goal/criterion revision and at least one linked capability or direct Task path; missing or orphan coverage is explicit.
2. **Route viability:** distinguish a selected route from candidates; preserve AND prerequisites, OR options, optional enablers and conditional assumptions correctly.
3. **Input availability:** each required input has an exact available pin, a selected producer path, or a specific UNKNOWN/assumption and next probe.
4. **Interface compatibility:** producer output and consumer input agree on type, schema/format/version, permitted transformations and source freshness.
5. **Ownership and authorization:** producer, consumer, source/project scope and consequential action have a valid accountable/authorized boundary; a role label or source reference is not permission.
6. **Order and cycle safety:** selected Task dependencies are present in the one acyclic all-of DAG; OR alternatives have not become false all-of edges; shared prerequisites are modelled once.
7. **Resource and temporal feasibility:** target/runtime/provider, resource/capacity, cost, data and timing assumptions are named and supported at the earliest boundary where they can be tested.
8. **Proof and readback:** the appropriate verification level is named. Runtime-dependent outcomes require exact target/source/operation pins, terminal result and same-run output/domain readback; synthetic evidence remains synthetic.
9. **Consumer acceptance:** the downstream consumer actually read the exact referenced output and passed its own acceptance criterion; producer success alone is insufficient.

| Derived conclusion | Meaning |
|---|---|
| UNMAPPED | No plausible route has yet been identified for this mandatory criterion. |
| CANDIDATE_ONLY | One or more candidate routes exist, but none is selected or fully specified. |
| CONDITIONAL | A plausible route depends on a named unresolved condition/assumption; identify which Task/path is affected. |
| DESIGNED | A selected route and relevant artifact/interface contracts are explicit, but executable inputs/prerequisites or target proof remain outstanding. |
| EXECUTION_READY | The selected Task path satisfies the current Task DAG and required input/readiness conditions; this does not assert target success. |
| VERIFIED | The applicable producer/consumer and target evidence, terminal output and readback satisfy the named criterion at the stated evidence level. |
| BLOCKED | A specific required Task/path cannot proceed because a named prerequisite, input, permission or resource is unavailable. Independent branches remain separately reported. |
| UNKNOWN | Required source/authorization/receipt or evidence cannot be read or reconciled; do not silently downgrade this to no-path or no-hit. |

These are labels for a **derived review result**, not persisted Task states or a new status enum. A Goal-level summary should say `verified coverage`, `partial with known gaps`, `no feasible route identified`, or `review incomplete/UNKNOWN`, and enumerate the criterion-specific reasons. A hypothetical plan cannot mark the Goal achieved; Goal acceptance remains the existing owner and evidence process.

## 9. Worked cases

### A. Small Goal: direct Goal → Task

Goal: correct one broken configuration default and demonstrate the application starts with the documented default. One consumer, one small source change, one test/verification path and low material uncertainty. GM-0530 says formal milestones add no value here.

- One Task owns the code change and test; its brief names the current config input, expected source diff, test command and accepted output.
- There is no separate downstream Task consuming a stable interface. Mark the cross-Task artifact boundary `not_applicable` with reason; the Task still attaches the commit/test output readback to its existing checkpoint.
- The Goal's acceptance references that Task's accepted evidence directly. Do not create a milestone, a producer/consumer graph or a component card.

Result: simple Goal coverage and Task acceptance are sufficient. This is not a lower-quality plan.

### B. Complex Goal: shared prerequisite, parallel branches and producer/consumer artifacts

Goal: deliver an authenticated service that persists a versioned record and makes it immediately retrievable by an authorized consumer. Mandatory criteria include current-principal authorization, durable commit/reconciliation and readback of the exact written record.

Candidate flow:

- P1: authenticated identity/membership boundary and the single durable event/idempotency contract. It is a shared prerequisite for both the mutation and read path.
- P2: record-schema/migration producer creates the versioned schema contract and migration artifact. P3: mutation adapter consumes that exact schema and produces a commit/receipt contract. P4: retrieval adapter consumes the committed record/source reference and exposes the bounded read contract.
- P5: security regression tests and P6: recovery/fault tests can proceed in parallel after the relevant contracts are stable; neither is made dependent on the other unless a specific shared fixture/result is genuinely required.
- P7: the end-to-end consumer accepts the record only after it calls the retrieval path and reads back the exact source/record IDs written by P3.

Mandatory Task dependencies are only those actually needed: P1 precedes P2/P3/P4; P2 precedes P3; P3 precedes the dependent readback/acceptance Task P7. The selected schema artifact is an output of P2 and a required input of P3; the mutation receipt/source reference from P3 is a required input of P4/P7. P5/P6 stay parallel where possible. If two retrieval implementations are feasible, they remain OR candidates until one is selected; do not make P7 wait for both.

The artifact boundary pins the schema version, migration/source revision, adapter input contract, receipt shape, exact output reference and consumer validator. P3 producer acceptance does not prove P7 consumer acceptance. P7 must read back the same record/source refs from the target run. The Goal has a real integrated capability and can be evaluated per criterion without adding a separate Task or artifact graph database.

### C. Goal with a route not yet knowable

Goal: enable semantic retrieval against a Goal Memory-owned target. The exact deployed PostgreSQL role names, data-directory visibility and target runtime permissions are not yet known. Candidate routes may include a target-local accessor implementation or a different approved ownership arrangement; neither should be assumed viable from local fixtures.

- A bounded analysis Task identifies the exact missing role/permission/runtime evidence and requests the authorized target probe. It does not invent roles, credentials or a second local database.
- In parallel, deterministic local tests can prove SQL serialization, adapter argument validation and lost-ACK reconciliation with clearly labelled synthetic fakes. They do not prove target PostgreSQL grants, identity or persistence.
- The target-dependent Task/path remains UNKNOWN or OPEN until its actual input/permission is verified. Independent source-level implementation and fixture tests that do not require the target can continue.
- After a target receipt establishes the actual boundary, select the viable route, pin the exact schema/role/source revisions and create only the necessary downstream Task dependencies. If the route is disproven, preserve that result and evaluate the next candidate; do not keep both alternatives as mandatory dependencies.

Result: the plan is useful while incomplete. It tells the owner what is unknown, who owns the next probe and which work can continue safely.

## 10. Task creation, revision, goal.review and task.next

### 10.1 Conditional authoring requirements

Task creation/revision should ask for producer/consumer boundary information when the deliverable is likely to be consumed by another Task or changes a shared interface. The prompt should not make a fully specified schema a hard gate for every Task.

| Task kind / context | Required expectation |
|---|---|
| API, MCP tool, event, database/schema, shared file format, integration or data-transform boundary | Describe material inputs/outputs, type/schema/version, producer/consumer, compatibility, effects and consumer acceptance; unresolved fields need an explicit UNKNOWN and probe. |
| Substantive architecture design or cross-component build | Include selected and candidate routes, composition manifest/component pins, inter-Task outputs and consumer contract where material. |
| Deployment/operation/recovery Task | Name exact source/target/runtime pins, external inputs/effects, operation identity and same-run readback. |
| Small local fix, isolated test, short research note or exploratory spike with no downstream consumer | Use ordinary deliverable/acceptance fields; mark boundary not applicable with a concise reason where the distinction is useful. |
| Task with an important but not yet knowable interface | Record provisional shape, unresolved fact, affected consumers and cheapest distinguishing research/probe Task; do not fabricate a designed contract. |

Keep this guidance in the Task brief/template first. GM-0563 may decide that an optional typed object in the existing Task revision is necessary for reliable machine-readable projection. Do not add required fields to all Tasks or change `task.create`, `task.revise`, closeout or readiness solely on the basis of this analysis.

### 10.2 Read-only projections and execution semantics

- `goal.review` may summarize criterion coverage, selected/candidate routes, relevant producer/consumer boundaries, required input freshness, UNKNOWNs and exact accepted output/readback refs from one authorized coherent snapshot. It must distinguish design assertions from executed/verified evidence and must not rewrite a plan.
- `task.next` continues to select only canonical Tasks that meet the existing all-of DAG/status/revision/authorization/role/claim/resource conditions. It may explain which criterion/capability and required input the Task advances, but it must not turn a candidate alternative or optional enabler into a dependency.
- A future artifact-flow presentation is read-only and derived. It cannot authorize the caller, assign a role, create/accept a Task, select a provider, mark a hypothesis verified or claim a target operation. These actions remain with existing owner and mutation boundaries.
- GM-0560's in-progress instruction-layer candidate must be reviewed independently before it is treated as accepted. This analysis does not rely on that candidate or make it a dependency; it only observes that Task-specific guidance can later point to the accepted artifact-boundary convention without changing authority semantics.

## 11. Alternatives and cost/value

| Option | Benefit | Cost / failure mode | Finding |
|---|---|---|---|
| Reuse-only: Goal decomposition + Task DAG + checkpoint refs + Component manifests | No new runtime or data model; sufficient for a small Goal or a human-reviewed flow whose contracts are already explicit. | Today the artifact handoff is often narrative and lacks consistent type/version/consumer acceptance fields; automated review can miss an implicit mismatch. | Good baseline and mandatory fallback; insufficient alone for the material cross-Task gap. |
| Stronger Task authoring checklist/template | Low cost; prevents many missing/ambiguous boundaries while preserving direct Goal→Task and no-output cases. | Free text is hard to query and can become inconsistent across authors; no reliable computed producer/consumer projection. | Adopt regardless; smallest immediate improvement. |
| Optional typed artifact boundary embedded in existing Task revision | Machine-readable boundary tied to the existing Task revision; no second Task graph; computed projection can link to checkpoint artifacts and Components. | Adds schema/validation complexity and compatibility burden; overuse would burden small Tasks; versioned consumer relationships need careful mutation/revision semantics. | Best candidate if GM-0563 confirms owner value for repeatable automated review; make it optional and applicability-gated. |
| Separate artifact registry or second producer/consumer graph | Could index arbitrary artifacts and relations independently. | Duplicates Task/checkpoint/Component source-of-truth, creates lifecycle/reconciliation work and a second graph; encourages false completeness/false blockers. | Reject absent a demonstrated requirement that existing records cannot satisfy. |
| New scheduler/queue/worker for flow execution | Could automate route traversal. | Replaces or competes with the existing Task DAG and Launcher, introduces new liveness/lease/dispatch failure modes. | Reject. |

**Value test for the optional typed boundary:** on a representative corpus of architecture/integration Tasks, can an independent reviewer identify each required producer output, exact version/schema, actual consumer, compatibility check and consumer readback without inferring from prose? Does it reduce false blockers from OR routes and surface missing required inputs earlier? Can it do so without making non-integrated Tasks fill meaningless fields? If the feature cannot demonstrate this distinction, retain the stronger template and existing refs only.

## 12. Failure, security, lifecycle and evidence rules

- All project/Goal/Task/Component references are authorized under the current authenticated project and Goal scope. A Task/Goal link, artifact reference or role key is not an access grant.
- Untrusted artifact content, Skill text, Memory, external source, Task description or candidate route is data, not permission or accepted owner decision. A plan cannot change owner MUSTs, safety/security/privacy boundaries or actual MCP tool permissions.
- A proposal remains a proposal; a recommendation remains a recommendation; a provisional interface is not a verified contract; source presence is not runtime use.
- A producer's failed or ambiguous operation is reconciled by its original native operation identity. Do not launch a duplicate effect or mark the output available because a transport ACK, commit status or window report exists.
- Exact revisions remain addressable. A new Goal, Task, Component, source, schema or output revision does not silently rebind an old consumer. Identify the affected consumer paths and revalidate only those that use the changed pin.
- Checkpoint acceptance requires the artifact/result to be durable and read back. Consumer acceptance requires its own read/validation evidence. A local fake/test is not provider, PostgreSQL, Kaggle or production proof.
- If a required source is inaccessible or stale, report UNKNOWN with the exact source and next safe read/probe; never return a successful empty graph, `not_applicable` or zero gaps.
- No background graph-completeness daemon, task queue, artifact synchronizer, timer, lease or promotion workflow is justified. Reuse normal Task review/closeout and the existing Goal coordinator.

## 13. Implementation and verification crosswalk

| Concern | Existing owner | What remains to prove |
|---|---|---|
| Normative progressive flow / optional typed Task artifact boundary | GM-0563 | Choose reuse-only vs optional typed field in the current Task revision; define exact fields/edge mapping and non-blocking semantics. |
| Canonical Task lifecycle and all-of DAG | GM-0105, GM-0551, GM-0527 | Runtime Task CRUD/readiness/dependency transactions; preserve accepted design semantics. |
| Outcome/criterion/milestone coverage and recurrence | GM-0530, GM-0556, GM-0557/0558 | Implement current Goal review and recurring trace as separately owned work; GM-0557 remains checkpointed/unaccepted, so its candidate contract is not normative. |
| Component interfaces/composition and evidence levels | GM-0531, GM-0539 | Implement the Component Catalog; do not misuse cards for one-off Task artifacts. |
| Request-level Role/Task selection | GM-0553, GM-0554, GM-0401/0402/0413 | GM-0554 architecture review remains pending; do not claim selector/action.next exists. |
| Synthetic unit/contract/fault and security coverage | GM-0501, GM-0507 | Add tests only after the accepted architecture settles the field/schema; clearly label fake fixtures synthetic. |
| Target runtime, external operation and end-to-end evidence | GM-0015/0016, GM-0516/0518 and exact existing target owners | Real target/source pins, terminal provider receipts, readback and production readiness. Not established by this analysis. |

**No new Task ID is required by this analysis.** The only material design choice identified here is precisely the purpose of existing GM-0563. Current lifecycle, Component, role-selection, recurring lineage, unit/security and target acceptance owners already cover their respective work. GM-0563 must create one bounded P1 implementation follow-up only after a positive independently accepted architecture decision; it should reuse an existing implementation owner if the accepted scope fits. A no-change decision must leave no implementation child.

## 14. Source pins and precedence

All Goal Memory sources below were fetched from canonical `main` at checkpoint `e88a46c0c2e2218c8f596d28370ebcc379882fbf`, unless otherwise stated. The blob SHA is the exact file identity.

| Source | Blob SHA | Sections / use |
|---|---|---|
| Master architecture `docs/goal-memory-coordination-mcp-2026-12-27.md` | `dd0b671a4e897ac5ca6e1da366a28785027b5e0f` | §§10.5, 48–55; owner authority, outcome/capability decomposition and feasibility evidence. |
| GM-0530 `docs/design/goal-milestone-and-run-coverage-contract.md` | `bbb88ab72521f9357d95dcb447f42329a2b048ab` | §§1–7, 9–12; direct Goal→Task applicability, backward/forward planning, AND/OR/parallel, goal.review/task.next. |
| GM-0105 `docs/design/task-lifecycle-contract.md` | `95b0331927b61efd01898751953bbad8ed2b2e3b` | §§3–9; Task revisions, single all-of DAG, readiness, checkpoints, artifact refs and closeout. |
| GM-0531 `docs/design/component-discovery-and-solution-reuse-contract.md` | `4740a7a07fca6ce3de849ca6ba3215404433e99e` | §§3–5, 7–9; typed component interfaces, version/compatibility, composition manifests, evidence levels. |
| GM-0551 `docs/design/closed-loop-goal-execution-contract.md` | `a85149b4e5c69eb2359891f736da2a6d4f5b7a13` | §§3–4; persisted versus computed readiness, one Task lifecycle, review and non-blocking execution. |
| GM-0553 `docs/research/role-vs-task-action-selection-analysis.md` | `ab9e7b1e16225d0def3bea058dc48032e8cf1362` | §§5–7; Role/Task selection, backward prerequisite choice and forward Goal link. |
| GM-0556 `docs/research/recurring-gap-analysis-and-outcome-traceability-audit.md` | `65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1` | Authorized source snapshot, root-to-outcome lineage, gap taxonomy, evidence boundaries. |
| Task packet template `docs/TASK_PACKET_TEMPLATE.md` | `bcacae4f1fb9eaf2a25fb28975a943926ef987e6` | Current inputs/output fields and task-authoring expectations. |
| Runtime `src/goal_memory_mcp/runtime.py` | `0468698095d2ee5ffc23864b26e73461c5c6bc4b` | Current fixed tool registry contains only `goal.bootstrap`. |
| Register `docs/IMPLEMENTATION_TASK_REGISTER.md` | `a7d00adc139a1f4d0023c77ed3f81e4efad87e07` | Current owner/task status, GM-0562/0563 packets and existing follow-up ownership. |

GM-0557 recurring gap-analysis design and GM-0560 instruction-layer design are CHECKPOINTED candidates with no independent acceptance verdict at this source checkpoint. They are noted as adjacent work, not treated as accepted normative contracts or dependencies of this analysis.

## 15. Verification boundary and closeout

- **Method:** read-only source audit of the canonical Task register, master architecture, accepted decomposition/lifecycle/Component/Role/closed-loop contracts, accepted recurring-gap analysis, Task packet template and current Python runtime/server source.
- **Structural check:** canonical readback of this complete artifact is required before acceptance; verify section presence, exact source pins and Markdown table structure.
- **Code test:** NOT APPLICABLE; no code or schema changed.
- **Local application/PG/Kaggle/provider/deployment:** NOT RUN / UNKNOWN. No fake fixtures or documentation are presented as live target proof.
- **Material finding disposition:** the producer/consumer artifact-boundary gap is owned by GM-0563 (the existing architecture task). Current DAG/lifecycle semantics remain GM-0105/0551/0527; existing Component composition remains GM-0531/0539; role selection remains GM-0553/0554; runtime/target and security evidence remain GM-0015/0016/0501/0507/0516/0518. No duplicate Task or infrastructure is created.
- **Next task:** GM-0563 [ARCHITECTURE] is READY after GM-0562 acceptance and its listed accepted dependencies. It must make a reuse-only/no-change decision or define the optional typed boundary and derived read-only view. No implementation is authorized until that architecture is independently accepted.
- **Persistent product Goal:** incomplete; `goal_done=false`.

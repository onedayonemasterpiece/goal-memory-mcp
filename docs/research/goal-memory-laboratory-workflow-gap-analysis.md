# Goal Memory support for autonomous laboratory Tasks and prototype graduation

**Task:** GM-0565 — [ANALYSIS] Audit Goal Memory support for autonomous parallel laboratories and prototype graduation  
**Status:** accepted research analysis only; no runtime capability or product Goal acceptance is implied.  
**Research date:** 2026-12-30  
**Canonical source baseline:** main at commit d569ff54563d76b0895838d23a5b1e435630c8fb.  
**Primary accepted inputs:** GM-0010 worktree continuity, GM-0100 execution mode, GM-0102 canonical record mapping, GM-0105 Task lifecycle, GM-0107 worktree contract, GM-0210 role/attempt/checkpoint mapping, GM-0530 outcome-first decomposition, GM-0531 Component/Solution Memory, GM-0551 closed-loop execution.  
**Related in-progress planning:** GM-0562/0563 progressive inter-Task artifact flow; these are not prerequisites for this independent analysis.  
**Preceding research:** GM-0564, docs/research/laboratory-prototype-patterns-and-evidence-boundaries.md, blob 2b3e8e6fc2d9da995a1a2702ba6bc7358f185fb8.

## 1. Executive conclusion

**The smallest sufficient model is an ordinary bounded Task (or a small set of Tasks) plus the existing Problem/Hypothesis records, exact versioned artifacts, current Task/attempt/checkpoint/claim records, and—only for independently reusable capabilities—the existing Component Catalog and composition manifest.** A laboratory is a way of organizing an experiment, not evidence that Goal Memory needs a new persistent Lab entity, task mode, registry, queue, scheduler, lease, environment manager or second DAG.

This conclusion is a **design-reuse recommendation**, not a claim that the system can already execute that workflow. The accepted architecture covers most of the domain semantics. Current executable source is materially narrower: src/goal_memory_mcp/runtime.py registers only goal.bootstrap; current migration 0002_goal_records.sql creates Goal/revision/metric/observation/criterion records, not the proposed Task, Problem, Hypothesis, role-claim or Component catalog tables. The current source therefore does not yet expose the tools or persistence required to run an autonomous lab portfolio. Those implementation gaps remain with their existing owners; this analysis does not create duplicates.

Use three distinctions throughout:

1. **Experiment/Task identity** is the durable question and bounded deliverable.
2. **Execution isolation** is the verified physical code/data/provider/resource boundary used by an attempt; a Task ID or worktree alone does not prove isolation.
3. **Result/graduation** is an evidence-backed decision about what can be reused or selected for the final Goal; it is not an automatic status transition or code merge.

The recurring Goal coordinator remains the required serial-progress path. Genuinely independent Tasks may run in parallel only when the current Task/claim, worktree and external-resource conditions are all safe and verified. Parallelism is optional acceleration, not a prerequisite for Goal liveness.

## 2. Current capability and implementation boundary

| Concern | Accepted design already covers | Current executable evidence at the source baseline | Disposition |
|---|---|---|---|
| Bounded experiment identity | Task with immutable revision, scope, inputs, non-goals, dependencies and independent acceptance; Problem/Hypothesis for causal uncertainty and falsifiable explanations. | Runtime MCP registry contains only goal.bootstrap; no Task/Problem/Hypothesis tools. | Reuse existing Task/Problem/Hypothesis design; implementation is still required under existing task owners. |
| Attempt continuity | Append-only attempt/checkpoint, exact Task and claim revisions, native Launcher/provider receipt references and idempotent domain event. | Task/attempt/checkpoint DDL and tools are not in the two current migrations; no target acceptance inspected. | Reuse the canonical mapping; atomic claim/checkpoint and recovery remain implementation/runtime acceptance. |
| Serial and parallel execution | One serial coordinator lane; optional independent child windows; distinct active role target; accepted prerequisites; exact dispatch and claim reconciliation. | A design contract only. No live Goal Memory task claim, role binding or child dispatch operation is registered. | Reuse; do not infer deployed parallel safety from the contract. |
| Code isolation | Existing DevCoveer checkout and role-bound primary/secondary worktree references; fresh physical identity, HEAD and dirty/untracked inspection. | Host has existing checkout/Handoff primitives; Goal Memory's own worktree bindings and enforcement are not live-verified here. | Reuse host worktrees; a binding is not a mutex and does not prove external-resource independence. |
| Problem / hypothesis learning | Same Problem identity across windows, competing falsifiable Hypotheses, exact experiment provenance and supported/rejected/inconclusive verdicts. | No Problem/Hypothesis schema or MCP handler was found in the current Goal Memory source/migrations. | Reuse canonical design; existing GM-0209 owns persistence/tool implementation. |
| Reusable component/testbed | Owner-scoped, immutable Component revisions; exact interface/provenance; evidence separate from lifecycle; composition manifest; narrative Solution Memory after as-built evidence. | component.* and memory.* catalog/search APIs are not in the current registered MCP tools. | Reuse GM-0531 design; GM-0539 owns Component implementation. |
| Laboratory registry/environment lifecycle | No accepted contract requires a separate entity for a bounded experiment or ordinary isolated attempt. | No implementation found; no source evidence demonstrates a missing shared environment lifecycle. | Reject as unproven complexity. Revisit only if a concrete persistent environment ownership/state need cannot be represented by existing records and receipts. |
| Cross-Task artifacts / alternative plans | Goal criteria and one Task DAG; GM-0562/0563 evaluate typed artifact producer/consumer and alternative-route semantics. | These are design/planning contracts, not an implemented planning engine. | Keep progressive artifact-flow analysis separate; this task does not pre-empt GM-0563/0566. |

An accepted record mapping describes the required authority but does not prove DDL exists. The two current migration files and the static MCP registry were inspected at the pinned baseline; their contents do not implement the planned execution domain. No live Goal Memory PostgreSQL, Kaggle, BGE, provider or deployed MCP probe was performed in this research window.

## 3. Representation choices and recommendation

| Candidate representation | Advantages | Costs / failure mode | Decision |
|---|---|---|---|
| Ordinary bounded Task + Problem/Hypothesis + exact artifacts | Fits the accepted Task DAG and revision/attempt/checkpoint model; one durable experiment identity; normal Task lifecycle; supports independent branches. | Requires a good Task brief and artifact refs; does not by itself provide a shared long-lived environment. | **Default and minimum sufficient model.** |
| New experimental/prototype Task mode or status vocabulary | Easier to filter in a UI if there is measured query demand. | Duplicates Task lifecycle and can falsely imply that a “lab” mode grants special permissions or bypasses normal readiness/closeout. | Do not add now. Use Task type/intent and ordinary fields/tags only if already supported; no new lifecycle status. |
| Group of Tasks for one candidate capability/route | Lets one Goal explore several candidate paths; each Task remains independently executable and evidence-bearing. | A second persisted grouping graph would duplicate the Goal decomposition and Task links. Alternatives can accidentally become all-of dependencies. | Use existing Goal/criterion/capability refs and a concise versioned planning artifact; GM-0562/0563 resolve any missing producer/consumer semantics. |
| Retained reusable test harness as a Component | Provides a stable consumer-facing boundary, revision, owner, interface, runtime, provenance and evidence. | Not every fixture or one-off script is a reusable product capability; a card alone does not deploy or authorize use. | Use the existing Component Catalog only when there is a real reusable consumer and stable boundary. |
| Persistent Lab/Experiment/Environment entity or registry | Could represent a shared environment across several Tasks if that environment has durable ownership, configuration, lifecycle and recovery independent of any one Task. | Adds a second lifecycle and state store, resource manager, cleanup/recovery policy and concurrency surface; no source case currently proves this is needed. | **Reject for now.** Register a bounded architecture investigation only if an observed use case shows that existing Task, Component and native resource receipts cannot express the shared lifecycle. |

A small investigation is an ordinary Task. A POC is the *purpose* of the proof; throwaway versus evolutionary describes whether its code is discarded or deliberately hardened. Neither should be a new Task status. A throwaway prototype leaves a pinned finding/artifact and is not promoted because a demonstration worked. An evolutionary prototype is production-bound from the outset and must meet production-quality security, reliability, observability and maintainability as it evolves.

## 4. Minimum autonomous Task brief and handoff contract

A laboratory Task can run with little coordinator intervention when its inputs, authority and acceptance are explicit. The minimum brief should contain:

| Field | Required content |
|---|---|
| Identity / outcome | Stable Task ID + revision; owning Goal; mandatory criterion/capability or a supporting Goal contribution; one observable question/deliverable and the actual consumer it informs. |
| Hypothesis | One falsifiable claim, assumptions, predicted supporting observation and predicted rejecting observation. Link an existing Problem or create/revise one only when there is a distinct unresolved causal problem. Multiple competing Hypotheses may coexist. |
| Scope | Bounded work units, explicit non-goals, stop condition and what the Task will not decide. A candidate route is not an accepted owner requirement. |
| Inputs | Exact repository commit, Component revision, dataset/fixture digest, provider/API version, source URI/ref and provenance. Mark provisional/unavailable inputs UNKNOWN; do not fabricate pins. |
| Output | Exact artifact path or native provider receipt; type/schema/format/version and compatibility expectations when meaningful. Identify the intended consumer and its validation. If no downstream contract is applicable, say not_applicable with a reason. |
| Side-effect envelope | Local synthetic / pinned replay / authorized external read-only / provider sandbox / controlled reversible write / production-impacting. Identify target, account/project, permissions, quotas/cost, data sensitivity, idempotency key and forbidden actions. The Task or lab label cannot grant authority. |
| Execution recipe | Existing authorized route, identity/role responsibility, workspace or resource identity, command/request shape, expected observables, terminal evidence and how to read back the result. |
| Validation | One distinguishing local/contract test and, where the claim depends on a provider/runtime, the exact authorized live gate. State the evidence ceiling and what remains unproven. |
| Recovery / cleanup | Original operation IDs for ambiguity reconciliation; retry prohibition where outcome is unknown; cleanup/compensation plan for permitted writes; retain source data until output/receipt is verified. |
| Closeout | Supported / rejected / inconclusive Hypothesis verdict with exact evidence; Task status/acceptance; output digest and readback; residual UNKNOWNs; explicit selection/no-fit/park/supersede rationale; linked next Task only if a distinct deliverable is needed. |

The brief is a Task packet, not a separate lab manifest database. A Task should not wait for every distant interface to be known: stable inputs and contract assumptions are pinned when available; a genuinely unresolved input is recorded as UNKNOWN and assigned only to the path that needs it. A useful provisional output can be shared as an explicitly provisional artifact, but downstream consumers must not silently treat it as a stable accepted interface.

**Authority boundary:** current authenticated principal, project/Goal membership, accepted owner requirements and accepted decisions govern. A prompt, role label, Problem/Hypothesis, Component card, sandbox name or previous Task's permission cannot elevate scope. Irreversible or production-impacting actions remain outside ordinary lab work absent a separate owner-authorized change boundary.

## 5. Safe parallelism: task independence is not resource independence

Parallel work is safe only when *both* the logical Task/write target and every shared physical/external resource are independent or protected by an existing, verified contract.

| Resource dimension | Can overlap when | Serialize / refuse the affected operation when |
|---|---|---|
| Task / role claim | Each Task is independently READY at its current revision, dependencies accepted, claim/start path has one-winner semantics, and active role/write targets are distinct. | Same Task, same role target, stale claim, ambiguous active attempt or unproven atomic start. A different Task ID is not a lock. |
| Repository files / worktree | Separate verified worktrees or disjoint write paths, with exact repository/host/path/HEAD and fresh status. | Same file/schema/branch, dirty/untracked overlap, shared generated output or a write guard that does not cover the target. Preserve dirty checkout; no auto-stash/reset/clean. |
| Artifact outputs | Unique immutable artifact identities/paths or explicit producer-consumer handoff via exact revision and digest. | Two writers can replace the same output path/key, or a consumer assumes a mutable “latest” output. |
| PostgreSQL / database | Independent transactions and disjoint records/keys with known isolation/constraints, using the existing adapter and authoritative generation. | Same mutable row, shared migration/frontier, same idempotency key with a different payload, schema change, uncertain writer generation or provider/database state. Separate Tasks do not prove row-level independence. |
| Notebook / kernel / compute | Distinct, verified kernels/compute resources with independently pinned source and separate result paths, or read-only access to the same resource when supported. | Two attempts mutate the same live kernel/session, shared attached Dataset, output directory or scarce accelerator; operation is running/ambiguous. Reconcile its exact job/run ID; do not launch a duplicate. |
| External provider / account / tenant | Distinct authorized test tenants/accounts/resources, scoped credentials, independent idempotency and known quota headroom. | Shared account state, object, webhook, rate limit, daily quota, spend cap or uncertain permission. Read-only can still expose private data or consume quota. |
| Secrets / identity | Separate least-privilege principals/scopes already provisioned for each target; secrets are referenced from trusted configuration and never copied into Task artifacts. | Shared mutable session, uncertain principal mapping, wider-than-needed scope or unverified access. A lab does not provision its own authority. |
| Process / service / ports | Independent processes/resources or a documented shared read-only endpoint. | Same mutable service config, singleton worker, port, local file/socket, queue or deployment slot. Do not invent another service to isolate a test. |

**Operating rule from GM-0100:** one serial coordinator lane is the liveness path. Child windows are optional acceleration. Different role/accountability targets may overlap only when their dependencies, preferred worktrees, actual external resources, permissions and resource permits are independent and the claim/dispatch behavior is verified. The same role target cannot run concurrently merely because Task IDs differ. Role claims are domain accountability state, not TTL leases or filesystem mutexes.

**Worktree rule from GM-0107:** a secondary binding can reference an isolated parallel checkout, but a binding does not grant filesystem access or serialize a writer. Fresh physical host/path/repository/branch/HEAD and dirty/untracked inspection are required. The tracked workspace digest does not fingerprint untracked files. Where the existing task/claim and host guards cannot prove a write safe, keep only that target read-only and continue unrelated work; do not add another global lock or digest service.

**External-resource rule:** serialize only the conflicting resource or operation, not the whole Goal. A shared test tenant may force its provider-writing tests to run serially while isolated local parsing tests continue in parallel. A busy Kaggle kernel blocks a new write to that kernel, not unrelated source research or fake-backed unit tests. Do not convert an active operation into a duplicate request; reconcile its original native ID and terminal receipt first.

The design contract describes these safety guarantees; the present code does not yet demonstrate live Goal Memory Task claims, secondary role bindings, external-resource admission or real target concurrency. They remain UNKNOWN until their existing implementation and runtime tests pass.

## 6. Provisional outputs, alternatives and dependency semantics

Use the single canonical project-wide, acyclic, all-of Task DAG for actual required Task prerequisites. Use Goal decomposition / criterion links and versioned artifacts to explain why work matters. Do not encode every candidate route as an all-of edge.

- **AND prerequisite:** every listed predecessor is genuinely required before this Task can execute or be accepted. Use only causal requirements.
- **OR alternative:** either candidate may satisfy the required capability. Keep alternatives in the planning/architecture artifact or as competing Hypotheses; do not make all alternatives required Task dependencies. After an explicit route decision, add only the selected necessary dependencies to the canonical Task DAG.
- **Optional enabler:** reduces risk or improves confidence but is not required for the outcome. It may be a separate supporting Task without blocking the main route.
- **Parallel independent branch:** no shared prerequisite or contested resource; it may progress while another branch is incomplete.
- **Conditional branch / assumption:** execution applies only when its condition is verified. Record the condition and evidence; an unresolved assumption does not automatically block unrelated work.
- **Producer → consumer artifact:** the producer publishes an immutable revision/ref and digest with provisional/stable status and relevant contract. The consumer records the exact input revision it used and its own validation. A consumer must not silently bind to a moving path or a mutable latest alias.
- **Evidence/provenance:** links to source, attempt, operation, test and same-run readback; evidence is not itself a dependency unless the consumer/criterion actually requires it.

When a producer materially changes, re-evaluate only its linked consumers whose inputs/assumptions or acceptance are affected. Preserve their historical attempt/checkpoint and prior artifact pins. Revise or supersede an open Task where its required input contract genuinely changed; do not invalidate unrelated branches or erase accepted evidence.

This is consistent with the accepted backward outcome-first method and GM-0530. GM-0562/0563 are separately examining whether the current authoring/API boundary needs more explicit producer/consumer artifact contracts. This analysis identifies no reason to create a second DAG or wait for those tasks before the current audit can be accepted.

## 7. Result disposition and selection of the sufficient subset

Do not create a new set of Task statuses for candidate labs. Keep three layers distinct:

1. **Task lifecycle** records whether the bounded work is OPEN, READY, IN_PROGRESS, CHECKPOINTED, WAITING_EVIDENCE, BLOCKED_OWNER, ACCEPTED or SUPERSEDED under the accepted contract.
2. **Hypothesis verdict** records supported, rejected or inconclusive for one exact Hypothesis revision and experiment evidence.
3. **Portfolio decision** explains whether a result is a candidate, no-fit, parked, superseded or selected for integration. These are decision/manifest annotations or explicit accepted owner/project decisions, not a second Task state machine.

| Disposition | Evidence / action |
|---|---|
| Candidate | A plausible route or test result exists; it is not accepted or safe to deploy. Retain the exact source/input and assumptions. |
| Supported | The exact Hypothesis predicted observation was observed at its stated evidence level. This supports that hypothesis only; it does not automatically accept the Task, resolve the Problem or meet the Goal. |
| Rejected / falsified | The distinguishing observation contradicted the exact Hypothesis. Preserve the result and explain what alternative it enables; do not repeat the same unchanged experiment. |
| Inconclusive | Evidence did not distinguish the alternatives or the run failed outside the tested premise. State what is unknown and the cheapest next distinguishing probe; avoid claiming PASS/FAIL. |
| No-fit | Candidate was inspected and fails an explicit Goal/consumer/security/runtime/ownership constraint. Record the reason and exact revision. |
| Parked | Useful evidence exists but is not needed on the current critical path or lacks prerequisites/resources. Preserve its pin and re-entry condition. |
| Superseded | A newer revision/route replaces this candidate; preserve the old result and exact supersession rationale. |
| Selected for integration | An explicit design/owner decision chooses the minimum subset that can satisfy every mandatory Goal criterion and guardrail; link exact revisions, interface compatibility and new integration acceptance. Selection is not a merge, release or production proof. |

**Selection rubric:** begin with the current Goal revision, all mandatory success criteria and guardrails. For each criterion, identify at least one candidate path whose inputs, permissions and dependencies are feasible; evaluate its source revision, interface compatibility, runtime and operational assumptions, security/data boundary, test evidence, consumer acceptance and unresolved UNKNOWNs. Choose the smallest subset whose combined outputs cover every criterion without violating a guardrail. Prefer a single proven route where adequate; keep alternatives unselected rather than integrating all of them. Record why each included item is necessary and why excluded candidates are redundant, unsafe, incompatible or unnecessary. Then perform a forward integration/consumer check; only that integrated result can satisfy the relevant Goal outcome. A theoretical portfolio, supported Hypothesis, green mock test or selected manifest is not a production acceptance.

## 8. Graduation into reusable Components and Solution Memory

A prototype remains a Task artifact unless it has an independent reusable consumer-facing boundary. Promote only when the exact as-built capability—not merely the experiment narrative—has a stable purpose, contract, ownership and sufficient evidence.

**Component candidate requirements (reuse GM-0531):**
- stable capability purpose, intended consumers, preconditions, owns/excludes and non-goals;
- exact input/output schemas, interface version, side effects and guarantees;
- runtime/configuration requirements (references/placeholders only; never secret values), dependencies and compatibility constraints;
- source repository/path/commit or package revision, fixture/data provenance and setup/run/validation/teardown guidance where reusable;
- owner/maintainer and scope; current authorization remains separately enforced;
- exact test/provider/target evidence, environment/date and known failure/recovery limits;
- immutable Component revision and independent lifecycle (active, deprecated, superseded or withdrawn).

Use GM-0531's evidence vocabulary only: observed, tested, verified_in_use, production_verified. Do not replace it with the six-step planning ladder from GM-0564. Evidence level is not suitability or lifecycle status. A locally tested adapter is not provider-verified; a production-verified source component does not imply it is deployed or accepted in a different project.

A reusable **test harness** can itself be a Component when another consumer can invoke its stable interface and reproduce its value. A one-off fixture, spike script or test-only helper usually remains an artifact of its Task. A pattern captured in a manifest is explicitly a recipe, not deployable code. A composition manifest can pin a selected group of Components and adapter glue in the design artifact; whether that bundle needs a first-class searchable catalog representation is the separate GM-0567/GM-0566 question, not a new Lab object.

Capture **Solution Memory** only after a reusable as-built solution has reproducible integration/end-to-end evidence or a real environment/runtime result with same-run readback. Use the existing Memory journal and exact typed source refs; do not create a new solution/lab store. The narrative records the working flow, when it applies, prerequisites, version pins, validation, limitations, cost/resource observations, recovery and UNKNOWNs. Retrieval must reopen and revalidate the exact source before recommending it to a new consumer.

A fork/adaptation is not an in-place mutation of the upstream Component: create a distinct child revision/identity under the accepted catalog ownership rules, preserve exact derived_from provenance, record the changed contract/config/permissions and independently revalidate. Cross-project visibility and composite-bundle semantics are addressed by GM-0567/GM-0566.

## 9. Meaningful progress and operational review

Do not use number of labs, parallel windows, prompts, commits or accepted experiments as a proxy for Goal progress. They are activity counts.

A useful review reports, per mandatory Goal criterion and affected path:

- which decision-relevant uncertainties were retired, with the exact supporting/rejecting observation and revision;
- which stable producer/consumer interfaces are now available and which remain provisional or UNKNOWN;
- which relevant side-effect, identity, quota, recovery or resource risks were actually verified;
- which candidate outputs passed consumer validation and at what evidence level;
- what minimum selected subset appears to cover the criteria, where the forward integration check remains incomplete, and why;
- remaining integration debt, incompatible revisions, stale sources, blocked resources and independent safe work;
- next distinguishing experiment or target-runtime run, with exact input/target/operation/readback recipe.

No universal percentage or numeric threshold is supported by this audit. Baseline the actual Goal criteria and observable evidence before choosing thresholds. A review should show both evidence gained and mandatory outcomes not yet satisfied. A useful experimental result can reduce risk without moving final Goal acceptance; conversely, many completed experiments with no compatible consumer path may represent no product progress.

## 10. Worked workflows

### Case A — Several independent external integrations

A Goal needs three capabilities: read public social data, query a separately authorized document API, and parse/normalize records locally.

1. Decompose each into a bounded Task linked to the Goal's relevant criterion/capability. Each uses its own Problem/Hypothesis where uncertainty is causal and non-trivial; the local parser may need only a normal implementation/test Task.
2. Pin API versions, source samples and permission scopes. Use synthetic fakes for ordinary serialization and error handling; do not treat them as live permission proof.
3. The social read Task and document API Task may overlap only when identity, account/quota, worktree and output paths are independent. If both use one shared provider account/rate bucket, serialize those provider requests while keeping local parser tests parallel.
4. Each producer writes an immutable output/manifest with input/source pins, digest, evidence level and limitations. A downstream integration Task depends only on the outputs it actually consumes and records exact revisions.
5. The final consumer integration validates schema compatibility, source provenance, authorization and complete criterion coverage. The Goal is not accepted merely because all three Task rows reached ACCEPTED; the same consumer result/readback must satisfy the mandatory criteria.

### Case B — Several alternatives for one capability

A Goal needs one inference capability; three routes are investigated: a hosted API, a local model and an existing reusable component.

1. Represent the shared uncertainty as one Problem and three competing Hypotheses, with independent bounded Tasks for each route. Pin runtime/model/API versions and compare the same representative input/acceptance cases where practical.
2. Keep the candidate routes as OR alternatives in the planning artifact. Do not make all three Tasks all-of prerequisites for the eventual integration.
3. Each route reports actual cost/latency/quality/security constraints only where measured, plus the test/live evidence ceiling. A provider quota shared by two routes may serialize those tests but does not block unrelated static checks.
4. Select only the sufficient route (or the smallest complementary subset) against every mandatory Goal criterion and guardrail. The selection decision pins exact revisions, documents rejected/no-fit alternatives and creates/revises the production integration Task through the canonical register.
5. Unselected routes remain addressable research evidence; no code is automatically merged, no extra lab status is created, and no rejected result is deleted. A later source/runtime change may trigger targeted revalidation.

### Case C — Upstream interface still UNKNOWN while unrelated work continues

A Goal requires a target provider integration, but the provider's final pagination/output schema is still unknown. Local normalization, security review of current auth contracts and a synthetic parser can proceed independently.

1. Record the schema assumption and expected observations in a Problem/Hypothesis or the provider Task packet. Mark the final provider interface as UNKNOWN; do not invent a stable contract or bind consumers to a speculative path.
2. The provider-specific Task waits only on the real schema/permission input it requires. A local parser Task can use a clearly synthetic fixture and provisional input schema; its output remains provisional and cannot be accepted as proof of provider compatibility.
3. Security/docs/local analysis Tasks remain READY when their actual dependencies are accepted. No Goal-wide BLOCKED_OWNER or global “lab planning incomplete” state is appropriate.
4. When a real authorized read establishes the provider response, pin the exact API revision/request/response digest; revise only affected Task/consumer contracts. Preserve synthetic results but lower their claim to local-logic evidence only.
5. The final target integration still requires a provider-owned receipt and same-run output/domain readback. If the provider is unavailable, the live property remains UNKNOWN while independent local work continues.

## 11. Finding disposition and remaining ownership

| Finding | Disposition |
|---|---|
| A separate Lab/Experiment Task status, registry, DAG, scheduler, lease or worker is not needed by the accepted domain semantics. | Resolved by reuse recommendation in this analysis and the accepted GM-0105/0100/0531/0551 contracts; no follow-up. |
| A small independent experiment can be represented as a Task with Problem/Hypothesis and pinned output evidence. | Covered by GM-0105/GM-0210/GM-0551 and the Task packet; no additional Task entity. |
| Parallel work needs resource-level independence, not just unique Task IDs or worktrees. | Covered by GM-0100/GM-0107 safety contract; actual atomicity/admission/runtime proof remains in existing GM-0015/0016/0210/0404/0406/0501/0511 owners. No second lock/lease service. |
| Candidate paths and selected subsets must not corrupt the canonical all-of DAG. | Covered by GM-0530 and the independent producer/consumer/OR analysis in GM-0562/GM-0563; GM-0566 integrates after all inputs accept. No alternate DAG. |
| Cross-project/component bundle discovery and safe fork are not settled by this task. | Already assigned to READY GM-0567 and integrated architecture GM-0566; do not create a duplicate catalog task. |
| Runtime Task/Problem/Hypothesis/Component API and persistence are not yet implemented. | Already assigned to GM-0015/0016 (runtime composition/target), GM-0208 (Task Register), GM-0209 (Problem/Hypothesis), GM-0210 (attempt/claim/checkpoint), GM-0539 (Component Catalog), GM-0501/0507/0518 (contract/security/E2E evidence). This analysis does not spawn duplicates or change their status. |
| A cross-Task producer/consumer artifact contract may need clearer authoring/API semantics. | In scope of GM-0562/GM-0563; no new Task. |

**No new child Task is required.** GM-0566 already owns the integrated architecture/no-change decision and includes GM-0565 as an accepted dependency. GM-0567 separately owns cross-project discovery, composite bundles and fork/adaptation. The runtime/schema/tool gaps have existing stable owners listed above. This analysis is accepted only for its source-grounded gap audit; it does not authorize implementation or claim that a laboratory engine exists.

## 12. Source pins and verification boundary

All source pins below were read from Goal Memory canonical main at d569ff54563d76b0895838d23a5b1e435630c8fb, unless a file's own history identifies an earlier accepted design revision.

| Source | Exact blob / revision | Use |
|---|---|---|
| docs/design/task-lifecycle-contract.md | 95b0331927b61efd01898751953bbad8ed2b2e3b | Task/attempt/checkpoint/status, all-of DAG and atomic start contract. |
| docs/design/role-attempt-checkpoint-mapping.md | 7ec9b4293051381a02e2dbe38a63212cfd21bfd9 | Claims, workspace refs, checkpoint and idempotency transaction mapping. |
| docs/design/goal-execution-mode.md | dcc2cc101cb44825e04fff19e2940a22f44cdbc3 | Serial liveness and optional parallel dispatch conditions. |
| docs/design/worktree-contract.md | f8e5b82b7c6a8b233826f3de5866c4df198890f2 | Workspace identity, dirty/untracked preservation and stale-writer boundary. |
| docs/design/component-discovery-and-solution-reuse-contract.md | 4740a7a07fca6ce3de849ca6ba3215404433e99e | Component versions/evidence/lifecycle, composition and Solution Memory boundary. |
| docs/design/closed-loop-goal-execution-contract.md | a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | Problem/Hypothesis/Incident separation, experiment verdicts and blocker escape. |
| docs/design/canonical-record-mapping.md | 87ff34b5495dd38023a1febc9a9cff059f1d6d60 | Single Goal Memory domain store and proposed Task/Problem/Hypothesis/Component persistence. |
| docs/goal-memory-coordination-mcp-2026-12-27.md §§48–55 | dd0b671a4e897ac5ca6e1da366a28785027b5e0f | Outcome/milestone/Task/iteration semantics, run-first and no duplicate DAG/services. |
| docs/goal-lifecycle-modeling-2026-12-27.md v7 §§21.1–21.3 | 6c0cf8b449436d78e6a3b0052102b75f4fff9261 | Scenario/model cross-check only; not executable evidence. |
| docs/research/backward-milestone-planning-method.md | 78366fa9ec0d78b04b8ed18f860f90edabee6495 | Necessity-first AND/OR/optional route planning. |
| docs/research/laboratory-prototype-patterns-and-evidence-boundaries.md | 2b3e8e6fc2d9da995a1a2702ba6bc7358f185fb8 | Work forms, test doubles, evidence boundaries and prototype graduation research. |
| src/goal_memory_mcp/runtime.py | 0468698095d2ee5ffc23864b26e73461c5c6bc4b | Registered MCP tool list contains only goal.bootstrap. |
| src/goal_memory_mcp/migrations/0002_goal_records.sql | fd0547ae6a97eb1053f4b2edcb2877d0338c0785 | Current Goal/revision/metric/criterion migration; no Task/Problem/Hypothesis/Component tables. |
| tests/test_goal_records.py | 0562e650a69d25b2a5cd5d8d2961d1842da4ca56 | Existing synthetic Goal record read-scope/provenance cases; no lab workflow test. |

**Verification performed:** current canonical source and Task packet readback; accepted design/source audit; exact main commit/blob pins; complete artifact write/readback and byte/line check at closeout. No executable source changed, so no code test applies. No local PostgreSQL, live target DB, Kaggle, BGE, provider sandbox, external provider write, deployed Goal Memory MCP, resource-contention experiment or production consumer acceptance was performed. No mock/fixture is represented as live evidence.

**Overall Goal boundary:** installation/startup/readiness and diagnostics, Task/Problem/Hypothesis/Component MCP tools and durable persistence, search and retrieval evaluation, real target runtime/PG/Kaggle acceptance, security/fault/recovery tests, deployment and manual ChatGPT connection remain incomplete or UNKNOWN under their existing owners. GM-0565 acceptance does not set the overall Goal complete.

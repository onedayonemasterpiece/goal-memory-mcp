# Laboratory and prototype patterns — completed research (GM-0564)

**State: ACCEPTED — complete research artifact only.** This acceptance covers the GM-0564 analysis deliverable; it does not claim that a laboratory engine, component runtime, provider adapter, target deployment or Goal Memory product Goal is complete.

**Task:** GM-0564 — [ANALYSIS] Research laboratory/prototype patterns, isolation and evidence boundaries  
**Research date:** 2026-12-30  
**Canonical source baseline:** `main` at commit `8acd3b169fdd2f7b05d360ec4b644869dc898548`.
**Accepted source pins:** master architecture `docs/goal-memory-coordination-mcp-2026-12-27.md` blob `dd0b671a4e897ac5ca6e1da366a28785027b5e0f`; GM-0531 Component/Solution Memory contract `docs/design/component-discovery-and-solution-reuse-contract.md` blob `4740a7a07fca6ce3de849ca6ba3215404433e99e`; GM-0105 Task lifecycle contract `docs/design/task-lifecycle-contract.md` blob `95b0331927b61efd01898751953bbad8ed2b2e3b`; task register at baseline blob `3750c3cd73ecbbad6ecce34e98151aa608e1357d`.
**Access date for external sources:** 2026-12-30.

## Initial findings

### Separate test-double behavior from provider compatibility

A test double is a replacement for a production dependency during a test. The common vocabulary distinguishes:
- **Dummy:** supplied only to satisfy an interface; not used.
- **Stub:** returns programmed answers.
- **Spy:** records how it was called.
- **Fake:** has working behavior but uses a shortcut unsuitable for production (for example, an in-memory database).
- **Mock:** encodes expected interactions and verifies that the system made those calls.

These types establish different things. A fake database can exercise application transaction and rollback logic; a stub can test deterministic responses; a mock can detect unexpected calls. None, alone, proves that the real provider implements the assumed protocol or grants the expected permissions. The vocabulary and key caveat are described by Martin Fowler's [Test Double](https://martinfowler.com/bliki/TestDouble.html) (2006-01-17; accessed 2026-12-30).

Pact's consumer-driven contract flow makes the boundary concrete: consumer tests use a mock provider to exercise the consumer and publish example interactions; provider verification replays those interactions against the provider and compares actual responses. Pact explicitly says it is not a substitute for provider functional testing or load/performance testing. It is most useful where the consumer/provider teams can maintain the contract relationship. Sources: [Pact introduction](https://docs.pact.io/) (crawled 2026-12-30), [How Pact works](https://docs.pact.io/getting_started/how_pact_works), [Pact FAQ](https://docs.pact.io/faq).

**Implication for Goal Memory:** use injected fake/in-memory PostgreSQL adapters to test local business rules, serialization, transaction boundaries, retries, duplicate delivery, replay and recovery. Keep those tests explicitly synthetic. Add adapter contract tests for the interface, and maintain a separate live acceptance gate for actual target permissions, database behavior, persistence/readback and runtime ownership. A mock PASS must never be promoted to live-provider evidence.

### Contract tests can detect mock drift, but do not erase the live gate

Microsoft's Azure Well-Architected testing guidance recommends mocks for third-party APIs that are slow, expensive, non-deterministic or unavailable in lower environments; it also warns that mocks can silently diverge from real APIs and recommends contract tests to check request/response shapes against the real service. The guidance recommends dependency injection for replaceable dependencies while warning that abstraction complexity itself has a cost. It also recommends environment-as-code and drift checks; examples may use a provider sandbox instead of a production payment gateway. Source: [Build confidence in Azure workloads with effective testing practices](https://learn.microsoft.com/azure/well-architected/design-guides/testing) (published 2026-08-30 per page metadata; accessed 2026-12-30).

**Implication:** Goal Memory should keep narrow, injectable PostgreSQL/Kaggle operation ports and deterministic local fakes at the test boundary, not a production mock mode. Contract fixtures must be versioned/pinned and periodically checked against the real provider when safe and authorized. A sandbox is a separate evidence level: it exercises a provider-owned environment, but still does not prove production identity, data, quotas, deployment or restore.

## Provisional evidence ladder

| Level | Evidence produced | What it can establish | What remains unproven |
|---|---|---|---|
| 0. Design / exploratory observation | Question, assumptions, source pins | Feasibility hypotheses and intended boundary | Executable behavior |
| 1. Synthetic local test | Fake/stub/mock and deterministic fixtures | Local control flow, validation, error handling, transaction/recovery semantics within the fake model | Real API compatibility, permissions, persistence, performance |
| 2. Adapter contract | Shared contract cases run against fake and real adapter implementations | Both implementations satisfy the same declared interface cases | Provider-specific states not represented in the contract; live deployment |
| 3. Replay / sandbox | Pinned captured interactions or provider sandbox/test tenant | Compatibility against those captured/provider states and permitted sandbox effects | Production credentials, live data, quotas, operational ownership |
| 4. Live read-only / controlled write | Authorized provider operation with exact request/operation/run IDs, logs and readback | The specific real action and state transition observed | Unexercised paths, durability after restart unless tested, full production outcome |
| 5. Production acceptance | Target deployment, real consumer workflow, terminal receipt plus domain readback and recovery | Only the explicit outcome/criteria exercised by that run | Any criterion not observed or still UNKNOWN |

Levels are not interchangeable labels. Evidence must retain its source, environment, identity/permission scope, timestamp, operation identity, terminal status and same-run output/domain readback. A later level does not automatically repair missing provenance at an earlier level.

## Provisional side-effect boundary

An experiment label does not grant authorization. Treat permissions as independent from the evidence level.

1. **Local deterministic/synthetic:** default route for pure logic and fake adapters. No external credentials or network side effects.
2. **Pinned replay:** use recorded inputs with provenance and privacy review; replay must not contact the original provider.
3. **External read-only:** requires an authorized identity, narrow scopes, rate/cost budget, secret isolation, request IDs and auditable output. Read-only does not mean risk-free: data exposure, provider quotas and terms still apply.
4. **Sandbox/test-account writes:** requires owner/project permission and a provider-owned test tenant/account; idempotency, quota, cleanup and uncertain-outcome reconciliation remain required.
5. **Controlled reversible live writes:** separately authorized, explicitly bounded, with pre/post readback, rollback/compensation plan and no blind retry after an ambiguous response.
6. **Irreversible or production-impacting actions:** excluded from ordinary prototype work; require explicit owner authority and a separate production change process.

## Goal Memory mapping (initial)

The current accepted architecture already calls for injectable PostgreSQL/Kaggle boundaries, deterministic local fakes, replay/duplicate/timeout/lost-ACK/recovery tests, and a distinct small set of explicit Kaggle live gates. The implementation and operations must preserve this separation. The dirty local checkout contained an older untracked frontier-test variant; canonical `main` already contains a newer `tests/test_migration_frontier.py`, so the older file was deliberately not copied or merged.

No production mock mode, lab registry, scheduler, queue, lease, worker or new persistence store is justified by this initial research. Continue to test whether ordinary Task + Problem/Hypothesis + pinned Component/artifact evidence is sufficient before proposing new product entities.

## Initial checkpoint — superseded by the completion below

The original 74-line checkpoint established test-double distinctions, an initial six-level evidence ladder and side-effect tiers. Its listed remaining research items are completed in sections 1–9 below. The earlier checkpoint is retained as provenance, not as an open work list.

## Disposition

GM-0564 is complete and accepted as a research artifact only. The taxonomy, evidence and isolation matrices, reproducibility packet, three worked cases, reuse/graduation recommendation and finding dispositions are present above. No code change or code test applies to this analysis. No live Goal Memory PostgreSQL/Kaggle/provider/deployment, backup/restore or owner ChatGPT MCP connection was performed; those remain separate outcome gates.

## Research completion — taxonomy, isolation and worked cases (2026-12-30)

**Canonical source baseline:** Goal Memory main at `8acd3b169fdd2f7b05d360ec4b644869dc898548`. This section completes the bounded GM-0564 research question; it does not change the accepted runtime or authorize provider writes.

### 1. Keep three classifications separate

A useful laboratory is not one universal kind of thing. Classify independently:

1. **The work form** — what question the bounded Task is answering.
2. **The validation substrate** — what system is used to exercise that question.
3. **The durable output** — what evidence or reusable capability remains.

This avoids creating one “lab” concept that conflates an investigation, an environment and a product component.

| Work form | Question and useful output | Boundary |
|---|---|---|
| Feasibility spike | Can a specified approach satisfy a hard technical, functional or organizational constraint? Output: evidence, estimate, risk and a decision. | A short, explicit time-box with a measurable question and stop condition; not a shippable feature. |
| Proof of concept (POC) | Can the smallest real mechanism demonstrate the critical capability? Output: runnable narrow proof and exact assumptions. | This names the proof purpose, not a lifecycle: a POC may be throwaway or an evolutionary slice. It proves only the chosen hypothesis/path, not robustness, completeness, security or production readiness. |
| Throwaway prototype | What is the shape or behavior of a proposed solution? Output: learning, sample interaction, interface or discarded code. | Discard or reimplement after learning; never promote code merely because a stakeholder likes the demo. |
| Evolutionary prototype | Can a deliberately selected slice become the product through successive hardening? Output: production-quality increments and retained tests. | It is production-bound from the outset: maintainability, reliability, security and quality cannot be deferred as “prototype cleanup.” |
| Test harness / testbed | Can the same cases be repeated against a defined contract? Output: runners, fixtures, assertions and reproducible reports. | It may become a reusable Component only when it has a stable consumer-facing boundary and exact revision/evidence. |
| Simulator / fault model | How does the application respond to a modeled state or failure that is expensive or unsafe to trigger? Output: deterministic state/fault scenarios. | It proves behavior of the model and code under those assumptions, not that the provider actually behaves that way. |
| Provider sandbox / test tenant | Does the integration work against a real provider-owned non-production environment? Output: sandbox compatibility and effect receipts. | It proves only the sandbox account/configuration and exercised API behavior, not production identity, quotas, data or deployment. |
| Pre-production / staging | Does the integrated release behave in an environment configured to resemble the target? Output: integration, reliability, security and migration evidence. | Configuration/data drift means staging is not production; readiness and release ownership remain separate. |
| Thin vertical slice | Can one user-visible outcome be traced through the required layers end-to-end? Output: one coherent consumer result and same-run readback. | It is a scope shape, not an environment or a prototype lifecycle. Do not inflate it into a broad feature demo. |

A spike should be deliberately time-boxed, have its own goal/outcome and finish when it reduces a named uncertainty. The Agile Extension to the BABOK identifies functional, technical and exploratory spikes and explicitly distinguishes exploratory learning from a potentially shippable product. In Goal Memory, the spike is therefore an ordinary bounded analysis Task (or a Task with a small experiment), not a persistent laboratory entity.

A POC describes what the experiment is trying to prove; throwaway versus evolutionary describes whether its implementation is discarded or deliberately retained and refined. These dimensions overlap. Carnegie Mellon Software Engineering Institute's strategic-prototyping guidance distinguishes throwaway POCs from vertical evolutionary prototypes and recommends selecting the method by risk and cost/effectiveness, not by habit. An evolutionary candidate is production-bound from the outset; a throwaway POC leaves learning and evidence, not production code.

The words “POC” and “prototype” are used inconsistently across teams. The definitions above are operational distinctions for this project, not new domain enums or required Task statuses.

### 2. What each test technique can and cannot prove

| Technique | Can establish | Cannot establish by itself |
|---|---|---|
| Dummy / stub / spy / mock | Interface wiring, programmed responses, call ordering/counts, selected error branches and interaction expectations. | Real provider compatibility, actual persistence, target permission, throughput or behavior outside programmed cases. |
| Fake / in-memory adapter | Local business rules and transaction behavior that the fake models, including deterministic duplicate/rollback/recovery paths. | PostgreSQL isolation/locking, server settings, role grants, durable storage, extensions, performance or Kaggle/runtime ownership. |
| Consumer contract test | The consumer's expected request/response messages and compatibility with the declared contract. | Provider side effects. Pact explicitly distinguishes message compatibility from a functional test that verifies the resulting row/object was persisted. |
| Provider contract verification | Whether the provider under test satisfies recorded consumer interactions. | Unspecified provider functions, real production scale, target deployment or side effects not asserted by the contract. |
| Recorded replay | Deterministic handling of a pinned historical interaction, including parsing and state transitions. | Current provider behavior, live permissions, freshness, rate limits or an actual external write. Replay must not silently call the original provider. |
| Provider sandbox | Real API compatibility and permitted side effects in the named sandbox, with its own keys and test data. | Production credentials/data, production access controls, real-world quotas and deployment ownership. |
| Live read-only probe | The exact read path, identity/scope, response and provider behavior observed at that time. | Write behavior, durable local persistence, restart recovery or general availability. |
| Controlled live write | One specifically authorized effect, if the request, idempotency, terminal receipt and resulting domain object are all read back. | Unexercised flows or a general permission to repeat/expand the write. |
| Production end-to-end acceptance | The named target and consumer outcome exercised by a complete run, with terminal provider evidence and same-run domain readback. | Any criterion, failure mode or recovery path not exercised. |

Do not add another permanent evidence enum to the product. GM-0531 already defines the Component Catalog's four evidence levels — `observed`, `tested`, `verified_in_use`, `production_verified` — and keeps evidence level distinct from lifecycle status and fit. The six-level ladder in this research is a planning/checklist aid for deciding which test is appropriate; it is not a replacement for, or a competing status system beside, the accepted Component contract.

### Cross-axis comparison: fidelity, isolation, side effects, repeatability and cost

| Approach | Isolation strength | Side effects and cost | Repeatability / drift control | Evidence ceiling |
|---|---|---|---|---|
| Stub / mock / in-memory fake | Isolates only the substituted dependency and the test's local data. | Lowest direct provider cost; no real target side effects. Maintenance cost rises with behavior copied into the fake. | Deterministic fixtures and shared adapter-contract cases; monitor the real API/schema version so the fake does not silently drift. | Synthetic local behavior and programmed interactions. |
| Consumer contract + provider verification | Isolates the message boundary; provider verification executes against the named provider build/environment. | Usually low external cost; provider side effects still need an explicit functional assertion and suitable test data. | Versioned contract examples; run verification when either side changes. | Message compatibility for the exercised interactions, not persistence or other side effects. |
| Pinned replay | Fully offline with respect to the original provider when replay is implemented correctly. | No live provider quota; storage, capture, redaction and fixture-maintenance costs remain. | Pin raw interaction bytes/digest, source/API version and deterministic seed; label capture time and stale assumptions. | Behavior against the exact recorded inputs only. |
| Provider sandbox | Isolates test data/keys/settings when the provider supplies separate sandbox resources. | Test writes, quotas, webhook delivery and cleanup have real provider/resource cost, but no live payment/customer effect when configured as a true sandbox. | Unique sandbox object IDs, scoped test identity, pinned API version, stable idempotency key and post-run cleanup/readback. | Provider behavior in that named sandbox/configuration. |
| Live read-only | Does not isolate provider data or rate limits; identity scope limits visibility. | No write effect, but requests consume quota and can expose personal/private data. | Exact endpoint, principal/scope, request IDs, cursor, timestamp and response digest. | The specific authorized read path at the observed time. |
| Controlled live write | No sandbox isolation unless the provider/account itself is separate; real shared state may be affected. | Highest direct risk/cost; requires explicit owner authority, bounded object/amount and compensating path. | Reconcile the original request/idempotency identity; capture terminal receipt, read back the domain object and verify cleanup/compensation. | Only the exact authorized effect and readback observed. |

Architecture and testing guidance should minimize the experiment's cost while maximizing its decision value. A high-cost live run is wasteful when the uncertainty is only serialization or local branching; a mock is insufficient when the question is actual permission, provider side effect, database transaction semantics or target readiness. Contract tests and small live gates should be reserved for the uncovered boundary.

Contract tests are the bridge between local doubles and real adapters: maintain pinned examples, run the same application-facing contract cases against the fake and real adapter implementations where feasible, and explicitly identify provider-only behavior outside that contract. A provider contract test must not be reported as a functional side-effect test.

### 3. Isolation and reproducibility matrix

| Boundary | What it isolates well | What remains shared or risky | Minimal control |
|---|---|---|---|
| Separate Git worktree / Source Handoff | Source edits, index and branch/HEAD context; supports detached throwaway experiments without disturbing the primary checkout. | The worktrees belong to the same repository; common objects and external accounts, databases, kernels, credentials and quotas are not isolated by Git. | Pin base/HEAD and changed paths; preserve dirty work; use one writer per overlapping source path; do not infer provider isolation from a different branch. |
| Separate process / virtual environment | Interpreter and installed dependency versions, process-local state, working directory and environment supplied to that process. | Host kernel, files deliberately mounted/shared, network, external credentials and remote resources. | Lock dependencies; pin runtime; isolate temp/output paths; pass only the required secret binding; do not copy credentials into artifacts. |
| Container | Process namespaces, control groups and a separate network stack can constrain processes and resource use. | Shared host kernel and daemon; published ports/host networking and writable host mounts can reopen paths to the host; a privileged daemon is a material boundary. | Use unprivileged/rootless execution where supported, narrow mounts, least privilege, egress allowlists and explicit CPU/memory limits. A container is not automatically a strong boundary for arbitrary hostile code. |
| Immutable fixture / replay bundle | Exact input bytes and reproducible local behavior; useful for deterministic synthetic and captured interaction cases. | Fixture freshness, representativeness, privacy and the difference between recorded and current provider behavior. | Pin source/revision, fixture digest, classification, redaction/retention rules and deterministic seed; label synthetic versus captured. |
| Separate DB/database/schema and role | Application data writes can be separated by database/schema/role and test transactions can be isolated. | Same PostgreSQL instance may still share CPU, I/O, connection capacity, locks, extensions, server settings and operational ownership. A test schema is not a second server. | Use a dedicated test database/role when the behavior under test depends on server semantics; pin schema/migration frontier; reserve resource limits; do not download production DB blobs or clone the full runtime for ordinary tests. |
| Provider sandbox / test tenant | Provider-owned test data, keys, settings and access controls can be distinct from live accounts. | Provider-specific sandbox limitations, quotas and simulated behavior; credentials may still be over-scoped. | Separate sandbox identity and keys, least API scopes, unique test objects, bounded quotas and verified cleanup. |
| Network / identity / secrets | Egress and authorization can be limited independently from code/environment. | Local process isolation does not stop exfiltration when it has broad credentials or outbound network access. | Default-deny outbound network where practical; explicit target/host/method allowlist; separate identities per environment; never infer authority from a Component card, experiment label or previous approval. |

Git's worktree documentation describes multiple linked working trees and detached worktrees for experiments. That is source/worktree isolation, not a provider/database sandbox. Docker's security guide describes namespaces, cgroups and a separate network stack, while also emphasizing the daemon and configuration attack surfaces. Microsoft's testing guidance recommends ephemeral environments for short-lived tests, production-like pre-production, strategic mocks, contract checks and unique test data per scenario. The smallest sufficient isolation should be selected for the actual shared state under test; do not create an environment manager or another runtime just to make a task look like a laboratory.

### 4. Permission and side-effect boundary

The research checkpoint's six side-effect tiers remain separate from the test-evidence ladder:

1. Local deterministic/synthetic logic.
2. Pinned offline replay.
3. Authorized external read-only access.
4. Provider-owned sandbox/test-account writes.
5. Controlled, reversible live writes under explicit permission.
6. Irreversible or production-impacting effects.

These are risk boundaries, not permissions. Advancing to a higher tier requires the existing project's authority/consent process; a lab brief, sandbox, Component, test token, successful earlier Task or MCP tool does not authorize a new target or side effect. For every external operation identify the principal, exact target, method/scope, allowed data, rate/cost ceiling, stable request/idempotency identity, terminal receipt, domain readback and cleanup/compensation plan. An ambiguous write is reconciled by its original request/provider identity before any retry. Irreversible production actions are out of scope for ordinary prototype Tasks.

### 5. Three heterogeneous worked cases

#### A. Social-platform retrieval: public read-only timeline

**Question:** Can a bounded client fetch and normalize a small page of public posts, preserve source identities and pagination, and handle an empty or restricted feed without treating it as corpus-wide absence?

- **Local first:** use explicitly synthetic status objects and a fake HTTP adapter for parsing, serialization, cursor validation, duplicate IDs, malformed fields, timeout and retry classification. This establishes local logic only.
- **Contract/replay:** pin example response shapes and pagination examples; replay them offline. Verify that an empty array is represented as “this endpoint returned no items” rather than “the whole service has no data.”
- **Live read-only gate:** use only the authorized instance and endpoint. Mastodon's public timeline is a GET of public statuses; the documentation notes that public preview can be disabled, in which case an app token with `read:statuses` is required. The endpoint has bounded pagination and a maximum page size. Capture the host/instance, exact request, identity/scope, time, cursor, status IDs, response digest and rate-limit outcome.
- **Forbidden in this case:** posting, following, favouriting, messaging, changing server settings or probing a private feed without its specific scope. Public read is still a privacy, terms and quota boundary.
- **Acceptance:** the consumer can trace every returned item to the exact source identity and know whether the run was successful-empty, denied, incomplete or unavailable. No claim about write capability or any other feed is made.

#### B. External API with write side effects: payment object in a provider sandbox

**Question:** Can the integration create a test object and reconcile its result without charging real money or duplicating a write after a lost response?

- **Local first:** a fake payment adapter exercises request construction, validation, stable idempotency key derivation, duplicate delivery, timeout-before-send, timeout-after-send, provider error and readback mapping. These are synthetic cases.
- **Provider sandbox:** use a separately provisioned provider sandbox, sandbox-only keys and test data. Stripe documents general sandboxes with separate data, API keys, settings and access controls; test payment methods and webhooks can exercise workflows without processing real payments. A sandbox object is not a live payment.
- **Write contract:** create only a designated sandbox object with a stable idempotency identity; capture the provider request/operation ID and terminal receipt; read the object back from the same sandbox; then execute the provider's documented test cleanup where possible. If the response is lost, query/reconcile by the original identity/object before retrying.
- **Production boundary:** a live charge, refund or customer-facing mutation is not a normal prototype step. It requires separate explicit authority, exact amount/account/object limits and a compensation/reconciliation plan. Do not use production credentials to “make the test more realistic.”
- **Acceptance:** the sandbox's persisted object matches the requested fields, duplicate delivery yields one logical object, ambiguous outcomes are reconciled without a second effect, and cleanup is verified. This is sandbox evidence, not production acceptance.

#### C. Local analysis function: synthetic fixture evaluation

**Question:** Does a deterministic classifier/ranker produce the expected labels for missing, noisy, multilingual and boundary-case inputs?

- Define a pure function signature and expected output before implementation.
- Build a small fixture set with explicit provenance labels such as synthetic, hand-authored and captured/redacted; include positive, negative, boundary, null, malformed and multilingual cases.
- Pin fixture bytes/digest, expected labels, algorithm/source commit, dependency lock and deterministic seed. No network, Kaggle, PostgreSQL, BGE model or external credential is needed if the question is limited to local classification logic.
- Test functional correctness, invariants, deterministic replay and adversarial input bounds. Do not claim retrieval quality on the production corpus, model quality, target performance or real PG semantics from this fixture.
- If corpus behavior or target retrieval becomes the question, create a separate Task with the correct data/target authority and acceptance evidence rather than silently extending this local prototype.

### 6. Minimum reproducibility packet

Each experiment that may influence a product decision leaves one compact Task artifact containing:

- parent Goal revision, exact criterion refs and causal reason this experiment is needed;
- one falsifiable question/hypothesis, expected observations and the decision threshold/stop condition;
- scope, non-goals and explicit permitted/forbidden actions;
- exact source commit, files, dependency lock, API/schema/protocol versions and environment/runtime pin;
- input fixture or snapshot origin, digest, privacy/data classification and deterministic seed;
- identity/permission scope, target, network hosts/methods, cost/rate/resource budget and credential references (never secret values);
- executable run recipe, commands, timestamps, stable request/operation IDs and correlation/log references;
- tests performed and evidence level, exact terminal status, output artifact digest and same-run domain readback where applicable;
- known limitations, untested paths and UNKNOWNs;
- cleanup/compensation and final disposition: confirmed, falsified, inconclusive, no-fit, parked, selected for integration, or superseded, with rationale.

An unsuccessful or inconclusive result is still reusable evidence when it records the tested hypothesis and exact boundary. It is not a successful Component and it does not disappear when its prototype code is discarded.

### 7. Goal Memory representation and graduation decision

**Decision: reuse existing records; do not add a Laboratory/Experiment domain entity, registry, queue, scheduler, worker, lease, database, status vocabulary or production mock mode.**

- A spike, POC or one-off prototype is a normal bounded Task. Use the existing Task revision, attempt/checkpoint, worktree/write-target ownership, Task artifact and native provider receipt boundaries. Use a linked Problem/Hypothesis when the work tests a falsifiable explanation; the Hypothesis verdict records confirmed/refuted/inconclusive evidence, while Task status continues to describe delivery/continuation. Do not encode experimental verdicts as new Task statuses.
- An enduring harness, adapter or testbed is a candidate for the existing Component Catalog only after it has a stable purpose, consumer-visible interface, owns/excludes boundary, exact immutable revision/source pins, runtime/identity prerequisites, compatibility limitations and evidence appropriate to its claimed level. A reused source may be classified as `reuse`, `adapt`, `pattern` or `reject`; search does not automatically certify fit or authorize its use.
- Component Catalog records are typed, revisioned and authorization-scoped; Solution Memory remains narrative evidence in the existing Memory scope. A narrative memory entry is not a versioned component, a test pass or an accepted decision. Store exact source refs rather than copying repositories, secrets or private logs.
- The final integration selects only the subset of components/outputs that covers mandatory Goal criteria and consumer acceptance. Existing composition manifests pin exact Component revisions. Competing alternatives are explored as separate bounded Tasks; after evidence-based selection, only the chosen path becomes a required prerequisite. Do not model all alternatives as simultaneous all-of dependencies and do not require every prototype to graduate.
- Parallel work is safe only when source write targets, data, identity, external account/kernel/database, quota and other shared resources are genuinely disjoint. Separate Task IDs or worktrees alone do not prove this. Serialize only conflicting work; an unavailable provider blocks only Tasks that require it, while independent local research/tests continue.
- Goal review remains outcome- and criterion-based. Count uncertainty retired, interface/consumer evidence, risks resolved, mandatory-criterion coverage and remaining integration debt; do not use lab count, Task count, commit count or active windows as product progress.

This is consistent with the accepted master architecture's measurable-outcome and engineering-iteration model, the accepted GM-0531 Component/Solution Memory contract and the current Task lifecycle contract. GM-0565 performs the separate product-capability audit; GM-0566 owns the minimal integrated architecture/no-change decision; GM-0567 owns cross-project discovery, composite bundles and safe forking. These existing Tasks absorb the remaining product-model questions. The still-unimplemented catalog API is already assigned to GM-0539; no duplicate implementation task is warranted by this research.

### 8. Findings and follow-up disposition

| Finding | Disposition | Owner / reason |
|---|---|---|
| Fake/mock/contract evidence must not be represented as live PG/Kaggle/provider proof. | Covered and refined in GM-0564. | This artifact now defines technique-specific claims and the live gate; implementation boundaries remain GM-0015/0016/0205/0206/0501/0503. |
| Code isolation does not isolate shared providers, databases, kernels, credentials or quotas. | Covered in this task and passed to existing product audit. | GM-0565 checks the Task/claim/worktree/resource model; GM-0566 integrates the result. |
| A retained reusable harness needs a typed interface and pinned provenance; narrative Memory is insufficient. | Already designed; implementation assigned. | Accepted GM-0531 defines Component Catalog + Solution Memory; GM-0539 owns the one Component implementation. |
| Result selection must cover mandatory Goal criteria without forcing every alternative into the final graph. | Already covered by outcome-first/task/component design; product cross-check remains assigned. | GM-0530, GM-0551, GM-0562/0563 and GM-0565/0566. The Task DAG remains the canonical all-of prerequisite graph. |
| Provider sandbox / live write authority and ambiguous-write recovery must be explicit. | Existing authority and operation-receipt contracts apply; no new authority model. | GM-0108/0112/0502 and the current Goal/Task authorization contract. |
| Need for a separate lab registry/runtime or global promotion workflow. | Rejected: no distinct uncovered failure or durable behavior requiring another store or lifecycle. | Existing Tasks, Hypotheses, artifacts and Component revisions are sufficient for the observed cases; GM-0566 may record reuse-only/no-change after its remaining source inputs. |

**No new child Task is created:** every finding is either completed within this analysis or already owned by the linked stable IDs above. The only UNKNOWNs that remain are product/implementation/target evidence explicitly owned by those Tasks, not a missing research deliverable in GM-0564.

### 9. Sources and access date

All external sources below were accessed on 2026-12-30. These are research references; product architecture and authority remain governed by the pinned Goal Memory sources listed above.

1. Agile Alliance / IIBA, *Agile Extension to the BABOK Guide*, v2, §7.16 “Spikes”, pp. 91–92: https://www.agilealliance.org/wp-content/uploads/2017/08/AgileExtension_V2-Member-Copy.pdf — time-box, explicit outcome, exploratory/non-shippable purpose and functional/technical/exploratory categories.
2. Microsoft Learn, *Build confidence in Azure workloads with effective testing*: https://learn.microsoft.com/azure/well-architected/design-guides/testing — environment strategy, ephemeral test environments, mock trade-offs, contract testing, realistic and unique test data.
3. Pact Docs, *Contract Tests vs Functional Tests*: https://docs.pact.io/consumer/contract_tests_not_functional_tests — contract compatibility does not assert provider side effects.
4. Pact Docs, *How Pact works*: https://docs.pact.io/getting_started/how_pact_works — consumer contract and provider verification workflow.
5. Stripe Support, *How do I test my integration when test mode isn't available?*: https://support.stripe.com/questions/how-do-i-test-my-integration-when-test-mode-isnt-available?locale=en-GB — general sandbox data/keys/settings/access separation and test payment/webhook behavior.
6. Mastodon Documentation, *Timelines API methods*: https://docs.joinmastodon.org/methods/timelines/ — public timeline endpoint, public-preview permission boundary and bounded pagination.
7. Git Documentation, *git-worktree*: https://git-scm.com/docs/git-worktree — linked working trees and detached worktrees for isolated source experimentation.
8. Docker Documentation, *Docker Engine security*: https://docs.docker.com/engine/security/ — namespaces, cgroups, network and daemon/configuration security boundaries.
9. Carnegie Mellon Software Engineering Institute, Rick Kazman, *Prototyping for Developing Big Data Systems* (2016-07-25): https://www.sei.cmu.edu/blog/prototyping-for-developing-big-data-systems/ — definitions and trade-offs for throwaway and vertical evolutionary prototypes, risk/value and cost/effectiveness.

**Research conclusion:** GM-0564 is complete and accepted as a research artifact only. It does not assert that a laboratory engine, component catalog runtime, production provider adapters, live Goal Memory PostgreSQL/Kaggle, deployment, backup/restore or ChatGPT MCP connection are implemented or accepted.

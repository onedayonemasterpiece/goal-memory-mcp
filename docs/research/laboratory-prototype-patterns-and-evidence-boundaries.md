# Laboratory and prototype patterns — research checkpoint

**State: CHECKPOINTED, NOT ACCEPTED.** This is the first evidence slice for GM-0564, not the complete research deliverable. It records source-grounded distinctions established in this window; taxonomy, risk-tier comparison, reproducibility packet and heterogeneous worked cases remain to be completed.

**Task:** GM-0564 — [ANALYSIS] Research laboratory/prototype patterns, isolation and evidence boundaries  
**Research date:** 2026-12-30  
**Canonical source baseline:** `main` at commit `57c8e19de4f4012181ab6847fd67eee170f2861f`.  
**Access date for web sources:** 2026-12-30.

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

## Remaining research before acceptance

- Complete the taxonomy and comparison matrix for feasibility spikes, POCs, throwaway/evolutionary prototypes, harnesses, simulators, integration sandboxes, staging and thin vertical slices.
- Add source-backed isolation/reproducibility guidance for worktrees, processes/environments, data snapshots, credentials/network boundaries and shared provider resources.
- Complete the social-platform read-only, second external API with side effects, and local-analysis-with-fixtures worked cases.
- Define minimum reproducibility package, promotion/rejection/parking lifecycle and exact graduation criteria.
- Reconcile all findings with GM-0565 and GM-0566; disposition every gap and read back the completed artifact.

## Disposition

This artifact is a bounded first research increment, not a final recommendation or acceptance. All findings remain in GM-0564 pending completion. No implementation or test task is created from this partial evidence. No live Goal Memory PostgreSQL/Kaggle/provider/deployment action was performed.

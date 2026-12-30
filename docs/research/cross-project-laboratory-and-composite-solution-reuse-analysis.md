# Cross-project Component discovery, composite solutions and safe forking

| Field | Value |
|---|---|
| Task | GM-0567 / P1 / [ANALYSIS] |
| Status | Accepted source-grounded analysis; architecture and implementation remain separate |
| Date | 2026-12-30 |
| Canonical source | `onedayonemasterpiece/goal-memory-mcp`, `main` |
| Source checkpoint | `a638f2265242d4dddfa08d7e7dd223fd958c3bb3` |
| Parent architecture | GM-0531, `docs/design/component-discovery-and-solution-reuse-contract.md`, blob `4740a7a07fca6ce3de849ca6ba3215404433e99e` |
| Main consumer | GM-0566, minimal laboratory/prototype and graduation architecture |
| Implementation owners | GM-0539 Component Catalog; GM-0547 procedural-skill catalog extension; GM-0303–0310 Memory/retrieval |

## 1. Executive conclusion

Goal Memory already has the right two-representation design for reusable knowledge:

1. **Component Catalog** is the typed, revisioned control-record surface for a capability, its exact contract/source revision, ownership, constraints, relations and validation evidence. Its intended tools are `component.search`, `component.get` and the owner-curated `component.record`.
2. **Solution Memory** is an evidence-backed narrative written through the existing `memory.append` and retrieved through `memory.search`. It explains what worked, the problem solved, applicability, boundaries and limitations.

These are complementary, not competing catalog options. Typed Component records answer “which exact capability revision is this?”; narrative Memory helps discover a prior solution when the current problem uses different words. A Memory hit is not a typed capability, a verified fact, a permission grant or an owner decision. A Component card is not a semantic-fit verdict or permission to access its source.

**No new registry, store, search index, service, crawler, copy/fork tool or background synchronizer is justified.** The current Component model already has immutable revisions, ownership/scope, typed evidence, lifecycle, source pins, bounded relations (`depends_on`, `composes_with`, `implements`, `compatible_with`, `derived_from`, `supersedes`) and a composition-manifest pattern embedded in the design artifact.

Two concrete contract boundaries need to be made explicit in GM-0566 before implementation:

- The accepted `component.search` contract searches only the caller's own global cards when `project_id` is omitted, and the caller's global cards plus one exact project when it is supplied. It therefore does **not yet express a single search across every project to which the same principal currently belongs**. The revised Memory search contract already defines that multi-project default for project/role Memory. Align the Component search semantics if cross-project Component discovery is a required consumer capability; do so inside the existing API and current membership boundary.
- A composition manifest can describe a set of exact component revisions, but the base card contract does not fully prescribe a separately discoverable top-level composite/bundle identity or the exact revision semantics of each `derived_from`/nested-component reference. Prefer one ordinary composite Component card plus an immutable, version-pinned manifest artifact; specify the exact nested pins and lifecycle rules in GM-0566/GM-0539 rather than introducing a bundle registry.

A fork is not a special privileged catalog operation. It is a new Component identity and ownership/revision history, created by an authorized maintainer in the destination project, with an exact `derived_from` reference to the donor revision. Actual repository copying, branch/worktree creation, dependency updates, secret/config provisioning and external actions use the destination project's existing authorized tools and policies. Reading a donor card never grants any of those permissions.

The existing task owners cover the required work: GM-0566 integrates this analysis and must decide the minimum normative model; GM-0539 implements the base typed Catalog; GM-0547 extends that same Catalog with the `procedural_skill` kind; GM-0303/0305/0306 and GM-0309/0310/GM-0504 retain Memory and retrieval ownership; GM-0501/0507 retain contract/security regression tests. No new child task is necessary at this analysis stage.

## 2. Source pins and evidence boundary

All repository content below was read from the canonical default branch at source checkpoint `a638f2265242d4dddfa08d7e7dd223fd958c3bb3`. Blob identifiers are included so later reviews can distinguish a stable source version from the mutable branch name.

| Source | Current blob | What it establishes |
|---|---|---|
| `docs/design/component-discovery-and-solution-reuse-contract.md` (GM-0531) | `4740a7a07fca6ce3de849ca6ba3215404433e99e` | Typed Component vs narrative Solution Memory; global/project scope; card fields and relations; fixed search/get/record semantics; manifests; evidence levels; no-fit/UNKNOWN; lifecycle; examples and implementation crosswalk. |
| `docs/design/memory-tool-contract.md` (latest GM-0552-aligned contract) | `0c2b4326d488dccbe5514811aab5b35bf017ec71` | Three Memory scopes, authenticated append, source provenance and idempotency; default search over every currently authorized project when no `project_id` filter is supplied. |
| `docs/design/security-model.md` (GM-0108) | `77f80a6ecd40b962a763973c38880fe2933a16f0` | Server-derived principal; tenant/project relations; per-operation current membership checks; role labels are not ACL. |
| `docs/design/access-control-tool-contract.md` (GM-0523) | `dfc749f4ea1571c32e982d3d84170bb32d35721d` | Fixed membership list/grant/revoke boundary; tenant derived through selected project; project permission and current-revision/idempotency behavior. |
| `docs/design/control-tool-contract.md` (GM-0112) | `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143` | Typed mutation envelope, server-derived identity, project-scoped idempotency, exact revisions, provenance, immutable entity history and security rules. |
| `docs/research/tenant-first-project-provisioning.md` (GM-0526) | `9f9cd676cf9f4490945cb018626beb66723b7df7` | Initial project is provisioned through trusted bootstrap; an empty tenant is not itself a project authorization context. |
| `docs/research/memory-source-connectors-and-ingestion.md` (GM-0533) | `19a9111667141fe27d944f4b0df59e8b152a884d` | Read through the source-native authorized connector; store concise knowledge and exact typed source refs, not mirrored repositories, credentials or logs. |
| `docs/research/security-boundaries.md` | `45021629ee40e0a970a368064a08504d6f543d36` | Cross-project/tenant non-disclosure, role-key non-authority, secrets and source-reference safety; live enforcement remains unverified. |
| `src/goal_memory_mcp/runtime.py` | `0468698095d2ee5ffc23864b26e73461c5c6bc4b` | Executable runtime currently registers only `goal.bootstrap`. |
| `src/goal_memory_mcp/server.py` | `e44b012a3239c45a32ace60a695caed02b4fe0f0` | Minimal server shell; not an implemented Component or Memory tool surface. |
| `src/goal_memory_mcp/migrations.py` | `8b52c3636e92538511cbf9cfa33b03aaecec8b8d` | Ordered Goal Memory-owned migration loader; the current tree contains runtime-identity and Goal-record migrations, not Component Catalog or Memory tables. |
| `docs/IMPLEMENTATION_TASK_REGISTER.md` | `f5fdfbca80276bfae1bcc6e6d483454561a70628` | GM-0539/0547/0566/0567 and existing Memory, membership, retrieval and test ownership. |

The distinction is important: **the accepted contracts are design evidence, not implementation or target evidence**. Current source inspection found no runtime registration of `component.search/get/record` or `memory.append/search`, no Component Catalog migration and no Memory persistence/index migration. The registered executable tool list is exactly `("goal.bootstrap",)`. No live Goal Memory PostgreSQL, authenticated multi-project query, source repository access, provider, RKB runtime or deployment was exercised here. Those behaviors remain UNKNOWN until their assigned implementation and target gates return evidence.

## 3. Typed Component records and narrative Memory solve different retrieval problems

### 3.1 Component Catalog

A Component has a stable opaque `component_id` and immutable revisions. Consumers pin `component_id + revision`, never an implicit “latest”. Each revision records known, relevant facts: kind and purpose; owns/excludes boundaries; input/output and interface contracts; exact dependencies and composition relations; runtime and non-secret configuration references; resource/failure/recovery constraints; source project/repository and exact source pins; typed evidence refs; evidence level; and lifecycle/supersession state.

The base contract distinguishes **evidence level** from **lifecycle status**:

| Evidence level | Minimum meaning |
|---|---|
| `observed` | Source/artifact was inspected; behavior is not established. |
| `tested` | A reproducible test is attached to the exact source/version; identify its test class. |
| `verified_in_use` | Real consumer/environment operation is supported by its native receipt and same-run readback. |
| `production_verified` | The exact revision has evidence from the named production or production-like target. |

Lifecycle is separately `active`, `deprecated`, `superseded` or `withdrawn`. A stale pin or incident can require revalidation; time passing alone does not rewrite history. “Production verified” does not establish that a different destination has installed or accepted the same revision. A model or author cannot promote a card by writing an evidence label.

### 3.2 Solution Memory

Solution Memory is a narrative written only after a reusable as-built outcome has sufficient evidence. It uses existing `memory.append` with typed source refs and one existing scope: `global`, `project` or `role`. It does not get a new “solution” scope, table or writer. It preserves actual flow, prerequisites, owns/excludes, exact source/test/runtime receipts, known failure and recovery, cost/resource observations, and explicitly unmeasured/UNKNOWN aspects.

The scopes are not interchangeable:

- `global` is private to the authenticated principal, suitable for that principal's cross-project reuse. It is neither public nor automatically shared with the tenant or other principals.
- `project` is limited to the exact project and its currently authorized members.
- `role` is a retrieval/accountability label inside an authorized project. It is never an access-control grant.

A Solution Memory hit is context. Re-open the exact source and its current evidence before recommending reuse. If the source is inaccessible or stale, preserve the ref and report that limitation/UNKNOWN. Never infer “verified” from a memory author label or historic receipt.

### 3.3 Retrieval responsibilities

| Consumer question | Correct path | Why |
|---|---|---|
| “Find a capability with this interface and show the exact revision, owner, constraints and evidence.” | `component.search` → `component.get` | Typed identity, bounded fields, exact revision and lifecycle. |
| “How did we solve this class of problem, and what caveats mattered?” | `memory.search` → open exact source refs | Narrative and paraphrase-friendly context; not a typed version registry. |
| “Is this candidate safe and compatible in this destination?” | Agent/reviewer checks exact source, interface, runtime, ACL, permissions, resource and evidence against current Goal/Task | The catalog returns facts, not an automatic fit verdict. |
| “Can I use the donor's account, credentials, data or private repo?” | No; separately obtain destination authorization and configuration | Discovery is descriptive only and never grants authority. |

Storing typed cards as prose and relying on FTS to retrieve the correct revision loses exact identity, relation integrity and lifecycle filtering. Conversely, searching only typed cards misses useful narratives expressed in different domain terminology. Keep the two existing APIs distinct and cross-link them with typed refs.

## 4. Authorization: what “across all projects” actually means

The accepted security model uses a trusted principal and separate tenant, tenant-membership, project and project-membership relations. Every request derives the actor from authenticated transport context; the client-supplied `project_id` is a selector, not proof of permission. Tenant context is derived by resolving that exact project. Membership is rechecked on each request; a committed revoke must deny the next authorization decision.

| Candidate location | Who may discover/read it under accepted design | What does **not** grant access |
|---|---|---|
| Principal-owned global Component / Memory | Only the same authenticated principal in that principal's global namespace | Same tenant, same role name, same organization, a guessed ID or another principal's global card |
| Project-scoped Component / Memory | A principal with current authorized membership in that exact project; project scope may be used across Goals inside that project | Membership in a different project, a role key, knowing the project ID, or tenant membership alone |
| Multiple project-scoped records for one principal | Only the projects where that principal has current membership; each project is independently authorized | The fact that the principal can access one project does not imply access to sibling projects |
| Same-tenant sharing between two principals | Only where the recipient has explicit current project membership (or another separately accepted sharing rule); tenant owner can administer membership through the accepted control path | Tenant membership by itself is not a blanket catalog-wide share and never creates cross-tenant access |
| Public/world catalog | Not supported | No “global” label, card link, manifest or Solution Memory entry makes content public |

The first Component Catalog slice deliberately has only `global` and `project` scopes. It does not define a fourth tenant-wide or world-wide component scope. A project-scoped card can be visible to multiple principals who are members of that same project; it does not thereby become visible to every tenant member or all projects owned by the tenant.

**Cross-project gap:** GM-0531's current `component.search` input has one optional exact `project_id`. With it, search is the caller's own global cards plus the selected authorized project. Without it, search is only the caller's own global cards. There is no accepted parameter/default that enumerates all projects currently accessible to the principal. Thus a principal who belongs to both Project A and Project B can search A and B separately, but cannot currently issue one catalog-wide cross-project query. The same principal's global cards are available across both. This is narrower than the current GM-0552-aligned `memory.search`, whose `project_id` omission searches project/role entries in all projects currently authorized to the principal, with authorization rechecked per project.

**Recommendation for GM-0566:** decide whether Component discovery must align with Memory's default all-authorized-project behavior. For the stated “discover previously tested work from another authorized project” consumer, it should: with no explicit `project_id`, search the principal's own global records plus project records in every currently authorized project, applying current membership before producing hits, counts or snippets. An explicit project filter narrows the result and never widens access. Keep the response bounded and make truncation/partial authorization or store failures explicit rather than returning a false no-fit. The exact paging/result envelope is an implementation detail for GM-0539 after the architecture decision; do not add a separate search service or ACL cache.

This means:
- Same principal, projects A and B: cross-project component reuse is allowed only if current membership exists in the source project; destination work still needs authorization in B.
- Different principals, same tenant: the recipient can see project A's card only with active A project membership. A tenant-owner role does not silently grant the recipient membership in every project.
- Different tenants: no access unless a new explicit owner-approved cross-tenant sharing design is accepted; none is part of the current contract.
- Principal-global: reusable by that principal across projects but remains invisible to another principal.

**Implementation caveat:** the tenant/project membership model and `membership.list/grant/revoke` are accepted contracts but remain implementation/target work under GM-0524, GM-0015/0016 and related gates. The analysis does not claim that current production membership queries or revocation enforcement run.

## 5. Composition: one composite Component plus an immutable manifest

The existing Component contract already permits a card kind and relations such as `depends_on`, `composes_with`, `implements`, `compatible_with`, `derived_from` and `supersedes`. It also prescribes a composition manifest embedded in the design artifact, containing the Goal/Task revision and criteria, selected exact Component revisions, evidence levels and source pins, reuse/adapt/pattern mode, adapters, data flow, dependencies, runtime/security boundaries, owner, validation/rollback, incidents and UNKNOWNs.

This is sufficient to avoid a new composite-bundle database or registry. For a reusable multi-component stack, the most discoverable minimal pattern is:

1. One ordinary top-level Component card with a clearly typed composite/bundle kind, its own stable `component_id` and immutable revisions.
2. A version-controlled composition manifest referenced by that card's exact revision and artifact digest.
3. Exact nested pins for every constituent Component ID/revision, repository commit, interface/schema version, model/runtime/dataset fixture version (only where relevant), plus typed `composes_with`/dependency relations.
4. An independent evidence level and validation receipt for the composite itself. Its evidence is **not** the maximum or sum of constituent evidence. A tested component plus another tested component does not prove that the assembled bundle works.

The manifest should contain the items already implied by GM-0531, made explicit for multi-system reuse:

- Goal/Task/criterion context and named destination consumer;
- constituent Component IDs and immutable revisions, exact repositories/commits/packages and source-artifact hashes;
- each interface and version, data/control flow and trust boundary;
- supported runtime/placement and non-secret configuration placeholders or secret-manager references (never secret values);
- test fixtures, dataset/document provenance and whether they are synthetic, sanitized or live;
- allowed/denied side effects, identities/permissions and rate/cost/resource assumptions;
- setup, run, validation, teardown and rollback recipe;
- known failure modes, partial results, recovery/reconciliation behavior and incident refs;
- evidence class/level for each constituent and the bundle-level integration proof; unresolved compatibility and target UNKNOWNs.

### Representation options

| Option | Assessment |
|---|---|
| A separate persistent Bundle/Lab registry | Reject. It duplicates Component identity, revision, relations and Task/Goal artifact ownership without a demonstrated consumer that cannot use them. |
| A composite Component with exact nested revision pins and manifest ref | Preferred when the bundle itself is reusable and discoverable as one capability. Reuses `component.search/get/record` and existing relations. |
| A manifest embedded only in one architecture document with no discoverable Component card | Suitable for a one-off Goal design or a `pattern`; insufficient when multiple Goals must independently discover and reuse the whole bundle. |
| Narrative Solution Memory only | Useful as semantic discovery context and lessons learned; insufficient as the authoritative exact component/dependency revision set. |

If the base Component schema's `component_kind` and relation payload cannot faithfully express a composite card and exact nested revision pins, GM-0566 should specify the smallest compatible addition to GM-0539. Do not infer this as implemented from the contract. Do not create a second manifest database: the canonical manifest remains a source-controlled artifact, referenced by the Component revision.

For a simple adapter with one independently useful boundary, use one ordinary Component and no artificial composite wrapper. A large stack is composite only when it has a distinct consumer-visible capability, compatibility boundary and independently testable setup/run/validation contract.

## 6. Reuse, adapt, fork and revalidate

### 6.1 Reuse

A destination Task performs a bounded discovery workflow:

1. Search the Component Catalog and narrative Memory within the authenticated principal's authorized scope; record the actual query/scope and any limitations.
2. Open the exact selected Component revision with `component.get`; then open its exact repository/artifact refs using the authorized source-native reader.
3. Compare interfaces, runtime, dependencies, identity/ACL, data classification, allowed effects, costs/resources, lifecycle/incident state and evidence freshness against the destination Goal/Task.
4. Write the destination composition manifest with `mode=reuse`, exact pins, compatibility rationale, destination owner, test/revalidation plan and unresolved UNKNOWNs.
5. Execute only through destination-authorized credentials, project access and runtime. Donor access or evidence is not transferred.

A new upstream revision never silently changes an existing manifest or in-flight Task. If a pinned source changes, the destination keeps its prior revision and receives a specific compatibility/revalidation decision before adopting a new pin.

### 6.2 Adapt

Use `mode=adapt` where a donor Component supplies a reusable boundary but the destination requires a deliberate implementation delta: provider/API adapter, data mapping, auth model, runtime, schema or recovery behavior. Record the donor revision, exact changed interface/config/code, retained versus replaced guarantees, and new differentiating tests. Donor tests prove only the donor pin; they do not prove the adaptation.

### 6.3 Fork

There is no dedicated `component.fork` tool in GM-0531. The safe fork is expressed through the normal owner-curated `component.record` create path plus an independently authorized source-repository operation:

1. The destination project maintainer (or principal owner for a principal-global record) has current permission to create the destination card and access the destination repository.
2. Read the donor card's exact revision and its source refs only if authorized in the donor project. Verify that every upstream source/constituent is actually available; an inaccessible source is UNKNOWN, not permission to copy.
3. Create a **new** Component identity in the destination scope. Preserve the exact donor `component_id + revision` as `derived_from` provenance; never reuse the donor ID or revise its record.
4. Copy/fork/adapt source through the destination's normal authorized Git/project workflow into a separate repository or isolated worktree. Record the new commit and artifact hashes, ownership, changed contracts/config/permissions, removed donor-only assumptions and destination interface.
5. Create a new immutable Component revision and a destination manifest that pins both donor lineage and new constituent/source revisions. Add the new test/runtime evidence and explicit known gaps.
6. Revalidate changed dependencies, interface compatibility, security/ACL, schema/data, failure/recovery and side effects before promoting the child card's evidence level.
7. Monitor upstream changes as source-pin drift. A donor update is a new candidate for review; it never overwrites the fork, silently rebases it or removes its historical provenance.

Never copy tokens, cookies, passwords, private keys, provider sessions, production data or private customer payloads into a fork, catalog card, manifest, memory or source tree. Use non-secret configuration placeholders and destination-owned secret references. A prior donor permission or runtime authorization cannot be reused in the destination. A fork that only captures a design principle without a portable implementation is a `pattern`, not a reusable code Component.

### 6.4 Evidence and freshness

The donor's level remains attached to its exact revision. The fork gets its own evidence level. For example, a donor's `production_verified` card can yield a new fork that is only `observed` until the fork's own source is inspected/tested. A component's unit/contract tests do not establish bundle integration, live provider permissions, data correctness or production operation. A composite must have a validation receipt for the exact manifest and nested pins.

When the source or a critical dependency changes, report the exact stale pin and reason as `revalidation_required`. Do not silently downgrade unrelated historical revisions or claim current validation because an old Memory entry still exists.

## 7. Worked end-to-end cases

### Case A — Reuse a social-platform read adapter from Project A in Project B

**Donor state:** Project A owns a read-only social-platform adapter Component, revision 4, with a precise API contract, request/response schema, pagination behavior, source commit, read-only side-effect boundary, rate-limit behavior, tests and a provider receipt. The card's real evidence level may be `tested` or `verified_in_use`, depending on its attached proof; it must not be guessed.

**Discovery and authorization:** the destination agent searches by the problem/contract, not by a copied project name. If the same principal is currently a member of A and B, a multi-project Component search can return the A card once the GM-0566/GM-0539 search-scope gap is resolved; under today's accepted search contract the caller must explicitly search A. If the destination principal belongs only to B, the A card is not visible merely because A and B share a tenant. A principal-global card is visible only to its owning principal.

**Application:** open exact revision 4 and its pinned source; compare API version, runtime, current provider permission, account/test tenant, data classification, rate quota and side effects. Add a `reuse` manifest row to the B Task with exact Component/source pins and required B-owned config refs. Use B's own permitted identity and source access. Donor `verified_in_use` does not prove that B's account has the same scopes or that B has accepted the result.

**Evidence:** if only contract/unit fakes were checked, the destination evidence remains synthetic/tested. A provider call and same-run readback is needed for `verified_in_use` on the destination. If provider access cannot be established, retain UNKNOWN and continue with independent local tests.

### Case B — Fork an RKB CLI + PostgreSQL integration testbed

**Donor state:** Project A has separately pinned Components for the RKB CLI wrapper and the permitted PostgreSQL boundary, plus a testbed composition manifest. It records exact repo commits, CLI version, DB/schema interface, auth boundary, supported read/write operations, test fixtures and recovery behavior. RKB is the donor/source project in this example, not Goal Memory's production runtime or PG owner.

**Discovery:** a principal with current membership in A can inspect the cards, manifest and exact sources. Project B's members cannot see the donor private source by project or tenant name alone; they need actual membership in A or a separately accepted source-sharing permission. A component card does not provide repository, database, notebook, account or dataset access.

**Fork into B:** a B maintainer creates a new composite or testbed Component ID with `derived_from` pinned to the donor composite revision and exact nested donor IDs/revisions. The repository code is forked/copied only using B's normal authorized Git route into a B-owned repo/worktree. Replace project-specific auth/config with B's non-secret settings and B-owned secret references. Use synthetic/minimal fixtures with precise provenance; do not download or copy production DB blobs or customer data. Record changed code and contract pins as the child card's new revision.

**Revalidation:** prove B's own CLI invocation, DB adapter contract, migration compatibility, rollback and lost-ACK behavior with deterministic synthetic adapters first. If a real B-owned database is later used, capture exact target operation IDs and same-run readback. The donor's testbed evidence remains attached only to A's revision; B's fork cannot inherit `verified_in_use` or `production_verified`.

### Case C — Reuse or selectively fork inference + RKB CLI + PostgreSQL as one solution

**Composite identity:** create one discoverable top-level composite Component for the specific consumer-visible capability, not a generic “everything” bundle. Its immutable revision references exact nested Component IDs/revisions for (i) model/inference runtime and model version, (ii) RKB CLI adapter and repo commit, and (iii) PostgreSQL interface/schema/allowed-operation contract. A versioned source-control manifest fixes the data flow, interfaces, runtime, configuration references, fixtures, permissions, setup/run/test/teardown, resource assumptions and recovery path.

**Whole-stack reuse:** a destination Task can open the top-level Component and exact manifest, then inspect each selected constituent revision. It compares current model/runtime version, target database interface, auth and data-classification boundaries and checks every source pin. Only after compatibility review does it add the exact composite revision to its own Goal/Task manifest. A whole-bundle evidence claim requires an integration result for the whole pinned stack; constituent evidence is not compositional proof.

**Selective fork:** if Project B needs a different model provider but the same CLI/PG boundaries, create a new top-level Component identity derived from the exact donor composite revision. Preserve donor nested pins; replace only the model component with B's own exact revision and show the delta in the new manifest. Keep CLI/PG components only if their contracts and destination permissions remain compatible. Revalidate the substituted inference boundary and the end-to-end data flow; do not silently rewrite the donor bundle or claim the donor's end-to-end receipt applies to B.

**No-fit/pattern outcome:** where a constituent is only a design/pattern or its runtime/source cannot be opened, say so. The bundle stays `observed` or UNKNOWN at the applicable boundary; it is not marketed as a ready-to-deploy or production-verified solution.

## 8. Retrieval quality, freshness and no-fit

The two retrieval paths need one shared evaluation plan, not another search index:

- Build a small labeled set from real architecture/design Tasks. Each question has expected Component revisions and/or Solution Memory IDs, including blind paraphrases that omit project, repository, filename and internal Component IDs.
- Include multilingual queries and terminology changes (for example “model invocation wrapper” versus “inference runtime”), dependency-stack queries and specific failure/recovery use cases.
- Include hard negatives that are semantically similar but incompatible by auth model, runtime, side effects, database schema, provider, data class or licence/ownership.
- Measure Recall@K/hit@K and MRR for typed Components and narrative solutions; precision and harmful near-neighbor selection; exact revision/source-pin fidelity; lifecycle/staleness warnings; no-fit versus source-unavailable UNKNOWN; truncation/incomplete-scope handling; and zero cross-principal/project/tenant leakage.
- Record dataset/query-set revision, searched project scopes, current membership snapshot semantics, result denominator, retrieval mode, latency, failures and negative cases. Derive acceptance thresholds from a measured baseline, not an arbitrary number of cards or a few smoke questions.
- When a Component/Memory source is unavailable, an index or project enumeration is incomplete, or a search was truncated before the relevant authorized set was fully covered, return an explicit partial/unavailable/UNKNOWN result; never convert it into “no matching solution.”

This work belongs to existing GM-0310 and GM-0504 retrieval evaluation, with GM-0501/GM-0507 covering typed API/auth/security/fault regressions. It does not warrant a second retrieval-evaluation task.

## 9. Implementation and task ownership crosswalk

| Existing task/contract | Responsibility and disposition |
|---|---|
| GM-0531 accepted Component/Solution Memory contract | Keep the two existing representations and evidence/ownership rules. GM-0566 should record the precise multi-project Component search and composite-manifest clarifications as normative follow-up to this finding. |
| GM-0539 P1 OPEN | Owns typed Component Catalog persistence, immutable revisions, `component.record`, bounded `component.search`, exact `component.get`, authorization and synthetic tests on the existing Goal Memory PG/domain-event boundary. Extend this task only after GM-0566 accepts the exact multi-project/composite contract. |
| GM-0547 P1 OPEN | Add `procedural_skill` as a Component kind/metadata within GM-0539's same Catalog. Do not add a separate Skill database, catalog or search index; ensure the revised search scope does not bypass owner-controlled source/policy metadata. |
| GM-0303/0305/0306 | Own narrative Memory append, lexical retrieval, scopes, source provenance and lifecycle; retain the GM-0552 cross-project authorized default for `memory.search`. |
| GM-0308/0309/0310 and GM-0504 | Own the optional vector/hybrid branch and measured retrieval quality. Typed Component lookup must remain possible without BGE; do not make lexical/catalog access wait for vector readiness. |
| GM-0108/GM-0523/GM-0524 | Own trusted principal, project/tenant membership model, fixed membership APIs and current authorization. Project enumeration for all-project search must come from this canonical membership authority, not a cache or caller-asserted tenant/project list. |
| GM-0112 | Own expected-revision/idempotency, typed source refs, actor derivation and domain-event receipt for Component writes. No second revision journal or idempotency ledger. |
| GM-0566 P1 OPEN | Integrate the lab/reuse/fork findings into the minimum architecture and decide the normative multi-project search behavior, top-level composite card, exact nested pins and any required GM-0539 task amendment. Do not start implementation before its accepted architecture. |
| GM-0501/GM-0507 | Add synthetic contract, revision, permission-denial, non-disclosure, stale-pin, replay/conflicting-digest, unavailable-source and cross-project/cross-tenant isolation cases; live authorization remains separate. |

**No new child task was created.** GM-0566 is the explicit next architecture owner for the newly clarified Component search and composite identity boundary, and already depends on GM-0567. GM-0539 is the implementation owner for the typed catalog, GM-0547 for the skill-kind extension, and the existing Memory/retrieval/security tasks cover the associated write, search and tests. Creating an implementation task before GM-0566 accepts the architecture would violate the existing GM-0566 implementation gate and create speculative duplicate work.

## 10. Decision and acceptance boundary

The smallest supported decision is:

1. Keep Component Catalog and Solution Memory distinct, connected and inside the existing Goal Memory-owned PostgreSQL/MCP boundary.
2. Extend the existing bounded `component.search` contract to resolve the authenticated principal's own global plus currently authorized project cards across projects when the user requests cross-project discovery (the default/no-`project_id` behavior should align with the existing Memory contract); explicit filters may only narrow.
3. Represent reusable multi-component solutions as an ordinary composite Component card with exact nested revision pins and a version-controlled manifest artifact. Use a simple Component for a simple independent capability; use a manifest without a catalog bundle only for one-off Goal-local design or a pattern.
4. Fork by creating a new destination-owned Component identity with exact `derived_from` provenance and independently authorized source work; never mutate the donor, copy credentials or inherit its evidence level.
5. Use existing GM-0310/0504 gold-set evaluation and GM-0501/0507 contract/security tests. Do not add a new service, store, queue, scheduler, crawler, index, worker, background sync or promotion workflow.

**Accepted as GM-0567 analysis only.** This does not implement `component.search/get/record`, Memory append/search, a catalog migration, project membership, repository forking, RKB integration or live provider behavior. The registered runtime tool list remains only `goal.bootstrap`; production PostgreSQL/auth, source-reader authorization, cross-project search, component persistence and deployment remain UNKNOWN pending the existing implementation and live-acceptance tasks.

**Read-back receipt:** canonical `main` readback returned this complete 269-line artifact (37,608 characters) with blob SHA `fa6f2b52ad861671e8b44b7da9b2c4d5cd211dfd`; the artifact is accepted for GM-0567's analysis criteria. The publication commit was `7aeeb60feab47221f22624b129daa8d324701fbd`.

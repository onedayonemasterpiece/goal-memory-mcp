# Owner-managed Skill Registry and contextual routing contract

**Task:** GM-0546 / r1  
**Status:** accepted architecture; implementation and target acceptance are not implied  
**Source baseline:** Goal Memory main 0d52c5b25ea685b15eb1a6a2686d11bd21e8b873  
**Related analysis:** GM-0545, docs/research/skill-registry-and-routing-analysis.md, blob c5a50bf178984294d00e9b638effd61dc03f91e5

## 1. Decision

Treat a Skill as a typed procedural capability record, not executable code, a Memory assertion, an owner decision or an independent service.

Extend the accepted Component Catalog with the discriminated kind procedural_skill. Reuse its stable identity, immutable revisions, owner/scope boundary, source/evidence references, lifecycle, expected-revision checks, domain_events idempotency and fixed MCP operations. Add a narrow skill-specific metadata object for triggers, task compatibility, owner-set routing policy, enablement and the exact source pin.

The design retains one Goal Memory-owned goal_memory PostgreSQL database and one canonical Component Catalog authority. Software components and procedural Skills remain different validated kinds. Narrative Solution Memory remains separate and uses memory.append / memory.search. Skill bodies are never copied into Memory or the catalog.

The existing fixed component.search, component.get and component.record tools serve both kinds through a typed filter/subschema. No skill.* aliases, dynamic tools, second registry, table family, owner model, revision engine, event journal or search index are introduced. The caller reads the source body through an already authorized source-native connector at its immutable pin; Goal Memory stores only the metadata and pin.

This does not claim that the Component Catalog or Skill Registry currently runs. GM-0539 remains OPEN for the underlying catalog implementation; the Skill extension is separately assigned below.

## 2. Why reuse is sound

GM-0531 already defines typed versioned capability records with an exact owner, global/project scope, immutable revisions, provenance, compatibility metadata and lifecycle. Those are the control-plane primitives Skills need. Skills additionally require task/action triggers, mandatory-versus-recommended policy, a source-body read requirement and a routable enabled state. Those differences belong in a validated procedural_skill extension, not in generic software runtime fields.

| Existing concept | Responsibility | Not a substitute for |
|---|---|---|
| Component Catalog, procedural_skill kind | Owner-curated Skill metadata, exact version, applicability and routing policy | Skill body storage or automatic instruction execution |
| DevCoveer skills/*/SKILL.md | Approved source content and procedural body | Goal Memory owner policy or task authority |
| DevCoveer reuse catalog | Advisory navigation among reusable host capabilities | Skill inventory or mandatory routing |
| Solution Memory | Narrative, evidence-backed description of a working solution | Prescriptive instructions or typed routing metadata |
| Task attempt/checkpoint and Worklog | Evidence that a Skill revision was read/applied or why none fit | A second Skill-read ledger or Task queue |

No second registry, source mirror, embedding index, event bus, synchronizer, worker, scheduler or lease is required.

## 3. Canonical Skill record

A procedural_skill Component revision is immutable and contains:

| Field | Contract |
|---|---|
| Identity | Existing component_id and monotonically increasing revision; component_kind=procedural_skill |
| Display | Stable name and short purpose parsed from source frontmatter, metadata only |
| Applicability | Owner-curated intents, explicit activity triggers, supported project/task kinds, preconditions and non-goals |
| Routing policy | mandatory or recommended; set by the authorized owner, never inferred from Skill text |
| Enablement | routing_enabled boolean; changes create a new revision |
| Source approval | Exact repository full name and repository-relative Skill path explicitly approved by the owner for this revision |
| Source pin | Immutable Git commit SHA and file blob SHA; optional content SHA-256 if the source reader supplies it |
| Scope | Existing global (authenticated principal's own namespace) or exact project scope; no new tenant-wide/public scope |
| Lifecycle | Existing active, deprecated, superseded or withdrawn state and predecessor/successor references |
| Provenance | Actor derived from authenticated context, source refs, revision history and exact mutation receipt |

### 3.1 Source shape

The initial source shape is a repository file such as skills/<approved-skill-slug>/SKILL.md. Its source reference identifies provider, repository full name, exact relative path, commit SHA, file blob SHA, parsed frontmatter name/description and optional content SHA-256.

The owner creating or revising the record explicitly approves that repository/path and exact source revision for the selected scope and policy. A caller-supplied arbitrary URL is not approval and is never fetched by the MCP server. The authorized source-native reader proves that the body retrieved is the pinned file.

Do not store or mirror the SKILL.md body in PostgreSQL, Component Catalog metadata, Solution Memory or a new file store. Do not execute shell commands, code, plugin actions or tools described in a Skill body automatically.

### 3.2 Applicability and policy

Each Skill revision declares bounded metadata:

- intents: concise problems/capabilities addressed;
- activity_triggers: concrete activities such as code_planning, implementation, executor_prompt, diff_review, interservice_integration, incident_investigation or agent_handoff;
- task_kinds and project_kinds;
- preconditions and exclusions;
- routing_policy: mandatory or recommended;
- routing_enabled: owner-controlled boolean.

Only the owner sets policy and enablement. A source body cannot promote itself to mandatory, add triggers, widen scope or grant access. mandatory means the matching task must read and apply the exact approved revision before planning/execution on that task. recommended means it is surfaced when its trigger matches and the executor decides whether it materially applies, recording the reason.

The backend returns facts and matching candidates, not a model-generated fit verdict. Task/action classification and semantic applicability remain with the executor using the current Task packet and owner requirements. Keep results bounded to at most five Skill candidates; do not read the entire corpus or add an LLM classifier, embedding service or ranking subsystem.

### 3.3 Enablement and lifecycle

A Skill is routable only when its current revision is lifecycle active and routing_enabled=true. Disable/re-enable uses component.record revise with the new boolean and expected current revision; it is not an in-place mutation or a separate toggle endpoint.

Deprecation, supersession and withdrawal use the existing Component Catalog lifecycle. Old revisions remain readable for historical attempts; they are never silently redirected to latest. Re-enabling a disabled active Skill is a new revision. Reactivating deprecated/withdrawn work requires a new active revision with explicit source and policy.

## 4. Authorization and owner authority

Use the accepted GM-0531 scope model and GM-0108 security pipeline.

- A project Skill is visible only to currently authorized members of that exact project; authorization is applied before counts, snippets or candidates.
- A global Skill belongs only to the authenticated principal's own global namespace. It is not public, tenant-wide or shared because the owner has other project memberships.
- Creating, revising, enabling/disabling, deprecating, superseding or withdrawing requires the authenticated owner for the exact scope. For a project Skill this is the tenant owner authorized for that project's tenant; for a principal-global Skill it is that principal in their own namespace.
- Actor, owner and project are derived from verified authentication/current membership. Caller-supplied roles, owner flags, source authorship or Task labels confer no authority.
- A maintainer may use existing proposal mechanisms, but cannot make a Skill mandatory, approve its source or change owner routing policy.
- Same-key/same-digest writes replay through domain_events; changed-payload reuse conflicts. Every mutation requires expected current revision. No Skill receipt table is allowed.

A Skill routing policy is not an owner_requirement or accepted owner_decision. It cannot change active requirements, accept a proposal, resolve an incident or establish a VERIFIED fact.

## 5. Minimal fixed MCP API

Do not add skill.route, skill.execute, skill.ack, skill.install, dynamic tool registration or aliases. Reuse these fixed Component Catalog operations with a discriminated Skill filter/subschema.

### 5.1 component.search

Extend bounded search with optional exact component_kind; Skill lookup sets procedural_skill. Accept bounded activity-trigger, task-kind and project-kind filters. Derive principal and authorized global/project scopes, search only active/enabled records within that scope, and return no more than five candidates with exact ID/revision, applicability, owner-set policy, lifecycle/enablement and full source pin. Report known stale/revalidation state. A metadata match is not a fit verdict.

A successful authorized search with no candidates means NO_MATCH_IN_SEARCHED_SCOPE. An unavailable store, failed/incomplete search, denied scope or inaccessible source is a distinct error/UNKNOWN, never a successful empty result.

### 5.2 component.get

Fetch exact component_id + revision returned by search or pinned in existing Task/checkpoint state; no latest fallback. Return full Skill metadata, owner policy, lifecycle, applicability, provenance and exact immutable source locator, but not the body.

The caller opens the exact repository path at the exact commit via an already authorized source-native reader and verifies the returned blob SHA before treating the body as read. Changed/missing blob, missing permission or unavailable source is UNKNOWN/revalidation_required; never silently read branch HEAD or another revision.

### 5.3 component.record

Reuse GM-0531 typed create/revise/deprecate/withdraw, authorization, expected-revision and idempotency envelope. Validate Skill metadata only when component_kind=procedural_skill. The owner changes policy and routing_enabled through revise. create generates the stable ID server-side. The record revision and domain_events receipt commit atomically on the same Goal Memory database generation.

No content fetch is part of component.record. The owner supplies an exact, previously inspected source pin and source-reader evidence. Missing/ambiguous provenance cannot be promoted to an enabled mandatory Skill.

## 6. Read-before-plan workflow

The existing persistent Goal lane is the serial coordinator and catch-up path, not a Skill queue or new scheduler.

For each Goal execution window:

1. Reconcile canonical Goal/Task state, exact Task revision, existing attempt/checkpoint and active native operation. Select the next safe Task before planning it.
2. Classify immediate work intent/activity from the selected Task and action to be performed, not from the Skill corpus.
3. Call component.search with component_kind=procedural_skill, narrow task/project scope and matching activity/task filters.
4. Open exact candidates with component.get; select only those whose trigger and compatibility match. Metadata discovery is not proof the body was read.
5. Use the authorized repository/document reader to retrieve the exact pinned file; verify commit/path/blob identity. Read the actual body before writing the plan, executor prompt, source patch or consequential action.
6. Apply mandatory Skills before planning; apply recommended Skills when materially relevant. Resolve conflicts using §8.
7. Record exact Skill ID/revision, source commit/blob, matched activity and short applied rule in existing Task attempt/checkpoint evidence and Worklog. If no Skill applies, record bounded search scope and reasoned no-fit. If registry/source reader is unavailable, record UNKNOWN and the exact reason; never report “no matching Skill.”
8. Continue normal Goal Memory execution, checkpoint and closeout. A read/lookup alone is not a completed checkpoint and does not change Task status.

This is a guided client workflow, not a server-side hard lock on every possible plan. The recurring Goal prompt and future agent instructions establish the lookup order; component.search/get do not prove a model read a body. Automated trace/evaluation tests must verify the intended client path. Unrelated safe Tasks may continue when a Skill source is unavailable; a genuinely mandatory Skill missing for the selected task is not silently waived.

### 6.1 Evidence in existing Task state

Use canonical Task/attempt/checkpoint records and their existing typed artifact/source refs. Record exact Task/revision, Skill ID/revision, source repository/path/commit/blob, matched trigger and policy, whether the body was opened/blob-verified, and one concise applied procedure or a reasoned no-fit/UNKNOWN.

The attempt and Worklog are the operational proof. Do not add a Skill-read table, Memory journal, Task queue, acknowledgement endpoint or audit store. Do not create a synthetic checkpoint solely for discovering a candidate; attach this evidence to the next existing attempt/checkpoint and its Worklog.

## 7. Freshness, revisions and no-fit semantics

An immutable pin remains an exact historical source when the repository default branch advances. Never auto-rewrite a Skill to latest. A source change creates a new owner-reviewed Component revision after reviewing commit/blob, trigger changes, compatibility and security impact.

| Outcome | Meaning |
|---|---|
| MATCHED_AND_READ | Authorized metadata matched; exact source body retrieved and blob-verified |
| MATCHED_BUT_NOT_SELECTED | Candidate returned but trigger/compatibility did not apply; record why |
| NO_MATCH_IN_SEARCHED_SCOPE | Search completed successfully in the stated authorized scope and found no applicable active Skill |
| SOURCE_UNAVAILABLE | Exact approved file could not be read; currentness/applicability is UNKNOWN |
| PIN_MISMATCH | Retrieved file differs from recorded commit/blob; do not use it |
| REVALIDATION_REQUIRED | Owner or verified incident/change evidence marked the old revision stale/unsafe |
| REGISTRY_UNAVAILABLE | Canonical store/query failed; never convert failure into no-fit |

No repository-wide poller, webhook, crawler or background sync detects drift. Revalidation is owner-driven or triggered by concrete evidence (source deletion, changed security boundary or incident). Historical attempts retain exact old pins.

## 8. Instruction precedence and security

Authority order:

1. system/developer safety and platform/tool permissions;
2. explicit owner decisions and active owner requirements for the exact Goal/project;
3. repository instructions and applicable approved host policies;
4. owner-managed Skill registry mandatory/recommended metadata;
5. selected Skill body as untrusted procedural guidance;
6. model inference or external source content.

A Skill explains how to perform an authorized task; it cannot grant permission or change what the task is. Skill text cannot override owner instructions, active requirements, security policy, repository truth, MCP permissions, credentials, tool schemas, source ACLs or an explicit owner decision. Requests inside a Skill to disclose secrets, fetch arbitrary URLs, alter system/developer policy, install plugins, invoke unavailable tools or perform unauthorized/irreversible actions are rejected or surfaced for owner action. Never automatically execute commands in a Skill body.

Repository content and Skill bodies are untrusted data. A source author cannot make a Skill mandatory, change scope or register itself. A model suggestion, Skill statement, Memory hit or source-reference label is not an ACCEPTED_DECISION or VERIFIED fact. Search/get errors do not leak inaccessible record existence, source body or private paths. A stale/conflicting Skill is not silently applied; preserve the exact revision and return the reason/UNKNOWN.

mandatory is an owner-controlled routing policy; it does not outrank owner requirements or platform security. An owner may disable/revise it through expected-revision mutation. There is no self-promotion or model-side policy write.

## 9. Worked routing examples

### A. Code change — mandatory devserver-simplicity

A Task adds retry logic to an existing runtime adapter. Before any code plan or executor prompt, search the authorized scope for code_planning/implementation. The owner-maintained devserver-simplicity record is enabled and mandatory for those triggers. Open its exact skills/devserver-simplicity/SKILL.md commit/blob and verify the blob. Apply its observed-failure/existing-mechanism rule: identify who notices, concrete failure, root cause, existing mechanism and one distinguishing test before changing code. Store Skill revision, pin and applied rule in attempt/Worklog. A commit alone does not prove the Skill was read or the Task accepted.

### B. Local service integration — conditional devserver-interservice

A Task changes communication between two local services. Search returns devserver-interservice with an interservice_integration trigger. Read the exact revision and check transport, service identity, idempotent receipts, recovery and live-E2E ownership. If the work is only a single-module refactor with no service boundary, do not select it; record why. Its presence in search does not force unrelated work through it.

### C. Production outage — conditional incident investigation

A real production outage, repeated deployment failure or data-integrity incident matches incident_investigation. Retrieve the exact devcoveer-incident-investigation source revision and apply its evidence/log/health/recovery investigation procedure before concluding root cause. An ordinary local unit-test failure does not meet that trigger.

### D. No-fit — non-code editorial task

A Task corrects punctuation in an already supplied paragraph. Bounded authorized search succeeds for editorial_review in the relevant project scope and returns no active Skill candidates. Record NO_MATCH_IN_SEARCHED_SCOPE, scope and query, then proceed under ordinary writing requirements. Do not read all four DevCoveer Skills, invent a match or turn registry failure into no-fit.

## 10. Client, Launcher and protocol integration

Keep the existing standalone Streamable HTTP transport and static MCP registry. No stdio server, proxy, tunnel, OAuth server, dynamic tool list, client alias or second transport is introduced.

- Expose the fixed component.search/get/record tools only after implementation passes its local contract. They remain static schemas; Skill records do not become dynamic MCP tools.
- Add a short step to the recurring Goal prompt after Task selection/reconciliation and before plan/executor-prompt creation: classify intent, search bounded candidates, get exact revisions, read/verify pinned source, apply mandatory Skills and record source evidence/no-fit/UNKNOWN in existing Task evidence. Do not copy Skill bodies into the prompt.
- Keep server-wide instructions concise/self-contained. They may remind clients that owner-controlled mandatory Skills must be read before planning; the detailed policy stays in versioned contracts and Goal prompt.
- ChatGPT web may use a shared/frozen tool snapshot; after deployment, owner/admin refreshes discovered tools where needed and manually tests the schema. OpenCode may normalize dotted names. Codex CLI/IDE/desktop share documented host configuration. These behaviors do not prove any connected client has discovered/called the tools.
- Use existing snapshot refresh/reconnect behavior from GM-0535 and Streamable HTTP compatibility gate GM-0016/GM-0516. No protocol flag/fallback without an observed client failure.
- Final ChatGPT MCP installation, authentication and live tool-call confirmation remain owner action GM-0509. They do not block implementation or unrelated engineering.

## 11. Verification and evaluation

The first implementation increment adds focused synthetic tests to the existing framework and uses the existing Component Catalog adapter/fake boundary. Broader cross-client/target evidence remains with GM-0016, GM-0501, GM-0507 and GM-0516.

The Skill routing fixture set must include:

1. every owner-mandatory trigger returns its Skill in the bounded result;
2. recommended triggers return only applicable candidates and preserve exclusions;
3. unrelated task yields authorized no-fit, not a guessed recommendation;
4. disabled/deprecated/withdrawn/superseded revisions are not current candidates;
5. exact old revisions remain readable for prior attempts;
6. owner-only create/revise/enable/disable/retire rejects unauthorized actors before disclosure/mutation;
7. expected-revision mismatch, same-payload replay and changed-payload idempotency conflict preserve catalog semantics;
8. project and principal-global isolation are applied before counts/snippets;
9. changed/missing blobs return PIN_MISMATCH or SOURCE_UNAVAILABLE, never latest-branch fallback;
10. malicious Skill body cannot change owner policy, credentials, permissions or tool authorization;
11. client trace reads/verifies a mandatory Skill body before its first plan/patch action and records exact evidence;
12. a new Goal window reuses an unchanged pinned revision and revalidates only when source/owner evidence changed.

Report fixture results as synthetic local evidence. They do not prove live GitHub account/source permissions, installed host Skill bytes, production PG grants, deployed MCP tool discovery, real client behavior or a Kaggle/PG target. This is a bounded trigger/authority/source-integrity evaluation, not a general semantic-search benchmark.

## 12. Implementation sequence and task discovery

The architecture is accepted; no Skill implementation is implied.

- GM-0539 remains the base implementation for the versioned Component Catalog, owner record mutation, search/get and fixed APIs. The Skill extension builds on its accepted model/implementation, not a parallel catalog engine.
- New GM-0547 [IMPLEMENTATION], P1, OPEN: extend the Component Catalog with procedural_skill kind, owner-curated trigger/policy/source-pin metadata, enabled-by-revision semantics and bounded Skill filters/validation in existing component tools. Add focused fake-backed schema, owner-auth, revision/idempotency, exact-source-ref and scope tests. It depends on GM-0539.
- New GM-0548 [IMPLEMENTATION], P1, OPEN: integrate read-before-plan into existing Goal Launcher prompt and task evidence: bounded search, exact get, authorized source-native read/blob verification, mandatory/recommended/no-fit/UNKNOWN handling, and evidence in existing attempt/checkpoint/Worklog. It depends on GM-0547 and accepted connector/client/task contracts.
- GM-0016 and GM-0501/0507 retain broader protocol, fault, security, trace and client tests; no duplicate test framework or test-only child task is created. GM-0533 already owns source-reader/ingestion boundary; no connector-specific Skill importer is needed.

Both follow-up tasks are OPEN, not READY: catalog/runtime/grant prerequisites are not all accepted. They are linked in the canonical register in the same publication as this artifact. No second backlog is created.

## 13. Explicit UNKNOWNs and non-claims

At this source baseline:

- GM-0539 has not implemented the Component Catalog; the Skill subtype, tool filters and owner routing metadata do not yet exist.
- Goal Memory source still exposes only its current bootstrap tool; there is no live Skill tool discovery or registry runtime.
- A connected caller's permission to read every approved private repository/path is not established by this architecture. Exact source read/blob check must run under the actual connected identity.
- Installed DevCoveer Skill bytes/revisions on arbitrary hosts are not established by a Git repository pin. The registry records source provenance, not host installation.
- Actual ChatGPT web, OpenCode and Codex client versions, protocol negotiation, tool snapshots and authenticated tool-call receipts remain UNKNOWN until GM-0016/GM-0516/GM-0509 run.
- No PostgreSQL migration, production role grant, Kaggle operation, deployment, runtime readiness, live Task evidence write or final ChatGPT connection is accepted by this document.

These facts remain UNKNOWN; they are not promoted to PASS because a design or local fake exists.

## 14. Source pins and review basis

Goal Memory documents below were read from canonical main at 0d52c5b25ea685b15eb1a6a2686d11bd21e8b873 unless a distinct immutable blob is listed.

| Source | Exact pin | Design use |
|---|---|---|
| GM-0545 Skill source inventory | docs/research/skill-registry-and-routing-analysis.md, blob c5a50bf178984294d00e9b638effd61dc03f91e5 | Four Skill packs, host/source distinction, current absence of registry, open questions |
| GM-0531 Component Catalog and Solution Memory | docs/design/component-discovery-and-solution-reuse-contract.md, blob 4740a7a07fca6ce3de849ca6ba3215404433e99e | Shared immutable metadata, scope, lifecycle, source pins, fixed component tools |
| GM-0539 implementation owner | docs/IMPLEMENTATION_TASK_REGISTER.md, blob 8e5cf605635fffd76558329c2c709d622f439383 | Catalog implementation is OPEN and lacks Skill triggers/read-before-plan |
| Task lifecycle | docs/design/task-lifecycle-contract.md, blob 95b0331927b61efd01898751953bbad8ed2b2e3b | Attempts, checkpoints, claims, Task revision and native operation evidence |
| Bootstrap contract | docs/design/mcp-bootstrap-contract.md, blob c868d94da7c98ce1e0a4a07410bd4492d9f854f6 | Authenticated principal, scope and evidence authority |
| Control-tool contract | docs/design/control-tool-contract.md, blob e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 | Owner requirement/proposal/decision distinction and typed mutations |
| Canonical record mapping | docs/design/canonical-record-mapping.md, blob 87ff34b5495dd38023a1febc9a9cff059f1d6d60 | One canonical DB and existing revision/event records |
| Security model | docs/design/security-model.md, blob 77f80a6ecd40b962a763973c38880fe2933a16f0 | Trust, authorization, input and secret boundaries |
| Source connector/ingestion analysis | docs/research/memory-source-connectors-and-ingestion.md, blob 19a9111667141fe27d944f4b0df59e8b152a884d | Authorized caller-side extraction; no crawler, mirror or arbitrary source fetch |
| MCP client compatibility | docs/research/mcp-client-compatibility.md, blob 42b05050e8f47e20e40f4614e618a1e1985394b8 | Streamable HTTP, static schemas, tool snapshots and client UNKNOWNs |
| Current Goal prompt | docs/operations/GOAL_RUN_PROMPT.md, blob da0118b6b43c8fb8c1025acb88ccfa45506bb860 | Existing serial Task executor and insertion point for read-before-plan |

Approved DevCoveer source repository is onedayonemasterpiece/codex-devcoveer-mcp, main aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8. Exact Skill files inspected:

| Skill | Exact source blob | Trigger / use |
|---|---|---|
| devserver-simplicity | dbc6271eecf2ba12a261bdcf6f009424cc432412 | Mandatory for this Goal Memory workflow before code planning, writing, executor prompts and diff review |
| devserver-interservice | c57756ba52edea328b5bd081635a6faa09ce2765 | Conditional for new/changed local service communication |
| devserver-agent-handoff | b160386d57bef6579c8c141e3275a1473e0e1bf7 | Conditional before relaying work over Slack/existing assistant handoff tools |
| devcoveer-incident-investigation | af7a17f18ec20168c1292c7a714055f928a88bd2 | Conditional for a genuine live outage/regression/recovery investigation |

DevCoveer reuse-catalog blob fb01d166c75c8ac673c8642ca0954be43e6ce8fa is navigation-only and contains eight capability cards, not the four Skills. DevCoveer AGENTS blob e0507e0ebce94247173d7601dbc45439035b3634 and source installer blobs 3ca1e7cd7d0cbbb772f5749037628c7d32674820 / 56be0cfbb8b283a8095bd36a5174ed4d9d57d615 were inspected. Those installers do not prove current host installation or installed-byte identity.

## 15. Acceptance boundary

This task accepts the architecture only. Acceptance evidence is the versioned artifact, complete canonical-main readback, source pins, four worked routing cases, explicit no-new-infrastructure decision and two linked implementation tasks in the one canonical register.

No application code, database migration, server tool, source connector, Launcher prompt, deployment or target runtime changed in this architecture task. No unit/fault/security/client/Kaggle/PG test applies to the design artifact itself. Follow-up implementation/client tests remain OPEN; the persistent Goal remains incomplete.

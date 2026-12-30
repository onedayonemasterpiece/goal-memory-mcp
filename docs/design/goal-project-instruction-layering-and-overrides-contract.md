# Goal / Project instruction layering and targeted overrides — GM-0560

| Field | Value |
|---|---|
| Task | GM-0560 / architecture contract |
| Status | Normative design; implementation and live acceptance are not implied |
| Date | 2026-12-30 |
| Canonical repository | \`onedayonemasterpiece/goal-memory-mcp\`, default branch \`main\` |
| Source checkpoint | \`6d3ba4e7a42a9616eab5d0e9606fe7cdc36404c7\` |
| Owner requirement | \`docs/goal-memory-coordination-mcp-2026-12-27.md\`, §10.7 |
| Parent analysis | GM-0559, \`docs/research/goal-project-instruction-layering-and-overrides-analysis.md\` |
| Implementation owner | GM-0561 |
| Evidence boundary | Source/design evidence only; no application, PostgreSQL, Kaggle or deployment acceptance |

## 1. Decision

Goal Memory shall provide one explainable effective-instruction projection for an exact Project, optional Goal, action, work type and role context. It has four instruction concepts:

1. **Standard rules**: reusable, owner-maintained defaults shipped as a versioned source-controlled library with the Goal Memory application.
2. **Project rules**: additive instructions stored in the Project's canonical Goal Memory PostgreSQL database and applicable only to that Project and its authorized Goals.
3. **Goal rules**: additive instructions stored in the same database and applicable only to one Goal inside its owning Project.
4. **Targeted overrides**: explicit, revisioned substitutions for named eligible standard rules, stored inside the authorized Project or Goal configuration that owns the override. An override replaces only its exact target; all unrelated rules remain in force.

A Project/Goal configuration is a revisioned snapshot. Resolution pins the exact standard-library release and exact configuration revisions read. Every returned rule identifies its source, scope, revision, author and lifecycle status. A caller can therefore distinguish a standard rule from a local addition and see which exact standard rule an override replaced.

**No new service or store is introduced.** Project/Goal configuration belongs in Goal Memory's existing separately owned PostgreSQL database and transaction boundary. Mutations use the existing authenticated principal, project-membership authorization, optimistic revision, idempotency and append-only \`domain_events\` receipt contract. Memory, owner requirements/decisions, Skills, Task packets, role claims and MCP permissions retain their existing canonical representations and authority.

The first version permits overrides of eligible standard rules only. It does not permit Goal configuration to rewrite a Project-added rule, or Project configuration to rewrite the standard library itself. This is the narrowest interpretation that satisfies §10.7 without creating an arbitrary policy language or second inheritance engine.

## 2. Concrete problem and simplicity boundary

**Who notices:** every Goal/Task executor that starts or resumes work under a Project, and every owner/verifier who needs to know which instructions governed that work.

**Observed owner requirement:** §10.7 requires reusable standard instructions, Project and Goal-specific configuration, precise rule-level overrides and source/scope/revision/author/status provenance. GM-0559 compared the two distinct live RKB Goal prompt patterns and identified a genuine missing Goal Memory capability; the current Goal Memory runtime still exposes only \`goal.bootstrap\`.

**Root:** current contracts represent owner requirements, Goal/Task revisions, procedural Skills, Memory, role accountability and server authorization separately. None is a revisioned, Project/Goal-scoped instruction configuration with a deterministic standard-rule replacement contract. Copying these different authorities into one free-form prompt would erase their distinct semantics and make narrow changes unreviewable.

The implementation must therefore add only the missing configuration capability to the existing application/database. It must not add another prompt service, policy engine, Skill catalogue, memory journal, task queue, event ledger or access-control system.

## 3. Vocabulary and scope

- **Rule**: one independently identified instruction statement, with applicability metadata and a revision.
- **Standard library revision**: an immutable source release of the standard rule catalogue. It is identified by the application package/version and exact source commit/blob (or equivalent immutable package provenance).
- **Instruction set**: one stable configuration identity for either one Project or one Goal. It has an immutable sequence of revisions and one current revision pointer.
- **Configuration rule**: a Project- or Goal-authored additive rule in an instruction-set revision.
- **Override**: a revisioned replacement body and rationale that names one exact eligible standard rule ID and rule revision.
- **Effective set**: the ordered, source-pinned result of applying applicability filters, local additions and eligible overrides to the exact requested context.
- **Action** and **work type**: applicability selectors, not additional authority layers. The initial action vocabulary is \`plan\`, \`execute\`, \`review\`, and \`closeout\`. Work-type values reuse the existing Task contract. \`role_key\` is a relevance selector only and never grants access.

Every Project and Goal instruction set is private to its exact authorized Project. A Goal set must reference a Goal whose \`project_id\` is the same Project ID supplied for the request. A Project selector or Goal ID is never evidence of permission.

## 4. Authority and non-interference

The resolver does not flatten every instruction-like source into one precedence-ordered text blob. It returns the instruction layers plus exact references to the separate authoritative context which the existing bootstrap/task contracts already provide.

The following boundaries are normative:

1. **Platform and server boundary.** System/developer safety requirements, host policy, repository \`AGENTS.md\`, authentication, current membership, server-side authorization, credentials, fixed MCP schemas and actual tool permissions remain outside this instruction configuration. No rule, override, Skill or Memory entry can grant or widen them.
2. **Accepted owner authority.** Active owner requirements and accepted owner decisions for the exact Project/Goal remain authoritative. A proposal is not an accepted decision. Configuration cannot change a Goal outcome, MUST criterion, guardrail, reserved decision or requirement revision. Use the existing owner-requirement/proposal/decision records and their exact revisions; do not copy them into instruction sets.
3. **Standard rules.** Applicable standard rules provide the reusable baseline.
4. **Project rules.** Applicable Project rules add Project-specific workflow and constraints; they do not mutate standard rules or affect another Project.
5. **Goal rules.** Applicable Goal rules add guidance for that Goal; they do not affect sibling Goals or mutate Project rules.
6. **Targeted overrides.** An authorized override substitutes only the named eligible standard rule at the override's exact Project/Goal scope. It does not suppress any other rule or authority source.
7. **Separate contextual sources.** Role charters/claims determine accountability and execution ownership; Task packets determine one bounded deliverable and its acceptance; Skills provide owner-approved procedures through the separate read-before-plan workflow; Memory and Solution Memory provide evidence/knowledge, not directives or verified facts by themselves.

If natural-language content appears to conflict with a higher-authority source, the higher-authority source remains controlling. The resolver must retain both sources and their provenance rather than silently deleting or rewriting one. A detected explicit conflict in typed identity/target/scope is rejected. Semantic ambiguity which cannot be decided mechanically remains visible to the caller as a conflict/UNKNOWN; it is not resolved by last-write-wins or by model confidence.

The API must not accept fields such as \`principal_id\`, \`owner=true\`, \`permission\`, \`tenant_id\` or \`is_admin\` as proof of authority. The principal is derived from the verified MCP transport context, as in the existing security/bootstrap contracts.

## 5. Standard library

The first standard library is a small, version-controlled package resource, not a mutable database-wide setting:

- Store it under \`src/goal_memory_mcp/instructions/\` and include it in the installed package using the existing package-resource mechanism.
- Each rule has a stable \`rule_id\`, positive \`rule_revision\`, text, applicability selectors, an active/superseded lifecycle marker, and an \`overridable_at\` scope declaration (\`none\`, \`project\`, \`goal\`, or \`project_and_goal\`).
- A rule revision is immutable. A semantic change increments \`rule_revision\`; a removed rule remains identifiable as superseded in the next library revision.
- The library declares a stable library revision and source provenance. Every resolution reports the exact library/package revision, not a mutable \`latest\` label.
- Standard-library edits are delivered through the repository's normal reviewed source-control/release process. The initial MCP API has no general-purpose runtime standard-rule write operation; this avoids inventing a global administrator identity or a new standard-policy control plane.

No default may be inferred from one project's prompt, role names, cadence or provider configuration. RKB material remains a read-only precedent, not a source of Goal Memory standard values.

## 6. Project and Goal instruction records

### 6.1 Canonical persistence

Add one typed configuration identity and one immutable revision relation to Goal Memory's existing \`goal_memory\` schema:

**\`instruction_sets\`** — mutable current head:

- \`instruction_set_id\` — stable opaque ID;
- \`scope\` — exactly \`project\` or \`goal\`;
- \`project_id\` — required exact Project identity;
- \`goal_id\` — NULL for Project scope; required for Goal scope;
- \`lifecycle_state\` — \`active\` or \`withdrawn\`;
- \`current_revision\` — positive revision number;
- created/updated timestamps.

Enforce one Project instruction set per Project and one Goal instruction set per Goal. Enforce the \`scope\`/\`goal_id\` shape in PostgreSQL. A Goal set must be constrained to a Goal in the same Project (composite foreign key or an equivalent database-enforced constraint); application-only validation is not sufficient for this cross-record identity invariant.

**\`instruction_set_revisions\`** — immutable history:

- \`instruction_set_id\`, \`revision\` — composite primary key;
- \`author_principal_ref\` — authenticated principal recorded by the server;
- \`change_reason\`;
- \`rules\` — JSONB array of typed local-rule snapshots;
- \`overrides\` — JSONB array of typed targeted-override snapshots;
- typed \`source_refs\` and creation timestamp.

A configuration revision is a complete snapshot, not an in-place patch. Validate the JSONB structure with strict application schemas before writing it. Database constraints must enforce identity, scope, uniqueness and immutable history; semantic validation and source/provenance validation are performed by the application within the same transaction.

Each local rule snapshot carries a stable \`rule_id\`, server-controlled \`rule_revision\`, text, applicability selectors and \`active\` or \`withdrawn\` status. On revise, unchanged rules retain their rule revision; a changed rule increments it; a new rule gets a server-generated ID at revision 1. A withdrawn ID is never silently reused.

Each override snapshot carries a stable server-generated \`override_id\`, \`override_revision\`, exact \`target_rule_id\`, exact \`target_rule_revision\`, target scope, rationale, replacement text and active/withdrawn status. A change to target or replacement increments \`override_revision\`; a new override receives revision 1. The enclosing immutable instruction-set revision also pins the complete snapshot. Author identity and timestamp are inherited from and recorded in that exact enclosing revision, so no separate override-history table is needed.

This is a minimal two-relation extension to the existing canonical database. Do not create a separate instruction database, global registry service, usage journal or per-rule event ledger.

### 6.2 Record lifecycle

A Project/Goal configuration may be absent. Absence means there are no local additions or overrides at that scope; it is not an error. A successfully read empty configuration is equivalent to no local rules. A database/source failure, incomplete authorization check or unavailable required revision is not an empty configuration and must return an explicit error/UNKNOWN.

A configuration is created at revision 1, revised by appending revision N+1 and advancing the current pointer in the same transaction, or withdrawn by appending a final revision and changing the current lifecycle pointer. Historical revisions remain readable. A withdrawn configuration is not applied to new current resolutions but remains available by exact historical pin where authorization permits.

There is no destructive edit, implicit rebase, mutable \`latest\` alias for historical reads, auto-merge or automatic conflict winner.

## 7. Rule and override validation

A local rule contains only:
- stable rule ID and server-controlled revision;
- non-empty bounded instruction text;
- applicability selectors for the existing action, work type and optional role key;
- lifecycle status.

Selectors are finite and declarative. An omitted selector means all values in that dimension. No executable expressions, embedded code, dynamic tool instructions, arbitrary URL fetch instructions or permission fields are accepted as configuration metadata. Role keys are labels for intended accountability, not ACL.

A targeted override must:
- name exactly one standard \`rule_id\` and exact \`rule_revision\`;
- select a scope allowed by that standard rule's \`overridable_at\` metadata;
- belong to the same exact Project or Goal being resolved;
- contain a non-empty bounded rationale and replacement text;
- retain its own stable \`override_id\` and revision.

The first version rejects overrides targeting Project-added rules, Goal-added rules, owner requirements/decisions, Skills, Memory, Task fields, role claims, security or tool permissions. It rejects wildcard targets, missing/retired targets, unknown standard IDs, self-targets and duplicate active overrides within one scope.

If both the Project and its Goal actively override the same standard rule, resolution is a **conflict**. There is no implicit Goal-wins or Project-wins rule. The owner must revise one configuration so only one scoped override remains. This keeps the result deterministic without introducing a merge language.

An override is valid only for the exact standard rule revision named. If a later standard library removes or changes that target revision, the override becomes stale and is not applied to the new current effective set. Resolution returns \`STALE_OVERRIDE\` with the exact source refs and marks the result incomplete; it must not silently apply the old replacement to a new rule revision or pretend the full baseline was resolved. The owner may revise/withdraw the override against the new eligible rule revision.

A Project or Goal rule with the same stable ID as another rule is rejected; IDs are globally unique within one effective set. Duplicate active IDs, duplicate target pairs and ambiguous applicability are not resolved by list order.

## 8. Deterministic composition

For one request, resolve the exact Project and optional Goal, validate the relationship, derive the authenticated principal, authorize current access, then read one consistent Goal Memory database snapshot containing membership, Goal identity, current configuration heads and the requested immutable revisions.

The composition algorithm is normative:

1. Load the exact standard library revision selected by the running package. Verify the library structure before use.
2. Filter active standard rules by the requested \`action\`, \`work_type\` and \`role_key\`.
3. Read the current Project instruction-set revision, if one exists, and filter its active local rules by the same selectors.
4. If a Goal was requested, verify it belongs to the exact Project; read its current Goal instruction-set revision, if one exists, and filter its active local rules.
5. Collect active overrides from the Project and Goal sets. Validate exact target IDs, target revisions, scope eligibility and duplicate/conflicting targets before substituting anything.
6. Apply each valid override only to its exact standard rule. Preserve the target's identity and include the override as the replacement's provenance. Do not remove any non-target standard rule.
7. Return the ordered result: applicable standard rules (with exact replacements in the original rule position), applicable Project rules, then applicable Goal rules. Preserve stable ordering by source order within a layer and stable rule ID for records stored by the application; do not rely on arbitrary database row order.
8. Return separate exact references for current owner requirements/accepted decisions and the existing Skill/role/Task context where the caller's bootstrap contract supplies them. They are not copied into or reclassified as instruction rules.

A Goal-specific local rule may narrow or add guidance for that Goal; it does not automatically override an identically worded Project rule. Exact IDs, not text similarity, define identity.

Resolution is complete only if the requested Project/Goal access checks and all required source/revision reads succeed and every active override is valid. An unavailable source, revoked membership, missing historical revision, conflict or stale override cannot be converted into a successful empty or complete result.

## 9. Fixed MCP API

Expose two static, typed tools in the existing Goal Memory server registry. The exact JSON schema, descriptions and output bounds are finalized by GM-0561 without changing these semantics. Do not dynamically register tools from instruction text.

### 9.1 \`instruction.resolve\` — read-only

Required input:
- \`project_id\`;
- \`action\` (\`plan\`, \`execute\`, \`review\`, \`closeout\`);
- \`work_type\` from the existing Task work-type vocabulary.

Optional input:
- \`goal_id\`;
- \`role_key\`;
- exact \`standard_library_revision\`;
- exact \`project_instruction_revision\`;
- exact \`goal_instruction_revision\`.

When no configuration revision is supplied, resolve the current active head. When a revision is supplied, resolve exactly that immutable revision or return a typed not-found/stale/inaccessible error; never substitute current. The standard library defaults to the exact version bundled with this server release and can be pinned explicitly for reproducibility.

The authenticated principal is derived from the verified MCP request context, never from tool arguments. Authorize the Project on every call and the Goal within that Project. A Goal-only request is not allowed to guess the Project from an unauthorised Goal ID.

Return a bounded response containing:
- \`complete\` boolean and typed diagnostics (including conflict and stale-override details);
- exact Project/Goal IDs and revisions read;
- standard library package/revision and source provenance;
- ordered \`effective_rules\`, each with rule ID/revision, text, applicability, source kind, exact scope, author, source revision and lifecycle;
- for a substituted standard rule, exact target rule ID/revision plus override ID/revision, owner, rationale and configuration revision;
- exact Project/Goal configuration revision refs (or explicit no-configuration);
- separate exact refs to applicable owner requirements/accepted decisions and existing Skill/Task/role context when those are already part of the caller's authorized bootstrap snapshot.

A stale or conflicting override makes \`complete=false\`; the caller may inspect the diagnostic and continue unrelated safe work, but must not present the partial set as the complete governing instruction set.

### 9.2 \`instruction.record\` — one typed mutation

Supported actions are \`create\`, \`revise\`, and \`withdraw\`. There is no arbitrary patch or SQL interface.

Common required fields:
- \`action\`;
- \`scope\` (\`project\` or \`goal\`), \`project_id\`, and \`goal_id\` only for Goal scope;
- \`expected_revision\` (\`0\` means the exact configuration identity does not yet exist; positive values must match the current revision);
- a scoped \`idempotency_key\`;
- non-empty \`change_reason\`.

For create, the server generates the instruction-set ID and rule/override IDs. For revise, the caller supplies the exact set ID and expected revision plus the desired complete rule/override snapshot; IDs of existing items are retained to revise/withdraw them. The server, not the caller, assigns next revisions. Withdraw requires the exact set ID and expected revision and preserves the immutable history.

The record operation validates schema, size, selector vocabulary, unique IDs, exact target revisions, overridable scope, owner authority and Project/Goal membership before commit. It never accepts a caller-supplied author or permission grant.

On successful write, return the persisted instruction-set ID, new revision, exact per-rule/override revisions, actor, source refs and \`domain_events\` receipt. The record result is a commit receipt, not proof that a later executor read it or followed its contents.

## 10. Authorization

Every read and write derives the principal from the verified transport context and checks current Goal Memory membership on that request. No prompt text, role key, Task packet, configuration body or successful earlier tool call grants access.

- **Project configuration:** mutation requires the authenticated principal to have current \`maintainer\` membership in the exact Project or \`tenant_owner\` authority in the tenant that owns that Project.
- **Goal configuration:** mutation requires either the current Goal owner from the authoritative Goal revision plus active \`contributor\` or \`maintainer\` membership in that Project, or the exact Project maintainer / owning tenant owner.
- **Read:** requires current read permission to the exact Project; a Goal selector must resolve within that Project.
- **Standard library:** source-controlled release governance applies; there is no runtime standard-library mutation tool.

A project reader cannot mutate configuration. Membership revocation must apply on the next authorization decision. Cross-tenant, cross-Project, sibling-Goal and owner-identity mismatches fail closed without revealing inaccessible record content. Goal ownership is a domain fact, not a substitute for active Project membership.

This policy reuses the accepted GM-0523 membership contract and GM-0524 implementation. The actual \`projects\`, membership and principal tables are not yet present in the current migrations; this contract does not claim that authorization is already executable.

## 11. Revisions, transactions and recovery

All instruction-set writes use the existing domain mutation envelope:

1. derive the authenticated principal from the trusted MCP context;
2. resolve the exact Project/Goal and authorize the requested action using current membership;
3. read the current configuration head and validate \`expected_revision\`;
4. validate the complete requested snapshot and standard-rule targets;
5. in one short transaction on the current Goal Memory database/writer generation, insert the immutable instruction-set revision, advance the current head, and append one \`domain_events\` receipt containing actor, target, revision, operation, scoped idempotency key, canonical request digest, source/evidence refs and result reference;
6. commit before returning success.

The unique idempotency scope and lost-ACK behavior are those of the existing control-tool contract. Same key/same semantic payload returns the original receipt/result; same key/different payload conflicts. If the connection is lost around commit, reconcile by the same key against \`domain_events\`; do not issue a second logical write with a new key. A stale expected revision returns a conflict and leaves the existing head/history unchanged.

A resolution reads authorization, Project/Goal relationship, heads and revisions from one coherent snapshot. It does not mix a membership state from one transaction with a configuration revision from another. No transaction spans a Goal/agent window.

Immutable revisions are retained for audit and exact Task replay. There is no separate per-use log table: the existing Task attempt/checkpoint and Worklog record the exact standard, Project, Goal and override revisions used for a consequential plan/action. No new memory journal, acknowledgement table, receipt store, queue or lease is required.

## 12. Bootstrap, review and Task integration

- **\`goal.bootstrap\`** remains the first read entry point. Its bounded authorized snapshot gains the effective instruction result for the exact Goal/Project and current action/work context, using the same read transaction where practical. The existing authenticated principal and membership rules remain authoritative.
- **\`goal.review\`** uses the same resolver for its exact Project/Goal/action and includes the exact instruction source refs in its review evidence. It does not rewrite a configuration.
- **Task continuation/context** obtains the exact effective set for the selected Task revision, work type and responsible role before planning/execution. The Task brief and acceptance remain separate authoritative work scope; an instruction set cannot rewrite them.
- **Role selection/claims** remain the existing accountability mechanism. A role key may select relevant rules but cannot authorize a read/write or change the current holder.
- **Skills** remain in the GM-0546 Component Catalog/read-before-plan flow. The effective instruction response may link the exact Skill metadata/source revision, but must not copy Skill bodies into these records or assert that a body was read when it was not.
- **Memory** remains evidence/knowledge. Memory text cannot create a rule, override or owner decision.
- **Launcher and client** consume a fixed tool schema. Client instructions may say when to call \`instruction.resolve\`; they do not become a second source of persistence or authority.

The existing static MCP registry remains fixed. No runtime tool generation, prompt loader, sidecar service or additional transport is introduced.

## 13. Migration and compatibility

The implementation follows the existing Goal Memory migration ledger and package-resource mechanism. Add one ordered migration after the prerequisite Project/Principal/Membership/\`domain_events\` migration owned by GM-0524. The migration creates \`instruction_sets\` and \`instruction_set_revisions\`, their scope/identity constraints, unique current-set indexes, composite Goal/Project ownership constraint and immutable-revision guard. It does not create another schema, event ledger or authorization store.

Migration ordering is a hard dependency: instruction configuration must not be deployed with an unenforceable Project/Goal scope or an alternative event receipt. Reuse the current generation-bound transaction adapter, transaction isolation and \`domain_events\` idempotency contract. Package the standard library with the same wheel/resource test mechanism used by existing SQL migrations.

Older clients that do not call the new tools continue to use existing \`goal.bootstrap\` behavior until the feature is deployed and integrated. The new response fields are additive and bounded; do not silently change existing fields' meaning. Existing Goal/Task/owner/Skill revisions remain readable unchanged. Final ChatGPT connection and discovered-tool refresh remain the owner's manual deployment/client action (GM-0509), never an implementation prerequisite.

## 14. Security and failure cases

The implementation and tests must prove at least:

- unauthenticated/missing/invalid principal is rejected before Project/config disclosure;
- missing, revoked or cross-tenant membership fails closed; authorization is checked on every read/write;
- a Project or Goal ID cannot select another tenant/project by itself;
- Goal \`project_id\` must match the requested Project at both read and database constraint boundaries;
- reader cannot mutate; contributor cannot mutate Project config; non-owner cannot mutate Goal config unless Project maintainer/tenant owner;
- owner requirements, accepted decisions, security, safety, privacy, credentials and actual tool permissions cannot be overridden;
- a proposal, Memory hit, Skill body, role label or Task packet cannot create/promote an override;
- duplicate local rule IDs and duplicate active override targets are rejected;
- a non-overridable or wrong-scope standard rule is rejected;
- a stale target standard revision returns \`STALE_OVERRIDE\` and an incomplete result;
- Project/Goal overrides of the same target return explicit conflict, not last-write-wins;
- same-key/same-payload replay returns the original result, changed payload conflicts, stale expected revision does not modify state, and lost ACK is reconciled from the original \`domain_events\` key;
- a resolution sees one coherent membership/Goal/config revision snapshot;
- unavailable database/source or incomplete authorization is UNKNOWN/error, never a successful empty result;
- every effective rule and override has exact source/scope/revision/author provenance;
- current and historical resolutions cannot silently substitute a newer revision.

Instruction text is untrusted data. It is never executed as code, interpreted as a permission grant, or treated as a verified fact. Inputs are bounded, normalized and validated; responses avoid disclosing inaccessible IDs or source bodies.

## 15. Worked examples

### A. Standard only

A new Project has no instruction configuration. The resolver returns only applicable standard rules from the exact packaged library revision, together with the existing owner/security/Skill/Task context refs. It does not invent roles, cadence, repositories or providers.

### B. Project configuration

Project P adds rule \`proj-change-review\` revision 1: “For code changes in this Project, include the exact regression command and changed-file summary in the Task checkpoint.” The rule applies only to Project P and matching work types. A Goal in Project Q cannot see it.

### C. Goal configuration

Goal G inside Project P adds rule \`goal-kaggle-live-proof\` revision 1: “When the acceptance criterion names the Kaggle target, report the exact notebook/run pin and same-run output readback.” This rule applies only to G and only to its configured action/work-type selectors; it does not rewrite Project P's configuration or sibling Goals.

### D. Role and work-type defaults

A standard rule \`review-source-pins\` applies to \`action=review\`, \`work_type=review\` and optional role key \`architect\`. It is still a standard rule; these selectors narrow applicability and do not create an extra role-policy store or confer authorization.

### E. One-rule override

Standard rule \`change-line-budget\` revision 2 permits a 20-line change by default and is marked overridable at Goal scope. Goal G creates override \`ovr-7\` revision 1 targeting exactly \`change-line-budget@2\`, with a rationale and replacement text allowing 30 lines for one named, bounded integration. The effective set shows the replacement in the same rule position and records both the target standard pin and override/configuration provenance. All other standard, Project and Goal rules remain unchanged. A later standard revision 3 does not inherit this override silently; the resolver returns \`STALE_OVERRIDE\` until the owner revises it against the new exact target.

### F. Competing override

Project P and Goal G both override \`change-line-budget@2\`. The resolver returns \`complete=false\` with both exact source refs and a conflict diagnostic. It does not select Goal G by assumed specificity or use insertion order. The owner revises one of the two configs.

## 16. Test and verification matrix

All local fake-backed results must be labelled **synthetic**. They prove deterministic application logic only.

| Layer | Required checks |
|---|---|
| Unit | Standard-only and each local layer; applicability selectors; stable ordering; exact rule/override revision; preservation of all non-target rules; standard release pin. |
| Contract | Fixed resolve/record schemas; Project/Goal relationship; create/revise/withdraw; complete snapshot; bounded output; exact historical pins; migration resources in installed wheel. |
| Fault/recovery | Transaction rollback; duplicate delivery; same-key replay; changed-payload conflict; lost ACK reconciled by the same event key; stale expected revision; unavailable source vs empty configuration. |
| Security | Current membership on every call; role/owner checks; cross-tenant/Project isolation; revoked membership; no tool/credential/owner-authority escalation; strict untrusted text handling. |
| Regression | Existing \`goal.bootstrap\`, \`goal.review\`, Task continuation, owner requirement/proposal/decision, Skill read-before-plan and Memory behavior remain semantically separate. |
| Target | Actual Goal Memory-owned PostgreSQL schema/migration/readback, trusted principals/membership, role grants, authenticated MCP calls, deploy/readiness and backup/restore. These are not proved by local fakes. |

The initial implementation slice is GM-0561. Existing GM-0016 and GM-0501/GM-0507 own MCP contract, security and fault/regression coverage; GM-0516 owns target acceptance. Do not create a duplicate test framework or mark a target gate passed from synthetic fixtures.

## 17. Implementation sequence and linked work

1. Complete GM-0560 architecture review and canonical readback.
2. Implement the minimal schema, domain adapter and fixed static \`instruction.resolve\`/\`instruction.record\` tools under GM-0561, using the existing Goal Memory database, authenticated transport, revision/idempotency and \`domain_events\` contracts.
3. Integrate the resolver into bootstrap and Task context in the same accepted vertical path, or split only if the implementation evidence proves this cannot fit GM-0561's bounded slices.
4. Run synthetic unit/contract/fault/security tests locally.
5. Separately execute real target PostgreSQL/auth/MCP/deployment gates through GM-0015/GM-0016/GM-0501/GM-0507/GM-0516. Record exact target pins, request/run receipts, terminal status and same-run domain readback. The owner performs the final ChatGPT MCP connection.

**Dependency update:** GM-0524 is an existing P0 OPEN implementation prerequisite for GM-0561. It owns actual Project identity, principals, current tenant/Project membership and the single \`domain_events\` ledger required to authorize and durably record Project/Goal configuration. GM-0561 must depend on GM-0524; the accepted membership design GM-0523 alone is not executable authorization or persistence. This is an update to an existing task, not a new backlog item. Keep GM-0561 OPEN until all listed dependencies are accepted.

## 18. Source basis

All Goal Memory sources below were fetched from the canonical repository's default \`main\` at source checkpoint \`6d3ba4e7a42a9616eab5d0e9606fe7cdc36404c7\`, unless otherwise stated.

| Source | Exact blob / revision | Contract use |
|---|---|---|
| \`docs/goal-memory-coordination-mcp-2026-12-27.md\` §10.7 | \`dd0b671a4e897ac5ca6e1da366a28785027b5e0f\` | Owner requirement and authority boundaries |
| GM-0559 analysis | \`bcb701c4391c22c3b40a9c900698a8b7d80424ca\` | Layer taxonomy, live Goal comparison and gaps |
| Canonical record mapping (GM-0102) | \`87ff34b5495dd38023a1febc9a9cff059f1d6d60\` | Existing canonical stores and domain-event boundary |
| Task lifecycle (GM-0105) | \`95b0331927b61efd01898751953bbad8ed2b2e3b\` | Task revision, attempt/checkpoint and continuation evidence |
| Control-tool contract (GM-0112) | \`e0a4c6aec32dfe7a3d1595426dd15bf9171f8143\` | Fixed typed mutations, expected revision, idempotency and one event receipt |
| Security model (GM-0108) | \`77f80a6ecd40b962a763973c38880fe2933a16f0\` | Authenticated principal, current membership and no selector-as-permission |
| Membership tool contract (GM-0523) | \`dfc749f4ea1571c32e982d3d84170bb32d35721d\` | Current access and Project/tenant owner permission model |
| MCP bootstrap contract (GM-0103) | \`c868d94da7c98ce1e0a4a07410bd4492d9f854f6\` | Existing read path and evidence separation |
| Skill routing contract (GM-0546) | \`1e2917f3203a36c5685d73fb6012ea0f0f890269\` | Separate Skill catalogue/body/read-before-plan authority |
| Component/Solution Memory contract (GM-0531) | \`4740a7a07fca6ce3de849ca6ba3215404433e99e\` | Structured capability metadata vs narrative memory |
| Current runtime | \`src/goal_memory_mcp/runtime.py\`, blob \`0468698095d2ee5ffc23864b26e73461c5c6bc4b\` | Current static \`goal.bootstrap\` tool and injected PG/principal ports |
| Current server entrypoint | \`src/goal_memory_mcp/server.py\`, blob \`e44b012a3239c45a32ace60a695caed02b4fe0f0\` | Static server composition and fail-closed adapter boundary |
| Current Goal migration | \`src/goal_memory_mcp/migrations/0002_goal_records.sql\`, blob \`fd0547ae6a97eb1053f4b2edcb2877d0338c0785\` | Existing Goal schema; does not yet provide Project/membership/instruction tables |
| DevCoveer simplicity Skill | \`codex-devcoveer-mcp/main\` \`935af2f505f12467fd8335ea148e51d749c8e0df\`, \`skills/devserver-simplicity/SKILL.md\` | No added state/service/retry without a concrete uncovered failure |

## 19. Acceptance boundary and UNKNOWNs

This artifact accepts the **architecture contract only**. It does not mean the Project/Goal instruction feature is implemented.

The current main source has no instruction-set migration, record adapter, \`instruction.resolve\`/\`instruction.record\` tool, production principal resolver or live Project membership tables. GM-0524 is OPEN and must be accepted before the new Project/Goal configuration can be safely deployed. GM-0561 is OPEN and owns the executable feature. The standard library does not yet exist in the package. No source body has been deployed or read by a live Goal/Task executor.

No unit/fault/security test applies to a design-only artifact; structural and canonical readback plus an independent architecture review are required for GM-0560 acceptance. No live Goal Memory PostgreSQL, Kaggle operation, MCP client discovery, production deployment/readiness, backup/restore or final ChatGPT connection was performed here. Those facts remain UNKNOWN and retain their existing task owners.

The persistent Goal remains incomplete.
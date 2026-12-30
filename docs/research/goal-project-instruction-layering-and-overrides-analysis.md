# Goal / Project instruction layering and targeted overrides — GM-0559

**Task:** GM-0559 / source-grounded analysis  
**Decision status:** accepted analysis; architecture and implementation are not implied  
**Date:** 2026-12-30  
**Canonical Goal Memory source:** `onedayonemasterpiece/goal-memory-mcp`, `main` at `dd5ebb945f0abed88e87cd08c2d1fe527c5ad349`  
**Owner requirement:** `docs/goal-memory-coordination-mcp-2026-12-27.md`, §10.7; blob `dd0b671a4e897ac5ca6e1da366a28785027b5e0f`  
**RKB precedent:** `onedayonemasterpiece/rkb-comment`, `main` at `4022e9611339ba292ae3f755d1d7c2df6b3a1954`; read-only source material only.

## 1. Question and conclusion

How should Goal Memory provide reusable standard instructions while allowing a Project and an individual Goal to configure their own instructions, and permit explicit narrow overrides without weakening owner authority or creating a second control plane?

**Conclusion:** model effective instructions as a separately typed, revisioned configuration capability with four distinguishable concepts:

1. reusable standard instruction rules/templates;
2. authorized Project-scoped instruction configuration;
3. authorized Goal-scoped instruction configuration inside one Project;
4. explicit rule-targeted override records which replace only named eligible rules.

The effective set is a deterministic composition for a known Project, Goal, execution action/work type and exact source revisions. It must remain explainable rule-by-rule. This is not a request to merge every instruction-like input into one prompt: owner requirements/decisions, Skills, Task packets, Memory, role claims and server-enforced tool permissions retain their existing separate semantics.

This recommendation is the design input to GM-0560. It deliberately does not choose SQL tables, exact MCP names or an implementation schema in advance. The current code does not implement this capability.

## 2. Evidence and source pins

### 2.1 Goal Memory normative sources

- Master coordination architecture §10.7, blob `dd0b671a4e897ac5ca6e1da366a28785027b5e0f`, requires standard instructions, Project configuration, Goal configuration, narrow overrides and an effective set with exact source/scope/revision/author/status provenance. It explicitly prohibits overrides of owner requirements/decisions, security, privacy, safety, authorization, credentials, reserved decisions and actual MCP/tool permissions. Incoming Memory, Skills and Task packets cannot create or activate overrides.
- `docs/design/canonical-record-mapping.md` (GM-0102) separates owner requirements/proposals/decisions, Goal/Task records and Memory. Requirements are owner-authored authoritative revisions; proposals remain non-authoritative until the authenticated owner decides on the exact proposal/revision. Memory is evidence/knowledge, not the Task or owner-requirement register.
- `docs/design/task-lifecycle-contract.md` (GM-0105) owns bounded Task identity/revision, dependencies, attempt/checkpoint and task closeout. A Task packet supplies work scope and acceptance for one Task; it is not a reusable instruction configuration layer.
- `docs/design/skill-discovery-and-routing-contract.md` (GM-0546), blob `1e2917f3203a36c5685d73fb6012ea0f0f890269`, defines a typed `procedural_skill` kind in the existing Component Catalog. Skill metadata has owner-set triggers, mandatory/recommended policy, enablement and immutable source pins. Skill bodies remain in their approved source repository, not copied into PostgreSQL or Memory. A Skill cannot self-promote, widen scope or grant access.
- `docs/design/component-discovery-and-solution-reuse-contract.md` (GM-0531), blob `4740a7a07fca6ce3de849ca6ba3215404433e99e`, separates structured, versioned capability metadata from narrative Solution Memory. Component cards describe capabilities and compatibility; they do not carry directive authority. Solution Memory records how something worked and its limits; it is not a configuration/override store.

### 2.2 RKB patterns inspected, read-only

The canonical RKB repository was fetched at commit `4022e9611339ba292ae3f755d1d7c2df6b3a1954`. Its local checkout was a different dirty feature worktree; it was not edited.

| Source | Exact pin | What it demonstrates |
|---|---|---|
| `AGENTS.md` | blob `7cb40da090be632d66d8d1b8bdf1fc63229c7987` | Project-wide repository boundaries, authoritative paths, execution safeguards and source ownership. |
| `docs/operations/RKB_COMMENTS_CONTEXT.md` | blob `d59b7a548a7b1ccfeacff2947257ae05c0e1fc6f` | Shared project context, four role accountabilities, current handoff/worklog pointers and separation of task sponsorship from role ownership. |
| `docs/operations/RKB_COMMENTS_GOAL_PROMPT_2026-12-27.txt` | blob `6ac1d9c284e24b7010352b3e16be339d78087d09` | Persisted product Goal prompt: outcome, four caller paths, roles, task layer and owner corrections. |
| `docs/operations/IMPLEMENTATION_TASKS.md` | blob `62f4cc5a2131e2ce4995bd7207acea933041aed3` | Canonical project task index and task lifecycle/packet separation. |
| `docs/operations/PRODUCT_COMPLETION_PLAN.md` | blob `d52773a83143f27f76c38553aa71d447e31ee944` | Product outcome, accepted owner direction and dependency/acceptance plan. |
| `docs/operations/RKB_COMMENTS_HANDOFF.md` | blob `1f63ec97f2bc9a3271773cfc4c5c7faaa4b0eeb1` | First/current override for the project: durable product corrections mixed with volatile job, role, runtime and checkpoint state. |
| `docs/operations/task-goal-review/README.md` | blob `290a7b8b62570604fae679c46802d9a60d72f52a` | Separate authority for a review Goal to change only the task-executor Goal prompt; parent product Goal and its four-role model are explicitly protected. |
| `docs/operations/task-goal-review/REVIEW_WORKLOG.md` | blob `2c7833173e9b0636de1a449f76f1338f56a32fc2` | Append-only observations and measured prompt interventions. |
| `docs/operations/task-goal-review/SYSTEMIC_ISSUES_AND_EXPERIMENTS.md` | blob `2a59643d0fee68fce00299ed842eff79590452f0` | Hypothesis, one-rule change, regression guardrails and post-change evaluation history. |

The old GM-0559 packet referred to RKB commit `022eb3a8e30a3e6ab8b33ea240718e9fe9a3da41`. This analysis uses the fresh `origin/main` commit `4022e9611339ba292ae3f755d1d7c2df6b3a1954` instead. Stable blobs above were verified at that commit; the Handoff, task index, completion plan and review worklog/issue ledger had moved and are pinned to their current blobs above.

### 2.3 Live Goal prompt observations

Read-only Task Launcher snapshots were taken for the exact active Goals:

| Goal | State at read | Lane / interval | Run count | Saved prompt length |
|---|---|---:|---:|---:|
| `rkb-comments` | enabled / active | `comments` / 10 min | 632 | 27,990 characters |
| `rkb-comments-tasks` | enabled / active | `tasks` / 8 min | 34 | 23,588 characters |

The first is the product/result Goal: it carries end-to-end outcome constraints, the four roles, collaboration/ownership, evidence and integrated acceptance. The second explicitly limits itself to selecting/executing tasks from the canonical task graph; it has task selection, producer-first blocker resolution, owner-gate validation, lifecycle, evidence and no-wait-only behavior. These are materially different Goal configurations inside one Project.

The first live prompt is **not byte-identical** to the committed prompt file listed above (lengths 27,990 vs 31,138 characters; first difference at character offset 494). Therefore the repository file is not proof of the exact current Launcher payload. The status snapshots did not expose a prompt revision or content hash. The observed live text is evidence of content at read time, but reproducible historical identity for the exact runtime prompt remains UNKNOWN. The next design should not claim a saved prompt snapshot is immutable/version-pinned until the host exposes or stores such a revision.

The first `CURRENT OVERRIDE` in the Handoff, last updated 2026-12-30, selects Main kernel 154177798 as the default integration target, resolves a previously invented owner-choice gate, and preserves detailed active attempt/role/runtime evidence. The review Goal is expressly allowed to modify only `rkb-comments-tasks.goal_prompt`, not the product Goal, task registry or product packets. This is strong evidence for narrow scope/authority boundaries, but not evidence that RKB has a typed override engine: the Handoff is free-form Markdown and mixes instructions with operational state.

## 3. Taxonomy: what each layer owns

| Kind | Scope / consumer | Content and authority | Must not become |
|---|---|---|---|
| **Standard instruction** | Reusable baseline for all applicable Projects/Goals/actions | Owner-approved defaults and reusable templates/rules with stable rule IDs, applicability and revisions. | A copy of one Goal prompt; a procedural Skill; an owner requirement; tool permission. |
| **Project configuration** | One exact Project; inherited by its Goals where applicable | Project owner's local workflow, constraints, repository/source conventions, role/accountability model and defaults. | A global rule or a Goal-specific policy affecting sibling Goals. |
| **Goal configuration** | One Goal within one Project | Goal outcome-specific execution guidance and refinements that add to or specialize compatible baseline/project guidance. | A Project-wide change or an implicit rewrite of all standard rules. |
| **Targeted override** | Explicit target rule(s) and a bounded Project/Goal scope | Owner-authorized replacement of named, eligible rule IDs, with rationale, own revision, source and provenance. All non-target rules survive unchanged. | A new full prompt that silently replaces inherited content; wildcard/last-write-wins; authority escalation. |
| **Task packet** | One Task revision / execution attempt | Bounded deliverable, scope/non-goals, dependencies and acceptance criteria for a single work unit. | Reusable project/Goal policy or an independent source of owner authority. |
| **Role charter / claim** | Accountability and current execution ownership | Role responsibility and current holder/liveness/claim/worktree evidence under existing role semantics. | A rule layer that changes authority or a Task lease/status. |
| **Skill** | A matching activity/task/project context | Owner-approved procedural material discovered through the Component Catalog and read at its exact external source pin. | An instruction override or authority to run tools. |
| **Owner requirement / proposal / decision** | Project or Goal scope under the existing owner register | Authenticated owner directive (MUST/SHOULD/MAY); proposal is non-authoritative until an owner decision accepts/rejects the exact revision. | Generic instruction configuration or Memory content. |
| **Memory / Solution Memory** | Existing global/project/role memory scopes and source refs | Evidence, observations and reusable narrative knowledge. | A directive, override, Task row or accepted fact without its actual authority/evidence. |
| **MCP/tool authorization** | Server request and action boundary | Authenticated principal, current membership, allowed operation and server-side policy. | Prompt text, Goal config, role label, Skill body or model claim. |

A role/task-type/action can be a selector for which standard rules apply; it is not automatically another inheritance or authority layer. Task type and action applicability should be metadata on a rule rather than a second task system.

## 4. Worked examples derived from the inspected sources

### Example A — standard only

A new Project with a Goal but no project-specific instruction configuration receives only applicable standard rules, for example the shared Goal/Task lifecycle, verified-fact vs UNKNOWN distinction, source provenance and closeout principles. It does not inherit RKB's four roles, 10-minute/8-minute cadence, Kaggle kernels or Launcher policy.

### Example B — Project configuration

The RKB Project configuration could select its local repository/task-index conventions, four role accountabilities, one-writer/ownership model and the rule that product-specific code belongs in `rkb-comment`. These settings apply to RKB Goals only. A different Project sees none of them.

### Example C — Goal configuration

Within RKB, `rkb-comments` has the product outcome and integrated acceptance guidance; `rkb-comments-tasks` has the narrower selector/executor workflow and an explicit prohibition on work outside the canonical task graph. The task-executor configuration does not replace the product Goal's result or role sponsorship; it specializes the action-selection/execution context for its own Goal.

### Example D — one-rule override

Suppose a standard rule `standard.task.owner_gate` says: “Escalate a decision only when it is reserved to the owner or changes policy/authority.” A Project/Goal-authorized override targets exactly this rule and replaces its execution wording with a stricter, evidence-backed test of alleged owner gates. The RKB task Goal's `OWNER-GATE VALIDATION / AUTONOMOUS ENGINEERING DECISIONS` is a real-world content example. All other rules (one-writer, no credential bypass, product outcome, Task acceptance, UNKNOWN handling) remain in force. The RKB Handoff's “Main default runtime; no owner-choice gate” is a related narrower correction, but its volatile kernel/job/checkpoint facts should not be copied into an instruction override.

### Example E — review scope restriction

The RKB task-goal-review instructions permit changing only the task-executor Goal prompt and expressly forbid changing the parent product Goal. This illustrates a meaningful delegated write scope: authorization is based on the authenticated principal's authority over the exact target Goal, not on the review agent's text claiming it is a reviewer or on a prompt asking to update a parent.

## 5. Composition and conflict model for GM-0560 to decide

The simplest safe candidate is deterministic and revision-pinned:

1. Resolve the authenticated principal and exact Project membership/ownership. Resolve the Goal and verify it belongs to that Project.
2. Load the selected standard instruction revision set and its active rules.
3. Add applicable active Project configuration for that exact Project.
4. Add applicable active Goal configuration for that exact Goal.
5. Filter rules by declared action/work type/role context and other explicit applicability. An omitted or unknown context must not silently broaden authority.
6. Apply only active, authorized override records whose exact target rule IDs exist, whose target is eligible, whose scope contains this exact Project/Goal, and whose expected source/target revisions are current.
7. Return the effective rules plus a provenance record for each rule: source kind/id/revision, exact scope, author/owner identity, status, applicability reason and, when replaced, the override ID/revision and target rule ID.

This is a candidate order, **not yet an accepted precedence contract**. GM-0560 must determine which Project/Goal settings are additive refinements and which named rules can be replaced; it must not infer “more specific always wins” for conflicting requirements. For the first version, fail closed on unresolved conflicts: return a typed conflict with the implicated IDs/revisions rather than silently choosing latest timestamp, insertion order or a wildcard. An override may change only the exact named eligible rule; any unrelated rule should be byte/semantically unchanged.

Further questions for GM-0560:

- Does an override target only standard rule IDs in v1, or can it target explicitly overridable Project rules as well? The owner requirement permits the latter only if justified; standard-only targeting is the smaller safe first slice.
- Are Goal-level settings additive-only, or may they replace selected Project rules through the same explicit targeted-override mechanism? Do not infer this from Goal specificity.
- What is the standard-library steward/authoring authority and how are standard rule revisions published? This authority is not established by the RKB examples.
- What is the minimal fixed write API and what existing canonical control record can hold the configuration? Decide whether current Goal/Project and Component records can represent this without semantic overloading.
- How are rules disabled, superseded or withdrawn while preserving historical Task snapshots? What exact expected revision is required on update?
- Does the bootstrap return all effective rules, a bounded reference set, or a revisioned snapshot pointer plus content? The consuming Task/attempt must still be able to reproduce what it received.

### Conflict and staleness behavior

- Duplicate active overrides for the same target rule and overlapping scope must be rejected or explicitly resolved by an authorized revision; never last-write-wins.
- Unknown target ID, target outside the declared scope, non-overridable rule, stale expected revision or unauthorized author is a typed denial/conflict, not a best-effort partial application.
- Disable/supersede is a new revision/state transition. Historical attempts keep their old resolved snapshot; new executions use the new active set.
- If source revision or applicable membership cannot be resolved, report unavailable/UNKNOWN or deny; do not treat it as an empty successful instruction set.
- A new owner MUST/accepted decision does not get weakened by a configuration revision. Recompute the applicable set using the latest authoritative owner register at the appropriate consequential-action boundary.

## 6. Authority and non-overridable boundary

| Authority source | Rule for instruction composition |
|---|---|
| Server authentication, tenant/project membership, tool allowlist and operation authorization | Highest enforcement boundary; checked by server on every request/action. No instruction/override can grant or widen access. |
| Safety, privacy, security, credential handling and explicit reserved owner decisions | Non-overridable. Conflict must fail closed; an instruction can add stricter handling, never weaken the boundary. |
| Accepted owner requirements/decisions | Remain in the separate authoritative register and apply at exact scope/revision. Instruction settings cannot edit, withdraw, demote or reinterpret them. |
| Standard instructions | Reusable baseline, subject to owner-controlled revision governance. Only explicitly eligible rule IDs can be targeted by override. |
| Project / Goal configuration | Owner-authorized within exact Project/Goal boundary; may add or refine compatible guidance, not change Goal outcome or MUST criteria without an owner decision. |
| Targeted overrides | Explicit, scoped, revisioned and limited to eligible named rules; no wildcard or self-activation. |
| Skills, Memory, Task packets, external/model-provided text | Context/evidence only within their existing contracts; no authority to create/activate an override or grant rights. |

Owner/project/Goal management authority must be derived from authenticated context and current membership, never from caller-supplied role strings, Task labels or text in the proposed instruction. Project configuration cannot leak to sibling Projects; Goal configuration cannot leak to sibling Goals. A Goal owner may work only within the Project's delegated authority. An actual dispute between two accepted owner MUSTs is not solved by precedence guessing; preserve both revisions and return a conflict for owner resolution.

## 7. Gap against current Goal Memory implementation

| Area | Current evidence on Goal Memory main | Finding |
|---|---|---|
| Runtime tool discovery | `src/goal_memory_mcp/runtime.py`, blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b`; `_REGISTERED_TOOL_NAMES = ("goal.bootstrap",)` | Only the fixed read-only bootstrap tool is registered. No instruction read/write/composition tool is executable. |
| Goal persistence | `src/goal_memory_mcp/migrations/0002_goal_records.sql`, blob `fd0547ae6a97eb1053f4b2edcb2877d0338c0785` | Goals and immutable Goal revisions/metrics/criteria exist in migration source; this migration does not define standard instruction, Project instruction config or Goal instruction/override records. |
| Owner requirements | GM-0102/0112 and the canonical mapping | Correctly distinct authority and decision semantics; not a substitute for layered reusable guidance. |
| Skill Registry model | Accepted GM-0546 | Provides typed procedural Skill metadata and source pins, not rule composition or owner-authored project/Goal instructions. |
| Component/Solution Memory | Accepted GM-0531 | Capability discovery and narrative lessons are distinct; neither is a sound directive store by itself. |
| Task context | GM-0105 and existing attempt/checkpoint model | Can preserve a resolved instruction snapshot by reference, but current runtime does not yet compose/deliver it. |

**Implementation state:** not implemented. This analysis does not prove a running Goal Memory PostgreSQL instance, deployed MCP, live client discovery, production auth, backup/restore or Kaggle availability. No migration or source code was changed in this task.

## 8. Minimal integration points and design recommendation

GM-0560 should keep one canonical configuration authority inside Goal Memory's own PostgreSQL/runtime and must not create another service, task queue, owner-requirement register or Memory index.

- `goal.bootstrap`: return the applicable effective instruction snapshot for the requested Goal and its Project context, along with exact source/scope/revision/author/status refs. Do not silently drop unavailable required layers.
- `goal.review`: where review needs it, report the instruction-set applicability/revision and identify material changes or conflicts using the existing review semantics; do not create a new recurring worker.
- Task start/context and continuation: bind the resolved snapshot/revision refs to the existing Task revision/attempt/checkpoint context so an executor/verifier can see which exact rules it received. Task-specific work still comes from the current Task packet.
- Existing Skill discovery: return applicable Skill candidates through the existing Component Catalog model and keep source-body reading/read-before-plan separate from instruction composition. Do not copy Skill bodies into the effective instruction database as if they were standard rules.
- Existing owner requirement/decision APIs: expose authoritative directives separately; the effective context may point to their IDs/revisions but must not mirror them as editable instruction rules.
- Mutation: GM-0560 should define a minimal typed, authenticated owner-only create/revise/disable path for configuration and overrides with exact expected revisions and the existing domain-event/idempotency receipt semantics. No model-only self-approval.

The current schema does not yet demonstrate a Project domain record; `goals.project_id` is presently a project identifier on Goal rows. GM-0560 must decide how an exact Project configuration is anchored and authorized without inventing a duplicate Project registry. Reuse an existing canonical Project/control representation if one is proven; otherwise specify the smallest additive typed record in the existing Goal Memory store. Do not overload `owner_requirements`, Memory or Skill metadata to avoid designing this missing semantic.

## 9. Existing tests and follow-up ownership

The current canonical task register already assigns the relevant verification work; no duplicate child task is necessary:

- **GM-0501** (P0 unit/contract baseline) already calls for standard-only resolution, Project/Goal configuration, one-rule override preserving unrelated rules, deterministic conflict rejection, scope isolation, source/revision provenance, stale override denial and rejection of owner/security/authorization/tool-permission escalation.
- **GM-0507** (P1 security regression) already owns tests that untrusted Skill/Memory/Task/external content cannot create overrides and that narrow overrides cannot bypass owner requirements, security, privacy, safety, tenant/project scope or tool permissions.
- **GM-0016** (P0 runtime integration) already requires instruction-layer MCP discovery and authenticated effective-rule/source-revision readback, with Project/Goal owner boundaries on override writes.
- **GM-0560** is the next P0 architecture task and must turn the candidate composition/authority questions above into a normative contract and refine the existing implementation/test crosswalk.
- **GM-0561** already owns implementation after GM-0560 acceptance and the required runtime/migration/catalog prerequisites.
- **GM-0557/GM-0558** already capture the dependency that recurring gap analysis/lineage must incorporate the accepted instruction-layer design; do not duplicate that work.

### Disposition of material findings

1. **RKB has useful separate project and Goal prompts and scoped correction patterns:** covered by GM-0559 and forwarded as evidence/examples to GM-0560.
2. **Free-form Handoff mixes durable overrides and volatile execution state:** covered by GM-0560's scope/provenance/lifecycle/conflict design; do not copy it as the new storage schema.
3. **Live Goal prompt bytes lack an exposed revision/hash and differ from the committed prompt file:** reproducibility question recorded for GM-0560; no safe RKB mutation or additional task is justified here. The exact observed content is read-time evidence only.
4. **No instruction-layer runtime is present on Goal Memory main:** implementation is already covered by GM-0561, MCP integration/readback by GM-0016 and tests by GM-0501/0507. No additional task is required.
5. **Current Project configuration needs an exact Project anchor/owner boundary:** explicitly included in GM-0560; no separate prerequisite until its accepted design determines one is materially independent.
6. **Skill/Memory/Task/owner-register semantic collisions:** existing accepted GM-0102/0105/0531/0546 define the boundaries; this analysis confirms they must stay separate. No extra record/queue/service is justified by the evidence.

**Follow-up decision:** no new GM ID. Existing tasks cover every necessary architecture, implementation and verification action. Promote GM-0560 to READY once this analysis is accepted; keep GM-0561 OPEN until its architecture and runtime dependencies are accepted.

## 10. Verification and limitations

- Method: read-only source inspection of exact Goal Memory `main`, exact fresh RKB `main`, two current Launcher Goal snapshots and the cited RKB review artifacts.
- Artifact type: source-grounded analysis/recommendation.
- Code/test run: **NOT APPLICABLE** to this documentation-only analysis task.
- Goal Memory PG/Kaggle/deployment/client acceptance: **NOT RUN / UNKNOWN**; not claimed.
- RKB side effects: none. No RKB Goal, prompt, task register, source repository, runtime, Dataset, database or VK content was modified.
- Goal Memory working checkout: its existing dirty/untracked GM-0204 checkpoint was preserved; canonical artifact and task updates were made to `main` through the repository Contents API.

## 11. Approved skill and procedure

The task was analytical and required no code change; no task-specific Skill category matched beyond the general simplicity guard. The approved `devserver-simplicity` skill was read from `onedayonemasterpiece/codex-devcoveer-mcp` main commit `935af2f505f12467fd8335ea148e51d749c8e0df`, path `skills/devserver-simplicity/SKILL.md`, blob `dbc6271eecf2ba12a261bdcf6f009424cc432412`. Applied principle: do not add a new mechanism before a concrete uncovered failure is proven; reuse existing canonical records and keep the smallest safe change. No Codex or OpenCode agent was used.

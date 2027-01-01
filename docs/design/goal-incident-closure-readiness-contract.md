# Goal and Incident closure-readiness projection contract — GM-0582

**Task:** GM-0582 — [ARCHITECTURE] Goal/Incident closure-readiness projection  
**Parent:** GM-0581 source analysis  
**Status boundary:** architecture contract only; no runtime implementation or target acceptance is asserted.  
**Canonical source baseline:** main at 39eff9eb030a89dba7c55eb5b24c9d59f91307f4.

## 1. Decision and scope

The existing accepted contracts define the authority, records and transition boundaries needed for Goal achievement and Incident closure, but leave the exact per-criterion/per-gate readiness projection underspecified. Implement one **derived, read-time projection** at the existing goal.review and Incident review surfaces.

Do not create a persisted checklist, checklist entity, readiness status column, registry, table, queue, scheduler, new tool family or second acceptance authority. The projection is computed from current canonical Goal Memory records and exact evidence references. A returned readiness view is diagnostic evidence; it does not change Goal or Incident state and is not itself a transition receipt.

Keep four decisions separate:

1. **Goal achievement** evaluates the current Goal outcome, mandatory criteria and guardrails, then requires an explicit owner-authorized goal.transition to achieved.
2. **Incident resolution** evaluates restored production/domain behavior and the declared verification window.
3. **Incident closure** evaluates the Incident-specific review and follow-up disposition after the required recovery/resolution evidence.
4. **Problem resolution and Hypothesis evaluation** retain their own revisions and evidence; neither is implied by closing an Incident.

A single ready_to_close Boolean is prohibited: it would conflate distinct records, lifecycle transitions and accountable authorities.

## 2. Normative invariants

- Goal, Incident, Problem, Hypothesis and Task remain canonical domain records with existing immutable revisions and independent lifecycles.
- Existing goal.review, Incident read/review/transition/close, domain_events, and GM-0534 incident_context are the integration surfaces. No new public tool is required by this contract.
- A readiness projection is read-only. Only the existing revisioned mutation boundary may transition a Goal or Incident.
- Evidence authority is preserved: VERIFIED, OBSERVED, ACCEPTED_DECISION, PROPOSED and UNKNOWN are not interchangeable.
- UNKNOWN is epistemic data, never a pass, failure, empty-success result, Task status, Incident status or owner decision.
- stale and unavailable remain distinct. Freshness follows the authoritative source's own revision/window contract; do not invent one global age threshold.
- Missing data is not not_applicable. Applicability must be established by the current Goal/criterion revision or an exact accepted owner decision.
- An UNKNOWN blocks only the transition or conclusion that depends on that exact fact. It does not suppress unrelated reads or independent safe work.
- Host/DevCoveer operational incidents, local tests, a commit, a provider ACK or a Launcher completion are not substitutes for Goal Memory domain records or production/domain readback.

## 3. Shared evidence vocabulary

### 3.1 Criterion and gate evaluation

Each Goal criterion/guardrail row and each applicable Incident gate uses this derived evaluation vocabulary:

| Evaluation | Meaning | Consequence |
|---|---|---|
| met | Fresh authoritative evidence satisfies the exact current revision, population and declared window. | This row is covered; all other applicable rows remain independently evaluated. |
| unmet | Authoritative current evidence establishes that the requirement is not satisfied. | A transition requiring this row cannot proceed. Record the concrete gap and next safe correction. |
| UNKNOWN | The authority did not establish the fact, evidence conflicts, a read is incomplete, or an operation outcome is ambiguous. | Neither pass nor fail. Preserve the reason, source and last observation; perform a safe distinguishing read. |
| stale | A source returned evidence, but its own revision/freshness rule says it is no longer current. | Not valid current proof. Re-read the same authoritative source. |
| unavailable | The bounded authoritative read failed or the source is inaccessible/not deployed. | Dependent conclusions remain UNKNOWN; do not report a verified-empty result. |
| not_applicable | Current revision/accepted applicability evidence establishes that this row does not apply. | Exclude only from this revision's applicable gate set and retain the exact rationale/reference. |

A successful authorized query returning zero rows is a verified-empty observation, not an unavailable source. If a query fails, a source is unconfigured, membership is incomplete, or pagination/truncation prevents completeness, do not encode that result as empty success.

### 3.2 Source coverage

Reuse GM-0574's source-coverage vocabulary without creating another registry:

complete, partial, stale, unavailable, not_configured, not_applicable, not_inspected.

Coverage reports which required bounded sources were actually inspected at their authoritative scope. It does not imply that every external system was searched. A required source that is partial, stale, unavailable, not configured or not inspected cannot support a complete readiness conclusion; only the rows dependent on that source become UNKNOWN/stale/unavailable as appropriate. Preserve independently verified rows.

## 4. Goal criterion and guardrail projection

goal.review returns one row for every criterion and guardrail in the exact current Goal revision. The row is derived from existing Goal/criterion records, versioned decomposition (when applicable), Task DAG and evidence/run receipts.

### 4.1 Required row fields

| Field | Contract |
|---|---|
| goal_id, goal_revision | Exact Goal identity and immutable revision evaluated. |
| criterion_ref, criterion_revision | Stable criterion/guardrail identity and exact current revision; never identify a criterion by title alone. |
| kind, force | Success criterion or guardrail, plus its existing MUST/SHOULD/MAY force. Do not silently promote or downgrade force. |
| applicability | applicable, not_applicable or UNKNOWN, with source-backed basis. |
| evaluation | One value from §3.1, with an explicit reason where it is not met. |
| evidence_class | Actual source authority: VERIFIED, OBSERVED, ACCEPTED_DECISION, PROPOSED or UNKNOWN. |
| source_refs, source_revision | Typed evidence/source references and exact source revision; prose summaries are not proof. |
| observed_at, freshness, snapshot_ref | Source-native observation time/freshness and the coherent Goal Memory read snapshot. |
| coverage_path | Direct Goal→Task path for a simple Goal, or exact versioned decomposition section→Task revision→attempt/run/evidence path for a complex Goal. |
| task_refs, milestone_ref | Exact contributing Task revisions and optional versioned decomposition section. Do not claim contribution from title similarity. |
| verification_ref | Exact target/run/verification window and same-run output/domain readback when runtime proof is required. Omit only when not applicable under the criterion contract. |
| remaining_reason, next_safe_action | Concrete unmet/unknown/stale/unavailable reason and one safe read, experiment or existing Task that can advance this row. |

### 4.2 Aggregate Goal view

The enclosing projection reports, without collapsing row-level evidence:

- exact Goal ID/revision, owner, outcome and primary metric observation with source-native freshness;
- mandatory criterion and guardrail coverage, including orphan, unverifiable and inapplicable rows;
- whether formal milestones apply, or the concise reason this Goal uses direct Goal→Task tracking;
- exact versioned decomposition reference and whether it is current for Goal, requirement, criterion, guardrail and constraint revisions;
- current goal.review trigger, affected paths and accepted evidence that remains valid versus evidence invalidated by a material change;
- source coverage and all dependent UNKNOWNs;
- nearest incomplete capability/proof boundary and independent READY branches.

A Goal with one obvious output may use direct Goal→Task tracking; do not invent milestones. For a complex Goal, reuse the existing versioned decomposition and Task DAG. A newly run window or newly accepted Task does not, by itself, make a plan stale or complete.

Only applicable owner-MUST criteria and mandatory guardrails are achievement gates. SHOULD/MAY items remain visible with their actual force; they are gates only where the current accepted Goal/requirement semantics make them mandatory. Do not infer this from an executor's preference.

## 5. Incident closure projection

The Incident review view is pinned to one exact Incident ID and revision. It uses the canonical Incident revision, timeline, typed evidence and the existing lifecycle; it does not create another Incident/checklist record.

### 5.1 Required gate rows

Each row identifies incident_id, incident_revision, gate_ref, applicability, evaluation (§3.1), source/evidence references, source revision, observation/freshness, severity-policy reference where relevant, and a concrete remaining reason/next safe action.

| Gate | Evidence required |
|---|---|
| Impact and timeline | Current factual timeline, known/unknown impact, severity source, affected project/Goal/component links and immutable evidence references. |
| Restoration | Fresh production/domain readback of the declared restoration condition, with exact target/release/database/runtime pins and same-run result where applicable. |
| Monitoring | Declared verification-window definition, start/end, measured signals, source-specific freshness and exact evidence of pass/fail/incomplete. One convenient sample is not a completed window. |
| Resolution | Every applicable, Incident-specific resolution condition and declared acceptance gate has passed. If a reproducer/non-reproduction check is part of this Incident's declared conditions, require its authoritative evidence; a check that is not applicable is not a gate. When a required check lacks a source receipt, its evaluation is UNKNOWN, not “not reproduced”. |
| Post-incident review | Severity-proportionate review, factual chronology/impact, lessons/causal assessment where known, exact corrective/preventive Task IDs or an evidence-backed no-action rationale. |
| Independent links | Related Problems, Hypotheses and Goals with their own exact revisions/evidence state. Display these links; do not transition the linked records as a side effect. |

An Incident-context summary (incident_context from GM-0534) is risk/relevance context, not a closure decision. It does not itself prove restoration, completion of a verification window, post-incident review or authority to close.

### 5.2 Lifecycle gates

| Transition | Required evidence before the existing mutation |
|---|---|
| recovering → monitoring | Fresh authoritative production/domain readback demonstrates the declared restore condition for the exact target. A fix commit, push or local test is insufficient. |
| monitoring → resolved | The declared verification window has ended and passed with fresh, source-backed signals; all other applicable Incident-specific resolution conditions are met. Require reproducer/non-reproduction evidence only where that check is part of the declared resolution conditions; an inapplicable check is not a gate. An incomplete window remains open/monitoring. |
| resolved → closed | Factual timeline/impact and the appropriate post-incident review are present; every required close gate is met; exact follow-up Task IDs or reasoned no-action are recorded. The existing severity policy determines whether stronger review is required. |

The exact lifecycle transition handler remains authoritative and appends the Incident timeline/domain-event receipt atomically with the mutation. A displayed projection never commits the transition. A critical/severe Incident keeps its stronger applicable review. If severity or its governing policy is UNKNOWN/unavailable, do not silently select the lighter review.

## 6. Goal and Incident authority decision tables

### 6.1 Goal achievement

| Current evidence | Projection result | May the existing Goal transition proceed? |
|---|---|---|
| Fresh primary outcome is met; every applicable owner-MUST criterion and mandatory guardrail is met; evidence matches the current Goal revision. | Achievement evidence satisfied. | Eligible for explicit owner-authorized transition only. |
| Any applicable mandatory row is unmet. | Goal gate not satisfied. | No. Correct the gap or obtain a legitimate owner-authorized revision of the governing requirement/Goal where permitted. |
| Any applicable mandatory row is UNKNOWN, stale or unavailable. | Achievement cannot be established. | No. Re-read/probe the authoritative source; do not treat uncertainty as a failure or a pass. |
| A row is not_applicable with exact current revision/accepted decision basis. | Row excluded from this revision's applicable gate set. | Only if all other mandatory evidence is met. |
| Tasks/milestones are accepted or all windows/commits are complete, but the primary outcome or a mandatory criterion lacks proof. | Product progress only. | No. |

Even a fully satisfied projection is not a Goal state mutation. Goal achievement remains a consequential owner-authorized goal.transition; the server revalidates the current revision, evidence and authority at mutation time.

### 6.2 Incident resolution and closure

| Current evidence | Lifecycle result |
|---|---|
| Restore readback absent, partial or not tied to the exact target. | Do not advance recovering→monitoring; restoration remains unmet/UNKNOWN. |
| Restore proven, but declared monitoring window has not completed or its signals are stale/unavailable. | Remain in monitoring; do not resolve. |
| Verification window passed; all applicable Incident-specific resolution conditions are met; appropriate post-incident review and follow-up/no-action still outstanding. | Resolution may be considered under the existing transition contract; closure remains unavailable until close gates are met. |
| Required timeline/impact/review/follow-up evidence is met and severity policy is satisfied. | Existing incident.close may proceed after revalidation and explicit mutation receipt. |
| Severity/policy or a required source is UNKNOWN/unavailable. | Do not assume a weaker gate or report closure-ready. |
| Linked Problem remains open but Incident-specific restoration, monitoring, resolution and closure gates are satisfied. | Incident may close; the Problem remains open with its own next action. |
| Linked Problem remains open and a current mandatory Goal criterion depends on fixing it. | Incident may close independently; Goal criterion remains unmet/UNKNOWN, so Goal cannot be achieved. |

## 7. Independent lifecycles, decisions and follow-up

- An Incident may close while a linked Problem remains open. Incident close never mutates the Problem or Goal.
- problem.resolve requires the exact current Problem revision, identified root cause, corrective artifact/change and authoritative evidence that the defect is no longer reproduced under relevant conditions. A fix commit or closed Incident alone is insufficient.
- hypothesis.evaluate records supported, rejected or inconclusive for an exact revision, with the executed distinguishing experiment and evidence. It does not automatically close a Problem or Incident.
- PROPOSED remains non-authoritative. Only an authenticated owner decision against the exact proposal and requirement revisions can accept/reject/withdraw/supersede the requirement. Silence, an agent recommendation or model-generated waiver is not consent.
- No generic agent-controlled waiver of an internal guardrail is introduced. If the owner changes a requirement within their authority, preserve the old revision, exact decision and rationale, then recompute only affected Goal paths.
- Task closeout remains its own gate. It requires exact current Task revision, criterion proof, artifact readback, no unresolved conflicting operation and exactly one existing follow-up disposition: resolved_in_scope, existing_task_ids, new_child_task_ids already committed to the one canonical register, or no_follow_up with an evidence-backed reason. Do not create child Tasks as a side effect of closeout.

## 8. Snapshot, authorization and non-disclosure

1. Derive the principal only from the trusted authenticated MCP transport; re-check current tenant/project membership on every call. A caller-supplied project, Goal, Incident, Task, role or operation ID is a selector, never authority.
2. Resolve the selected Goal/Incident to its canonical project before projecting linked records. Preserve existing FORBIDDEN / NOT_FOUND non-disclosure: do not reveal whether an out-of-scope Incident or Problem exists.
3. Read Goal, requirement, criterion/guardrail, decomposition, Task/DAG and same-database Incident/Problem/Hypothesis records on one coherent authorized Goal Memory PostgreSQL snapshot. Return the existing database/writer/schema generation and snapshot reference; do not mix cached Incident rows with newer Goal/Task rows and label the whole response current.
4. External production/provider evidence retains its own source-native operation/run ID, revision and observation time. Do not pretend it shares the PostgreSQL snapshot. Match using GM-0534 exact typed links (project, Goal, Task, component/version or exact provider request/operation/run identity), never title similarity.
5. If a required source is partial/unavailable/stale/not configured/not inspected, preserve other verified rows but mark coverage and dependent evaluations honestly. A successful empty query is distinct from query failure.
6. Do not fetch providers, start monitoring, mutate a Goal/Incident, create a Task, change a decision or dispatch work as a side effect of goal.review or Incident review.
7. An UNKNOWN affects only the dependent conclusion/action. Independent safe reads and non-conflicting Tasks remain eligible.

## 9. Worked cases

1. **Simple Goal, one output.** Record why milestones add no value. goal.review evaluates each criterion directly against the Goal and contributing Task/release evidence. An accepted Task does not imply the outcome is met; the owner may transition to achieved only after fresh primary-outcome and all mandatory gate evidence.
2. **Complex Goal with parallel milestones.** Use the existing versioned decomposition and Task DAG. An accepted milestone proves only its named capability/consumer. An unrelated open/UNKNOWN branch preserves its own state; the overall Goal remains ineligible while any mandatory final criterion/guardrail is not met.
3. **Primary metric passes, guardrail conflicts.** The metric row is met, but a mandatory data-integrity/security/resource guardrail is unmet or UNKNOWN. The Goal is not eligible. Do not average the violation into the metric or convert missing proof to not-applicable.
4. **Partial Incident recovery.** A fix commit and local tests pass, but production/domain readback is absent or partial. The restoration gate is UNKNOWN/unmet; do not enter monitoring. The verification window has not passed, so do not resolve or close.
5. **Incident closed, Problem open.** Restoration, declared monitoring window and proportional post-incident review are proven. Incident may close with an explicit follow-up/no-action disposition. If root cause/non-reproduction is not proven, linked Problem remains open. A Goal criterion depending on that correction independently remains unmet/UNKNOWN.
6. **Critical/severe Incident.** Apply the stronger review required by the authoritative severity policy. An unreadable policy or UNKNOWN severity cannot silently lower the bar.
7. **Stale/unavailable source.** Keep last observation time/revision and source reason; mark the source and dependent conclusion stale/unavailable/UNKNOWN. Do not claim incident-free, verified-empty, a passed monitoring window or achieved Goal from a missing response.
8. **Owner proposal versus no-action.** A proposal to withdraw a MUST remains PROPOSED until owner decision on exact revisions. Separately, a factual post-incident review may conclude no corrective Task is warranted and record a reasoned no-action disposition. That does not resolve a linked Problem, waive a Goal criterion or make the Goal achieved.

## 10. Existing-tool and record ownership

| Existing owner | Contract integration; no duplicate subsystem |
|---|---|
| GM-0207 — Goal persistence | Exact Goal/metric/observation/criterion/guardrail revisions and source refs. |
| GM-0209 — Incident/Problem/Hypothesis mapping | Incident timelines, evidence, exact typed relations and independent Problem/Hypothesis revisions. |
| GM-0401 — Goal tools/review | Implement criterion rows, primary outcome freshness, applicability, decomposition/Task coverage, source coverage and goal.review aggregation in one authorized snapshot. |
| GM-0410 — Incident lifecycle tools | Implement Incident review gate rows and existing transition/close validation with atomic timeline/domain-event receipt. |
| GM-0412 — Problem/Hypothesis tools | Keep causal resolution and experiment verdicts independent. |
| GM-0501 — unit/contract/security tests | Synthetic matrix for evaluation states, freshness, empty vs unavailable, authorization, owner boundary, window gates, severity, no-action and independent lifecycle transitions. |
| GM-0520 — release readiness/Goal closure | Verify final product/Goal criteria and target evidence; no checklist Boolean substitute. |
| GM-0558 — recurring Goal gap analysis/lineage | Trigger-aware source/revision freshness and affected-path review using existing records. |
| GM-0575 — Goal-wide blocker review/unblocking | Consume existing review/source-coverage state and existing Task/Problem/Hypothesis/claim/Launcher mechanisms; no second checklist scheduler. |

Canonical persistence remains in existing Goal, criterion, Incident, Problem, Hypothesis, Task and domain_events records. Source refs and derived rows are not new authorities. GM-0016 and GM-0518 retain the live target/integration and end-to-end evidence boundaries.

## 11. Verification boundary and task disposition

This artifact is an architecture contract. Its acceptance requires full canonical readback and independent architecture review, not an artificial PostgreSQL/Kaggle run. Implementation and synthetic regression cases remain with the existing owners in §10. Runtime paths, authorization, transaction isolation, live verification windows, deployment, backup/restore and target acceptance remain UNKNOWN until their exact independent evidence exists.

**No new Task is warranted.** GM-0581 identified material projection-contract detail, and this artifact closes that architecture gap within GM-0582. Every implementation/test/live gap maps to an existing stable Task in §10. No new table, registry, queue, scheduler, tool family, Task ID or checklist lifecycle is introduced. GM-0582's acceptance does not accept those implementation Tasks or the overall Goal.

## 12. Source pins

All sources below were fetched from canonical main at or before 39eff9eb030a89dba7c55eb5b24c9d59f91307f4:

| Source | Git blob | Clauses used |
|---|---|---|
| docs/research/goal-incident-closure-checklist-utility-analysis.md | 68abd5ebab3262ce19dd331c6529e171184cb78f | GM-0581 reuse decision, lifecycle boundaries, eight cases, source/implementation/test/live evidence crosswalk. |
| docs/design/goal-milestone-and-run-coverage-contract.md | bbb88ab72521f9357d95dcb447f42329a2b048ab | Goal applicability, criterion/guardrail coverage, direct Goal→Task versus versioned milestone path, goal.review projection. |
| docs/design/closed-loop-goal-execution-contract.md | 074a3eec9b32a9c0f8cf3bcbda1aad3ada6d048d | Read-only Goal review, incident_context, lifecycle separation, partial replanning, blocker/source coverage. |
| docs/design/incident-aware-execution-context.md | c04d020f4366949b4097084a5d262a45da4860d9 | Exact Incident links, same-snapshot semantics, source freshness and UNKNOWN/non-disclosure. |
| docs/design/control-tool-contract.md | e0a4c6aec32dfe7a3d1595426dd15bf9171f8143 | Goal transition, owner proposal/decision, Incident transition/close, Problem resolution and Hypothesis evaluation. |
| docs/design/task-lifecycle-contract.md | 95b0331927b61efd01898751953bbad8ed2b2e3b | Task acceptance and exact follow-up disposition. |
| docs/design/canonical-record-mapping.md | 87ff34b5495dd38023a1febc9a9cff059f1d6d60 | One Goal Memory persistence boundary and existing canonical records/receipts. |

**Precedence:** owner requirements and accepted owner decisions govern; master architecture/lifecycle and accepted contracts define the domain semantics; this artifact specifies only the derived closure-readiness projection and does not override them. The GM-0581 analysis is the discovery source, not a second authority.

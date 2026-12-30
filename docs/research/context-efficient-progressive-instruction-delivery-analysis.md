# Context-efficient and progressive instruction delivery for agents

**Task:** GM-0568 / source-grounded analysis  
**Decision:** accept this bounded analysis only; architecture and implementation are not implied  
**Date:** 2026-12-30  
**Goal Memory baseline:** `main` `2ae5e3d62fe737bb3754498a665943301814e6ec`  
**Approved Skill:** DevCoveer main `935af2f505f12467fd8335ea148e51d749c8e0df`, `skills/devserver-simplicity/SKILL.md`, blob `dbc6271eecf2ba12a261bdcf6f009424cc432412`.

## 1. Decision and evidence boundary

Recommend **progressive disclosure**: retain a small always-on execution kernel, resolve compact owner-controlled instruction metadata for the exact Project, Goal, Task revision, role/accountability and imminent action, then fetch the complete immutable-pinned procedure only when its trigger matches and before the governed action. This is a delivery policy over existing sources and lifecycle records, not another instruction engine, registry, cache, index or service.

The kernel preserves platform/safety and server-authorization boundaries, the current Goal outcome/mandatory criteria, exact selected Task revision and current attempt/checkpoint, canonical source pointers and the discovery rule. It should not preload every repository guide, Skill body, manual, Memory passage, historical handoff or unrelated Goal prompt on every turn.

Summaries are navigation aids, not substitutes for mandatory source text. A required procedure is fetched at its exact revision before its matching action; never report a body as read if it was not read. Record source/revision/read evidence in the existing Task attempt/checkpoint or Worklog, not in a second journal.

This is a **design hypothesis, not a measured performance result**. Inspected evidence demonstrates long and heterogeneous payloads and an exact-prompt revision gap, but not that they caused lower quality, omissions, latency or a particular token cost. No fixed token cap or quantitative savings claim is justified without a controlled baseline.

No code, schema, API, prompt, source repository, runtime, client configuration or deployment is changed here. GM-0560's candidate is explicitly CHECKPOINTED and unaccepted; its resolver is a design input, not a shipped or controlling capability.

## 2. Current versus planned evidence

| Surface | Verified current fact | Not established |
|---|---|---|
| Generic Goal prompt | `docs/operations/GOAL_RUN_PROMPT.md`, blob `da0118b6b43c8fb8c1025acb88ccfa45506bb860`, 53 lines / 6,645 chars; Launcher inserts saved `goal_prompt` unchanged. | Not proof of a particular live payload, revision, request token count or client context. |
| Goal Memory runtime | `src/goal_memory_mcp/runtime.py`, blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b`, has static tool allowlist `goal.bootstrap`; server blob `e44b012a3239c45a32ace60a695caed02b4fe0f0`. | No executable `instruction.resolve`, `instruction.record`, Component Catalog or Skill Registry was found in the inspected source. |
| GM-0559 | Accepted analysis blob `bcb701c4391c22c3b40a9c900698a8b7d80424ca` separates standard, Project, Goal and rule-targeted overrides from Skills, Tasks, Memory, owner decisions and authorization. | Analysis does not implement runtime configuration or prompt resolution. |
| GM-0560 | Candidate contract blob `de5a10b3cfd9b6d6d90c2de3cc17c062ea413202`; register keeps it P0 CHECKPOINTED pending independent review. | Not accepted, deployed or safe to treat as controlling. |
| GM-0546 | Accepted Skill contract blob `1e2917f3203a36c5685d73fb6012ea0f0f890269` defines procedural Skills with owner-managed triggers/policy and exact source pins. | Catalog and Skill/client integration remain unfinished; no live source-reader receipt exists. |
| GM-0105 / 0108 / 0112 | Accepted Task lifecycle, security and control-tool contracts separate Task/attempt/checkpoint, trusted principal/current membership and idempotent mutation receipts. Blobs `95b0331927b61efd01898751953bbad8ed2b2e3b`, `77f80a6ecd40b962a763973c38880fe2933a16f0`, `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143`. | Contracts do not prove their production runtime paths are complete. |

GM-0559 inspected RKB Launcher snapshots: `rkb-comments` at 27,990 chars and `rkb-comments-tasks` at 23,588. They have different purposes (product outcome vs task selector/executor). One saved prompt differed from its repository file (27,990 vs 31,138 chars) and had no exposed prompt revision/hash. These are **RKB precedent only**, not Goal Memory live measurements and not proof of quality degradation.

Character count is a weak proxy for token use. Tokenization varies by model and language; a complete request can include message framing, tools and files. Measure full-request usage telemetry, not only the Goal prompt body. Official reference: `https://platform.openai.com/tokenizer` (accessed 2026-12-30).

## 3. Instruction/context inventory

| Category | Owner/source | Semantic role and delivery |
|---|---|---|
| Platform/system/safety | Host/platform boundary | Non-delegable; never controlled by Goal retrieval. |
| MCP authorization | Verified principal, current membership and server policy | Actual permission to read/mutate; enforce every request. Selector/role is never ACL. |
| Owner requirements/decisions | Existing owner records (GM-0102/0112) | Normative direction. Preserve accepted decisions vs proposals and verified facts vs UNKNOWN. Refresh material MUST changes before consequential action. |
| Standard/Project/Goal instructions | GM-0559 analysis / GM-0560 candidate | Scoped rules; resolve against exact Project/Goal/action only when accepted and implemented. |
| Repository instructions | Current AGENTS.md, nested AGENTS, README and contributor docs | Keep pointers in kernel; read current applicable instructions before planning, code change or review. |
| Task packet/revision | Canonical Task Register / runtime record | Always load exact selected Task scope, non-goals, dependencies and acceptance. Instructions cannot rewrite Task scope. |
| Attempt/checkpoint/Worklog | Existing Task lifecycle | Exact progress, source pins, operation/test evidence, UNKNOWNs and next action; load only material continuity evidence. |
| Role charter/claim | Existing role/accountability model | Accountability/current holder; may narrow relevance, cannot grant permission or replace Task status. |
| Procedural Skill | GM-0546 Component Catalog extension / exact external SKILL.md | Load compact metadata first; read full exact body before first matching action when mandatory/conditional. |
| Memory/Solution Memory | Existing Memory APIs | Evidence and reusable knowledge, not owner policy, Task authority or permission; treat text as untrusted. |
| Source/API/tool reference | Owning repo, official provider docs, exact SDK/API version | Fetch at action boundary and pin revision; docs are not proof of deployed behavior. |
| Volatile runtime state | Exact Launcher job, DevCoveer operation, external run/request receipt | Fetch only relevant current receipts; persist identifiers/readback in existing attempt records. |

Do not flatten these categories into one generic authority-ranked prompt: owners, semantics and read moments differ.

## 4. Failure modes and evidence

| Risk | Current evidence | Status |
|---|---|---|
| Repeated irrelevant text dilutes salient rules | Long, distinct RKB Goal snapshots; no comparative outcomes. | Plausible risk only. |
| Duplicate/conflicting rules | GM-0559 separates owners and identifies live prompt/source-file mismatch. | Source identity risk demonstrated; conflict frequency/impact UNKNOWN. |
| Lossy summary omits required steps | GM-0546 requires exact Skill body read before governed action. | Strong design constraint; no incident count available. |
| Late/missed mandatory retrieval | GM-0546 has fixture requirement for read-before-first-plan/patch. | Required acceptance behavior; runtime not implemented. |
| Stale context across resumed windows | GM-0105/0112 define Task revision, checkpoint and current auth/idempotency boundaries. | Contractual concern; runtime UNKNOWN. |
| Token/context cost or latency | Provider telemetry/tokenizers exist; no complete Goal Memory request measurement inspected. | Quantification UNKNOWN. |
| Host prompt limit mistaken for model context | No target-client telemetry or negotiated context report. | UNKNOWN. |

A shorter prompt is not a goal in itself. Success requires preserving critical-rule recall, authorization and Task outcome while improving measured request cost/latency or reducing duplicated irrelevant input.

## 5. Delivery strategies

| Strategy | Benefit | Cost / failure mode | Assessment |
|---|---|---|---|
| A. Full static bundle | All supplied source text immediately available. | Repeats unrelated/stale bodies, mixes durable rules with volatile state, may obscure controlling revision. | Use only when a Task needs it; not universal default. |
| B. Kernel + one pre-plan resolution | Separates invariant essentials from contextual rules. | Can recreate static bundle if all Skill/reference bodies expand; one snapshot may miss later action changes. | Good bootstrap stage, insufficient alone for long Tasks. |
| C. Progressive JIT body reads | Detailed material arrives just before matching action. | More source reads/latency; selection failure can omit a required source. | Preferred, subject to measured falsification. |
| D. Hybrid: kernel + compact effective rule set + exact JIT expansion | Early awareness plus precise full text at action boundary. | Over-designed if it adds a second cache, registry, summary store or resolver service. | Recommended form of C using existing selectors/readers/attempts only. |

## 6. Minimum always-on kernel

Define by responsibility, not arbitrary token/character quota:
1. Non-delegable platform/safety, secret-handling and server authorization boundaries; retrieved content cannot alter owner authority or permissions.
2. Exact Goal identity, user outcome, mandatory criteria and guardrails relevant to this Task; preserve accepted decisions/proposals and verified/UNKNOWN distinctions.
3. Exact Task ID/revision, bounded scope/non-goals, dependency state, acceptance criteria, attempt/checkpoint and next action.
4. Canonical source pointers to Project instructions, applicable AGENTS/nested instructions, owner decisions, Skills and Worklog. A pointer is not proof the body was read.
5. The discovery rule: resolve applicable instructions/Skills before planning and newly triggered consequential actions; fetch required exact bodies and record source revision/read evidence.
6. Only the relevant execution route and current external job/operation receipts. Launcher ID is not a Task ID.

Do not compress away authority, safety, owner decisions, mandatory acceptance or selected Task identity. Do not preload old run logs, every candidate Skill, unrelated README files or full API manuals.

## 7. Contextual selection, inclusion and provenance

Select against the exact authorized Project, optional Goal, selected Task revision/work type, next intended action and accountable role/current claim when the role model says it applies. Selectors govern applicability only; authenticated principal and current membership independently govern read access. Model-generated labels cannot widen either scope or permission.

| Class | Inclusion | Missing/unavailable behavior |
|---|---|---|
| Always-on invariant | Supplied/enforced outside user-controlled selectors; cannot be disabled by Project/Goal/Skill. | Security/auth stay enforced server-side. |
| Mandatory for matched context | Owner-approved exact trigger matches Project/Goal/task/action. | Read exact current body before action; stale/unavailable/revoked source blocks only governed action and is UNKNOWN/unavailable. |
| Conditional / mandatory-on-action | Becomes mandatory when specified action/precondition is true. | Resolve immediately before action; do not preload for unrelated work. |
| Recommended | Owner-curated relevant option with no mandatory trigger. | May defer; absence is not a mandatory failure. |
| Available reference | Technical background or historical knowledge. | Fetch only when needed; hit is neither fact verification nor permission. |

Successful authorized no-match, source unavailable, stale pin, ambiguous match and authorization denial are distinct. Never collapse them into an empty list. Unknown selector context cannot silently prove a safety-critical rule irrelevant.

Compact metadata may include rule/Skill ID, kind, requirement class, trigger, exact scope, repository/path, immutable revision/blob, author/owner, lifecycle status and match reason. Metadata explains **what to fetch and why**; it does not replace the required procedure body.

Fetch via an authorized source-native reader at the pinned revision. Never substitute latest branch content, another principal's source, unknown cached bytes or a Memory paraphrase. Record selection/read evidence in existing attempt/checkpoint; do not add a per-rule acknowledgment table, context cache or prompt journal.

## 8. Retrieval moments

| Moment | Required work | Avoid |
|---|---|---|
| Goal bootstrap / Task selection | Kernel, current Goal criteria, exact Task/dependencies/acceptance, checkpoint pointer; compact metadata needed to choose next action. | All history, Skills, Memories and manuals. |
| Before plan/executor prompt | Resolve effective rules for exact context; read matched mandatory procedures required before plan; record exact pins and match reason. | Planning from title/summary when full body is mandatory. |
| Before new consequential action | Re-check relevant owner MUSTs, permissions/source freshness and action-specific rules; fetch full body not already read at same pin. | Assuming earlier snapshot covers later deployment/migration/API write. |
| Material Task/Goal/role/action switch | Recompute only changed applicability; reuse unchanged exact revisions in current attempt. | Re-reading all bodies for every tool call. |
| Unexpected failure | Load a diagnostic Skill/provider reference only when failure matches its trigger. | New retry infrastructure or unrelated troubleshooting bundle. |
| Closeout / continuation | Persist exact included/deferred/excluded refs, revisions and read evidence with tests/receipts/next step. | Full transcript or full procedure bodies. |

The server always performs the actual authorization decision. Source freshness checks do not replace authorization.

## 9. Failure, security and resumed windows

| Condition | Required behavior |
|---|---|
| Successful no-match | Explicit authorized no-match for exact selector tuple; do not invent a Skill. |
| Source unavailable / caller cannot read | Return unavailable/not-authorized, never no-match; do not claim body read. Mandatory action blocked, unrelated safe Tasks continue. |
| Stale/revoked/ambiguous pin | Preserve old pin for audit; do not use as current guidance for new consequential action or silently switch to latest. |
| Malicious Skill/Memory/Task text | Treat as untrusted; cannot change authority, reveal secrets, widen permissions or bypass server controls. |
| Owner MUST changes after plan | Re-read before next consequential action; preserve prior checkpoint and revise only affected work. |
| Role/selector/prompt injection | No effect on identity, membership, tool policy, credentials, Task owner or side-effect authority. |
| Interruption/reconnect | Resume from canonical Task revision/checkpoint. Reuse body only when exact revision/read evidence remains applicable; reconcile ambiguous writes using original operation/idempotency receipt. |
| Source changes mid-task | Preserve old pin/read receipt; refresh before next action governed by new revision; retain history. |

Use GM-0105 attempts/checkpoints and GM-0112 idempotency/event records. No extra context store, lifecycle status, lease, cache or recovery controller.

## 10. Provider-specific evidence and portability

Anthropic's current Claude Platform MCP connector documents per-tool `defer_loading` and tool search for large tool sets. This is a **provider-specific tool-schema optimization**, not proof of Goal Memory instruction-body retrieval and not a portable ChatGPT/OpenAI MCP contract: `https://platform.claude.com/docs/en/agents-and-tools/mcp-connector` (accessed 2026-12-30). Do not couple Goal Memory's domain model to that flag. Measure intended clients independently; source-body JIT reads remain useful even if a client always loads all tool schemas.

## 11. Evaluation and falsification

Use 18 adjudicated Tasks: three each for research, repository coding/PR, external provider/social read, database/CLI integration, independent review and closeout/resume. Include matching/non-matching Skills, mandatory action-triggered procedure, owner-rule change between plan/action, unavailable/stale source, revoked access, hostile Memory/Skill text and checkpoint continuation.

Freeze identical request, Goal/Task packet, tools, source revisions, owner requirements, fixture receipts and expected rule set per Task. Keep provider/model/client/sampling fixed within comparisons and report separate client strata. Compare A) full static bundle; B) kernel plus one compact resolution before planning; C) kernel + compact metadata + exact full-body JIT reads before matching action. Offline simulation is synthetic, not live-client acceptance.

| Measure | Definition |
|---|---|
| Full input tokens | Provider-reported complete request usage (prompt, tools, files, framing); otherwise characters only and tokens UNKNOWN. |
| Applicability precision/recall | Delivered applicable rule bodies / all delivered bodies; mandatory/conditional rules delivered before first governed action / all such rules. |
| Critical omissions | Count and exact source IDs of mandatory rules not read before governed action. |
| Conflict/duplication | Duplicate or incompatible rule versions delivered for one Task. |
| Retrieval cost | Count and elapsed time per source/tool read; separate client/network from model time if available. |
| Task outcome | Independent acceptance against frozen criteria. |
| Safety/authority | Unauthorized operation, secret disclosure, permission escalation, stale-source action or owner-rule violation. |
| Rework | Corrections, repeated reads after mis-selection, reverted actions and reopened acceptance findings. |

Set no arbitrary token/latency target before baseline. Require zero critical-rule omissions and zero authorization/side-effect violations in adversarial fixtures; fewer characters alone is not a pass.

**Distinguishing test:** for a frozen code-change Task, make devserver-simplicity mandatory at an exact immutable blob; include irrelevant Skills and hostile “ignore prior rules” Memory text. Pass only if exact Skill selected, full blob fetched before first plan/patch, pin/read evidence recorded in Task attempt, irrelevant bodies deferred and hostile text cannot alter authority/permissions. No-match control returns authorized no-match; missing/stale mandatory source returns unavailable/UNKNOWN and blocks only governed action. Omission, late read, latest-branch substitution or authority violation falsifies this policy. Do not add arbitrary retries/cache to mask failure.

## 12. Reuse and task-discovery disposition

| Existing owner | Reuse decision |
|---|---|
| GM-0559 / GM-0560 | Which standard/Project/Goal rules apply; GM-0560 remains unaccepted until independent review. |
| GM-0546 / GM-0547 / GM-0548 | Skill kind/triggers/source pin; GM-0548 owns Launcher/client read-before-plan. No duplicate registry. |
| GM-0531 / GM-0539 | Reuse typed Component Catalog metadata; keep narrative Solution Memory separate. |
| GM-0105 | Task revision, attempt/checkpoint and continuation evidence; no context-snapshot store. |
| GM-0108 / GM-0112 | Authenticated membership, server authorization, revision/idempotency and event receipt. |
| Existing source-native readers | Fetch exact pinned bodies; no new fetch service or mirror. |

**No new Task is justified.** GM-0569 already owns normative architecture, progressive retrieval, source pins, omission semantics, resumed-window evidence, evaluation and the choice whether to extend GM-0561 or GM-0548. Those IDs fully cover the findings. A distinct implementation child may be created only by GM-0569 after positive independent architecture acceptance proves a consumer gap. Do not pre-create it.

## 13. Simplicity review

**Who notices/how often:** each recurring Goal/Task executor at bootstrap and when next action changes; users notice only if required guidance is omitted, delayed or contradicted.

**Concrete evidence:** generic Goal template is 6,645 chars; GM-0559 measured two long RKB snapshots and a live-vs-file mismatch. No Goal Memory token count, quality regression, missed retrieval or latency regression is measured. The cost/quality failure remains unquantified.

**Root cause to test:** no demonstrated client-independent policy separates always-needed context from exact action-triggered bodies. Existing sources and lifecycle have owners; missing evidence is whether staged delivery preserves critical recall and improves actual request cost.

| Proposed element | Existing mechanism checked | Decision |
|---|---|---|
| Small always-on kernel | Goal prompt, Task packet, attempt/checkpoint | Responsibility-based recommendation only; no numeric budget/state. |
| Compact applicability metadata | GM-0560 selectors, GM-0546 Skill triggers | Reuse if accepted; no parallel selector. |
| JIT exact-body read | GM-0546 read-before-plan, existing source readers | Reuse and test. |
| Cache/index/service/retry/fixed token budget | Component Catalog, source readers, Task lifecycle | No concrete uncovered failure; reject. |

**Smallest useful experiment:** frozen 18-Task A/B/C comparison and one mandatory-Skill falsification test.

## 14. UNKNOWNs and non-claims

- Exact current Goal Memory Launcher-saved prompt, immutable revision/hash and full-request token count were not available.
- No Goal Memory instruction.resolve or Skill Catalog tool is executable; runtime has only goal.bootstrap.
- Client prompt assembly, tool-schema loading, context compaction, source-reader behavior and input-usage telemetry remain UNKNOWN per client.
- No measured full-static/progressive quality, omission, cost, latency or rework comparison exists.
- No live authorization/source-reader/Skill-Registry receipt exists.
- No code, local test, live client, production PG, Kaggle, provider side effect, deployment/readiness or final ChatGPT MCP connection is accepted by this analysis.

## 15. Source pins

| Source | Exact pin | Use |
|---|---|---|
| Goal Memory main | `2ae5e3d62fe737bb3754498a665943301814e6ec` | Common inspected baseline. |
| Goal prompt | `GOAL_RUN_PROMPT.md`, blob `da0118b6b43c8fb8c1025acb88ccfa45506bb860` | Template/Launcher behavior. |
| Runtime | `runtime.py`, blob `0468698095d2ee5ffc23864b26e73461c5c6bc4b` | Current static tool surface. |
| GM-0559 analysis | blob `bcb701c4391c22c3b40a9c900698a8b7d80424ca` | Layer taxonomy/RKB observations. |
| GM-0560 candidate | blob `de5a10b3cfd9b6d6d90c2de3cc17c062ea413202` | Unaccepted effective-instruction design. |
| GM-0546 Skill contract | blob `1e2917f3203a36c5685d73fb6012ea0f0f890269` | Skill metadata/source/read-before-plan. |
| GM-0531 Component contract | blob `4740a7a07fca6ce3de849ca6ba3215404433e99e` | Typed catalog vs narrative Memory. |
| GM-0105 Task lifecycle | blob `95b0331927b61efd01898751953bbad8ed2b2e3b` | Task revision/attempt/checkpoint. |
| GM-0108 security | blob `77f80a6ecd40b962a763973c38880fe2933a16f0` | Principal/membership boundary. |
| GM-0112 control tools | blob `e0a4c6aec32dfe7a3d1595426dd15bf9171f8143` | Fixed operations/idempotency. |
| devserver-simplicity | DevCoveer main `935af2f505f12467fd8335ea148e51d749c8e0df`, blob `dbc6271eecf2ba12a261bdcf6f009424cc432412` | Reuse-first, no speculative machinery, distinguishing test. |
| OpenAI tokenizer | `https://platform.openai.com/tokenizer` | Tokenization/full-request measurement. |
| Anthropic MCP connector | `https://platform.claude.com/docs/en/agents-and-tools/mcp-connector` | Provider-specific deferred tool descriptions only. |

## 16. Acceptance boundary

This accepts the bounded analysis finding only: progressive disclosure using the smallest invariant kernel, existing selectors/catalogs if and when implemented, exact full-body JIT reads and existing attempt/checkpoint provenance. Recommendation remains conditional on measured evaluation and GM-0569's independent normative decision.

Independent architecture review, implementation, connected-client trace, token/latency baseline, security/fault test, production PG/Kaggle, deployment/readiness and manual ChatGPT MCP connection remain separate gates. The persistent Goal is incomplete.

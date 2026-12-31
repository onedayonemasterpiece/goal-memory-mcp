# Real Management Case Register

**Purpose:** a searchable, evidence-backed library of real management and operational cases whose lessons should influence future Goal Memory planning, decomposition, task-state decisions, dispatch, ownership, verification and closeout.

**This is a documentation index, not an execution backlog or runtime store.** Task work remains in [IMPLEMENTATION_TASK_REGISTER.md](../IMPLEMENTATION_TASK_REGISTER.md). Operational incidents/problems continue to use their existing Goal Memory lifecycle. A case is a cross-window learning record: it preserves what happened, the evidence, the causal analysis, the decision error, and the preventive control.

## Case index

| Case ID | Date | Project / subject | Management failure pattern | Preventive control | Case |
|---|---|---|---|---|---|
| MC-2026-001 | 2026-12-28 | RKB mass book import | Confusing scheduler/queue activity and configured capacity with productive parallel throughput; failure to measure actual per-book progress and resume semantics | Measure productive page deltas and exact launcher/queue state; repair the producer path instead of repeating health summaries | [RKB mass book-import incident](rkb-mass-book-import-incident-2026-12-28.md) |
| MC-2026-002 | 2026-12-29 | RKB Source Handoff publication | Treating a correct detached handoff as unpublishable because a sibling linked worktree owns the destination branch; confusing capability/route identity with task identity | Preserve detached Handoff and sibling worktree; publish only through an authorized guarded non-force path with exact remote readback | [RKB Source Handoff publication blocker](rkb-source-handoff-publication-blocker-2026-12-29.md) |
| MC-2026-003 | 2026-12-30–31 | RKB-INT-001 Main runtime integration | Conflating runtime failure with task lifecycle BLOCKED; broad integration scope; stale context and heartbeat-only takeover; coordination/status churn instead of exact run readback | Separate task and runtime states; use evidence-gated sequential decomposition; reconcile the same run/workspace before takeover or retry | [RKB-INT-001 management-control case](rkb-int001-management-control-loop-2026-12-31.md) |
| MC-2026-004 | 2026-12-31 | Goal Memory agentic branch lifecycle | Treating main as task-register authority but not as the mandatory integrated product baseline; branch-protection detail-read 403 misclassified as a write/integration blocker | The Task executor owns acceptance through integration; select direct push vs PR from the GitHub branch `protected` flag/filter and actor permissions, let the normal merge API enforce protected-branch checks, verify exact main readback, and prune only proven obsolete refs | [Agentic branch accumulation and main integration](agentic-branch-accumulation-main-integration-2026-12-31.md) |

## How to use this register

1. At window startup, consult this index only when the work touches management decisions, lifecycle/state classification, decomposition, scheduling/dispatch, ownership/takeover, incidents/problems, external-operation retries, evidence/acceptance or recurring process failures. Search by normalized failure pattern, component and symptoms; open only the closest relevant case(s).
2. Treat a case as historical evidence and a preventive heuristic, **not** as current operational truth or authority. Current owner instructions, canonical main, exact live task/operation/workspace receipts and security/permission boundaries always take precedence.
3. Before repeating a previously observed action, compare its preconditions and outcome with the case. Reuse the control only when the current evidence matches; explicitly record why it does not apply when it does not.
4. Add a new case when a material management failure has a supported chronology, causal analysis, consequential lesson and reusable prevention. Include source links, exact IDs/hashes/timestamps when available, explicit UNKNOWNs and non-claims. Add its stable ID and short prevention rule here in the same change.
5. Update a case when new evidence materially changes its root-cause assessment or the effectiveness of its control. Preserve the earlier finding and mark the correction; do not silently rewrite history.

## Quality bar

A case is not a blame record or a status summary. It must distinguish observed facts from interpretation, localize the decision/control failure, explain why the prior procedure allowed it, specify what should happen next time, and state what remains unproven. Do not add a case for an ordinary failed test or one-off runtime error unless it exposes a repeatable management/control failure.

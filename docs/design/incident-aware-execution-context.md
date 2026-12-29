# Incident-aware Goal and Task Context Projection

| Field | Value |
|---|---|
| Task | GM-0534 / revision 1 |
| Status | Accepted architecture contract; implementation and live runtime acceptance are not implied |
| Date | 2026-12-29 |
| Canonical source checkpoint | `onedayonemasterpiece/goal-memory-mcp`, `main` at `5c34bd88674a99d7d20aaff9e61a5d4fc62d70b6` |
| Parent / discovery | GM-0110 architecture decomposition review; master architecture §30.2 and §30.4 criteria 95–99 |
| Deliverable | `docs/design/incident-aware-execution-context.md` |

## 1. Decision

Add one bounded, read-only `incident_context` projection to the existing Goal/Task read and execution-context responses. Build it from Goal Memory's canonical Incident records and their typed links, within the same authenticated project scope and coherent PostgreSQL observation used by the enclosing operation.

This is a projection over the existing domain model, not another incident system. The authority remains Goal Memory's own PostgreSQL records: the logical `incidents`, `incident_revisions` and `incident_evidence` mapping from GM-0102, the immutable Incident timeline and the existing `domain_events` mutation receipt. Host/DevCoveer incident records and provider/Launcher receipts may be linked as external evidence; they do not become Goal Memory domain Incidents.

Use the existing response observation/freshness envelope, fixed tool schemas, authorization and Task/attempt/claim contracts. Do not add a new MCP tool, table, queue, worker, monitor, scheduler, cache, incident status, role lease or second receipt store. Do not copy full logs into bootstrap or task packets.

This contract defines the intended projection only. The current source registers `goal.bootstrap` as the sole runtime tool; it does not yet implement this projection or the other read/mutation tools described by the accepted contracts.

## 2. Need and root rule

**Who notices:** every authenticated Goal/Task executor and reviewer at bootstrap, review, task selection, task start and continuation. A missing relevant Incident can affect every consequential work window.

**Concrete gap:** master architecture §30.2 requires current active Incident context in `goal.bootstrap`, `goal.review`, `task.next` and `task.start`, but GM-0103's accepted bootstrap response contract has no Incident projection. The Goal Memory runtime currently registers only `goal.bootstrap`; the projection is not implemented.

**Root rule:** Incident data already has a canonical domain owner and an evidence-bearing lifecycle. What is missing is a bounded, authorized read projection at the decision points. Reuse those records and existing authorization/snapshot semantics; do not make chat history, Memory search results, host incident notes or a model-generated summary a substitute for the canonical Incident record.

## 3. Authorization and relevance

Authorization is evaluated before any Incident data, counts, identifiers or snippets are returned.

1. Derive the principal only from the trusted authenticated MCP transport. Re-evaluate the principal's current tenant/project membership under GM-0108 for each request. A caller-supplied project, Goal, Task, component, role or operation ID is a selector, never proof of authority.
2. Resolve and authorize the selected Goal/Task and its actual project. The project is derived from the canonical record, not from caller-provided metadata. Do not reveal whether an out-of-scope Incident exists; use the existing `FORBIDDEN` / `NOT_FOUND` non-disclosure behavior.
3. Within the authorized project, include an Incident only when a persisted typed link matches one or more of these dimensions:
   - **Project:** the Incident explicitly affects the selected project. A project-wide Incident can be relevant to its Goals and Tasks.
   - **Goal:** the Incident has an exact affected-Goal relation to the selected Goal.
   - **Task:** the Incident has an exact typed relation to the selected Task. Do not infer this from similar titles, free text or a shared role name.
   - **Component/version:** the Incident and current work refer to the same exact component identity and version pin. A different or unspecified version is not an exact match.
   - **Provider operation:** the Incident evidence and current Task attempt refer to the same provider plus exact operation/request/run identity. A receipt reference or operation ID must not be matched by substring.
4. Return the match reason(s) as `matched_by`. Use the narrowest exact relationship available; do not broaden relevance through semantic similarity, role membership, severity, old Memory hits or historical co-occurrence.
5. Where a potentially relevant link cannot be established because a source or identifier is missing, represent that gap as `UNKNOWN`; do not silently treat it as a match or a verified non-match.

The links must be durable, typed Incident/domain relationships or exact evidence references. GM-0209 owns the Incident/Problem/Hypothesis mapping; it must preserve the project, Goal, Task, component/version and provider-operation relationships needed by this projection. No new standalone link database is introduced.

## 4. Lifecycle inclusion, ordering and bounds

Preserve the exact status stored in the current Incident revision. Do not compress lifecycle states into a single inferred boolean.

| Stored Incident status | Automatic context behavior |
|---|---|
| `suspected`, `open`, `mitigating`, `recovering` | Include when relevant; show the exact status and known impact/UNKNOWNs. |
| `monitoring` | Include as monitoring, not as resolved. Show the declared verification condition and latest domain readback. |
| `resolved` | Include only when directly linked to the selected Task/current attempt/component version/provider operation and the recovery or verification condition is still material to that work. Preserve `resolved`; do not relabel it active. |
| `closed` | Exclude from automatic execution context. Historical evidence remains available through the exact Incident read path when that tool is implemented and authorized. |
| Missing, invalid or unreadable status | Do not infer a safe/empty result. Report the affected context as `UNKNOWN` with its source reason. |

Order results first by exact operation/attempt and Task relevance, then exact Goal and component/version relevance, then project-wide relevance. Within the same relevance class, use the canonical timeline observation time for stable ordering. Severity may be displayed as recorded, but is not recomputed from Task priority, message volume, role or model confidence. An unknown impact or severity must never be treated as low.

Use the existing server-owned collection bounds and truncation conventions of the enclosing response. Do not introduce a caller-controlled Incident limit or a new global threshold. When bounded output omits matching records, say that it is truncated and provide the existing count/continuation metadata supported by that response. Do not present a truncated list as a complete Incident inventory.

## 5. Projection shape and evidence

The enclosing response carries the common `observation` envelope from GM-0103. The projection adds:

    {
      "incident_context": {
        "projection_status": "CURRENT or UNKNOWN",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": []
      }
    }

A verified empty result is `projection_status: "CURRENT"` with `items: []` and `truncated: false`. It means the authorized, bounded query ran successfully against the reported snapshot and found no matching records. Query failure, missing schema, unavailable source, stale-only data or incomplete authorization is never represented by an empty array.

Each item is a compact summary of one exact Incident revision:

    {
      "incident_id": "stable Incident ID",
      "revision": 3,
      "severity": "recorded severity or UNKNOWN",
      "status": "exact stored lifecycle status",
      "latest_timeline_event": {
        "event_type": "recorded event type",
        "occurred_at": "RFC3339 timestamp",
        "evidence_refs": ["typed evidence references"]
      },
      "known_impact": {
        "summary": "bounded, source-backed impact",
        "evidence_refs": ["typed evidence references"]
      },
      "unknowns": ["facts not established by the authoritative source"],
      "responsible_role": "recorded accountable role or UNKNOWN",
      "current_holder": {
        "principal_ref": "authorized current holder reference",
        "claim_revision": 4
      },
      "affected_component_versions": [
        {"component_id": "exact component ID", "version_pin": "exact version"}
      ],
      "last_recovery_receipt": {
        "provider": "provider name",
        "operation_id": "exact native operation identity",
        "receipt_ref": "typed provider receipt reference",
        "observed_at": "RFC3339 timestamp"
      },
      "restore_condition": {
        "summary": "exact outstanding restore condition",
        "verification_condition": "declared domain check/window"
      },
      "matched_by": ["project", "goal", "task", "component_version", "provider_operation"],
      "evidence_refs": ["typed source/evidence references"]
    }

Fields whose source does not establish a value are explicitly `UNKNOWN` (or omitted only when the field is not applicable under the source contract); do not manufacture a holder, timestamp, severity, component version, provider receipt or restore condition. `current_holder` is read from the current canonical claim and its revision. It is not inferred from a chat title, role label, heartbeat absence or elapsed time. If the holder cannot be read, expose that fact as `UNKNOWN`.

The shape above is a logical response contract, not a claim that these physical columns or relations already exist. GM-0209 and GM-0410 must map it to the existing canonical Incident revision/timeline/evidence semantics without duplicating data.

Evidence handling:
- Keep Incident facts, model hypotheses and provider observations separate. A model belief about cause is not a verified cause.
- A `suspected` Incident requires a real production/live failure signal with an exact source/evidence reference. An agent's uncorroborated note is not proof of an outage. A local development defect without product/data impact remains a Problem/Task.
- A provider receipt means that exact operation was observed at its recorded time. It does not assert that the provider is currently healthy or that the business effect is restored.
- Keep full logs, payloads, credentials and unnecessary personal data out of the projection. Return typed evidence refs; open the bounded source record only when needed and authorized.
- Owner-authenticated decisions and pending proposals remain in their existing separate response collections. An Incident, hypothesis or proposal never becomes an accepted owner decision.

## 6. Freshness, unavailable sources and UNKNOWN

Read Incident revisions, links and timeline evidence from the same authorized Goal Memory database snapshot as the enclosing Goal/Task projection wherever they share that database. Attach the existing database generation, writer generation, schema revision, snapshot reference, observation time and freshness. Do not mix a cached Incident summary with a newer Task/Goal row and label the combined result current.

If the authoritative Incident source cannot be read, return a successful enclosing read only when its other required data is available, with `incident_context.projection_status: "UNKNOWN"`, an empty or last-known `items` collection clearly marked non-current, and an `unknowns` entry naming the exact unavailable source, reason and last observation if any. Preserve the difference between unavailable, not configured, stale, unauthorized and verified-empty. A last-known summary retains its original timestamp and is never represented as current.

Do not query a provider or start monitoring as a side effect of bootstrap/review/next/continuation. Without a fresh native provider receipt, the current provider state is `UNKNOWN`; an old recovery receipt is displayed only as last-known evidence. An absent optional source is not proof of an outage or proof of recovery.

An `UNKNOWN` projection is data, not a new Task/Incident status or a blanket manual-approval gate. It does not block unrelated safe reads or independent work. The executor must not describe the operation as incident-free, triaged or verified. Where a consequential provider action depends on a specific missing safety/recovery fact, apply the existing owner-authorized action policy to that action; do not invent a new Incident gate or allow an unrelated UNKNOWN to stop the whole Goal.

## 7. Existing response paths

| Existing path | Required Incident context |
|---|---|
| `goal.bootstrap` | Project-wide relevant active/monitoring Incidents, exact selected-Goal Incidents, plus exact links for Tasks actually present in the bounded task board. Retain the existing blockers/unknowns/observation fields; do not copy logs. |
| `goal.review` | Relevant current Incidents and their evidence/UNKNOWNs form part of the read-only blocker and risk basis. Keep Incident status distinct from Goal status; review cannot transition either record. |
| `task.next` | Return relevant context for the selected candidate, or for bounded blocked candidates when no READY candidate exists. Keep selection read-only: Incident context does not claim, reserve, start or dispatch a Task. |
| `task.start` | Resolve relevant Incident context under the same authorization and current Task/claim/attempt preconditions. Include the observed context and its snapshot/evidence references in the successful start/continuation response. Preserve the existing CAS, claim and idempotency transaction; do not add a second claim or silently relax stale-write guards. |
| `task.continuation_context` | Return exact Task/attempt context, including relevant active/monitoring Incidents and directly linked resolved recovery conditions, alongside existing checkpoint, claim, worktree and native operation refs. Do not replay all project Incidents or full timelines. |

A route must never convert “no candidate”, “source unavailable” or “no matching records in this authorized snapshot” into the same result. Use the existing tool outcome/error model and the projection status above.

## 8. Worked response fragments

**Verified empty bootstrap projection**

    {
      "incident_context": {
        "projection_status": "CURRENT",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": []
      },
      "observation": {
        "source": "goal_memory_pg",
        "freshness": "CURRENT"
      }
    }

The example means only that the authorized query found no relevant records in that snapshot; it is not a monitoring assertion.

**Relevant Incident in monitoring**

    {
      "incident_context": {
        "projection_status": "CURRENT",
        "items": [{
          "incident_id": "inc_000000000000000000000001",
          "revision": 4,
          "severity": "sev2",
          "status": "monitoring",
          "latest_timeline_event": {
            "event_type": "restored_domain_readback",
            "occurred_at": "2026-12-29T18:00:00Z",
            "evidence_refs": ["provider_receipt:exact-readback"]
          },
          "known_impact": {
            "summary": "The linked operation was previously unavailable.",
            "evidence_refs": ["provider_receipt:exact-operation"]
          },
          "unknowns": ["Verification window has not completed."],
          "responsible_role": "runtime-steward",
          "current_holder": {
            "principal_ref": "principal:authorized-holder",
            "claim_revision": 7
          },
          "affected_component_versions": [{
            "component_id": "goal-memory-api",
            "version_pin": "release:exact-version"
          }],
          "last_recovery_receipt": {
            "provider": "target-provider",
            "operation_id": "run:exact-id",
            "receipt_ref": "provider_receipt:exact-readback",
            "observed_at": "2026-12-29T18:00:00Z"
          },
          "restore_condition": {
            "summary": "Keep under verification.",
            "verification_condition": "Declared domain checks pass for the accepted window."
          },
          "matched_by": ["project", "task", "provider_operation"],
          "evidence_refs": ["domain_record:incident-revision-4"]
        }],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": []
      }
    }

This is a schema illustration, not a live Incident, provider receipt or assertion that the sample IDs exist.

**Incident source unavailable**

    {
      "incident_context": {
        "projection_status": "UNKNOWN",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": [{
          "source": "Goal Memory Incident records",
          "reason": "authoritative query unavailable",
          "last_observed_at": "2026-12-29T17:00:00Z"
        }]
      }
    }

Do not rewrite this result as “no incidents”. If a last-known item is supplied, retain its original observation time and mark its current state UNKNOWN.

**Cross-project selector**

An unauthorized Goal/Task/project request returns the existing non-disclosing authorization outcome. It does not return `incident_context`, an Incident count, an Incident ID or a hint that another project's Incident exists.

## 9. Route-specific response fragments

These fragments show where the same projection is embedded in the existing result shapes. They do not replace the other fields already required by GM-0103/GM-0105, and they do not define new mutation outcomes.

**goal.review**

    {
      "goal": {"goal_id": "goal:exact-id", "revision": 6, "state": "active"},
      "review": {"classification": "at_risk", "basis": ["linked Incident is in monitoring"]},
      "incident_context": {
        "projection_status": "CURRENT",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": []
      },
      "unknowns": [],
      "observation": {"source": "goal_memory_pg", "freshness": "CURRENT"}
    }

The review basis may describe a linked Incident, but the read remains descriptive. It cannot change Goal or Incident state.

**task.next**

    {
      "candidate": {
        "task_id": "task:exact-id",
        "revision": 2,
        "persisted_status": "READY",
        "eligibility": "READY",
        "selection_basis": ["all accepted dependencies are satisfied"]
      },
      "incident_context": {
        "projection_status": "UNKNOWN",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": [{
          "source": "Goal Memory Incident records",
          "reason": "snapshot did not establish current Incident context"
        }]
      },
      "observation": {"source": "goal_memory_pg", "freshness": "CURRENT"}
    }

A missing Incident projection does not become an Incident-free assertion or a new Task status. The selected candidate remains a read-only result and is not claimed or started.

**task.start**

    {
      "task": {"task_id": "task:exact-id", "revision": 2},
      "attempt": {
        "attempt_id": "attempt:exact-id",
        "task_revision": 2,
        "claim_revision": 7,
        "native_operation_refs": []
      },
      "incident_context": {
        "projection_status": "CURRENT",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": []
      },
      "continuation_context": {
        "task_id": "task:exact-id",
        "attempt_id": "attempt:exact-id",
        "next_safe_action": "resume the first uncompleted unit"
      },
      "observation": {"source": "goal_memory_pg", "freshness": "CURRENT"}
    }

The example represents a successful existing claim/start receipt; the Incident projection is read evidence from that authorized operation, not a second write or claim. The actual start still uses its existing Task revision, claim revision, worktree guards and idempotency key.

**task.continuation_context**

    {
      "task_id": "task:exact-id",
      "task_revision": 2,
      "attempt_id": "attempt:exact-id",
      "checkpoint_refs": ["domain_record:checkpoint-revision-3"],
      "remaining_acceptance": ["verify the outstanding unit"],
      "incident_context": {
        "projection_status": "CURRENT",
        "items": [],
        "truncated": false,
        "omitted_count": 0,
        "unknowns": []
      },
      "next_safe_action": "read the exact native operation receipt before repeating any external effect",
      "observation": {"source": "goal_memory_pg", "freshness": "CURRENT"}
    }

In all four paths, the projection is filtered to the exact authorized context, is bounded by the existing response policy and retains the shared snapshot/freshness boundary. A route-specific read failure is reported as UNKNOWN using the same structure as §6; examples with empty items above are verified-empty illustrations only.

## 10. Implementation and verification crosswalk

| Existing task | Required use of this contract |
|---|---|
| GM-0209 — Incident/Problem/Hypothesis persistence | Persist the typed affected-project/Goal/Task/component-version relationships and exact provider-operation evidence needed for deterministic relevance. Preserve immutable revision/timeline and evidence refs; keep host incidents external. |
| GM-0405 — Resume packet builder | Project only relevant authorized active/monitoring Incident summaries and exact recovery conditions into the successor packet; direct resolved evidence is included only when relevant to the exact current work. |
| GM-0410 — Incident lifecycle tools | Implement exact typed Incident reads/reviews and lifecycle transitions against the same authoritative records; projection must preserve the lifecycle proof requirements and independent Problem/Goal state. |
| GM-0501 — Unit/contract/security tests | Test lifecycle filtering, exact match reasons, freshness, verified-empty versus unavailable, truncation, cross-project non-disclosure and the rule that missing holder/provider evidence remains UNKNOWN. |
| GM-0016 — Runtime integration/fault tests | Exercise registered response shape and authorized tool routing; injected fakes are synthetic and do not prove live PG/provider behavior. |
| GM-0518 — Unified evidence trace | Keep Incident revision, related Task/attempt/checkpoint and exact provider operation/restore evidence addressable across the existing trace. |

No new task is required by this contract. The persistence/linkage work is already owned by GM-0209; packet assembly by GM-0405; lifecycle tools by GM-0410; and runtime/security/fault acceptance by GM-0501/GM-0016/GM-0518. Their statuses remain whatever the canonical register records; accepting this design does not accept their implementation.

## 11. Simplicity and acceptance boundary

| Element | Concrete need | Existing mechanism reused / why it is sufficient |
|---|---|---|
| One response projection | Executors currently lack the Incident context explicitly required at their existing decision points. | Canonical Incident revisions/timeline/evidence plus GM-0103's response observation; no new storage or service. |
| Exact relevance links | Fuzzy matching can leak unrelated records or miss the exact operation under recovery. | Existing typed domain/evidence refs and current project authorization; no semantic crawler or independent index. |
| Freshness and UNKNOWN | A stale summary or empty-on-error result could falsely imply safety. | Existing snapshot/freshness/evidence semantics from GM-0103 and native provider receipt identity; no cache or monitor. |

Added production code: 0 lines. This artifact adds a response contract, not persisted state. Deliberately not added: a monitoring/alerting service, incident worker/queue, new MCP tool, database/table, cache, scheduler, retry controller, automatic severity model, second incident/receipt registry or manual approval gate. Full source logs and provider payloads remain behind exact evidence refs.

This window is design-only. Documentation is read back from canonical `main`; no code test applies. No Incident table, live MCP tool, authenticated client, PostgreSQL target, provider operation, Kaggle execution, deployment or restore was exercised. The response shape, authorization/fault cases and target behavior require the existing implementation/test/live acceptance tasks above. Goal achievement is not implied.

## 12. Source basis

All source files below were read from canonical `main` at `5c34bd88674a99d7d20aaff9e61a5d4fc62d70b6` before this artifact was created.

| Source | Immutable source reference | Used for |
|---|---|---|
| Master architecture, §30.2–§30.4 | `docs/goal-memory-coordination-mcp-2026-12-27.md`, blob `cfd82060209497f050b22bedf62bf36e1e7ac55d` | Required decision points, compact fields, evidence/monitoring boundary, integration criteria 95–99. |
| Canonical record mapping | `docs/design/canonical-record-mapping.md`, blob `fd80321f7c9314d9ac57b52a2193ddbd98724c6e` | Goal Memory PG authority; Incident/Problem/Hypothesis records; host incident registry exclusion. |
| Bootstrap contract | `docs/design/mcp-bootstrap-contract.md`, blob `c868d94da7c98ce1e0a4a07410bd4492d9f854f6` | Fixed read tools, bounded outputs, authorization, observation and UNKNOWN semantics. |
| Task lifecycle contract | `docs/design/task-lifecycle-contract.md`, blob `9744a32221f6c7515fce9293db6b2428b0fc4256` | Task/attempt/checkpoint/provider distinction; start and continuation preconditions. |
| Control tool contract | `docs/design/control-tool-contract.md`, blob `e2fdecaeabe71012af711d037602a2ffba3eb20e` | Incident timeline, evidence, status transitions, recovery/closure proof and mutation receipts. |
| Security model | `docs/design/security-model.md`, blob `77f80a6ecd40b962a763973c38880fe2933a16f0` | Trusted principal, per-request membership authorization and non-disclosure. |
| Role/attempt/checkpoint mapping | `docs/design/role-attempt-checkpoint-mapping.md`, blob `7ec9b4293051381a02e2dbe38a63212cfd21bfd9` | Current claim, holder revision, native operation refs and durable checkpoint context. |

**Precedence:** GM-0102/0103/0105/0108/0112 retain authority for canonical storage, read semantics, Task lifecycle, authentication and mutation receipts. This artifact specializes their read projection only. The master architecture remains the product-level requirement; no claim of implementation or live acceptance supersedes it.

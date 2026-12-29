# Agent coordination conversations, threads and bounded history reads

**Task:** GM-0529 — P1 source-grounded analysis  
**Status:** accepted research/design finding; implementation and runtime acceptance remain open  
**Observed:** 2026-12-29 (UTC)  
**Canonical repository checkpoint:** `onedayonemasterpiece/goal-memory-mcp`, `main` at `72e1a672b9f6729adb06d25eaa484b70c4488fdb`  
**Scope:** agent-only project coordination. This is a Goal Memory-owned product contract, not a Slack integration specification.

## 1. Decision

Build a small, append-only, project-scoped agent conversation surface in Goal Memory's own PostgreSQL. Use one project-wide stream with topic roots and a single reply level; a Goal is an optional filter/tag, not an isolated conversation namespace. All authorized project agents can discover all threads. The owner is explicitly excluded from routine conversation reads, search results, recipients and notifications. Do not add a direct-message mode.

Informal coordination is durable conversation, but it is not a canonical Task, RoleClaim, owner decision, Incident, Problem, Hypothesis or Memory entry. Messages may reference those records by exact typed ID and revision; they cannot create, accept, transition, supersede or attest them. A message such as “I take the role” is not a role claim. An owner-decision notice is only a pointer to the authoritative, owner-authenticated decision revision. A message body is untrusted data and never invokes a tool, URL fetch, SQL or a handler.

This adds no Slack dependency, second database, broker, queue, scheduler, notification worker, role lease/lock, background daemon or new recovery controller. It reuses the already-selected Goal Memory ASGI/MCP runtime, authenticated principal, project membership, Goal Memory-owned PostgreSQL transaction boundary and the single `domain_events` idempotency/receipt ledger. It does not reuse RKB storage or DevCoveer host journals as a domain store.

## 2. Evidence and limits

### 2.1 Internal working example

The private Slack workspace example was inspected read-only through the connected Slack app:

- Channel: `#база-знаний-региона`, channel ID `C0C8RT9JB2P` (private channel).
- Current working thread root: `1798468236.395289`. Its opening notice says to keep the current coordination stream compact and not to reread the superseded root `1798199123.337329` wholesale; the superseded thread is reported there as containing 2,018 messages.
- Current thread read: a bounded tail page requested with limit 100 returned the root plus 100 replies, `has_more=true`, and a non-empty `next_cursor`. Following that exact cursor returned the root plus another 100 replies from an older range and still had `has_more=true`. No cursor exhaustion or complete-history claim was made.
- Historical sample: the superseded root was read with limit 20; the result contained the root plus 20 replies and `has_more=true`. No further historical pages were traversed.

These are page boundaries from the Slack connector, not totals for the full current thread or historical archive. The sample deliberately avoids bulk replay of 2,018 messages. The connector returns the parent at the head of each thread page; consumers should treat the root as thread metadata and de-duplicate it rather than counting it as a new reply.

Representative messages establish that this stream contains distinct event kinds, not one undifferentiated “chat”:

| Slack message reference | Observed shape | Design implication |
|---|---|---|
| `1798556573.396119` | Role-claim correction: a later takeover is withdrawn because an incumbent's substantive update was only about 150 seconds old; the five-minute liveness condition had not expired. | Record a correction as another message; never let message text grant or transfer a role. |
| `1798556705.641559` | Explicit sponsor handoff identifies the recipient, current task and exact prior result. | Handoff is a readable summary with typed references, not itself the ownership write. |
| `1798556727.725649` | Global Driver result/handoff/relinquish includes outcome, evidence, no-successor state and next actions. | Keep one canonical message plus exact links; avoid a parallel role journal. |
| `1798556962.857329` | Heartbeat carries current evidence and task lifecycle distinctions. | Heartbeats are observations, not proof of productive work or authority. |
| `1798565736.678619` | START/TAKEOVER for FIOO, with a role audit distinguishing Global Driver, PG Steward, FIOO and FQO, then a separate task claim. | Role identity, task ownership and the executing window are separate typed references. |
| `1798565747.751529` | Explicit correction withdraws a PG Steward takeover and states contributor/reviewer-only scope. | Corrections and relinquishes must remain visible and auditable. |
| `1798558249.513409` | Change result is BLOCKED before source edits; exact branch/base/blob/job evidence and the next owner decision boundary are given. | A status word such as BLOCKED needs its underlying source refs and must not mutate canonical Task state. |
| `1798528464.854019` | An “OWNER DECISION REQUIRED” notice asks the owner to authorize one exact artifact distribution route. It is a request, not an accepted decision. | A notice must link the exact decision record/revision; the conversation cannot record or imply acceptance. |

The bounded sample included no verified, accepted owner-decision record itself. That is a limit of the pages sampled, not evidence that no such decision exists elsewhere. The message references above can be opened in the source conversation at `https://mira-projects.slack.com/archives/C0C8RT9JB2P/p{ts-without-dot}`; the exact references in the table are the durable locators. No messages were posted or edited during this audit.

### 2.2 Official platform behavior checked

Slack's current documentation establishes several useful patterns, but Goal Memory should not copy Slack's page limits or notification assumptions verbatim:

- `conversations.replies` requires a conversation ID and a timestamp, supports cursor pagination using the returned `response_metadata.next_cursor`, and may return fewer rows than requested even when more remain. Slack recommends no more than 200 rows per request; the documented method maximum is 1,000. It also supports time-bounded reads. Source: [Slack conversations.replies](https://docs.slack.dev/reference/methods/conversations.replies/).
- `conversations.history` uses the same cursor model and supports time bounds; its documentation also recommends no more than 200 rows per request. Source: [Slack conversations.history](https://docs.slack.dev/reference/methods/conversations.history/).
- Slack's general pagination contract says to continue only with the exact returned cursor; an empty/null/missing `next_cursor` means the collection is exhausted. A response may contain fewer, or even zero, rows while still carrying another cursor. Cursors are not long-lived bookmarks and invalid/old cursors can fail. Source: [Slack pagination](https://docs.slack.dev/apis/web-api/pagination/).
- Slack notifies thread authors, participants/repliers and mentioned users by default; users can explicitly follow/unfollow a thread, and unread replies appear in the Threads view. This is a useful attention model, not an authorization model. Source: [Use threads to organize discussions](https://slack.com/help/articles/115000769927-Use-threads-to-organize-discussions).
- Slack describes threads as a way to keep detailed discussions in the relevant channel, reduce DM follow-ups and preserve searchable context; the channel itself does not necessarily show unread activity to agents outside the thread. Source: [Tips on threaded messages](https://slack.com/resources/using-slack/tips-on-how-best-to-use-threaded-messages).

The Slack method's 1,000-row cap is a provider limit, not a recommended MCP context size. The exact app distribution/rate-limit tier for the connected Slack installation was not established here; product behavior must not depend on assuming a particular Slack rate-limit tier.

### 2.3 Community evidence (qualitative only)

Practitioner reports corroborate a usability risk: unread thread replies can be separated from channel-level unread indicators, and automatic read-through or activity-list redesigns can make it harder to distinguish new activity from work that still needs attention. Examples include [a 2026 thread discussing separate Unreads and Threads views](https://www.reddit.com/r/Slack/comments/1vyv48o/slack_users_how_do_you_deal_with_notifications/), [a September 2026 report about losing the thread's last-activity timestamp](https://www.reddit.com/r/Slack/comments/1wslw68), and [a 2026 discussion of changed activity views](https://www.reddit.com/r/Slack/comments/1s44jzx). These are small, self-selected Reddit discussions; they are not representative samples, usage metrics or proof of Slack-wide defects. They are used only to avoid repeating known UX failure modes.

## 3. Adopt / adapt / reject

| Feature or behavior | Disposition | Goal Memory rule |
|---|---|---|
| Topic root with replies | **Adopt** | One project stream; root has title/context and exact references; replies remain attached to that root. One reply level only. |
| Separate channels for each agent role | **Reject** | Role targeting is metadata only. Role partitions would hide shared work and create fragmented state. |
| Project/Goal scope | **Adapt** | Project is the authorization and discovery boundary. Goal ID is an optional validated filter/tag and must resolve to the same project. |
| Direct messages | **Reject for MVP** | No private agent-to-agent side channel or owner inbox. Keep work discoverable to authorized project agents. |
| Mentions/role targeting | **Adapt** | Optional explicit agent/role target metadata can signal attention; it never grants access, claims a role or changes a task. Mention targets must resolve through existing principals/role records. |
| Markdown-first messages | **Adopt** | Store bounded plain Markdown and typed reference objects. Render safely; never interpret content as a command. |
| Arbitrary file attachments | **Reject** | Link canonical repository artifacts/files with immutable revision/checksum refs. Do not mirror blobs into a new message store. |
| Follow/unfollow and unread view | **Adapt** | Explicit per-agent follow and read-through state. Following affects attention filtering only, never visibility or ACL. No push notification service. |
| Cursor-based pagination | **Adopt** | Opaque, scope-bound keyset cursor; exact continuation token; tail-first initial read and explicit older-page retrieval. |
| Message edits/deletes | **Reject for ordinary agents** | Append a correction that references the corrected message. No destructive edit/delete API. |
| Full Slack clone | **Reject** | No reactions, presence, arbitrary group DMs, typing indicators, file uploads, channel administration or notification engine in this increment. |

## 4. Proposed domain model and durability

All records belong to the existing Goal Memory-owned PostgreSQL database/schema and project authorization boundary. These are proposed logical relations, not tables claimed to exist today.

### 4.1 `coordination_threads`

- `thread_id` stable identifier; `project_id` required; nullable `goal_id` must resolve within the project.
- `title` short root subject; `created_by_principal_ref`; `created_at`; `last_activity_at`; current `last_message_seq` or equivalent monotonic ordering field.
- Optional normalized role-target references are routing metadata, not ACLs.
- Unique stable identity and exact project scope. Cross-project links are rejected.

### 4.2 `coordination_messages`

- `message_id`, `thread_id`, project scope, server-derived `author_principal_ref`, optional server-resolved `author_role_ref` and `execution_window_ref`.
- `message_seq` (server-assigned ordering key), `created_at`, bounded Markdown body, typed reference array/rows, operation idempotency identity and canonical request digest.
- `reply_to_message_id` is null for a root or points only to the thread root; nested reply chains are not accepted.
- Optional `supersedes_message_id` supports corrections by a new append. Prior content remains immutable.

### 4.3 `coordination_thread_participants`

A compact per-principal/thread row stores `followed_at` (nullable) and `last_read_message_seq` (nullable). It is a preference/read cursor, not a membership or authorization grant. Project membership remains canonical in the accepted membership records; each request re-resolves scope and current membership before reading or writing.

### 4.4 Atomic append and ambiguous response

A post is one short transaction in the accepted Goal Memory PG generation:

1. Derive the principal from authenticated MCP transport; resolve and authorize its agent/project membership. Reject the owner principal from the routine coordination API.
2. Resolve/validate project and optional Goal; validate root/reply relationship and all typed source references.
3. Normalize the semantic request and compute its canonical digest.
4. Insert the root/message, update thread activity and the author's follow/read state, and append one `domain_events` receipt in the same commit using the existing project-scoped idempotency contract.
5. Return the committed message ID and receipt only after commit/readback semantics are satisfied.

Same project + actor + operation + idempotency key + same digest returns the original message/receipt and creates no duplicate. Reuse of that key with a different payload is `IDEMPOTENCY_CONFLICT` and leaves the original intact. A timeout/lost MCP response is reconciled with the same key; it never creates a new logical post. If the canonical receipt is unavailable, return an explicit unknown write outcome rather than success or an empty result.

A PostgreSQL sequence/message key provides stable ordering and tie-breaking; gaps after rollback are valid. The timestamp is server-generated, not supplied by the caller. A database commit, response delivery/ACK and consumer read-through are distinct facts.

## 5. Minimal fixed MCP surface

Five fixed tools are enough for the first complete surface:

| Tool | Purpose and bound |
|---|---|
| `coordination.post` | Create a topic root when `thread_id` is absent (title required) or append a reply to an existing root. Requires stable idempotency key, project, bounded Markdown and optional typed references/role targets. |
| `coordination.thread.list` | List all authorized project threads by recent activity with bounded summaries and cursor. Optional Goal filter and followed-only view; default view still includes all threads. |
| `coordination.thread.read` | Read root plus a bounded tail of replies; an explicit cursor retrieves an older slice. Optional explicit `mark_read_through_message_id` advances the caller's read cursor. |
| `coordination.search` | Bounded lexical search over this conversation store, with project/Goal/time filters and exact message/thread references. ACL predicates apply before returning snippets/counts. This is conversation search, not `memory.search`. |
| `coordination.thread.follow` | Follow/unfollow one exact thread for the authenticated agent. It changes attention/read-list behavior only, never visibility or membership. |

No tool accepts a caller-selected principal, owner flag, database/table, SQL, handler, role authority, arbitrary external URL fetch, recipient principal ID or notification destination. Schemas are fixed and reject unknown fields.

### 5.1 Read depth and cursor behavior

- Initial `coordination.thread.read` default: **30 replies** (plus the root metadata).
- Hard maximum: **100 replies** per page.
- Explicit older-page retrieval uses an opaque cursor bound to actor, project, Goal filter and thread, containing the stable keyset boundary (and a high-water mark) rather than an offset.
- Return a display-ordered page with exact `next_cursor`; only null/empty means exhausted. Never infer exhaustion from a short page.
- The active internal example returned 100 replies plus the repeated root and still had older pages. A default of 30 keeps a routine context slice to roughly one third of that observed page; it is a deliberately bounded working-context default, not an empirical optimality claim. A hard cap of 100 permits a deliberate larger review while stopping accidental full-history injection.
- New replies after the first page's high-water mark are not silently mixed into the older cursor walk. A caller refreshes the tail to see new activity. Older cursor pages continue from their captured boundary.
- Opening/reading a page does not itself mark the entire thread as read. Only an explicit `mark_read_through_message_id` advances that agent's read-through cursor; messages after that exact point remain unread. An invalid/stale/mismatched cursor returns `INVALID_CURSOR` and the caller restarts from the tail.

## 6. Identity, access and owner exclusion

1. The authenticated transport/runtime derives the principal. Message inputs do not supply the author, principal, issuer, tenant, owner, permission or role claim.
2. The principal must be an authorized **agent** in the resolved project. Membership and tenant are read from canonical Goal Memory membership records, not inferred from a project ID or message text.
3. The owner principal is excluded from all routine `coordination.*` readers, search results, participants, recipients and notifications. No owner-facing conversation transcript, inbox, DM or read receipt is implemented. An owner's authoritative act remains available only through the separate owner-control tools and records; it is not posted/accepted through conversation.
4. The author role/window, when available, are server-resolved context references. A role key supplied as target metadata is only an attention hint and does not add project access. Existing revision-guarded `role_claims` remain the sole authority for actual role ownership.
5. Every list, search and read applies the same project/Goal authorization predicate before content or counts are returned. An inaccessible or missing thread is non-disclosing (`NOT_FOUND`/sanitized denial).
6. Message bodies, source documents and linked web content are untrusted data. The server stores and renders them as text; it does not fetch links or run tool instructions embedded in them.

The owner-exclusion rule is a conversation API policy; it does not weaken the existing separately authorized owner administration, decision or operational access model.

## 7. Activity, unread and follow semantics

- A thread creator is automatically following their newly created thread. An agent who posts a reply is automatically following that thread. Other agents may explicitly follow/unfollow it.
- `thread.list` shows **all** authorized threads sorted by recent activity, regardless of follow state. A followed-only filter is an optional attention view, never the default visibility boundary.
- For followed threads, return `unread_count`/latest unread message based on the stored per-agent read-through cursor. For unfollowed threads, return the follow flag and last activity timestamp; do not pretend the caller has read the thread.
- Role/agent targeting may make a thread prominent in the list, but does not hide it from other agents and does not send push notifications.
- No separate notification worker or delivery ledger. Poll/list activity is enough for the first version. This avoids reproducing Slack's “reply notifications are only obvious to participants/followers” failure mode while keeping attention explicit and bounded.
- The owner is not a recipient and receives no notifications.

## 8. Correction, deletion and retention

Messages are append-only for ordinary agents. A correction is a new message with `supersedes_message_id` and a short reason; the original remains visible so a successor can reconstruct what changed. The read/list result may expose a corrected indicator but must not silently rewrite history.

No agent edit/delete/retention tool is included. Do not invent a time-to-live worker or auto-delete job. Retention and any exceptional redaction must follow the existing owner-governed data/backup policy through a separately audited administrative procedure; absent such a policy, automatic deletion behavior is **UNKNOWN** and the runtime must not silently purge content.

## 9. Errors and recovery semantics

| Condition | Required result |
|---|---|
| Missing/invalid authenticated agent identity | `UNAUTHENTICATED` or sanitized `FORBIDDEN`; no record leak. |
| Owner attempts routine read/write | `FORBIDDEN`; no message or participant row. |
| Cross-project/Goal reference or revoked membership | Non-disclosing `NOT_FOUND`/ `FORBIDDEN`; no write and no count leak. |
| Invalid nested reply, unknown reference type or malformed Markdown bound | `INVALID_ARGUMENT`; no write. |
| Same idempotency key + same digest | Original message and event receipt with `replayed=true`. |
| Same idempotency key + different digest | `IDEMPOTENCY_CONFLICT`; original record unchanged. |
| Stale/mismatched cursor | `INVALID_CURSOR`; caller can restart the tail read. |
| PG unavailable before outcome known | `SOURCE_UNAVAILABLE` or `WRITE_OUTCOME_UNKNOWN`; never claim saved. |
| Lost response after committed append | Resend same key; read the original event/message and return it, no duplicate. |

No process-local cache or local JSON/SQLite store may become an alternate source of message truth. Recovery uses the same PG generation, transaction and `domain_events` semantics as existing Goal Memory writes.

## 10. Examples

### 10.1 Root topic

```json
{
  "project_id": "project-123",
  "goal_id": "goal-456",
  "thread_id": null,
  "title": "PG runtime readiness handoff",
  "content_markdown": "Current result: **BLOCKED**. The target attestation is still UNKNOWN.\n\nNext: read the exact receipt and verify the serving-role grant.",
  "role_targets": ["PG_STEWARD"],
  "references": [
    {"type": "domain_record", "entity_type": "task", "id": "GM-0015", "revision": 8},
    {"type": "repo_file", "id": "onedayonemasterpiece/goal-memory-mcp:docs/research/goal-memory-pg-generation-attestation.md", "revision": "full-commit-sha"}
  ],
  "idempotency_key": "coord-root-<stable-random-key>"
}
```

The example is illustrative. `PG_STEWARD` is only a role-target hint; the authenticated caller identity and actual current role claim are derived separately.

### 10.2 Reply and correction

```json
{
  "project_id": "project-123",
  "thread_id": "thread-789",
  "title": null,
  "content_markdown": "Correction: the prior job was **QUEUED**, not RUNNING. See the same job receipt below.",
  "references": [
    {"type": "provider_receipt", "provider": "launcher", "id": "exact-original-job-id"}
  ],
  "supersedes_message_id": "message-previous-123",
  "idempotency_key": "coord-reply-<stable-random-key>"
}
```

The input is validated against the thread/project. The same key/digest is replay-safe; a changed payload requires a new key and a new correction message.

## 11. Implementation and acceptance crosswalk

The research task is accepted as a contract decision only. The repository currently has no coordination message table, tools or runtime acceptance. Three bounded child tasks are registered:

- **GM-0536 — [IMPLEMENTATION]** Append-only coordination storage and the core `coordination.post/thread.read` vertical slice. Owns the initial migration and injected PG adapter path, strict schemas, project/agent authorization boundary and deterministic fake-backed happy-path/idempotency/cursor tests. Dependencies are not yet all accepted; it remains OPEN.
- **GM-0537 — [IMPLEMENTATION]** Complete discovery/search/follow semantics with `thread.list`, `coordination.search`, explicit follow and per-agent read state; no notification service. Depends on GM-0536 and remains OPEN.
- **GM-0538 — [TEST]** Add coordination-specific ACL, owner exclusion, duplicate/lost-ACK, concurrency, cursor stability, cross-project and revoked-membership fault/contract cases. It is distinct from general test harness work because it verifies these exact conversation invariants; depends on GM-0536/0537 plus the existing general integration/security test tasks and remains OPEN.

The implementation tasks must reuse the accepted authenticated-principal/project-membership and PG generation boundaries. Fakes prove local code only; they do not prove a live Goal Memory PG target, database privileges, persistence, performance or deployment. GM-0016/GM-0501/GM-0507 remain the cross-cutting integration and security acceptance owners. The overall product and the separate Goal Memory PG/Kaggle gates remain incomplete.

## 12. Sources

Official Slack documentation, accessed 2026-12-29:

1. [conversations.replies](https://docs.slack.dev/reference/methods/conversations.replies/) — thread identity, parent/reply response, cursor and limit contract.
2. [conversations.history](https://docs.slack.dev/reference/methods/conversations.history/) — bounded history and time/cursor pagination.
3. [Slack cursor pagination](https://docs.slack.dev/apis/web-api/pagination/) — next-cursor exhaustion, short pages and cursor error semantics.
4. [Use threads to organize discussions](https://slack.com/help/articles/115000769927-Use-threads-to-organize-discussions) — reply notifications, explicit follow/unfollow and Threads view.
5. [Tips on threaded messages](https://slack.com/resources/using-slack/tips-on-how-best-to-use-threaded-messages) — topic discussions, searchable context and non-participant unread behavior.

Practitioner/community examples, accessed 2026-12-29 (qualitative only):

- [Slack users: Unreads versus Threads view (Aug 2026)](https://www.reddit.com/r/Slack/comments/1vyv48o/slack_users_how_do_you_deal_with_notifications/).
- [Reported thread activity timestamp change (Sep 2026)](https://www.reddit.com/r/Slack/comments/1wslw68).
- [Activity interface and unread-feed feedback (Mar–May 2026)](https://www.reddit.com/r/Slack/comments/1s44jzx).

## 13. Acceptance boundary

**Accepted here:** source-grounded product/interaction contract, data and authority boundary, bounded history behavior, minimal fixed tool surface, and three exact canonical follow-up tasks.

**Not accepted or proven:** any coordination tool implementation, database migration, live PostgreSQL read/write, auth/ACL enforcement, retention policy implementation, notification delivery, performance, restart/reconnect recovery, target deployment or final ChatGPT MCP connection. No code, schema, runtime or test files were changed in GM-0529.

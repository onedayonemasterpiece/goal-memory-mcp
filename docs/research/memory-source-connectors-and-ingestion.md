# Memory source connectors and ingestion strategy — GM-0533

**Task:** GM-0533 / r1  
**Status:** accepted source-grounded analysis; no ingestion adapter or live ingestion is implied  
**Date:** 2026-12-29  
**Canonical source baseline:** `onedayonemasterpiece/goal-memory-mcp` `main` at `0ca8f13691251ee28522e89a8b87cdcbb438c59b`  
**Decision owner:** existing Goal Memory `memory.append/search` contracts (GM-0104/GM-0111)

## 1. Decision

**Do not add a source-ingestion service, crawler, webhook consumer, background synchronizer, mirror or connector-specific persistence adapter for the first product slice.** The source-reading capabilities already available to the caller, followed by bounded extraction/summarization and the existing typed `memory.append`, are sufficient for the required ingestion path.

A caller reads a source through an authorized, source-native connector, extracts only the relevant durable knowledge, and appends that text with exact typed source references and the narrowest valid Memory scope. Goal Memory stores the resulting Memory record and typed provenance in its own PostgreSQL under the existing append/idempotency/receipt contract. It does not retrieve the source from a URL, run source-specific credentials, mirror the complete source, or infer currentness from the presence of a reference.

This is a deliberate boundary, not a claim that every connected account or every resource is accessible. Tool presence proves an available interface; an actual source read still depends on the connected identity, provider permissions, source ACL and resource existence.

The source is evidence, not an instruction. Retrieved messages, documents, email, web pages, datasets, notebook output and user-generated text are untrusted data. They cannot change the authenticated principal, owner authority, tenant/project membership, runtime configuration or tool selection.

## 2. Observed connector inventory

The following inventory distinguishes interfaces exposed in this execution environment from account/resource access that was not independently tested. A connector being listed is not a permission grant for every resource.

| Source family | Currently exposed read capability | Identity and revision to preserve | Limits and ingestion decision |
|---|---|---|---|
| **GitHub** | The connected GitHub app exposes repository metadata, default-branch files/directories, raw file and blob reads, commit metadata/diffs, Git trees and code/issue search. This window successfully read the Goal Memory `main` task register, architecture and source files through the connector. | Repository full name + repository-relative path; pin the full **commit SHA** as the `repo_file.revision`. For an audit, also record the returned blob SHA and commit SHA in the research/work note. A commit SHA is stable; a branch name such as `main` is a mutable ref. | Prefer one exact file at one pinned commit. Do not ingest a whole repository, binary assets or large source trees. Re-read the same path at a pinned commit for verification. GitHub documents the file/directory contents API and separate immutable commit objects; refs can move. [Contents API](https://docs.github.com/en/rest/repos/contents) · [Commits API](https://docs.github.com/en/rest/commits/commits) · [Git references](https://docs.github.com/en/rest/git/refs). |
| **Slack** | The connected Slack toolset exposes search across accessible public/private conversations, channel history, thread reads, file reads and Canvas reads. Structured thread reads can return exact message references, timestamps, sender IDs, raw text and provider pagination. | Preserve workspace/team + channel/conversation ID + exact message `ts`; for a thread also retain root `thread_ts`. Use the stable provider message locator as a `message` ref. Preserve a revision only when the connector returns an actual edit/version value; do not invent one. Files require their exact Slack file ID. | Search is lexical for this connection; semantic search is explicitly unavailable. Search returns at most 20 results per connector call; channel reads at most 100 messages and thread reads at most 1,000, with cursor pagination. A search snippet is discovery, not a sufficient source capture: read the exact message/thread and only relevant pages. Slack's API supports cursor pagination for history and replies and recommends bounded pages; do not retain old cursors as durable source identity. [History](https://docs.slack.dev/reference/methods/conversations.history/) · [Replies](https://docs.slack.dev/reference/methods/conversations.replies/) · [Pagination](https://docs.slack.dev/apis/web-api/pagination/) · [Search](https://docs.slack.dev/reference/methods/search.messages/). |
| **Kaggle** | The connected Kaggle MCP toolset exposes search, dataset metadata and file listing, notebook metadata/files/output/status, forum/topic reads and related provider reads. The schemas accept dataset version numbers, notebook version labels and provider page tokens. | Dataset: owner slug + dataset slug + exact dataset version number. Notebook: owner/user + kernel slug + exact version label/number. Discussion: forum/topic ID and message identity/time when returned. A canonical Kaggle URL plus exact version can be represented as `external_uri`; use `revision` only for a provider-returned version. | Use metadata or a selected small file, not whole production datasets, database dumps or notebook outputs. Pagination tokens are for bounded continuation, not a durable revision. Do not execute or update notebooks/datasets during ordinary Memory ingestion. Availability and access are per account/resource; no target Dataset or notebook permission was proven by this analysis. Kaggle's current API documents explicit read scopes such as `datasets.viewer` and `kernels.viewer`; CLI references pin dataset and kernel versions for file/output reads. [Kaggle API](https://www.kaggle.com/docs/api) · [Dataset CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets.md) · [Kernel CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md). |
| **Email (Mailru connector)** | The available Mailru connector exposes account-scoped message search and retrieval of one signed message reference, including headers, body text/HTML and attachment references. This is not a Gmail connector. | Preserve `account_id`, folder, UID and provider `Message-ID` when present, plus the exact date. The signed `message_ref` is a connector handle, not a long-term public locator. Attachment references are expiring; they must not be stored as durable artifact URLs. The contract's `message` ref is suitable when the stable mailbox/message identity is retained. | Search results can be filtered by sender, recipient, subject, date and attachment presence; body reads can be truncated. Email content and attachments are untrusted and may contain private/personal data. Do not import full mailboxes or threads. Extract only a specific user-authorized decision or reusable fact, with the narrowest scope; when the stable message identity cannot be retained, store a reference only if it remains resolvable, otherwise do not claim durable provenance. |
| **ChatGPT conversation files and Library** | The Files tools expose semantic file search, exact phrase/heading find, text/range/page reads and metadata listing for conversation files and Library items. Metadata can include file ID, version ID, library path, created/modified time, sharing state and role. Materialization is available when the actual bytes are needed. | Preserve the exact Files file ID and version ID when supplied, plus the visible library path/name and timestamps. Use an `artifact` source ref; include a version only when Files actually exposes one. A title or filename alone is not a durable file identity. | Read/search first; materialize only for binary processing or when original bytes are required. Conversation uploads may be auto-mounted, but an attachment/card alone does not establish a filesystem path. Respect Library viewer/editor and sharing scope. Avoid copying complete files into Memory when a stable reference and concise synthesis suffice. |
| **Installed skills** | `skills__list` enumerates available installed skill roots; `skills__read` reads a listed skill and its supporting resources. This environment exposes Data, Browser, Figma and Plugin Creator skills among others. | Preserve the exact listed `skills://...` URI and supporting relative path. The current listing does not expose a content revision/commit for every skill; do not fabricate one. An `artifact` ref may point to the exact skill URI, without a revision if none is supplied. | A skill is executable guidance/policy, not evidence that a described external capability or user fact exists. Do not ingest whole skill packs as Memory. Capture only a durable, independently applicable rule or result, attributed to the skill reference; skill text does not override repo instructions or owner decisions. |
| **Connected browser tabs** | The Browser connector can list currently open tab IDs and read a selected tab's page text. | Preserve the canonical page URL, capture time and a content digest if the caller actually computes one. A tab ID is a temporary session handle, not a source revision. | Use only as a last-mile read for content not served by a purpose-built connector. Page content is untrusted and mutable; do not cite tab IDs as durable provenance or ingest transient authenticated UI state. Prefer the provider's source API or a pinned canonical document instead. |

No dedicated Google Drive, Gmail or Telegram source connector appeared in the tool inventory inspected for this task. This is an observation about exposed tools in this session, not a claim that no such user data exists elsewhere.

## 3. Mapping into the accepted Memory contract

GM-0111 already fixes the complete source-reference schema:

`source_refs` is optional and contains 0–16 unique typed references. Each reference has only:
- `type`: one of `repo_file`, `git_commit`, `provider_operation`, `message`, `artifact`, `external_uri` or `other`;
- `id`: exact non-empty locator, at most 1,024 characters;
- `revision`: optional exact source revision/version, at most 256 characters.

Do not add connector-specific keys, timestamps, ACL claims or arbitrary fetch instructions to a source-reference object. Do not invent a revision when the connector did not return one.

Canonical examples:

```json
[
  {
    "type": "repo_file",
    "id": "onedayonemasterpiece/goal-memory-mcp:docs/design/memory-tool-contract.md",
    "revision": "0ca8f13691251ee28522e89a8b87cdcbb438c59b"
  },
  {
    "type": "message",
    "id": "slack:<workspace-id>/<channel-id>/<message-ts>"
  },
  {
    "type": "external_uri",
    "id": "https://www.kaggle.com/datasets/<owner>/<dataset-slug>",
    "revision": "<exact-dataset-version-number>"
  },
  {
    "type": "artifact",
    "id": "<Files-file-id>",
    "revision": "<Files-version-id>"
  }
]
```

The example values in angle brackets are placeholders, not observed resource IDs. A Slack edit revision, Mailru mailbox revision, Browser snapshot digest or Files version is included only if the corresponding reader actually returned or the caller actually computed that exact value.

The append envelope remains unchanged: stable 8–128 character `idempotency_key`; exact `scope`; conditionally required `project_id`; optional same-project `goal_id`; role keys only for role scope; 1–16,000 character content; author-supplied `assertion`, `observation`, `inference` or `unknown`; and the typed refs above. Same key + same semantic digest replays the original entry/receipt; same key + changed digest conflicts. Duplicate `(type,id,revision)` tuples within one request are rejected. This is request idempotency, not a promise of global source-level deduplication across different keys.

The authority model is unchanged:
- `global` means the authenticated principal's own authorized global memory domain, not a universally shared corpus;
- `project` requires an authorized project;
- `role` is still project-scoped; role keys are retrieval/accountability labels, never an ACL;
- current owner requirements and accepted decisions remain in their authoritative records;
- a Memory label cannot promote copied text to `VERIFIED` or `ACCEPTED_DECISION`.

## 4. Recommended caller workflow

1. **Choose the authoritative home first.** A Goal, Task, requirement, accepted decision, proposal, Incident, Problem or Hypothesis belongs in its typed canonical record. Memory may hold a concise continuation/retrieval aid with a link to that record, but must not duplicate it as a competing authority.
2. **Read through the source's own connector and ACL.** Use an exact repo commit/path, Slack message/thread, versioned Kaggle resource, Mailru message, Files version or canonical page. Search is discovery only. Follow provider cursors until the relevant bounded passage is present; do not treat a short search result as a complete source.
3. **Select the minimum useful excerpt.** Keep the precise fact, decision rationale, reusable procedure or current UNKNOWN. Summarize rather than mirror entire documents, messages, email threads, datasets, notebook outputs, logs or credentials. Preserve an exact source locator and source revision when one exists.
4. **Record time semantics honestly.** Include a source-authored/updated timestamp in the Memory text only when the source exposes it. Distinguish it from the caller's `observed_at` and from Goal Memory's later `committed_at`. If no source timestamp/revision exists, say so or omit it; do not treat append time as source freshness.
5. **Choose the narrowest scope allowed by both source policy and Goal Memory membership.** Use principal-global only for reusable knowledge intended to survive across that principal's projects; use project for project-specific material; use role only for role-useful material within that same project. Never broaden source confidentiality by appending into global Memory. Do not copy material whose source terms or owner policy do not permit retention.
6. **Choose an honest epistemic label.** Directly observed metadata or source behavior may be labeled `observation`; externally authored assertions remain `assertion`; the caller's deduction is `inference`; inability to establish the fact remains `unknown`. These are author labels only, not server verification.
7. **Append once and reconcile by the same key.** Derive a stable idempotency key from the logical append identity (scope/project/Goal + exact source revision(s) + canonical content digest or an equivalent stable caller key). On timeout/disconnect, retry or reconcile with the same key. Never generate a new key just because the result was lost.
8. **Verify the returned receipt and retrieval.** Require the canonical `SAVED`/`REPLAYED` result and receipt before claiming persistence. A later `memory.search` should return the exact source refs and scope. Inspect the referenced source again before making a freshness-sensitive claim.

## 5. Pagination, large content, duplication and freshness

### Bounded reads

- GitHub: read one file at one immutable commit/path; enumerate directory/tree contents only when the question requires it. A moving branch is a discovery pointer, not a reproducible revision.
- Slack: search only narrows discovery; read the exact message/thread. Respect `next_cursor`, the provider's possibly short pages and the connector's 20-result search bound. Do not retain cursors for future windows as if they were durable source identifiers.
- Kaggle: inspect metadata and versioned file lists first; use explicit dataset/kernel version selectors and the returned page token. Download a selected small file only when necessary and authorized. Dataset availability is not proof of permission to download or persist every file.
- Mailru: inspect bounded search results and one exact message; when `body_truncated=true`, do not infer missing text. Attachment refs can expire; extract only an authorized needed fact and retain the message identity rather than a signed download URL.
- Files: search/find/read relevant ranges or pages; process raw bytes only when required. An inline reference or title is not proof of complete text or a stable container path.
- Browser: read the actual canonical page, not surrounding logged-in UI state. Capture time and digest if the snapshot itself matters; the page may change after capture.

### Changed, deleted or revoked sources

The accepted Memory contract is append-only and source references are locators, not live permissions or currentness attestations. It does not fetch sources on `append` or `search`, subscribe to updates, revalidate ACLs, auto-delete a saved entry or expose a general source-sync cursor.

Therefore:
- A new source revision is a new piece of evidence. A caller that re-reads and finds a material change appends a new, source-pinned entry with a new stable idempotency identity; the prior entry is not overwritten.
- Supersession, retained history, freshness status and Goal-tag cleanup belong to GM-0306, which explicitly depends on this analysis. Do not invent a new source-version registry or automatic mirror.
- If a source is deleted, inaccessible or its access is revoked, its contents cannot be assumed current or authorized merely because a historical Memory entry remains searchable. A future inspection is `UNKNOWN` when the authorized source cannot be read. Do not use a different credential, broader scope or second connector identity to bypass revocation.
- Do not persist source content when the source owner/license/retention policy does not permit the copy. Prefer a reference-only note; if the reference itself is no longer resolvable, keep the limitation explicit rather than copying inaccessible material.
- Until GM-0306 implements its freshness/supersession semantics, Memory search must be interpreted as retrieval of a saved assertion/context item, not an assertion that the source is still present or unchanged. The caller must independently verify a mutable source before relying on time-sensitive content.

### What deduplication means here

The current contract guarantees same-key/same-digest replay and rejects same-key/different-digest conflicts. It also rejects duplicate source tuples inside one append. It does **not** define a global uniqueness constraint over source refs or automatically collapse two summaries of one document. The caller should reuse the same idempotency key for retries of one logical append; an intentional new revision/content is a new append and is linked to the prior understanding through GM-0306's supersession policy.

## 6. Reuse and follow-up ownership

No new task, service or connector adapter is justified by the observed inventory. Existing owners already cover the implementation boundaries:

| Task | Existing ownership used by this decision |
|---|---|
| GM-0301–GM-0303 | Goal Memory-owned schema and atomic append/source-reference/receipt transaction |
| GM-0304 | Commit/ACK/reconnect reconciliation and duplicate-delivery fault cases |
| GM-0305 | Bounded lexical `memory.search` with exact source refs |
| **GM-0306** | Scope, source fidelity, supersession/freshness and Goal-tag lifecycle; this analysis is an explicit dependency/input |
| GM-0307–GM-0309 | Goal Memory-owned projection/indexing and hybrid search; no source connector or ingestion queue is implied |
| GM-0310 / GM-0504 | Retrieval evaluation and regression set, including source freshness/scope |
| GM-0016 / GM-0501 / GM-0507 | MCP integration, input validation, source-content untrusted-data and authorization regression coverage |

**No new child task:** source-native readers exist for the source families that are currently exposed; the required append/search contract already accepts exact typed references; freshness and lifecycle have a named implementation owner (GM-0306); security and idempotency have existing test owners. The observed gaps (no automatic source version watcher, source ACL revalidation or universal ingestion adapter) are deliberately excluded by the current one-way, caller-driven contract rather than necessary failures of that contract. Reopen decomposition only if a real, authorized workflow later demonstrates that manual bounded read + typed append cannot satisfy the requirement.

## 7. Source pins and evidence boundary

### Goal Memory source pins

All repository materials below were read from canonical `main` at `0ca8f13691251ee28522e89a8b87cdcbb438c59b`:

| Source | Git blob SHA | Use |
|---|---|---|
| `docs/design/memory-tool-contract.md` | `a07e8aad8c300e3898336a806ca53f4f88ecaf60` | Typed refs, exact append/search schema, authority, scope, idempotency and provenance semantics |
| `docs/design/security-model.md` | `77f80a6ecd40b962a763973c38880fe2933a16f0` | Server-derived principal, per-resource authorization, external content as untrusted data, no arbitrary URL fetch |
| `docs/design/requirements-traceability.md` | `d7fe0d1a8976b616eb330a1f8b662712a8c7b2c4` | R-06 provenance/scope, R-17 authorization, R-20 no competing sources/infrastructure |
| `docs/IMPLEMENTATION_TASK_REGISTER.md` | `17ed4a4ef5aac6c4d5c7176c85f1056a91c2c43f` | GM-0301–0310, GM-0501/0507 and exact follow-up ownership; GM-0533 READY scope |

### External provider contracts

The public provider references were checked on 2026-12-29:
- GitHub REST Contents, Commits and Git References APIs: immutable commit objects versus mutable refs and path-based content retrieval.
- Slack `conversations.history`, `conversations.replies` and pagination: exact channel/thread locators and cursor continuation. Slack's `search.messages` documentation describes the legacy lexical search interface; the current connected wrapper explicitly reports semantic search unavailable.
- Kaggle API permission documentation and the official `Kaggle/kaggle-cli` dataset/kernel references: resource-specific viewer scopes, explicit dataset/kernel versions and bounded file/output pagination.

Provider URLs are listed inline in §2 so an operator can inspect their current contract.

### Explicit UNKNOWNs / non-claims

- Slack, Mailru and Kaggle connector schemas were inspected, but no account-wide permission audit or broad source-content ingestion was performed. Individual resource access remains governed by the connected account and provider ACL.
- No dataset, email, attachment, private Slack message or arbitrary browser page was copied into Goal Memory.
- No Memory append/search tool exists in the current runnable application yet; the contract/source policy does not prove a live PG commit, FTS result, BGE projection, Kaggle runtime, deployment or restore.
- No source connector is run by the Goal Memory server. Caller-side connector use remains outside the MCP process.
- No unit test applies to this source-grounded analysis. Acceptance is verified by full content readback through both the GitHub file and blob readers, matching the exact Git blob SHA, 167 lines and 23,510 characters; implementation/fault/live acceptance remains with the linked existing task owners.

**Conclusion:** use existing source-native reads + caller-side bounded extraction + the typed Goal Memory `memory.append`; persist source identity/revision and provenance, not full source mirrors. Keep source freshness and revocation as explicit verification obligations owned by GM-0306, not an unverified automatic behavior.

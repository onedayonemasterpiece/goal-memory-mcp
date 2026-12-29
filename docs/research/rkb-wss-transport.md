# RKB WSS/ASGI transport audit

**Task:** GM-0004 (P0)
**Execution window:** c0309b8a-6d03-462e-9f80-710b9e7a0994
**Audit date:** 2026-12-29
**Canonical donor:** onedayonemasterpiece/regional-knowledge-base, default branch main
**Audited donor commit:** b511a4617f79e496f6acb1e042e40a618608564b
**Scope:** read-only source and test inspection. No donor checkout, runtime, Kaggle notebook, database, queue, credentials, or deployment was changed.

## Executive finding

RKB already provides the authenticated outbound WSS transport and durable delivery substrate the Goal Memory architecture intends to reuse. The route is /bge-worker/channel, built by channel_route(queue, ...), registered on the existing RKB MCP ASGI app, and backed by the same BgeQueue authority as its existing HTTP compatibility routes. The channel implements ATTACH/WELCOME/READY and a monotonically increasing connection generation, ephemeral typed QUERY reads, durable DISPATCH/RESULT/RESULT_ACK handling, resource-release accounting, and reconnect reconciliation.

**Important boundary:** the audited code does not establish a supported cross-repository plugin/registration seam for a new Goal Memory MCP. RKB's own server imports and constructs channel_route and stores it in the private mcp._bge_channel_route attribute; streamable_http_app() appends that route. The route factory accepts only the existing optional callbacks read_telemetry and before_stop. The current typed Query contract is also fixed to operation="knowledge_search", and its filters enumerate RKB-specific content kinds. Therefore “reuse the existing WSS” is source-supported, but “Goal Memory can register its own typed handlers from its independent repository without a donor integration seam” is **not established**. Do not solve this by adding a second WSS listener or by assuming arbitrary handlers/SQL can be supplied over the current wire.

## Source pins and inspected implementation

All paths below were fetched from the audited remote main at commit b511a4617f79e496f6acb1e042e40a618608564b. Blob SHAs are included to make the inspection repeatable.

| File | Blob SHA | Relevant evidence |
|---|---|---|
| src/regional_knowledge/bge_channel.py | 32690e52db3ea39f9c077d513325a8ca75b27293 | channel_route at L96; ATTACH validation / queue.attach_channel at L111–136; READY promotion around L330–356; dispatch/reconcile at L358–429; receiver and generation checks L431–501; typed durable result handlers L642–708; WELCOME L710–711; route path L762. |
| src/regional_knowledge/server.py | 6966159db28dc3f1804801eca97fff5aa7b89432 | Existing ASGI app appends private _bge_channel_route at L472–507; server bootstrap creates the queue, registers broker routes, and constructs the channel at L761–784. |
| src/regional_knowledge/bge_queue.py | cbbc879c562c3629b3d9b88e92236bbdc75cddfd | attach_channel L522; channel_status L579; detach_channel L737; resume_channel_claim L749; claim L822; complete L981. |
| src/regional_knowledge/bge_broker.py | 6e48cc7c8d9b7cda9f9f6736bb959ba2d84d11dd | register_routes(mcp, queue) L14–84 installs the existing heartbeat/claim/complete/activation HTTP routes with mcp.custom_route. |
| src/regional_knowledge/kaggle_protocol.py | 2a86ce7f8411925bcf1ee6206cfc793fe642fe23 | Query L71–84 fixes operation to knowledge_search; QueryFilters L50–55 enumerates current RKB kinds. |
| src/regional_knowledge/control_spool.py | c68eca58bf2c021bdeaaf47dcf0e0f7a84a63103 | Existing typed spool / domain-command interfaces include stage_domain_command L691, seal L836, apply L900 and publish_outcome L975; existence does not itself prove a cross-repo handler registration contract. |

### Route registration and extension surface

- bge_channel.channel_route(queue, *, read_telemetry=None, before_stop=None) returns a Starlette WebSocketRoute('/bge-worker/channel', endpoint) (source L96–98, L762).
- The endpoint requires a non-empty Bearer credential, accepts the socket, then requires protocol-version-2 ATTACH containing run_id, controller-issued launch_nonce, and runtime_incarnation. It calls queue.attach_channel(...); the server-assigned connection_generation is used on subsequent frames (L111–136).
- Server app construction is local to RKB: streamable_http_app() appends self._bge_channel_route when present (server L472–507). During RKB bootstrap, the same backend-owned BgeQueue is reused or constructed, register_routes(mcp, worker_queue) is called, and mcp._bge_channel_route = channel_route(worker_queue, **channel_options) is assigned (server L761–784).
- The HTTP broker's register_routes registers four fixed worker routes via mcp.custom_route; this is not evidence of a generic Goal Memory module/handler registry (bge_broker L14–84).
- The route factory's current public keyword seam is two callbacks, not a handler registry. In the inspected server path, there is no public cross-repository WSS route registrar or typed Goal Memory operation extension declared. This is a bounded negative source finding, not proof that no separate host integration mechanism exists elsewhere.

## Wire lifecycle and semantics

1. **ATTACH / WELCOME.** The worker sends protocol v2 ATTACH with run ID, launch nonce and runtime incarnation. Queue authentication binds the incarnation and allocates a new connection generation. Server sends WELCOME with that generation and provider version. Queue attachment/readiness remains the authority; the caller cannot choose generation.
2. **READY / READY_ACK.** READY checks exact BGE space and model_revision. When runtime readiness is required, the server additionally checks the observed runtime proof before promoting the channel. A missing provider version yields provider_pending; ready is returned only after required checks (bge_channel L330–356, L576–640). The attachment and channel docs describe this as control becoming available before model load and serving.
3. **Ephemeral QUERY.** Shared-read mode dispatches typed QUERY work through existing shared admission and returns an allowlisted typed result such as QUERY_RESULT. The controller settles the caller response, but QUERY_RESULT is expressly not durable ACK, not an accepted mutation receipt, and does not free actual compute. Resource capacity is tracked separately (bge_channel L371–415, L483–501).
4. **Resource release.** RESOURCE_RELEASED must carry exact resource kind/id, compute claim and dispatch generation. It is processed independently from QUERY_RESULT; stale probes are ignored/replaced. This is why a read response cannot be treated as proof that the worker slot is idle (bge_channel L457–482).
5. **Durable dispatch/result.** The same channel sends queued durable work as DISPATCH with existing job/claim identity. Worker RESULT returns job ID, claim, model space and vectors; the server calls the existing queue completion and sends RESULT_ACK with the queue outcome (accepted/duplicate/stale) (bge_channel L392–429, L676–706). Source-command and recovery-phase receipts have their own typed settlement paths and also return RESULT_ACK; they are not arbitrary handler calls (L642–675).
6. **Reconnect.** Each new attachment generation fences the older socket. The same worker incarnation can reconnect; the existing unexpired claim is checked/resumed before a fresh claim. A competing incarnation is rejected. A lost RESULT_ACK replays the same job/claim/result under the new generation, with duplicate settlement rather than a second domain execution. The queue source exposes resume_channel_claim; the attachment contract and focused tests document this behavior.
7. **Shutdown / resource accounting.** Socket loss detaches only the matching generation; it does not prove provider compute stopped. Stop eligibility and native checkpoint/provider terminal proof remain separate. Do not collapse ACK, resource release, PG commit, or provider termination into one “done” state.

### Existing query type is not a Goal Memory API

The currently inspected protocol's Query is strict and frozen, sets operation: Literal["knowledge_search"], and its QueryFilters.kinds are RKB kinds (source, fact, story, entity, geo, case). The channel validates typed results against explicit RKB result classes. No memory.search operation or Goal Memory schema was found in the inspected source. A Goal Memory search contract therefore needs a separately designed allowlisted typed integration; changing the operation to arbitrary model-provided handler names or SQL would violate the current security boundary.

## Focused test inventory (source inspection only)

These tests exist at the audited main revision. They were **not executed in this window** because the selected donor checkout is stale and dirty; running its tests there would not constitute a clean-current-main verification. The tests below are source evidence, not a fresh PASS receipt.

| Test file | Blob SHA | Relevant test coverage |
|---|---|---|
| tests/test_bge_channel.py | f69f57102068296a9617931abfd3249eab47c655 | Actual ASGI route auth/early attach, READY receipt race, generation fencing, competing incarnation, replay after lost ACK, malformed/oversize frame rejection and same-claim resume. Named tests include test_early_attach_and_ready_wait_for_native_receipt_without_reconnect (L185), test_reconnect_fences_old_socket_and_detach_does_not_touch_new (L225), test_competing_incarnation_blocks_original_attachment (L239), test_committed_result_replay_after_reconnect_is_duplicate (L252), test_real_queue_receipt_roundtrip_waiter_and_lost_ack_replay (L294), and test_dispatch_lost_before_worker_observes_it_resumes_same_real_claim (L331). |
| tests/test_bge_shared_channel.py | 75315863b6225c78b9b2b75812ca881d4b250468 | Typed QUERY result and separate resource accounting, slow recovery receipt independence, resource release/probe ordering, retained result debt, and concurrency. Named examples: test_query_result_does_not_wait_for_slow_recovery_receipt (L129), test_retained_document_release_precedes_probe_idle_and_preserves_result_debt (L363), test_completed_read_precedes_release_while_admission_lock_is_held (L437). |
| tests/test_bge_wss_worker.py | 8f15a99ada099df549ed7f2213b48d1e8a8a4d9f | Worker-side reconnect and lost-ACK retention; test_lost_ack_reconnect_retains_exact_result_and_warm_encoder (L243), wrong/stale ACK handling, worker cancellation and ASGI integration. |
| tests/test_kaggle_query_roundtrip.py | 5d8f6158b3a375926f3834bad3d905a8197476cc | Loopback WSS through shared worker/read handler and disposable PostgreSQL query; explicitly synthetic artifact hashes/tokenizer/encoder. It verifies wire composition and resource release semantics, not loaded Kaggle artifacts or deployed provider readiness. |

The current channel operations note is blob b8d48cda64512a688962e4f97ffac59db88d59a6; attachment contract is 1d893a6a9275b78907eaff15a2e28e2d39790815; outbound worker note is 463428179ccd1ce979eda2f273bc405dc0c41954. Their limits are consistent with the code: local ASGI/loopback tests do not prove Kaggle WSS egress, live provider readiness, production tool registration, or real Goal Memory persistence.

## Donor checkout integrity and audit method

The separate local donor checkout at /home/dev/projects/regional-knowledge-base was deliberately not modified or used for current-source execution. Its observed local branch was main at 2fe836d741b45c821fbc4ebca245c6e269e0855f; local tracking ref was 272d70fa01feff666d7d50fbcde56cff85e84235; fresh remote main was b511a4617f79e496f6acb1e042e40a618608564b (137 commits ahead of the local tracking ref). The checkout also had tracked edits to AGENTS.md, src/regional_knowledge/server.py, and tests/test_rkb_contour_import_mcp_contract_20261023.py, plus numerous untracked runtime files. It was left untouched. Current source was fetched read-only from GitHub at the exact remote main SHA above. No donor tests were run.

## Reuse recommendation and remaining UNKNOWNs

- **Reuse** the existing RKB /bge-worker/channel, BgeQueue attachment/generation fencing, QUERY/RESULT_ACK semantics, shared admission/resource release and ControlSpool/RecoveryJournal machinery. Do not implement a second WSS endpoint, sender, queue, reconnect controller, or Kaggle worker in Goal Memory.
- Keep Goal Memory domain schemas, authorization, typed operation contracts and MCP-facing tools in goal-memory-mcp. The current audit does not establish how those handlers can be installed into the existing RKB runtime without modifying RKB's server bootstrap. This is the first concrete architecture integration gap to resolve before GM-0111 and implementation. Investigate existing host/package integration seams before proposing a generic route registry or changing donor code.
- **UNKNOWN:** whether a supported DevCoveer host/runtime extension mechanism can load a Goal Memory-owned module into the existing RKB MCP app and attach typed handlers without donor-specific code. This audit inspected RKB server route setup, broker registration and WSS route factory; it did not inspect every DevCoveer package loader/host binding.
- **UNKNOWN:** exact deployed RKB application revision, loaded WSS worker artifact, current Kaggle kernel/provider version, active Dataset/database/writer generations, and live WSS reachability. Source-level code and unit-test presence are not deployment receipts.
- **UNKNOWN:** whether all runtime-specific optional branches and typed handlers referenced by RKB are installed in the current production process. No Kaggle operation was required or attempted for this source-only task.
- **Not tested here:** donor unit suite, clean-checkout reproduction, external WSS egress, runtime/PG write/read, restore/reconnect on a real Dataset, Goal Memory tool registration, or ChatGPT manual connection.

**Task conclusion:** GM-0004 source audit artifact is complete and read back if this file is committed as below. The source-reuse decision is supported; cross-repository typed-handler registration remains an explicit open integration gap, not an invented capability.

**Next priority:** GM-0005 (P0) Kaggle PostgreSQL ownership audit; then GM-0006 BgeQueue/admission audit. GM-0111 memory tool contract must consume those source findings and the extension-seam UNKNOWN rather than assuming a memory.search handler already exists.

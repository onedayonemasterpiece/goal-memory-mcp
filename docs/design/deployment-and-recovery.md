# Goal Memory deployment and recovery contract (GM-0109)

**Task:** GM-0109 / r1 — deployment, restore and operational contract
**Status of this artifact:** accepted design/runbook contract; implementation and target acceptance remain separate.
**Launcher window:** `e6724d19-28fd-4396-a8f8-25c39a870f53`
**Canonical source baseline:** `main` / `d48c5337ed633466f0905d647b84f78a28ac9225`
**Decision input:** accepted Goal Memory runtime architecture GM-0014, plus source-pattern audits GM-0005 and GM-0007.

## 1. Operational objective and evidence boundary

Every installer, operator and recurring Goal window needs one reliable way to start, diagnose, checkpoint and recover the same Goal Memory service without changing database ownership or silently losing committed work.

The concrete failure this contract prevents is declaring a runtime ready or a backup saved from a process-alive signal, a provider status, an ACK, or a mounted Dataset slug while the database generation, migration frontier or exact persisted bytes are not verified. The root rule is that **Goal Memory's own PostgreSQL owner and its generation-bound receipts are authoritative**. Provider publication, readback, runtime readiness and client delivery are separate facts.

This is a product-owned deployment contract, not a claim that the target exists today. The current source evidence does not establish a Goal Memory kernel, provider run, public/private MCP endpoint, PG instance, backup Dataset, credentials, numeric resource envelope or production deployment. Do not fill these values from RKB or infer them from the architecture diagram.

## 2. Target and ownership decision

### 2.1 Target class

The required target class is **one dedicated, owner-controlled Goal Memory runtime in Kaggle-owned compute**, with one separately Goal Memory-owned PostgreSQL instance inside the same isolated runtime boundary. A dedicated Goal Memory Kaggle kernel/run is the current candidate because the product's live acceptance requires Kaggle-owned compute. This does not select or attest to a concrete kernel, account, notebook version, run, Dataset, endpoint or provider capability.

The deployment must prove that this target can:
- run the standalone authenticated ASGI MCP application and its fixed Streamable HTTP tool registry;
- start and supervise its own PostgreSQL instance with a private Unix socket;
- retain one consistent native backup plus the WAL/accepted tail needed for recovery in an immutable, versioned Goal Memory-owned backup artifact;
- expose the standard MCP endpoint through a supported authenticated route without borrowing RKB's WSS route or credentials.

If the selected Kaggle execution surface cannot expose the standard MCP endpoint through a supported authenticated route, the target is **not deployable/ready**. Do not bridge the gap by attaching to RKB, adding an unverified public tunnel, second WSS listener, broker, daemon or relay. Resolve the transport feasibility in the existing connection/deployment work (GM-0012 and GM-0514–GM-0516).

### 2.2 One owner, one persistence boundary

The target contains one Goal Memory ASGI application, one Goal Memory-owned PostgreSQL cluster/database and one bounded in-target indexing path. The app and PG share the target's private lifecycle. PostgreSQL listens only on a private Unix socket; it is not exposed as a public TCP service.

Goal Memory owns:
- the provider/kernel execution identity and its configuration references;
- the PG process, private data directory/socket, database and writer generations;
- the `goal_memory` schema, ordered migration ledger, roles/grants and application pools;
- canonical domain rows, immutable revisions, idempotency receipts, Task/attempt/checkpoint state, memory/source references, FTS and projection frontier;
- backup artifacts, immutable provider versions, restore candidates and writer handover.

The normal serving application uses distinct least-privilege reader and writer roles. A separate bootstrap/migration identity is used only for trusted provisioning/migration operations. Callers cannot select role names or arbitrary SQL. No Goal Memory schema, migration, role, row, credential, service identity or worker is placed in RKB.

A fresh target and a restored target are distinct owner paths:
- **Fresh empty generation:** initialize only an explicitly empty, private Goal Memory data directory. Refuse an unexpected existing directory, symlink, non-empty cluster or unverified state; never adopt it silently.
- **Verified initialized generation:** start/attach only to a restore candidate whose immutable source pins and native verification have already passed. A mounted backup artifact by itself is not a running or verified PG cluster.

The active application pools are bound to the exact accepted `database_generation` and `writer_generation`. A changed database or writer generation requires explicit verification and handover; a reconnect must not silently adopt a different incarnation.

## 3. Immutable deployment and configuration contract

A deployment release is identified by immutable source/artifact pins, never a floating branch or mutable tag. Its deployment manifest must record, without secret values:

| Pin/configuration | Required evidence |
|---|---|
| Application | repository, full commit SHA, built artifact digest and build provenance |
| Dependencies | lockfile digest and exact runtime/package versions |
| Target | Kaggle account/owner, kernel or notebook identity/version, run identity and observed resource limits |
| Database | PostgreSQL major/minor, required extension names/versions, database generation and writer generation |
| Schema | ordered migration frontier and per-file checksum |
| Backup | Goal Memory-owned Dataset/provider reference, immutable version, manifest digest, base-backup digest/size and WAL/tail frontier |
| MCP access | endpoint/transport, authentication issuer/audience and principal mapping references; never secret values |
| Capacity | measured CPU, memory, local storage and run-lifetime budget; PG connection limit and app pool bounds |

Configuration must supply the target identity, owner/mode, private PG socket/data paths, generation pins, PG/extension compatibility, migration bundle, bounded reader/writer pools, MCP auth references and the artifact/backup pins needed by the selected path. Secret material is injected by the target's authorized secret mechanism and is never committed, logged or copied into documentation.

The numerical CPU/RAM/storage/run-lifetime, `max_connections`, reader/writer pool sizes, request concurrency and backup cadence/retention are **not established by the current evidence**. They must be recorded from the actual dedicated target and measured under the real application/PG/BGE composition before staging acceptance. Do not copy RKB's numeric limits or checkpoint intervals: GM-0007 found donor documentation drift between executable and written timing values. Until Goal Memory has measured values and a tested configuration, those capacity and checkpoint-SLO fields are explicitly UNKNOWN and the target is not ready for production.

The initial topology remains one app + one PG + one in-target BGE/indexing path. The BGE worker has bounded admission and one resident worker in the selected architecture; no separate indexing service, database, queue or broker is introduced. PG and app pool limits must fit inside the measured target envelope with operational headroom; exact values belong in the deployment artifact and throughput acceptance, not in guessed defaults.

## 4. Install, configure, migrate and start sequence

The exact Kaggle CLI/SDK invocations and endpoint URL are intentionally not fabricated here: no target account/kernel/endpoint contract is yet verified. GM-0514 must materialize these steps as pinned commands/config for the selected supported target. The order and pass conditions are normative:

1. **Resolve release.** Fetch the canonical default branch; build/package a fixed commit; record the source SHA, artifact digest and dependency lock digest. Do not deploy from an unmerged feature branch or a mutable tag.
2. **Verify target ownership.** Read back the dedicated Goal Memory kernel/notebook identity, version, run identity, Dataset owner/version and authorized secret references. Reject any RKB-owned runtime, Dataset, PG, token or principal.
3. **Provision private PG.** Start exactly one Goal Memory-owned PG cluster in the explicitly selected fresh-empty or verified-restore path. Verify the private Unix socket and process identity. Reject unexpected existing data rather than overwriting or adopting it.
4. **Establish authority.** Create the Goal Memory database and least-privilege bootstrap, writer and reader roles/grants. Bind the app pools to the expected database/writer generations. No serving principal receives migration-owner or superuser privileges.
5. **Apply migrations before serving.** Validate the complete numbered migration prefix and each file checksum against Goal Memory's own migration ledger. Apply in order using the trusted migration path. Each transactional migration and its ledger row commit together; a failure rolls back that migration. An already-applied version with a different name/checksum, a gap, downgrade or unexpected schema frontier is a hard failure. Never run RKB's migration runner or write to `rkb_v4.schema_migrations`.
6. **Start the app.** Load the fixed tool registry and validated auth/config references; connect reader/writer pools to the same PG generation; start the resident indexing path under the same runtime supervision. The application must not accept domain writes before PG ownership, generations, roles and migration frontier are verified.
7. **Prove readiness.** Run the readiness checks in §5 and capture a sanitized report with the release/target/PG/schema pins. Process-alive alone is not readiness.
8. **Prove MCP transport.** Through the actual supported authenticated endpoint, issue MCP initialize and list-tools, then one authorized read and a narrowly scoped write/readback acceptance operation. Capture request/operation IDs and exact server/runtime SHA. A local fixture or HTTP reachability probe is not this live gate.
9. **Publish the operator handoff.** Record the deploy receipt, exact target pins, diagnostics and rollback artifact. The owner performs the final ChatGPT MCP connection manually; this explicit action is not a blocker for unrelated engineering.

## 5. Health, readiness and diagnostics

Liveness answers only whether the process is alive. Readiness answers whether the server can safely serve its accepted domain contract.

The MCP service is ready only when all of the following are true:
- its effective configuration and secret references validate without exposing values;
- its private PG socket is reachable and the server is connected to the expected Goal Memory database;
- observed database and writer generations match the configured accepted generations;
- the PG major and required extension versions match the deployment manifest;
- the Goal Memory migration ledger is a contiguous, checksum-matching frontier with no pending/failed migration;
- the reader and writer roles/pools are usable within their configured bounds;
- the required schema/index structures for canonical reads and immediate lexical/FTS memory search are present;
- startup/recovery has completed and no unverified restore candidate or stale writer is being served.

A missing/mismatched owner, generation, schema, extension or auth configuration fails readiness closed. Startup diagnostics must identify the failed check and safe remediation path without logging credentials, private content or query payloads.

The operational health/readiness report records:
- application release/source/artifact pins and target/run identity;
- PG version, private-socket health, database/writer generations;
- schema migration frontier and extension versions;
- bounded reader/writer pool capacity and observed use;
- backup checkpoint identity and verified provider version, if one exists;
- last operation/recovery receipt identifiers and explicit diagnostic outcomes;
- lexical/FTS readiness separately from the semantic index frontier.

FTS visibility follows the canonical PG commit. A delayed or unavailable derived embedding must not be reported as a failed canonical save; semantic retrieval reports its actual projection state and may degrade to the accepted lexical-only behavior. Do not mark the semantic index ready merely because the worker process started.

## 6. Migration and ambiguous-outcome rules

Goal Memory implements its own ordered/checksummed migrations and migration ledger under GM-0205. The ledger is not RKB's schema or code.

- Validate the complete numbered prefix, unique versions, safe paths and exact UTF-8 bytes/checksums before execution.
- Apply one migration and its ledger receipt in the same PG transaction where PostgreSQL semantics permit. Use the existing PG transaction/locking guarantees; do not add a second migration journal or an independent retry controller.
- A failed pre-commit transaction is not applied and can be retried under the same migration identity. If the commit response is lost, query the same Goal Memory ledger in the same database generation before deciding; never generate a new migration identity to conceal ambiguity.
- A changed checksum/name for an applied version, a missing earlier version, an unsupported PG/extension combination or a different database generation is a hard incompatibility, not an automatic repair.
- Run migrations on a verified restore candidate before accepted-tail replay when the supported schema path requires it. Record the exact source and target schema frontier.

Application rollback is allowed only when the previous binary is compatible with the currently applied schema frontier. A database rollback is not an application rollback: restore/promote a retained verified PG generation and replay the eligible accepted tail before switching writers. Do not point an older application at an incompatible schema or silently discard operations committed after the rollback snapshot.

## 7. Backup and Saved-checkpoint contract

The backup covers the complete Goal Memory recovery boundary: schema and migration ledger; canonical Goal/Task/requirement/decision/incident/problem/hypothesis rows and immutable revisions; idempotency and operation receipts; attempts/checkpoints; durable memory and source references; FTS and indexing frontiers; and the WAL/accepted tail required for the selected recovery point.

A backup is Saved only after the following ordered proof:

1. **Consistent capture:** create a native PostgreSQL base backup/snapshot for the exact accepted source database and writer generations, with the required WAL boundary. Record database identity/system identifier, schema frontier, operation/checkpoint frontier, snapshot identity, size and digest.
2. **Immutable publication:** publish through a Goal Memory-owned private backup target using one stable operation identity. Record the provider's immutable version/run identity and a manifest binding every file's name, size and SHA-256 to the source generations and recovery frontier.
3. **Exact readback:** independently read the exact immutable version back through the supported provider path. Verify the version, manifest bytes, file inventory, sizes and digests against the captured package. Provider-ready status, a matching Dataset slug, successful upload response or process shutdown alone is insufficient.
4. **Candidate verification:** verify the native backup/archive and manifest before starting a restore candidate. Preserve the active database while verification occurs.
5. **Promotion:** advance the local latest-verified checkpoint only after exact readback and current-writer fencing succeed. A late write or changed source token remains outside that checkpoint and must be represented in the next eligible tail/checkpoint.

If publication or readback response is lost, reconcile the same stable operation identity against provider metadata and the exact version. Do not issue a second create/upload with a new key until the previous outcome is resolved. No second local journal or mirror is introduced: Goal Memory's canonical PG receipts remain authoritative; the immutable provider artifact is the external recovery copy.

No backup cadence, quiet interval, retention count or RPO/RTO is asserted in this design. GM-0514/GM-0503 must select these from the measured Goal Memory target budget and verify them against an actual provider run. RKB's 15/30-minute intervals and three-version retention are donor implementation facts, not Goal Memory defaults.

## 8. Cold restore and writer promotion

Restore never overwrites the active PG data directory. It creates an isolated candidate and preserves the last verified generation until the candidate passes all checks.

1. **Pin the source.** Verify Goal Memory owner, immutable backup Dataset/provider reference and version, manifest digest, source database generation, schema frontier, base cursor/LSN and required WAL/tail identity. A mounted slug or file path is not a version pin.
2. **Verify bytes.** Read the pinned artifact through the provider path; require exact file inventory, sizes, digests and manifest bindings. Reject symlinks, path traversal, unexpected files, truncation and incompatible archive contents before extraction.
3. **Restore candidate.** Restore into a private, isolated PG candidate with its own socket/data directory. Verify native PG backup integrity, actual database identity/system identifier, PG/extension compatibility, and the checkpoint's logical database generation/schema frontier. Do not expose it to MCP writers.
4. **Migrate if required.** Apply only a tested compatible migration path to the candidate and verify the resulting ledger frontier. Unknown version combinations fail closed.
5. **Replay accepted tail.** Replay only the contiguous, already accepted Goal Memory operations after the backup frontier, in canonical order, using their original operation/idempotency identities and stored receipts. Revalidate each operation/request hash and domain preconditions; do not rerun inference or recreate a mutation under a new key. Require the exact final cursor and receipt set.
6. **Verify candidate state.** Check canonical rows/revisions, latest operation receipts, task/checkpoint frontier, owner requirements/accepted decisions, memory/source references and FTS. Verify projection metadata separately; do not claim a vector is ready unless its model/space and source revision match.
7. **Fence and promote.** Confirm the old writer is retired/fenced, assign the new writer/runtime incarnation according to the owner contract, atomically select the verified candidate and then open the serving pools. Keep the prior verified recovery point for rollback.
8. **Prove readiness and recovery.** Run §5 readiness and an authenticated MCP read/write/readback smoke against the promoted Goal Memory generation. Record the restored source version, target run, generation transition, accepted-tail range, exact operation IDs and terminal result.

The logical database generation identifies the restored logical database and its canonical outcomes; the new process/runtime and writer generations fence the new incarnation. Their exact semantics must be implemented in the Goal Memory owner (GM-0205/GM-0503), not inferred from RKB field names.

## 9. Rollback and incident response

- **Application-only regression:** stop serving the bad release and roll back to the last compatible application artifact while retaining the current verified PG generation. Re-run readiness before serving.
- **Schema incompatibility or PG corruption:** fence writes, retain the failed target and logs as evidence, restore into an isolated candidate from the last verified immutable checkpoint, replay the accepted tail, verify, then promote by writer-generation handover.
- **Ambiguous commit/ACK:** query the canonical operation receipt with the original idempotency identity on the same accepted database generation. Never guess from a timeout, MCP response, log line or client retry.
- **Ambiguous provider publication:** reconcile the existing operation/version and perform exact readback. Do not blindly create a second backup.
- **Failed candidate:** do not change the active writer pointer. Keep the previous verified generation serving when safe; otherwise fail readiness and preserve the exact failure evidence. Do not run repair scripts against the only verified copy.

For a real production/live failure, use the existing DevCoveer incident journal and registered target logs/health. Capture exact deployment, run, database/writer generation, migration frontier, backup version and operation IDs. Do not add a parallel incident database, recovery controller, queue, lease or watchdog.

## 10. Testable recovery checklist and acceptance levels

### Local fast gates (synthetic only)

The future local suite must inject fakes at the PG/provider boundaries and exercise:
- fresh initialization rejects an existing/unexpected cluster;
- migration checksum mismatch and missing-prefix rejection;
- migration transaction rollback and same-identity lost-ACK reconciliation;
- stale database/writer generation rejects readiness;
- failed backup readback leaves the previous verified checkpoint unchanged;
- duplicate publication/replay with the same operation identity is idempotent and a conflicting payload is rejected;
- interrupted candidate restore, schema compatibility failure and accepted-tail replay preserve the active writer until promotion;
- rollback never routes an old application to an incompatible schema.

These cases test Goal Memory's local logic only. Their receipts must be labelled synthetic; they do not prove Kaggle, PostgreSQL provider behavior, persistence, runtime permissions, target capacity or real recovery.

### Required live Kaggle gates

| Gate | Required live evidence |
|---|---|
| Target ownership | exact Goal Memory account/kernel/notebook/version/run pins and independently owned backup Dataset/version |
| PG startup | actual Goal Memory PG process, private socket, PG/extension versions and database/writer generations |
| Migration/readiness | actual migration ledger readback, roles/grants, readiness report and authenticated MCP initialize/list-tools |
| Durable operation | one scoped authorized operation with PG commit receipt and independent readback from the same owned database |
| Backup | native backup, WAL frontier, immutable provider version, exact provider readback and manifest/archive verification |
| Cold restore | a separate target run restores the pinned backup into an isolated PG candidate, replays the accepted tail and reads back exact records/receipts |
| Restart/reconnect | after the restore/promotion or a controlled runtime restart, authenticated MCP reconnect succeeds without duplicate mutation and with the expected new writer/runtime generation |
| Operational handoff | deployed SHA, target/config pins, sanitized diagnostics, recovery/rollback command receipt and owner-only ChatGPT connection step |

A live gate needs the exact provider request/operation/run identifiers, notebook/source pins, logs, SQL or MCP request, persisted/read-back evidence and terminal status. A mocked test, source audit, branch/PR, provider status or local PG run cannot satisfy it. The independent restore proof remains GM-0503; target/deployment package, staging deployment and readiness remain GM-0514–GM-0516; local PG/migration/security/fault implementation and tests remain GM-0015/0016, GM-0205/0206 and the linked domain/search test tasks.

## 11. Explicit UNKNOWNs and task disposition

Still UNKNOWN and not claimed by this artifact:
- exact dedicated Kaggle owner/account, kernel/notebook ID, notebook version, run identity and provider resource envelope;
- supported authenticated route from the Kaggle-owned process to the standard MCP Streamable HTTP endpoint;
- actual Goal Memory PG major/extension inventory, private-socket/runtime permissions, persistence and connection limits;
- actual immutable backup Dataset/provider, upload/readback permissions, WAL limits, retention, cadence and restore throughput;
- real install/start/stop commands, measured pool/admission values and live MCP/PG/backup/restore receipts.

These UNKNOWNs are already covered by canonical work: target feasibility/connection by GM-0012 and deployment/staging/readiness by GM-0514–GM-0516; Goal Memory runtime and local contract/fault tests by GM-0015/GM-0016; own migrations/grants by GM-0205/GM-0206; indexing by GM-0307; independent real restore by GM-0503; final connection/activation by GM-0408/GM-0509/GM-0513. The register was searched for target, backup, restore, generation, migration and deployment work. **No new task ID is necessary**: creating another ticket would duplicate already registered scope. GM-0109 resolves the target-neutral owner/operations contract; downstream tasks must supply the target-specific pins and live evidence without reopening this design unless new evidence contradicts it.

## 12. Source basis and limitations

- Goal Memory GM-0014, `docs/design/goal-memory-runtime-architecture.md`, SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68`: selected one standalone ASGI MCP app and one independent Goal Memory PG instance; §§5 and 7 define ownership, readiness, backup and restore boundaries.
- Goal Memory GM-0005, `docs/research/rkb-postgres-runtime.md`, SHA-256 `df39be6d99a681c0b3f8a8c2b0d30e4f606279d65a324d67bb29cd796e868967`: source audit of RKB commit `0330455890973d446295d96180c8175ac4aa793f`; reference patterns for explicit PG ownership, private sockets, generation fencing, migration ledger, bounded readiness and role separation.
- Goal Memory GM-0007, `docs/research/rkb-dataset-recovery.md`, SHA-256 `93c18d952b55acc6442fbdebc3a68249d6f669e49051e068bcb755b201478a2c`: source audit of RKB commit `77aa1a22c85e11474435b47d032ea6703f65502d`; reference ordering for native capture, immutable provider version, exact readback, writer-fenced promotion and isolated restore/accepted-tail replay.
- Goal Memory GM-0102/0104/0111 accepted contracts define canonical record ownership, commit/idempotency semantics and immediate lexical visibility; RKB resources are never substituted for Goal Memory resources.

The RKB audits identify donor source and test files but did not execute donor tests or live Kaggle/PG operations. This artifact adds no production code, runtime mode, service, queue, database, broker, worker, scheduler or fallback. No Goal Memory package was installed, no Kaggle request was issued, no PG process or data was changed, no backup/restore was executed, and no ChatGPT client connection was performed.

## 13. Acceptance crosswalk

| GM-0109 criterion | Evidence |
|---|---|
| Goal Memory-owned deployable target/PG boundary | §§2–3; dedicated owner-controlled Kaggle target class, one app + one separate own PG; concrete target pins remain explicitly UNKNOWN |
| Migration ordering and version pins | §§3–4 and 6; immutable release/lock/runtime/PG/extension/schema pins; own ordered checksummed ledger |
| Observable health/readiness and diagnostics | §5; liveness separated from PG/schema/generation readiness |
| Backup/restore gates and rollback | §§7–9; exact provider readback, isolated candidate, accepted-tail replay and writer handover |
| Resource limits | §3; required measured target/PG/pool/BGE envelope, no copied or guessed donor values |
| Testable recovery checklist | §10; synthetic local cases separated from required real Kaggle live gates |
| Independent of RKB data/runtime | §§2 and 12; explicit ownership and non-reuse boundary |

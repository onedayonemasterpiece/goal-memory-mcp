# RKB Dataset / PostgreSQL recovery pattern audit

## Identity and evidence boundary

- **Goal Memory task:** `GM-0007 / r1`, P0 source-pattern audit.
- **Launcher window:** `e8f828bd-4b0e-4d52-a819-347c546bc4b2`.
- **Goal Memory repository at start:** `onedayonemasterpiece/goal-memory-mcp`, `main`, HEAD `540d6864931c62532191b804b7ddf215d42b6318`, clean, equal to `origin/main`; one tool-addressable worktree at `/home/dev/projects/goal-memory-mcp`.
- **Donor repository:** `onedayonemasterpiece/regional-knowledge-base`, default branch `main`, exact source commit `77aa1a22c85e11474435b47d032ea6703f65502d`. The current `main` tree was fetched from GitHub at this SHA. The donor's local DevCoveer checkout is stale and dirty, with unrelated untracked runtime artifacts; it was not read as source, modified, cleaned, reset or used to execute tests.
- This is a read-only architecture/source audit. It is not approval to share databases, rows, schema, credentials, workers, journals, Dataset objects or deployment state between products.

## Finding

RKB's current Dataset path demonstrates a coherent *separate owner* recovery sequence built around an immutable private Kaggle Dataset version, its existing private control spool, the existing target-run attachment and a native PostgreSQL physical snapshot. It deliberately distinguishes:

1. a PG operation committed/applied in the running process;
2. a locally retained but not yet externally saved outcome;
3. a Dataset version published and provider-read back;
4. an exact native archive readback and a locally promoted verified checkpoint;
5. a cold restore into an isolated PostgreSQL candidate, accepted-tail replay, readiness proof and writer-generation handover.

Only the fourth state is the Dataset owner's Saved checkpoint. A committed operation can remain `checkpoint_pending` with `remote_outcome_durable=false`; neither an ACK, provider status alone, process shutdown, nor a mounted Dataset slug implies Saved.

For Goal Memory, the transferable result is the *ordering and evidence discipline*, not RKB's implementation or data. Goal Memory must own its own PostgreSQL instance, schema/migrations, generation authority, control/recovery journal, private backup target and exact-version restore proof. GM-0014 chooses that topology; GM-0109 specifies its operational contract; GM-0205 builds Goal Memory's own migration ledger; GM-0503 proves restore against Goal Memory's own data. Do not bind any Goal Memory tool or row to the RKB Dataset or RKB PostgreSQL.

## Source trace

All paths below are pinned to donor commit `77aa1a22c85e11474435b47d032ea6703f65502d`. Blob SHAs are included so a later branch update cannot silently change the cited implementation.

| Area | Source file | Blob SHA |
|---|---|---|
| Dataset source and checkpoint pins | `src/regional_knowledge/kaggle_dataset_base.py` | `bc31ba6d64071561fdb4e9f2a5f0dc5897c66698` |
| Private Dataset control journal and promotion | `src/regional_knowledge/dataset_recovery_store.py` | `8ecdc325ffea79901a538dcd299f202ea781d79d` |
| Checkpoint scheduling, capture and retention | `src/regional_knowledge/kaggle_dataset_checkpoint.py` | `b759ee616530994c00bac244cc2326b7e424e849` |
| Official Dataset publisher and reconciliation | `src/regional_knowledge/kaggle_dataset_publisher.py` | `f00a0b41e65435921079ebe000b158916b27b876` |
| Scoped Dataset transfer grants | `src/regional_knowledge/kaggle_dataset_tickets.py` | `0563091bbf2731d5dd69f638d55d0ba761df29b9` |
| Native PG capture, candidate restore and verification | `src/regional_knowledge/kaggle_pg_snapshot_native.py` | `ee205dccc8b87e8af0dd51130dd89330cb600cf2` |
| Source restore owner and Dataset transport composition | `src/regional_knowledge/kaggle_restore_startup.py` | `0c46f8c3cf0d5e6b543840e89ec1075057ba65e0` |
| Service startup / checkpoint owner wiring | `src/regional_knowledge/kaggle_service_startup.py` | `8281cf2efbfe62d6eb95be15551f8685f3af8747` |
| Physical snapshot, accepted-tail replay and proof | `src/regional_knowledge/pg_snapshot_recovery.py` | `3b9aec05e901bb2c1872c1ab8cd5468ab27d5e9b` |
| Recovery dispatch over the existing durable job/admission channel | `src/regional_knowledge/kaggle_recovery_dispatch.py` | `9db3b1a0c56dcc37c797e832f92085302ff8da7c` |

Pinned source links:
- [Dataset base pin and mounted-file verifier](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/kaggle_dataset_base.py)
- [Dataset recovery store](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/dataset_recovery_store.py)
- [Dataset checkpoint owner](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/kaggle_dataset_checkpoint.py)
- [Dataset publisher](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/kaggle_dataset_publisher.py)
- [Native physical PG implementation](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/kaggle_pg_snapshot_native.py)
- [Restore startup/composition](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/kaggle_restore_startup.py)
- [Physical recovery orchestration](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/77aa1a22c85e11474435b47d032ea6703f65502d/src/regional_knowledge/pg_snapshot_recovery.py)

### 1. Owner and checkpoint lifecycle

`KaggleServiceStartup` creates `SourceDatasetCheckpoints(self)` only when the typed source-restore configuration contains a `dataset_checkpoint`. That composition rejects simultaneous Dataset seed or S3 snapshot owners. The checkpoint actor is therefore an adapter within the existing target service, not a second daemon, database, broker or recovery controller. See `kaggle_service_startup.py:302-307`.

The checkpoint service uses the existing `DatasetRecoveryStore` and queue DB. Its private `rkb_dataset_recovery_objects` rows are a bounded local control spool. `compare_and_swap` holds the existing writer-generation guard; a locally committed row has a pending token, not a provider receipt. `prepare_control(base_version=...)` streams the journal to a private temporary file, hashes the exact bytes, and for subsequent versions uses pending rows plus a compact cumulative-delta coverage index instead of copying the entire saved history. The Dataset baseline version is a journal-coverage watermark, not a PG cursor.

The capture boundary is the *exact drained accepted/native prefix*: the history proof must be current, accepted and applied cursors must agree, the sequence must be fully represented by control-spool metadata, and the journal head must not have advanced during capture. It does not publish a new Dataset per SQL command, page or query. A committed outcome not yet covered by a Dataset stays pending.

Scheduling values were checked against executable composition, not copied from the operations note:
- `SourceDatasetCheckpoints.__init__` defaults to `quiet_seconds=900` and `interval_seconds=1800`.
- `KaggleServiceStartup` calls it with no overrides, so the current composition uses **15 minutes quiet** and **30 minutes dirty interval**.
- `_refresh` requests a save after a complete quiet work-cycle, at the dirty interval, or for planned stop. The source code marks planned stop when the run is already draining or has reached 8h45 of its nine-hour lifetime. The existing stop path awaits the current task and enforces the nine-hour limit; it does not extend the run indefinitely for a Dataset upload.

**Documentation drift:** `docs/operations/pg-snapshot-recovery.md` currently describes 30 seconds quiet / 900 seconds dirty and the final ten minutes of run life. Those are not the effective defaults in the inspected composition. Code currently says 900 / 1800 seconds and begins the planned-stop condition with 15 minutes remaining. This discrepancy is reported as donor-source drift; Goal Memory must choose and test its own timing policy, not inherit either number.

### 2. Capture, publication and promotion

1. The source owner captures a native PG backup for the exact accepted prefix. `NativeSnapshotFactory.capture` checks the current owner binding and version pins, PG 17 and pgvector identity, database/writer generations and a dedicated cluster. It records the actual PostgreSQL system identifier and an applied-prefix fingerprint, then runs `pg_basebackup --wal-method=stream`, `pg_verifybackup`, and an inventory/hash/size-bounded archive pack. A post-capture read confirms the source generation/schema/cursor has not regressed.
2. The archive is transferred through a scoped ticket on the existing authenticated recovery channel. The native process receives bytes and a short-lived URL grant, not Kaggle bucket credentials. The ticket is bound to the run/runtime identity, writer generation, operation key, file name, byte count and SHA-256; a repeated key with different parameters is rejected. The Dataset ticket issuer retains the grant intent in the existing queue.
3. `KaggleDatasetPublisher` requires an owner-matching private Dataset. It reserves file uploads, and `finalize` creates a version with canonical metadata containing an operation hash and each file's name, size and SHA-256. It checks the predecessor version before mutation. After a lost create response it reads provider metadata and file inventory back, reconciles the *same* operation/version, and does not blindly submit a second create. Provider-ready status or a matching slug alone is insufficient.
4. The captured Dataset version is downloaded/read back through the native path. The exact archive bytes, fixed metadata files, manifest, source control and journal are checked against the selected immutable version. Control-file reads are bounded and hash-checked; the archive uses a native scoped download and is checked by the target again.
5. `DatasetRecoveryStore.promote` requires native readback to match Dataset reference, exact version, base cursor, archive SHA-256 and size. It rechecks manifest/control binding and the previous local checkpoint in one transaction, checks that the original writer is still current, updates only local rows whose bytes *and row token* are identical to the captured package, and advances the local latest pointer. A late write or changed token stays pending for the next checkpoint. Promoting the same checkpoint again is idempotent and cannot accidentally cover later rows. Cleanup after promotion is best-effort; it cannot roll back a verified Saved pointer.

Thus, provider publication is an intermediate state. Saved means exact provider version plus native byte readback plus writer-fenced local promotion.

### 3. Cold restore and ordered tail replay

The next notebook receives an explicit `DatasetCheckpoint` / `DatasetBasePin` containing owner/slug, Dataset version, notebook version, run ID, database generation, base sequence and exact manifest/archive/control file pins. The notebook mount slug is not evidence of which Dataset version it contains.

Before filesystem or PostgreSQL effects, `verify_mounted_dataset_base` requires independently observed provider metadata (Dataset ref and version, notebook version, run ID) to equal the controller pin. It checks the fixed read-only `/kaggle/input/<slug>` path, rejects symlinks/writable mounts, opens files without following links and verifies regular-file identity, exact length and SHA-256. It parses canonical manifest/control JSON and binds their database generation, base sequence, source-control hash and archive identity. The journal is separately parsed and hash-verified.

`SourceRestoreConfig` pins the same checkpoint and requires its manifest hash/size/base sequence to agree with the restore manifest. `SourceRestoreCoordinator.refresh` runs before the runtime is marked ready. It checks the existing attached run, launch config, connection/runtime incarnation and writer generation, begins restore under the same owner, reconciles unknown canonical writes, and composes `DatasetSnapshotTransport` plus the existing recovery ticket/dispatch path.

The native restore is an isolated candidate, not an overwrite of the live PGDATA:
- The stable operation key and request hash make `prepare` idempotent; a changed request under the same key is rejected.
- Exact manifest bytes, version compatibility, database generation, original writer generation, control hash, archive budget, archive SHA-256, safe unpack inventory and `pg_verifybackup` are checked before candidate use.
- PostgreSQL starts in a private owned workspace/socket. The verifier compares actual system identifier, original writer generation, database generation and internal cursor to the checkpoint.
- Required schema/extension changes are applied to the isolated candidate before replay. The code only declares a narrow pgvector upgrade path when its exact before/after versions are supported; it fails closed on unknown combinations.
- The controller walks only the contiguous accepted tail after the base. It revalidates the original accepted command and handler/executor revision before native apply, checks each native receipt (database generation, operation key, sequence and command hash), and records its exact outcome. It does not rerun inference.
- Native finish requires the exact ordered local receipt list and final control head/cursor. Only after the tail matches does it roll the writer from the old generation to the new generation, check projection and text/dense readiness at the final cursor, and run SQL readiness checks. A retained native capability is then reverified against the same owner and current binding before adoption.

The logical database generation is preserved for the restored logical database and its outcomes; writer/runtime/connection generations fence the new process incarnation. Pointer promotion/adoption is separate from physical restore and follows verified tail/readiness. The former verified base is retained; the source recovery doc explicitly says remote GC is not implemented.

### 4. Retention and legacy path

Dataset retention is version-aware and operation-scoped:
- `SourceDatasetCheckpoints.MAX_OLD_VERSIONS=3` bounds provider-version retention.
- Pruning is a distinct durable `dataset-prune:` operation. It reuses the already verified file package and exact current checkpoint pins, preserves any archives still referenced by queued runs, validates the predecessor, and only then requests provider deletion of old versions.
- The prune publication itself must be reconciled, downloaded/verified and promoted before it becomes the new latest pointer. A failed or ambiguous deletion/publication is not treated as Saved.
- This provider-version policy does not prove complete object-store garbage collection. The recovery operations document says remote snapshot GC is not implemented.

The S3 conditional recovery adapter and `recovery-s3.md` describe the older path. The same document explicitly identifies it as legacy, not the current Dataset working journal. It is not a reason to add another Goal Memory object store or journal; choose one Goal Memory-owned persistence design in GM-0014/GM-0109.

## Tests identified (not executed in this audit)

The donor tree contains focused tests that should be consulted when designing analogous Goal Memory contract/fault tests. The test names and fixtures are source inventory only; no donor test command was run in this window.

| Test module | Relevant coverage visible in the current source |
|---|---|
| `tests/test_kaggle_dataset_checkpoint.py` (`3e0651ef521a36ed1deb632b54688e1041c3f9f3`) | quiet/periodic save, forced planned stop, lost readback/ACK, unchanged-cursor control writes, failed verification leaves tail pending, writer retirement, API restart/timestamp continuity, reconnect, exact reuse of a pending prior capture and no duplicate backup |
| `tests/test_dataset_recovery_store.py` (`f5c80142771ee2c129f730bf9b5efa929669a351`) | exact-byte restore, late outcome remains pending, native readback + idempotent promotion, competing pointer/writer fence, large streaming control, baseline/delta restore and preservation of pre-accepted tail |
| `tests/test_kaggle_dataset_publisher.py` (`8fde1b499cff1935aa6d8dc66587c32830c2e3ec`) | lost create ACK reconciles without duplicate, exact package/predecessor check, provider READY alone insufficient, wrong operation/foreign owner/invalid blob denied, provider 403 is not converted into permission |
| `tests/test_kaggle_restore_startup.py` (`a40f087fc45676cb4713fe68dbf547359c65e208`) | restore before READY through same claim/ticket owner, Dataset-selected input path, pre-READY WSS and reconnect/attachment behavior |
| `tests/test_kaggle_schema_restore_version.py` (`9d42ec6599b91b8d8c358b4ed9d17db8002d2aa4`) | isolated older-schema restore/migration before tail replay and readiness |
| `tests/test_pg_snapshot_recovery.py` (`b44ad41de4e3cc9b982a62cb3af9c612d5c22618`) | native capability is owner-retained; exact ordered replay receipts precede writer rollover and adoption |
| `tests/test_kaggle_snapshot_io.py` (`a49ffff04664653e7a41ba6360510a345aaf6b49`), `tests/test_kaggle_snapshot_startup.py` (`ee20a12990ea5f88658c58ea7d43be5647cad2f8`) | scoped artifact IO, retained owner and startup/reconnect boundaries |

A test name such as `test_production_owner_...` does not mean a real provider or live PostgreSQL was exercised; its visible test body builds synthetic Dataset inputs, publishers and receipts. The latest donor restore context also explicitly distinguishes synthetic fault/composition evidence from real provider upload and physical PG restore.

## Donor operational state and limitations

The latest donor restore-context block is dated **2026-12-29** in this source tree. It reports an open SEV2 import incident, production still on an old release, the newer source changes merged/CI-tested but not deployed, a pending native capture and no verified production checkpoint settlement. It does not claim successful live Kaggle restore. The same document's CI numbers belong to the separate import/queue change, not proof of this Goal Memory outcome. Therefore this audit makes **no** RKB production-readiness or Goal Memory live-Kaggle claim.

Not performed here:
- no local donor checkout or donor tests (checkout is dirty/stale);
- no Kaggle CLI/API, Dataset publication/download, notebook, WSS worker or native PG process;
- no backup/restore, schema migration or data mutation;
- no Goal Memory source implementation, local suite, deployment, runtime or manual ChatGPT MCP connection.

## Goal Memory design implications

Use this source to sharpen the following already registered work; do not make a parallel task queue or reuse RKB-owned artifacts:

- **GM-0014 — independent runtime architecture:** select one Goal Memory-owned PG owner and one private recovery/persistence path; specify logical DB generation versus writer/runtime/connection incarnation; require an exact checkpoint identity, idempotent publication identity, accepted cursor/prefix, independent provider/run attestation and promotion after exact readback.
- **GM-0109 — deployment/restore contract:** define Goal Memory's own backup cadence, version compatibility, source/target pins, schema migration order, bounded candidate capacity, rollback, restore-before-readiness and recovery evidence. The RKB timing documentation drift above is a reason to derive values from Goal Memory's own code/config and tests.
- **GM-0205 — Goal Memory migrations:** implement its own ordered/checksummed migration ledger; do not reuse `rkb_v4.schema_migrations` or RKB migration code.
- **GM-0304 / GM-0502 — durable operation recovery:** test commit-before-ACK, same-operation replay, stale generation, late write after checkpoint boundary, lost provider response and lost local-promotion ACK.
- **GM-0503 — independent database recovery proof:** restore a Goal Memory-owned physical/consistent backup and read back its own schema/migration state, logical records, accepted cursor and source/provenance refs. RKB test fixtures and RKB Dataset bytes cannot satisfy this gate.

### Explicit dispositions

- RKB code/source facts are resolved within this audit and linked to immutable source pins.
- The timing discrepancy is a donor documentation drift, not an implementation requirement for Goal Memory; Goal Memory will select and test its own intervals under GM-0014/GM-0109. No change to the RKB repository is in scope.
- Restore/migration/ACK test outcomes are already covered by GM-0014, GM-0109, GM-0205, GM-0304, GM-0502 and GM-0503. The canonical register was searched by backup/restore/checkpoint/generation/migration; no materially distinct Goal Memory deliverable was found. **No child task is necessary for GM-0007.**
- Live Kaggle/PG acceptance remains an explicit future gate under GM-0503 and release/deployment tasks. This source audit cannot satisfy it.

## Acceptance

- [x] Current donor default-branch source inspected at exact commit `77aa1a22c85e11474435b47d032ea6703f65502d`.
- [x] Exact source/blob identities, save/publication/promotion/restore/replay/retention path and boundaries recorded.
- [x] Donor behavior separated from Goal Memory ownership and acceptance.
- [x] Focused donor tests inventoried with explicit “not executed” status.
- [x] Timing/documentation drift and all other material findings assigned a disposition.
- [x] No Goal Memory implementation, live Kaggle, PG or production proof implied.

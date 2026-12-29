# RKB PostgreSQL ownership and Kaggle runtime audit

**Task:** GM-0005 (P0) — PostgreSQL ownership audit
**Audit window:** Launcher job `680e480a-451f-4e46-9195-29a4a2440299`
**Goal Memory source:** `main` at `5bab3fbbcf94c326f7eea8977a108f1ff849bceb`
**Donor source:** `onedayonemasterpiece/regional-knowledge-base` `origin/main` at `0330455890973d446295d96180c8175ac4aa793f` (fetched and re-read on 2026-12-29)
**Method:** read-only pinned source audit through GitHub. No donor checkout, PG process, Kaggle notebook, Dataset, runtime, schema, credentials or deployment was changed.

## Executive finding

RKB already provides one explicit native PostgreSQL owner inside its Kaggle target runtime. Its ownership contract is generation-bound and distinguishes a **new empty database generation** from a **verified initialized/restored database**. The target runtime owns connection pools and the PostgreSQL process only when it created that process; restore uses an existing non-forgeable `VerifiedInitializedDatabase` capability. A second Goal Memory PostgreSQL process/database is neither necessary nor compatible with this ownership model.

The safe integration direction is to keep Goal Memory's domain data in its own schema in that same owned database, with narrowly scoped grants and migration ownership, and to pass the already selected target/authority through the typed RKB composition seam being decided by GM-0014. Goal Memory must not independently discover a socket, construct a second PG owner, adopt a cluster by path, or accept arbitrary SQL from an MCP/WSS request.

**Important migration constraint:** the current RKB migration runner is not a ready-made generic schema migration framework. It is intentionally bound to `rkb_v4.schema_migrations`, its baseline-revision map and the RKB SQL prefix. Reusing the existing database owner is supported; reusing that RKB-specific ledger unchanged for a distinct `goal_memory` schema is not established. GM-0014 must settle the ownership boundary, and existing GM-0205 already owns the Goal Memory migration-framework deliverable.

## 1. Canonical PostgreSQL owner and mode contract

Pinned source: [`kaggle_owned_pg.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/kaggle_owned_pg.py) — blob `ffa4921e3b9ea23574f5eacab1ffb03d0c23bc2c`.

- `OwnedDatabase` requires an explicit mode, non-empty `database_generation`, `writer_generation`, and `ownership_evidence`, plus a bounded database name, port and private Unix-socket path.
- The accepted modes are exactly `NEW_EMPTY_GENERATION` and `VERIFIED_INITIALIZED`.
- `NEW_EMPTY_GENERATION` requires a private cluster path under `/kaggle/temp`, a socket at that cluster's fixed `socket` child, an explicit native uid/gid and the exact native executable/extension inventory. The inventory is immutable after validation.
- `VERIFIED_INITIALIZED` cannot carry cluster, uid/gid or native paths. That configuration does not start or alter an initialized PG cluster.
- `OwnedDatabase.connection()` targets the private Unix socket, not a TCP host. It selects fixed `rkb_reader` or bootstrap identity; the target's separate writer pool uses the established `rkb_writer` identity.
- `OwnedPostgres` requires an actual `OwnedDatabase` instance. Its fresh-start path refuses an existing cluster or symlink, validates the exact initialization intent and verified artifacts, creates private exclusive directories, initializes the database and starts the owned postmaster on the Unix socket only. Shutdown signals and waits for that exact owned process.

This is an owner capability and configuration contract, not an instruction to Goal Memory to create a database. Goal Memory should receive an already-owned, identity-bound adapter from the RKB composition root.

## 2. Target lifecycle, restore and readiness

Pinned source: [`kaggle_target_runtime.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/kaggle_target_runtime.py) — blob `115e3d9a1b36a0d6200a2ffeeae01b5ec3b78e8d`.

- `TargetLaunchSpec` accepts only typed `OwnedDatabase`. A Dataset checkpoint is valid only for `VERIFIED_INITIALIZED` and must carry the same database generation.
- An initialized target must carry a matching initialized receipt or an exact native restore configuration. A placeholder receipt is explicitly not accepted. Restore config requires the pinned native bundle, Stage0 and current registry binding.
- `TargetRuntime` constructs one `OwnedPostgres` owner. For a fresh generation it calls that owner's exclusive `start_empty`; for restored data it waits for a verified native restore capability and calls `verify_for` against the exact run, launch nonce and runtime incarnation before opening the reader pool.
- The existing target maintains the reader pool and a separate writer pool under the same runtime. It does not create another PG service for an added receiver.
- Before readiness, the native probe reads the schema ledger/frontier and the target performs a separate exact comparison of `database_generation` and `writer_generation` from the singleton `rkb_v4.recovery_state` row. A stale/mismatched writer generation is rejected.
- Prepared runtime readiness must match the configured database generation and schema version. After a live schema migration, the target re-probes the actual schema version before promoting its readiness metadata.

Pinned restore source: [`kaggle_recovery_composition.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/kaggle_recovery_composition.py) — blob `aa327df2614437f503cab812d7ac485f826e7005`. It owns the deferred restore path through the existing snapshot ticket/channel machinery and installs the native target runtime; it does not introduce a second PostgreSQL daemon.

## 3. Readiness probe and schema visibility

Pinned source: [`kaggle_database_probe.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/kaggle_database_probe.py) — blob `6ab71067b8ef9f894b00da71d32e4b0459cc0802`.

The existing bounded read-only native probe reports the configured database generation, maximum applied `schema_migrations.version`, PostgreSQL major version, exact pgvector version and existing read-frontier / projection readiness facts. It fails closed for incompatible native version, malformed state, generation mismatch or unavailable metadata. Its health operation reads the applied and projection sequence and pending state under the same injected acquisition. The probe deliberately does not enumerate the full catalog or prove every ACL; migration code owns schema structure, and grants must be established by the trusted owner path.

This gives Goal Memory a suitable shared-owner/readiness source to consume. It does **not** make a passing local probe equivalent to live Kaggle readiness or authorize Goal Memory to bypass the owner.

## 4. Migration transaction and ambiguity semantics

Pinned source: [`kaggle_schema_migrate.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/kaggle_schema_migrate.py) — blob `548d09687e8cbc065b33e06ca361113e6f60c576`.

The current migration path already provides useful integrity properties:

1. It accepts a verified bundle of non-empty UTF-8 SQL files matching a complete numbered prefix; gaps, duplicate versions, invalid paths or empty files are rejected.
2. It requires a dedicated idle connection and obtains one session advisory lock shared across migration invocations.
3. Its ledger is hard-coded to `rkb_v4.schema_migrations`. Existing rows must be a contiguous prefix and each version/name/SHA must exactly match the supplied bundle. An older bundle or changed applied migration is denied.
4. Each pending file and its ledger row commit in the same transaction, with bounded lock and statement timeouts. Failure rolls back that file; the advisory lock is released in `finally`.
5. If the commit ACK is lost, the documented reconciliation is to call the same migration operation against the **same database generation** again: already committed ledger rows are skipped. It does not guess whether the previous transaction committed.

The runner does not accept a WSS-supplied SQL statement and its ownership comment assigns the writer fence/checkpoint barrier to the caller. Its RKB schema name, ledger and historical baseline logic mean a separate Goal Memory schema needs a deliberate, narrow migration contract; GM-0205 is the existing task for that work.

## 5. Roles and grant model

Pinned source: `kaggle_owned_pg.py` above.

- Fresh RKB initialization creates fixed, non-superuser `rkb_writer` and `rkb_reader` roles with no database/role creation or replication privileges.
- The writer receives DML on the existing RKB schema and execution privileges for its functions. The reader receives only approved table reads and explicitly allowed reader functions.
- The migration ledger is readable for readiness metadata but is not writable by the serving writer.
- Database `PUBLIC` privileges are revoked and the two technical roles receive explicit CONNECT. Migration defaults grant technical writer access only to additive objects owned by the migration path.
- Target code constructs its writer pool from the same owned database socket and configured target; it does not permit callers to choose arbitrary role names.

These facts demonstrate an existing least-privilege pattern, not a ready-made grant for `goal_memory`. GM-0014/GM-0205 must define which trusted migration principal owns that schema, which runtime principal may read/write its domain records, and how the Goal Memory tool authorization context maps to those roles. Do not grant the RKB content reader broader Goal Memory visibility merely because it already exists.

## 6. Relevant test inventory (source-identified, not executed here)

All test references below are pinned to RKB `main` `0330455890973d446295d96180c8175ac4aa793f`. They are evidence that tests exist, **not PASS receipts for this audit**.

| Test | Source blob | What it covers |
|---|---|---|
| [`test_kaggle_target_runtime.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_kaggle_target_runtime.py) | `6e7f266d311b20ad1c44c3bd8fca18cdd6fa8f1f` | Synthetic target/owner contract; includes a stale writer-generation rejection test for `_owned_probe`. |
| [`test_kaggle_schema_migrate.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_kaggle_schema_migrate.py) | `715a8a673880eae2f78c9cce8ad5a1311a4b0907` | Numbered-prefix validation; optional existing PG17 CI test for no-op idempotency, applied-file SHA mismatch, transaction rollback, baseline migration and schema equivalence. |
| [`test_kaggle_database_probe.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_kaggle_database_probe.py) | `f8cacfb3acac0c5f7c56932c7672370421196b1e` | Synthetic acquisition contracts, version/frontier rejection, cancellation and timeout cleanup; separately marked PG-backed cases. |
| [`test_kaggle_private_root.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_kaggle_private_root.py) | `71500ffe4f50375bc407c7ab104b5208bb039b02` | Private root and exclusive native cluster filesystem behavior using synthetic test paths. |
| [`test_kaggle_restore_startup.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_kaggle_restore_startup.py) | `a40f087fc45676cb4713fe68dbf547359c65e208` | Restore-before-ready/startup contracts. |
| [`test_kaggle_dataset_checkpoint.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_kaggle_dataset_checkpoint.py) | `3e0651ef521a36ed1deb632b54688e1041c3f9f3` | Dataset checkpoint generation and restore boundaries. |

No donor tests were run in this window. The available local RKB checkout is dirty, contains unrelated working and untracked runtime files, and is 146 commits behind the pinned remote main; it was deliberately left untouched. Source inspection through GitHub is not a substitute for executing these tests.

## 7. Integration decision inputs and remaining UNKNOWNs

For GM-0014 and downstream implementation:

- Reuse the one existing target-owned PostgreSQL database and its private socket/connection pools; do not add a Goal Memory PG daemon, second database or independent owner.
- Keep Goal Memory domain records in its own schema as specified by the product architecture. Treat that schema's migration ledger/grants as a distinct design concern; the existing `rkb_v4` migration runner is not automatically reusable unchanged.
- Pass the exact target owner, principal/authority, run/runtime identity and database/writer generations through the selected typed RKB composition boundary. Do not allow arbitrary SQL or method names over the current WSS protocol.
- Preserve the existing migration lock, per-file transaction and ledger-based reconciliation semantics where they fit; do not add a competing retry/repair controller.
- Make local fake adapters contract-compatible for unit/fault tests, but label their evidence synthetic.

**UNKNOWN — live target:** this audit did not inspect the currently running Kaggle notebook, its exact source/kernel pin, attached Dataset version, live database/writer generations, current grants, actual Goal Memory schema, PG runtime state, restore/restart behavior or a successful write/read-back. No live Kaggle or PG readiness claim is made. GM-0007 remains the Dataset recovery audit; existing GM-0503 / GM-0510 / GM-0518 cover subsequent restore and append/search evidence. Deployment and production verification remain separate downstream work.

**UNKNOWN — integration extension:** GM-0013 established that no general external package/plugin registrar was found in the inspected RKB/DevCoveer source. The upstream typed composition change, if needed, remains GM-0014's architecture decision and GM-0015's explicit implementation boundary.

## 8. Task disposition

GM-0005 is accepted as a **source ownership audit**: the target owner/modes, generation fences, restore capability, role/grant pattern, readiness probe, migration transaction semantics and test inventory are now pinned to the current donor main. It is not live Kaggle acceptance and not a Goal Memory implementation.

No new task is warranted by this audit: the migration-framework gap is already GM-0205; the typed composition decision is GM-0014; Dataset restore evidence is GM-0007/GM-0503; local integration/fault tests are GM-0016/GM-0501; real append/read-back is GM-0510. Update those tasks with this report as input rather than creating duplicate backlog entries.

**Next source audit:** GM-0006 (BgeQueue and resource admission), then GM-0007 (Dataset recovery). GM-0014 remains OPEN until those inputs are accepted.

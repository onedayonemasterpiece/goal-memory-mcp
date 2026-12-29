# RKB PostgreSQL ownership and Kaggle runtime audit

**Task:** GM-0005 (P0) — PostgreSQL ownership audit
**Audit window:** Launcher job `680e480a-451f-4e46-9195-29a4a2440299`
**Goal Memory source:** `main` at `5bab3fbbcf94c326f7eea8977a108f1ff849bceb`
**Donor source:** `onedayonemasterpiece/regional-knowledge-base` `origin/main` at `0330455890973d446295d96180c8175ac4aa793f` (fetched and re-read on 2026-12-29)
**Method:** read-only pinned source audit through GitHub. No donor checkout, PG process, Kaggle notebook, Dataset, runtime, schema, credentials or deployment was changed.

## Executive finding

RKB already provides one explicit native PostgreSQL owner inside its own Kaggle target runtime. This report audits that RKB-owned database as a working technical model only. It does **not** make the RKB PostgreSQL instance an owner, host or storage location for Goal Memory. Goal Memory must own a separate PostgreSQL instance and its complete lifecycle: provisioning/start, private endpoint, database/writer generations, roles, pools, migrations, readiness, persistence and restore. No Goal Memory tables, schema, data or migrations are to be added to RKB.

The useful RKB findings are implementation patterns to adapt inside the Goal Memory project: explicit owner capability, generation fencing, private Unix sockets, constrained read/write roles, readiness probes, restore-before-ready, ordered checksummed migrations and same-generation lost-ACK reconciliation. Goal Memory must implement/own these against its **own** database and target runtime. Do not bind it to RKB's concrete `OwnedPostgres`, `TargetRuntime`, `rkb_v4`, roles, PG socket, Dataset, WSS route or BgeQueue. A generic DevCoveer capability may be reused only if its independent contract and authorization are separately proven; its presence in RKB is not proof.

**Important migration constraint:** the current RKB migration runner is not a Goal Memory migration framework. It is intentionally bound to the RKB-owned `rkb_v4.schema_migrations`, its baseline-revision map and the RKB SQL prefix. Goal Memory must not run its migrations against that database. GM-0205 implements a separate ordered/checksummed migration ledger against the Goal Memory-owned PG instance; GM-0014 settles the independent runtime/deployment boundary.

## 1. Canonical PostgreSQL owner and mode contract

Pinned source: [`kaggle_owned_pg.py`](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/kaggle_owned_pg.py) — blob `ffa4921e3b9ea23574f5eacab1ffb03d0c23bc2c`.

- `OwnedDatabase` requires an explicit mode, non-empty `database_generation`, `writer_generation`, and `ownership_evidence`, plus a bounded database name, port and private Unix-socket path.
- The accepted modes are exactly `NEW_EMPTY_GENERATION` and `VERIFIED_INITIALIZED`.
- `NEW_EMPTY_GENERATION` requires a private cluster path under `/kaggle/temp`, a socket at that cluster's fixed `socket` child, an explicit native uid/gid and the exact native executable/extension inventory. The inventory is immutable after validation.
- `VERIFIED_INITIALIZED` cannot carry cluster, uid/gid or native paths. That configuration does not start or alter an initialized PG cluster.
- `OwnedDatabase.connection()` targets the private Unix socket, not a TCP host. It selects fixed `rkb_reader` or bootstrap identity; the target's separate writer pool uses the established `rkb_writer` identity.
- `OwnedPostgres` requires an actual `OwnedDatabase` instance. Its fresh-start path refuses an existing cluster or symlink, validates the exact initialization intent and verified artifacts, creates private exclusive directories, initializes the database and starts the owned postmaster on the Unix socket only. Shutdown signals and waits for that exact owned process.

This is RKB's owner capability/configuration contract. It is a reference for designing Goal Memory's own equivalent owner boundary; it is not an adapter Goal Memory should receive from the RKB composition root.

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

This provides a source-backed example for Goal Memory's own bounded readiness probe. Goal Memory must implement and validate its own probe against its own PG instance; it must not query or depend on RKB's live database.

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

These facts demonstrate an RKB-specific least-privilege pattern only. Goal Memory must create and own its own database roles/grants and map its own authenticated MCP principals to them. Do not create a `goal_memory` schema or grants in RKB, and do not reuse `rkb_reader`/`rkb_writer` identities.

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

- Goal Memory owns a **separate PostgreSQL instance** and the complete owner/runtime lifecycle. No Goal Memory schema, rows, migrations, roles or writer are placed in RKB's PG instance or repository.
- Adapt the RKB patterns—generation fencing, private endpoints, restore capabilities, constrained roles, readiness, per-file transactional migrations and same-generation lost-ACK reconciliation—to Goal Memory's own implementation.
- Treat the concrete RKB `OwnedDatabase`/`TargetRuntime`, `rkb_v4` schema/ledger, RKB WSS route, BgeQueue, BGE worker and Dataset as donor reference, not shared runtime dependencies. Any generic DevCoveer capability requires a separately verified public interface/authority boundary.
- Implement the Goal Memory migration ledger, grants, backup/restore and readiness for its own PG; preserve the integrity semantics where useful without importing RKB-specific ownership assumptions.
- Make local fake adapters contract-compatible for unit/fault tests, but label their evidence synthetic.

**UNKNOWN — Goal Memory's own deployment:** this RKB audit cannot establish Goal Memory's PG hosting location, provider/kernel ownership, PG version/extensions, instance sizing, service identity, backup medium/cadence, restore process, live database/writer generations or production readiness. GM-0014 and GM-0109 must choose and specify the Goal Memory-owned target; GM-0007 remains a pattern audit, and GM-0503 / GM-0510 / GM-0518 must prove restore and append/search against Goal Memory's own database. No live Kaggle/PG or deployment acceptance is claimed.

**UNKNOWN — generic host capability:** GM-0013 found no supported general cross-repository package/plugin registrar in the inspected DevCoveer/RKB source. Whether Goal Memory can use any generic DevCoveer host/transport primitive without depending on the RKB product runtime remains for GM-0014 to decide. Do not add Goal Memory adapters, schema or runtime code to the RKB repository; Goal Memory-specific code belongs in `goal-memory-mcp`.

## 8. Task disposition

GM-0005 is accepted as a **source-pattern audit of RKB's PostgreSQL ownership model**: the RKB owner modes, generation fences, restore capability, role/grant pattern, readiness probe, migration transaction semantics and test inventory are pinned to donor main. Its findings are design input only; it does not select or supply Goal Memory's database owner, and it is not live Kaggle acceptance or Goal Memory implementation.

No new task is warranted by this audit: the migration-framework gap is already GM-0205; the typed composition decision is GM-0014; Dataset restore evidence is GM-0007/GM-0503; local integration/fault tests are GM-0016/GM-0501; real append/read-back is GM-0510. Update those tasks with this report as input rather than creating duplicate backlog entries.

**Next source audit:** GM-0006 (BgeQueue and resource admission), then GM-0007 (Dataset recovery). GM-0014 remains OPEN until those inputs are accepted.

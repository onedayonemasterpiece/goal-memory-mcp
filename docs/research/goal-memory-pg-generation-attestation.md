# Goal Memory PostgreSQL target and generation attestation

**Date:** 2026-12-29  
**Status:** accepted implementation decision; code and live acceptance remain open  
**Canonical task owners:** GM-0015, GM-0205, GM-0206, GM-0503, GM-0514–GM-0516

## Question

How must the Goal Memory MCP owner adapter prove that its pools are attached to the intended Goal Memory PostgreSQL database incarnation and active writer, before the service reports readiness or performs a durable operation?

This is a Goal Memory-owned database contract. It must not read or write RKB's database, reuse RKB's recovery_state table, or treat a matching database name as sufficient proof.

## Observed current-main state

At canonical main commit 38aacc9767b6b191265d57a09b5e4c6680f896b0:

- Settings already requires target_owner, target_id, pg_socket_dir, pg_data_dir, pg_database, database_generation, writer_generation and pg_major_version.
- RuntimeReadinessSnapshot carries target owner/ID, database name, database and writer generations, PostgreSQL major, schema frontier, extension/pool/recovery/indexer readiness. GET /health/ready compares these values with the configured settings.
- PsycopgMigrationDatabase opens a psycopg 3 pool against the configured Unix socket and database, but its transaction adapter does not yet attest the actual server data directory or the target/database/writer generations.
- migrations.py provides the ordered/checksummed ledger mechanism, but the canonical source tree has no migration directory or domain DDL yet. There is therefore no current Goal Memory table from which the production adapter can read the generation values.
- The production GoalMemoryDatabase.read_bootstrap/read_readiness implementation is still absent. The existing health route is a tested local interface only.

The missing generation source is a real implementation gap in GM-0015/GM-0205, not a reason to connect to RKB or invent queries against domain tables that do not exist yet.

## Evidence from the existing PostgreSQL owner pattern

The accepted Goal Memory audit docs/research/rkb-postgres-runtime.md inspected RKB source at commit 0330455890973d446295d96180c8175ac4aa793f. It reports that RKB's own target verifies database_generation and writer_generation against a singleton rkb_v4.recovery_state row before readiness. That is evidence for a pattern: keep generation identity in the database whose writer is being fenced. It is not authority to reuse the RKB table, code, roles, socket, database or target.

PostgreSQL also exposes independent server facts:
- current_database() reports the database selected by the connection.
- current_setting('data_directory') reports the server's data directory.
- current_setting('server_version_num') provides a machine-readable server version; PostgreSQL recommends this over parsing the display string from version().

PostgreSQL's custom options are two-part names and unknown options can be accepted as placeholders. current_setting() returns the effective setting for the current session, while settings can be changed through SET where allowed. A custom GUC such as goal_memory.writer_generation is therefore not a sufficient trust anchor for writer identity: a client-controlled session value is not a database-owned generation receipt.

Primary PostgreSQL references:
- [Customized options (PostgreSQL 17)](https://www.postgresql.org/docs/17/runtime-config-custom.html)
- [Setting parameters (PostgreSQL 17)](https://www.postgresql.org/docs/17/config-setting.html)
- [Configuration settings functions (PostgreSQL 17)](https://www.postgresql.org/docs/17/functions-admin.html)
- [Preset server-version parameters](https://www.postgresql.org/docs/17/runtime-config-preset.html)

## Decision

Use one protected singleton row in the Goal Memory-owned goal_memory.runtime_identity table as the canonical database/writer generation receipt. The row is part of the same PostgreSQL database and recovery boundary as the data it fences.

Minimum logical fields:

| Field | Meaning |
|---|---|
| singleton | Boolean primary key constrained to exactly TRUE; prevents a second identity row. |
| target_owner | Trusted owner/account identity selected by the Goal Memory target provisioner. |
| target_id | Exact Goal Memory target/kernel/runtime identity selected by that provisioner. |
| database_generation | Accepted logical database incarnation for this initialized/restored Goal Memory database. |
| writer_generation | Exact active writer incarnation after a controlled writer handover. |
| updated_at | Database-generated audit timestamp for the last owner-authorized identity change. |

The migration creates the table and constraints; the migration must not invent or hard-code runtime identity values. A trusted Goal Memory provisioning/owner operation seeds the initial row exactly once from validated owner configuration, then reads it back and compares every field. An existing row is never overwritten by an ordinary startup. Missing, duplicate, malformed or mismatched identity fails closed.

Generation changes are explicit owner operations:
- A new empty database or accepted restore establishes a new database_generation under the trusted provisioning/recovery path.
- A writer promotion changes writer_generation only after the previous writer has been fenced/retired and before the new writer pool is allowed to serve.
- A reconnect or pool recreation never auto-adopts a different generation and never performs an implicit upsert.
- The normal serving roles may read the identity row; they may not insert, update or delete it. Least-privilege implementation remains GM-0206.

## Readiness and operation checks

Before the service reports ready, the owner adapter must verify, using the same configured private socket and database:

1. current_database() matches Settings.pg_database.
2. data_directory matches the configured Settings.pg_data_dir after safe path normalization; a matching database name on another cluster is not sufficient.
3. server_version_num resolves to the configured PostgreSQL major version.
4. Exactly one goal_memory.runtime_identity row exists and its owner, target, database generation and writer generation exactly match the trusted settings/accepted target receipt.
5. The Goal Memory migration ledger is a contiguous, checksummed frontier for the expected schema.
6. Required extensions and the reader/writer pools are actually usable.
7. Startup recovery and the Goal Memory indexing worker have completed their own readiness checks.

The identity row and migration frontier should be read in one bounded read transaction to avoid combining observations from different database states. The pool must be constructed for the verified socket/database; both reader and writer pools must remain bound to the verified database and writer generations. A generation mismatch during a later acquisition is a hard failure, not a reconnect retry.

The identity row is an internal database receipt, not cryptographic proof of Kaggle account ownership. Target ownership, exact notebook/run pins, process identity, credential provenance and provider permissions still require independent live evidence under GM-0012/GM-0514–GM-0516. The database row must be seeded only after that trusted target selection, and its values must be protected by the owner/grant boundary.

## Rejected alternatives

- **Session custom GUCs as generation authority:** rejected because current_setting reads session-effective values and custom options may be supplied/overridden at session scope; this does not provide an immutable generation fence.
- **Database name alone:** rejected because the same name can exist in a different cluster or restored database incarnation.
- **A local JSON file, process environment alone, or pool object metadata:** rejected as the canonical database-generation source; they do not prove which database/writer actually answered the query.
- **RKB's rkb_v4.recovery_state or donor runtime:** rejected as a dependency/resource. Only the singleton-row pattern is adopted.
- **A second identity service, registry, queue or journal:** rejected. The receipt belongs in the existing Goal Memory-owned PostgreSQL recovery boundary.

## Task ownership and next implementation

- **GM-0205:** add the Goal Memory-owned singleton identity table to the first appropriate numbered migration, with schema-level singleton/required-field constraints and migration checksum coverage. Keep the migration generic; do not hard-code target values.
- **GM-0015:** add trusted initial seed/readback that never overwrites a conflicting identity; implement bounded server-fact + identity + migration-frontier reads and bind the PG owner adapter/pools to the verified target/database/writer generation. Keep read_bootstrap dependent on the actual canonical domain schema tasks rather than guessed SQL.
- **GM-0206:** grant the serving reader the required SELECT only; prevent normal application roles from changing the identity row. The explicit owner/provisioning path retains the required mutation authority.
- **GM-0503 and GM-0514–GM-0516:** independently prove restore generation transitions, actual target ownership, PG socket/data-directory identity, startup/readiness and real Kaggle runtime behavior.

No new GM task is created: these bounded outputs already fall under GM-0015, GM-0205 and GM-0206. This decision adds no second store, service, worker, queue, scheduler or recovery controller.

## Acceptance boundary

This artifact is a source-grounded implementation decision only. No runtime_identity DDL, seed operation, real PostgreSQL connection, target-owned pool, Kaggle operation, deployment or restore was executed in this window. Local fakes may test the implementation later but cannot satisfy the live gates. GM-0015 and GM-0205 remain unaccepted/checkpointed until their executable and target criteria pass.

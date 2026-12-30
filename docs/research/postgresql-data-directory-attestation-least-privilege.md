# PostgreSQL data-directory attestation under least-privilege serving roles

**Date:** 2026-12-30  
**Task:** GM-0206 (Goal Memory PostgreSQL least-privilege grants), with the corresponding adapter call site owned by GM-0015  
**Disposition:** source-grounded design checkpoint; not a target-role or live PostgreSQL acceptance result.

## Finding

The current Goal Memory PostgreSQL attestation query calls `current_setting('data_directory')` in the same transaction as `current_database()` and `server_version_num` (`src/goal_memory_mcp/postgres.py`, main blob `8c97e8221c22a3d465973c27344df597b3045eb8`, near line 30). This is deliberately part of the server/database identity check, so deleting the path check or replacing it with a database-name-only comparison would weaken the existing target identity contract.

For PostgreSQL 17, a normal non-superuser serving role **cannot** call `current_setting('data_directory')` unless it has `pg_read_all_settings` privileges. This conclusion is established from the pinned PostgreSQL 17 source path, not inferred merely from the predefined-role documentation:

1. `data_directory` is declared with `GUC_SUPERUSER_ONLY` in PostgreSQL 17 `guc_tables.c` (source commit `2ea5dd3ba0d7e7c01a352c0debd18e2d45341a55`, blob `3fba4288613669c8e1c6e8c633d2f780ca035923`, lines 4460–4467).
2. The SQL implementation used by `current_setting(text)` delegates to `GetConfigOptionByName` (`guc_funcs.c`, same source commit, blob `314ff0bef21c59a7b694703de0d35b2e7e8f9d8d`, lines 803–817).
3. `GetConfigOptionByName` calls `ConfigOptionIsVisible` and raises `insufficient_privilege` when the setting is not visible (`guc.c`, blob `20718bdd45bf909e2fae1f86b365fb0c597b9a59`, lines 5462–5484).
4. `ConfigOptionIsVisible` returns false for a `GUC_SUPERUSER_ONLY` option unless the effective role has privileges of `pg_read_all_settings` (`guc_funcs.c`, blob `314ff0bef21c59a7b694703de0d35b2e7e8f9d8d`, lines 578–588).

Pinned source links:
- [PostgreSQL 17 guc_tables.c — data_directory flag](https://github.com/postgres/postgres/blob/2ea5dd3ba0d7e7c01a352c0debd18e2d45341a55/src/backend/utils/misc/guc_tables.c#L4460-L4467)
- [PostgreSQL 17 guc_funcs.c — current_setting implementation](https://github.com/postgres/postgres/blob/2ea5dd3ba0d7e7c01a352c0debd18e2d45341a55/src/backend/utils/misc/guc_funcs.c#L803-L817)
- [PostgreSQL 17 guc.c — visibility enforcement](https://github.com/postgres/postgres/blob/2ea5dd3ba0d7e7c01a352c0debd18e2d45341a55/src/backend/utils/misc/guc.c#L5462-L5484)
- [PostgreSQL 17 guc_funcs.c — ConfigOptionIsVisible](https://github.com/postgres/postgres/blob/2ea5dd3ba0d7e7c01a352c0debd18e2d45341a55/src/backend/utils/misc/guc_funcs.c#L578-L588)

The PostgreSQL 17 manual describes `pg_read_all_settings` as permitting access to all configuration variables, including those normally visible only to superusers, and states that `pg_monitor` includes `pg_read_all_settings`, `pg_read_all_stats` and `pg_stat_scan_tables`. It is therefore too broad for the ordinary Goal Memory reader or writer login. References: [predefined roles](https://www.postgresql.org/docs/17/predefined-roles.html), [configuration settings functions](https://www.postgresql.org/docs/17/functions-admin.html#FUNCTIONS-ADMIN-SET), and [current_setting / SHOW relationship](https://www.postgresql.org/docs/17/sql-show.html).

## Recommended least-privilege shape

Do **not** grant `pg_read_all_settings`, `pg_monitor`, superuser, or a monitoring role to either serving login. Keep the existing separate migration/bootstrap, reader and writer identities.

If the actual target major confirms the PostgreSQL 17 behavior above, use one narrow owner-controlled accessor instead of exposing configuration visibility to the application roles:

- Create a dedicated **NOLOGIN, non-superuser** function-owner role. Its only exceptional membership is an effective (inherited) `pg_read_all_settings` privilege; verify `pg_catalog.pg_has_role(current_user, 'pg_read_all_settings', 'USAGE')` in the function-owner context. It is not a serving login, has no table/schema ownership, no database/role creation rights, and no server-file/program privileges.
- It owns exactly one zero-argument function in the already protected Goal Memory schema. The function body returns only `pg_catalog.current_setting('data_directory')`; it accepts no setting name or other caller-controlled input.
- Mark it `SECURITY DEFINER` and pin `search_path` to trusted schemas only, with `pg_temp` last (for this body, `pg_catalog, pg_temp`). PostgreSQL documents that a SECURITY DEFINER function runs with its owner's privileges and that its search path must exclude schemas writable by untrusted users.
- Revoke default `PUBLIC` execute and grant execute only to the exact Goal Memory reader and writer login roles. Neither serving role becomes a member of `pg_read_all_settings`. Both need execute because every newly acquired generation-bound reader **and** writer transaction performs the target attestation.
- Keep function definition/ownership changes in the trusted migration path; revoke any temporary schema CREATE grant from the function owner after creation. Untrusted callers must have no CREATE privilege in the function's schema and must not be able to replace the function.
- Do not expose a generic `current_setting(name)` wrapper, `pg_settings` query, arbitrary SQL argument, file-read helper, or other configuration values.

Illustrative DDL shape only (not a ready-to-run migration; actual role names and owner authority must be supplied by target provisioning):

```sql
CREATE FUNCTION goal_memory.runtime_data_directory()
RETURNS text
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
    SELECT pg_catalog.current_setting('data_directory')
$function$;

-- The trusted provisioning path assigns the function to its dedicated
-- NOLOGIN, non-superuser owner that has pg_read_all_settings.
-- It then removes PUBLIC access and grants only the two serving roles.
REVOKE ALL ON FUNCTION goal_memory.runtime_data_directory() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION goal_memory.runtime_data_directory()
    TO <goal_memory_reader_role>, <goal_memory_writer_role>;
```

The owner role must be granted `pg_read_all_settings` only so this fixed function can read the one protected setting under SECURITY DEFINER. It must not be granted to a login role or exposed through `SET ROLE`/membership to application callers. Function ownership, schema CREATE rights and PUBLIC revocation must be verified in the target database; this illustrative fragment does not provision those prerequisites.

## Required integration

The current code calls `current_setting('data_directory')` directly. After the function and grants are implemented, GM-0015 must replace only that expression in `_RUNTIME_SERVER_FACTS_SQL` with the fixed `goal_memory.runtime_data_directory()` call. Retain the same transaction, `REPEATABLE READ` boundary, protected runtime-identity row, exact migration-frontier check, database name, PostgreSQL major and path comparison. Do not silently downgrade the attestation contract.

This function is an adapter for one existing attestation property, not a new service, store, worker, queue or configuration registry.

## Target acceptance recipe

Run only on the authorized Goal Memory-owned target after recording the actual PostgreSQL major, target owner/ID, database generation, writer generation, source/migration pins and run/operation identity.

1. As the trusted migration/bootstrap identity, record `session_user`, `current_user`, `current_database()`, `current_setting('data_directory')`, `current_setting('server_version_num')`, and the exact installed role/function ownership and grants.
2. As the actual reader and writer login separately, verify `rolsuper = false` and no membership in `pg_read_all_settings` or `pg_monitor`. Direct `current_setting('data_directory')` must be denied on PostgreSQL 17; record the exact SQLSTATE/result rather than treating an exception as success without identifying the request.
3. As each serving role, call only `goal_memory.runtime_data_directory()`. It must succeed and exactly equal the value read by the trusted provisioning identity. Verify `has_function_privilege(current_user, 'goal_memory.runtime_data_directory()', 'EXECUTE')`.
4. As an unrelated role, verify execution is denied. Verify PUBLIC has no execute grant and neither serving role can replace the function or create objects in the schema.
5. Verify the reader can perform only the required scoped SELECTs and cannot INSERT/UPDATE/DELETE/TRUNCATE/CREATE/DROP or access unrelated schemas/databases. Verify the writer has only the required typed DML/event privileges and is denied DDL, role management, superuser and cross-schema access. Verify neither role can read server files or execute server programs.
6. Run the existing generation-bound attestation via both actual reader and writer pools. Capture same-transaction database/path/major, runtime-identity and checksummed migration-frontier readback; test a mismatched target/path/generation and confirm rollback before application SQL.

A target run must record exact source and migration checksums, operation/run IDs, logs, SQL request/result/SQLSTATE, actual authenticated PG roles and the final domain/diagnostic readback. A fake adapter can test application call routing and error handling, but cannot prove role attributes, function execution permissions, SQL semantics or live target path identity.

## Explicit UNKNOWNs and task disposition

- Exact deployed PostgreSQL major/version and the actual target's `data_directory` visibility: **UNKNOWN** until read from the authorized target. The source-level conclusion above is pinned to PostgreSQL 17.
- Actual Goal Memory role names, memberships, role attributes, schema/function ownership and grants: **UNKNOWN**.
- Whether the selected target permits the migration principal to create the dedicated non-login function owner and transfer function ownership: **UNKNOWN**.
- Target operation/run, actual reader/writer login results, SQLSTATEs and persisted/read-back evidence: **NOT RUN**.
- No local PostgreSQL, local fake, RKB database/role, Kaggle artifact or provider result was used as live evidence.

This checkpoint is covered by existing GM-0206 (role/grant/accessor implementation and real target-role test), GM-0015 (attestation SQL integration and runtime composition), and GM-0507 (security regression coverage). No new task is justified: the new source finding and its implementation/test/target follow-through all belong to those existing owners. GM-0206 remains incomplete until the actual target accepts the narrow accessor and least-privilege reader/writer grants; GM-0015 remains CHECKPOINTED until the accessor is integrated into the production adapter and target-ready composition.

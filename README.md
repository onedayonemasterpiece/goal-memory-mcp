# Goal Memory & Coordination MCP

**This is the dedicated repository for Goal Memory & Coordination MCP. It is not LADENO.**

Goal Memory & Coordination MCP is a separate project focused on durable goal context, shared and role-scoped working memory, owner requirements, task/role coordination, incident/problem/hypothesis lifecycles, and evidence-backed progress toward measurable outcomes.

## Runnable MCP shell

Requires Python 3.11 or newer. From the repository root:

```bash
python -m pip install -e .
goal-memory-mcp
# equivalent: python -m goal_memory_mcp
```

The application factory `goal_memory_mcp.runtime.create_server(adapters, auth_settings=..., settings=...)` composes a fixed MCP registry with the read-only `goal.bootstrap` tool. `RuntimeAdapters` requires a trusted MCP `TokenVerifier`, a principal resolver that maps the SDK-verified `AccessToken` to an already provisioned Goal Memory principal, and a Goal Memory-owned database adapter. The application uses the MCP SDK's native Streamable HTTP bearer middleware and requires the configured resource-server URL to match the verified token resource. The production `TokenVerifier` is the trust root: it must verify token signatures and issuer/audience claims; the SDK additionally enforces token expiry and the configured resource URL. For an installed console launch, set `GOAL_MEMORY_RUNTIME_FACTORY=package.module:callable` to a trusted deployment module. The synchronous, zero-argument callable must construct the real Goal Memory application database and trusted `TokenVerifier`, call `open_postgres_runtime(...)`, and return its `PreparedPostgreSQLRuntime`; the console entrypoint takes its immutable settings snapshot from that prepared handle. An unset, malformed, failing, or incorrectly typed factory fails closed with a sanitized `runtime_adapters_unavailable` error. The factory is trusted deployment code, not an MCP request input; it does not run migrations or invent providers, credentials, application stores or test adapters. Tests exercise the actual ASGI bearer middleware with explicitly synthetic tokens: missing, invalid, expired and wrong-resource tokens are rejected, and only the verified token reaches the principal resolver. They do not prove a production issuer/JWT verifier, PostgreSQL, Kaggle, deployment or readiness behavior. The loopback listener is not a deployable target until those production adapters and readiness are implemented. The package provides `PsycopgMigrationDatabase` in `goal_memory_mcp.postgres` for the existing migration-transaction port. It opens a Psycopg 3 connection pool against the configured PostgreSQL Unix socket/database, returns mapping rows, commits or rolls back through the driver's transaction context and exposes explicit pool shutdown. A separate `PsycopgGenerationBoundDatabase` wraps an already provisioned role-specific pool: before each transaction is yielded, it checks `current_database()`, the configured data directory and PostgreSQL major, the protected Goal Memory target/database/writer identity row, and the complete checksummed migration frontier in that same `REPEATABLE READ` transaction. Reader mode additionally sets `READ ONLY`; writer mode retains write capability. A mismatch or incomplete schema rolls the transaction back before caller SQL runs. The wrapper does not create roles, grants, credentials or pools and is not yet composed into the production `GoalMemoryDatabase`/entrypoint; it is a local adapter seam, not proof of live PostgreSQL, role permissions, writer-handover quiescence, Kaggle or deployment. Its connection-pool contract tests use explicitly synthetic fakes.

The ASGI app also exposes `GET /health/live` and `GET /health/ready`. Liveness reports only that the process is responding. Readiness requires the adapter to attest the configured Goal Memory target owner/ID and database name, a live database connection, matching database and writer generations, the expected PostgreSQL major version, the exact contiguous checksummed Goal Memory schema frontier, required extensions, usable reader/writer pools, completed startup/recovery, an attached indexing worker and the fixed tool registry. It returns HTTP 503 with sanitized checks when any requirement fails. The health adapter is an explicit seam: synthetic tests verify the contract and reject an RKB owner/target/database mismatch, while real PG ownership, schema and worker readiness remain target acceptance work.

## Migration bundle

The distributable wheel includes the ordered SQL bundle at `goal_memory_mcp/migrations/`. Set the required `GOAL_MEMORY_MIGRATIONS_DIR` to that installed directory before starting the migration runner; for an editable checkout it is `src/goal_memory_mcp/migrations`. The first migration creates the constrained singleton `goal_memory.runtime_identity` table. It intentionally does not insert or update runtime identity values: only the trusted Goal Memory provisioning path may seed the exact target owner/ID and database/writer generations, then verify readback. The serving-role read-only grant is a separate GM-0206 task.

The PostgreSQL pool factories consume the explicit login roles from the same immutable `Settings` snapshot: `GOAL_MEMORY_PG_READER_USER`, `GOAL_MEMORY_PG_WRITER_USER` and `GOAL_MEMORY_PG_MIGRATOR_USER`. All three are required; the reader and writer roles must differ, and the migrator must differ from both serving roles. These values identify PostgreSQL login roles only: passwords are not accepted in application settings and authentication remains the target's configured libpq mechanism. Goal Memory does not create these roles or grant privileges; target provisioning and exact grants remain a separate owner-controlled step (GM-0206). Supplying role names is configuration, not proof that the roles exist or can connect.

## Explicit provisioning and serving lifecycle

The package now exposes two explicit orchestration boundaries in
`goal_memory_mcp.startup`:

- `provision_postgres_runtime(settings)` opens the configured migrator pool,
  applies the ordered checksum-validated migrations, then seeds or verifies
  the immutable Goal Memory runtime-identity row in a separate transaction.
  It closes the migrator pool in `finally`. This is a trusted provisioning
  operation, **not normal server startup**. Run it only after the actual
  Goal Memory target, database/data-directory/major version, migrator login
  and required target-side authority have been independently verified. It
  does not create roles, grants, passwords or credentials; GM-0206 owns those
  boundaries. Migration transactions already committed before a later error
  remain in the migration ledger and are reconciled on the next authorized run.

- `open_postgres_runtime(database, token_verifier, settings=settings)` opens
  the existing distinct generation-fenced reader/writer pools and composes
  them with the explicitly supplied Goal Memory application database and
  trusted MCP SDK `TokenVerifier`. It performs no DDL or identity seeding.
  The returned `PreparedPostgreSQLRuntime` owns only those two pools and is
  a context manager with idempotent `close()`.

A target-specific host can use the interfaces as follows; `database` and
`token_verifier` below must be real, explicitly configured target-owned
implementations, not placeholders or synthetic fixtures:

```python
from goal_memory_mcp.config import Settings
from goal_memory_mcp.server import main
from goal_memory_mcp.startup import (
    open_postgres_runtime,
    provision_postgres_runtime,
)

settings = Settings.from_env()

# Explicit provisioning step only, after target/authority verification:
provision_postgres_runtime(settings)

# The host supplies its actual GoalMemoryDatabase and trusted TokenVerifier:
prepared = open_postgres_runtime(
    database, token_verifier, settings=settings
)
main(prepared)  # closes the owned serving pools when the server exits
```

The installed console entrypoint resolves a trusted host factory from
`GOAL_MEMORY_RUNTIME_FACTORY`. The host module must be installed in the same
Python environment and expose a synchronous zero-argument callable returning
`PreparedPostgreSQLRuntime`; for example:

```bash
export GOAL_MEMORY_RUNTIME_FACTORY=deployment_host.runtime:create_prepared_runtime
python -m pip install -e .
goal-memory-mcp
```

The deployment-owned `create_prepared_runtime()` must load `Settings`, obtain
its real application database and trusted `TokenVerifier` from the target's
approved integrations, and call `open_postgres_runtime(database,
token_verifier, settings=settings)`. Those integrations are not shipped or
mocked by this package. The factory must not run migrations during ordinary
server startup; `provision_postgres_runtime(settings)` remains a separate,
explicitly authorized operation. Readiness still requires the application
adapter to prove recovery, extension and indexing-worker state. Local startup
factory tests use labelled synthetic adapters and pools; they do not prove
PostgreSQL behavior, target privileges, Kaggle availability, deployment or
data readback.

## Canonical project identity

- Repository: https://github.com/onedayonemasterpiece/goal-memory-mcp
- Default branch: main
- Project name: Goal Memory & Coordination MCP
- Do not conflate this project with LADENO or move its work into LADENO paths.

## Initial source provenance

The initial research/design package was developed in the following branch of idea-hub:

- Source repository: https://github.com/onedayonemasterpiece/idea-hub
- Source branch: `chatgpt/goal-memory-coordination-mcp-20261227`
- Source commit at transfer: `78e64e41aad601628d56c6386f5c355e6c3ff03e`

The initial transfer is a project-file migration, not a merge of idea-hub history. Only the four project-specific artifacts from that branch are imported; unrelated idea-hub files and LADENO documents are excluded. The source branch remains preserved until the new repository contents are verified.

## Project files

- `AGENTS.md` — mandatory repository instructions, including automatic discovery, deduplication and same-window registration of necessary follow-up tasks without owner reminders.
- `docs/IMPLEMENTATION_TASK_REGISTER.md` — canonical open implementation backlog and initial short-window decomposition. Start from the next READY task; do not create a parallel backlog.
- `docs/TASK_WINDOW_CONTRACT.md` — execution rules for 5–20 minute windows, bootstrap, checkpoint and evidence.
- `docs/TASK_PACKET_TEMPLATE.md` — reusable bounded task packet and filled research-task example.
- `docs/operations/GOAL_RUN_PROMPT.md` — generic recurring Goal execution prompt template; replace the owner-specific placeholders before registration.
- `docs/operations/GOAL_RUN_SETUP.md` — Task Launcher registration, target verification, status/reconciliation and operator guidance.
- `docs/research/repository-baseline.md` — verified initial repository inventory and implementation boundary.

- `docs/goal-memory-coordination-mcp-2026-12-27.md` — canonical architecture and design.
- `docs/goal-lifecycle-modeling-2026-12-27.md` — evolving lifecycle/scenario model and design checks; §32 contains the architecture-to-model consistency audit, and §33 defines the scheduled coordinator / Task Launcher dispatch contract and its live acceptance gates.
- `tools/model_goal_lifecycle.py` — offline simulator for shared Goal/Task/Incident/Problem/attempt flows, role-claim-aware multi-agent window scheduling, interrupted-task recovery, incident closure gates and P50/P90 forecasts. It does not yet execute the Project Memory WSS/PG/BGE or worktree scenarios; it is not a production MCP service.
- `continuations/goal-memory-coordination-mcp/WORKING_MEMORY.md` — append-only research findings, owner corrections, evidence and continuation notes.

## Real management case register

- [Real Management Case Register — index and operating rules](docs/case-studies/INDEX.md)
- [MC-2026-001 — RKB mass book-import incident](docs/case-studies/rkb-mass-book-import-incident-2026-12-28.md)
- [MC-2026-002 — RKB Source Handoff publication blocker](docs/case-studies/rkb-source-handoff-publication-blocker-2026-12-29.md)
- [MC-2026-003 — RKB-INT-001 runtime/task-state and orchestration failure](docs/case-studies/rkb-int001-management-control-loop-2026-12-31.md)
- [MC-2026-004 — Agentic branch accumulation and main integration](docs/case-studies/agentic-branch-accumulation-main-integration-2026-12-31.md)


## Migration verification — 2026-12-28

The initial project-file transfer from `idea-hub` was verified against source branch commit
`78e64e41aad601628d56c6386f5c355e6c3ff03e`.

- Transfer commit in this repository: `842dc314b3feb932299ca82253de0f372264d8d7`.
- The architecture document retains the complete source snapshot and adds the RKB incident walkthrough (§60).
- The lifecycle model advances the source v11 model with RKB scenarios G365–G378 (v12).
- The working memory retains the source history and records this repository as canonical.
- The offline simulator is byte-identical to the source artifact (blob SHA `8d9f1b8d147dac27f374b9ee4f01bbc79f8936fb`).
- The RKB incident case study is maintained separately at `docs/case-studies/rkb-mass-book-import-incident-2026-12-28.md`.
- No LADENO documents or unrelated `idea-hub` files were imported.

The source branch is retained as provenance/history only. **All ongoing Goal Memory & Coordination MCP work belongs in this repository, normally on `main` or a task branch created from it.**

## Evidence boundary

Goal Memory owns a **separate PostgreSQL instance** and its own database/runtime lifecycle, schema migrations, grants, readiness, backup and restore. RKB is a working technological model and source of tested engineering patterns only: its PostgreSQL instance, `rkb_v4`, WSS route, BgeQueue, BGE worker, Dataset and recovery machinery are not Goal Memory resources. No Goal Memory code, schema, data or migrations are added to the RKB repository/database. If Kaggle is selected as the Goal Memory compute host, it must be a separate Goal Memory-owned runtime and PG instance. See the owner correction in §58 and the RKB pattern audits in `docs/research/`; the actual Goal Memory target/deployment choice remains open under GM-0014.

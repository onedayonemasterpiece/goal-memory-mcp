# Goal Memory / RKB host-runtime extension seam audit

**Task:** GM-0013 (P0) — Host/runtime extension-seam analysis
**Window:** `dfd30883-2dba-41d4-b3a8-e54c329e780e`
**Audit date:** 2026-12-29
**Scope:** read-only source audit of current DevCoveer and RKB default branches. No donor checkout, runtime, service, PostgreSQL, Kaggle notebook, queue, credential or deployment was changed.

## Executive finding

**Finding: no supported general cross-repository plugin/handler-registration mechanism was established in the inspected current source.** The current DevCoveer bridge build/install path constructs and installs one canonical bridge module. RKB composes its MCP application in `regional_knowledge.server.build_server`, and its WSS route is attached by private server state. RKB does have deliberate, typed receiver injection points for several existing product integrations, but these are explicit constructor arguments/configuration branches with strict owner-identity checks, not a generic package discovery or handler registry.

**Owner correction (2026-12-29):** the product recommendation that follows in this historical audit has been superseded. Goal Memory must own a separate PostgreSQL instance and its own runtime, transport, roles, migrations, backup and recovery lifecycle. RKB's MCP/ASGI process, Kaggle PG instance, OAuth authority, BgeQueue, WSS route, worker and Dataset are not Goal Memory resources. The source finding above remains valid and useful: RKB has explicit product-specific receiver seams, but no general external plugin registrar was found. Treat those RKB seams as engineering examples only; do not attach Goal Memory handlers or data to RKB. Any generic DevCoveer API must be verified independently before use.

This is a bounded source finding. It does not prove that no undocumented/private host-side operation exists outside the inspected repositories, and it does not prove that the deployed runtime currently runs these source revisions.

## Source pins

| Source | Current default-branch commit | Inspected file / blob | Evidence |
|---|---|---|---|
| `regional-knowledge-base` | `0330455890973d446295d96180c8175ac4aa793f` | `src/regional_knowledge/server.py` / `6966159db28dc3f1804801eca97fff5aa7b89432` | MCP composition, route attachment and main entrypoint |
| same | same | `src/regional_knowledge/bge_channel.py` / `32690e52db3ea39f9c077d513325a8ca75b27293` | `channel_route` and existing WSS channel |
| same | same | `src/regional_knowledge/bge_broker.py` / `6e48cc7c8d9b7cda9f9f6736bb959ba2d84d11dd` | fixed worker route registration |
| same | same | `pyproject.toml` / `9fb721e699c75b7e652f0eb4960858a6366327ab` | package build and console entrypoint |
| same | same | `tests/test_server_contract.py` / `698ce706b3ba73ca18d7bcf4f6007bb6b68f2a69` | application/tool/auth contract tests (source inspected, not run) |
| same | same | `tests/test_bge_broker.py` / `36d574220a32f3396fd73f063b49fb71a908b712` | fixed worker routes and bearer/payload checks (source inspected, not run) |
| `codex-devcoveer-mcp` | `45ad3a365d761ea81b154cb9a812774ec93b6ae9` | `runtime/public_mcp_server.py` / `114997319a8c3e424ca4530711e5001542904395` | fixed bridge module loading |
| same | same | `scripts/build-clean-host-runtime.py` / `913d8a55c4d4b0239aa2128d7969f226bbb0971d` | deterministic construction of the canonical bridge |
| same | same | `scripts/install-current-canonical-runtime.sh` / `f9d46ce5970fdd12355f8783803dd773257c0e79` | validated-main archive/build/install procedure |
| same | same | `runtime/public_mcp_oauth.py` / `e6adb536c4e729ea167cea3dc8c932d3d1b4773b` | separate OAuth boundary for that bridge |

The DevCoveer local checkout was dirty and therefore not used. Its current `main` was read remotely. The RKB local checkout was also dirty and behind the current remote `main`; it was left untouched. All source inspection below is pinned to the remote commits in this table.

## 1. DevCoveer host/runtime loading is a fixed bridge build, not a product plugin host

At the audited DevCoveer `main`:

- `runtime/public_mcp_server.py:create_app()` inserts the configured canonical bridge runtime directory into `sys.path`, loads the single file `codex-chatgpt-bridge.py` with `importlib.util.spec_from_file_location`, creates its module, executes it, and calls `bridge.build_server(history)`.
- The same file starts a separate loopback OAuth HTTP application on `127.0.0.1` (default port 7320). It is a DevCoveer bridge transport, not the RKB MCP app or an RKB extension point.
- `scripts/build-clean-host-runtime.py` builds that one bridge from its embedded historical source and deterministic repository-owned transformations/fragments. The installer archives a validated `origin/main` commit, runs that builder, performs MCP initialize/list-tools acceptance, and installs the resulting canonical runtime.
- The inspected DevCoveer `main` runtime tree and build path do not expose an entry-point group, package-discovery contract, dynamic product-module registry, or callback that installs handlers in a separately running RKB MCP server.

Relevant source:
- [public_mcp_server.py](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/45ad3a365d761ea81b154cb9a812774ec93b6ae9/runtime/public_mcp_server.py)
- [build-clean-host-runtime.py](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/45ad3a365d761ea81b154cb9a812774ec93b6ae9/scripts/build-clean-host-runtime.py)
- [install-current-canonical-runtime.sh](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/45ad3a365d761ea81b154cb9a812774ec93b6ae9/scripts/install-current-canonical-runtime.sh)

**Conclusion:** do not put Goal Memory handlers into the DevCoveer base bridge merely because it has a module loader. That loader is for its own fixed bridge artifact. It is not evidence that RKB can dynamically discover modules from another repository.

## 2. RKB has explicit typed composition seams, not a general registrar

### MCP application construction

In `src/regional_knowledge/server.py`:

- `build_server(...)` begins at line 526. It accepts a typed `TargetServiceStartup` for `kaggle_source` mode and rejects separately supplied backend or OAuth provider objects in that mode (approximately lines 526–566).
- The target startup owns the backend and OAuth provider. The builder derives them from that exact startup object and validates explicitly supplied issuer/resource values against the owned authority.
- Other integration receivers are explicit keyword dependencies: `projects_hub_receiver`, `import_activity_receiver`, `expert_evidence_receiver`, `expert_slack_ingress`, executor claim/result/recovery receivers and related typed objects. They are not discovered by scanning installed packages.
- The composition code binds these receivers only after type and identity checks. Examples include requiring the Projects Hub reader to be bound to the exact same backend, the import activity receiver to the current target importer, and the expert evidence receiver to the same backend, authority and control spool.

Relevant source ranges:
- [build_server signature and target ownership](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/server.py#L526-L570)
- [explicit typed receiver composition](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/server.py#L786-L835)

### Existing WSS route attachment

The existing WSS integration is deliberately inside the RKB server:

- If the owned backend has a worker queue (or the configured queue path is present), the builder imports the existing `BgeQueue`, `bge_broker.register_routes` and `bge_channel.channel_route`.
- It verifies that the backend and channel refer to the same queue owner.
- It registers the fixed worker routes and assigns the resulting route to the private attribute `mcp._bge_channel_route`.
- `RegionalKnowledgeMCPServer.streamable_http_app()` calls the parent MCP app builder and appends that one private BGE channel route when set. It does not expose a generic route/handler registration collection.
- `channel_route(queue, *, read_telemetry=None, before_stop=None)` currently exposes only its declared callbacks and returns the fixed `/bge-worker/channel` WebSocket route.
- `bge_broker.register_routes(mcp, queue)` registers a fixed set of worker endpoints (heartbeat, claim, complete, activation). It is not an API for arbitrary Goal Memory method names.

Relevant source:
- [streamable_http_app route attachment](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/server.py#L472-L507)
- [existing BgeQueue and channel composition](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/server.py#L758-L784)
- [channel_route factory](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/bge_channel.py#L96-L136)
- [channel route path](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/bge_channel.py#L749-L762)
- [fixed broker route registration](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/bge_broker.py)

### Distribution and startup

The current RKB `pyproject.toml`:

- builds only `src/regional_knowledge` into its wheel;
- exposes `regional-knowledge-mcp = regional_knowledge.server:main`;
- declares the MCP, Starlette, PostgreSQL client and WSS dependencies directly.

There is no declared Python entry-point group or package plugin discovery contract for external MCP handlers. `server.main()` composes the existing RKB target and typed receivers, builds the MCP server, then runs its existing HTTP/ASGI app on loopback port 8000 through `run_http_server`. The current deployment entrypoint is therefore the RKB package's own `regional_knowledge.server:main`, not the DevCoveer public bridge.

Relevant source:
- [RKB pyproject.toml](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/pyproject.toml)
- [RKB main composition and server start](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/src/regional_knowledge/server.py#L2049-L2171)

## 3. Authentication, configuration and ownership implications

The evidence-backed existing pattern is explicit object composition around the one configured target:

1. The target startup selects and owns the configured backend and OAuth provider.
2. Typed receivers receive those exact objects (or the relevant importer/spool/authority) through constructor arguments.
3. The builder rejects incompatible profiles or receiver objects that do not refer to the same owner.
4. MCP HTTP auth and the existing BGE worker bearer/generation protocol remain separate security boundaries with distinct responsibilities.

This source inventory describes how RKB itself composes its own target and typed receivers; it does not define Goal Memory's database or authorization owner. Goal Memory must own and configure its own PG backend, principals, grants and target identity. Its adapter may accept only narrowly typed Goal Memory operations and must reject arbitrary SQL/handler names. GM-0014 must choose Goal Memory's independent composition and decide whether any generic DevCoveer primitive exists outside the RKB product runtime. No RKB target backend/authority is passed into Goal Memory.

## 4. Tests found (not executed)

The current source contains focused tests relevant to the seam:

- `tests/test_server_contract.py` builds the actual MCP server and asserts the exact exposed tool surface, profile behavior, transport security and authentication configuration. Its current assertions do not establish an external plugin/module discovery contract.
- `tests/test_bge_broker.py` registers broker routes against a small registrar, then checks required bearer authentication, exact queue/space/revision payload behavior and rejection of an undeclared endpoint.
- The prior GM-0004 audit identified the BGE channel and shared-channel tests for ATTACH/READY, generation fencing, reconnect and lost-ACK replay. Those test sources were inspected in that audit, but not executed.

The donor working checkout is dirty and behind remote main, so these tests were not run in this window. These are source/test inventory references only, **not fresh PASS receipts**:
- [test_server_contract.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_server_contract.py)
- [test_bge_broker.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/0330455890973d446295d96180c8175ac4aa793f/tests/test_bge_broker.py)

## 5. Corrected decision input for GM-0014 (owner correction 2026-12-29)

The source audit establishes that RKB has private typed composition seams, not a general external registrar. The earlier recommendation below to attach Goal Memory to the RKB `build_server`/`TargetServiceStartup` path is **superseded and rejected** by the owner's explicit PostgreSQL ownership correction.

GM-0014 must select a deployable Goal Memory-owned runtime, transport and separate PG instance. RKB source remains a pattern reference for typed composition, attachment generations, result/ACK/release semantics and owner fencing; it is not the selected server, owner, transport, queue, worker or persistence substrate. Do not pass the RKB target backend/authority to Goal Memory and do not add Goal Memory product code, handlers, migrations or schema to RKB.

The candidate integration boundary to investigate is a generic DevCoveer/platform API that is independent of the RKB product runtime. The inspected DevCoveer bridge is a fixed bridge build/install path and did not reveal a general product plugin registrar. If no suitable generic contract exists, GM-0014 must choose the smallest Goal Memory-owned transport composition rather than relying on private RKB internals. Keep all Goal Memory-specific implementation in `goal-memory-mcp`.

Still rejected:
- arbitrary method names, arbitrary SQL or caller-selected routes;
- treating the fixed RKB `/bge-worker/channel`, private route attachment, BgeQueue or TargetRuntime as a generic platform API;
- placing Goal Memory schema/data/migrations/roles in RKB PostgreSQL or RKB repository;
- adding duplicate, unnecessary listeners/queues/workers inside Goal Memory without an observed need;
- modifying the DevCoveer administrative bridge or RKB product code without a separately verified generic contract and explicit scoped task.

GM-0014 remains OPEN until its independent Goal Memory-owned runtime/deployment and any genuine generic host seam are decided. GM-0005/0006/0007 are reference audits, not dependencies that authorize shared RKB runtime use.

## 6. Explicit UNKNOWNs and verification boundary

- No deployed RKB runtime/service SHA, current Kaggle kernel, attached Dataset/database generation, PostgreSQL grants, writer generation or live WSS reachability was inspected.
- No live MCP tool registration for Goal Memory was attempted.
- No PG read/write, FTS/BGE retrieval, restore, reconnect or production acceptance was performed.
- No DevCoveer/RKB donor tests were executed in this window.
- The audit establishes source-level composition facts only. It does not prove the DevCoveer2 host installation is currently active or the RKB source commit above is the running service.

**Task conclusion:** GM-0013 remains accepted as a bounded source audit: no general DevCoveer plugin/handler registrar was established in the inspected source, while RKB has explicit product-specific receiver injection points. The old proposal to use those RKB seams for Goal Memory is superseded by the 2026-12-29 owner correction: Goal Memory has its own PG/runtime and RKB is a technological model only. GM-0014 now investigates the independent Goal Memory topology and any separately verified generic DevCoveer API. The product goal remains incomplete.

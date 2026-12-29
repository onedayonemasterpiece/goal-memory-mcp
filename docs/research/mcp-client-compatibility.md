# MCP protocol and client compatibility

**Task:** GM-0535 / P0 research dependency review  
**Observed:** 2026-12-29  
**Repository source pin:** `main` at `61d2f9b7247b0dcebaef63986e341bb255fd95c8`  
**Scope:** ChatGPT web custom MCP apps, OpenCode remote MCP, Codex CLI/IDE/ChatGPT desktop host.  
**Evidence rule:** published capability documentation is not a client smoke test. All unexecuted external-client behavior and installed-client versions remain `UNKNOWN`.

## Executive conclusion

The current Goal Memory application is a **Streamable HTTP MCP server**, not a generic stdio server. Its Python dependency is pinned to `mcp==2.4.1`; its production entrypoint currently fails closed unless target-owned runtime adapters are injected; and its only registered tool is the read-only `goal.bootstrap`. The current tests prove local SDK composition and synthetic bearer-auth behavior, but do not prove that ChatGPT, OpenCode or Codex can reach a deployed Goal Memory endpoint or discover/call its live tool.

The three client families document viable Streamable HTTP connection paths:

- **ChatGPT web:** remote custom MCP through a plugin; Business and Enterprise/Edu workspaces only; the user/admin must install and test it manually. A public HTTPS endpoint or supported Secure MCP Tunnel is required. No local server is directly reachable from ChatGPT web.
- **OpenCode:** remote Streamable HTTP, OAuth by default or explicit headers; current docs say `protocol=auto` first probes MCP revision `2026-07-28`, then falls back to the legacy initialize handshake when unsupported. It transforms tool names for its model-facing namespace.
- **Codex CLI / IDE / ChatGPT desktop:** Streamable HTTP is supported with bearer token or OAuth (including CIMD/DCR); the clients share a Codex host configuration. The current published page does not specify the protocol revision negotiated by a particular Codex build.

No trustworthy registered host inventory exposed a running MCP endpoint or client runtime/version in this window. This does **not** prove the binaries are absent; it means their versions and external interoperability are not observed here. Therefore client-version claims and external smoke results stay UNKNOWN. The next real integration gate is already assigned to GM-0016 / GM-0516; the owner connection action remains GM-0509. No second transport, proxy, tunnel, OAuth server or compatibility shim is proposed by this analysis.

## 1. Source-pinned Goal Memory server baseline

The following observations are from canonical `main` at `61d2f9b7247b0dcebaef63986e341bb255fd95c8`, not from the dirty local task worktree:

| Source | Blob SHA | Observed contract |
|---|---|---|
| `pyproject.toml` | `0a3ae86725c618f1cebbd7b03f9732f092c278e7` | Python `>=3.11`; `mcp==2.4.1`; console entrypoint `goal-memory-mcp`. |
| `src/goal_memory_mcp/server.py` | `e44b012a3239c45a32ace60a695caed02b4fe0f0` | Builds the MCP app with `AuthSettings`, validates token resource, runs Streamable HTTP on loopback `127.0.0.1:8000`; raises `RuntimeAdaptersUnavailableError` when production adapters are not injected. |
| `src/goal_memory_mcp/runtime.py` | `0468698095d2ee5ffc23864b26e73461c5c6bc4b` | Static allowlist contains exactly `goal.bootstrap`; authenticated principal and database adapter are injected; readiness and liveness routes are separate. |
| `tests/test_mcp_server.py` | `1794ca428b6331be791a12df9950beb71b406c0b` | In-process SDK client test uses `mode="legacy"`; HTTP auth/readiness tests use Starlette TestClient and synthetic identity/database adapters. |

**What this proves:** an SDK-backed local server surface exists; a static read-only bootstrap tool is registered; the app composes Streamable HTTP; missing/invalid/expired/wrong-resource synthetic bearer tokens are denied in the tested HTTP path.

**What it does not prove:** an external client connection; a production token issuer or verifier; OAuth discovery/refresh; a public/tunnel endpoint; a live tool catalogue snapshot; target PostgreSQL; production readiness; or any real Goal Memory persistence. The entrypoint intentionally does not start with empty or untrusted adapters. The test fake labels returned records as `SYNTHETIC_TEST_FIXTURE`; no fixture is production evidence.

The pinned MCP Python SDK release `v2.4.1` was published 2026-12-21. Its release notes explicitly mention 2026-07-28 Streamable HTTP request decoding. The tagged Streamable HTTP server source implements the HTTP/SSE request path and version-dependent behavior; that is evidence about the SDK component, not a substitute for testing the composed Goal Memory app against a client. (See the exact release and tagged source under References.)

## 2. Client compatibility matrix

| Client surface | Documented transport / auth | Discovery, schema and result behavior | Protocol version | MVP classification and current evidence |
|---|---|---|---|---|
| **ChatGPT web custom MCP plugin** | Remote MCP via plugin. Endpoint must be public HTTPS or a supported Secure MCP Tunnel. Workspace custom MCP support is documented for Business and Enterprise/Edu; create/publish permissions differ by workspace role. Server auth is configured during plugin creation; OAuth refresh-token availability matters for durable sign-in. | User/admin reviews discovered tools and metadata during creation; an administrator can refresh the tool list. With dynamic tools enabled, each connection discovers its tools; otherwise a shared tool/input snapshot may become stale and require admin refresh. The app is selected in chat (for example via @mention) before trying a concrete use case. | **UNKNOWN from the current official ChatGPT web help page.** It does not identify a protocol revision or exact client build. | **Required owner-facing MVP surface.** Documentation confirms a supported route, but owner setup and live smoke are not done. Current product has no deployed endpoint. Manual connection and confirmation remain GM-0509 after staging. |
| **OpenCode remote MCP (v2 docs)** | Remote servers use Streamable HTTP and an absolute URL. OAuth is the default; explicit HTTP headers can be supplied, and OAuth can be disabled when another header credential is used. | Lists tools/prompts/resources/instructions. Tool names are normalized as `<server>_<tool>`; by default Code Mode groups them under `tools.<server>.<tool>`. For server name `goal-memory` and tool `goal.bootstrap`, the model-facing name becomes `goal-memory_goal_bootstrap`. Code Mode can be disabled to expose provider-native tool entries. | Current docs say `auto` probes `2026-07-28` with `server/discover` and falls back to legacy `initialize`; `legacy` speaks revisions up to `2025-11-25`; explicit `2026-07-28` requires that revision. | **Required engineering compatibility surface.** Official behavior is documented. Installed OpenCode version and a real call against Goal Memory are UNKNOWN; no local registered runtime was available to report a version. |
| **Codex CLI / IDE extension / ChatGPT desktop host** | Streamable HTTP supports bearer token and OAuth; OAuth includes CIMD/DCR. HTTP configuration accepts URL, bearer-token environment variable and headers. ChatGPT desktop, Codex CLI and IDE extension share the same Codex-host configuration. | CLI offers `codex mcp list`, `codex mcp login` and `/mcp`; IDE/desktop have MCP server settings and restart/auth flows. Codex consumes the MCP server `instructions` field as server-wide guidance; keep the first 512 characters self-contained. | **UNKNOWN from the current official Codex MCP connection page.** It documents supported transports/auth, not a protocol revision for each client build. | **Required engineering compatibility surface.** Exact Codex client build and live tool discovery/call are UNKNOWN; no client executable/runtime was registered in the inspected host inventory. |
| **STDIO-only local client path** | The Codex/OpenCode clients document STDIO, but the Goal Memory production entrypoint currently starts Streamable HTTP only. | A local-command config cannot be inferred to work merely because the client supports STDIO. | Not applicable to the current product entrypoint. | **Not an MVP path.** Do not add a second transport to claim generic client support. |

### Compatibility implications

1. **The required transport intersection is Streamable HTTP.** It is documented for all three client families and implemented by the current application entrypoint. The product binds to loopback today; remote ChatGPT requires a reachable public HTTPS/tunnel endpoint after a real deployment exists. Do not equate `127.0.0.1:8000` with a deployed ChatGPT endpoint.
2. **The protocol-version intersection is not fully proven.** OpenCode has an explicit modern/legacy negotiation rule. The SDK pin includes modern Streamable HTTP handling; the current project tests the in-process MCP client in legacy mode. ChatGPT-web and Codex public docs inspected here do not identify their precise negotiated revision. Avoid claiming all three clients use the same revision.
3. **Tool names and snapshots are observable integration risks.** Current `goal.bootstrap` contains a dot, which OpenCode normalizes in its model-facing name. ChatGPT may use a frozen/shared snapshot unless dynamic tools are enabled or an administrator refreshes it. Verify the actual exposed name and input schema in each host; do not infer them from the server source alone.
4. **Authentication still needs a real issuer boundary.** The server code configures a resource-server URL and SDK bearer middleware, then delegates trusted token verification and principal resolution to injected adapters. Codex supports bearer/OAuth; OpenCode defaults to OAuth and supports headers; ChatGPT documents configured auth and OAuth refresh-token requirements. The production verifier/resolver, issuer metadata and refresh flow have not been accepted here.
5. **Do not retry consequential tool calls based only on client transport uncertainty.** MCP tool calls can have executed before a response is lost. The current `goal.bootstrap` is read-only; future write tools must preserve the product's own idempotency/receipt contract independently of any client retry policy.

## 3. Reproducible external smoke set (not run)

These checks are the minimum client-side test recipe for GM-0016/GM-0516. They must be executed only against a staged Goal Memory endpoint with real owner-approved credentials. Do not use the synthetic unit-test token or database fake as a client acceptance target.

### Common assertions for every client

1. Connect to the exact staged MCP URL and record client product/version, OS, protocol revision if exposed, auth mode, endpoint, source SHA and UTC time. Secret values must not enter the receipt.
2. Confirm the host discovers exactly the current approved tool set (currently only `goal.bootstrap`) and shows its description and JSON input schema. Confirm no unapproved tool appears.
3. Call `goal.bootstrap` for one authorized, known Goal. Verify the returned Goal/source/revision and explicit UNKNOWN fields against an authoritative read. Use a second authorized identity/project-scope case to verify no cross-scope disclosure.
4. Verify missing/invalid/expired/wrong-resource credentials fail closed without database access. Verify a transient disconnect does not fabricate success; this read-only call may be repeated, but write operations in later milestones need idempotency receipts.
5. Capture raw/redacted initialize or modern-discovery request/response, `tools/list`, `tools/call`, HTTP status/headers and sanitized client logs. Record terminal PASS/FAIL/UNKNOWN and same-run output readback.

### ChatGPT web plugin

1. After GM-0516 supplies a reachable HTTPS/tunnel endpoint, an authorized workspace admin opens Plugins → Add custom MCP server, enters endpoint/auth, accepts the risk notice, creates the plugin and reviews its discovered tools.
2. Install/connect the plugin, start a new chat, select it using @, and ask a narrow read-only prompt that must call `goal.bootstrap` for a known authorized Goal.
3. Record plugin/server details, exposed tool name and schema, user prompt, tool invocation evidence, returned Goal/source IDs, errors and workspace/client evidence. Test tool refresh after a backward-compatible schema change only after a real approved release.
4. If OAuth is used, verify the authorization server advertises and issues refresh tokens (normally `offline_access`) and verify renewal after expiry; do not assume successful first login proves reconnect.

**Not run:** no staged endpoint, owner workspace connection, plugin install, external invocation or returned live Goal evidence was available in this window.

### OpenCode

1. With the staged endpoint, use `opencode mcp add goal-memory --url https://<staged-host>/mcp`, then `opencode mcp list` and `/mcps`. For a header-based bearer test, configure the bearer value from an environment variable; do not place secrets in the project config.
2. Leave `protocol` at `auto` for the first compatibility run. Capture the `server/discover` probe, protocol revision and whether legacy fallback occurred. If the endpoint is known to support only the classic handshake, repeat once with `protocol: "legacy"` as a separately identified run.
3. Confirm `goal.bootstrap` is visible as `goal-memory_goal_bootstrap` under the default Code Mode, or visible as the provider-native tool when `codemode: false`; call it with the known Goal and record returned source IDs.
4. Capture startup/catalog latency, tool-call latency, server name, normalized tool name, connection/auth state, protocol and sanitized logs.

**Not run:** installed OpenCode version, actual discovery handshake and live tool call are UNKNOWN.

### Codex CLI / IDE / ChatGPT desktop

1. Add the staged endpoint to the shared Codex host config (CLI/IDE/desktop share this configuration). The documented HTTP fields include `url` and `bearer_token_env_var`, or OAuth `auth`; keep credentials in environment variables or the approved OAuth store.
2. Inspect `codex mcp list` and `/mcp` (or the IDE/desktop MCP server panel), authenticate as required and confirm the server is connected.
3. Confirm `goal.bootstrap` and its input schema are visible, call the tool for a known Goal and compare the returned source/revision to the authoritative read.
4. Capture exact client version, configured transport/auth mode, protocol version if available, tool catalog, request/response and sanitized logs. Run the same invalid-token and scope-denial cases.

**Not run:** installed Codex CLI/IDE/desktop build, actual negotiated protocol and live tool call are UNKNOWN.

## 4. Decision and task disposition

- **Keep one server transport for MVP:** Streamable HTTP. This is the current implemented path and the common documented remote path. STDIO support in clients is not a reason to add another server transport.
- **No client-specific server tool names or compatibility adapter now.** OpenCode performs documented name normalization on the client side; host-side visibility must be checked in the real smoke.
- **No protocol pin or fallback setting is added to product code.** There is no observed failure in the current Goal Memory implementation that justifies a new flag or shim. Exercise OpenCode's default probe/fallback in the integration gate.
- **No new task is created.** The distinct outstanding outcomes already map to existing tasks:
  - GM-0016: required-client protocol/tool-discovery, auth, reconnect and integration/fault tests; explicitly permits client tests marked inaccessible/UNKNOWN.
  - GM-0516: exact deployed endpoint, authenticated Streamable HTTP tool discovery, liveness/readiness and sanitized diagnostics.
  - GM-0509: owner-only manual ChatGPT connection and confirmation of visible server/tools.
  These tasks remain OPEN; this research does not accept or substitute for their live evidence.
- GM-0535 is accepted for its bounded research output only. Exact installed ChatGPT workspace/client build, OpenCode build, Codex build and external tool-call receipts remain UNKNOWN. No provider, database, deployment or Goal Memory goal completion is claimed.
- Priority/continuity exception: GM-0541 remains the first P0 READY task. Its preloaded Launcher job `84717dba-41fa-4cad-b5e7-299e6c56f5ef` remains `needs_review`; the separate reconciliation job `5decd2cf-b6b7-4bf3-a9f5-98cd3776b504` returned `reconcile_evidence=unconfirmed` because its scan inspected only the 12 most recent open conversations. This window did not re-send or duplicate GM-0541. Resume that exact job/reconciliation before assigning another GM-0541 writer.

## 5. References

### Canonical project sources (all at main `61d2f9b7247b0dcebaef63986e341bb255fd95c8`)

- [Task register — GM-0535, GM-0016, GM-0509, GM-0516](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dcebaef63986e341bb255fd95c8/docs/IMPLEMENTATION_TASK_REGISTER.md)
- [Architecture §21.15 — client/protocol compatibility is an explicit research item](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dcebaef63986e341bb255fd95c8/docs/goal-memory-coordination-mcp-2026-12-27.md)
- [README — runtime, adapter boundary, entrypoint and evidence boundary](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dcebaef63986e341bb255fd95c8/README.md)
- [Pinned project SDK dependency](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dcebaef63986e341bb255fd95c8/pyproject.toml)
- [Server entrypoint](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dce01bbef63986e341bb255fd95c8/src/goal_memory_mcp/server.py)
- [Runtime and fixed tool registry](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dcebaef63986e341bb255fd95c8/src/goal_memory_mcp/runtime.py)
- [Synthetic SDK/HTTP server tests](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/61d2f9b7247b0dcebaef63986e341bb255fd95c8/tests/test_mcp_server.py)

### External primary sources inspected 2026-12-29

- [OpenAI Help Center — Connecting custom MCP servers in ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) (page stated “Updated: 13 days ago” when inspected): plan/workspace availability, HTTPS/Secure MCP Tunnel, tool discovery/refresh, OAuth refresh token, manual installation and test flow.
- [OpenCode MCP servers documentation](https://opencode.ai/docs/mcp-servers/): remote Streamable HTTP, auth, protocol negotiation, timeouts, shared connections, tool-name normalization and Code Mode.
- [OpenAI/Codex Learn — Model Context Protocol](https://learn.chatgpt.com/docs/extend/mcp): supported transports/auth, shared ChatGPT desktop/Codex host config, server instructions and manual connection flows.
- [MCP 2026-07-28 server tools specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): tool capabilities, `tools/list` pagination/catalog, `tools/call`, results and the lost-response retry warning.
- [MCP Python SDK v2.4.1 release](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1): released 2026-12-21; release note identifies modern 2026-07-28 Streamable HTTP decoding.
- [MCP Python SDK v2.4.1 Streamable HTTP server source](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/server/streamable_http.py): tagged transport implementation; version-dependent SSE/resumability behavior.

### Evidence levels

- **Source/doc verified:** canonical project source and primary vendor/spec pages cited above.
- **Local synthetic tests observed:** source tests and their explicit synthetic fixtures; no test command was run in this analysis-only task.
- **External client/provider tested:** none.
- **Target runtime / PG / deployment / owner connection:** UNKNOWN; follow GM-0016, GM-0516 and GM-0509.

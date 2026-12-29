# ChatGPT custom MCP connection prerequisites

**Task:** GM-0012 / r1 — manual ChatGPT connection feasibility
**Evidence date:** 2026-12-29
**Repository source checkpoint:** `main` at `2ab43c39c29df684f415a256f1c17f4132e14d50`
**Status boundary:** current ChatGPT requirements are documented; no Goal Memory server, target endpoint or ChatGPT connection has been deployed or verified.

## 1. Feasibility decision

OpenAI currently documents custom MCP server connections and full MCP support for **ChatGPT Business and Enterprise/Edu customers on the web**. It does not list personal Free, Go, Plus or Pro plans as eligible for this custom-server connection flow. A personal account on a non-listed plan is therefore not a documented route; the final owner action requires an eligible Business or Enterprise/Edu workspace and its permissions.

For Business, only workspace admins and owners can create and publish custom MCP server plugins. For Enterprise/Edu, admins and owners can create/test; an admin can grant selected members permission through RBAC, but only admins/owners can publish the app to the workspace.

The current Plugins flow adds a custom MCP server directly; Developer Mode does not need to be enabled first. The user must review and acknowledge the risk warning. Setup is documented for ChatGPT web, not mobile.

## 2. Required server and transport conditions

The accepted Goal Memory topology is one standalone, authenticated ASGI MCP application exposing standard MCP Streamable HTTP, with a separate Goal Memory-owned PostgreSQL instance reached over a private Unix socket. It does not use the RKB MCP/WSS route, RKB credentials or RKB database. A dedicated Goal Memory-owned Kaggle runtime is the selected target class, but the concrete kernel, provider route, public endpoint, auth identity and runtime capabilities remain unverified.

Before ChatGPT setup can pass:

1. **Reachable transport.** The server must be reachable through a public HTTPS MCP endpoint or an available Secure MCP Tunnel. A public endpoint uses Streamable HTTP, typically at `/mcp`. ChatGPT cannot connect directly to a local MCP process.
2. **Private tunnel constraints.** Secure MCP Tunnel runs `tunnel-client` inside the same trust boundary that can reach the private MCP server; it forwards requests over outbound HTTPS. It requires a `tunnel_id`, a runtime API key for the client and a reachable local MCP server. The tunnel must be associated with the intended ChatGPT workspace and Platform organization, with the appropriate tunnel permissions. It supports private MCP connections/testing but does not satisfy public plugin submission/distribution, which requires a stable public HTTPS MCP endpoint.
3. **MCP discovery.** Tool names, descriptions, JSON schemas and annotations must be present. Authentication discovery must work for tools that require an account. The endpoint must complete initialization and list-tools.
4. **Authentication and authorization.** Authentication must deliver a trusted principal to Goal Memory. The server derives `(issuer, subject)` from the authenticated connection and authorizes the resolved tenant/project/resource on each request. Caller-supplied principal IDs, owner flags, tenant IDs or role labels are not proof of authority.
5. **Application readiness.** HTTPS reachability alone is insufficient. Goal Memory must first pass its readiness contract: validated effective configuration and secret references; private PostgreSQL socket and expected database/writer generations; compatible extensions and contiguous migration frontier; usable least-privilege reader/writer roles and pools; canonical read/FTS structures; and completed startup/recovery.
6. **OAuth refresh, if OAuth/OIDC is selected.** The provider should issue refresh tokens. OpenAI documents requesting `offline_access` for OIDC and advertising it in discovery metadata (or the provider's equivalent). The Goal Memory identity provider, issuer, audience, session claims, authentication mechanism and refresh behavior are not yet selected or verified.

Do not turn this contract into a second listener, an RKB WSS attachment, a custom relay, another daemon or a second auth service. If the selected target cannot expose the standard MCP endpoint through a supported authenticated route, deployment is not ready; resolve the route in the existing target/deployment work.

## 3. Owner's manual ChatGPT setup

Perform this only after an eligible workspace, permissions and a verified deployed endpoint exist.

1. Open ChatGPT on the web in the intended Business or Enterprise/Edu workspace. Confirm that the workspace allows custom MCP connections and that the acting user has the creation permission described in §1.
2. Open **Plugins**, select the **+** button, then **Add custom MCP server**.
3. Enter a recognizable name and optional description.
4. Under **Connection**, enter the public HTTPS MCP URL including `/mcp`; or select **Tunnel** and choose an available Secure MCP Tunnel / enter its exact `tunnel_id`.
5. Configure the authentication method required by the server. Complete any OAuth authorization flow and confirm refresh-token behavior when OAuth/OIDC is used.
6. Review the risk warning and select **I understand and want to continue**.
7. Select **Create as a plugin** and inspect the discovered tools and metadata.
8. Install/select the resulting plugin in a new conversation. Type `@` in the prompt box and select it; run representative prompts and confirm that the expected tools, arguments and results are used. Test read and guarded write operations separately; ChatGPT may request confirmation for write/modify actions.
9. After a server tool/schema/authentication change, refresh the connection's metadata and rerun the affected tests. Confirm that the advertised tool list matches the deployed server. Workspace publication and access are a separate admin/owner action.

Exact labels and workspace policy may change as OpenAI updates ChatGPT. Follow the live UI and the current linked guidance rather than treating this document as a substitute for account/role verification.

## 4. Separate acceptance gates

| Gate | What it proves | Evidence required | Does not prove |
|---|---|---|---|
| Application readiness | Goal Memory can safely serve its domain contract | Sanitized readiness report with release, target, PG/database/writer generations, schema frontier and auth-configuration state | Public reachability or ChatGPT registration |
| Transport | A remote client can reach the actual target | Exact HTTPS `/mcp` or tunnel identity; MCP initialize and list-tools request/result from the deployed runtime | Authenticated project access or durable PG writes |
| Authentication/authorization | The trusted principal reaches Goal Memory and policy is enforced | Exact auth discovery/claims mapping plus authorized and denied tool-call evidence | ChatGPT has a saved connection |
| ChatGPT registration | The owner successfully adds and discovers the app | Owner-confirmed workspace/role, connection, discovered tool list and a new-chat tool invocation | Production persistence, restore or cross-window recovery |
| Product/live acceptance | The deployed app completes a real accepted operation | Exact MCP request/operation IDs, target/source pins, PG commit receipt and independent same-generation readback; restart/reconnect evidence for recovery gates | Any broader gate not explicitly exercised |

A documentation link, a successful local Inspector session, an HTTP status code, a provider run, a created plugin draft or a tool list by itself is not a connection or product acceptance receipt.

## 5. Current UNKNOWNs and task disposition

The following are not established by this research and must remain UNKNOWN until source/target receipts exist:

- the exact Goal Memory Kaggle owner/account, kernel/notebook, version and run;
- the actual public HTTPS MCP endpoint, ingress policy and `/mcp` reachability from the target;
- whether Secure MCP Tunnel can be operated from the selected target, with the required Platform organization/workspace association, tunnel permissions and credentials;
- the chosen auth mechanism, issuer/audience, refresh-token behavior and trusted principal mapping;
- the target deployment, application readiness, live MCP initialize/list-tools, ChatGPT registration and real PG-backed tool-call/readback.

These are already assigned to existing tasks: target/connection feasibility and endpoint details remain under GM-0012 and GM-0514–GM-0516 for deployment/endpoint/readiness; identity and authorization implementation remain under GM-0015/GM-0016/GM-0202/GM-0205/GM-0206/GM-0507; the owner's final manual connection remains GM-0509 (after prerequisites and endpoint exist). No new task is required by this finding, and no new service, tunnel, listener or identity store is proposed.

## 6. Sources and repository inputs

### OpenAI primary sources (accessed 2026-12-29)

- [Connecting custom MCP servers in ChatGPT — OpenAI Help Center](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt). Current plan/workspace eligibility, admin/RBAC permissions, direct Plugins setup, HTTPS/tunnel choice, authentication setup, risk confirmation, OAuth refresh/offline_access requirements and the web/mobile boundary.
- [Connect and test your plugin — OpenAI Developers](https://developers.openai.com/plugins/deploy/connect-chatgpt). Endpoint requirements (public HTTPS or Secure MCP Tunnel; Streamable HTTP, generally `/mcp`), tool metadata and auth discovery, initialization, tool testing and metadata refresh.
- [Secure MCP Tunnel — OpenAI Developers](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). Outbound tunnel-client model, prerequisites, Platform organization/workspace association and separation between private testing and public plugin distribution.
- [Add custom MCP server — OpenAI Developers](https://developers.openai.com/api/docs/guides/custom-mcp-server). Supported MCP protocols, authentication choices, dynamic/shared tool discovery and plugin installation/use.

### Accepted Goal Memory inputs on checkpoint `2ab43c39c29df684f415a256f1c17f4132e14d50`

- `docs/design/goal-memory-runtime-architecture.md` — SHA-256 `d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68`; standalone authenticated ASGI + Streamable HTTP topology, own PG, trusted principal derivation and target UNKNOWNs.
- `docs/design/mcp-bootstrap-contract.md` — SHA-256 `d5cd1e963a7fd70d6e13b92da68a624fad4a569028de3b11fa410df077785f71`; MCP bootstrap, trusted principal, tool discovery and explicit UNKNOWN semantics.
- `docs/design/security-model.md` — SHA-256 `c5b624a6898be0ff16642da99eded62851774b0bc54b56803d5631220e0c3c08`; issuer/subject identity and per-request authorization model.
- `docs/design/deployment-and-recovery.md` — SHA-256 `bf9b4231973b7e82a15d23da650ca6a609301102ef622f764f660a143f9a214c`; private PG, readiness, supported authenticated MCP route and live acceptance boundary.
- `AGENTS.md`, `docs/TASK_WINDOW_CONTRACT.md`, `docs/TASK_PACKET_TEMPLATE.md` and `docs/IMPLEMENTATION_TASK_REGISTER.md`; canonical execution and task-decomposition rules.

**No code test applies:** this is a source-grounded feasibility/prerequisite research artifact; it changes no executable code. Acceptance is the exact current primary-source review, separation of independent gates/UNKNOWNs, full file readback and matching digest. No OpenAI account or workspace was modified, no credentials were used, and no live Goal Memory or ChatGPT connection was attempted.

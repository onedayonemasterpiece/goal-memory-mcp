# Kaggle host-policy and ingress compatibility for Goal Memory MCP

**Task:** GM-0579 / r1 — bounded host-policy and serving-route analysis  
**Parent:** GM-0514 (deployment package)  
**Status:** accepted source analysis; no hosting permission, deployment, or live endpoint is established  
**Canonical source baseline:** `main` / `dfffa2a464a1c03c74f1d008e399238f0be73f77`  
**Observed:** 2026-12-31

## Executive finding

Kaggle must not currently be treated as an approved persistent host for the Goal Memory MCP/ASGI + PostgreSQL service. The official Kaggle Acceptable Use Policy expressly identifies resource use for **“server farming”** and **“activity unrelated to ML data science”** among prohibited uses. Goal Memory's proposed workload is a persistent application/API and database service, even though it also includes an ML indexing component. The public policy does not provide a specific exception or ruling for this exact private MCP/PG deployment.

This is a **high policy risk / unresolved permission**, not a legal determination that every private notebook process is prohibited. The safe engineering disposition is to withhold deployment and not assume that a tunnel or a continuously running notebook makes this use permitted. Obtain written Kaggle confirmation for the exact proposed use, or have the owner select a host whose terms explicitly permit a persistent authenticated application and private PostgreSQL service.

## Source evidence and limits

### 1. Acceptable Use Policy

The official [Kaggle Acceptable Use Policy](https://www.kaggle.com/aup) lists use of Kaggle resources for server farming and activity unrelated to ML data science under prohibited resource-abuse uses. This language is directly relevant to a service whose primary purpose is long-lived MCP/API availability, coordination state and PostgreSQL persistence.

What this confirms:
- Kaggle's published policy is not a general-purpose permission to host arbitrary persistent application services.
- The service-hosting use case needs an explicit compatibility decision; it cannot be inferred from the fact that a notebook can start a Python process.

What it does **not** establish:
- It does not contain a Goal Memory/MCP-specific ruling.
- It does not conclusively classify a private, owner-only MCP service, or a mixed workload that includes ML indexing.
- It does not tell us whether Kaggle would grant a written exception or approve a particular account/use.

Therefore the exact policy permission remains **UNKNOWN** pending an authoritative answer for the concrete use case.

### 2. Notebook execution and Jupyter Server

The official [Kaggle Notebooks documentation](https://www.kaggle.com/docs/notebooks) describes notebook workloads as remote computational sessions. Its current technical-specification section lists bounded execution windows (12 hours for CPU/GPU sessions and 9 hours for TPU sessions) and 20 GB of auto-saved `/kaggle/working` storage, with scratch space that is not saved outside the current session. It also labels Kaggle Jupyter Server integration **experimental** and documents connections from external notebook editors such as Colab and VS Code while a Kaggle session is active.

The reviewed documentation does not establish:
- a supported, general-purpose inbound HTTPS endpoint for an arbitrary ASGI application;
- a supported way for ChatGPT or another external MCP client to reach a notebook-hosted `/mcp` route;
- an always-on service or durable PostgreSQL process guarantee across notebook-session termination;
- a service-level availability, restart, backup or private-network contract for a hosted application.

Absence from the documentation is **not proof** that an ingress feature is technically impossible. It is, however, insufficient evidence to call that route supported or verified.

### 3. Existing Goal Memory contract cross-check

The accepted Goal Memory deployment contract, `docs/design/deployment-and-recovery.md` (GM-0109), specifies one dedicated owner-controlled Goal Memory runtime, a separate Goal Memory-owned PostgreSQL instance, a private Unix socket, stable database/writer generations, authenticated Streamable HTTP MCP access, and exact deployment/readiness/backup evidence. It explicitly requires a supported authenticated route and says not to bridge an unsupported route with an unverified public tunnel, second WSS listener, broker, daemon or relay.

The accepted ChatGPT connection feasibility research, `docs/research/chatgpt-connection-prerequisites.md` (GM-0012), covers the ChatGPT side of HTTPS Streamable HTTP and Secure MCP Tunnel requirements. It leaves the concrete Kaggle endpoint/tunnel and auth issuer UNKNOWN; it does not establish Kaggle as a permitted or supported service host.

## Compatibility assessment

| Dimension | Evidence state | Assessment |
|---|---|---|
| Kaggle resource-use policy | Official AUP lists server farming and non-ML-data-science activity as prohibited resource-abuse uses | **High risk; exact permission UNKNOWN** for this persistent MCP/PG use |
| Notebook process lifetime | Official docs describe bounded sessions, currently 12h CPU/GPU and 9h TPU | **Mismatch** with an assumed always-on service; restart/recovery behavior needs a supported owner path |
| Durable service storage | Docs distinguish auto-saved working storage from session-only scratch | **Insufficient** for PostgreSQL durability/backup claims |
| External MCP ingress | Docs describe notebook/Jupyter integrations, not a general arbitrary ASGI ingress contract | **UNKNOWN / unverified**, not a categorical technical denial |
| Authenticated MCP transport | ChatGPT connection contract requires a supported authenticated remote endpoint | **Not demonstrated** for the selected Kaggle target |
| Target ownership and authority | Prior bounded CLI inventory was limited to the authenticated `zigomaro` profile and did not identify a Goal Memory target | **UNKNOWN**; it is not evidence that no target exists elsewhere |

## Safe disposition and alternatives

1. **Do not deploy the persistent Goal Memory API/PG service on Kaggle yet.** No new kernel, Dataset, database, role, tunnel, listener or provider run is authorized by this analysis.
2. **Do not use a public tunnel, reverse proxy, WebSocket relay or background daemon as a workaround for missing ingress or policy permission.** Neither technical support nor permission for such a configuration was established.
3. The owner has two legitimate next paths:
   - Obtain written Kaggle confirmation that this exact private, persistent authenticated MCP + PostgreSQL workload is permitted, and separately verify the supported endpoint, session, storage and recovery contracts; or
   - Select a different owner-controlled host that explicitly supports a persistent authenticated ASGI HTTPS service and a private durable PostgreSQL instance. Revisit the single-runtime topology and deployment design before implementation if this changes the accepted architecture.
4. Kaggle may remain a candidate for bounded ML/data-science jobs only where those jobs independently comply with Kaggle policy. Moving only the BGE/indexing workload there would split the accepted runtime boundary and is **not** approved by this analysis; it would require an explicit architecture decision.
5. Continue unrelated local work in GM-0015, GM-0206 and the domain/runtime tasks. This hosting question blocks only the deployment/target path, not local adapters, migrations, tests or documentation.

## Task discovery and disposition

- This policy/hosting compatibility question was not present in the current task register or working-memory policy notes. GM-0012 owns ChatGPT-side connection prerequisites; GM-0109 owns the deployment/recovery contract; GM-0514–GM-0516 own package, staging and deployment. None records the Kaggle AUP conflict for a persistent application/database host.
- **GM-0579** is therefore a distinct bounded analysis task. It is accepted for its source-grounded finding only; it does not accept a replacement host, grant policy permission, or create an implementation task.
- **GM-0514** is marked `BLOCKED_OWNER` until the owner either obtains a written Kaggle policy/serving-route confirmation or selects another approved persistent host. GM-0515 and GM-0516 remain unstarted behind their existing dependencies.
- No new implementation child is created before the owner resolves the host-policy/authority choice. No new service, tunnel, scheduler, queue, database, registry or recovery controller is proposed.

## References

- Kaggle, [Acceptable Use Policy](https://www.kaggle.com/aup), accessed 2026-12-31.
- Kaggle, [Getting Started / Notebooks Documentation](https://www.kaggle.com/docs/notebooks), accessed 2026-12-31.
- Goal Memory, `docs/design/deployment-and-recovery.md`, accepted GM-0109 contract (canonical source read at the baseline above).
- Goal Memory, `docs/research/chatgpt-connection-prerequisites.md`, accepted GM-0012 research (current register pin: SHA-256 `ba17cf9727db10690b7b894a761caaf7234b8538aaf3d6c4b274f2ee6719cae6`).

**Verification boundary:** research/source analysis only. No live Kaggle target, policy exception, provider run, inbound HTTP endpoint, PostgreSQL, role/grant, backup, deployment or domain readback was exercised. No code test applies.

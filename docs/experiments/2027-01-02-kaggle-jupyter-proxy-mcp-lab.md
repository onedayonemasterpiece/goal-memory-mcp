# Kaggle Jupyter Proxy → local MCP — one-off feasibility lab

**Date:** 2027-01-02  
**Status:** PREPARED / BLOCKED BEFORE SESSION CREATION — the DevCoveer Kaggle CLI profile is authenticated and works for notebook operations, but the exposed CLI command surface has no interactive Jupyter-session create command. No Kaggle interactive session, proxy URL, listener or MCP request was created by this experiment. This is a tooling-boundary blocker, not a negative result for the Kaggle Jupyter Proxy route.  
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`, branch `main`  
**Scope:** one temporary, private, CPU-only Kaggle Jupyter Server session; test its native Jupyter Proxy path to a loopback-only MCP endpoint.  
**Explicitly separate from:** [direct IP/DNS experiment](./2027-01-02-kaggle-direct-ingress-dynamic-dns.md), [direct-IP ChatGPT CLI/WSS lab](./kaggle-direct-ip-chatgpt-cli-wss-lab-20270101.md), and [DevCoveer WSS bridge experiment](./2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md).

## 1. Owner intent and boundary

On 2027-01-02 the owner explicitly requested a live test of the Kaggle-provided Jupyter Proxy alternative after the direct public-IP investigation. This is a separate, bounded experiment. It does **not** rewrite the acceptance criteria or result of the direct-IP experiment, and it does not turn the DevCoveer WSS bridge into a direct data plane.

Candidate path:

```
ChatGPT / external MCP client
        |
        | HTTPS to Kaggle's session-scoped proxy URL
        v
Kaggle Jupyter Proxy (provider-managed; session URL contains a secret)
        |
        | Jupyter Server Proxy /proxy/8765
        v
127.0.0.1:8765 inside the same Kaggle interactive runtime
        |
        v
temporary Streamable HTTP MCP endpoint at /mcp
```

This route uses Kaggle's provider-managed HTTP/WebSocket proxy. It is **not** direct TCP to a Kaggle public IP and is not the requested direct-IP/DNS topology. It does not put DevCoveer in the application data path. A successful lab would prove only a session-scoped Kaggle Proxy → local MCP route, not a stable permanent endpoint, Kaggle AUP approval for persistent MCP/PG hosting, production authorization, or Goal Memory/PostgreSQL readiness.

No service account, production OAuth, persistent registration API, DNS mutation, DevCoveer application relay, RKB connection or production PG operation is part of this test.

## 2. Source-backed platform behavior

Kaggle's [Notebook documentation](https://www.kaggle.com/docs/notebooks) describes Kaggle Jupyter Server as an **experimental** feature. It says an active session is required and documents connection from external notebook editors such as Colab and VS Code using a session-specific URL. The Kaggle notebook editor's [Jupyter Server panel](https://www.kaggle.com/code/welcome) exposes a Start Session action and session URLs. Those URLs are credentials and must never be copied into a public log, source file, commit or final response.

The Kaggle image used by the earlier v7 notebook contained `jupyter-server-proxy` version `4.6.1`. Jupyter Server Proxy's documented local-app route is of the form `/proxy/{port}`; this is HTTP/WebSocket application proxying by the Jupyter Server, not raw TCP ingress to the container.

References:
- Kaggle: [Getting Started / Notebooks — Kaggle Jupyter Server](https://www.kaggle.com/docs/notebooks).
- Kaggle: [Notebook editor and Jupyter Server panel](https://www.kaggle.com/code/welcome).
- Jupyter Server Proxy: [documentation](https://jupyter-server-proxy.readthedocs.io/).

## 3. Correct DevCoveer → Kaggle operating path

The Kaggle account operation route is the project-routed DevCoveer CLI tool, not an ordinary project Python process and not the Kaggle MCP connector:

```text
tools.mcp__Codex_DevCoveer__kaggle_cli({
  project: "goal-memory-mcp",
  argv: ["kernels", "status", "zigomaro/<kernel-slug>"]
})
```

For this project the tool selects profile/user `zigomaro`. The current bounded live check on 2027-01-02 was:

| Field | Observation |
|---|---|
| Tool | DevCoveer direct Kaggle CLI |
| Profile / username | `zigomaro` |
| Executable | `/home/dev/.local/bin/kaggle` |
| Project / working directory | `goal-memory-mcp` / `/home/dev/projects/goal-memory-mcp` |
| Command | `kernels status zigomaro/gmlab-kaggle-ingress-20270102` |
| Exit code | `0` |
| Result | `KernelWorkerStatus.COMPLETE` |

This is the remembered and verified route for Kaggle CLI operations in this repository. Do not diagnose ordinary Python runner credential absence as a failure of this CLI profile.

## 4. Exact CLI capability check and blocker

The following read-only help commands were executed through the same project-routed DevCoveer Kaggle CLI:

- `kernels -h` lists `list, files, get, init, push, output, status, logs, update, delete, topics`.
- `kernels push -h` supports batch Save & Run All / Quick Save, path, timeout and accelerator options. It does not expose an interactive-session option.
- `config view` confirmed profile `zigomaro` and auth method `LEGACY_API_KEY`; the secret value was not emitted or copied.

**Updated finding (2027-01-02):** the installed/project-routed Kaggle CLI command set supports notebook/version push, status, logs and output retrieval, but its `kernels -h` surface does not expose interactive `CreateKernelSession` or return a Jupyter `jupyterUrl`. Further source inspection found that the **official Kaggle Python SDK does implement this operation**: `KernelsApiClient.create_kernel_session()` calls `kernels.KernelsApiService.CreateKernelSession`, using generated `ApiCreateKernelSessionRequest` with endpoint `/api/v1/kernels/create-session/{slug}`. Source: [Kaggle SDK service implementation](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/services/kernels_api_service.py) and [request type](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/types/kernels_api_service.py). Therefore the earlier "no API operation exists" interpretation is rejected; the precise blocker is that the **currently exposed DevCoveer CLI wrapper does not invoke the SDK operation**, and the existing Kaggle MCP tool is unauthenticated in its separate connector context. A batch kernel run is not interchangeable with an interactive Jupyter Server session.

Separate, unsuccessful auth-context checks are recorded only to prevent repetition:
- Kaggle MCP connector `create_notebook_session` returned `Unauthenticated`; this connector does not share the DevCoveer CLI profile.
- The regular DevCoveer project Python runner did not receive `KAGGLE_API_TOKEN` or `~/.kaggle/access_token`. Its unrelated `~/.kaggle/kaggle.json` returned HTTP 401 when tested directly. Do not alter that credential file, copy secrets from the CLI temp profile, or infer the CLI is unauthenticated.
- The DevCoveer CLI profile path shown by `config view` was temporary and absent after the CLI invocation completed. No attempt was made to extract credentials or bypass the CLI tool's isolation.

Therefore no interactive session could be started using the exposed direct CLI operations in this window. This does not show that the Jupyter Proxy itself fails.

## 5. Prepared but NOT EXECUTED harness

A disposable local operator harness was written to the dirty project checkout:

- Path: `ingress-probe-init/kaggle-jupyter-proxy-lab-20270102.py`
- SHA-256: `d350931e8decf17ff8aa7cb8715f43c5435f5b5d8e96ec4acb9f08c214ac0bf6`
- State: source-only; it was **not successfully executed** and created no notebook or session.

The current candidate expects a Kaggle API bearer token available to a normal Python process. That does not match the currently exposed DevCoveer CLI context (`LEGACY_API_KEY` profile isolated to the CLI invocation), so the harness is not yet runnable through the mandated execution path. Its attempted first execution stopped before any Kaggle API request or resource creation. Do not call it a passing test or use it to create a second credential system.

## 6. Required live test once session creation is available

Use only the existing `zigomaro` DevCoveer CLI profile or a supported DevCoveer direct operation that invokes the same Kaggle account's interactive-session API without exporting credentials. Do not use the Kaggle browser, scrape browser cookies, print the Jupyter token, or introduce a new service account.

1. Create a new private CPU-only lab notebook/session; record notebook slug, Kaggle session ID, UTC start and runtime incarnation. Keep the tokenized Jupyter URL in protected process memory only.
2. Confirm the session's Jupyter server answers `/api/status` and select the kernel belonging to that session.
3. Start the minimal MCP HTTP test server bound only to `127.0.0.1:8765`. It must not bind `0.0.0.0`.
4. Call `<session-proxy-base>/proxy/8765/healthz` from an external client using a fresh nonce and verify exact runtime nonce/incarnation. Record HTTP status, elapsed time, session ID and test timestamps; redact the URL.
5. Call `/mcp` through the same proxy route and verify MCP `initialize`, `tools/list`, and `tools/call ping` with exact caller/runtime nonce matching.
6. Transfer 1 MiB through a bounded diagnostic tool; compare byte count and SHA-256 at both ends, and record observed round-trip time / application throughput. This measurement is independent of limits in the existing WSS lab.
7. Stop the temporary interactive session through the same supported account operation and verify it is no longer active.

Acceptance is only the complete external HTTP + MCP roundtrip to the same live Kaggle session. A Jupyter status response, package presence, notebook batch completion or successful outgoing Kaggle request is not enough.

## 7. Current result and next exact action

**Classification: BLOCKED_BEFORE_SESSION_CREATION.** The current DevCoveer Kaggle CLI profile is confirmed working for supported CLI commands, and the official Kaggle SDK exposes `CreateKernelSession`, but no currently available DevCoveer operation invokes that SDK method with the existing `zigomaro` principal. No session-scoped Proxy URL was obtained, no local listener was started, and no external Proxy or MCP request was made. The Jupyter Proxy route itself remains **UNTESTED**, not failed.

Next exact action: expose a narrowly scoped operator call for the already-existing official SDK `CreateKernelSession` method through the current DevCoveer Kaggle control-plane surface, bound to the existing authenticated `zigomaro` profile, returning only the necessary session receipt and keeping the tokenized URL secret. No credential export, second auth store, service account, or permanent auth design is needed for this one-off proof. The current tool surface does not provide this call; implementing that control-plane addition requires explicit authorization. Once available, execute §6 and replace this blocked classification with the correlated HTTP/MCP receipt.

The existing direct-IP conclusion and the GM-0583 direct-only restriction remain scoped to that experiment; this separate owner-requested Jupyter Proxy lab does not retroactively alter their evidence or result. GM-0579's persistent-host/AUP decision remains unresolved.
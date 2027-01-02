# Kaggle interaction laboratory — minimize intermediary-server load

**Opened:** 2027-01-02  
**Status:** ACTIVE LAB NOTE — architecture comparison in progress; current evidence and untested routes are separated below.  
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`, default branch `main`  
**Primary objective:** minimize CPU, memory, network traffic, connection churn and operational responsibility on the intermediate DevCoveer server while retaining a reliable ChatGPT ↔ Kaggle ↔ Goal Memory path.  
**Not the objective:** reproduce RKB architecture, add infrastructure for its own sake, or optimize only for raw throughput while ignoring intermediary cost.

This file is the experiment index and cumulative measurement record. Keep the specific run evidence in the linked experiment reports; append new observations here rather than turning a hypothesis into a conclusion.

## 1. Decision criterion

The primary cost is work performed by DevCoveer **because of application data traffic**. Separate it from the unavoidable cost of launching/managing a Kaggle notebook and from work performed inside Kaggle or Goal Memory.

For each candidate, record:

1. **DevCoveer CPU:** CPU seconds per request and per MiB of application payload; distinguish idle/control-plane work from data-plane work.
2. **DevCoveer memory:** idle RSS, peak RSS, incremental RSS per in-flight MiB and buffer count; record concurrency.
3. **DevCoveer network:** RX and TX bytes separately, including framing/TLS where measurable. Do not confuse payload bytes with interface bytes.
4. **Copy/transform cost:** number of decode/encode, parse/serialize and buffer-copy stages; Base64 expansion; JSON/schema processing.
5. **Latency:** client-observed RTT, intermediary queue wait and intermediary processing time, separately from Kaggle execution / PostgreSQL / BGE time.
6. **Connection cost:** active connections, handshakes, reconnects, idle keepalive traffic and recovery time.
7. **Correctness:** request correlation, byte/hash integrity, duplicate handling, cancellation, delivery-unknown behavior and durable-write acknowledgement.

Primary normalized comparisons:

- `intermediary_cpu_seconds / delivered_payload_MiB`
- `intermediary_peak_RSS_delta / concurrent_inflight_MiB`
- `intermediary_RX_bytes` and `intermediary_TX_bytes` per delivered MiB
- p50/p95/p99 intermediary processing time and end-to-end RTT
- number of copies/serializations per message

Do not report one composite “load” number without retaining the individual metrics. A design may reduce CPU while increasing memory or network traffic.

## 2. Candidate topologies — owner constraints

Only two application-data routes are in scope:

### A. Direct ChatGPT → Kaggle Jupyter Proxy → local MCP

The local MCP server runs inside the same interactive Kaggle Jupyter Server runtime, bound to `127.0.0.1`. ChatGPT calls the session-scoped Kaggle Jupyter URL at `/proxy/<port>/mcp`. DevCoveer may create/save the notebook and start/inspect the session, but application request and response bytes must not pass through DevCoveer.

This is the preferred architecture because DevCoveer application-data CPU, RSS and RX/TX are zero. The remaining provider-side proxy hop is Kaggle's own Jupyter Server Proxy.

### B. Thin DevCoveer byte-preserving relay → Kaggle over one persistent WSS connection

Use only if route A fails at a demonstrated technical boundary. ChatGPT's existing MCP HTTP request reaches DevCoveer; DevCoveer forwards its request body unchanged over the already-open Kaggle-initiated WSS connection to the local MCP server inside Kaggle, then forwards the response bytes unchanged back to ChatGPT.

This is **not** the current `send_payload` tool and not the Base64 JSON bridge. The relay must not parse JSON-RPC, call MCP tools locally, decode/re-encode the body, store payloads, query PostgreSQL, run BGE or apply business logic. It handles only HTTP metadata, request correlation, transport flow control and byte forwarding.

Required implementation shape:
- ChatGPT request body → DevCoveer ASGI streaming reader → WSS binary chunks → Kaggle local HTTP/MCP endpoint.
- Kaggle response status/headers → small response metadata → WSS binary chunks → DevCoveer streaming HTTP response.
- A small binary header carries request ID, frame kind, sequence and final/error flags. The application body bytes remain unchanged; no Base64 and no JSON serialization of the body.
- One persistent WSS connection, bounded in-flight requests and bounded queues; apply backpressure instead of accumulating full payloads.
- Stream request and response bodies in bounded chunks (initial test size 64 KiB); do not buffer full bodies in DevCoveer.
- Keep transport receipt separate from durable Goal Memory commit receipt.

For a request body of (R) bytes and response body of (S) bytes, unavoidable DevCoveer data-plane traffic is approximately RX=(R+S), TX=(R+S), plus TLS/WebSocket/HTTP metadata. A one-way 1 MiB request therefore traverses about 1 MiB RX and 1 MiB TX at DevCoveer. The aim is to minimize CPU and memory overhead, not pretend the relay can avoid forwarding the bytes twice.

### Explicit exclusions

Do not consider third-party tunnel services, external relay providers or OpenAI-hosted tunnels. Do not select the old Base64 Lab bridge as a fallback architecture. The prior 2027-01-01 WSS test remains a correctness receipt only.

## 3. Evidence register — current state

| Candidate | Result | What is actually established | What is not established |
|---|---|---|---|
| Direct Kaggle public IP/DNS | **REJECTED for tested runtime/configuration** | No instance-assigned public ingress endpoint was found; tested egress candidates were not valid inbound targets; no DNS change was made. | This does not reject the separate Jupyter Proxy route. Permanent HTTPS/MCP URL is not operational. |
| Kaggle Jupyter Proxy → loopback MCP | **BLOCKED BEFORE SESSION CREATION; route NOT TESTED** | The project-routed DevCoveer Kaggle CLI works as user `zigomaro`; its `kernels` command surface exposes batch kernel/version operations, not interactive Jupyter-session creation. | No interactive session, session proxy URL, loopback listener, external HTTP request or MCP roundtrip exists. Do not call this a Proxy failure. |
| Persistent WSS worker / Lab MCP | **PASS — bounded delivery only** | One Kaggle batch worker maintained an outbound WSS connection; three ChatGPT MCP sends received matching worker ACKs and were independently corroborated by a worker receipt. | No throughput/load benchmark, no concurrent-client benchmark, no DevCoveer data-plane measurement, no production Goal Memory or PostgreSQL integration. |
| Opaque DevCoveer relay | **NOT TESTED** | It is a candidate design, not an observed implementation result. | No byte-transparent relay benchmark exists. |
| DevCoveer typed RPC dispatcher | **NOT TESTED** | It is a comparison candidate only. | No benchmark demonstrates that its additional processing is worthwhile. |

### 3.1 WSS delivery run — exact bounded baseline

Source report: [2027-01-01 ChatGPT-to-Kaggle WSS transport E2E](./2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md)

- Lab build: `4c2a094c1be1070adf41a4aaa2893536460cd54a`
- Kaggle notebook version: `5`
- Kaggle run ID: `kaggle-04efc20a64924caa9c2efb74a6859035`
- Runtime incarnation: `815cfbdd0871451fa213e2a97d54c98a`
- WSS connection generation: `2`
- Worker interval: `2027-01-01T20:53:51.956060Z`–`2027-01-01T20:55:47.527637Z`
- Messages ACKed: `3/3`; all reported `duplicate=false`.
- Raw payload sizes: `112 + 130 + 132 = 374 bytes`.
- Corresponding Base64 lengths: `152 + 176 + 176 = 504 bytes`.
- Base64-only increase: `130 bytes`, or **34.76%** over these raw payload bytes; JSON framing and WebSocket/TLS overhead are additional and were not recorded.
- Independent worker receipt SHA-256: `48981354ba34f9043fce9e44fbbd2fe95e620e15b152919fe9a66cbfcee3f177`.
- Downloaded receipt file SHA-256: `8bc3feeedb92739884e248782585027779ad225e58a6513a08d51e78281bd87f`.

This is a protocol/correctness proof with a tiny sample, not a performance result. There are no reliable p50/p95/p99 latency, CPU, RSS, concurrent throughput or per-MiB DevCoveer figures in this run.

### 3.2 Jupyter Proxy — latest CLI capability recheck

The following checks were executed through the project-routed DevCoveer Kaggle CLI in the 2027-01-02 lab window:

- Profile / username: `zigomaro`
- Executable: `/home/dev/.local/bin/kaggle`
- Project cwd: `/home/dev/projects/goal-memory-mcp`
- `kernels status zigomaro/gmlab-kaggle-ingress-20270102`: exit code `0`; result `KernelWorkerStatus.COMPLETE`.
- Root `kaggle -h`: top-level commands are `competitions, datasets, kernels, models, files, forums, benchmarks, config, auth, quota, search`; no `sessions` command.
- `kernels -h`: commands listed are `list, files, get, init, push, pull, output, status, logs, update, delete, topics`.
- `kernels push -h`: options are `--path`, `--timeout`, `--accelerator`, `--no-run`; no interactive Jupyter-session creation operation is exposed. The official SDK `CreateKernelSession` operation is separate.

The Kaggle MCP connector's separate `create_notebook_session` attempt previously returned `Unauthenticated`; it does not share the DevCoveer CLI profile. The ordinary Python runner's credential absence is also not a failure of the CLI profile. No credential extraction, browser-cookie reuse or auth workaround was attempted.

Current Lab runtime readback during this window: build SHA `4c5773d6ea48c60bc2fb92c50f9770b91e0d77ee`; `kaggle_worker_connected=false`, `worker_connection_generation=null`, `pending_acknowledgements=0`, `last_sequence=0`, `max_payload_bytes=8192`, `payload_storage=memory_only`, `delivery_unknown=false`, `production_goal_memory_connected=false`, `postgres_connected=false`, `rkb_connected=false`. This is a later/current Lab build than the E2E run's recorded build SHA `4c2a094c1be1070adf41a4aaa2893536460cd54a`; do not conflate their versions. There is no attached worker to benchmark in the present Lab state.

Fresh live recheck at `2027-01-02T01:42:57Z`:
- `goal-memory-mcp-lab.service`: `active/running` on DevCoveer.
- `lab_info` build `4c5773d6ea48c60bc2fb92c50f9770b91e0d77ee`: worker `false`, connection generation `null`, pending ACKs `0`, last sequence `0`, max payload `8192`.
- Kaggle worker `zigomaro/goal-memory-mcp-lab-kaggle-wss-worker-20270101`: `KernelWorkerStatus.CANCEL_ACKNOWLEDGED`.
Thus the existing Base64 Lab worker path is currently detached and is not an available live transport to benchmark.


### 3.3 DevCoveer host baseline and observability gap

Host probes were sampled on 2027-01-02 at `2027-01-02T01:03:01.213819Z` (host `DevCoveer2`):

| Metric | Observation |
|---|---:|
| OS / kernel | Ubuntu 26.04 LTS / Linux 7.0.0-28-generic, x86_64 |
| RAM total | 3,562,369,024 bytes |
| RAM available | 1,765,597,184 bytes |
| Swap total | 4,294,963,200 bytes |
| Swap free | 1,664,466,944 bytes |
| Load average (1 / 5 / 15 min) | 8.34 / 8.69 / 8.11 |
| Host uptime at sample | 222,019 seconds |

These are **whole-host** readings. They are not a process-level measurement of DevCoveer and are not an idle baseline: other host work contributes to them. They must not be used as evidence that one candidate topology consumed a given amount of CPU or RAM.

The Direct Ops `host_probe.inventory` still returns empty registered `services/logs/roots/health/runtimes` lists, and targeted `service` / `process_tree` checks remain denied with `target_denied: service is not registered`. However, a separate systemd-backed `service_list` probe successfully identified `goal-memory-mcp-lab.service` as `loaded / active / running` at `2027-01-02T01:16:26.735906Z`. The socket probe independently showed `127.0.0.1:7321` listening. A journal read of this unit exposed systemd cgroup lifetime summaries (see §3.3.1 below), so service-level accumulated CPU and peak memory are **available at unit stop**, even though per-request attribution and live per-PID sampling remain unavailable.

Do not add a new monitoring service just to fill this gap. Use the existing systemd journal/cgroup summaries for lifetime resource evidence; continue to mark per-request CPU, RX/TX bytes and p50/p95/p99 relay-stage timings as `UNKNOWN` until the existing interface can measure them.

Detailed preparation and the exact six-step live acceptance protocol are in [the Jupyter Proxy lab report](./2027-01-02-kaggle-jupyter-proxy-mcp-lab.md).

### 3.3.1 Corrected DevCoveer data-plane attribution and cgroup receipt

The successful version-5 WSS send interval (`2027-01-01T20:53:51.956060Z`–`2027-01-01T20:55:47.527637Z`) fell inside the exact lifetime of the DevCoveer2 process `python[2514157]` running under user unit `goal-memory-mcp-lab.service`:

| Evidence | Observed value |
|---|---:|
| Unit process start | `2027-01-01T20:30:02Z` |
| Unit stop / cgroup accounting | `2027-01-01T21:27:23Z` |
| Elapsed process lifetime | 3,443.484 s |
| systemd cgroup CPU consumed | 11.627 s |
| Mean CPU over the whole lifetime | 0.3377% of one logical core |
| systemd cgroup memory peak | 76.1 MiB |
| systemd cgroup swap peak | 56.5 MiB |
| Payloads sent by ChatGPT during this lifetime | 3 |
| Raw payload bytes | 374 |
| Base64 bytes carried in those payload strings | 504 |
| Base64 expansion over raw payload | 34.76% |

**Interpretation:** DevCoveer data-plane use is confirmed. The 11.627 CPU seconds and memory/swap peaks are unit-wide lifetime totals, including startup, idle time, WSS connections, MCP calls, failed/probe calls and the successful send interval. They are **not** the incremental cost of those three payloads, and the 0.3377% average must not be presented as a per-request figure. The same systemd receipt does not expose network RX/TX by service or message. No per-request latency/CPU, byte-level network counters, or p50/p95/p99 were captured. The WSS test's 374 raw bytes are too small to infer throughput.

Current live check at `2027-01-02T01:16:26Z`:
- `goal-memory-mcp-lab.service`: active/running.
- listener: `127.0.0.1:7321`.
- `lab_info` build `4c5773d6ea48c60bc2fb92c50f9770b91e0d77ee`: `kaggle_worker_connected=false`, generation `null`, pending acknowledgements `0`, last sequence `0`, max payload `8192` bytes, production Goal Memory/PostgreSQL `false`.
- The worker is currently detached, so the existing MCP send tool cannot presently be used for a live WSS throughput run.
- A fresh project-routed `kaggle kernels status zigomaro/goal-memory-mcp-lab-kaggle-wss-worker-20270101` check returned `KernelWorkerStatus.CANCEL_ACKNOWLEDGED`; this is not an active worker.
- The separate ingress-preparation notebook `zigomaro/gmlab-kaggle-ingress-20270102` returned `KernelWorkerStatus.COMPLETE`; it is a completed batch notebook, not an interactive Jupyter Server session.

Source: [the original WSS E2E report](./2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md), [Lab server source](https://github.com/onedayonemasterpiece/goal-memory-mcp/blob/main/src/goal_memory_mcp/lab_server.py), and the systemd user-unit journal sampled on DevCoveer2 at `2027-01-02T01:12:58.664984Z` (journal read completed, 500-line cap not reached; the relevant stop receipt is preserved above).

### 3.4 Kaggle-native Jupyter Proxy — direct route

Kaggle's documentation confirms an experimental, session-scoped Jupyter Server, with a session URL used by external editors. The generic Jupyter Server Proxy extension provides the arbitrary local-port route `<notebook-base>/proxy/<port>`, removes the prefix before forwarding to the local server, and supports all ports listening on localhost. A prior Kaggle runtime readback observed `jupyter-server-proxy 4.6.1`; installation/enablement must be rechecked inside the eventual interactive session.

The current candidate URL shape is:

```
<session-scoped Kaggle Jupyter URL>/proxy/8765/mcp
```

The tokenized session URL is a secret. Do not print it, put it in a report, commit it or write it to notebook output.

#### 3.4.1 The actual session-creation blocker

The official Kaggle Python SDK implements `KernelsApiClient.create_kernel_session()`, which calls `kernels.KernelsApiService.CreateKernelSession` using an `ApiCreateKernelSessionRequest` with an existing full notebook slug. Its endpoint is `/api/v1/kernels/create-session/{slug}`.

The authenticated DevCoveer Kaggle CLI profile works for normal notebook operations, but its CLI surface does **not** expose this operation:
- Root `kaggle -h` lists `competitions, datasets, kernels, models, files, forums, benchmarks, config, auth, quota, search`; there is no `sessions` command.
- `kernels -h` lists `list, files, get, init, push, pull, output, status, logs, update, delete, topics`; there is no interactive-session command.
- `kernels push --no-run` maps to `KernelExecutionType.QUICK_SAVE`.
- Ordinary `kernels push` leaves the execution type unspecified, which the official CLI source documents as Save & Run; it does not request `INTER_ACTIVE`.
- `CreateKernelSession` is a distinct SDK method, not a hidden `kernels push` flag.

Therefore the route is blocked at one narrow control-plane call: expose the official SDK `CreateKernelSession` through the same authenticated `zigomaro` DevCoveer Kaggle CLI principal without exporting its credential. This is session control only; DevCoveer would still be absent from the application data plane. Do not use the separately unauthenticated Kaggle MCP connector as a substitute for the DevCoveer profile.

The session must be created for an already-saved private notebook slug. Suggested bounded workflow: create/update a minimal private notebook with `kernels push --no-run`, then invoke `CreateKernelSession` for that slug, capture the session receipt privately, and use the Jupyter HTTP/WebSocket API (not the Kaggle browser) to start the loopback MCP process and probe it.

Sources: [Kaggle SDK CreateKernelSession implementation](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/services/kernels_api_service.py), [generated request type](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/types/kernels_api_service.py), [Kaggle CLI kernels_push implementation](https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py), [Kaggle CLI --no-run test](https://github.com/Kaggle/kaggle-cli/blob/main/tests/unit/test_kernels_push_no_run.py).

#### 3.4.2 Jupyter Proxy ↔ MCP Streamable HTTP compatibility

Source inspection of the current upstream Jupyter Server Proxy implementation shows:
- `ProxyHandler` supports HTTP and WebSocket forwarding. Its WebSocket mixin handles Upgrade requests; ordinary HTTP requests are forwarded to the local host/port.
- The route rewrites `/proxy/<port>/mcp` to `/mcp` at the local process.
- `proxy_request_headers()` copies the incoming HTTP headers to the local request (then removes hop-by-hop headers), so MCP `Accept`, `Content-Type` and protocol metadata headers are preserved.
- It handles the exact `Accept: text/event-stream` value through progressive response flushing, but uses buffered response handling for other Accept header values. MCP Streamable HTTP clients normally advertise both `application/json` and `text/event-stream`; that combined header does not take the exact-string progressive branch.
- The Goal Memory Lab MCP app already uses `json_response=True` and `stateless_http=True`. For the direct proxy test, retain JSON responses to avoid a long-lived SSE response being buffered by this proxy implementation. Test a normal MCP initialize + tools/list + ping/tool call through HTTP POST; do not infer success from `/healthz` alone.
- The proxy handler currently reads `self.request.body` and buffers the normal HTTP response in its `AsyncHTTPClient` path. That memory cost is inside the Kaggle/Jupyter side, not DevCoveer. With the expected Memory/Task payload sizes this is a valid direct-path candidate, but large streaming payloads still require a dedicated measurement.

This is a good protocol fit for ordinary JSON request/response traffic, but the final external request through Kaggle's live session URL is still required. If a real workload needs SSE streaming, separately test that exact response mode through the proxy; do not claim SSE streaming from the JSON-mode test.

Sources: [Kaggle Jupyter Server docs](https://www.kaggle.com/docs/notebooks), [Jupyter Server Proxy arbitrary-port routing](https://jupyter-server-proxy.readthedocs.io/en/latest/arbitrary-ports-hosts.html), [Jupyter Server Proxy handler implementation](https://github.com/jupyterhub/jupyter-server-proxy/blob/b6ebc256e03df70bc426dd06bafac5b893b56e7a/jupyter_server_proxy/handlers.py), [WebSocket handler mixin](https://github.com/jupyterhub/jupyter-server-proxy/blob/b6ebc256e03df70bc426dd06bafac5b893b56e7a/jupyter_server_proxy/websocket.py), [MCP Streamable HTTP specification](https://modelcontextprotocol.org/specification/2026-07-28/basic/transports/streamable-http).

### 3.5 Thin DevCoveer relay — fallback only

The existing Lab implementation is not the fallback design. Source review of `src/goal_memory_mcp/lab_server.py` shows why a simple Base64 removal would still be insufficient:
- `send_payload` receives a Base64 string through MCP tool arguments.
- DevCoveer decodes it to raw bytes, hashes it, Base64-encodes it again, builds a JSON WSS object and uses `send_json`.
- The HTTP `RequestGuard` reads the whole incoming request body into an in-memory list before dispatch.
- The worker bridge accepts a bounded payload as one complete byte string; it is not an end-to-end streamed HTTP proxy.

A proper fallback therefore replaces the Lab tool-call path with one streaming ASGI reverse-proxy endpoint and a binary WSS stream protocol. Do not keep the current `send_payload` interface and just rename `payload_b64` to `payload`. Do not parse/re-serialize JSON-RPC at DevCoveer. The local MCP server in Kaggle handles the JSON-RPC body.

Exact source locations in the audited Lab server blob `c8c7249f8ee5311b0fa9ecaf4d0b1e7d529c6a74`: Base64 WSS frame construction around lines 303–311; complete-body buffering in `RequestGuard` around lines 545–605; JSON/stateless MCP app construction around line 621. This is an implementation-level reason the old path cannot meet the relay requirement by a small field rename.

Bound memory to approximately `in_flight_requests × chunk_size × directional_buffers`, not full payload size. A first lab target can use 64 KiB chunks, a small fixed number of in-flight requests and a one-message flow-control window per request; the actual concurrency and queue depth must be measured, not guessed. The ASGI layer must stream `Request.stream()` into WSS and stream worker response chunks back to the client, so it must not use the current whole-body `RequestGuard` for that route.

Correctness conditions: preserve raw request body bytes, HTTP status, Content-Type and essential MCP headers; propagate client disconnect as cancellation; correlate responses with small request IDs; cap in-flight bytes; and report unknown delivery distinctly. PostgreSQL commit receipts remain the responsibility of Goal Memory inside Kaggle.

### 3.6 Current decision state — only the two allowed routes

| Route | DevCoveer carries application payload? | Expected cost on DevCoveer | Current state |
|---|---|---|---|
| Kaggle Jupyter Proxy → local MCP | No | Zero application CPU/RSS/RX/TX | Preferred; technical proxy fit source-inspected; blocked before interactive session creation |
| Thin DevCoveer byte-preserving relay → Kaggle WSS | Yes | HTTP/TLS + WSS framing/copying only; bounded chunk memory; no Base64 or JSON-RPC parsing | Fallback design specified; not implemented or benchmarked |
| Existing Base64 Lab `send_payload` | Yes | Extra Base64 encode/decode, JSON serialization, whole-body buffering | Historical correctness test only; explicitly not an eligible architecture |

## 4. Measurement protocol for the next runs

Every candidate run must use the same payload corpus, sizes, concurrency and duration. Do not compare a direct single-message test with a relayed concurrent stream.

### Payload matrix

Use deterministic generated UTF-8/JSON payloads with known byte lengths and SHA-256. Include both short control messages and larger text bodies:

| Class | Payload sizes | Pattern |
|---|---:|---|
| Small | 1 KiB, 4 KiB, 8 KiB | one request and repeated requests |
| Medium | 32 KiB, 64 KiB, 256 KiB | only after the transport's current cap is explicitly raised for the disposable lab |
| Large | 1 MiB, 2 MiB | streaming/chunked transfer candidate; not a single unbounded JSON frame |
| Concurrency | 1, 4, 8 in-flight | same payload size across topology comparisons |

Do not treat the Lab's current 8 KiB payload cap as a Goal Memory production requirement. Do not raise it silently: first preserve the existing bounded correctness proof, then make any benchmark-specific harness/cap explicit in a separate run.

### Per-run record

Record:
- run ID, notebook slug/version, Kaggle execution/session ID, runtime incarnation and worker connection generation;
- topology and exact code/build SHA at both ends;
- payload count, raw bytes, wire bytes and SHA-256 per payload;
- request/ACK sequence, duplicates, unknown deliveries and retries;
- DevCoveer host CPU/RSS/network before, during and after the run;
- intermediary RX/TX, buffer/queue high-water marks and active sockets;
- per-stage timing: client RTT, relay wait/processing, Kaggle receipt and durable Goal Memory commit separately;
- p50/p95/p99 only with a declared sample count; retain individual samples and failures;
- teardown/readback receipt and final resource state.

Use a short idle baseline and a matching post-run window. Prefer existing DevCoveer host/service/resource probes and existing logs; do not install a new monitoring stack or introduce another metrics service merely for this experiment. Do not log payload contents, authentication headers, Jupyter session URLs or tokens.

### Fair comparison sequence

Compare only the direct Kaggle Jupyter Proxy and the transparent DevCoveer relay. Use the same MCP server build, deterministic JSON payload corpus, request/response sizes, concurrency and duration.

1. Direct route: ChatGPT → Kaggle session Proxy → local MCP. DevCoveer is used only to prepare/launch the session and collect sanitized receipts.
2. Fallback route: ChatGPT → DevCoveer HTTP ingress → byte-preserving WSS relay → same local MCP handler. Payload bytes must be unchanged at each hop.
3. For each route, take an idle baseline, then sizes 1 KiB, 4 KiB, 16 KiB, 64 KiB, 256 KiB and 1 MiB, at concurrency 1, 4 and 8. Use bounded chunks for larger bodies. Run at least 100 request samples for latency percentiles and retain the individual observations; use a declared repeat count for bulk throughput runs.
4. Record request and response bytes, raw SHA-256 at client and Kaggle, end-to-end RTT, Kaggle handler time, DevCoveer relay time, DevCoveer CPU seconds, peak/incremental RSS, RX/TX bytes, open connections, in-flight high-water mark, queue wait and retries. Do not log payload contents or session secrets.

Never benchmark the old Base64 Lab bridge as a competing solution. It has already demonstrated basic delivery correctness; that is enough to preserve its historical role.
## 5. Current design direction

1. Direct Kaggle Jupyter Proxy is the target architecture. DevCoveer may initiate a private interactive Kaggle session through the existing authenticated control-plane identity, but must not carry application payloads.
2. If the route fails after a real external MCP POST, use one transparent DevCoveer relay over one persistent Kaggle-initiated WSS connection. Preserve request/response body bytes and stream in bounded chunks.
3. No Base64 bridge, MCP tool-call wrapping, business-aware dispatcher, data mirror, new tunnel provider, separate queue service or permanent registration service is part of the target.
4. The fallback relay is not allowed to perform Memory/Task logic, authorization decisions based on caller-supplied actor fields, PostgreSQL operations or BGE work. It only forwards transport bytes and small trusted transport metadata.
5. The final architecture decision depends on live comparison, but DevCoveer application-data load is structurally zero for the direct route and bounded to HTTP/WSS forwarding for the fallback.

## 6. Next executable checkpoints

- **Jupyter Proxy:** obtain an interactive Kaggle session through a supported account operation, then test external `/api/status`, a loopback-only health nonce and MCP `initialize` / `tools/list` / `tools/call ping` through the same session-scoped proxy. Current exposed Kaggle CLI cannot create the session; preserve this as a tooling-surface blocker, not a route failure.
- **Opaque relay:** use the exi## 6. Next executable checkpoints

- **Unblock the direct Jupyter Proxy test:** expose the official Kaggle SDK `CreateKernelSession` operation through the existing project-routed DevCoveer Kaggle CLI identity, returning only a private session receipt and keeping the tokenized URL out of output/logs. This is the one missing session-control capability; do not add application-data relay or a second auth store.
- **Run the direct proof:** create a private minimal notebook version using the existing `kernels push --no-run` operation; create its interactive session with `CreateKernelSession`; obtain the session-scoped Jupyter URL privately; verify `jupyter-server-proxy` is installed/enabled; start a loopback MCP server on `127.0.0.1:8765`; call `/proxy/8765/healthz` and then the actual `/proxy/8765/mcp` route with initialize, tools/list and ping/tool call. Keep server JSON response mode for the first test.
- **If direct fails:** only then implement the thin byte-preserving relay described in §3.5. Reuse the current persistent Kaggle WSS connection concept but replace the MCP `send_payload` tool path, Base64 processing and full-body buffering. Benchmark before setting the final concurrency, buffer or size limits.
- Do not change DNS, create a public IP ingress target, use the Kaggle browser, or stop unrelated Kaggle kernels. Preserve the existing dirty workspace and all untracked files.

## 7. Source and related reports

- [Kaggle direct-ingress / dynamic DNS experiment](./2027-01-02-kaggle-direct-ingress-dynamic-dns.md) — rejected public-IP/DNS path; separate from Jupyter Proxy.
- [Kaggle Jupyter Proxy → local MCP lab](./2027-01-02-kaggle-jupyter-proxy-mcp-lab.md) — session-creation blocker and live-test harness.
- [ChatGPT-to-Kaggle WSS transport E2E report](./2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md) — historical 3-message Base64 correctness receipt; not a target design.
- [Kaggle official SDK session operation](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/services/kernels_api_service.py).
- [Jupyter Server Proxy implementation](https://github.com/jupyterhub/jupyter-server-proxy/tree/b6ebc256e03df70bc426dd06bafac5b893b56e7a).

**Evidence discipline:** every new run must name the route, run/session, exact code/build SHA, sample count and observation time. Use `PASS`, `FAIL`, `BLOCKED_BEFORE_SETUP`, `NOT_TESTED` and `UNKNOWN` precisely. An absent test is not a negative route result.

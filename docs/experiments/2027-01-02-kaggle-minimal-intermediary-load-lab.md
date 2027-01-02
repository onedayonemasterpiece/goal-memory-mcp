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

## 2. Candidate topologies

### A. ChatGPT → Kaggle directly (provider-managed ingress)

The application request goes directly from the MCP client to the Kaggle runtime. DevCoveer is absent from the application data plane. It may still be used out-of-band to publish a notebook, inspect status and retrieve diagnostic artifacts.

**Expected DevCoveer application-data cost:** zero.  
**Evidence status:** direct public-IP ingress was rejected for the tested runtime configuration; Kaggle Jupyter Proxy is a separate route and remains untested end-to-end.

Two ingress mechanisms must not be conflated:

- **Direct public IP/DNS:** requires a real inbound-reachable address and HTTPS/MCP listener. An observed egress/NAT IP is not an ingress address.
- **Kaggle Jupyter Proxy:** provider-managed, session-scoped HTTP/WebSocket proxy to a loopback listener. This can avoid DevCoveer carrying application payloads, but requires a live interactive Jupyter session and a valid session proxy URL.

### B. ChatGPT → DevCoveer → Kaggle persistent WSS worker

Kaggle initiates an outbound persistent WSS connection; ChatGPT reaches the MCP service on DevCoveer; DevCoveer forwards requests and responses across the worker channel.

This path necessarily places application bytes on DevCoveer. The optimization target is to make the relay as close to a bounded, byte-transparent transport as correctness and the trust boundary allow.

Candidate relay responsibilities only:

- accept the authenticated client connection;
- forward already-framed messages without Base64 decode/re-encode or business-payload reserialization;
- correlate/carry opaque request IDs if needed for transport delivery;
- bound queued and in-flight bytes, apply backpressure;
- propagate cancellation/disconnect and reconnect state;
- expose transport delivery/unknown status without claiming database commit.

Memory/Task schema validation, authorization decisions, PostgreSQL operations, BGE work and durable receipts belong at Goal Memory, not in the relay. The relay must not trust a caller-supplied actor identity as authorization.

### C. DevCoveer typed RPC dispatcher → Kaggle

This can provide stronger transport-level routing and protocol enforcement, but it does more work in the intermediary than an opaque relay. It is not the default recommendation for this lab. Include it only as a comparison candidate if measurements or a concrete security/reliability requirement show that opaque forwarding is insufficient.

### D. Current Base64 payload bridge

The existing Goal Memory Lab `send_payload` is a bounded test instrument, not a production transport design. It receives Base64 in an MCP JSON request, decodes it, hashes/re-encodes it into a WSS JSON frame, and the worker decodes it. This adds an avoidable conversion and JSON-envelope path for ordinary UTF-8/JSON payloads.

**Corrected attribution (2027-01-02; supersedes the earlier paragraph):** Lab MCP was hosted on **DevCoveer2**, as the user systemd unit `goal-memory-mcp-lab.service`, listening on `127.0.0.1:7321`. The MCP calls made by ChatGPT terminated at that DevCoveer-hosted server. Its `send_payload` handler decoded the incoming Base64, computed SHA-256, re-encoded the payload into a JSON WSS frame, and forwarded it to the Kaggle worker. Therefore all three successful payload sends traversed DevCoveer and consumed its CPU, memory and network. The previous statement that DevCoveer only managed Kaggle setup/artifact retrieval and did not carry payloads was **wrong**.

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
- `kernels -h`: commands listed are `list, files, get, init, push, pull, output, status, logs, update, delete, topics`.
- `kernels push -h`: options are `--path`, `--timeout`, `--accelerator`, `--no-run`; no interactive Jupyter-session creation operation is exposed.

The Kaggle MCP connector's separate `create_notebook_session` attempt previously returned `Unauthenticated`; it does not share the DevCoveer CLI profile. The ordinary Python runner's credential absence is also not a failure of the CLI profile. No credential extraction, browser-cookie reuse or auth workaround was attempted.

Current Lab runtime readback during this window: build SHA `4c5773d6ea48c60bc2fb92c50f9770b91e0d77ee`; `kaggle_worker_connected=false`, `worker_connection_generation=null`, `pending_acknowledgements=0`, `last_sequence=0`, `max_payload_bytes=8192`, `payload_storage=memory_only`, `delivery_unknown=false`, `production_goal_memory_connected=false`, `postgres_connected=false`, `rkb_connected=false`. This is a later/current Lab build than the E2E run's recorded build SHA `4c2a094c1be1070adf41a4aaa2893536460cd54a`; do not conflate their versions. There is no attached worker to benchmark in the present Lab state.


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

### 3.4 New zero-DevCoveer candidate: OpenAI Secure MCP Tunnel

A separate supported path has now been identified in OpenAI's current Secure MCP Tunnel documentation:

```
ChatGPT / supported OpenAI product
          |
          v
OpenAI-hosted MCP tunnel endpoint
          ^
          | HTTPS long-poll + HTTPS response posting
          |
tunnel-client running inside Kaggle
          |
          v
127.0.0.1:<local MCP port> — Goal Memory MCP
```

This moves the relay to OpenAI's tunnel service and runs the connector beside the MCP server inside Kaggle. All application payload bytes bypass DevCoveer. The Kaggle process initiates outbound HTTPS; no inbound Kaggle port is required. The documented client long-polls for queued JSON-RPC requests, forwards them locally, and posts the response; intermediate SSE notifications can be relayed as well. This is an officially documented transport, not a proposed custom bridge.

Important performance/operational properties from the current OpenAI documentation:
- Request/response traffic traverses the OpenAI-hosted queue; it is **not** a raw direct ChatGPT↔Kaggle socket.
- Default sustained rate: 600 MCP requests/minute (10 requests/second).
- Serialized request or response: 10 MiB including tunnel envelope/metadata.
- Absolute request deadline: 120 seconds, including queue wait.
- The client uses outbound HTTPS to `api.openai.com:443` and local HTTP/stdio to the MCP server; it needs a `tunnel_id` and runtime API key.
- The runtime can bound queue/concurrency and apply backpressure; the client architecture requests only the work it can fit in its bounded queue.

**DevCoveer cost:** zero application payload bytes and no relay CPU/RAM. DevCoveer may still be used out-of-band to start/manage the Kaggle runtime, but it must not proxy, parse, buffer or transport MCP requests.

**Speed expectation:** likely more hops and queue scheduling than the Jupyter Proxy route, so it is a strong DevCoveer-elimination option but not presumed to be the fastest. OpenAI documents limits, not a latency or throughput guarantee. A same-payload live benchmark is still required.

**Access blocker in the current account context:** this ChatGPT account is surfaced as Free. The current ChatGPT Help Center says custom MCP server connections/full MCP support are available on ChatGPT Business and Enterprise/Edu workspaces; connection setup also requires workspace permissions. OpenAI Platform tunnel use separately requires a tunnel ID, a runtime API key and Tunnels Read + Use; tunnel creation/manage requires Tunnels Read + Manage. No tunnel, runtime key, admin key or persistent auth configuration was created for this experiment. Therefore the architecture is source-verified but **not attachable to the current ChatGPT Free context on the evidence available here**. Do not call that a transport failure.

Sources: [OpenAI Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels), [OpenAI tunnel-client architecture](https://github.com/openai/tunnel-client/blob/master/docs/architecture.md), [ChatGPT custom MCP availability](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt).

### 3.5 Kaggle native Jupyter Proxy — API discovery improves the session-creation path

The Kaggle Jupyter Server route remains the most direct provider-managed candidate for speed and zero DevCoveer application traffic:

```
ChatGPT custom MCP client
          |
          | HTTPS / Streamable HTTP
          v
Kaggle session-scoped Jupyter Proxy
          |
          | Jupyter Server Proxy /proxy/<port>
          v
127.0.0.1:<port> — Goal Memory MCP in the same Kaggle runtime
```

Kaggle documents the Jupyter Server as experimental and session-scoped, with supported external-editor connection paths for Colab and VS Code. Kaggle's documentation does **not** explicitly promise arbitrary MCP endpoints or general-purpose reverse-proxy hosting. Separately, the upstream Jupyter Server Proxy specification documents forwarding a local HTTP service through `{base_url}/proxy/{port}`; a previous Kaggle runtime inspection observed `jupyter-server-proxy 4.6.1` installed. A third-party Datalayer Kaggle adapter also documents a tokenized Kaggle proxy URL and a WebSocket kernel-channel path, which corroborates the proxy mechanics but is not official Kaggle support for MCP.

This is still not raw inbound TCP or a stable public Kaggle IP. If the Kaggle-managed proxy accepts the custom local service and passes MCP Streamable HTTP correctly, it keeps ChatGPT application requests off DevCoveer and avoids OpenAI's extra Secure Tunnel queue hop. **Fastest-path hypothesis:** this is the first route to benchmark for lowest end-to-end overhead once a valid interactive session and custom MCP connector are available. However, the external MCP compatibility assertion remains untested.

New source finding: the official `Kaggle/kaggle-sdk-python` repository at commit `0d773843bd91f26f34d1f61636ce4dec2f5a98c6` implements `KernelsApiClient.create_kernel_session()`, which calls `kernels.KernelsApiService.CreateKernelSession` using `ApiCreateKernelSessionRequest`; the generated API endpoint is `/api/v1/kernels/create-session/{slug}`. The SDK therefore exposes a programmatic session-creation operation that is absent from the installed CLI's `kernels -h` command list.

This narrows the blocker:
- Kaggle's API/SDK has the operation.
- The current project-routed DevCoveer Kaggle CLI is authenticated as `zigomaro` for the supported CLI commands, but its command surface does not expose `CreateKernelSession`.
- The separate Kaggle MCP `create_notebook_session` attempt previously returned `Unauthenticated`; it does not share the DevCoveer CLI profile.
- The ordinary project Python runner does not have the CLI's isolated credential context. No secret extraction or credential copying is permitted or was attempted.

So Jupyter Proxy remains **BLOCKED BEFORE SESSION CREATION**, not failed. The remaining narrow control-plane gap is invoking the official CreateKernelSession operation with the existing supported Kaggle principal, without exposing its credential. No permanent auth layer, service account, session URL publication, DNS change or application relay was created.

Sources: [Kaggle Jupyter Server docs](https://www.kaggle.com/docs/notebooks), [Jupyter Server Proxy arbitrary-port routing](https://jupyter-server-proxy.readthedocs.io/en/latest/arbitrary-ports-hosts.html), [Jupyter Server Proxy process routing](https://jupyter-server-proxy.readthedocs.io/en/latest/server-process.html), third-party [Datalayer Kaggle proxy adapter notes](https://code-sandboxes.datalayer.tech/providers/kaggle/) (mechanics lead only, not authoritative Kaggle support), [official Kaggle SDK session API](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/services/kernels_api_service.py), [generated CreateKernelSession request](https://github.com/Kaggle/kaggle-sdk-python/blob/0d773843bd91f26f34d1f61636ce4dec2f5a98c6/kagglesdk/kernels/types/kernels_api_service.py).

### 3.5.1 Direct Kaggle MCP connector probe

The currently exposed Kaggle MCP connector was also checked as a potential ChatGPT-to-Kaggle control route that would avoid DevCoveer:
- `mcp__Kaggle_MCP__get_notebook_info` against an unused lab slug returned `Permission 'kernels.get' was denied`.
- The earlier `mcp__Kaggle_MCP__create_notebook_session` call returned `Unauthenticated`.
- These are denials in the **separate Kaggle MCP connector context**; they do not contradict the working authenticated DevCoveer CLI profile `zigomaro`.
- No authorization flow, credential export or retry with a different identity was performed.

Result: the Kaggle MCP connector does not currently provide a usable direct route for this lab. Do not treat these connector errors as proof that Kaggle's own API or the Jupyter Proxy is unavailable.

### 3.5.2 Cloudflare Tunnel from inside Kaggle

A third-party ingress option was checked because it can eliminate DevCoveer without requiring a Kaggle public IP:

```
ChatGPT custom MCP client
          |
          v
Cloudflare public hostname / edge
          ^
          | outbound QUIC or HTTP/2 tunnel
          |
cloudflared inside Kaggle
          |
          v
127.0.0.1:<port> — Goal Memory MCP
```

Cloudflare documents that `cloudflared` initiates outbound-only connections to Cloudflare and supports HTTP/2 or QUIC transport; the origin does not need a publicly routable IP. This path carries application data through Cloudflare, not DevCoveer.

Important constraints:
- Cloudflare Quick Tunnels need no account, but produce a random `trycloudflare.com` hostname, have no uptime guarantee, allow at most 200 in-flight requests and **do not support Server-Sent Events (SSE)**.
- Since Streamable HTTP MCP may use SSE for streaming responses/notifications, a Quick Tunnel is not accepted as a full MCP-compatible candidate without a specific non-streaming test. It is not a suitable persistent endpoint.
- A named Cloudflare Tunnel provides a persistent hostname, but requires account/domain configuration and adds another externally operated proxy hop. This is extra infrastructure compared with Kaggle's own proxy or OpenAI Secure MCP Tunnel.

Assessment: viable as a temporary or named third-party ingress if Kaggle's native proxy cannot support the needed HTTP/SSE behavior, but not the first speed candidate. DevCoveer payload load would remain zero. No Cloudflare tunnel or account was created.

Sources: [Cloudflare Tunnel outbound connectivity and QUIC/HTTP2](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/), [Quick Tunnel limitations](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [Cloudflare tunnel transport parameters](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/run-parameters/).

### 3.6 Current route comparison (evidence status)

| Route | DevCoveer carries application payload? | Expected path overhead | Current result |
|---|---|---|---|
| Kaggle direct public IP/DNS | No | Lowest in theory | Rejected for tested Kaggle runtime; no inbound address |
| Kaggle Jupyter Proxy → loopback MCP | No | Provider proxy only; likely shortest viable route | Preferred speed candidate; blocked before interactive session |
| OpenAI Secure MCP Tunnel → Kaggle local MCP | No | OpenAI queue + long-poll + response posting | Officially documented; current ChatGPT account/workspace access blocker; not live-tested |
| Existing Lab MCP → Kaggle WSS | **Yes** | DevCoveer MCP processing + Base64 transforms + WSS | 3/3 ACK correctness proof; no speed benchmark; worker currently detached |
| Direct Kaggle MCP connector | No DevCoveer data path in principle | Kaggle API tool request/response | Current connector denied `kernels.get`; create-session returned unauthenticated |
| Cloudflare Tunnel from Kaggle | No | Cloudflare edge + outbound QUIC/HTTP2 tunnel | Quick Tunnel lacks SSE/stability; named tunnel adds another managed proxy |
| Batch kernel push + output download | Only control/artifact operations, not a persistent relay | Kernel startup/poll/output retrieval | Suitable for bulk/offline jobs, not interactive request/response |

**Working conclusion:** keep the zero-DevCoveer routes in this order of investigation: (1) Kaggle-native Jupyter Proxy first for lowest expected latency because it avoids a separate OpenAI queue or third-party tunnel; (2) OpenAI Secure MCP Tunnel as the officially documented alternative with explicit queueing and payload limits; (3) a named Cloudflare Tunnel only as a third-party fallback if Kaggle's own proxy cannot pass the required MCP HTTP/SSE behavior. Cloudflare Quick Tunnels are excluded from persistent MCP use because they do not support SSE and have no uptime guarantee. The existing DevCoveer-hosted WSS Lab is a fallback and measurement baseline, not the target architecture. The next live discriminating test is Jupyter Proxy after exposing the official CreateKernelSession action through an already-authorized control-plane path; the current ChatGPT account/workspace and Platform tunnel permissions also block attaching Secure Tunnel in this chat.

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

1. **Direct/provider proxy:** ChatGPT sends the same corpus through Kaggle's own session proxy; DevCoveer handles session setup only, not request payloads.
2. **Opaque relay:** same client corpus and Kaggle worker, with DevCoveer forwarding frames unchanged.
3. **Typed relay:** only if needed, same run with the additional DevCoveer parser/dispatcher enabled.
4. **Base64 bridge:** keep as a reference baseline, not a target design.

For each stage, collect a no-payload idle baseline, then sizes at concurrency 1, 4 and 8. Repeat runs when provider/runtime conditions changed. Keep transport delivery ACK distinct from the durable PostgreSQL commit receipt.

## 5. Current design direction — provisional, measurement-led

1. The preferred outcome remains **DevCoveer absent from the application data plane**. The Jupyter Proxy experiment is the nearest live test of that goal and must be completed before rejecting it.
2. If Kaggle's provider-managed proxy cannot serve the required MCP interaction, the next candidate is an **opaque persistent relay**, not an automatic move to a business-aware RPC dispatcher.
3. Ordinary UTF-8/JSON application payloads should not be Base64 encoded. Preserve their bytes and framing end-to-end. Use binary frames or a separate streamed artifact path only for actual binary content.
4. Keep the relay bounded: small metadata, bounded in-flight buffers, backpressure, connection-generation fencing and explicit unknown delivery. Avoid payload copies, content logging and business-schema parsing.
5. Durable Memory/Task operations must return a Goal Memory commit/receipt distinct from transport-level receipt. Transport delivery alone must never mean a durable write was accepted.
6. Do not provision production auth/service accounts or a permanent service solely to make a lab topology appear successful. Prove the same network/protocol route first; add authentication as a layer without silently changing topology.

This direction is provisional until the direct-provider-proxy and opaque-relay candidates have comparable measurements. The lab has **not** yet measured which of these produces the lowest observed DevCoveer CPU/RSS per MiB.

## 6. Next executable checkpoints

- **Jupyter Proxy:** obtain an interactive Kaggle session through a supported account operation, then test external `/api/status`, a loopback-only health nonce and MCP `initialize` / `tools/list` / `tools/call ping` through the same session-scoped proxy. Current exposed Kaggle CLI cannot create the session; preserve this as a tooling-surface blocker, not a route failure.
- **Opaque relay:** use the existing Lab WSS worker only after it is live; record the actual Lab/DevCoveer boundary before attributing any resource cost. Add a byte-transparent comparison path as a separate harness only if no existing path can measure it.
- **Host cost:** take existing DevCoveer CPU/RSS/network observations immediately before and during the same controlled payload matrix. If the current host probes cannot provide a requested metric, record it as unobservable rather than inferring it.

No persistent DNS change, service-account work, RKB dependency, production database mutation, or RKB kernel interruption is authorized by this lab note.

## 7. Source and related reports

- [Kaggle direct-ingress / dynamic DNS experiment](./2027-01-02-kaggle-direct-ingress-dynamic-dns.md)
- [Kaggle Jupyter Proxy → local MCP lab](./2027-01-02-kaggle-jupyter-proxy-mcp-lab.md)
- [ChatGPT-to-Kaggle WSS transport E2E report](./2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md)
- [RKB WSS transport source audit](../research/rkb-wss-transport.md) — a source-pattern reference only, not an architecture mandate.

**Evidence discipline:** every new row must identify the exact candidate, run, sample size, source version and observation time. Use `PASS`, `FAIL`, `BLOCKED_BEFORE_SETUP`, `NOT_TESTED` and `UNKNOWN` precisely. Never turn absence of a test into a negative route result.

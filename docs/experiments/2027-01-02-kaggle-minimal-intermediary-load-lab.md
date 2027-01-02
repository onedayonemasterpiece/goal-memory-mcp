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

**Important attribution:** in the successful 2027-01-01 test, ChatGPT called the Lab MCP tool directly. The report says DevCoveer was used to publish/start the notebook and later retrieve its output, not to carry the three application payloads. Therefore that run does **not** measure DevCoveer data-plane CPU, memory or network load. The Base64 overhead belongs to the tested Lab bridge path and must not be misattributed to DevCoveer.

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

The systemd inventory showed these relevant user units active at the time:
- `codex-devserver-tunnel.service`
- `devcoveer-public-mcp.service`
- `goal-memory-mcp-lab.service`

However, Direct Ops `host_probe.inventory` returned empty registered `services/logs/roots/health/runtimes` lists for this project. Targeted `service` and `process_tree` checks for the three exact units were denied with `target_denied: service is not registered`. Thus process-level CPU/RSS and per-service resource deltas are **currently unobservable through the registered host-probe surface**. This is an observability limitation, not evidence that the services are stopped (systemd reported them active).

Do not add a new monitoring service just to fill this gap. Next measurement should use an existing permitted process/resource surface or an already-supported direct service registration; until then, report host-wide values separately and mark per-process DevCoveer CPU/RSS as `UNKNOWN`.

Detailed preparation and the exact six-step live acceptance protocol are in [the Jupyter Proxy lab report](./2027-01-02-kaggle-jupyter-proxy-mcp-lab.md).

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

# Kaggle direct ingress, runtime registration and dynamic DNS — experiment log

**Date opened:** 2027-01-02  
**Status:** IN PROGRESS — direct ingress is NOT verified; permanent MCP URL is NOT operational.  
**Canonical repository:** `onedayonemasterpiece/goal-memory-mcp`, branch `main`  
**Stable hostname under test:** `mcp-goal-memory.kenigevents.ru`  
**Separation from prior experiment:** this is a different network architecture from [2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md](./2027-01-01-chatgpt-kaggle-wss-direct-transport-e2e.md). The earlier report remains the WSS/MCP bridge result; it is not evidence for this experiment.

## 1. Owner outcome

Establish whether a currently running Kaggle notebook can expose a genuinely inbound-reachable endpoint, and, only if it can, publish that exact runtime's endpoint metadata to the DevCoveer control plane, validate ingress, update the stable DNS record and verify a permanent HTTPS MCP URL from ChatGPT.

Intended data path:

```
Kaggle runtime discovers its own current network identity
        |
        | authenticated control-plane registration + lease
        v
DevCoveer control plane validates the current runtime registration
        |
        | external ingress probe; only a verified endpoint may pass
        v
Yandex Cloud DNS: mcp-goal-memory.kenigevents.ru -> verified public IP
        |
        | direct connection; no DevCoveer proxy/relay
        v
ChatGPT -> https://mcp-goal-memory.kenigevents.ru/mcp -> Kaggle runtime
```

DevCoveer is a control plane only: accept/validate registration metadata, probe reachability, and update the DNS record. It must not proxy, buffer, relay or carry ChatGPT application traffic. The Kaggle notebook itself must discover the address for its own current runtime. Never reuse an address from a previous Kaggle execution.

## 2. Critical distinctions

- A public **egress** IP reported by `api.ipify.org` or `ifconfig.me` is an outbound NAT observation. It is not proof that unsolicited inbound TCP connections reach the container.
- A container-private address such as `172.19.2.2` is not a public DNS target.
- A successful TCP probe to a listening test port proves only that a TCP connection reached that listener. It does not prove TLS, HTTPS, the `/mcp` path, MCP protocol compatibility or ChatGPT client acceptance.
- DNS only maps a hostname to an address. It does not open a port, bypass NAT/firewalls, terminate TLS or implement an HTTP/MCP endpoint.
- Therefore, do not point the stable hostname at an egress-only address, a stale run's address, or a test-only listener and call the connection installed.
- A direct `https://…/mcp` endpoint must actually accept TLS/HTTPS on the URL's port (normally 443) and serve the MCP endpoint at `/mcp`. The current probe's plain TCP listener on port 8765 does not do that.

## 3. Current system and DNS state

| Item | Observed state |
|---|---|
| Kaggle kernel | `zigomaro/gmlab-kaggle-ingress-20270102` |
| Probe notebook source | `ingress-probe-init/kaggle-ingress-probe-20270102.ipynb` |
| Source SHA-256 | `8972cf2272d044d13d25b3bf5e3fb6df8a2dc6c3797f6c70176c7f7c51541598` (v6) |
| Probe listener | v6: `0.0.0.0:8765`, HTTP nonce challenge, 360-second window |
| DevCoveer project | `goal-memory-mcp` |
| DNS zone | `kenigevents.ru.`, zone ID `dnsbhbtvj0l1lf8jpefb` |
| DNS record | `mcp-goal-memory.kenigevents.ru. A 60 192.0.2.1` |
| DNS record meaning | TEST-NET placeholder only; not a live endpoint |
| Intended URL (not yet verified) | `https://mcp-goal-memory.kenigevents.ru/mcp` |

The placeholder A record is deliberately non-routable documentation/test data. Replace only this A record, and only after the actual HTTPS/MCP endpoint is verified. Preserve all unrelated DNS records.

### Latest notebook observation

At **2027-01-01T23:32:14.838617Z** (2027-01-02 01:32:14 Europe/Tallinn), `kaggle kernels status zigomaro/gmlab-kaggle-ingress-20270102` returned `KernelWorkerStatus.RUNNING`. The notebook then completed normally. A subsequent status check returned `KernelWorkerStatus.COMPLETE`; no cancel/restart action was issued.

The saved v5 log gives the exact current-run discovery and listener window. The v6 source was then updated locally, SHA-256 `8972cf2272d044d13d25b3bf5e3fb6df8a2dc6c3797f6c70176c7f7c51541598`, and `kaggle kernels push -p ingress-probe-init` returned `Kernel version 6 successfully pushed`. At 2027-01-01T23:57:09.548454Z, the exact kernel status still returned `KernelWorkerStatus.QUEUED`; no v6 edge-log request had been observed by that checkpoint. The v6 source includes an open MCP `initialize` + `ping` call followed by a 360-second HTTP nonce listener.

| Field | v5 observation |
|---|---|
| Kernel version | `5` (published version) |
| Notebook execution start | `2027-01-01T23:28:18.337162+00:00` |
| Container hostname | `9c9d9e0257e6` |
| Container IPv4 | `172.19.2.2` |
| Default gateway | `172.19.2.1` |
| `ipify` / `ifconfig` | `136.66.116.93` / `136.66.116.93` (agreement; egress observation only) |
| Listener | `0.0.0.0:8765`, 240 seconds |
| Listener finished | `2027-01-01T23:32:18.615679+00:00` |
| Accepted connections | `0` (`hits=[]`) |
| Kaggle run ID | NOT CAPTURED by the notebook receipt/log |

The final output was downloaded with the official Kaggle CLI to the untracked local evidence directory `ingress-probe-init/v5-output/` and independently read back. SHA-256 values:
- `ingress_probe_initial.json` (757 bytes): `cf219dde52f3e484f37c7087be908df3f73f5d810c7787c1b5e4464077ef1ac7`
- `ingress_probe_receipt.json` (816 bytes): `5e9c561424217c4fc74e5eb40b70905399c6f8e6f381eba2e3fa46f2971d34e7`
- `gmlab-kaggle-ingress-20270102.log` (3,807 bytes): `87f5dca85c5081664eafa59d69fc02a9cbc69f4606bdd1c573521ec48e4b455c`

The v5 listener received no external connection. No probe against `136.66.116.93:8765` was made while v5 was RUNNING, so ingress remains UNKNOWN; `hits=[]` is not a failed reachability test.

The existing `ingress-probe-init/devcoveer-current-kaggle-runtime.json` remains explicitly a **kernel version 4** registration record. It records `35.231.223.67` as `public_egress_ip_only`, with ingress `UNKNOWN` and no external probe. It is historical evidence for v4 only. Do not use that IP for v5 or any later run.

## 4. Run history and evidence classification

| Kernel version | Runtime observation | External probe | Valid conclusion |
|---:|---|---|---|
| v1 | Local container `172.19.2.2`; egress `35.227.2.71`; 150-second listener | No valid external probe | Ingress UNKNOWN |
| v2 | Local container `172.19.2.2`; egress `35.230.4.245`; 240-second listener | No probe during the listener window | Ingress UNKNOWN |
| v3 | Actual egress `34.26.116.80`; listener ran 2027-01-01 23:03:24.346167Z–23:07:24.621948Z | Attempts mistakenly targeted stale v2 IP `35.230.4.245` | Invalid probe for v3; ingress UNKNOWN |
| v4 | Actual egress `35.231.223.67`; listener ran 2027-01-01 23:17:39.417596Z–23:21:39.689728Z; zero accepted connections | No TCP probe against the v4 address during its active window | Ingress UNKNOWN |
| v5 | Container `9c9d9e0257e6`; egress `136.66.116.93`; 2027-01-01 23:28:18.337162Z–23:32:18.615679Z; zero hits | No probe against `136.66.116.93:8765` during the listener window | Egress known; ingress UNKNOWN |
| v6 | Source SHA `8972cf2272d044d13d25b3bf5e3fb6df8a2dc6c3797f6c70176c7f7c51541598`; published successfully | Status last observed `QUEUED`; no edge-log publication or runtime IP yet | No runtime evidence yet |

The repeated source hash means v1–v5 used the same basic probe logic. v1–v4 did not establish direct ingress. The v3 stale-IP attempts are explicitly invalid evidence; v4's `hits=[]` only says no connection was accepted, not that ingress is impossible, because the external probe was not performed against the v4 IP during its live window.

## 5. Observed process defect to fix

### A simpler laboratory metadata path was found — 2027-01-02

No new endpoint, MCP tool, service account or service is required for the initial network proof.

The existing public, unauthenticated lab MCP endpoint is already reachable at `https://identity.kenigevents.ru/goal-memory-lab/mcp`; its `ping` tool returns the exact nonce and a deterministic SHA-256 digest. The same edge also exposes `/goal-memory-lab/healthz`.

Most importantly, the existing Nginx access journal on `record-idea-hub-edge.service` records the request's source IP alongside the request path and result. This creates a minimal, read-only observation channel:

1. The Kaggle notebook makes a real Streamable HTTP MCP `initialize` and `tools/call ping` request to the existing public lab MCP.
2. The edge access log records the source IP of that actual Kaggle HTTPS request.
3. DevCoveer reads `record-idea-hub-edge.service` journal and obtains the source IP for that request.
4. While the same Kaggle runtime is listening on port 8765, DevCoveer probes that exact logged source IP. The notebook records the probe peer and returns a challenge response.

Control-plane metadata here is just one ordinary outbound MCP call; DevCoveer carries no Kaggle application traffic and no MCP data-plane proxy is introduced. This is intentionally a disposable lab technique, not an approved production registration or identity design. The edge log's client address is the source address seen by the edge; it is a candidate for the runtime's public egress IP and is **not** classified as inbound-reachable until the correlated listener probe succeeds.

#### Channel discovery evidence

- Existing lab health check: `GET https://identity.kenigevents.ru/goal-memory-lab/healthz` returned HTTP 200 and build `4c5773d6ea48c60bc2fb92c50f9770b91e0d77ee`.
- Existing lab MCP path without trailing slash returned MCP HTTP 405 for GET (the correct result for a POST-only MCP route); `/mcp/` redirected to HTTP due an edge slash rule, so use the no-trailing-slash `/goal-memory-lab/mcp` path.
- A diagnostic request to `/goal-memory-lab/healthz?rtprobe=devcoveer-readout-20270102-01` returned HTTP 200. Its subsequent edge-journal readback recorded `identity.kenigevents.ru 78.111.90.230 GET /goal-memory-lab/healthz 200 136`. Nginx omits the query string in this log format, but it does record the client source IP and exact route.
- The observed source `78.111.90.230` is the DevCoveer-side source for that diagnostic request, not a Kaggle address. This validates the observation path only.

This supersedes the earlier hypothesis that a dedicated notebook-to-DevCoveer callback must be implemented before a probe can run. Keep the existing short-lived authenticated WSS experiment independent; do not extend its worker protocol for this test.

## 6. Required implementation sequence

### Gate A — preserve and reconcile the current run

1. v5 is now COMPLETE. Its initial/final JSON receipts and log have been downloaded and SHA-256 verified in `ingress-probe-init/v5-output/`; preserve these artifacts as evidence.
2. The notebook did not record a Kaggle run ID. Treat that field as UNKNOWN rather than deriving or inventing one.
3. Classify all v5 data as belonging only to v5. It cannot establish current ingress for a later runtime. Do not repeat v5's four-minute probe before fixing live registration.

### Gate B — publish runtime identity through the existing open lab MCP

The laboratory notebook must do the following before binding its temporary listener:

1. Discover its own private/container addresses and public egress observations.
2. Generate a fresh runtime-incarnation UUID and registration UUID.
3. Call the existing public lab MCP endpoint with `initialize` and `tools/call ping`, carrying a nonce tied to the registration UUID.
4. Verify the exact nonce in the MCP response and record that response in the notebook's initial receipt.
5. DevCoveer reads the edge journal and associates the source IP with that specific `POST /goal-memory-lab/mcp` request by timestamp and route. The IP remains `EGRESS_CANDIDATE`, not an ingress result.

This is adequate for the one-off lab proof. Do not add a credential, service account, registration endpoint, storage table or persistent lease at this stage. Those design decisions are deferred until the end-to-end network hypothesis is proven.

### Gate C — external ingress proof against the exact runtime

1. Start the listener on the same Kaggle runtime, bound to `0.0.0.0:8765`, with a short HTTP challenge endpoint that echoes a caller-supplied nonce and runtime-incarnation UUID.
2. Read the edge-journal entry for that notebook's MCP request and select the source IP from that exact entry; reject any stale IP or prior kernel version.
3. From DevCoveer, issue an HTTP GET to the exact candidate IP and port while that listener is still active, using a fresh nonce and recording source, target and UTC time.
4. Verify the HTTP response includes that exact nonce and runtime-incarnation UUID; verify the notebook independently recorded the same client peer IP, nonce and time.
5. Only that correlated response may change the run state to `TCP_HTTP_INGRESS_VERIFIED`. A timeout, mismatch or expired listener remains UNKNOWN/FAILED for that run.

### Gate D — HTTPS and MCP endpoint proof

TCP ingress on the test port is not enough. Establish whether the same runtime can serve the intended direct endpoint with valid TLS for `mcp-goal-memory.kenigevents.ru`, HTTPS on the URL port, correct `/mcp` routing and the expected MCP transport. Verify TLS certificate name/chain, HTTP status/headers and an actual MCP initialize/ping exchange from the ChatGPT-connected client. If the Kaggle platform cannot provide stable inbound HTTPS, record the architecture as infeasible under the no-proxy requirement rather than silently reverting to the WSS bridge.

### Gate E — dynamic DNS update, only after Gate D

1. Verify the newest unexpired runtime registration and the successful Gate C/D evidence.
2. Update only `mcp-goal-memory.kenigevents.ru. A` in zone `kenigevents.ru.`, replacing the exact placeholder tuple `mcp-goal-memory.kenigevents.ru. 60 A 192.0.2.1`.
3. Read back the authoritative Yandex Cloud DNS record and resolve the hostname externally. Record TTL, observed answers and UTC timestamps.
4. Revalidate TLS and `/mcp` using the stable hostname after DNS propagation.
5. Reject stale generations and expired leases. Never let a late report from an older Kaggle run overwrite a newer record. Define a safe behavior for runtime expiry; do not leave the DNS record pointing at a dead ephemeral address and call it healthy.

DNS is the final publication step, not the mechanism that makes a private or egress-only IP reachable.

## 7. Acceptance criteria

This experiment is complete only when all of the following are independently evidenced:

- [ ] The same exact Kaggle runtime discovers and publishes its own current registration while RUNNING.
- [ ] DevCoveer reads and validates the registration before its lease expires.
- [ ] An external probe reaches the listener at the exact registered IP/port and is correlated with the notebook's peer/nonce receipt.
- [ ] The endpoint serves valid HTTPS for `mcp-goal-memory.kenigevents.ru` without DevCoveer proxying or relaying application traffic.
- [ ] The `/mcp` route completes a real MCP initialize/ping exchange from ChatGPT.
- [ ] The Yandex Cloud A record is changed from the TEST-NET placeholder only after the preceding gates pass, and DNS readback/resolve is recorded.
- [ ] Expired/stale runtime registrations cannot overwrite a newer runtime's DNS target.
- [ ] The final report distinguishes direct ingress, TLS, MCP, DNS and production Goal Memory/PostgreSQL readiness; none is inferred from another.

A successful TCP probe alone is partial progress, not the final result. Even a successful direct MCP connection would not by itself prove production Goal Memory or PostgreSQL readiness.

## 8. Operational constraints

- Do not use the prior run's public IP for a new Kaggle session.
- Do not stop or cancel unrelated RKB kernels to free capacity.
- Do not route ChatGPT application traffic through DevCoveer, the WSS Lab, a tunnel, a reverse proxy or a relay; any control-plane registration channel must carry metadata only.
- Keep the 2027-01-01 WSS bridge experiment and its evidence intact and separate.
- Preserve the dirty Goal Memory worktree and all pre-existing changes. Do not stage, reset, clean or commit unrelated files.
- Keep credentials and tokens redacted; record only secret names/identifiers when necessary.
- Do not claim a live URL or DNS installation while the record still points at `192.0.2.1`.

## 9. Next action / checkpoint

**Next exact action:** kernel version v6 has been pushed with the open-MCP observation path and a 360-second HTTP challenge listener. Its status was observed as `QUEUED` at 2027-01-01T23:56:03Z. Recheck that exact version; once RUNNING, read the matching edge-journal entry for `POST /goal-memory-lab/mcp`, extract its source IP, and immediately issue the challenge request to that IP and port 8765. Do not start another version while v6 is queued or running.

**Current conclusion:** the metadata observation path is now demonstrated using the existing open lab MCP and edge journal. Direct ingress itself is still UNKNOWN: v5 never received a probe, and v6 has not yet started. DNS remains the TEST-NET placeholder `192.0.2.1`; no DNS change has been made.

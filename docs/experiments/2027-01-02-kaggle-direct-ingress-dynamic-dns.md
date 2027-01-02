# Kaggle direct ingress, runtime registration and dynamic DNS — experiment log

**Date opened:** 2027-01-02  
**Status:** DIRECT IP/DNS ROUTE REJECTED for the tested Kaggle runtime — no instance-assigned public ingress address was found, outbound NAT candidates were not reachable inbound, and Kaggle documents only its Jupyter HTTP/WebSocket proxy ingress. No DNS update was performed; permanent MCP URL is NOT operational.  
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

### Laboratory observation path versus the final topology — correction 2027-01-02

The existing open Lab MCP and its edge access journal are **diagnostic instruments only**. They are not the runtime-registration protocol and are not part of the final connection architecture. Reading an edge log to learn an outbound source IP is acceptable as a one-off measurement; it must never become the persistent registration mechanism.

The required data plane must be identical in the laboratory and in the eventual authenticated deployment:

```
ChatGPT MCP client
    -> https://mcp-goal-memory.kenigevents.ru/mcp
    -> DNS A record for the current Kaggle runtime's actual inbound address
    -> TLS/HTTPS listener on that same Kaggle runtime
    -> Streamable HTTP MCP endpoint at /mcp
```

For the laboratory proof only, the Kaggle-hosted MCP endpoint may temporarily have authentication disabled. It must otherwise be the same endpoint, transport, URL path and TLS/HTTPS route as the eventual authenticated deployment. Authentication can then be added as an authorization layer on that same MCP endpoint; it must not require changing the network topology, hostname, protocol, port, path or proxy arrangement.

DevCoveer remains the control plane only: observe/accept current-runtime registration metadata, verify ingress, and update the Yandex DNS A record. It must not proxy, tunnel or relay ChatGPT MCP requests. The precise service-account/credential model for that registration is deliberately deferred until the network and MCP data path has been proven. Do not implement that identity design prematurely.

The existing `https://identity.kenigevents.ru/goal-memory-lab/mcp` is a different lab server hosted on DevCoveer. It can check generic MCP client behavior but it does **not** prove ChatGPT-to-Kaggle direct MCP. The Kaggle notebook's call to that endpoint and the source IP visible in the edge journal were temporary instrumentation only; do not use that as the final architecture or claim it completed the end-to-end proof.

### v6 diagnostic observation — not an end-to-end pass

Kernel v6 completed naturally. Runtime receipt identity:
- runtime incarnation: `9ab62655-bba6-422a-8982-de61d27c6dde`;
- registration ID: `abccffd0-00cd-41bb-bcaa-ff5e2c112ea0`;
- execution start: `2027-01-01T23:59:11.104981Z`;
- container hostname: `84494684a2b1`;
- private address: `172.19.2.2/24`, gateway `172.19.2.1`;
- two independent public-IP echo services agreed on `34.13.195.46`.

v6 successfully called the existing open Lab MCP twice: `initialize` and `tools/call ping` both returned HTTP 200; the ping nonce `kaggle-abccffd000cd41bbbcaaff5e2c112ea0` and its SHA-256 were verified in the final notebook receipt. This proves Kaggle's outbound HTTPS and generic MCP-client call only; the Lab MCP is hosted on DevCoveer and this is not ChatGPT-to-Kaggle direct MCP.

The Nginx access journal recorded two successful entries at `2027-01-01T23:59:12Z`:

```
identity.kenigevents.ru 34.13.195.46 POST /goal-memory-lab/mcp 200 539
identity.kenigevents.ru 34.13.195.46 POST /goal-memory-lab/mcp 200 424
```

This identified `34.13.195.46` as the source address seen for that Kaggle runtime's outbound HTTPS connection. It is an egress candidate, not an inbound address proven to reach the Kaggle container.

The actual v6 listener bound `0.0.0.0:8765` from `2027-01-01T23:59:12.528682Z` to `2027-01-02T00:05:12.947878Z`; it completed with `hits=[]`. The notebook was `KernelWorkerStatus.COMPLETE` on a subsequent status check.

DevCoveer ingress evidence:
- HTTP challenge request to `http://34.13.195.46:8765/probe?nonce=...` timed out after approximately 5 seconds;
- TCP checks to `34.13.195.46:8765`, `:80` and `:443` all failed;
- control checks to `google.com:443` and `identity.kenigevents.ru:443` succeeded from the same DevCoveer host.

This strongly supports that `34.13.195.46` is outbound-only from the tested DevCoveer vantage. It does **not** prove the whole requested topology and does not exclude a different ingress address exposed by Kaggle/underlying runtime metadata.

Downloaded v6 artifacts and SHA-256:
- `ingress_probe_initial.json` (1,356 bytes): `d3cb9f94775b0e3f5019cb898bcd5e3c9191e57e62bd5c1eacaf91c8ebeccde1`;
- `ingress_probe_receipt.json` (1,471 bytes): `20d7ce3900155f4276735e071dfceefe2baf3c6f6d241cc12a0fb7d53e22f530`;
- `gmlab-kaggle-ingress-20270102.log` (5,027 bytes): `da86c611dc03805ae132ee3a1cc41e7a8a76d187fb5ecdcb2796270cd431cffe`.

v7 was pushed successfully with source SHA `b60d9d80e0e44e344693790dac15eb697d89aa1c029c2130fcc14233970bf709` and completed naturally. At `2027-01-02T00:12:09.308921Z`, it observed:
- container hostname `61990b452ecc`, private IPv4 `172.19.2.2`, default gateway `172.19.2.1`;
- `ipify` and `ifconfig` agreed on egress IP `35.194.145.80`;
- `metadata.google.internal` did not resolve; requests to `169.254.169.254` timed out for all tested GCE metadata paths, including `network-interfaces/0/access-configs/0/external-ip`;
- no separately assigned instance external IP was discovered;
- `jupyter-server-proxy` package version `4.6.1` is installed in the Kaggle image/runtime.

The v7 metadata receipt was downloaded and SHA-256 verified:
- `kaggle_runtime_network_metadata.json` (2,835 bytes): `5281b51ed2b3bd9b93149164c8d16d44447458e858bbd83a8f4adcd913b8a4ca`;
- `gmlab-kaggle-ingress-20270102.log` (4,888 bytes): `3d3345c505f3bdc0e1cd60e33e9de5ee9417a4228035b3ba6045c4e3545393a7`.

A final DNS readback from DevCoveer at `2027-01-02T00:14:00Z` returned exactly `mcp-goal-memory.kenigevents.ru A 192.0.2.1`. No DNS record was changed.

### Independent Kaggle platform evidence

The Kaggle Product Feedback topic [Give Kaggle kernels real SSH access (topic 741257)](https://www.kaggle.com/discussions/product-feedback/741257) was created **2026-09-14**. The first message states that there is no way to SSH directly into a running Kaggle kernel and that Kaggle's `jupyter-proxy` URLs carry only HTTP/WebSocket traffic for the notebook server. Kaggle staff replied on **2026-09-15**, distinguishing the Jupyter-protocol integration from treating a Notebook as a raw compute server. This is platform evidence consistent with the observed inbound TCP failures.

Kaggle's published Python image requirements include `jupyter_server_proxy`, and the Jupyter Server Proxy project documents HTTP/WebSocket proxying to local ports through a path like `/proxy/{port}`. This is a Kaggle/Jupyter-managed HTTP application path, not a public IP or raw inbound TCP port. It is a different topology from the requested A-record-to-runtime-IP design. It may be evaluated separately only if the owner elects to consider that change; it must not be silently presented as proof of direct ingress.

**Next discriminating check:** once v6 completes naturally, inspect Kaggle/GCE runtime metadata (if available) for a distinct instance-assigned external address. Do not assume the address returned by public IP echo services is also an ingress address. If a distinct address exists, use the same-runtime listener to probe it. If no instance-assigned ingress address exists and all inbound candidates fail, the proposed direct Kaggle data plane is not available in this runtime environment; DNS and authentication cannot repair that network boundary.

## 6. Required implementation sequence

### Gate A — preserve and reconcile the current run

1. v5 is now COMPLETE. Its initial/final JSON receipts and log have been downloaded and SHA-256 verified in `ingress-probe-init/v5-output/`; preserve these artifacts as evidence.
2. The notebook did not record a Kaggle run ID. Treat that field as UNKNOWN rather than deriving or inventing one.
3. Classify all v5 data as belonging only to v5. It cannot establish current ingress for a later runtime. Do not repeat v5's four-minute probe before fixing live registration.

### Gate B — identify the runtime's actual inbound address

1. Obtain the exact running Kaggle runtime's network metadata: container/private addresses, route/gateway, any instance-assigned public external address, and outbound public IP observations.
2. Keep egress and ingress address candidates separately typed. A source IP from the DevCoveer edge log is an observation of outbound traffic only.
3. Use a one-off measurement mechanism to deliver the runtime's candidate addresses to the operator; it is not the final registration contract.
4. Do not create a service account, long-lived token, persistent registration API or state store until the direct network hypothesis is established.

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

## 9. Final result / decision gate

**Direct Kaggle public-IP ingress hypothesis: REJECTED for this platform/runtime.** Evidence:
1. v6 observed `34.13.195.46` as its current outbound source, but external HTTP/TCP probes to that address on ports 8765, 80 and 443 failed; the same DevCoveer probe source successfully reached unrelated public TCP/HTTPS controls.
2. v6's active listener received zero external connections.
3. v7 exposed only a private container address and outbound NAT egress `35.194.145.80`; the GCE metadata service was not available and no separate instance-assigned external IP was discovered.
4. Kaggle staff's Product Feedback response from 2026-09-15 says running kernels do not provide raw direct SSH and Kaggle Jupyter-proxy URLs carry HTTP/WebSocket traffic to the notebook server. This aligns with the observed network behavior.
5. The stable DNS A record remains `192.0.2.1`; no unverified address was written.

**What this does and does not establish:** this rejects the specific design “A record → Kaggle runtime's public IP → unsolicited direct HTTPS/TCP to its MCP listener” under the tested Kaggle environment. It does not reject the possibility of using Kaggle's own HTTP/WebSocket Jupyter proxy; that is a materially different topology, with per-session path/identity characteristics, and is not the direct-IP/DNS design requested here. It must not be silently substituted for this experiment.

**Production security remains deliberately untouched:** no service account, durable registration API, OAuth setup, credential lifecycle or production endpoint was implemented. Those decisions are downstream of selecting a transport that can actually provide inbound reachability.

**Final state:** direct data-plane path not proven and contradicted by live tests/platform evidence; ChatGPT has not connected to a Kaggle-hosted MCP endpoint; DNS unchanged; authentication not implemented; Goal Memory production/PostgreSQL readiness not tested.

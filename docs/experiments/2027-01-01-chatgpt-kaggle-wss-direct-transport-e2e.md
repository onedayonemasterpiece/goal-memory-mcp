# Historical WSS/Base64 delivery proof — not a target transport

**Status:** RETAINED AS A CORRECTNESS RECEIPT ONLY. This is not the selected architecture and must not be used as the design for the DevCoveer fallback. The follow-on design, if the direct Kaggle Jupyter Proxy fails, is a byte-preserving streaming relay: raw HTTP request/response bodies over binary WSS frames, no Base64, no JSON-RPC parsing at DevCoveer and bounded chunk buffers.

**Date:** 2027-01-01 (UTC)  
**Result:** **PASS — bounded direct message delivery and runtime ACK**  
**Scope:** Goal Memory MCP Lab transport experiment only; not production Goal Memory acceptance.

## Executive summary

> Historical result only: the 3/3 ACK result establishes basic delivery and correlation. It is not a throughput or resource-efficiency benchmark and is not an endorsement of the current Base64 bridge.

A live Kaggle worker established an authenticated outbound WebSocket connection to the Goal Memory MCP Lab. While that worker was connected, ChatGPT invoked the Lab's `send_payload` MCP tool three times. Each call returned a matching runtime ACK with the same message ID, sequence number, byte count, SHA-256 digest, and worker connection generation. The worker then completed normally and wrote an independent JSON receipt containing the same three message records.

This demonstrates a working **ChatGPT MCP → attached Kaggle WSS worker → runtime ACK → ChatGPT MCP response** path for bounded payloads. It does **not** demonstrate that the production Goal Memory service, its durable memory store, or PostgreSQL is connected or ready.

## System under test

| Item | Observed value |
|---|---|
| MCP lab | Goal Memory MCP Lab |
| Lab build SHA | `4c2a094c1be1070adf41a4aaa2893536460cd54a` |
| Transport | MCP Streamable HTTP + authenticated outbound Kaggle WSS |
| Kaggle notebook | [zigomaro/goal-memory-mcp-lab-kaggle-wss-worker-20270101](https://www.kaggle.com/code/zigomaro/goal-memory-mcp-lab-kaggle-wss-worker-20270101) |
| Kaggle notebook version | `5` |
| Worker WSS endpoint | `wss://identity.kenigevents.ru/goal-memory-lab/kaggle/ws` |
| Kaggle run ID | `kaggle-04efc20a64924caa9c2efb74a6859035` |
| Runtime incarnation | `815cfbdd0871451fa213e2a97d54c98a` |
| Worker connection generation | `2` |
| Worker start | `2027-01-01T20:53:51.956060+00:00` |
| Worker finish | `2027-01-01T20:55:47.527637+00:00` |
| Runtime | Python `3.13.18`, Linux Kaggle batch runtime |
| Kaggle runtime internet flag | `true` |

The worker connected successfully before the three sends. The Lab reported `kaggle_worker_connected=true` and `worker_connection_generation=2` during the live connection.

## Test procedure

1. Publish and start the Kaggle WSS worker notebook (version 5).
2. Confirm that the MCP Lab reports an attached worker and capture its connection generation.
3. From ChatGPT, encode each bounded UTF-8 test message as Base64 and invoke `mcp__Goal_Memory_MCP_Lab__send_payload` directly for sequences 1–3.
4. For each invocation, inspect the tool response and its matching runtime ACK.
5. After worker completion, retrieve `mcp_to_kaggle_receipt.json` as a separate audit artifact and independently recompute the recorded message byte counts and SHA-256 digests.

The payload send calls themselves went through the **DevCoveer-hosted Lab MCP service** and then the live WSS worker. Lab MCP was a user systemd service on DevCoveer2, listening at `127.0.0.1:7321`; thus DevCoveer was in the application data plane, not merely in Kaggle setup/readback. Its `send_payload` handler decoded the MCP Base64 argument, hashed the raw bytes, re-encoded them into the WSS JSON frame, sent the frame and awaited the Kaggle ACK. This corrects the earlier mistaken attribution.

## DevCoveer resource receipt (added 2027-01-02)

This successful send interval occurred inside process PID `2514157` belonging to DevCoveer2 user unit `goal-memory-mcp-lab.service` (unit start `2027-01-01T20:30:02Z`, unit stop `2027-01-01T21:27:23Z`). The systemd cgroup stop receipt reported:

- CPU consumed: `11.627 s` over `3,443.484 s` elapsed lifetime (mean `0.3377%` of one logical core across the **whole lifetime**, not per payload).
- Memory peak: `76.1 MiB`.
- Swap peak: `56.5 MiB`.

These totals include idle time, startup, WSS connection handling, MCP requests and other lab activity. They do not isolate the three successful sends. The three messages totaled 374 raw bytes and 504 Base64 characters. No service RX/TX byte counters, per-request CPU/timing or stage-specific latency were collected. Treat this as proof of DevCoveer involvement and a coarse unit-level resource receipt, not a throughput or per-message cost benchmark.

## Direct delivery evidence

All three tool calls returned `status=delivered`; every nested ACK returned `status=received`. The ACK fields matched the submitted message metadata exactly.

| Sequence | Message ID | Bytes | SHA-256 | ACK |
|---:|---|---:|---|---|
| 1 | `gmlab-e2e-001` | 112 | `a0d164351e0a959a76cc1b2eb07e25aa3f48c6a0511a976dca7a16fb2400e015` | `received` |
| 2 | `gmlab-e2e-002` | 130 | `6c571e376ecc08ba0538d3eb897bf8f0327166b18d9414c8d4d2169b1b7fe238` | `received` |
| 3 | `gmlab-e2e-003` | 132 | `dd5daa8fe20a4afa59988f53e3067ab9d73cef030edde22f867ff2bcd5811b0f` | `received` |

For each ACK, the following values matched the corresponding send: `connection_generation=2`, `message_id`, `sequence`, `byte_count`, and `sha256`. All three sends reported `duplicate=false`.

The sequence-1 payload was:

```text
CHATGPT_TO_KAGGLE|2027-01-01T20:55:38.677Z|nonce=gmlab-live-e2e-20270101-001|direction=ChatGPT-to-running-Kaggle
```

The acceptance evidence retains the exact byte counts and digests for sequences 2 and 3; their plaintext bodies are not reproduced in this report.

## Independent worker receipt

The completed worker reported:

- `status=complete`
- `protocol=goal-memory-lab.kaggle-wss.v1`
- `expected_messages=3`
- `received_messages=3`
- three received records, all with `status=received`
- `receipt_sha256=48981354ba34f9043fce9e44fbbd2fe95e620e15b152919fe9a66cbfcee3f177`

The worker log emitted `kaggle_wss_receipt_written` with `message_count=3` and the same three message digests. A separate local verification recalculated the decoded byte counts and SHA-256 values for all three receipt records; all six checks (three byte counts and three hashes) matched.

The retrieved receipt file `mcp_to_kaggle_receipt.json` had SHA-256:

```text
8bc3feeedb92739884e248782585027779ad225e58a6513a08d51e78281bd87f
```

The Kaggle kernel's final status was `KernelWorkerStatus.COMPLETE`.

**Readback boundary:** each runtime ACK was returned directly to ChatGPT through the MCP call. The JSON receipt file itself was retrieved afterward using Kaggle CLI as an independent audit corroboration. A direct MCP operation to fetch the completed receipt artifact was not part of this experiment.

## Earlier attempts and reconciliation

- An earlier worker execution (notebook version 4) connected but could not complete the message test because `send_payload` was not present in the exposed MCP tool registry at that time. It waited for 780 seconds and ended with `TimeoutError` at `2027-01-01T20:48:15.566025+00:00`. This run is a failed setup attempt, not a transport failure of the successful version-5 run.
- After the tool registry was refreshed, `send_payload` became available. A new worker execution (version 5, run ID above) completed the three-message test successfully.
- A separate endpoint probe against `/goal-memory-lab/mcp` returned HTTP 403. That was the wrong path for this worker protocol and is not the worker endpoint tested here. The successful worker used `/goal-memory-lab/kaggle/ws`.

## What this proves

- The Lab can hold an authenticated outbound WSS worker connection from a Kaggle batch runtime.
- ChatGPT can send bounded Base64 payloads through the MCP `send_payload` operation to that live worker.
- The worker receives the messages and returns correlated acknowledgements through the MCP response.
- Message identity, ordering metadata, byte count, and payload integrity can be checked using SHA-256.
- A worker-side completion receipt independently corroborates the three received records.

## What this does not prove

The Lab's `lab_info` response explicitly reported:

| Capability | Observed status |
|---|---|
| `kaggle_worker_connected` | `true` during the test; `false` after the completed worker disconnected |
| `production_goal_memory_connected` | `false` |
| `postgres_connected` | `false` |
| `rkb_connected` | `false` |
| `payload_storage` | `memory_only` |
| `delivery_unknown` | `false` at the final check |

Therefore this experiment does not establish production Goal Memory connectivity, PostgreSQL connectivity, persistence, indexing, authorization against production identities, recovery after process restart, or production readiness. It validates the bounded transport and acknowledgement path only. The Lab's in-memory payload storage must not be mistaken for durable Goal Memory storage.

## Recommended next acceptance step

Add a bounded MCP-side receipt retrieval/readback operation, then repeat the test with a newly started worker and verify that ChatGPT can retrieve and validate the completed worker receipt through MCP without using Kaggle CLI for artifact readback. Only after that, run a separate production integration acceptance against the provisioned Goal Memory runtime and its Goal Memory-owned PostgreSQL target; keep that acceptance distinct from this lab transport result.

## Evidence identifiers

- Notebook: [Kaggle worker notebook](https://www.kaggle.com/code/zigomaro/goal-memory-mcp-lab-kaggle-wss-worker-20270101)
- Kaggle run: `kaggle-04efc20a64924caa9c2efb74a6859035`
- Runtime incarnation: `815cfbdd0871451fa213e2a97d54c98a`
- Worker connection generation: `2`
- Worker receipt digest: `48981354ba34f9043fce9e44fbbd2fe95e620e15b152919fe9a66cbfcee3f177`
- Retrieved receipt file digest: `8bc3feeedb92739884e248782585027779ad225e58a6513a08d51e78281bd87f`

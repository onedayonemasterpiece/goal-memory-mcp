# GM-0006 — RKB BgeQueue and admission pattern audit

**Task:** GM-0006 (P0), bounded source audit  
**Launcher job:** `76a68f68-c5f8-4d85-92b0-9802d98c8417`  
**Date:** 2026-12-29  
**Goal Memory HEAD at inspection:** `fb58caf01deaaf2cc3b2823e5ce489fed6cc1e12` on `main`; pre-existing owner/window edits were preserved.  
**Donor pin:** `onedayonemasterpiece/regional-knowledge-base` `main` = `0330455890973d446295d96180c8175ac4aa793f` (2026-12-29T00:47:46Z). All source reads below refer to this immutable commit.

## Finding

RKB has one cohesive RKB-owned BGE path: a durable SQLite run/job ledger (`BgeQueue`), a bounded in-process `SharedReadAdmission`, one authenticated WSS channel/controller and a long-lived worker process that loads a pinned BGE-M3 encoder once and retains it across socket reconnects. Durable job/claim/result state, socket connection-generation fencing, and actual compute-resource claim/release are explicitly separate.

These are **patterns only**, not a shared Goal Memory runtime. No general cross-repository producer/plugin registrar was established. Actor registration and broker routes are coupled to RKB authorization and domain commands. Goal Memory must not enqueue into RKB SQLite, register itself in RKB admission, or depend on RKB WSS/worker/model/PG/Dataset. It owns its own PG and runtime. Reuse only independently verified generic host APIs; otherwise adapt the smallest required invariants inside Goal Memory.

## 1. Pinned source inventory

| Donor source | Blob SHA | Relevant contract |
|---|---|---|
| `src/regional_knowledge/bge_queue.py` | `013545bd35fd0b426578cb48a74e4402d5285c78` | `BgeQueue`: SQLite schema, enqueue/claim/complete, run leases, rotation and provider reservation |
| `src/regional_knowledge/bge_admission.py` | `51c5a928917df92d86b8af36c53a6091ba1f0142` | `SharedReadAdmission`: typed actors, fair admission, compute permits and resource reconciliation |
| `src/regional_knowledge/bge_channel.py` | `32690e52db3ea39f9c077d513325a8ca75b27293` | Existing authenticated WSS route, attachment generations, result ACK |
| `src/regional_knowledge/bge_broker.py` | `6e48cc7c8d9b7cda9f9f6736bb959ba2d84d11dd` | Fixed HTTP heartbeat/claim/complete/activation routes |
| `src/regional_knowledge/kaggle_compute_contract.py` | `c684f7035ef6bb5f917fb397f2b22cda76253c08` | Worker lease and admission capacities |
| `src/regional_knowledge/kaggle_worker_query.py` | `bbd83bcfe994271e38cc7c8f3154f918c224fa27` | Injected typed query handler; caller owns model/pool lifecycle |
| `scripts/production/bge_kaggle_worker.py` | `432f1a77d03f6a9c140ee7de417682d6c53ac849` | Pinned BGE-M3 loading and worker entrypoint |
| `scripts/production/bge_wss_transport.py` | `174ca1b5940e6bdf04e978c34ea527cafaac5e8f` | Resident encoder, reconnect, dispatch, ACK/release |

## 2. Queue, idempotency and claims

`BgeQueue` is an RKB-consumer-owned SQLite queue, not its PG store. Its module contract states that only authorized text supplied by the consuming service enters it; worker credentials are run-bound and workers receive neither DB nor object-store credentials. Schema setup uses WAL, bounded indexes and serialized additive migrations; the DB directory/file have private permissions.

Key behavior in `bge_queue.py`:
- `enqueue(actor, idempotency, texts, kind, identity)` validates a narrow one-text job contract. Unique `(actor,idempotency)` returns the same job for an exact replay and rejects a different payload under the same key. With shared reads enabled, queries use ephemeral admission rather than this durable route.
- `claim(..., connection_generation)` requires the exact authenticated run/current attachment, refuses a second live claim on that run and creates a per-claim token/lease. A compute-only helper can claim only explicitly marked vector jobs, not the writer's ordinary document backlog.
- `_claim_specific(...)` is the shared-admission path for a previously selected authorized durable job. A still-live assignment is resumable after controller restart with its same claim/job identity; it is not recreated as a second attempt.
- `complete(...)` validates space, run and claim authority and returns accepted/duplicate/stale-style outcomes rather than creating a second terminal result. Claim and run leases are bounded; maintenance requeues expired non-terminal claims under its explicit state rules.
- The ordinary legacy claim query orders RKB queries before documents. Shared admission uses typed actor/context projections and indexed per-actor pending-head lookups, so one actor's large legacy tail does not hide another trusted actor's head.

This is a fixed RKB domain surface, not a general external producer registration contract.

## 3. Admission capacity and fairness

`SharedReadAdmission` is documented as internal RAM admission owned by the existing BgeQueue WSS controller. It does not own model, transport, dispatcher or caller identity authority.

Pinned `kaggle_compute_contract.py` values: `JOB_SECONDS=180`; `MAX_PARALLEL_ORIGINAL_PAGE_READS=22`; `MAX_PARALLEL_OTHER_READS=8`; total reads 30; resource release receipts 31 (one document claim may finish beside the reads). These are separate classes on one existing worker—not additional workers or 30 notebooks.

`begin_read` validates a typed query and verified authority, the current attachment generation and a caller-independent compute-claim identity. It bounds pending waiters. Original-page requests have a deferred queue deadline: waiting behind a full page-render pool does not consume their actual worker-execution budget. Dispatch separately checks page and ordinary-read capacity.

Scheduling is person-first, then dialog-level: many dialogs cannot multiply one person's share; dialogs rotate within a person's turn; after a bounded read streak an eligible durable document turn is forced. Production default `max_read_streak=8`; the focused test fixture sets 3. Neither threshold is a Goal Memory requirement. Actor/context registration is typed and bounded (document actors, command actors and editorial documents have separate boundaries), not an arbitrary producer API.

## 4. Durable ACK is not resource release

A document result may be committed in SQLite while its compute slot remains occupied. Conversely, worker compute can finish and release the slot while the channel still owes `RESULT_ACK`. RKB keeps these debts separate:

- `complete` commits/reconciles the durable result; channel code sends `RESULT_ACK`.
- `resource_released` validates an exact descriptor: run, runtime incarnation, current connection generation, resource kind/id, compute claim and original dispatch generation. Duplicate release is idempotent; stale/unknown descriptors are rejected.
- `durable_result_settled(job_id, claim, status)` clears document result/ACK debt separately. DB commit alone does not permit the next document dispatch; eligible reads may continue while that ACK is pending.
- After reconnect, a new socket generation cannot erase old compute debt. The controller requests a fresh ordered resource probe. A representative busy response does not inventory all work; an unverified idle report cannot clear retained claims. The worker replays exact unacknowledged releases before an idle probe establishes a new baseline.
- Cancellation, consumer timeout or socket loss does not prove native compute or PG rollback/cleanup ended; actual release/reconciliation does.

The channel has separate `RESULT_ACK` and `RESOURCE_RELEASED` frames. Neither should be conflated with Goal Memory's PG commit or MCP transport response. Goal Memory's append receipt, transport ACK and embedding-resource release need distinct state transitions in its own runtime.

## 5. Resident model and compute owner

`bge_kaggle_worker.py` validates the prepared model inventory and pinned runtime, loads BGE-M3 via `load_encoder/_load_model`, wraps it as a resident encoder and passes the loader to the WSS transport. `BgeWssTransport._load` stores the encoder on the long-lived transport instance; forwards use that encoder. Its module contract says encoder load/forward survive reconnect; it reconnects the same process/model and preserves only an unacknowledged exact result for replay. Reconnect is not a new job, worker or model.

`KaggleWorkerQuery` is an injected typed handler; its docstring leaves pool/model lifecycle to its caller and creates no separate model/pool/transport/identity authority. The compute helper reservation is explicitly distinct from the writer slot: stable provider ref is idempotent, writer notebook refs are rejected, writer pointers do not change, and helper jobs are limited to vector work without a PG writer expectation.

## 6. Provider ambiguity and retry

RKB persists `dispatching` with a stable provider reference before provider submission. An ambiguous response is reconciled against that same provider-owned run, not retried as an unknown second launch. A new helper run is permitted after a known pre-submission rejection (failed launch with no provider version) or exact terminal receipt; uncertain execution retains the original reservation. Local lease expiry is not proof that provider compute stopped; exact native terminal evidence is the release authority.

RKB also has `MAX_STARTUP_FAILURES=3` and its own idle/rotation limits. These are donor operational policies; Goal Memory must derive its own budgets from its runtime/workload. Existing run/successor rotation is handled by the existing queue/control owner, not a second scheduler or recovery controller.

## 7. Goal Memory implications

Transfer only the generic invariants into GM-0014 and downstream work:

1. One explicit Goal Memory runtime/PG/indexing owner; no binding to RKB queue, WSS, SQLite, BGE-M3 process or Dataset.
2. Durable operation/task identity, payload hash, attempt/revision and receipt belong in Goal Memory's canonical store; short-lived resource permits belong to its own runtime and must not become a second task database.
3. Define bounded resource classes and a fairness policy from Goal Memory's workload. Distinguish queued demand, active claims and completed results.
4. Fence claims/releases by Goal Memory's own DB/runtime generation and exact attachment/claim identity; reconcile same claims after reconnect.
5. Keep PG commit/receipt, transport ACK and actual compute release distinct. A lost ACK is reconciled from the same durable operation; caller cancellation does not prove resource release.
6. Retry ambiguous provider submissions only after known not-submitted evidence or exact terminal proof; do not treat a timeout as a stop receipt.
7. If the chosen Goal Memory architecture has an embedding worker, pin its model artifacts/version, load one resident model in the selected owner and preserve it across reconnect only within that supported lifecycle. Do not copy donor capacity constants without measurement.

This source audit does **not** justify another queue, broker, daemon, worker, scheduler or recovery service. GM-0014 must choose the simplest Goal Memory-owned topology; GM-0307 is already its indexing/admission implementation task and GM-0506 its own throughput/fairness verification.

## 8. Test inventory and evidence level

These tests exist at the pinned donor commit. Existence/source inspection is not a test PASS.

| Test file (blob SHA) | Source-identified coverage |
|---|---|
| `tests/test_bge_admission.py` (`3da26f129e64b50124c6b9383e19b6046f31fc03`) | Person/dialog fairness; forced document progress; 8 concurrent reads and 22 page slots plus 8 ordinary-read reserve; durable result vs compute release; result ACK vs next document; reconnect/probe/replay; same claim after controller restart. Header says synthetic identities/compute stub, no providers. |
| `tests/test_bge_queue.py` (`90095c33894e55246392118804e583f2db9f840c`) | Atomic start/replay; query-before-document; lost-result fencing; idle/rotation drain; finite known startup-failure budget; provider reservation until terminal receipt. |
| `tests/test_bge_channel.py` (`f69f57102068296a9617931abfd3249eab47c655`) | Committed result replay is duplicate; queue receipt/waiter/lost-ACK; lost dispatch resumes same claim; stale buffered dispatch dropped. |
| `tests/test_bge_shared_channel.py` (`75315863b6225c78b9b2b75812ca881d4b250468`) | Query result does not free compute; exact resource probe/reconnect; resource release separate from durable ACK; old socket fencing; unknown aggregate debt blocks stop. |
| `tests/test_bge_shared_worker.py` (`a1e25cf8cf17590b426b3ac3f820680cb3159c92`) | Synthetic peer/encoder cancellation, cleanup debt, exact release replay, eight-read pipeline, pending result resync and document-forward reconnect. Header says no provider, model or PG. |
| `tests/test_bge_compute_slot.py` (`092361a01264c3928de983db060b6ecd467b73bc`) | Helper does not replace writer or take ordinary document; retry only after known pre-submission rejection; no DB/writer expectation; helper vector socket path. |
| `tests/test_bge_broker.py` (`36d574220a32f3396fd73f063b49fb71a908b712`) | Fixed broker route credentials/payload and parked-successor behavior. |

**Execution status:** no donor tests were run. No Kaggle notebook, Dataset, live provider, PG instance, actual BGE model or production worker was invoked. Source inspection and test inventory do not prove provider availability, throughput, permissions, production readiness or Goal Memory acceptance. Synthetic donor fixtures are not live evidence.

## 9. Automatic task-discovery disposition

The material gaps map to current canonical tasks; no duplicate ticket is justified:
- **GM-0014:** independent Goal Memory runtime architecture; this audit is its admission/worker input.
- **GM-0015:** Goal Memory-owned runtime adapter after GM-0014.
- **GM-0016 / GM-0501 / GM-0502:** local contract and fault coverage for runtime, commit/ACK and reconnect using injected test fakes, not RKB live services.
- **GM-0104:** Goal Memory append/search flow and separate commit/ACK/release semantics.
- **GM-0307:** Goal Memory-owned indexing/admission implementation; it already rejects registration in RKB queue/dependency on its worker/model.
- **GM-0506:** Goal Memory-specific measured throughput/fairness.

No independent unresolved requirement emerged outside these task scopes; no new task ID was created. Donor limits/retry numbers are not promoted into Goal Memory requirements.

## 10. Acceptance and next action

GM-0006 is accepted as a **source-grounded donor pattern audit** at RKB commit `0330455890973d446295d96180c8175ac4aa793f`. Acceptance covers the pinned source inventory, behavior summaries, test inventory, Goal Memory non-reuse boundary and existing-task disposition.

**Not proven:** Goal Memory executable code, its queue/worker, live Kaggle/PG operations, production embedding runtime, performance, restore, deployment or ChatGPT connection.

**Next READY task:** GM-0007 — RKB Dataset/PG recovery pattern audit. Keep GM-0014 OPEN until GM-0007 is accepted; overall Goal Memory goal remains incomplete.
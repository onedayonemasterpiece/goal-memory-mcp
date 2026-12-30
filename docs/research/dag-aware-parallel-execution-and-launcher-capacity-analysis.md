# DAG-aware parallel execution and Launcher capacity — GM-0570

| Field | Value |
|---|---|
| Task | GM-0570 — [ANALYSIS] |
| Result | Accepted source-grounded analysis; architecture and implementation remain open |
| Canonical repository | onedayonemasterpiece/goal-memory-mcp |
| Canonical source branch | main |
| Source checkpoint | 8380d200f82cf88ed977072f1d3614d0d769f72d (2026-12-30) |
| Observation window | 2026-12-30 19:14:12–20:14:12 UTC; latest fleet snapshot 20:14:12.538Z |
| Main consumer | recurring Goal coordinator, Task selector/executor, optional child-dispatch adapter |
| Next task | GM-0571 — [ARCHITECTURE] DAG-aware parallel Task execution and capacity-aware Launcher dispatch |
| Verification boundary | read-only design/operational analysis; no code, configuration, child dispatch, PG/Kaggle operation or deployment changed |

## 1. Executive conclusion

Goal Memory should derive candidate parallel work from its one canonical project-wide Task DAG, then admit only work whose Task revisions, prerequisites, role claims, physical workspaces and shared external resources are demonstrably independent. The runnable frontier is a read-only projection of current canonical state, not another queue or persisted graph.

The live Launcher evidence changes one important assumption: the local send/browser stack is serialized, but model execution across already-delivered chats can overlap. In the 60-minute fleet sample, the activity log contained 37 jobs with model-start timestamps. Reconstructing intervals from each model start to its recorded finish (or the observation boundary for still-running jobs) showed a peak of **6 concurrent model intervals on desktop/Маяк**, **9 on Фрегат**, and **14 across both profiles**. The desktop peak was at 19:12:45.464Z; the Fregat peak was at 19:26:44.029Z. These are observed overlaps in one sample, not sustained-capacity guarantees, a safe-write guarantee, or authorization to route new non-book work to Fregat.

The native interfaces currently expose no verified per-Goal active-stream cap, shared Launcher-wide cap, per-device model-capacity reservation, or atomic capacity permit. chatgpt_goal_set supports multiple lanes but pins every lane to desktop/Маяк; chatgpt_start stores local batches and sends new non-book work through Маяк; chatgpt_coordination_set only emits reminders. Fregat's four slots are book-import slots and do not establish non-book capacity. Therefore this analysis does **not** recommend changing lane counts, starting more children, raising a numerical cap, or using Fregat as a fallback.

The smallest safe direction for GM-0571 is:
1. keep the recurring Goal lane as the mandatory serial-progress and periodic catch-up path;
2. compute a parallel candidate frontier from the canonical all-of DAG and current Task/Goal revisions;
3. serialize only conflicts identified by existing role-claim, worktree/write-target and external-resource evidence;
4. dispatch optional children through the existing Launcher only after atomic task/role claim, stable request identity, resource admission and delivery reconciliation are implemented and tested;
5. treat per-Goal policy and host-wide/device capacity as separate authorities; do not model an observed activity-log count as a reservation;
6. measure accepted checkpoints and work units, not open windows, preloaded jobs or prompt count.

No additional task is warranted by this analysis. The required implementation/test/live-acceptance areas are already owned by GM-0407, GM-0409, GM-0413, GM-0501, GM-0505, GM-0506, GM-0512 and GM-0518, with identity, role claims, worktree continuity and plan refresh owned by GM-0105, GM-0210, GM-0404, GM-0406 and GM-0556/0557/0558. GM-0571 owns the next architecture decision and must decide whether to extend one of these existing owners or make a single narrowly scoped implementation follow-up after independent acceptance.

## 2. Source and evidence ledger

### 2.1 Canonical Goal Memory sources

All Goal Memory source files below were fetched from the default branch without a historical ref during this window. The blobs are the exact revisions analyzed.

| Source | Current main blob | Relevance |
|---|---|---|
| docs/IMPLEMENTATION_TASK_REGISTER.md | bb609decc0ec039bd13b424b3b9a3103e99c9c2c | GM-0570 packet, dependency/status verification and existing owner map |
| AGENTS.md | 4a141198c2aec531f0ab02b781ee700efbe7bc6c | canonical register, preservation, evidence and automatic task-disposition rules |
| docs/TASK_WINDOW_CONTRACT.md | 6a439ee048a8a8aeb587fdfa43071efde03f2e53 | short-window execution and closeout contract |
| docs/design/goal-execution-mode.md (GM-0100) | dcc2cc101cb44825e04fff19e2940a22f44cdbc3 | recurring serial executor, optional child dispatch, overlap and throughput semantics |
| docs/design/dispatch-and-schedule-contract.md (GM-0106) | 6219023a7ab835060569ded8cf75704e7e28d139 | native Launcher route, request identity, device policy, catch-up and native status distinctions |
| docs/design/task-lifecycle-contract.md (GM-0105) | 95b0331927b61efd01898751953bbad8ed2b2e3b | canonical Task DAG/readiness, attempt, checkpoint, claim and replay semantics |
| docs/design/canonical-record-mapping.md (GM-0102) | 87ff34b5495dd38023a1febc9a9cff059f1d6d60 | one Goal Memory-owned domain store; one project-wide Task Register/DAG |
| docs/design/role-attempt-checkpoint-mapping.md (GM-0210) | 7ec9b4293051381a02e2dbe38a63212cfd21bfd9 | atomic role-claim/attempt/checkpoint mapping and one-winner CAS boundary |
| docs/design/worktree-contract.md (GM-0107) | f8e5b82b7c6a8b233826f3de5866c4df198890f2 | logical role-to-physical-worktree binding and dirty-state preservation |
| docs/design/cross-goal-task-ownership-and-dependency-model.md (GM-0527) | f6f5a33935ffcb1e1943271775289f5a2ad1f690 | one project-wide acyclic all-of DAG, including cross-Goal edges |
| docs/design/goal-milestone-and-run-coverage-contract.md (GM-0530) | bbb88ab72521f9357d95dcb447f42329a2b048ab | outcome-first decomposition, selected alternatives, milestones and real run coverage |
| docs/design/closed-loop-goal-execution-contract.md (GM-0551) | a85149b4e5c69eb2359891f736da2a6d4f5b7a13 | liveness, outcome review and blocker-unblocking over existing records |
| docs/research/recurring-gap-analysis-and-outcome-traceability-audit.md (GM-0556) | 65c6533f82ea630b4b5c947bd8d0a3ee9c73aba1 | recurring gap/lineage audit and known runtime implementation gaps |
| README.md | 2173a01f800638bba3d4fb3b6d06832345539bfa | current runnable MCP shell and synthetic/live verification boundaries |

The accepted contracts are design authority, not proof that the described Task/DAG/claim/dispatch behavior is already executable. GM-0556's source audit identifies the runtime domain tool registry at its audited checkpoint as only goal.bootstrap; Task persistence, task.next, goal.review and recurring gap analysis remain implementation work. The README also explicitly distinguishes synthetic adapter tests from target-owned PG, issuer, deployment and readiness evidence.

### 2.2 Approved skill and operating constraints

The current approved source onedayonemasterpiece/codex-devcoveer-mcp/main/skills/devserver-simplicity/SKILL.md was fetched as blob dbc6271eecf2ba12a261bdcf6f009424cc432412. Its applicable rule is reuse-first: justify each new mode, state, flag, retry, limit, queue, gate or recovery path with a concrete failure and show why the existing mechanism cannot handle it. Here the observed gap is a missing verified admission/claim integration, not missing scheduler infrastructure. No new queue, scheduler, broker, timer, lease, lock manager, worker, service or recovery controller is proposed.

The approved skill directory was inspected. This task is source/operational analysis, not a live incident investigation, new service integration or agent handoff; no other skill trigger matched. The current repository instructions and task-window contract were also read.

### 2.3 Live Launcher evidence captured

The connected Task Launcher was used read-only. Exact observations:

| Observation | Result | Interpretation |
|---|---|---|
| Fleet activity | 60-minute window ending 2026-12-30T20:14:12.538Z; 47 timeline rows; 37 with model_started_at | model intervals can be reconstructed from timestamp receipts |
| Per-profile overlap | desktop peak 6 at 19:12:45.464Z; Fregat peak 9 at 19:26:44.029Z | observed simultaneous model executions, not a configured capacity |
| Combined overlap | peak 14 across two profiles in this sample | an observation only; not a hard cap or stable throughput result |
| Goal Memory Goal | enabled=true, state=active, interval=20m, device=desktop, updated_at=20:11:14.997Z | one active recurring coordinator lane remains configured |
| Goal Memory lane | lane=main; run_count=128; last_started_at=20:11:14.997Z; next_launch_at=20:31:14.997Z | registry counter and schedule, not accepted work units |
| Current window | Launcher job 33a38926-e722-46f6-95d4-4d5ede1f555a; model_started_at=20:11:18.598Z; model_status=progress | current execution receipt; not task acceptance |
| Recent Goal Memory windows | job 2d8be483: model 19:09:15.982–19:34:41.842 (25.4m); job 9ef119f2: 19:29:58.812–19:41:38.413 (11.7m); job be916576: 19:50:37.124–20:04:52.537 (14.3m) | the first two model intervals overlap by about 4m43s; a 20m cadence does not serialize long model windows |
| Desktop / Маяк | online; active and installed revision 2217bf421a7f0f70f3e818aa74da27f4e1242010; manifest 0.4.1; runtime_integrity=ok; book_slots=0 | current non-book target is available at observation time |
| Fregat | online; same active/installed revision; runtime_integrity=ok; book_slots=4; idle_now=true at observation | four slots are explicitly book-import capacity, not generic non-book capacity |
| Claimed jobs | 7 at the fleet snapshot; each job's local preload state must be reconciled by exact job | claimed may mean durably preloaded and not delivered yet |
| Shared book queue | 0; book_power target_books=4, active_books=4, active_by_device desktop=0/Fregat=4, productive_books=0 over 8m | book-import subsystem telemetry; not general Goal/Task admission |

The exact Goal Memory Goal status receipt and activity log were read in the current window. No launcher start/continue/retry, Goal update, device change or coordination mutation was performed.

### 2.4 Important interpretation of Launcher behavior

Two distinct stages must not be collapsed:

1. **Dispatch/browser stage.** The current chatgpt_start contract says Chrome fetches available tasks in batches (up to 16), places them in its durable local stack and executes that stack serially without a Relay round-trip between tasks. New non-book starts and persistent Goals are routed to desktop/Маяк. scheduled_at preloads are held locally until due.
2. **Model execution stage.** Once individual chats have been delivered and model execution started, activity-log receipts show overlapping model intervals on the same profile. Serial UI/browser dispatch therefore does not imply that all previously started model turns finish before another delivered chat executes.

This explains how a local sender can be serial while the fleet still has multiple concurrent model runs. Neither fact proves safe parallel writes to one Goal Memory Task, one role target, one worktree or one external account.

A claimed job is not necessarily delivered: the native status contract explicitly defines it as a local preload when a future scheduled_at exists. For example, job 68ef43cc-e945-4b8a-b63a-b4468c815fee was claimed at 19:43:44.359Z for 20:18:00.167Z; chatgpt_task_status returned execution=not_started and instructed not to retry. Such records must not count as active model streams or completed throughput.

The activity summary's browser-action duration can include elapsed time for a claimed local preload before the scheduled delivery. Consequently, averages/p95 built across mixed claimed, sent and started rows are not clean browser-interaction latency measures. Use timestamped transitions and only compare like-for-like states.

## 3. DAG semantics: candidate parallel frontier, not a second scheduler

### 3.1 Canonical graph

The accepted GM-0102/0105/0527 model has one project-wide, acyclic, all-of dependency graph. A Task is one project-scoped WorkItem, may have one owning Goal and supporting Goal references, and has one current immutable revision. Cross-Goal dependency edges are allowed within that same project and must be checked across the full project graph, not only one Goal's local subset.

The graph is the authority for required Task prerequisites. Goal decomposition/milestone plans provide an outcome-first view and may contain alternative routes; those alternatives do not become simultaneous all-of blockers until a route is explicitly selected into the current Task revision/dependency representation. A convergence Task must wait for every selected required predecessor to be ACCEPTED and every required current input to be available.

### 3.2 Read-only runnable frontier

The candidate frontier is computed from a coherent current snapshot and is never persisted as a second queue:

1. Start from the current Goal revision, mandatory criteria/guardrails and selected plan/decomposition revision.
2. Read current Task revisions and the entire project dependency graph.
3. Consider only Tasks whose required predecessors are ACCEPTED and whose required inputs/artifacts are available and current.
4. Exclude terminal/superseded revisions, stale plans, unauthorized scope and Tasks with unresolved current attempts/claims that already own the same write target.
5. Apply the existing role/capability recommendation as advisory input; it is not a claim or permission.
6. Apply current role-claim, workspace and shared-resource eligibility. A candidate is dispatchable only if the existing mutation path can atomically claim the exact Task revision and relevant role/write target.
7. Order the remaining candidates by Goal outcome criticality and critical-path urgency, then by age/fairness and value/risk reduction. The ranking is a selection projection, not a new persisted priority queue.
8. Dispatch no more than the verified available capacity permits; where capacity is unknown or not reservable, continue the recurring serial path.

An unresolved prerequisite blocks only its descendants. It does not globally block an independent branch. A failed/interrupted execution attempt does not terminal-fail the logical Task: reconcile the exact native receipt and resume the existing Task according to GM-0105.

### 3.3 Critical path and alternatives

Critical-path priority is not equivalent to serializing the entire project. Required predecessor chains and convergence joins remain ordered; unrelated branches can overlap when ownership and physical resources are disjoint. A candidate alternative route should remain a planning choice until selected; dispatch must not start every alternative merely because it exists. Once one route is selected, its required tasks and join conditions become part of the current DAG/plan revision.

The minimum useful scheduler output is thus a snapshot of: eligible Task revision, accepted predecessor revisions, missing/ready inputs, next proof/output, responsible role suggestion, current claim/attempt, preferred workspace, shared resource conflicts and reason for exclusion. The current runtime does not yet expose this as a verified operational tool.

## 4. Safe execution independence and resource conflicts

Different Task IDs, different Goal IDs or different prompts do not prove execution independence. The relevant unit is the actual write target/resource.

| Resource dimension | Safe parallel condition | Conflict disposition |
|---|---|---|
| Task revision / role claim | distinct current Task/role targets, or one atomic winner for a shared accountable target | one writer; re-read claim/attempt and use another independent Task |
| Repository / branch / worktree | isolated addressable worktrees or disjoint write paths with exact HEAD/dirty-state evidence | serialize overlapping files/branch refs; preserve dirty/untracked changes |
| Goal Memory PG | operations are transactionally independent and use separately authorized records/constraints | rely on PG transaction/unique constraints; do not add a resource lock service |
| Migration/schema changes | independent migration targets are not normally assumed; one ordered migration frontier | serialize schema/migration writers |
| Kaggle kernel / runtime | different authorized kernels/runs with known notebook/source pins and separate mutable artifacts/resources | serialize on one kernel or uncertain same run; reconcile exact operation before retry |
| External provider/account | distinct authorized account/tenant/quota or read-only requests within a proven limit | serialize shared stateful account/side effect or respect provider admission |
| Credentials/secrets | per-action least privilege and independently authorized credentials; secret values never copied between tasks | do not share credentials as a shortcut; keep the affected integration blocked/read-only |
| Rate limit / cost / quota | available authoritative permit or provider feedback supports concurrent calls | throttle/serialize only the affected quota pool; do not infer a permit from a dashboard sample |
| Data/artifact handoff | immutable version-pinned outputs and explicit producer→consumer dependency | consumer waits for producer acceptance/readback and exact version; no unpinned shared mutable output |

The accepted Task/role mapping already provides the right transaction boundary: task.start re-reads current Task revision, dependencies, applicable owner requirements and current claim; then uses conditional revision/CAS and uniqueness constraints to elect one winner, persisting claim, attempt and one domain-event/idempotency receipt in the same PG transaction. task.next remains read-only. A checkpoint is durable only after the output artifact is written to its canonical location and read back, then the checkpoint/event is committed.

Until the production implementation and overlap/fault tests prove this path, overlapping writes to the same Task/role target are not safe to dispatch. Do not compensate with a new lease, lock table, heartbeat service, timeout-driven takeover or process manager. The four dirty/untracked changes in the current development checkout are themselves a concrete example of why worktree state must be read before any write: this window left that checkout untouched.

## 5. Launcher capacity and admission ownership

### 5.1 What current interfaces prove

| Interface / observation | Established behavior | Not established |
|---|---|---|
| chatgpt_goal_set | one persistent Goal with up to 20 named lanes; every lane is pinned to desktop/Маяк; schedule/cadence is configuration | no per-Goal active-stream cap, no cross-Goal admission cap, no device reservation |
| chatgpt_start | native independent child start with request_id; local batch up to 16; new non-book starts to desktop/Маяк | no proof that queue depth equals model concurrency or that one local batch is parallelized |
| chatgpt_continue | continues an existing conversation/task | not a new independent Task dispatcher |
| chatgpt_coordination_set | opens/updates a reminder when agents have not reported; returns coordination state | does not start jobs and is not a task queue/dispatcher |
| chatgpt_activity_log | historical queue/device/activity/timing telemetry | read-only snapshot; not an atomic admission permit or capacity reservation |
| chatgpt_device_status / chatgpt_list_devices | profile online/integrity/revision and book slots | no general-purpose model capacity or safe non-book routing authority |
| native job status/reconcile | exact job identity and separate delivery/execution reports | job claimed or sent alone is not model start, checkpoint or Task acceptance |

### 5.2 Keep three limits separate

1. **Per-Goal active-stream policy.** This is owner policy: how many independent Task streams a particular Goal may have in flight. If a distinct limit is needed, GM-0571 should first determine whether it belongs on the existing versioned Goal execution configuration/revision. It must not be guessed from run_count, lane count or a sample maximum. No current Launcher tool field for this cap was found.
2. **Shared Launcher-wide admission.** This is host capacity policy shared by all Goals and job categories. A Goal-local counter cannot authoritatively account for other Goals, imports or independent jobs. No current callable read/reserve/set interface was found in the inspected Launcher contract.
3. **Per-device available capacity.** This is live host utilization/permission at dispatch time, distinct from configured maxima. A profile being online or idle at one observation, or having book slots, is not a model-capacity reservation.

Only the authority that owns a limit may configure it. Goal Memory may express a per-Goal policy; it cannot safely manufacture a global/device permit from a read-only activity snapshot. GM-0571 must decide whether a host capacity interface is necessary for the stated product outcome or whether optional child dispatch should remain conservative until a supported native permit exists. Do not pre-create a second capacity manager, quota database, worker pool or scheduling layer.

### 5.3 Device and fairness boundary

The current native contract permits new non-book starts and persistent Goal lanes on desktop/Маяк. It does not authorize rerouting them to Fregat. Fregat's four slots belong to the book-import mechanism. Therefore an idle Fregat observation does not justify a fallback route for Goal Memory children.

When several Goals compete for the same approved profile, the shared owner-controlled Launcher must remain the admission authority. Goal Memory's candidate order should protect critical prerequisites while avoiding indefinite starvation of older READY Tasks. Where admission telemetry or authorization is unavailable, preserve the serial recurring lane and the exact READY blocker; do not silently drop, switch device or claim available capacity.

## 6. Dispatch, event trigger and recovery

### 6.1 Recurring coordinator remains mandatory

One recurring Goal lane is the required liveness path. Each successfully started window must bootstrap/reconcile current Goal/Task/owner authority, select one highest-priority eligible READY or resumable Task (or one bounded decomposition task when no READY Task exists), do the work itself and save a durable checkpoint. It also provides periodic catch-up after an event is lost or unavailable.

The 20-minute interval is a configured wake-up cadence, not a hard upper bound on model duration and not an execution mutex. In this sample one Goal Memory model window ran for 25.4 minutes while its next window started before it finished. Atomic claim/attempt fencing is required; schedule interval alone cannot prevent overlap.

### 6.2 Optional child dispatch

An event-driven child start is optional acceleration, not a substitute for the recurring coordinator. The minimum safe sequence is:

1. A committed current Task revision becomes independently READY.
2. The current all-of dependencies and required artifact inputs are re-read.
3. An exclusive current responsible-role claim and the preferred-worktree/write-target guard are acquired atomically through the existing Goal Memory domain mutation.
4. The stable request identity is derived from project + Goal + Task + Task revision + dispatch attempt and is durably attached to the same Task attempt/provider-operation evidence.
5. Resource/device admission is verified through the authority that owns it.
6. Only the winning writer invokes native chatgpt_start with the exact approved device and stable request_id.
7. The exact job_id is read back and linked to the attempt. A matching chatgpt_report(status="started") is separate from delivered sent; checkpoint and accepted work remain further separate milestones.

A replay of the same logical attempt reuses the same request ID. needs_review, a lost response, claimed, sent without matching start, or unknown delivery must be reconciled by the original job/operation ID before any new effect. Launcher idempotency deduplicates replay of one request; it does not fence two different coordinators that generated different requests. The guarantee is at-least-once wake-up/dispatch attempts with idempotent delivery and reconciliation, not exactly-once execution.

### 6.3 Callback and event state

The inspected notifications included inactive historical subscriptions and an old undelivered coordination reminder with a connection failure. This does not prove that no separate Host→Launcher callback exists; it leaves the callback boundary UNKNOWN. Existing GM-0407/0409/0512 already own the adapter, duplicate/lost-response tests and live callback acceptance. No duplicate event-broker/callback task is required.

The next recurring pass is the catch-up path when a callback is missed, if the Goal remains enabled and Launcher/device/permissions/resources become available. chatgpt_coordination_set is reminder-only and cannot be treated as a child dispatch mechanism.

## 7. Laboratory and artifact-flow integration

GM-0565/0566 own laboratory-specific isolation, reproducible evidence, candidate selection and graduation. GM-0570/0571 own product-wide dispatch/capacity semantics. The shared rule should be:

- represent an experiment or prototype as a bounded ordinary Task with a falsifiable Problem/Hypothesis when appropriate;
- use existing claims, attempts, checkpoints and addressable worktrees to isolate independent writes;
- publish immutable, version-pinned outputs as durable artifacts;
- express required producer/consumer relationships in the canonical Task dependency/artifact contract;
- allow independent labs to overlap only when their physical worktrees, kernels, databases, provider accounts and quotas are disjoint or have an authoritative permit;
- serialize only the intersecting mutable resource;
- converge through explicit consumer Tasks and acceptance joins; never require every alternative/prototype to finish or enter the final product.

No lab registry, lab scheduler, second DAG or portfolio queue is needed. A source component or composition manifest is descriptive evidence, not permission to access the destination project/provider.

## 8. Throughput and distinguishing experiment

### 8.1 Metrics that indicate productive progress

| Metric | Definition | Evidence source |
|---|---|---|
| Schedule lag | actual matching model start minus scheduled_at | Goal registry + exact native job timeline |
| Delivery-to-start lag | model_started_at minus reported_at/delivery receipt | native job timestamps |
| READY age | current time minus time the current Task revision first became READY | canonical Task revision/status event |
| Active model concurrency | overlap count of model_started_at → model_finished_at intervals, split by profile and job category | native activity receipts; not queue depth |
| Productive-window ratio | started windows with a durable accepted/checkpointed work unit divided by all started windows | Task attempts/checkpoints + native job IDs |
| Accepted work throughput | accepted stable work units per elapsed wall-clock interval, with goal/category/resource stratification | canonical checkpoints and Task closeouts |
| Conflict/rework rate | starts refused for claim/workspace/resource conflict; stale writes and repeated work units | domain mutation results, incidents and checkpoint lineage |
| Resource saturation | admission denials/backpressure and time blocked by the owning resource | authoritative host/provider capacity receipts |

Do not count prompts, open chats, claimed preloads, lane count, model windows, commits or started jobs as accepted throughput. A delivered message and even a completed window are not Task acceptance.

### 8.2 Smallest falsifiable experiment

After GM-0571 and the existing task/claim adapter path are implemented and authorized, choose two already-READY Tasks with disjoint responsible-role claims, independent accepted prerequisites, different protected worktree/write targets and no shared mutable provider/DB/kernel quota. Compare:

- a serial baseline executing both Tasks one after the other;
- one controlled parallel run using the same two Task revisions and exact acceptance criteria.

Read back both output artifacts and canonical checkpoints, then close each Task against its own acceptance criteria. Record the exact Task revisions, attempt/claim IDs, worktree/HEAD/digests, request_ids, Launcher job_ids, matching starts/terminal receipts, overlap intervals, accepted units, wall-clock makespan, resource contention, duplicate starts, stale-write refusals and rework.

The test is falsified if parallel execution creates any duplicate writer, violates a resource/authorization boundary, loses checkpoint provenance, increases rework or fails to reduce makespan for that controlled pair. A live run must remain separate from synthetic race/fault tests. First baseline the same code/resource profile; do not extrapolate from the current 60-minute telemetry sample or choose a numeric cap from it.

### 8.3 Failure and restart cases

The verification plan must include:
- two coordinators racing for one Task/role target: one atomic winner, other observes claim and picks independent work;
- a lost Launcher response after job creation: reconcile the same request_id/job_id, no duplicate chat;
- local preload/claimed job not yet due: no model-start accounting or duplicate;
- sent without matching started report and needs_review: exact reconciliation, no blind retry;
- device offline/unauthorized, capacity unknown or quota exhausted: preserve READY state and blocker, no fallback device;
- shared worktree/file, schema, kernel or account conflict: serialize only those Tasks;
- dependent join after parallel branches: wait for all selected required outputs and acceptance;
- window longer than cadence or a missed event: role/task CAS plus recurring catch-up, not a second scheduler;
- interrupted attempt after output commit but before checkpoint: read back the artifact/provider result and checkpoint the existing result rather than repeat the side effect.

Existing GM-0501/0505/0506/0512/0518 own synthetic contract/fault, recurring continuity, throughput and end-to-end trace tests. No test in this list was executed in this analysis window.

## 9. Worked cases

### Case A — two independent code/research Tasks

Task A and Task B have all required predecessors accepted, exact current revisions, different accountable roles, separate addressable worktrees and no shared external resource. They may enter the same candidate frontier. Both still require a canonical atomic claim/attempt; only after each claim/permit is committed may the existing Launcher start be used. The coordinator remains able to progress serially if child dispatch is not yet implemented.

### Case B — dependency join

Tasks A and B produce two required pinned artifacts consumed by Task C. A and B may execute concurrently if their resource footprints are disjoint. C is not READY merely because one artifact exists: both selected required producer Tasks must be ACCEPTED and both exact input revisions current. task.next/readiness remains a read-only projection; no separate join queue is introduced.

### Case C — shared write target

Tasks A and B both edit the same file/branch/worktree or mutate one schema/kernel/provider account. Different Task IDs do not make them independent. The existing role/write-target and workspace guards permit one writer; the other remains READY/resumable and can be selected after safe reconciliation. Unrelated Tasks may still proceed.

### Case D — two Goals compete for Mayak

Two active persistent Goals can both enqueue locally scheduled windows on desktop/Маяк. The observed shared Launcher has simultaneous model executions after delivery, but current APIs do not expose an authoritative Goal-specific/global active cap or a reservable device permit. The product must not multiply lanes or redirect one Goal to Fregat to simulate capacity. Apply critical-path/fairness order through the existing coordinator and wait for an owner-authoritative permit before optional child dispatch.

### Case E — parallel laboratories

Three experiment Tasks use independent immutable fixtures and separate worktrees, so they can be admitted together if each has its own role/attempt and the same host permits the work. If two need the same live database/kernel/account, serialize only those two. Publish exact output revisions, then let one consumer/integration Task join the selected outputs. Unselected alternatives remain evidence, not blockers.

## 10. Simplicity and authority review

| Candidate addition | Observed gap/failure | Existing mechanism checked | Disposition |
|---|---|---|---|
| Second Task DAG or parallel queue | need a computed runnable frontier | one canonical project-wide all-of Task DAG and task.next projection | reject; compute a read-only frontier |
| Goal-specific lane scheduler/timers | recurring work must stay live and catch up | existing persistent Goal lane | reject; keep one coordinator |
| Callback/event broker | optional child start may reduce latency | existing host/Launcher adapter owners GM-0407/0409/0512 | do not add; verify existing callback first |
| Claim/lock/lease service | concurrent coordinators could both see READY | existing task/role CAS, role_claims and domain_events | reject; implement/test existing atomic transition |
| Global capacity manager inside Goal Memory | several Goals share one host | Launcher owns fleet/device utilization; no current verified capacity API | do not duplicate host authority; keep capacity UNKNOWN until a supported interface exists |
| Numeric per-Goal cap default | owner policy may restrict one Goal | versioned Goal execution policy is the candidate existing config boundary | do not choose a value without owner policy and measured baseline |
| Fregat fallback for non-book work | Fregat appeared idle with 4 slots | existing native contract pins non-book starts to desktop; Fregat slots are book-only | reject; no fallback authority |
| Prompt/lane/window count as throughput | many jobs or lanes can have no accepted output | durable Task checkpoints and closeouts | reject; measure accepted work units |
| Retry controller/duplicate operation ledger | lost ACK or needs_review | stable request_id, native job status/reconcile/retry and domain_events | reject; reuse original identities and existing receipts |

One per-Goal policy field may be justified only if GM-0571 proves that the owner needs a cap distinct from the existing scheduler cadence and that it can be represented in the existing Goal revision/config without a new subsystem. A shared capacity permit is a host concern and cannot be made safe by duplicating its telemetry in Goal Memory.

## 11. Task discovery and ownership disposition

All material findings from this analysis map to existing tasks:

| Finding / gap | Existing owner | Disposition |
|---|---|---|
| Runnable frontier, all-of dependencies, eligibility and deterministic selection | GM-0413, GM-0105, GM-0527, GM-0530 | already covered; architecture must consume the current graph and readiness model |
| Atomic task/role claim, attempt and one-writer fencing | GM-0210, GM-0404, GM-0501 | already covered; implementation/concurrency tests remain open |
| Optional child adapter and exact approved device | GM-0407 | existing implementation task |
| Duplicate/lost-response/overlap idempotency | GM-0409, GM-0512, GM-0501 | existing test/acceptance ownership |
| Goal lane wake-up, recurring catch-up and serial progress | GM-0408, GM-0505 | existing prompt/setup and live acceptance |
| Throughput baselines, productive checkpoints and resource accounting | GM-0505, GM-0506 | existing measurement/acceptance owners |
| End-to-end source→request→job→checkpoint→domain readback trace | GM-0518 | existing e2e evidence owner |
| Worktree isolation and preferred workspace continuity | GM-0107, GM-0113, GM-0406, GM-0511 | existing contract/implementation/live acceptance |
| Plan freshness and root-to-outcome lineage | GM-0556, GM-0557, GM-0558 | existing analysis/architecture/implementation |
| Lab-specific isolation, result selection and graduation | GM-0565, GM-0566 | cross-linked; GM-0571 must reuse their contract |

No new Task ID is created. The current analysis Task fully covers product-wide research. GM-0571 already owns the normative architecture decision and has an explicit instruction to extend GM-0407/0409/0512/0505/0501/0518 before considering any distinct implementation child. Existing test owners already cover differentiating fault/acceptance outputs; no separate test ticket is required.

## 12. Accepted finding, remaining UNKNOWNs and next action

**Accepted finding:** the Launcher is not simply serial end-to-end. It serializes local dispatch/browser work within a batch, while already-delivered model turns overlap; current observations show same-profile overlaps. This is compatible with the host's serial local stack and does not imply resource-safe parallelism.

**UNKNOWN — not resolved by this source analysis:**
- actual Goal Memory PostgreSQL schema/Task DAG/role-claim implementation and serializable/CAS concurrency behavior;
- whether a deployed Host→Launcher callback is configured and invokes the child adapter;
- any authoritative Launcher-wide or per-device active-model cap, live reservable capacity, or policy/configuration interface;
- whether a per-Goal active-stream policy belongs in Goal revision/config and how an owner changes it;
- sustained capacity, productive checkpoint throughput, conflict/rework rate and starvation behavior under controlled concurrent load;
- independent child dispatch end-to-end behavior and its same-run output/domain readback.

Each UNKNOWN already has a current owner as listed above. These are not left as free-floating follow-ups and do not justify adding a second scheduler or queue. GM-0571 must turn the capacity and admission ownership into a minimal decision, distinguishing an unavailable host API from a product requirement for one; independent architecture review and full canonical readback remain required.

**Next exact task:** GM-0571 — [ARCHITECTURE], P1 OPEN. Use this analysis with accepted GM-0565 laboratory isolation and the current GM-0100/0105/0106/0112/0210/0530/0532/0551/0556 contracts. Prefer extending GM-0407 and existing claim/event/measurement/test owners. Create at most one bounded implementation Task only after positive independent architecture acceptance and only if a distinct owner is uncovered.

## 13. Verification boundary

- Source files and exact blob pins are listed in §2 and were fetched from canonical default-branch main.
- Live Goal registry, Launcher activity, per-job status and profile readbacks were read-only and observed at the timestamps above.
- The concurrency maxima were computed from model-start and model-finish timestamps; an unfinished interval was bounded by the observation timestamp. This is a one-window observation, not a load test or capacity guarantee.
- This is analysis-only. No Goal Memory code, schema, migration, MCP tool, launcher Goal/lane/device configuration, callback, child chat, external provider, live PostgreSQL, Kaggle kernel, deployment or owner ChatGPT connection was changed or tested.
- No local/contract/fault/load test applies to this document. The distinguishing experiment in §8.2 is a future acceptance recipe, not a PASS.
- Overall Goal remains incomplete: goal_done=false.

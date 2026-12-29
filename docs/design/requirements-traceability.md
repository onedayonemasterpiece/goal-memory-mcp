# Requirements traceability — GM-0101

**Task:** GM-0101 / r1 — Core outcome and MUST traceability
**Status:** Source-grounded design mapping; not implementation or runtime acceptance.
**Canonical branch and inspected commit:** main / 7f5b8800f0af9cc87c41f74634235a9cfa819211
**Architecture source:** docs/goal-memory-coordination-mcp-2026-12-27.md, SHA-256 edb997cb8f025bd702438ff89294b19262d0d2e9946197392ba210f8724fd733
**Task register:** docs/IMPLEMENTATION_TASK_REGISTER.md, read at the same commit.

## 1. Normative precedence

1. Owner correction §58 (2026-12-29, lines 3525–3536) is authoritative. It supersedes earlier wording that suggested Goal Memory could use RKB PostgreSQL, rkb_v4, RKB TargetRuntime, BgeQueue, worker, Dataset or backup boundary.
2. Accepted decision GM-0014, docs/design/goal-memory-runtime-architecture.md (SHA-256 d4079e65fcc4073f64d43de40ef4c70e637d5468b0e0858b68f21c087d74bd68), selects a standalone Goal Memory-owned runtime and its own PostgreSQL.
3. GM-0102, docs/design/canonical-record-mapping.md, is the accepted control-record mapping decision. The static task register remains the bootstrap backlog until Goal Memory's canonical runtime Task Register is implemented and accepted.
4. RKB research is technical pattern evidence only. Similar protocol names, classes, routes or API shapes do not grant permission to use an RKB-owned live resource.

## 2. Requirement-to-deliverable matrix

A task reference below is a planned implementation or verification target, not proof that the capability already exists or passed. Every source citation refers to the pinned architecture above unless stated otherwise.

| ID | Requirement and source | Design / implementation targets | Independent verification targets |
|---|---|---|---|
| R-01 | Preserve useful continuation between independent windows and reduce repeated investigations; save significant findings, procedures, failures, decisions and receipts with a next action. §1; §§13.1–13.2, 16.1; §20 items 1–2, 9–16. | GM-0104, GM-0111, GM-0303–0306, GM-0405. | GM-0501, GM-0502, GM-0504, GM-0510, GM-0511, GM-0517. |
| R-02 | One searchable corpus has exactly global, project and role scopes. Role keys are search labels, never ACLs; roles can read other roles within authenticated project boundaries. goal_id is a lifecycle tag, not a fourth scope. §§4.1, 13.3, 14.1; §20 items 1, 8. | GM-0104, GM-0111, GM-0301, GM-0305, GM-0306. | GM-0501, GM-0504, GM-0507, GM-0510. |
| R-03 | Goal Memory owns an independent PostgreSQL instance and its complete DB/runtime lifecycle: process identity, private endpoint, database/writer generations, roles, pools, schema/ledger, migrations, readiness, backup, WAL/replay and restore. No Goal Memory artifact/data may be hosted by RKB. §1; §4.2; §19 Phase 1; §20 items 11, 20–23; §58. | GM-0014 (accepted), GM-0109, GM-0015, GM-0201–0206, GM-0514–0516. | GM-0016, GM-0503, GM-0507, GM-0516, GM-0522. |
| R-04 | DevCoveer remains bounded control/identity/transport only. Parsing, content validation/hashing, SQL/FTS, search, chunking, embeddings, inference, ranking and result assembly run only in the Goal Memory-owned target. No local compute fallback or hot retry loop. §§4.2, 13.4, 18 risks 2 and 5; §20 items 20–23; §58. | GM-0014 (accepted), GM-0015, GM-0016, GM-0203–0204, GM-0307. | GM-0016, GM-0506, GM-0514–0516. |
| R-05 | Reads and durable mutations differ. Append uses stable request/idempotency identity and exact domain receipt. Intent acceptance, PG commit, sender ACK and compute-resource release are distinct. Reconnect/lost ACK reconciles the original identity; no duplicate append or Saved-before-commit. §4.2.1; §§13.1–13.2, 14.1; §20 items 3, 9, 14. | GM-0104, GM-0111, GM-0302–0304. | GM-0016, GM-0501–0502, GM-0510. |
| R-06 | Canonical memory text, structured metadata and evidence refs remain distinct. Preserve source identity/provenance and scope in the canonical transaction; do not copy secrets, full logs or large provider payloads. §§14.1, 14.3, 15.1–15.3; §19 Phase 0. | GM-0102, GM-0111, GM-0301, GM-0303, GM-0306. | GM-0501–0502, GM-0507, GM-0510. |
| R-07 | A committed canonical memory row is immediately lexically searchable without BGE, model load, queue or vector. Exact IDs, commands and errors remain findable lexically. §§4.4–4.6, 13.2, 13.6, 14.4, 16.1; §20 items 4, 14–15. | GM-0104, GM-0111, GM-0301, GM-0305. | GM-0501, GM-0504, GM-0510. |
| R-08 | Dense retrieval is an asynchronous, rebuildable projection, not source of truth or a save prerequisite. Hybrid search preserves source refs/scope; without vectors return honest lexical-only results. §§13.5–13.6, 14.2, 16.1, 17; §20 items 5–7, 15. | GM-0111, GM-0307–0310. | GM-0504, GM-0506, GM-0517. |
| R-09 | Owner requirements remain in the authoritative project/goal register, not memory search. Applicability is exact scope/ID/revision. Withdrawal is only a proposal until an authenticated owner decides on the exact proposal and requirement revision; preserve history. §§13.1, 13.7, 15.1, 15.3; §19 Phase 0; §20 items 24–30, 60. | GM-0102, GM-0112, GM-0207, GM-0403, GM-0411. | GM-0501, GM-0507. |
| R-10 | Do not conflate verified facts, claims, hypotheses, proposals or UNKNOWN. Authority depends on question: owner register for requirements, provider receipt for provider state, exact Git/worktree evidence for source, pinned test receipt for tests, real query/log/source IDs for PG. Keep conflicts/provenance visible; external prose is untrusted evidence, not tool authority. §§11.7, 13.1, 15.1–15.3; §20 items 13–15, 27–30, 52. | GM-0103, GM-0108, GM-0112, GM-0202, GM-0209, GM-0410–0412. | GM-0016, GM-0501, GM-0507, GM-0518. |
| R-11 | Goals are revisioned outcomes, not task counters. Drafts do not auto-activate. Activation requires measurable/observable success and authoritative verification. Task completion does not prove goal achievement; stale/missing metrics cannot do so. §§11.8, 13.1; §20 items 58–67. | GM-0103, GM-0112, GM-0207, GM-0401, GM-0413. | GM-0501, GM-0505, GM-0518, GM-0520. |
| R-12 | Use one canonical Task Register. Reuse existing work_item/control mapping where sound; do not create a second backlog, memory-table substitute, task service or parallel registry. §§11, 13.1, 13.4, 14.5; §19 Phase 4; §20 items 31, 51, 56. | GM-0102, GM-0105, GM-0112, GM-0208–0210, GM-0402, GM-0413. | GM-0501, GM-0505, GM-0518. |
| R-13 | Tasks need validated briefs, explicit goal alignment, scope/non-goals, deliverable, acceptance criteria, priority and revisioned dependencies. Dependencies are acyclic AND-gates. task.next is read-only and returns only READY work. Closeout needs evidence per criterion and a follow-up/no-action disposition. §§11, 11.4–11.5, 11.8, 13.1; §20 items 32–34, 38, 45–55, 61–67. | GM-0105, GM-0112, GM-0208, GM-0210, GM-0402, GM-0413. | GM-0501, GM-0505, GM-0511. |
| R-14 | Problem is an observed discrepancy; Hypothesis is a testable explanation. Distinct typed records have separate lifecycles, evidence and linked tasks. Neither is silently converted to a memory note or closed by a related Task/Incident. §§11.7–11.8, 13.1; §20 items 39–41. | GM-0102, GM-0112, GM-0209, GM-0410, GM-0412. | GM-0501, GM-0507. |
| R-15 | Reuse existing Task Launcher and exact MAYAK target. Stable dispatch identity/native receipts prevent duplicate launches. The recurring coordinator itself makes serial progress; child dispatch is optional acceleration. No second scheduler, broker, queue, dispatcher or role lease. §§11.6–11.6.1, 13.1, 13.4, 18 risks 5 and 7, §19 Phase 4; §20 items 35–44, 56. | GM-0100 (accepted), GM-0106, GM-0407–0409. | GM-0505, GM-0512–0513. |
| R-16 | Worktree continuity is explicit and role-bound. Resolve the same addressable registered checkout; report repository identity, path, branch, HEAD and dirty state. Never silently assign another role's tree or clean/reset/stash/replace dirty work. §§11.1–11.3; §20 items 17–19. | GM-0010, GM-0107, GM-0210, GM-0406. | GM-0507, GM-0511. |
| R-17 | Authentication, tenant/project scope and least privilege are enforced by server, not inferred from role labels or prompt text. Secrets stay in their owning secret manager. External content/model output are untrusted; consequential mutations include actor/window, request key, expected revision and audit evidence. §§4.1, 13.7, 15.3; §20 items 24–30, 52. | GM-0011, GM-0108, GM-0112, GM-0202, GM-0206, GM-0403, GM-0411. | GM-0016, GM-0501, GM-0507. |
| R-18 | Readiness means the selected Goal Memory runtime and its own PG/schema/writer generation are usable, not just process-alive. Deployment, backup/restore and rollback are Goal Memory-owned and independently evidenced. Kaggle/provider access remains UNKNOWN until exact live receipts exist. §§4.2, 15.1, 19 Phases 1–3; §20 items 3, 9, 11, 20–23; §58. | GM-0109, GM-0015, GM-0204–0206, GM-0503, GM-0514–0516, GM-0519. | GM-0016, GM-0503, GM-0516, GM-0521–0522. |
| R-19 | Measure retrieval/product value, not window counts, embedding counts or task counts. Use labeled multilingual questions; report lexical/semantic recall and ranking, latency, freshness and stale-result behavior. Do not claim quality gain without measured comparison. §§16–17; §20 items 2, 5–7, 13–16. | GM-0310, GM-0504, GM-0506. | GM-0504, GM-0506, GM-0517, GM-0520. |
| R-20 | MCP does not replace Slack, GitHub, provider ledgers, Worklog/Handoff or source receipts. It indexes/links authoritative evidence; summaries are not competing truth. No new infrastructure without a demonstrated uncovered failure. §§4.2.1, 13.4, 15.1–15.2, 18 risks 1, 5, 8; §20 item 12. | GM-0014, GM-0102, GM-0103, GM-0112. | GM-0016, GM-0501, GM-0518. |
| R-21 | ChatGPT connection is an explicit manual owner action. Engineering prepares endpoint, instructions and smoke evidence; never claim it has connected ChatGPT and do not let the action block unrelated coding/tests. §§11.6–11.6.1, 19 Phase 4; task-register items GM-0509 and GM-0513. | GM-0012, GM-0109, GM-0508, GM-0514–0516. | GM-0509 (owner confirmation), GM-0513 (owner activation), GM-0522. |

## 3. Conflicts, assumptions and actionable UNKNOWNs

| Finding | Evidence-backed interpretation | Existing disposition |
|---|---|---|
| Historical shared-RKB-PostgreSQL wording | Early §4.2/§14 wording is superseded by owner correction §58 and accepted GM-0014. Normative design is a separate Goal Memory-owned PG and runtime. | Resolved at decision level by §58/GM-0014; own migrations/grants/schema/restore are covered by GM-0205/0206, GM-0301 and GM-0503. Do not reopen absent contradictory evidence. |
| RKB protocol and runtime names | §4.2.1/§13.2 names such as QUERY, DISPATCH/RESULT/ACK, ControlSpool/RecoveryJournal, BgeQueue and resource release are semantics references, not live dependencies or authorization. | Covered by GM-0014, GM-0016, GM-0302–0304 and GM-0307. |
| Exact deployment provider, kernel, endpoint and permissions | The architecture describes a possible separate target; no live provider/runtime receipt was obtained in this design task. Availability and permissions remain UNKNOWN. | GM-0109, GM-0015/0016, GM-0204–0206, GM-0307 and GM-0514–0516. |
| Generic DevCoveer host/runtime seam | The selected app/runtime architecture does not itself prove a generic host API, transport or authority can be reused. RKB route presence is not proof. | GM-0014 requires independent seam verification; application and contract coverage is in GM-0015/0016. |
| Live Goal Memory PG, FTS, BGE, backup, restart/recovery | No Goal Memory DB or runtime append/search/BGE/restore operation was exercised here. Architecture and synthetic tests cannot close these gates. | GM-0205/0206, GM-0301–0310, GM-0502–0504, GM-0510, GM-0517. |
| Atomic task claim and Launcher callback | Native claim/overlap and child callback guarantees are not proven by a configured recurring lane alone. Periodic serial progress remains the default. | GM-0106, GM-0404, GM-0407/0409, GM-0505 and GM-0512. |
| Live principal, tenant propagation and PG grants | Security contracts are designed, but actual caller identity propagation and target grant state need source/runtime proof. | GM-0011, GM-0108, GM-0202/0206, GM-0403/0411 and GM-0507. |

## 4. Explicit non-goals

- No Goal Memory data, schema, migration, grant, worker, BGE projection, backup or runtime dependency in RKB.
- No second task backlog, owner-requirement registry, memory mirror, searchable DevCoveer database or per-role database/index.
- No new WSS service, scheduler, broker, dispatcher, queue, lease/lock service, recovery controller or BGE worker without a demonstrated uncovered failure and a canonical task.
- No DevCoveer-side SQL/FTS, content hashing/transformation, tokenization, chunking, embeddings, inference, ranking/fusion or local compute fallback.
- No BGE wait in append/lexical-search success; pending is not Saved.
- No automatic requirement withdrawal, owner approval inferred from agent acknowledgement, goal achievement inferred from task counts, or conversion of proposal/hypothesis/UNKNOWN into accepted fact.
- No silent worktree cleanup, reset, stash, switch, replacement or cross-role reassignment.
- No production readiness, Kaggle availability, provider permission, retrieval quality, restore or ChatGPT connection claim from design text or synthetic/local evidence.

## 5. Task coverage and acceptance boundary

All necessary design, implementation and test follow-ups identified in this mapping already exist in the current canonical task register. No materially distinct follow-up was found; creating another task would duplicate the existing dependency-aware breakdown.

Accepted inputs used: GM-0014 (independent runtime architecture), GM-0102 (canonical record mapping) and GM-0100 (short-window execution mode). GM-0103, GM-0104 and GM-0109 remain separate design tasks. The GM-01xx/02xx/03xx/04xx/05xx references above remain planned work unless their own acceptance evidence says otherwise.

**GM-0101 acceptance method:** source-backed review against architecture §§1, 4, 11 and 13–20, current main task register, accepted decision artifacts and the superseding owner correction. No code test applies to this design mapping. Before accepting, read the artifact back from its canonical path, verify its hash and exact task-register references, then record the commit and artifact SHA.

**Next READY task after GM-0101:** GM-0103 — MCP bootstrap and review tool contract. GM-0104 — memory append/search data-flow contract — remains independently READY.

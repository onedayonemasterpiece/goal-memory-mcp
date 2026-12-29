# Task Packet Template

Copy this packet for one task in [IMPLEMENTATION_TASK_REGISTER.md](IMPLEMENTATION_TASK_REGISTER.md). The task ID remains stable; increment the task revision only when scope or acceptance materially changes.

## Identity
- **Task ID / revision:** `GM-XXXX / r1`
- **Title (include type prefix, e.g. [ANALYSIS], [ARCHITECTURE], [IMPLEMENTATION], [TEST]):**
- **Parent / discovery source:** task ID plus exact evidence/path/commit/test/operation that caused this task to exist; use `none` only for an independent baseline task.
- **Priority:**
- **Status:**
- **Responsible role/capability:**
- **Timebox:** 8–15 minutes total; hard stop at 20 minutes
- **Dependencies:** accepted task IDs only
- **Attempt/window/job ID:** fill at start from the real launcher context

## Goal alignment
- **Goal outcome advanced:**
- **Why this task is the next useful increment:**

## Inputs to read
- Canonical register section:
- Exact source paths/URLs and commit/blob SHA:
- Prior checkpoint/artifact:
- Do not read unrelated project history.

## Scope
- **Do:** one bounded action and one inspectable output.
- **Do not:** list explicit non-goals; no opportunistic refactoring or unrelated cleanup.
- **Output path(s):**
- **Shared write target:** identify file/branch/schema/device if applicable; confirm no competing writer.

## Work units
1. Bootstrap and verify inputs (2–4 minutes).
2. Execute the bounded action (4–9 minutes).
3. Verify output and update evidence (1–3 minutes).
4. Commit/checkpoint and update register (1–2 minutes).

## Discovery and follow-up disposition (mandatory before closeout)
For every material finding, new dependency, failure and actionable UNKNOWN from this work, choose exactly one disposition:
- [ ] Covered by current task; exact scope/acceptance updated.
- [ ] Covered by an existing task: link its stable ID and update its evidence/dependency/status if needed.
- [ ] New necessary work: create linked child task ID(s) in the canonical register in this window; include parent/evidence, type, priority, status, dependencies, deliverable and acceptance.
- [ ] No follow-up: record the concrete reason it is fully resolved or non-actionable.
Do not leave actionable work only in this packet, report, handoff, UNKNOWN or TODO. Do not ask the owner whether to create ordinary engineering tasks.

## Acceptance criteria
- [ ] Output exists at canonical path and has been read back.
- [ ] Every claim is supported by exact source/test/receipt evidence.
- [ ] Focused test or explicit reason no code test applies is recorded.
- [ ] No non-goal or owner constraint was violated.
- [ ] Every material finding has an explicit disposition; any required follow-up task is in the canonical register and linked from the parent.
- [ ] Remaining UNKNOWNs are either non-actionable with a reason or registered as bounded analysis/follow-up tasks.
- [ ] Register status/evidence and next READY task(s) are updated; new entries are merged into canonical `main`.

## If not complete in this window
- **Checkpoint status:** `CHECKPOINTED` or `WAITING_EVIDENCE`, never false `ACCEPTED`.
- **Exact commit/blob/path:**
- **Completed work units:**
- **Remaining work:**
- **Next safe action:**
- **Do not repeat:**
- **New child task ID(s) and canonical-main commit, or `none` plus reason:**

## Closeout record
- **Final status:**
- **Commit / provider receipt:**
- **Changed paths:**
- **Test command and result:**
- **Readback:**
- **New UNKNOWN / risk:**
- **Next READY task(s):**

---

## Example: GM-0004 — RKB WSS/ASGI transport audit

- **Goal:** ground Goal Memory transport integration in the current RKB donor instead of designing a second WSS stack.
- **Inputs:** architecture §4.2.1 and §22 donor refs; current `regional-knowledge-base` source commit.
- **Do:** trace only the existing ASGI route, BgeQueue attachment, message dispatch and focused WSS tests.
- **Do not:** edit the donor repo, implement Goal Memory handlers, infer Kaggle production readiness from a local test.
- **Output:** `docs/research/rkb-wss-transport.md`.
- **Acceptance:** record donor SHA; exact route/classes/functions/tests; message/ACK/reconnect behavior; safe extension seam; forbidden duplicate components; explicit UNKNOWNs; read back the report.
- **If more than 20 minutes:** checkpoint the exact source paths already inspected and create one child research task for the remaining bounded subsystem.

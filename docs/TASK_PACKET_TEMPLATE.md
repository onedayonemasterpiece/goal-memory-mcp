# Task Packet Template

Copy this packet for one task in [IMPLEMENTATION_TASK_REGISTER.md](IMPLEMENTATION_TASK_REGISTER.md). The task ID remains stable; increment the task revision only when scope or acceptance materially changes.

## Identity
- **Task ID / revision:** `GM-XXXX / r1`
- **Title:**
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

## Acceptance criteria
- [ ] Output exists at canonical path and has been read back.
- [ ] Every claim is supported by exact source/test/receipt evidence.
- [ ] Focused test or explicit reason no code test applies is recorded.
- [ ] No non-goal or owner constraint was violated.
- [ ] Remaining UNKNOWNs and follow-up tasks are listed.
- [ ] Register status/evidence and next READY task(s) are updated.

## If not complete in this window
- **Checkpoint status:** `CHECKPOINTED` or `WAITING_EVIDENCE`, never false `ACCEPTED`.
- **Exact commit/blob/path:**
- **Completed work units:**
- **Remaining work:**
- **Next safe action:**
- **Do not repeat:**
- **New child task(s):**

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

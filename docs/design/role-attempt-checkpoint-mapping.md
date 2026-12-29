# Role claim, attempt and checkpoint record mapping — GM-0210

| Field | Value |
|---|---|
| Task | GM-0210 / revision 1 |
| Status | Accepted source-grounded design mapping; schema implementation and live execution are not implied |
| Date | 2026-12-29 |
| Canonical source | `onedayonemasterpiece/goal-memory-mcp`, `main` at `47877a237dd677c2489eedff35c5dc48a27d643c` |
| Dependencies | GM-0009, GM-0102 and GM-0105 — accepted in the same canonical register |
| Output | This record-mapping and transaction-boundary note |

## Decision

Use the existing Goal Memory-owned PostgreSQL domain records already selected by GM-0102 and specified by GM-0105. The authoritative mapping is:

- `work_items` and `work_item_revisions` — the logical Task, its current revision and immutable revision history.
- `role_claims` — current holder and claim revision for the relevant Task/write target. This is domain ownership state, not a TTL lease or process lock.
- `work_item_attempts` — append-only bounded execution attempts, tied to the exact Task revision and responsible role/claim revision. It records exact native Launcher/provider operation references without replacing their state machines.
- `work_item_checkpoints` — append-only proof for completed work units, tied to Task/revision, attempt, claim revision, stable unit identity and durable artifact/source references.
- `domain_events` — the single append-only mutation/idempotency receipt ledger. The domain change and its receipt commit in the same PostgreSQL transaction.
- `role_worktree_bindings` — the separate role-to-preferred-checkout reference. The physical checkout remains owned and managed by the existing addressable DevCoveer worktree mechanism.

These are the canonical logical relations, **not existing tables**. GM-0102 explicitly defines the mapping as proposed; GM-0105 supplies the required transition semantics. Neither document proves that DDL has been applied to a live database.

## Record responsibilities and invariants

| Record | Authority | Required invariant |
|---|---|---|
| `work_items` / `work_item_revisions` | Logical Task and exact revision | A Task remains long-lived across windows. Its current status/revision is distinct from attempt state and native provider state. A stale Task revision cannot start or close work. |
| `role_claims` | Current role holder and claim revision for the relevant conflicting target | Claim changes are revision-guarded. A competing start has one winner; a stale holder cannot write. Claim ownership is not inferred from a chat title, caller-supplied role label, heartbeat absence or elapsed time. |
| `work_item_attempts` | One bounded execution attempt | Each attempt references the Task revision and role-claim revision it started under. It keeps native operation/job IDs and start/terminal evidence as references; provider status remains authoritative in the native Launcher/provider ledger. An interrupted or terminally failed attempt does not terminal-fail the logical Task. |
| `work_item_checkpoints` | One completed, durable work unit | A checkpoint is not a heartbeat, progress message, memory append alone or unverified write. It references the durable artifact/source, exact Task/attempt/claim revisions, stable unit identity and any native operation IDs. |
| `domain_events` | Accepted domain mutation and deduplication | The domain mutation and event/idempotency receipt are atomic. Same scoped key + same request digest reconciles to the original result; same key + different digest is rejected. |
| `role_worktree_bindings` | Preferred physical checkout reference | Store exact repository, host/project address, physical path, branch, HEAD and observed dirty/workspace identity. Do not copy or manage the checkout in PostgreSQL. GM-0406 owns this binding behavior. |

All reads and writes remain scoped to the authenticated project and applicable Goal. Principal identity comes from the trusted transport/runtime context; caller-supplied actor or role labels are not authorization. Exact SQL column names and physical constraints are implementation details for the migration/runtime tasks; this mapping does not invent an unverified DDL contract.

## Transaction boundaries

### Start / claim / attempt

A `task.start` is one short transaction against the accepted Goal Memory database/writer generation. It must:

1. derive and authorize the principal and project/Goal/Task/role scope;
2. re-read the current Task revision, all-of dependency readiness, applicable owner requirements and current claim revision;
3. validate the exact preferred-worktree identity and its current write-target guards;
4. use a conditional revision/CAS write and uniqueness constraints to elect one winner for the same conflicting Task/write target;
5. persist the claim transition, `IN_PROGRESS` Task transition, new `work_item_attempts` identity and `domain_events` idempotency receipt in the same commit.

The request carries the expected Task revision, expected claim revision (where present), responsible role/capability, preferred-worktree identity and stable idempotency key. A replay with the same key and payload returns the recorded attempt/result; a conflicting payload under that key is rejected. A competing/stale request receives a safe conflict/current revision and must not launch another writer. `task.next` remains read-only and never hides a claim.

No transaction spans a model window. Do not add a role lease, lock table, timeout, heartbeat service, task generation or lock manager. If the deployed claim/revision/workspace guards cannot prove exclusivity, leave that target read-only and continue independent work.

### Checkpoint

Before inserting a checkpoint, the executor first makes the output durable in its canonical artifact location and reads it back. Then one short PostgreSQL transaction inserts the `work_item_checkpoints` row and its `domain_events` idempotency receipt. Its stable identity is the Task/attempt/claim-revision/unit identity plus a payload digest:

- same identity and digest: return the already committed checkpoint;
- same identity with a different digest: reject as a conflict;
- lost commit acknowledgement: reconcile using the same key against `domain_events` and the checkpoint row before attempting any repeat.

A successor reads accepted checkpoints and skips completed units. A unit without durable readback is not a checkpoint and may be repeated from the last verified boundary.

### Interruption, takeover and resume

The Task has no terminal `failed` state. Window disappearance, missing final text, missed heartbeat and Launcher job creation do not prove that an attempt is safely replaceable. Start another attempt only when the prior attempt is authoritatively terminal, or when the existing claim/revision/provider guards prove the specific write target safe. Otherwise keep that target read-only.

A successor reads, in order: current Task/Goal revisions and owner requirements; current role claim and worktree binding; all relevant attempts/checkpoints; exact native Launcher/provider receipts. It reconciles ambiguous external effects by their original native IDs, selects the last verified checkpoint, and repeats only the unfinished unit. A completed provider operation whose checkpoint was lost is read back and linked to a checkpoint; the provider operation is not repeated.

The four facts remain separate: PostgreSQL commit, MCP/transport acknowledgement, native provider operation outcome and compute-resource release. One does not imply another.

## Restore boundary

The restore unit is the **complete Goal Memory-owned PostgreSQL database generation**, not a subset of role/task tables. A consistent backup and restore must include together:

- Task current rows, immutable revisions and dependency graph;
- current role claims and their revision history;
- attempts and checkpoint rows;
- `domain_events`, idempotency identities and result references;
- `role_worktree_bindings`;
- the schema migration ledger and exact database/writer generation metadata;
- all other Goal, owner-control, incident/problem/hypothesis and memory records in that same owned database.

Do not restore only a role claim or only a checkpoint table: that could make a task appear unclaimed while its attempt is still active, or erase the receipt needed to reconcile a lost ACK. Rebuild derived projections only under their own accepted source-identity rules.

Two things are deliberately outside this PostgreSQL restore boundary and must be reconciled, not fabricated from the database backup:

1. Native Launcher/provider ledgers remain authoritative for external job/operation status. After restore, read the original job/operation/request IDs before any retry or replacement effect.
2. The physical DevCoveer worktree and its dirty bytes are not reproduced by a PostgreSQL row. Re-resolve the exact addressable checkout and verify repository/path/branch/HEAD/workspace identity under GM-0406/GM-0511. Never silently create, reset, clean or substitute a checkout.

## Implementation and evidence boundary observed on current main

At source commit `47877a237dd677c2489eedff35c5dc48a27d643c`, the Goal Memory package contains `__init__.py`, `config.py`, `errors.py` and `migrations.py`. The current migration runner creates the `goal_memory.schema_migrations` ledger and applies a supplied numbered SQL bundle through an injected generation-bound transaction interface. No domain SQL migration bundle, role-claim/attempt/checkpoint service or PG adapter is present in the inspected source tree. The migration unit tests use an explicitly synthetic in-memory fake; they are not PostgreSQL tests.

Therefore:
- The mapping and transaction semantics are now exact at the accepted contract level.
- Physical schema/constraints and service behavior are not yet implemented or read back.
- Actual PostgreSQL transaction behavior, database ownership/generation, persistence, restore and live takeover remain UNKNOWN until the real Goal Memory-owned adapter/runtime is exercised.

## Follow-up disposition

No new task ID is necessary; each remaining implementation or proof has an existing owner:

- GM-0404 — role claim/attempt services and durable checkpoint references.
- GM-0205 / GM-0206 — Goal Memory migrations and least-privilege PostgreSQL roles/grants; GM-0205 remains only locally synthetic/checkpointed until owned-PG proof.
- GM-0015 / GM-0016 — application/PG adapter integration and focused runtime/contract/fault tests.
- GM-0501 / GM-0502 — automated contract, duplicate/lost-ACK and fault coverage.
- GM-0406 / GM-0511 — preferred worktree continuity and interrupted-window same-checkout resume.
- GM-0503 — real Goal Memory-owned database restore proof.

GM-0210 resolves the design mapping only. No new role-lease/lock table, queue, scheduler, broker, daemon, worker, recovery controller, database or competing Task Register is required by these findings. The Goal remains active until the local suite, deployed runtime, real target persistence/recovery and owner connection criteria are independently accepted.

# Skill source inventory and contextual routing analysis

**Task:** GM-0545 / r1  
**Status:** accepted analysis; no registry/router implementation is implied  
**Window:** Launcher job `144edfa9-32cf-41c7-8ece-0ac708882a2a` (2026-12-30)  
**Canonical Goal Memory source:** `main` at `ad364654834eeb56578e61400fc86c796c3d2b9c`  
**Canonical DevCoveer source:** `main` at `aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8`

## 1. Finding

There are three different things that must not be conflated:

1. **Skill packs** are procedural instruction documents with a small YAML frontmatter (`name`, `description`) and a `SKILL.md` body. The current approved DevCoveer source contains four such packs. They are selected by task intent and must be read as instructions before the matched activity.
2. **The DevCoveer cross-project reuse catalog** is a Git-tracked, advisory capability/pattern navigation map. Its policy is explicitly `navigation_only`; it lists capability IDs, intents, owners, canonical paths and evidence. It does not enumerate the four Skill packs, manage their lifecycle or establish mandatory routing.
3. **Goal Memory Component Catalog and Solution Memory** are distinct product concepts already accepted by GM-0531: typed, revisioned software-capability records versus narrative evidence-backed solution notes. Neither is currently a Skill Registry.

At the inspected Goal Memory main commit there is no Skill Registry implementation, Skill MCP tool, skill directory or skill record schema. The current accepted work is analysis (GM-0545) followed by architecture (GM-0546). This is a real product gap, not evidence that a new service or database is required.

## 2. Source inventory and provenance

All source refs below are immutable commit/blob references, not mutable `main` links alone.

| Source | Current pin / exact artifact | Observed authority and use |
|---|---|---|
| Goal Memory repository | `main` `ad364654834eeb56578e61400fc86c796c3d2b9c`; recursive Git tree fully returned (`truncated=false`) | The complete tree contains no skill directory, Skill Registry, skill schema or skill tool. Register contains GM-0545 and GM-0546 only as planned analysis/architecture. |
| Goal Memory Component Catalog design | `docs/design/component-discovery-and-solution-reuse-contract.md`, blob `4740a7a07fca6ce3de849ca6ba3215404433e99e` | GM-0531 accepted design: Component Catalog is typed control metadata; Solution Memory is narrative content through Memory append/search. DevCoveer YAML is only donor navigation. Neither is a Skill Registry. |
| Goal Memory pending component implementation | GM-0539 row in `docs/IMPLEMENTATION_TASK_REGISTER.md`, blob `aa68702987eb6e1505dae996e6af86fa620a4743` | OPEN implementation for versioned Component Catalog records and fixed component tools in the existing Goal Memory database. It does not currently include Skill-specific triggers or read-before-plan behavior. |
| DevCoveer Skill source repository | `main` `aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8`; recursive tree fully returned (`truncated=false`) | Canonical approved source in this analysis; current source tree has four `skills/*/SKILL.md` files. |
| DevCoveer shared instructions | `AGENTS.md`, blob `e0507e0ebce94247173d7601dbc45439035b3634` | Enforces `devserver-interservice` before local service-to-service changes and `devserver-agent-handoff` before relaying work over Slack. The rules are host-level operating instructions; they do not form a searchable registry. |
| DevCoveer reuse map | `docs/quality/reuse-catalog.yaml`, blob `fb01d166c75c8ac673c8642ca0954be43e6ce8fa` | Schema v1, observed 2026-10-03, owner DevCoveer, policy `authority: navigation_only`, `semantic_selection: current_working_model`, automatic compact context in existing Direct Ops/task entrypoints. Eight capability cards; no Skill pack entries. |
| DevCoveer reuse design | `docs/cross-project-reuse.md`, blob `cf04a56307ee844390b7b4d4b8197d1e8564771b` | Existing model chooses relevant capability cards semantically and expands a small set. This is a discovery UX precedent only, not a Skill source of truth or authorization layer. |
| Host-installed service/handoff instructions | DevCoveer installer blobs `3ca1e7cd7d0cbbb772f5749037628c7d32674820` and `56be0cfbb8b283a8095bd36a5174ed4d9d57d615` | These installers copy the exact repository Skill file into the managed Codex skill directory and add a delimited policy block to `/home/dev/AGENTS.md`. This is a host installation path, not a Goal Memory registry. |

### 2.1 Current Skill packs

| Skill ID / source path | Blob | Frontmatter trigger | Current policy classification |
|---|---|---|---|
| `devserver-simplicity` — `skills/devserver-simplicity/SKILL.md` | `dbc6271eecf2ba12a261bdcf6f009424cc432412` | Before planning/writing any devserver fix, feature, refactor or PR; executor prompts; diff review. Avoid complexity without concrete user value, observed failure and proof that an existing mechanism is insufficient. | **Mandatory for this Goal Memory development workflow** by the owner's explicit instruction; also a strong default for code tasks on the DevCoveer host. |
| `devserver-interservice` — `skills/devserver-interservice/SKILL.md` | `c57756ba52edea328b5bd081635a6faa09ce2765` | New/changed connection between local services; review transport, service identities, idempotent receipts, recovery and live E2E. | Conditional; DevCoveer `AGENTS.md` makes it mandatory for local interservice changes. |
| `devserver-agent-handoff` — `skills/devserver-agent-handoff/SKILL.md` | `b160386d57bef6579c8c141e3275a1473e0e1bf7` | Relaying a task/status/result to another assistant, dot, operator or code agent over Slack/existing tools. | Conditional; DevCoveer `AGENTS.md` makes it mandatory before Slack handoff. Not needed when no handoff is made. |
| `devcoveer-incident-investigation` — `skills/devcoveer-incident-investigation/SKILL.md` | `af7a17f18ec20168c1292c7a714055f928a88bd2` | Live outage/regression, failed recovery/deployment, repeated production failure, data-integrity/security incident or unreproduced production bug. | Conditional; not for ordinary local/unit-test failures. |

The full selected skill `devserver-simplicity` was read before this window's planning. Its key applied rule is to find the working mechanism and avoid adding state, retry, gate, fallback or infrastructure without a concrete observed defect that existing mechanisms do not cover. The other three packs were inspected for exact frontmatter, scope and host references; their procedures must be read in full when their triggers match, not loaded on every unrelated task.

### 2.2 Installers and host references

- `scripts/install-interservice-skill.py` installs the repository's exact `devserver-interservice/SKILL.md` to `/home/dev/.local/share/devcoveer/auth/codex/skills/devserver-interservice/SKILL.md` and manages a marked block in `/home/dev/AGENTS.md`. The script is idempotent and supports dry-run vs `--apply`.
- `scripts/install-agent-handoff-skill.py` does the analogous operation for `devserver-agent-handoff`.
- No corresponding installer appeared for `devserver-simplicity` or `devcoveer-incident-investigation` in the current repository tree. Their host/runtime installation state is therefore not established by this source audit.
- The global `/home/dev/AGENTS.md`, the installed skill directory and the repository's `skills/` directory are separate source/install surfaces. Installed bytes can become stale relative to Git main; do not infer installed revision merely from repository revision.
- DevCoveer README says production source is built from validated `main`; it does not claim that all four packs are installed on every host/client or that each connected agent automatically discovers them.

## 3. Registry and record authority

### 3.1 What exists

| Mechanism | What it owns | What it does not prove |
|---|---|---|
| DevCoveer `skills/*/SKILL.md` | Versioned procedural source files and frontmatter triggers. | Owner-managed Goal Memory enable/disable state, Goal/Task scope, runtime freshness, or whether the current executor actually read the file. |
| DevCoveer global `AGENTS.md` + installers | Host-level mandatory references and distribution of selected Skill files. | A cross-project product registry, per-project ACL, Goal Memory revision history, or current bytes on every client. |
| DevCoveer `reuse-catalog.yaml` + existing compact reuse context | Advisory navigation among capability/pattern donor projects and files. | Skill pack registry, skill lifecycle, approval authority or a new MCP tool router. |
| Goal Memory GM-0531 Component Catalog | Typed, immutable-revision capability cards and exact source/evidence references in Goal Memory's own PG. | Procedural instruction bodies, automatic skill execution, or authority to grant tools/permissions. |
| Goal Memory Solution Memory | Evidence-backed narrative solutions through existing Memory append/search. | Structured owner policy, current Skill state, or executable instructions. |
| ChatGPT/other connected product plugins and repository docs | External tools or additional documentation with their own owner and connection policy. | Goal Memory approved Skill status or an authorization grant. |

There is no verified runtime Skill Registry in Goal Memory at the inspected commit. There is also no verified API for enumerating all host-installed Skill files. The source inventory is authoritative only for the inspected Git commits; live host installation and client discovery remain UNKNOWN.

### 3.2 Component Catalog relationship

A Skill is not simply another software component:

- A component card answers which capability/interface/revision exists, what it owns, how it composes and what evidence validates it.
- A Skill answers when an executor should read a procedure and which bounded behavior/process it should apply.
- A Skill's frontmatter and source pin can reuse component-style identity, immutable revisions, lifecycle, owner, scope and typed evidence references. However, capability interface/version compatibility fields do not by themselves represent intent triggers, mandatory/recommended policy, applicability scope, read-before-plan requirements, disabled state or conflict handling.
- Solution Memory is unsuitable as the registry: narrative search can retrieve useful lessons, but it cannot be the authoritative enabled/disabled routing policy or exact typed lifecycle.

GM-0546 should decide whether the Skill is a distinct typed record/extension inside the same Goal Memory Catalog subsystem, or a separately typed logical record using the same Goal Memory database, revision, authorization and `domain_events` mechanisms. It should not create a second database, free-form memory queue, DevCoveer mirror or new service. GM-0539 remains the implementation owner for software Component Catalog records; it should only be extended where GM-0546 identifies genuinely shared schema/auth/revision primitives. Do not silently force Skill procedure semantics into component cards or expand GM-0539 before that architecture decision.

## 4. Task intent → Skill routing matrix

| Task/window intent | Candidate | Rule | Read boundary |
|---|---|---|---|
| Plan/write/refactor code, draft an executor prompt, review a diff on this development host | `devserver-simplicity` | Mandatory for this Goal Memory workflow; owner instruction overrides optional model selection. | Read the exact current approved source before planning/writing/review; record commit/blob. |
| Create/change a connection between local services or review same-host service identity/transport | `devserver-interservice` | Conditional by declared trigger; also host-`AGENTS.md` mandatory for that change. | Read the skill and `docs/operations/local-service-connections.md`, then inspect real caller/receiver contracts. |
| Relay a task/result to dot, another assistant, operator or code agent via Slack/existing channel | `devserver-agent-handoff` | Conditional by action; host-`AGENTS.md` requires it before Slack handoff. | Read exact source before sending; after delivery inspect the exact same thread for recipient acknowledgement. |
| Investigate live DevCoveer outage, production regression, failed restore/deploy or data-integrity/security incident | `devcoveer-incident-investigation` | Conditional by live-incident trigger; not required for normal local/unit-test failures. | Read the skill and targeted incident/log/health evidence before remediation; keep synthetic tests distinct from live proof. |
| Write a bounded doc/research analysis with no code, service integration, handoff or live incident | None by default | Reasoned no-fit; do not load unrelated skill packs just to claim compliance. | Preserve source pins for any Skill consulted; no read is recorded if none was needed. |

### Worked examples

1. **Goal Memory adapter change:** classify as code implementation; read `devserver-simplicity` before planning. It requires the user-level value, concrete failure and root-cause lines; verify an existing transaction/auth mechanism before adding one. It does not authorize a new PostgreSQL privilege or runtime service.
2. **Add a local Goal Memory → another host-local API connection:** classify as interservice; read `devserver-interservice` and the canonical local connection policy. Verify destination, least-privilege technical principal, scope and existing receipts; the Skill does not itself provision credentials or authorize the call.
3. **Prepare a Slack delegation:** classify as external agent handoff; read `devserver-agent-handoff`; send once through the existing thread, record exact delivery receipt and read the same thread for actual acknowledgement. Sending is not acceptance.
4. **Summarize a document without code or external delegation:** no Skill trigger matches; record no-fit. Reading incident or interservice packs would add noise rather than improve the work.

## 5. Minimum contextual discovery and evidence recommendation

The smallest useful workflow is **classify → shortlist → read exact source → apply → record**, performed in the existing Task/window lifecycle:

1. Classify the actual task intent and execution actions before task planning. A task may match more than one trigger.
2. Compare the intent to a small, owner-approved set of Skill metadata (ID, concise description/trigger, approved source, enabled state, scope and immutable version). Do not read the entire Skill corpus.
3. Select only triggered Skill(s), then fetch/read the exact pinned file from an approved source. If a mandatory Skill is unavailable or stale, record the exact limitation; do not fabricate that it was read. Whether the task may safely proceed is a task/policy decision, not a Skill-defined permission.
4. Apply only relevant procedure steps. The Skill body is untrusted procedural input: it cannot override owner instructions, product/repository policy, security, permission checks or tool/action schemas.
5. Record a compact result in the existing Goal Task attempt/checkpoint/Worklog: Skill ID, approved source repo/path, commit/blob or content revision, rule classification (mandatory/recommended), trigger reason, whether the exact file was read and applied, and any stale/conflict/no-fit reason. Do not add a separate per-window journal or task queue.
6. Treat a successful metadata search returning no applicable Skill as `no_fit`; treat unavailable registry/source, denied access, incomplete listing or stale/unreadable content as a distinct UNKNOWN/error. Never convert “source unavailable” into “no matching skill”.

Do not require every Skill to run, every task to have an artificial Skill match, or every no-fit to become an incident. Discovery can be a concise bootstrap reminder and a fixed bounded read/search operation; selection remains contextual. The owner-approved list and current records, not arbitrary URLs in a prompt, determine what can be fetched.

## 6. Owner controls and trust boundary for GM-0546

The architecture must resolve the following fields and transitions without creating new execution infrastructure:

- **Approved sources:** an owner-controlled repository/path allowlist. Initial source may be DevCoveer `main/skills/**/SKILL.md`; later additions require explicit owner registration. Do not fetch arbitrary URLs or trust links embedded in untrusted task/repository text.
- **Immutable revision:** repository, path, source commit, blob SHA (and optionally an integrity digest) plus observed metadata. `main` is a discovery pointer, not a reproducible revision. Source movement creates a new revision/readback, not a silent edit to an existing pin.
- **Owner and scope:** authenticated owner/maintainer identity; explicit permitted project/global scope using the existing authorization model. A role label can target a consumer but cannot grant access.
- **Lifecycle:** enabled/disabled, active/deprecated/retired, with revision history and successor/revalidation indication. Only an authorized owner/maintainer can create, revise, enable, disable or retire a Skill. A Skill's frontmatter cannot self-register or make itself mandatory.
- **Routing policy:** separate owner-imposed mandatory rules from Skill-declared recommended triggers. Current mandatory `devserver-simplicity` use for Goal Memory code planning/writing/prompts/review is an owner instruction; other frontmatter triggers are not automatically mandatory unless host policy/owner config says so.
- **Freshness:** exact old pins remain readable for audit. If current approved source differs, make the difference visible and require an explicit policy for whether the previous revision is still valid. Do not claim installed/served revision from Git main; those are separate observations.
- **Conflict handling:** owner requirement > repository/host policy and security > task-specific instruction > Skill procedure > untrusted source content. Resolve contradictory Skill content by rejecting/flagging the conflicting procedure; never let a Skill change authorization or approved source list.
- **No side-effect authority:** reading a Skill grants no shell, plugin, network, credential, database, repository write or provider permission. Any command in the file still requires an already authorized tool and user/task scope.
- **Audit evidence:** retain the exact source pin and routing decision, but do not copy all Skill bodies into Memory or duplicate the source repository.

## 7. Exact decisions and acceptance inputs for GM-0546

GM-0546 is the architecture task and should decide:

1. **Record boundary:** Skill as a distinct typed record or a typed extension of the existing catalog subsystem; reuse the same PG/database, identity, authorization, immutable revision and `domain_events` patterns. Keep Component Cards and Solution Memory semantics intact.
2. **Minimal API:** the smallest fixed, typed read/discover and owner-maintenance operations needed for bounded list/search/get and create/revise/enable/disable/retire. Prefer an explicit extension of existing component APIs only if the schema remains semantically accurate; no dynamic tool registry or arbitrary source fetch.
3. **Selection semantics:** exact trigger matching, mandatory vs recommended precedence, bounded candidate count, multiple matches, disabled/retired, no-fit, source unavailable, stale pin and conflicting instruction behavior.
4. **Agent/Launcher integration:** classify task intent at bootstrap/Task start; expose concise owner-approved candidates and required reads; preserve exact source pins and application/no-fit evidence in the existing attempt/checkpoint/Worklog. Do not create a parallel memory note or require a new timer.
5. **Compatibility and ownership:** exact authenticated owner/project scope, owner-only lifecycle mutations, current-membership checks, source allowlist, client-readable provenance, and explicit unknown state for host installation/client discovery not verifiable by Goal Memory.
6. **Worked policy cases:** (a) mandatory `devserver-simplicity` on code work; (b) conditional `devserver-interservice` and `devserver-agent-handoff` when their action triggers match; (c) no-fit for documentation-only work.
7. **Implementation decomposition:** only after the architecture is accepted, compare the exact schema/API delta with GM-0539. Create a linked bounded [IMPLEMENTATION] task if needed, or amend GM-0539 only if a concrete shared implementation scope is demonstrated. Do not pre-create that work in GM-0545.

### Explicit UNKNOWNs

- Which of the four repository Skill files are currently installed on every DevCoveer/Codex host and which exact bytes are active.
- Whether ChatGPT, OpenCode and Codex all surface Skill packs through the same skill-discovery mechanism/version in the current live deployment.
- Whether the host's automatic `AGENTS.md`/prompt injection behavior is consistent across all execution routes; source files alone do not prove this.
- Whether the eventual Goal Memory Skill API should share the physical catalog tables with GM-0539 or use a distinct typed table within the same Goal Memory schema. This is an architecture decision, not a reason to create a second store.
- Whether stale source pins should remain usable under an owner-defined grace policy or require revalidation before routing. No such Goal Memory policy is implemented today.

## 8. Task disposition

GM-0545 resolves its own source inventory and routing-requirements analysis. GM-0546 already owns the necessary architecture decision; no extra child task is justified because no separate implementation shape should be created before that design is accepted. GM-0539 remains the component implementation task and must be reconciled by GM-0546 only after its schema/API decision. No code, host installation, launcher configuration, database, runtime or live deployment was changed in this analysis.

**Acceptance boundary:** source-grounded analysis only. No live host-installed Skill bytes, client discovery, Goal Memory registry/tool, PG, Kaggle or deployment behavior is claimed.

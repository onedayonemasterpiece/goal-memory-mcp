# Repository baseline — 2026-12-29

**Task:** GM-0001  
**Repository:** `onedayonemasterpiece/goal-memory-mcp`  
**Default branch:** `main`  
**Observed baseline commit before adding the decomposition register:** `f4bb2044a2a7dca49911035ac589204996f2b6c1`  
**Purpose:** distinguish existing executable implementation from design/simulation artifacts before planning code work.

## Observed repository structure

Read-only GitHub Contents API inventory at the baseline commit showed:

| Path | Type | Baseline SHA | Finding |
|---|---|---|---|
| `README.md` | file | `bf2913148742201c92708fed35686ac7ed85da27` | Project identity and links to design artifacts. |
| `docs/goal-memory-coordination-mcp-2026-12-27.md` | file | `1a675378307a1963df87e834c11aac107a3606e5` | Large canonical architecture/design document; not a deployed service. |
| `docs/goal-lifecycle-modeling-2026-12-27.md` | file | `2fbcc553053128705ed6f82308bc7cdb5bcf02ec` | Lifecycle/scenario model including v20 schedule/dispatch acceptance; not itself runtime implementation. |
| `docs/case-studies/rkb-mass-book-import-incident-2026-12-28.md` | file | `6fbe73d7256969fe6429f9bfb771d5c20727ee2b` | RKB donor/case-study evidence and operating scenario. |
| `continuations/goal-memory-coordination-mcp/WORKING_MEMORY.md` | file | `ad748024d21f3383edc53a91c490a8514b8530da` | Research/continuation history. |
| `tools/model_goal_lifecycle.py` | file | `64b83cc85742f097918bdbd54709a4050c4e24ae` | Offline lifecycle/window simulator (2,803 lines; 117,114 bytes at the observed baseline). |

The root listing had no `src/`, `tests/`, `pyproject.toml`, package/dependency manifest, server entrypoint or visible CI workflow directory. Direct read-only Contents lookups for `src`, `tests` and `pyproject.toml` returned 404 at this baseline. The repository reported zero open GitHub issues. These observations mean the current repository is a design/research seed plus one simulator, not an already runnable MCP application.

## Execution evidence boundary

- The lifecycle simulator is an offline model, not the Goal Memory MCP server.
- Existing RKB WSS/PG/BGE/Dataset code is donor infrastructure in another repository; this repository does not yet contain that runtime.
- No Goal Memory MCP initialize/list-tools test, application-level unit suite, schema migration suite, Kaggle integration, deployment receipt or ChatGPT connection receipt was found in the repository inventory.
- Absence of a repository path is not proof that no external host-side component exists. The Task Launcher/host callback audit is separately assigned to GM-0008.

## Consequences for decomposition

1. Start with short, source-backed donor audits before choosing the application package/runtime layout.
2. Do not write a second WSS endpoint, scheduler, PG daemon, BGE worker, task queue or recovery controller.
3. Treat each existing RKB component as reusable only after a current source/test read and record the exact donor commit SHA.
4. The first implementation slice must establish packaging, tests and a runnable minimal MCP server before implementing all domain tools.
5. The canonical Goal/Task/owner store remains unresolved until GM-0009. Do not create a replacement store just because this repository currently has no application code.
6. Keep the 2,803-line simulator as a model/test artifact; do not imply it is a server or that its scenarios prove integrations it does not execute.

## Verification method

Read-only GitHub repository metadata, branch, root/docs/tools/continuations Contents listings and exact existence checks for `src/`, `tests/` and `pyproject.toml`. No source files were changed during the baseline inventory itself.

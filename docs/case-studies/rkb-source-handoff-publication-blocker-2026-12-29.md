# RKB Source Handoff publication blocker — Goal Memory case study

**Case ID:** MC-2026-002

**Evidence window:** 2026-12-29 UTC  
**Purpose:** preserve the failure → root cause → recovery → code correction trail for Goal Memory's development-execution contract.  
**Disposition:** publication failure was reproduced and explained; a narrow DevCoveer correction is tested in an open draft PR but is not yet merged or deployed.

## Product outcome

A ChatGPT Launcher executor must be able to edit and test its own isolated Source Handoff, then publish the exact candidate commit to the intended existing `chatgpt/*` branch without taking over or mutating another task's checkout. The success boundary is not just a passing test: the candidate must be committed, pushed, read back from the exact remote ref, and then reviewed/merged/deployed when the owning Task requires those stages.

## Exact observed failure

RKB Comments task `RKB-FIOO-007`, Problem Key `inference.gemini-live.rkb-cli-screening-handler`, had a narrow corrective executor:

- Launcher job `b3f1bf17-24e1-47df-ab22-f6e444c1a60e`; request/workspace key `rkb-fioo007-live-session-detach-mayak-20261229-2340-01`.
- Isolated selector `handoff:src_3c302b50c993710785e25816`; base `70b4e0ca04d8cb50a77386ed9e99cf28977af3f2`.
- Exact intended paths: `scripts/production/rkb_gemini_live_rkb_cli_screening.py` and `tests/test_rkb_gemini_live_rkb_cli_screening.py`.
- The production change aligned the injected Live-session Protocol/finally cleanup with SDK-supported `detach()`, not unsupported `close()`. The test fake deliberately has no `close` method and asserts detach on success and a post-ingress failure.
- Focused command: `pytest -q tests/test_rkb_gemini_live_rkb_cli_screening.py -p no:cacheprovider`; operation `op_c7b8c7ca8e2093b3f956397f`; exit 0, 2 passed. The first executor's publication attempt ended BLOCKED; the source remained in its exact Handoff.

The failure was specifically in `handoff_commit_push`: it reported `branch_exists` because the PR branch `chatgpt/rkb-fioo007-gemini-live-cli-screening-20261229` was already checked out in a different preserved local worktree. The corrective Handoff was detached, with its own staged source. This was not a missing Launcher `task_ref`, an invalid `workspace_key`, or a loss of the two edited files.

## Verified root cause

On DevCoveer main `aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8`, `runtime/direct_actions.py::_handoff_commit_push` did the following after validating the Handoff's staged patch:

1. Checked the repository-wide local ref with `git show-ref --verify refs/heads/<target>`.
2. Rejected if the target branch already existed.
3. Otherwise tried `git switch -c <target>` before committing.

Linked worktrees share their common Git directory and branch refs. A valid detached Source Handoff therefore collided with a sibling worktree holding the destination branch. Creating or switching that branch was unnecessary: Git can create the commit from detached HEAD and push `HEAD:refs/heads/<target>` to the trusted remote without changing the sibling's checked-out branch. A normal non-force push already rejects a non-fast-forward remote update.

## Recovery and exact readback

The original handoff was preserved. No new checkout was created and the neighboring branch/worktree was not touched. The staged bytes were read from the exact Handoff and published as one linear child commit to the existing RKB PR branch using GitHub Git Data API:

- Expected previous remote head: `70b4e0ca04d8cb50a77386ed9e99cf28977af3f2`.
- Published commit: `6602f724800dd9b223e16c89f7434c32719ed205`, parent exactly the expected prior head.
- Remote ref advanced through an expected-old-SHA compare-and-swap; force=false.
- Production blob: `0c1f6ddcca2c2dce68c35db0629368717f353bd0`.
- Test blob: `413010dc9d239fb8a99b7056b15a8fdc6fae5c06`.
- Both files were fetched back from the new commit and their Git blob SHAs matched the created blobs.
- Re-run against that exact Handoff content: operation `op_55a859acc0330afb2b4faae9`, job `job_2161bfbeda71dba714ba9755`, exit 0, 2 passed.
- PR #11 remains OPEN/DRAFT/UNMERGED. There was no merge/deploy and no Gemini provider, controller, Kaggle, PostgreSQL, Dataset, database or VK action. This is supporting-code test evidence, not real provider or product acceptance.
- The result was handed back in the canonical RKB Slack thread at `1798582802.524309`.

This guarded Git Data operation is recorded as a one-time recovery receipt, not a new preferred route or a general permission to bypass DevCoveer. The normal route should work in the existing Source Handoff operation once the narrow fix is merged and installed.

## Corrective DevCoveer change

PR [#196](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/pull/196) changes only:

- `runtime/direct_actions.py`: remove local target-branch creation/switch; commit while detached; on replay, require the exact Handoff `baseSha` to be an ancestor of HEAD before pushing the same commit.
- `tests/test_direct_actions.py`: add a regression with the target branch checked out in a sibling linked worktree; verify publication leaves the sibling at its original HEAD and a replay reuses the same commit. The pre-existing successful-handoff fixture was also corrected to model the actual detached Source Handoff contract.

Candidate branch: `chatgpt/handoff-detached-push-20261230`; current head `d0268b076f2778deba041d84aa0b1275bf429b97`; base `aa3d450a7199a524a3cad7c39f772f0ce7dc3ab8`. GitHub Actions run `52626061927` passed: 602 passed, 6 skipped, 1 warning. Earlier run `52625839733` had 1 failure, 601 passed, 6 skipped; the failure was the pre-existing test fixture being attached to `main`, unlike a real detached Handoff. After fixing that fixture, the full run passed.

**Deployment boundary:** PR #196 is still OPEN/DRAFT/UNMERGED in this evidence snapshot. CI success does not prove that the DevCoveer production runtime has been rebuilt/restarted or that the live `handoff_commit_push` behavior changed. Verify merge, canonical runtime installation, and a live same-branch/sibling-worktree publication receipt before marking the fix live.

## Goal Memory implications and task disposition

- **GM-0544** remains ACCEPTED: the route/identity architecture was correct; the observed problem was a defect in the existing DevCoveer publication implementation, not a missing fourth route or public tool schema.
- **GM-0501** remains OPEN and must include the exact regression: a detached Handoff publishes while the target branch is held by a sibling worktree, without changing that sibling's HEAD, and replay is limited to the same base-descended commit.
- **GM-0518** remains OPEN and must trace the tested candidate → local commit → exact remote branch head → PR state → merged/deployed runtime readback, keeping each evidence boundary separate.
- No new GM task ID is warranted: the existing test-baseline and unified-evidence-trace tasks own these missing acceptance cases. No extra registry, queue, lease, lock, worktree manager or scheduler is justified.

## Explicit non-claims

This case study does not claim RKB Comments is complete. Gemini Live/Gemini/Gemma same-turn Dataset-backed product acceptance, FIOO-005 runtime topology, Main monitor/crawler outcomes and PR #11 integration remain separate acceptance work. The DevCoveer correction is only CI-tested in an unmerged draft PR.

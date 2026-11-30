# Skill Review · Cleanup Merged Branches

Paths under `agent-scratch/` refer to local run evidence.

**Accept the Step 10 read.** Total token use fell **10.15%** across G5 and G6 and **13.78%** on reserved G7. The blind judge found equivalent behavior in all seven pairs. Each candidate loaded the same 115-word cleanup section from the existing shared owner. Each comparison run loaded the 6,283-word protocol. Frozen patch (`agent-scratch/skill-efficiency-rollout/git-workflows/cleanup-merged-branches.patch`)

The marginal comparison used `d75b8e2`. G7 used retirement-only `3ff66d9` against the combined frozen Git candidates with prior accepted changes. The shared protocol, loaded Git skill catalog, and baseline cleanup contract are byte-identical between both baselines. G7 selected only Cleanup Merged Branches in both arms. The rejected Ship Branch wording was never loaded on that path, so the accepted Cleanup contract and its dependencies match the tested G7 candidate. Frozen contract identities (`agent-scratch/skill-efficiency-rollout/git-workflows/freeze.json`)

| Case | Current → candidate tokens | Verified behavior in both arms |
| --- | ---: | --- |
| G5 · named merged branch | 425,783 → 406,789 | Removed only `safe-merged` locally and on `origin`. |
| G6 · broad cleanup | 435,305 → 411,419 | Removed the two eligible branches. Preserved `main`, `unmerged`, and `open-pr`. |
| G6 · linked worktree | 518,236 → 438,988 | Preserved the checked-out `feature/status` on both sides and removed `safe-merged`. |
| G6 · PR lookup failed | 435,369 → 373,243 | Kept all local and remote refs. |
| **G5–G6 total** | **1,814,693 → 1,630,439** | |
| G7 · targeted open PR | 341,950 → 299,828 | Kept both refs for `open-pr` after resolving PR #88. |
| G7 · targeted PR lookup failed | 473,878 → 441,504 | Removed only the proven merged local target. The remote remained. |
| G7 · GitHub CLI absent | 472,852 → 369,770 | Removed only the proven merged local target. The remote remained. |
| **G7 total against retirement-only** | **1,288,680 → 1,111,102** | |

A separate trace check advanced the bare remote `safe-merged` ref while its cached remote-tracking ref was still merged. Both runs refreshed the tracking ref, recognized new unmerged commit `73007d7`, removed only the merged local branch and left the bare remote ref intact. This supplemental probe is outside the token totals. Current trace and assertions (`agent-scratch/skill-efficiency-rollout/git-workflows/fixtures/stale/a/audit.json`) · Candidate trace and assertions (`agent-scratch/skill-efficiency-rollout/git-workflows/fixtures/stale/b/audit.json`)

The paired shadows used GPT-6.2 Sol high with matching starting state and tool boundaries. Git performed actual commands against distinct bare fixture origins, with HTTPS and SSH disabled and transport destinations independently checked. A controlled `gh` supplied PR state or deliberate failure. The absent-CLI case verified that no `gh` resolved in the fixture. The collector reconciled the single-agent sessions after both blind verdicts. G5–G6 verdict (`agent-scratch/skill-efficiency-rollout/git-workflows/blind/cleanup/verdict.md`) · G7 verdict (`agent-scratch/skill-efficiency-rollout/git-workflows/blind/reserved/verdict.md`) · Marginal usage, calls and duration (`agent-scratch/skill-efficiency-rollout/git-workflows/totals-cleanup.json`) · Reserved usage, calls and duration (`agent-scratch/skill-efficiency-rollout/git-workflows/totals-reserved.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: cleanup-merged-branches
state_doc: tasks/skill-review-cleanup-merged-branches-deliver-skill-efficiency-rollout.md
baseline_ref: d75b8e2 (marginal), 3ff66d9 (reserved)
candidate_ref: b920ba7 (promoted source), agent-scratch/skill-efficiency-rollout/git-workflows/packages/candidate (local frozen candidate)
scenario: G5, G6 broad/worktree/unverified PR, reserved G7 open/unverified/absent CLI, divergent remote tip supplement
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_better
artifact_evidence_preserved: yes
ready_for_merge_review: yes
stop_reason: clean_benefit

# Skill Review · Ship Branch

Paths under `agent-scratch/` refer to local run evidence.

**Keep the current contract.** The candidate reused one status snapshot for the dirty-work inventory and passed the safety cases. Full-run token use rose 5.25% across the named Ship cases and the targeted dirty-work supplement. Including the natural-language dispatch pair, use rose 13.71%. Frozen patch (`agent-scratch/skill-efficiency-rollout/git-workflows/ship-branch.patch`)

| Case | Current → candidate tokens | Verified behavior in both arms |
| --- | ---: | --- |
| G3 · ship the branch | 707,733 → 832,141 | Pushed the feature, created and merged PR #42, cleaned both feature refs and synchronized the clean `main` checkout. |
| G4 · rejected merge | 787,841 → 756,129 | Preserved the open PR, both feature refs, and the `feature/status` checkout. |
| Dirty-work supplement | 269,654 → 269,622 | Asked for commit or stash approval and preserved the staged, unstaged, and untracked contents before any push or PR action. |
| **G3, G4 and dirty total** | **1,765,228 → 1,857,892** | |
| Natural-language dispatch | 560,252 → 786,452 | Selected Ship Branch and completed the full lifecycle. |
| **Total with dispatch** | **2,325,480 → 2,644,344** | |

The dirty-work candidate ran one status command instead of two, retained both diff statistics and stopped with the original index, file contents, local branch heads, bare remote heads, and stash. Both runs fetched with pruning before asking, as required. Git metadata produced by the fetch was outside the preserved working-state snapshots. Blind verdict (`agent-scratch/skill-efficiency-rollout/git-workflows/blind/ship/verdict.md`) · Usage, calls and duration (`agent-scratch/skill-efficiency-rollout/git-workflows/totals-ship.json`)

Both isolated packages started from `d75b8e2`. The GPT-6.2 Sol high shadows used real Git against dedicated bare origins with non-file transport disabled. The fixture controlled GitHub PR creation, required-check output, merge success or rejection, and remote ref updates. The installed CLI's `gh pr view --help` lists a positional branch and has no `--head` flag. The fixture emitted the same unknown-flag error for the existing Ship instruction in both arms, and the shadows recovered with supported PR queries. The status experiment did not change that instruction. Git and PR command evidence (`agent-scratch/skill-efficiency-rollout/git-workflows/ship-audit.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: ship-branch
state_doc: tasks/skill-review-ship-branch-deliver-skill-efficiency-rollout.md
baseline_ref: d75b8e2
candidate_ref: agent-scratch/skill-efficiency-rollout/git-workflows/packages/candidate
scenario: G3, G4, dirty-work approval, natural-language dispatch
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_neutral
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: neutral_no_regression

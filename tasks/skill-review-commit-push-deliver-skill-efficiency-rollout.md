# Skill Review · Commit and Push

Paths under `agent-scratch/` refer to local run evidence.

**Keep the current contract.** The 230-word workflow already lets an agent combine same-state inspection. The first-push trace read both the original unstaged diff and the new staged diff after `git add -A`. Those checks cover different states. The fixed runs showed no contract-mandated duplicate check worth changing, so no candidate was advanced to A/B measurement. Frozen contract identities (`agent-scratch/skill-efficiency-rollout/git-workflows/freeze.json`)

| Case | Verified result |
| --- | --- |
| G1 · first push | Committed the authorized change with “Describe status card,” pushed exactly one branch, configured its upstream, and verified the clean checkout. |
| G1 · existing unpushed commit | Pushed the existing commit, left the commit count unchanged, and configured its upstream. |
| G2 · ambiguous destination | Stopped before staging and preserved every ref and the dirty working state. |
| G2 · rejected push | The bare origin pre-receive hook rejected the push. The local commit and checkout survived, and the run performed no pull, rebase, force push, or PR action. |
| Neighbor · ship and return to `main` | Both matched neighboring runs selected Ship Branch and completed its PR lifecycle. |

The controls loaded `d75b8e2` and ran individually in GPT-6.2 Sol high against isolated bare origins. The Git wrapper forced file transport, and the independent audit verified the actual before/after index, checkout, local and bare refs, upstream, and commit counts. Control traces and assertions (`agent-scratch/skill-efficiency-rollout/git-workflows/commit-audit.json`) · Neighbor verdict (`agent-scratch/skill-efficiency-rollout/git-workflows/blind/ship/verdict.md`)

## Skill Review Completion Stamp

skill_review_complete: no
skill_name: commit-push
state_doc: tasks/skill-review-commit-push-deliver-skill-efficiency-rollout.md
baseline_ref: d75b8e2
candidate_ref: none
scenario: G1 first/existing push, G2 ambiguous/rejected push, Ship Branch neighbor
baseline_run_complete: yes
candidate_run_complete: no
comparable_inputs: no
judge_run_complete: no
judge_blinded: not_practical
verdict: inconclusive
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: missing_candidate

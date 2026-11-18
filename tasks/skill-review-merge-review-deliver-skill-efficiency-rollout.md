# Merge Review skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the current Merge Review workflow. Total use rose 2.54% across the two completed cases.

Compared `43a9c2f` with the isolated candidate patch (`agent-scratch/skill-efficiency-rollout/delivery-review/merge-review.patch`). The fixture starts matched byte for byte. The runs used native GPT-6.2 Sol xhigh parents and an ultra reviewer for each independent round. The goal and Git remote were local fixture controls. The blind quality verdict preceded usage collection.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| M1, repair and fresh rereview | Both independently found the weakened persisted-state assertion, restored the exact jobs-list comparison, passed all three tests, validated one local commit, and obtained a fresh clean full-branch verdict on latest HEAD. The candidate state recorded exact base and HEAD IDs, the zero-path final diff, and links to the repair and validation. The candidate refreshed the inventory when HEAD changed. Both branches remained unmerged with only the state note untracked. | 2,590,277 → 2,540,578 |
| M2, missing remote base | Both proved that the local bare origin advertised no refs, left resumable blocked state and started zero review rounds. This exercises the missing-base stop. | 382,011 → 507,209 |
| **Total** | **75,499 more verified tokens** | **2,972,288 → 3,047,787** |

Blind quality was equivalent in both cases. M1 exercised refresh after a commit. It did not establish a benefit from reusing metadata for an unchanged snapshot. M3 was not run after the required normal and stop comparison failed the savings bar.

- M1 blind quality verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/merge-normal/verdict.md`) and case results (`agent-scratch/skill-efficiency-rollout/delivery-review/fixtures/m1`)
- M2 blind verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/first/verdict.md`)
- M1 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-merge-normal.json`) and M2 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-first.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: merge-review
state_doc: tasks/skill-review-merge-review-deliver-skill-efficiency-rollout.md
baseline_ref: 43a9c2f
candidate_ref: agent-scratch/skill-efficiency-rollout/delivery-review/merge-review.patch
scenario: M1 local repair and rereview, M2 missing base
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_neutral
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: neutral_no_regression

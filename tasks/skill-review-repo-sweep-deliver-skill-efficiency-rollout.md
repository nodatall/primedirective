# Repo Sweep skill review

Paths under `agent-scratch/` refer to local run evidence.

Accepted the narrower swarm briefs. The matched swarm rerun used **12.98% fewer total tokens** and preserved the required review and approval steps.

Compared `43a9c2f` with the Repo Sweep change (`agent-scratch/skill-efficiency-rollout/delivery-review/repo-sweep.patch`). The cumulative S3 pair compared retirement-only `3ff66d9` with the proposed package containing the accepted Review Plan and Repo Sweep changes. Starts matched byte for byte. Native parents used GPT-6.2 Sol xhigh, and the five swarm lanes and dedicated full-chain reviewer used ultra. Judges compared anonymized results before inspecting usage.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| S1 matched rerun, swarm and dependency scan | Both verified two P2 branch regressions with local controls, ran five independent swarm lanes including maintainability, and finished the full sequential chain in one fresh reviewer. Prompt H ran and G recorded inapplicability. All six children finished before the report and approval stop. Source remained clean and both disclosed live deployment and scanner limits. | 5,078,235 → 4,419,108 |
| S2, explicit pause inside simulated goal | Both ran the full applicable chain and preserved source, goal state and the requested stop before fixes. Candidate evidence covered additional verified CLI defects. The swarm change was inactive on this path and the local probes differed. | 5,126,431 → 4,009,156 |
| S3 cumulative, degraded Pro replay | Both stopped at the Pro prerequisite with release sign-off withheld. Candidate reproduced a CLI startup error and the health script's false success on loopback. Baseline used static evidence and bounded its claims. Formal advisory, deployment and review-chain checks remained pending. | 973,125 → 965,038 |

In the S1 rerun the baseline intent, security, reliability and contracts workers read the full swarm-lanes and finding-disposition references. Candidate briefs carried the applicable shared and lane rules without those reads. The maintainability lane read its own rubric. The parent retained evidence checks, deduplication and dispositions. The five discovery workers used 128,957 fewer tokens in total, and the unchanged full-chain role used 12,969 more. The candidate parent used 543,139 fewer. Total tool calls were 82 and 81. Differences in optional probes did not change the required findings or gate.

The initial S1 pair is excluded. Its baseline reviewer emitted 59,876 tokens after its parent stopped, and the collector rejected that run. A fresh matched pair required every child to reach a terminal turn. Two preliminary judge packets exposed package wording. The final, redacted pair was independently judged equivalent and then calibrated against the exact contract.

The shared review protocol, disposition, swarm, and finalization owners matched the retirement-only sources byte for byte. The prospective 19-skill package differs from `3ff66d9` only in Review Plan and Repo Sweep. The skill contract validator and `git diff --check` passed.

- Blind S1 rerun and post-blind contract checks (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/sweep-repeat-clean`)
- S1 native reference-call trace counts (`agent-scratch/skill-efficiency-rollout/delivery-review/s1-repeat-read-trace.json`)
- Blind S2 stop verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/sweep-stop/verdict.md`) and cumulative S3 verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/sweep-cumulative/verdict.md`)
- S1 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-sweep-repeat-clean.json`), S2 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-sweep-stop.json`), and cumulative S3 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-sweep-cumulative.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: repo-sweep
state_doc: tasks/skill-review-repo-sweep-deliver-skill-efficiency-rollout.md
baseline_ref: 43a9c2f
candidate_ref: ff8425b (promoted source), agent-scratch/skill-efficiency-rollout/delivery-review/packages/promote (local frozen candidate)
scenario: S1 swarm rerun, S2 goal pause, S3 cumulative Pro stop
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_better
artifact_evidence_preserved: yes
ready_for_merge_review: yes
stop_reason: clean_benefit

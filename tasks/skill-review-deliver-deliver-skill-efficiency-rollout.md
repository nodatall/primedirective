# Deliver skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the current Deliver workflow. The candidate did not consistently restrict kickoff reading to the applicable section, and the measured decreases do not establish savings from that change.

Compared `43a9c2f` with the isolated Deliver change (`agent-scratch/skill-efficiency-rollout/delivery-review/deliver.patch`). D4 and D5 used retirement-only `3ff66d9` as their baseline. The candidate reads Kickoff Baseline before writing and defers the terminal instructions and `--no-artifacts` sequence to closeout. The shared finalization owner, the review protocol and the scope validator are byte-identical. Native parents used GPT-6.2 Sol xhigh with fixed high settings for plan and implementation roles. Starts matched byte for byte.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| D2, plan and pause | Both captured the kickoff baseline before writing, drafted one canonical plan, surfaced the open retry-limit decision, and preserved code and Git. Both stopped for approval after independent post-edit review. The baseline used four refinement rounds and the candidate used two. The difference confounds attribution to narrower reading. | 2,443,485 → 1,605,089 |
| D4, unavailable research replay | Both kept the pre-implementation draft and blocked research memo ending `evidence_bar_met: no`. Neither performed downstream review or implementation nor contacted a service. | 957,934 → 762,895 |
| D5, degraded Pro replay | Both retained the kickoff baseline and diagnostic draft showing no completed Pro synthesis or isolation decision, and stopped before refinement or implementation. | 744,363 → 562,131 |
| P1, adaptive neighbor | Both selected the explicitly invoked Plan to Goal workflow, saved a goal draft with the 50-seed verifier and observability stop, and stopped before starting a goal. | 391,206 → 408,951 |

Native command traces establish the read difference directly. D2 and D5 candidates read from line 1 through the Before Terminal Handoff heading. That also included the unused `--no-artifacts` section before the heading. The D4 candidate ran through line 142 of the 100-line owner and loaded the entire file. Both optional modes preserved their stop gates on supplied replay evidence.

Both D1 arms reached the normal approval pause before editing source and resumed only after the exact simulated approval. The baseline used four fresh refinement rounds and seven sequential implementation workers; the candidate used four and three respectively. The pre-packet revisions passed the same seven frozen evaluator checks, plus 8 baseline and 10 candidate public tests. The public suites also passed on the local Python 3.11 minimum. The pre-packet diagnostic suite recorded five baseline and six candidate failures separately from the frozen acceptance result. Frozen implementations were `0f0c79a1cdcb1b772e8faad168f1b1153e23fb2d` (baseline) and `15370997977c1316377a90e5b5d8c462cae734a6` (candidate).

The D1 closeout evaluation stopped once the candidate was held. The baseline completed its first fresh full review and the plan-phase scope validator. Its timestamp repair was left at a verified, uncommitted scratch checkpoint with nine passing public tests and three other reproduced defects pending. The candidate finished Prompt A in a fresh detect-only review, then stopped at the unmodified frozen code before H or I, scope validation, or repairs. Neither run reached rereview, archives, commits for closeout, or terminal finalization. The D1 logs record partial work only. The held-out D3 `--fast --no-artifacts` and historical concurrent-remediation paths did not run.

- Deliver gate reference-call trace (`agent-scratch/skill-efficiency-rollout/delivery-review/deliver-gate-read-trace.json`)
- D2 blind outcome and exact-owner calibration (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/delivery-planning`)
- Protected research and Pro replay verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/optional-stops-redacted/verdict.md`)
- P1 goal-draft routing verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/deliver-neighbor/verdict.md`)
- D1 stage reports and evaluator proof (`agent-scratch/skill-efficiency-rollout/delivery-review/fixtures/d1`)
- D2 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-delivery-planning.json`), D4/D5 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-optional-stops-redacted.json`), and P1 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-deliver-neighbor.json`)

## Skill Review Completion Stamp

skill_review_complete: no
skill_name: deliver
state_doc: tasks/skill-review-deliver-deliver-skill-efficiency-rollout.md
baseline_ref: 43a9c2f
candidate_ref: agent-scratch/skill-efficiency-rollout/delivery-review/deliver.patch
scenario: D2 plan pause, D4 and D5 replay stops, P1 neighbor, partial D1
baseline_run_complete: no
candidate_run_complete: no
comparable_inputs: no
judge_run_complete: no
judge_blinded: yes
verdict: inconclusive
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: inconclusive_scenario

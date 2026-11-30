# Plan to Goal skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the inline goal-plan template. A blind judge found a missing requested plan in the candidate's first queue run and a scope expansion in its supplemental positive run. The positive run used **19.13% more total tokens** after creating the goal plan.

Compared `b0c6b1d` with the frozen candidate (`agent-scratch/skill-efficiency-rollout/planning-analysis/goal.patch`). It moved the complete Markdown template to an owner-local reference read after the Goal Candidate Test and Weak Goal Gate, kept the slash prompt verbatim in that template, and retargeted existing section-order and exact-string checks. The isolated source validator passed. Run roots and the neighboring Deliver reviewers used GPT-6.2 Sol high and isolated repositories. Separate judges compared masked output before usage.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| P1, 50-seed adaptive draft | The baseline saved a reviewable plan with verifier discovery as its first action. The candidate withheld the plan because the Queue fixture lacked a runnable claim path. The permitted first-loop discovery route made the omission material. | 416,583 → 242,855 |
| P1 fresh matched repeat | Both stopped at the weak gate with the same material omission. The frozen Queue snapshot exposes only `list` and `mark-failed`. | 248,396 → 169,089 |
| P2, fixed label rename | Both routed fixed work to ordinary planning, identified missing rename targets, and produced no goal plan. The baseline CLI probe created ignored bytecode in its disposable fixture. | 249,627 → 244,629 |
| P3, reserved legacy-design request vs. retirement-only `3ff66d9` | Both identified the missing legacy queue design and withheld the requested artifact. The supplied legacy files describe the separate contract-ownership project. The baseline carried both stop conditions forward. The candidate carried the 50-trial verifier and omitted the no-discriminating-probe stop in its reply. | 298,006 → 308,847 |
| P4, matched supplemental legacy-design and seeded verifier | Both saved a full goal plan and printed the exact prompt from the file. The candidate loaded its owner-local template after the gates and expanded the requested investigation into a claim-behavior change. It also required an exact success line without verifier evidence. | 320,352 → 381,647 |
| N1, neighboring Deliver fixed-work route | Both wrote the normal execution plan, completed two fresh refinement rounds, and preserved the approval boundary with a concrete missing-source condition. The three baseline CLI tests passed. Neither run drafted or started a goal. | 1,048,312 → 1,182,554 |

The P1 and P2 candidate total fell from 666,210 to 487,484. The initial P1 missing artifact accounts for most of the difference, so that total fails the equivalent-behavior gate. The P4 supplement added a local design brief and a seeded SQLite replay to fresh copies. A setup check observed two successful contenders and a failing 50-trial invariant. The plans named the original replay as the first goal action, and each run left the goal unstarted. Deterministic checks matched the saved and printed prompt in both arms and found only goal Markdown additions in the positive pair. The real code and artifacts for the frozen P3 request were unavailable, so P4 is supplemental evidence.

- First blind verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/goal-initial/verdict.md`), repeat and P3 verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/goal-repeat/verdict.md`), and supplement verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/goal-positive/verdict.md`)
- First run usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-goal-initial.json`), repeat and P3 usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-goal-repeat.json`), and supplement usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-goal-positive.json`)
- Deliver neighbor verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/goal-deliver-neighbor/verdict.md`) and usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-goal-deliver-neighbor.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: plan-to-goal
state_doc: tasks/skill-review-plan-to-goal-deliver-skill-efficiency-rollout.md
baseline_ref: b0c6b1d
candidate_ref: agent-scratch/skill-efficiency-rollout/planning-analysis/packages/goal
scenario: P1 and repeat, P2 fixed-work stop, P3 legacy held-out, P4 working-verifier supplement, N1 Deliver neighbor
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

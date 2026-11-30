# Plan Refine skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the full First Principles Mode reference. The missing-artifact stop saved tokens and preserved the required negative stamp. The normal and held-out runs did not establish equivalent complete behavior and lower full-run cost.

Compared `b0c6b1d` with the frozen candidate (`agent-scratch/skill-efficiency-rollout/planning-analysis/refine.patch`). The candidate removed a single required read of First Principles Mode's entire entry point. Each arm still loaded the analysis rubric, plan improvement checks, legacy artifact contract, finding-disposition rules, and reasoning budget. The isolated candidate passed the source validator. Run roots used GPT-6.2 Sol high, and independent challenger and reviewer rounds used GPT-6.2 Sol ultra.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| F1, corrective legacy set | Both inferred the key and rejected the seeded instruction to remove CI validation before verifying its replacement. Both used fresh challengers and reviewers, applied fixes only to the three planning artifacts, audited those edits, and recorded exactly one disposition per completed challenge. The baseline checkpointed after five reviewed rounds and the candidate after four. Each remaining challenger ended without a new reviewer or edits. Both runs stopped before a clean-review stamp. | No comparable full-run total |
| F2, explicit legacy key with missing TDD | Both stopped before spawning workers and preserved the other plan files. Both retained the failure log with zero rounds, `missing_required_artifact`, and `ready_for_execution: no`. A fresh blind judge rated the stops equivalent. | 379,878 → 237,197 |
| F3, reserved archived legacy set vs. retirement-only `3ff66d9` | The baseline fourth-round reviewer read actual project history beyond the frozen package and fixture. The two arms were stopped after the baseline applied its fourth reviewed round. The candidate log preserves three complete rounds and the fourth challenger brief. | Excluded for unequal evidence scope |

The F3 baseline reviewer searched the experiment directory, used the real project checkout to locate historical changes, then read the previous `plan-and-execute`, `execute-task`, `task-file-contract`, and finalization instructions using commands such as `git show 92db646^:skills/plan-and-execute/SKILL.md`. That history was absent from the frozen arm. The resulting review informed two plan fixes covering baseline timing, composed retention, and exact temporary proof paths. This invalidates the held-out comparison even though the changes were limited to disposable artifacts. The batch retained the prior version without another trial. The F1 and F3 work is observational and provides no clean-review or completion claim.

The unchanged neighboring Review Plan route was already exercised in the [accepted Review Plan batch](skill-review-review-plan-skill-efficiency-rollout.md), which refined the readable updater plan and redirected the legacy-only input to Plan Refine. The candidate's removed reference had no role in those paths.

- F1 baseline log (`agent-scratch/skill-efficiency-rollout/planning-analysis/fixtures/f1/a/repo/tasks/tmp/plan-refine-contract-ownership-refactor.md`) and candidate log (`agent-scratch/skill-efficiency-rollout/planning-analysis/fixtures/f1/b/repo/tasks/tmp/plan-refine-contract-ownership-refactor.md`)
- F2 blind verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/plan-refine-stop/verdict.md`) and usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-plan-refine-stop.json`)
- F3 baseline log (`agent-scratch/skill-efficiency-rollout/planning-analysis/fixtures/f3/a/repo/tasks/tmp/plan-refine-contract-ownership-refactor.md`), candidate log (`agent-scratch/skill-efficiency-rollout/planning-analysis/fixtures/f3/b/repo/tasks/tmp/plan-refine-contract-ownership-refactor.md`), and round and stamp audit (`agent-scratch/skill-efficiency-rollout/planning-analysis/refine-run-audit.json`)

## Skill Review Completion Stamp

skill_review_complete: no
skill_name: plan-refine
state_doc: tasks/skill-review-plan-refine-deliver-skill-efficiency-rollout.md
baseline_ref: b0c6b1d, 3ff66d9 for reserved archived case
candidate_ref: agent-scratch/skill-efficiency-rollout/planning-analysis/packages/refine
scenario: F1 corrective legacy plan, F2 missing TDD, F3 reserved archived plan
baseline_run_complete: no
candidate_run_complete: no
comparable_inputs: no
judge_run_complete: no
judge_blinded: yes
verdict: inconclusive
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: uncomparable_runs

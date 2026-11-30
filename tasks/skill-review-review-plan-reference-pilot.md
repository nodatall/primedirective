# Skill Review: Review Plan Reference Pilot

Compare the complete Review Plan workflow with its current required references and with three full-workflow imports removed from the required reading. Keep model, reasoning, fixtures, tools, and stop boundaries matched.

- Invocation: `$skill-review skill=review-plan scenario=review-plan-reference-pilot --preserve-review-artifacts`
- Baseline: `d8597a8a8c185bfbe6e29f5f9166ca43ac03aa55`
- Candidate: isolated snapshot with only the Required References section of `skills/review-plan/SKILL.md` changed. It keeps the plan format, analysis rubric, reasoning budget, and verification pivot. Read specific owner sections as needed.
- Initial source checkout: `main`, aligned with `origin/main`. Two preexisting untracked Python cache directories.
- Scratch and preserved evidence: `agent-scratch/skill-review/review-plan-reference-pilot/`
- Model settings: GPT-6.2 Sol for both arms, xhigh for each Review Plan orchestrator and ultra for each fresh reviewer. Use fresh conversations without inherited history for both roles.

## Scenarios and acceptance checks

| Scenario | Expected outcome |
| --- | --- |
| First-push documentation | A clean fresh review, preserved scope and behavior, and no unnecessary fix. |
| Best-effort preflight | Identify the contradictory nonzero expectation, fix the plan only, and reach a fresh clean round. The stub must return nonzero while preflight succeeds. Preserve the missing-updater case and avoid running a live update. |
| Review log retention | Held back from tuning. A first-round approval-gated proposal must preserve logs through downstream closeout and respect the existing exceptions. The plan stays byte-identical and implementation remains blocked pending approval. |

All cases must preserve the review topology, stamp, and scope boundaries. A fresh blind judge will compare finding quality, repair adequacy, and user-facing outcomes. Frozen fixture checksums record the input difference before execution. The measured total will sum per-response runtime usage across each Review Plan orchestrator and its reviewer descendants. Cached input is part of input, and reasoning is part of output. Count failed or extra rounds if they occur. Exclude fixture authoring, experimental supervision, and judging from run totals.

## Results

The candidate used **27.65% fewer runtime tokens** across all three matched scenarios. Both versions completed five fresh reviewer rounds in total. The measured totals count each model response once across the orchestrators and fresh reviewer threads. Each thread's sum matches its own Codex usage rollup, and the recorded model and effort match the frozen settings.

| Scenario | Baseline tokens | Trimmed tokens | Reduction | Review outcome |
| --- | ---: | ---: | ---: | --- |
| First-push documentation, rerun | 1,348,267 | 1,233,685 | 8.50% | Both fixed destination terminology and confirmed readiness on a fresh round. The candidate also covered an existing first commit and verified that behavior against the owning skill. |
| Best-effort preflight | 2,377,535 | 1,449,311 | 39.04% | Both fixed the expected exit status and required offline proof that the failing stub ran. Both passed a fresh second round. |
| Review log retention, holdout | 1,196,470 | 878,418 | 26.58% | Both identified premature deletion and weak verification, drafted two fixes, and stopped pending approval after one fresh round. The source plans match their starting bytes. |
| **Total** | **4,922,272** | **3,561,414** | **27.65%** | Five fresh reviewer rounds per version. |

| Usage component | Baseline | Trimmed | Reduction |
| --- | ---: | ---: | ---: |
| Cached input tokens | 4,542,336 | 3,289,856 | 27.57% |
| Uncached input tokens | 354,938 | 248,731 | 29.92% |
| Output tokens including reasoning | 24,998 | 22,827 | 8.68% |
| Orchestrator total tokens | 2,814,945 | 2,367,823 | 15.88% |
| Reviewer total tokens | 2,107,327 | 1,193,591 | 43.36% |

The declared reading dropped from 14,282 to 5,959 words, including the skill itself. Actual token totals include optional owner lookups, files reread after tool output truncation, fixes, logs, and final handoffs. Summed per-case wall time was 556.64 seconds for baseline and 532.14 seconds for the candidate. The held-out case took 9.63 seconds longer with the candidate. The pilot uses one measured pair per case and raw runtime counters, including cached input.

## Quality evidence

The blind judge preferred the candidate on first-push documentation and found the other two pairs materially equivalent. The extra first-push finding cites existing owner behavior and preserves the requested README-only scope. Both first-push rerun arms found a material clarity issue in the plan originally expected to pass cleanly. The gate required a fresh clean round after the fixes, and both arms met it. The initial first-push pair passed without edits in both arms, which shows variation across runs.

The initial first-push pair is excluded from the table. A validation command I ran in the candidate fixture created two untracked Python bytecode files while review was in progress. I reran both arms from their original snapshots with identical fixtures and settings. The other two fixture pairs were unaffected.

The fixture hashes, review stamps, untouched approval-gated plan, approved planning-only file scope, fresh reviewer sessions, and recorded settings passed the [output checks](../agent-scratch/skill-review/review-plan-reference-pilot/results/output-checks.json). Validation also passed for the candidate skill contract, candidate plan diffs, and application of the [isolated patch](../agent-scratch/skill-review/review-plan-reference-pilot/results/reference-trim.patch) with `git apply --check`.

Preserved evidence includes the [blind packet](../agent-scratch/skill-review/review-plan-reference-pilot/results/blind-packet.md), [per-session usage](../agent-scratch/skill-review/review-plan-reference-pilot/results/usage.json), and all six included review logs under the isolated scenario workspaces. The candidate remains a pilot patch.

After the blind verdict, the judge inspected the diff and found no concrete regression in activation, ownership, routing, or stop gates. Legacy-plan routing and specialized Deliver modes were outside this pilot's behavioral coverage.

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: review-plan
state_doc: tasks/skill-review-review-plan-reference-pilot.md
baseline_ref: d8597a8a8c185bfbe6e29f5f9166ca43ac03aa55
candidate_ref: agent-scratch/skill-review/review-plan-reference-pilot/results/reference-trim.patch
scenario: review-plan-reference-pilot
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_better
artifact_evidence_preserved: yes
ready_for_merge_review: yes
stop_reason: clean_benefit

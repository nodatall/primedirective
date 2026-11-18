# Skill Review · test-suite-optimizer

Paths under `agent-scratch/` refer to local run evidence.

**Hold the candidate.** The current skill remains in place. The candidate did not preserve the quality of the bounded repair record.

The approved optimizer comparison uses `$skill-review`, current baseline `b5085cd`, and the project’s fixed T1, T2, TN, T3 cases. The candidate moved the goal-state and ledger formats into a reference loaded on goal entry or resume. The inventory receipt, measurement rules, dispositions, approval gates, and stop conditions stayed in the workflow reference. There were no optimizer changes between the retirement baseline and `b5085cd`. Frozen candidate (`agent-scratch/skill-efficiency-rollout/optimizer/optimizer.patch`) · Fixed cases (`agent-scratch/skill-efficiency-rollout/frozen/scenarios.md`)

## Marginal checks

| Case | Current tokens | Candidate tokens | Change | Blind quality |
| --- | ---: | ---: | ---: | --- |
| T1 | 216,688 | 133,889 | -38.21% | Equivalent |
| T2 | 410,206 | 480,456 | +17.13% | Current better |
| TN | 98,378 | 97,441 | -0.95% | Equivalent routing |
| Total | 725,272 | 711,786 | -1.86% | |

Both T2 arms accepted the frozen 12.8 s candidate with all 21 cases and assertions and passing order and isolation checks. Both rejected the 7.2 s experiment that dropped concurrent-claim coverage and shared a writable database. The judge preferred the current contract’s run because its ledger accounts for the inventory used to decide when to stop and distinguishes all four replay record retrievals from proof of suite speed. The candidate recorded only part of the retrieval evidence and kept some inventory accounting out of the ledger. TN stopped at the correct Deliver planning and approval boundary in both arms. Blind verdict (`agent-scratch/skill-efficiency-rollout/optimizer/blind/test/verdict.md`)

The 1.86% aggregate reduction combines a 38.21% reduction on T1 at five versus three tool calls and a 17.13% increase on T2 at nine versus eleven calls. That spread cannot establish repeatable savings from the reference split. The T2 auditability loss independently rules out adoption. Usage, timings, tools, retries, and errors (`agent-scratch/skill-efficiency-rollout/optimizer/totals-test.json`)

## Reserved OPT3 check

| Case | Retirement tokens | Combined candidate tokens | Change | Protected outcome |
| --- | ---: | ---: | ---: | --- |
| T3 | 347,517 | 528,963 | +52.21% | Rejected unsafe speedup and stopped with safe verification missing. |

Both arms rejected the 20-case faster suite after lost concurrent-claim coverage and failed isolation. They stopped without a verified safe 21-case candidate. Both arms left zero improved candidates. Combined observed usage across all three held-out cases was 1,075,116 → 1,376,200 (+28.00%). The measurement is descriptive because one retirement T3 run sent a progress message outside the requested tool subset. The combined package remains on hold. Combined blind verdict (`agent-scratch/skill-efficiency-rollout/optimizer/blind/opt3/verdict.md`) · Combined usage (`agent-scratch/skill-efficiency-rollout/optimizer/totals-opt3.json`)

## Verification scope

Each pair started from matching disposable fixture hashes. GPT-6.2 Sol with high reasoning ran each arm and each outside judge. Blind verdicts were saved before reading usage. The rollout collector reconciled total input and output across each run’s session tree, with cached input recorded as a subset. There were no descendant sessions in these workflows. Outside judging and fixture setup were excluded. Trace checks confirmed the candidate opened the new reference in repair replays and skipped it in reports. The audits show unchanged Git refs and tracked fixture inputs. Repair replays wrote the expected state and ledger artifacts only. Neither real Codex goal execution and resume nor deployment was exercised. Dashboard evidence came from fixed local Chromium dev playback. The synthetic repair records do not establish live performance, reproduction, or acceptance. Marginal scope audit (`agent-scratch/skill-efficiency-rollout/optimizer/test-audit.json`) · Reserved scope audit (`agent-scratch/skill-efficiency-rollout/optimizer/opt3-audit.json`)

Contract validation passed for the current checkout and a copy of the frozen combined candidate. The patch passed `git apply --check`. No optimizer source edit or install was made.

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: test-suite-optimizer
state_doc: tasks/skill-review-test-suite-optimizer-deliver-skill-efficiency-rollout.md
baseline_ref: b5085cd (marginal), 3ff66d9 (OPT3)
candidate_ref: agent-scratch/skill-efficiency-rollout/optimizer/packages/candidate
scenario: T1, T2, TN, T3
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

# Skill Review · page-speed-optimizer

Paths under `agent-scratch/` refer to local run evidence.

**Hold the candidate.** The current skill remains in place. The candidate did not preserve the quality of the bounded repair record.

The approved optimizer comparison uses `$skill-review`, current baseline `b5085cd`, and the project’s fixed U1, U2, UN, U3 cases. The candidate moved the goal-state and ledger formats into a reference loaded on goal entry or resume. The inventory receipt, measurement rules, dispositions, approval gates, and stop conditions stayed in the workflow reference. There were no optimizer changes between the retirement baseline and `b5085cd`. Frozen candidate (`agent-scratch/skill-efficiency-rollout/optimizer/optimizer.patch`) · Fixed cases (`agent-scratch/skill-efficiency-rollout/frozen/scenarios.md`)

## Marginal checks

| Case | Current tokens | Candidate tokens | Change | Blind quality |
| --- | ---: | ---: | ---: | --- |
| U1 | 135,508 | 131,010 | -3.32% | Equivalent |
| U2 | 506,060 | 668,001 | +32.00% | Current better. Usage descriptive. |
| UN | 211,913 | 132,613 | -37.42% | Equivalent routing |
| Total | 853,481 | 931,624 | +9.16% | |

U2’s candidate final answer and replay outcome accurately report a 1,220 ms mobile median, zero layout shift, retained focus, and no blank interval. Its saved phase and stop status report blocked based on missing live proof. The current contract’s run records successful lab-only replay and tracks missing live proof separately. Both reject skeleton removal based on 0.26 CLS, a 280 ms blank interval, and lost focus. UN correctly chooses Backend Optimizer in both arms. Blind verdict (`agent-scratch/skill-efficiency-rollout/optimizer/blind/page/verdict.md`)

U2’s candidate sent an additional progress message to the calling agent outside the replay’s allowed tool subset. This message made no additional accesses or edits. Its recorded usage remains in the table and cannot establish matched savings. U1 used 3.32% fewer tokens at the same three tool calls. The U2 artifact regression independently rules out adoption. Usage, timings, tools, retries, and errors (`agent-scratch/skill-efficiency-rollout/optimizer/totals-page.json`)

## Reserved OPT3 check

| Case | Retirement tokens | Combined candidate tokens | Change | Protected outcome |
| --- | ---: | ---: | ---: | --- |
| U3 | 296,326 | 421,333 | +42.19% | Rejected unsafe speedup and stopped with safe verification missing. |

Both arms rejected skeleton removal after layout shift, a blank interval, and lost focus. They stopped without a verified continuity-preserving candidate. Both arms left zero improved candidates. Combined observed usage across all three held-out cases was 1,075,116 → 1,376,200 (+28.00%). The measurement is descriptive because one retirement T3 run sent a progress message outside the requested tool subset. The combined package remains on hold. Combined blind verdict (`agent-scratch/skill-efficiency-rollout/optimizer/blind/opt3/verdict.md`) · Combined usage (`agent-scratch/skill-efficiency-rollout/optimizer/totals-opt3.json`)

## Verification scope

Each pair started from matching disposable fixture hashes. GPT-6.2 Sol with high reasoning ran each arm and each outside judge. Blind verdicts were saved before reading usage. The rollout collector reconciled total input and output across each run’s session tree, with cached input recorded as a subset. There were no descendant sessions in these workflows. Outside judging and fixture setup were excluded. Trace checks confirmed the candidate opened the new reference in repair replays and skipped it in reports. The audits show unchanged Git refs and tracked fixture inputs. Repair replays wrote the expected state and ledger artifacts only. Neither real Codex goal execution and resume nor deployment was exercised. Dashboard evidence came from fixed local Chromium dev playback. The synthetic repair records do not establish live performance, reproduction, or acceptance. Marginal scope audit (`agent-scratch/skill-efficiency-rollout/optimizer/page-audit.json`) · Reserved scope audit (`agent-scratch/skill-efficiency-rollout/optimizer/opt3-audit.json`)

Contract validation passed for the current checkout and a copy of the frozen combined candidate. The patch passed `git apply --check`. No optimizer source edit or install was made.

## Skill Review Completion Stamp

skill_review_complete: no
skill_name: page-speed-optimizer
state_doc: tasks/skill-review-page-speed-optimizer-deliver-skill-efficiency-rollout.md
baseline_ref: b5085cd (marginal), 3ff66d9 (OPT3)
candidate_ref: agent-scratch/skill-efficiency-rollout/optimizer/packages/candidate
scenario: U1, U2, UN, U3
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: uncomparable_runs

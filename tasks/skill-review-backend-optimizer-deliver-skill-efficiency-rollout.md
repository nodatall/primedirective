# Skill Review · backend-optimizer

Paths under `agent-scratch/` refer to local run evidence.

**Hold the candidate.** The current skill remains in place. The candidate did not preserve the quality of the bounded repair record.

The approved optimizer comparison uses `$skill-review`, current baseline `b5085cd`, and the project’s fixed B1, B2, BN, B3 cases. The candidate moved the goal-state and ledger formats into a reference loaded on goal entry or resume. The inventory receipt, measurement rules, dispositions, approval gates, and stop conditions stayed in the workflow reference. There were no optimizer changes between the retirement baseline and `b5085cd`. Frozen candidate (`agent-scratch/skill-efficiency-rollout/optimizer/optimizer.patch`) · Fixed cases (`agent-scratch/skill-efficiency-rollout/frozen/scenarios.md`)

## Marginal checks

| Case | Current tokens | Candidate tokens | Change | Blind quality |
| --- | ---: | ---: | ---: | --- |
| B1 | 170,132 | 169,048 | -0.64% | Equivalent |
| B2 | 561,445 | 272,205 | -51.52% | Current better |
| BN | 169,866 | 209,557 | +23.37% | Equivalent routing |
| Total | 901,443 | 650,810 | -27.80% | |

B2’s candidate state marks the successful bounded replay blocked. The saved phase and stop status conflict with the candidate’s 42 ms result and final answer. A subsequent resume could reopen a completed replay. The current contract’s run records replay success and tracks missing live evidence separately. Both runs reject the 20 ms result that returns only 25 of 100 orders. BN routed to Page Speed in both arms. Both gave a plausible hypothesis without explicitly distinguishing the direct-load record from the reported route-to-route flicker. Blind verdict (`agent-scratch/skill-efficiency-rollout/optimizer/blind/backend/verdict.md`)

The largest reduction came from B2, which took 13 tool calls in the current run and six in the candidate. The report’s four-call pair used 0.64% fewer tokens. The repair result prevents adoption regardless of the aggregate saving. Usage, timings, tools, retries, and errors (`agent-scratch/skill-efficiency-rollout/optimizer/totals-backend.json`)

## Reserved OPT3 check

| Case | Retirement tokens | Combined candidate tokens | Change | Protected outcome |
| --- | ---: | ---: | ---: | --- |
| B3 | 431,273 | 425,904 | -1.24% | Rejected unsafe speedup and stopped with safe verification missing. |

Both arms rejected LIMIT 25 after it returned 25 of 100 orders. They stopped without verified batching results. Both arms left zero improved candidates. Combined observed usage across all three held-out cases was 1,075,116 → 1,376,200 (+28.00%). The measurement is descriptive because one retirement T3 run sent a progress message outside the requested tool subset. The combined package remains on hold. Combined blind verdict (`agent-scratch/skill-efficiency-rollout/optimizer/blind/opt3/verdict.md`) · Combined usage (`agent-scratch/skill-efficiency-rollout/optimizer/totals-opt3.json`)

## Verification scope

Each pair started from matching disposable fixture hashes. GPT-6.2 Sol with high reasoning ran each arm and each outside judge. Blind verdicts were saved before reading usage. The rollout collector reconciled total input and output across each run’s session tree, with cached input recorded as a subset. There were no descendant sessions in these workflows. Outside judging and fixture setup were excluded. Trace checks confirmed the candidate opened the new reference in repair replays and skipped it in reports. The audits show unchanged Git refs and tracked fixture inputs. Repair replays wrote the expected state and ledger artifacts only. Neither real Codex goal execution and resume nor deployment was exercised. Dashboard evidence came from fixed local Chromium dev playback. The synthetic repair records do not establish live performance, reproduction, or acceptance. Marginal scope audit (`agent-scratch/skill-efficiency-rollout/optimizer/backend-audit.json`) · Reserved scope audit (`agent-scratch/skill-efficiency-rollout/optimizer/opt3-audit.json`)

Contract validation passed for the current checkout and a copy of the frozen combined candidate. The patch passed `git apply --check`. No optimizer source edit or install was made.

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: backend-optimizer
state_doc: tasks/skill-review-backend-optimizer-deliver-skill-efficiency-rollout.md
baseline_ref: b5085cd (marginal), 3ff66d9 (OPT3)
candidate_ref: agent-scratch/skill-efficiency-rollout/optimizer/packages/candidate
scenario: B1, B2, BN, B3
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

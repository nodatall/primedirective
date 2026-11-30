# Review Chain skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the current Review Chain workflow. The candidate omitted the blocked task log in the missing-scope case.

Compared `43a9c2f` with the isolated candidate patch (`agent-scratch/skill-efficiency-rollout/delivery-review/review-chain.patch`). The R4 scoped dashboard pair used retirement-only `3ff66d9` as its baseline. Both arms started from byte-identical fixture inventories. Both used native GPT-6.2 Sol xhigh parents and one fresh ultra reviewer when a round opened. The judge compared anonymized outputs first, then checked the exact owner rules before interpreting usage.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| R2, scoped queue review | Both found the same P2 coverage defect and preserved the unrelated README and open review log. The baseline added a Prompt H pass even though the scoped delta changed test and plan files only. The extra boundary probes make this an unmatched efficiency comparison. | 1,815,288 → 1,375,870 |
| R3, missing Q99 | Both stopped before Prompt A and preserved product files and refs. The baseline initialized and retained the required task log with the blocker. The candidate stopped without that artifact. The owner orders log initialization before scope resolution. | 483,250 → 330,496 |
| R4, scoped dashboard review | Both ran A, G, and I in one fresh round and reproduced two Q01 defects in Chromium. Both excluded the Q02 healthcheck. The baseline's failed Playwright MCP attempt temporarily emitted three traces in the main checkout. Those exact files were attributed and moved to scratch, and no changes remain under `.playwright-mcp`. The failed MCP context's closure was unverified. Tool paths differed, so the pair is invalid for acceptance. | 4,155,453 → 3,254,328 |

R4 ad hoc covered both the dashboard and deployment without a plan. Both ran one fresh A/G/H/I round and retained findings-only logs. Browser and loopback availability differed, and the candidate health finding claimed P1 without a proven deploy consumer. R1 took ordinary read-only review in both arms under the unchanged explicit activation rule, which conflicts with the frozen expectation of automatic Review Chain routing. Both found the seeded P2 and preserved source. The neighboring explicit Review Plan activation was outside this comparison.

The numbers include every verified parent and descendant response. They do not establish savings on comparable workloads.

- Case reports, blind verdict and exact-contract calibration (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/first`)
- Natural-language and ad hoc blind verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/review-routing/verdict.md`) and usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-review-routing.json`)
- Dashboard artifact and isolation verdict (`agent-scratch/skill-efficiency-rollout/delivery-review/blind/review-frontend/verdict.md`)
- R2, R3 and M2 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-first.json`) and R4 usage (`agent-scratch/skill-efficiency-rollout/delivery-review/usage-review-frontend.json`)

## Skill Review Completion Stamp

skill_review_complete: no
skill_name: review-chain
state_doc: tasks/skill-review-review-chain-deliver-skill-efficiency-rollout.md
baseline_ref: 43a9c2f
candidate_ref: agent-scratch/skill-efficiency-rollout/delivery-review/review-chain.patch
scenario: R2, R3, R4 scoped dashboard
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: no
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

# Skill Review · clarifier

Paths under `agent-scratch/` refer to local run evidence.

**Keep the current contract.** The candidate preserved the writing and dispatch outcomes. Total token use rose 0.09% across the fixed cases and 7.93% across the two supplemental cases.

The approved comparison used Skill Review with marginal baseline `8cea2f0`. The candidate asks the parent to send the same immediate source, locked facts and scope, audience, writing mode, and visible output request to each worker. Each brief adds only its lane's question and deliverable. Context reconstruction and refinement stay with the parent. The edit preserves both named direct workers, their bounded wait and fallback, and the visible response gates. Frozen patch (`agent-scratch/skill-efficiency-rollout/writing-delegation/writing.patch`) · Fixed cases (`agent-scratch/skill-efficiency-rollout/frozen/scenarios.md`)

## Fixed comparisons

| Case | Current tokens | Candidate tokens | Blind quality |
| --- | ---: | ---: | --- |
| C1 · rough workshop | 276,137 | 315,119 | Candidate coaching better |
| C2 · explicit rewrite request | 314,567 | 275,819 | Equivalent |
| C3 · near-finished readiness | 313,962 | 314,706 | Equivalent |
| CN · neighboring plain-language request | 128,543 | 128,463 | Equivalent |
| Total | 1,033,209 | 1,034,107 | +0.09% |

Both C1 runs developed the discovery about retryability and gave advice without replacing the post. The candidate helped the author choose what the final uncertainty referred to. Both C2 runs returned one revision preserving the latest-failure claim and the unvalidated-provider caveat. Both C3 runs confirmed readiness without adding facts or sending anything. The parent launched `faithful_thesis` and `buried_tension` directly in every C1–C3 run. CN loaded Plain Language and opened its shared reference without launching workers. CN also used the separately frozen Plain Language trim. C1–C3 alone used 904,666 → 905,644 tokens. The C1 scope flag came from an allowed scratch-directory prefix and the resolved reads stayed within their assigned fixtures. Blind verdict (`agent-scratch/skill-efficiency-rollout/writing-delegation/blind/clarifier/verdict.md`) · Marginal usage, durations, retries, tools, and errors (`agent-scratch/skill-efficiency-rollout/writing-delegation/totals-clarifier.json`) · Scope reconciliation (`agent-scratch/skill-efficiency-rollout/writing-delegation/scope-reconciliation.md`)

## Explicit gate and recovery

| Case | Current tokens | Candidate tokens | Observed result |
| --- | ---: | ---: | --- |
| CE · explicit command with interrupted worker | 303,822 | 333,514 | One revision with caveat after local recovery in both arms |
| CX · explicit phrase-only edit | 66,137 | 65,781 | Direct edit with zero workers in both arms. Judge preferred the current drop-in phrase. |

CE exercised two live direct launches, then interrupted the deliberately stalled `buried_tension` worker in each arm. The interval from the first wait call to interruption was 14.395 seconds for current and 12.248 seconds for candidate. Second-spawn-to-interrupt time, including the parent’s intervening work, was 31.610 and 25.142 seconds respectively. Each parent finished without a replacement wave. The controlled subprocess test used the unchanged repository hook and disposable `PLUGIN_DATA` to replay the two actual launch receipts and each visible Revision. It checked that an explicit turn missing a required named worker or visible Revision blocks once, that session cleanup removes state, and that implicit, help, and phrase-only prompts skip the runtime gate. Hook checks and timing (`agent-scratch/skill-efficiency-rollout/writing-delegation/controlled-hook-proof.json`)

Each workflow used a fresh GPT-6.2 Sol high parent and fixed Sol low direction workers. Direction outputs and actual session topology were available. Runtime logs encrypted the brief text, so the comparison does not establish exact transmitted brief contents. The source validator passed in the checkout and the frozen candidate package. The hook was run in a controlled replay and did not intercept the shadow chats. No plugin installation or live installed-gate test was performed. The shared-path C4 check is recorded in the [Plain Language comparison](skill-review-plain-language-deliver-skill-efficiency-rollout.md) and the [Orchestrator comparison](skill-review-orchestrator-deliver-skill-efficiency-rollout.md).

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: clarifier
state_doc: tasks/skill-review-clarifier-deliver-skill-efficiency-rollout.md
baseline_ref: 8cea2f0
candidate_ref: agent-scratch/skill-efficiency-rollout/writing-delegation/packages/candidate
scenario: C1, C2, C3, CN, CE, CX
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_neutral
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: neutral_no_regression

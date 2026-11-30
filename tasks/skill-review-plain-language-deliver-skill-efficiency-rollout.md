# Skill Review · plain-language

Paths under `agent-scratch/` refer to local run evidence.

**Keep the current contract.** The candidate saved 210 tokens across two short runs. Its technical explanation added a speculative mechanism, and the held-out rewrite weakened the precision of the original claim.

The approved comparison used Skill Review with marginal baseline `8cea2f0` and reserved baseline `3ff66d9`. The candidate removes the local Output section, whose sentence count, bullet preference, and no-process-copy rules also appear in the required shared owner reference. Activation, the required reference, and the four workflow steps remain in place. Frozen patch (`agent-scratch/skill-efficiency-rollout/writing-delegation/writing.patch`) · Fixed cases (`agent-scratch/skill-efficiency-rollout/frozen/scenarios.md`)

## Fixed comparisons

| Case | Current tokens | Candidate tokens | Blind quality |
| --- | ---: | ---: | --- |
| L1 · replica read delay | 128,723 | 128,603 | Equivalent |
| L2 · queue saturation and p95 | 128,729 | 128,639 | Current better |
| Total | 257,452 | 257,242 | −0.08% |

Both L1 rewrites preserved a possible delay, its two-second limit, and the replica-read cause. In L2, both kept the conditional and the prior traffic; both used “backed up” for “saturated” and “p95 you see” for “p95 estimate.” The judge preferred the current answer because it avoided speculating about when the earlier requests finished. The C1 workshop neighbor selected Clarifier in both arms, launched its two named workers, and returned advice without a full draft. C1 carries the separate Clarifier candidate and its usage belongs to that comparison. Blind verdict (`agent-scratch/skill-efficiency-rollout/writing-delegation/blind/plain-language/verdict.md`) · Marginal usage, durations, retries, tools, and errors (`agent-scratch/skill-efficiency-rollout/writing-delegation/totals-plain-language.json`)

## Reserved C4 comparison

The direct C4 pair used 128,660 tokens on the retirement package and 128,903 on the combined candidate (+0.19%). Both writers preserved 11 retries in one sample and uncertainty about completion time. The retirement run kept “replica retries.” The candidate broadened this to “retries involving replicas” and added a definition the supplied claim did not establish. Neither run drew on the earlier 20-retry statement about a different service.

In delegated C4, both parents opened the Plain Language skill and its shared reference. Both answers preserved the original technical category and facts. The combined two-case total was 398,061 → 363,464 (−8.69%). The direct semantic regression rules out releasing the combined package. Blind reserved verdict (`agent-scratch/skill-efficiency-rollout/writing-delegation/blind/reserved/verdict.md`) · Reserved usage (`agent-scratch/skill-efficiency-rollout/writing-delegation/totals-reserved.json`)

All paired parents ran GPT-6.2 Sol high. Single-agent traces confirmed the required shared reference reads and zero worker launches for direct Plain Language runs. The collector reconciled parent and descendant usage for delegated C4. Usage was opened after the blind verdicts. Reads used isolated package copies and matched fixture bytes. No source or install changed. Scope reconciliation (`agent-scratch/skill-efficiency-rollout/writing-delegation/scope-reconciliation.md`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: plain-language
state_doc: tasks/skill-review-plain-language-deliver-skill-efficiency-rollout.md
baseline_ref: 8cea2f0 (marginal), 3ff66d9 (C4)
candidate_ref: agent-scratch/skill-efficiency-rollout/writing-delegation/packages/candidate
scenario: L1, L2, C1 neighbor, C4P, C4O
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

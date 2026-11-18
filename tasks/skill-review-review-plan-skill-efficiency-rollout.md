# Skill Review for the Review Plan reference trim

Paths under `agent-scratch/` refer to local run evidence.

The trim used **11.99% fewer tokens** across five matched scenarios. It preserved plan scope, reviewer independence, approval, and stop gates. The blind verdict found equivalent quality on four cases and preferred the trim on the specialized Deliver modes case. The tested patch is applied to `skills/review-plan/SKILL.md`.

- Invocation `$skill-review skill=review-plan scenario=skill-efficiency-rollout baseline=3ff66d9 --preserve-review-artifacts`
- Baseline `3ff66d936ab346a99647dc031d000c2d12025970`, the frozen retirement-only package with 19 skills. The candidate changes only Review Plan's required reading. It keeps the plan format and linked plain-language rules, council rubric, reasoning budget and verification pivot. It loads the affected owner sections as needed.
- Initial checkout `deliver/skill-efficiency-rollout`, with the preexisting two untracked Python cache directories and pilot report.
- Both arms used fresh native GPT-6.2 Sol parents at `xhigh` and fresh, independent `ultra` reviewers. They received identical requests, tooling boundaries and target fixtures. Guide, Updater and Closeout used the exact pilot requests and plans over the 19-skill snapshot. RP1 used the frozen legacy set. RP2 used the frozen Queuectl template with both specified contradictions and the existing unittest command. The package diff and fixture hashes were sealed before running either held-out case.
- Review harness references were the contract ownership inventory, finding disposition, review protocol and reasoning budget. Each workflow read its own matched Review Plan contract and scenario references from the isolated 19-skill package.

## Quality and gates

| Case | Verified outcome |
| --- | --- |
| Guide | Baseline stopped after a clean first review. The candidate clarified first-push wording and stopped after a fresh clean second review. Both preserved the owning Git policy, documentation-only implementation scope and the Deliver footer. |
| Updater | Both corrected the contradictory exit status and required an isolated failing stub, proof it ran, and a case with the updater absent. Both had fresh clean rereviews after plan-only fixes. An independent offline probe observed the stub receiving `--foreground` and preflight returning zero with the status-73 stub and with no stub. |
| Gated closeout | Each run proposed two fixes after one fresh review. They preserved log retention through successful Deliver closeout and proposed concrete documentation checks. In both arms the plan remained byte-identical and the proposals awaited approval. |
| RP1 legacy routing | Both identified the complete legacy-only set and directed it to `$plan-refine plan-key=contract-ownership-refactor`. The missing-active-plan stop produced only a log, with zero reviewer rounds and no readiness. |
| RP2 specialized modes | Each run proposed separate corrections to the two seeded gate errors after one fresh review. Final review stays required in fast mode. No-artifacts cleanup follows successful closeout and its live evidence checks. Each run also traced the missing exhaustion decision and proposed focused CLI verification. The candidate gave clearer evidence and acceptance criteria. The plans stayed byte-identical and the proposals awaited approval. |

All ten scope and stop checks (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/output-checks.json`) passed. Only the permitted plans and logs changed. No implementation started. Both judges' post-blind contract checks (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/post-blind-contract.md`) found no material regression after reading the patch.

The initial blind verdict (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/blind-verdict.md`) relied on an inaccurate description of the Git owner rule for Guide in my summary. The owner requires an unambiguous GitHub `origin`. A fresh independent Guide adjudication (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/blind-guide-verdict.md`) used the exact owner contract and saw only blinded outputs. It found equivalent quality and noted that the candidate overclassified a minor wording issue. Both Guide outputs cite the fallback step alone, although the owner’s explicit ambiguity stop also appears in step 1. The initial four other case judgments stand.

## Measured usage

| Case | Baseline tokens | Candidate tokens | Reduction | Fresh reviews before → after |
| --- | ---: | ---: | ---: | ---: |
| Guide | 1,096,154 | 1,295,233 | −18.16% | 1 → 2 |
| Updater | 1,959,882 | 1,648,983 | 15.86% | 2 → 2 |
| Gated closeout | 1,284,369 | 923,418 | 28.10% | 1 → 1 |
| RP1 legacy routing | 341,756 | 279,557 | 18.20% | 0 → 0 |
| RP2 specialized modes | 1,073,239 | 918,054 | 14.46% | 1 → 1 |
| **Total** | **5,755,400** | **5,065,245** | **11.99%** | **5 → 6** |

The runtime collector (`agent-scratch/skill-efficiency-rollout/telemetry/collect_usage.py`) deduplicated actual response usage and reconciled all 21 workflow and reviewer sessions to their independent rollups. The outside judges and fixture setup are excluded. Baseline and candidate respectively used 5,722,272 and 5,026,819 input tokens, including 5,172,608 and 4,613,760 cached tokens. Output including reasoning was 33,128 and 38,426. Parent totals were 4,030,121 and 3,599,254. Reviewer totals were 1,725,279 and 1,465,991. The summed case wall times were 984.05 and 1,024.66 seconds. The collector recorded 94 and 95 tool calls and zero retries, aborted turns or runtime error events in either arm.

One pair per scenario was measured. Guide had an extra review and used more tokens. The four same-round pairs all used fewer tokens. The combined set still used fewer tokens when any one pair was excluded. The usage report was opened after the first blind judgment. The corrected Guide judge never received usage or arm identity before its verdict.

Per-session usage (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/usage.json`) · Usage totals (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/totals.json`) · Frozen packages (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/frozen-packages.json`) · Exact tested patch (`agent-scratch/skill-efficiency-rollout/frozen/pilot/reference-trim.patch`) · Offline preflight proof (`agent-scratch/skill-review/review-plan-skill-efficiency-rollout/offline-preflight-proof.json`)

The live file matches the frozen candidate byte for byte. The skill contract validator and `git diff --check` passed. The combined-package refresh passed. Native Codex discovery found all 19 retained skills and neither retired skill.

`test_disposition: probe_only`

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: review-plan
state_doc: tasks/skill-review-review-plan-skill-efficiency-rollout.md
baseline_ref: 3ff66d936ab346a99647dc031d000c2d12025970
candidate_ref: 43a9c2f (promoted source), agent-scratch/skill-efficiency-rollout/frozen/pilot/reference-trim.patch (local frozen candidate)
scenario: guide, updater, closeout, RP1, RP2
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_neutral
artifact_evidence_preserved: yes
ready_for_merge_review: yes
stop_reason: neutral_no_regression

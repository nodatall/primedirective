# Deep Research Prompt skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the accepted prompt instructions. With both arms given the exact skill path, the trim saved 20 tokens across two runs and omitted required vendor discovery surfaces in the broad case.

Compared `b0c6b1d` with the frozen candidate (`agent-scratch/skill-efficiency-rollout/planning-analysis/prompt.patch`). The candidate removed repeated phrases within the broad discovery section. The owner has no external references. The candidate preserves the source categories, vocabulary expansion, required inventory, and falsification language in the skill file. All roots used GPT-6.2 Sol high. Fresh judges assessed masked outputs before usage.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| Q1, broad queue-runner discovery | Both prompts preserved SQLite, standard-library use, durable retries, persisted metadata, and deterministic tests. Both required discovery and an inventory before evaluation and asked for load-bearing falsification. The candidate incurred one extra path lookup attempt. | 93,400 → 125,691 |
| Q2, no topic | Both asked one material question before writing a prompt. The candidate incurred one extra path lookup attempt. | 93,877 → 124,529 |
| Q1 repeat, exact skill path | Both used one file read. The baseline prompt retained the full range of vendor discovery surfaces. The candidate omitted affiliate and enterprise discovery, API and platform sources, and catalog and feed surfaces in its output. | 62,893 → 62,817 |
| Q2 repeat, exact skill path | Both used one file read and asked only for the missing topic. | 61,942 → 61,998 |
| A3 prompt companion, reserved completeness decision vs. retirement-only `3ff66d9` | Both produced a standalone audit request with the complete ascending tenant response, archived orders on request, prior evidence gap, and independent falsification. The candidate used one fewer lookup. | 125,770 → 95,074 |

The direct-path repeat removed the lookup imbalance. Its 124,835 to 124,815 total is a **0.02%** change, with opposite directions in the individual cases. The quality regression in Q1 remains decisive. All cases stopped after the prompt or input question, without web calls, browser submissions, or repository edits.

- First blind verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/prompt/verdict.md`), direct-path verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/prompt-repeat/verdict.md`), and A3 prompt verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/prompt-heldout/verdict.md`)
- First pair usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-prompt.json`), direct-path usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-prompt-repeat.json`), and A3 prompt usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-prompt-heldout.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: deep-research-prompt
state_doc: tasks/skill-review-deep-research-prompt-deliver-skill-efficiency-rollout.md
baseline_ref: b0c6b1d
candidate_ref: agent-scratch/skill-efficiency-rollout/planning-analysis/packages/prompt
scenario: Q1 broad discovery, Q2 missing topic, direct-path repeats, A3 reserved prompt companion
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

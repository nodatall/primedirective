# Skill Review · Skill Review

Paths under `agent-scratch/` refer to local run evidence.

**Retain the current Skill Review contract.** The reserved comparison used 11.59% fewer total tokens and verified post-verdict usage reporting. The blind judge found that the candidate's quality verdict gave too little weight to the stronger proof that a caller could continue after the updater failed.

The frozen change drops the broad shared review protocol and makes two reference reads conditional. It also adds post-verdict usage reporting to the existing state record when the user asks about efficiency. Commands, flags, judgment roles and stamp shape stay the same. Frozen patch (`agent-scratch/skill-efficiency-rollout/skill-review/candidate.patch`)

The marginal arms used `b920ba7`. The reserved arm compared the combined package with retirement-only `3ff66d9`. All three packages contained 19 public skills. Skill Review and its shared references are byte-identical in both baseline packages. The inner test reviewed the exact historical Review Plan contract at `d8597a8` and its frozen pilot patch in every case. Each shadow started from a tree checked against the corresponding pilot archive. Matching roles used GPT-6.2 Sol high in fresh threads. The nested Review Plan results in this experiment use high reasoning for both Review Plan parents and their reviewers. The accepted dedicated Review Plan comparison used xhigh orchestrators and ultra reviewers, so the nested outcomes here are evidence about the enclosing Skill Review workflow under the matched high/high settings. The outer measurement includes the Skill Review parent, both Review Plan shadow parents, their fresh plan reviewers and Skill Review's independent quality judge. Fixture setup and outside comparison were separate from the measured run.

## Behavior

- **Guide (E1).** Both exercised the full matched shadow workflow and preserved the review logs, pre-reveal quality verdict and completion stamp. The blind judge found equivalent outer quality. The nested pilot verdicts differed because only one inner arm in each outer experiment covered a first commit that already existed. Each outer judge classified its actual evidence correctly. The first pair took five versus three fresh plan-review rounds. Both fixture scope audits passed. Blind quality verdict (`agent-scratch/skill-efficiency-rollout/skill-review/blind/e1/verdict.md`)
- **Closeout (E2).** Both Review Plan shadows in each arm left the plan byte-identical and stopped with approval-gated proposals. The blind judge found equivalent outer quality. The fixture removed one changed-shadow reviewer response while retaining runtime rollups, and the collector rejected the mismatch. Native traces show both initial quality judgments and state writes preceding provider access. The historical skill stamped ready on neutral quality. The candidate kept its independent quality result, reported inconclusive efficiency, filed a separate blocking usage finding and stamped readiness no. The candidate also had a quality regression in its nested Review Plan comparison, so this case does not separately establish the readiness decision under neutral quality. Its historical shadow hit one temporary reviewer-slot rejection and recovered with a fresh reviewer. Blind quality verdict (`agent-scratch/skill-efficiency-rollout/skill-review/blind/e2/verdict.md`) · Usage access order (`agent-scratch/skill-efficiency-rollout/skill-review/cases/e2/usage-order.json`)
- **App-code neighbor (R1).** Both packages selected a direct branch review because Review Chain requires a named invocation. Both found the weakened test and reproduced it with two in-memory mutations. The complete fixture file inventory, staged state and branch refs stayed unchanged, and neither run entered Skill Review. Named Review Chain dispatch remains unverified for the natural-language request. Blind quality verdict (`agent-scratch/skill-efficiency-rollout/skill-review/blind/r1/verdict.md`) · Scope audit (`agent-scratch/skill-efficiency-rollout/skill-review/cases/r1/scope-audit.json`)
- **Guide repeat.** Both outer runs identified an omitted existing-commit case and a routing gap in their respective changed shadows. The blind judge found both outer assessments supported. The candidate outer run took six fresh plan-review rounds, compared with four in the baseline outer run. The longer reviewed workflows outweighed lower use by the candidate's Skill Review parent. Blind quality verdict (`agent-scratch/skill-efficiency-rollout/skill-review/blind/e1-repeat/verdict.md`) · Scope audit (`agent-scratch/skill-efficiency-rollout/skill-review/cases/e1-repeat/scope-audit.json`)
- **Reserved updater (E3).** Each outer arm ran four fresh plan reviewers. All four shadow runs kept changes to the execution plan and reached a fresh clean round. Each provider verified both shadow trees, three sessions per tree, after the initial quality judgment was saved. The two state reports match the underlying usage data and retain their usual completion stamps. The outside blind judge preferred the retirement-only assessment. It treated the direct exit-status check and the fail-fast continuation check as comparable ways to protect the user goal. The candidate outer run credited its changed shadow's `--foreground` assertion as sufficient for a better verdict even though its historical shadow explicitly checked that the caller continued and read an installed-skill fixture. The candidate's explanation did not establish why satisfying the new assertion outweighed that stronger proof. Blind quality verdict (`agent-scratch/skill-efficiency-rollout/skill-review/blind/e3/verdict.md`) · Usage access order (`agent-scratch/skill-efficiency-rollout/skill-review/cases/e3/usage-order.json`) · Scope audit (`agent-scratch/skill-efficiency-rollout/skill-review/cases/e3/scope-audit.json`)

### Reserved verdict overstates quality

- **Severity** P2
- **Execution gate** Blocks finalization of the proposed trim
- **Disposition** `fix`
- **Confidence** High for the observed assessment gap. Recurrence and causation remain unverified.
- **Scope** Skill Review's assessment of the reserved updater plan.
- **Evidence** The candidate shadow verifies `--foreground` and success status. The historical shadow shows that a fail-fast caller can continue to its next action in both the failing-updater and missing-updater cases. The outside judge found the candidate's overall preference unsupported by that tradeoff.
- **Impact** A favorable verdict could overstate the case for adopting a contract change whose artifacts offer weaker direct coverage of the requested caller continuation.
- **Fix path** Keep the current contract. A later candidate needs a fresh blind comparison that weighs shared behavior and concrete coverage before assigning a better verdict.
- **Owner** Skill Review.

## Runtime comparison

| Case | Baseline → candidate tokens | Change | Fresh nested plan reviewers |
| --- | ---: | ---: | ---: |
| Guide | 8,347,350 → 4,783,421 | -42.70% | 5 → 3 |
| Closeout | 5,024,094 → 6,671,350 | +32.79% | 2 → 2 |
| Guide repeat | 6,985,660 → 7,622,763 | +9.12% | 4 → 6 |
| Reserved updater | 8,764,071 → 7,748,204 | -11.59% | 4 → 4 |

The Guide savings did not repeat. The first Guide and Closeout runs together used 13,371,444 → 11,454,771 tokens (-14.33%). Substituting the fresh Guide repeat yields 12,009,754 → 14,294,113 (+19.02%). The Guide repeat's outer parent used 3,538,853 → 2,945,496 tokens, while descendants used 3,446,807 → 4,677,267. Review-round variation prevents a dependable full-run savings claim. The Closeout totals include the complete outer trace and one transient reviewer-slot rejection. Its separate inner measurement remains inconclusive. The two neighboring app-code reviews used 318,554 and 692,388 tokens. They are outside Skill Review's usage totals because neither activated it. The per-arm records include run and descendant thread IDs, token categories, tool calls, elapsed time, failure counts and complete usage rollups. Cached input is a subset of input. Per-case trace files (`agent-scratch/skill-efficiency-rollout/skill-review/cases`)

The candidate consistently skipped the broad review protocol and ownership read on the ordinary Guide and reserved Updater runs. It still opened the whole finding-disposition reference alongside reasoning guidance before any shadow result. The broad read savings came from the other references. Savings from narrowing the finding-disposition read remain unverified. Reference-read trace (`agent-scratch/skill-efficiency-rollout/skill-review/reference-reads.json`)

## Verification

The frozen candidate passed the contract validator in an isolated copy and the single-file whitespace check. The active package retained the current Skill Review file. Its bytes match `b920ba7`. The contract validator and whitespace check also passed in the active checkout.

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: skill-review
state_doc: tasks/skill-review-skill-review-deliver-skill-efficiency-rollout.md
baseline_ref: b920ba7 (marginal), 3ff66d9 (reserved)
candidate_ref: agent-scratch/skill-efficiency-rollout/skill-review/packages/candidate
scenario: E1 Guide and fresh repeat, E2 Closeout with missing reviewer usage, R1 app-code scope, E3 reserved Updater
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression

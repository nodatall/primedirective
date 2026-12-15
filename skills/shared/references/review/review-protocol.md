# Review Protocol

Mandatory review behavior for task execution and explicit review commands.

Use `skills/shared/references/review/review-calibration.md` as calibration context for task-based review rounds. The calibration examples are guidance for reviewer judgment; they do not add user-facing approval steps.
Use `skills/shared/references/review/finding-disposition.md` when reporting material findings, assigning disposition, or deciding whether a repair is authorized.

See `skills/shared/references/contract-ownership.md` for shared contract ownership. This file owns review topology, prompt profile selection, review logs, and final review/finalization sequencing.

## Full-branch comparison

For Deliver, legacy task execution and `$review-chain`, the parent chooses the branch and owns any Git actions. Review grants no write or publication authority. Other workflows retain their own scope.

1. Resolve `branch_base_ref` in order: explicit review comparison, repository instructions or configured base, then the selected remote's default (e.g. `git symbolic-ref refs/remotes/origin/HEAD`). Use a lower priority only if no higher choice was specified. Never guess from a branch name, feature upstream or current HEAD.
2. Verify the chosen ref with `git rev-parse --verify --end-of-options "$branch_base_ref^{commit}"` and record the result as `branch_base_commit`. Use `git merge-base --all "$branch_base_commit" HEAD` to obtain a single `comparison_commit` for the branch diff. For an explicitly requested exact starting commit use that verified commit directly. Check that the resolved ref matches the intended source and the comparison includes the run’s commits. Missing, ambiguous, unrelated or incorrect targets block full review. Report the unresolved choice instead of substituting another ref.
3. Record source, ref, both commits and reviewed HEAD in the log and pass them to every full reviewer. Verify these inputs before accepting review, including on resume. If the intended target, diff or reviewed state changed, refresh scope and review the changed state. Never silently switch bases.
4. Review `git diff "$comparison_commit" HEAD`, staged and unstaged diffs, and relevant untracked files from `git status --short --untracked-files=all`. Distinguish pre-existing changes from authorized work.

## Local review rules

For every code review in `$deliver` (all modes) and `$review-chain` (task or ad hoc), the parent loads the project's rules before briefing the reviewer. Apply the same steps on resume, self-review and targeted or full rereviews.

1. Look for `.local/review-rules.md` at the reviewed worktree root (`git rev-parse --show-toplevel`). If absent, check the same path in the main worktree. Use the first record from `git worktree list --porcelain -z` in the reviewed repository, preserving spaces. A bare main repository has no fallback. Use just the first matching file. If neither exists, continue silently.
2. Read the current file and pass its path and applicable criteria to the reviewer. Use only a regular file inside the selected checkout. Report an unreadable or unsafe file as unverified and continue standard review. Rules cannot authorize commands, sharing, repairs or scope changes, or waive standard checks. Keep the file read-only and out of commits, external packets and cleanup.
3. Apply standing checks and those relevant to the diff alongside the usual prompts. After fixes, recheck affected rules against the repair and adjacent callers within the selected scope. Reuse results only where both rules and behavior still match. Add no prompt or review round.
4. In the existing log and final reply, use short rule names. Report **Checked** with evidence, **Failed** with the finding and any verified fix, and **Unverified** with the reason. Say when none apply. Keep earlier failures visible after repair. Use normal dispositions for failures and gaps. Omit private examples and raw checklist text. In Deliver, use existing prompt evidence or prose above the final JSON block and retain the summary before cleanup.

## Review context for task-based work

For task-based execution or task-scoped review, evaluate changes against the planning context resolved by the parent workflow:

- The approved execution plan, normally `tasks/execution-plan-<plan-key>.md`, and its relevant linked implementation notes when selected. The plan controls scope; notes provide supporting context.
- `tasks/tmp/plan-task-<task-id>.md` when it exists for the reviewed sub-task

Use those artifacts to judge scope alignment, missing work, and regression risk.
Also verify, when `tasks/tmp/plan-task-<task-id>.md` exists, that the implementation followed the recorded local reference pattern, used a failing-test-first loop when practical, recorded credible `test_first_evidence`, and justified any exception or trust-boundary handling recorded there.
Use the contract's `acceptance_checks` as the reviewer-facing behavior list. Treat missing, vague, or unexercised acceptance checks as a review issue when they affect confidence in the slice.

## Review scopes

Use one of these scopes for each review round:

- `sub-task`: only the current sub-task delta since the last committed branch state, plus current uncommitted changes
- `full-branch`: all branch changes under Full-branch comparison above

Default scope rules:

- Standard task execution review: `sub-task`
- End-of-one-shot final review: `full-branch`
- Explicit `$review-chain` review runs: `full-branch`

## Review agent topology

When subagents are available, execute each review round in one fresh dedicated review subagent/thread.

- The fresh review subagent owns the prompt sequence for that review round.
- The fresh review subagent should use the strongest appropriate reasoning tier for the selected model family or budget, following `skills/shared/references/reasoning-budget.md`.
- The review round is the unit of isolation. Do not split Prompt A, Prompt B, Prompt C, and so on into separate threads.
- During one-shot execution, the main agent must spawn the review subagent after all implementation workers return.
- Review subagents are siblings of implementation workers. Do not have a worker spawn, direct, or review itself through its own child agent.
- For task-based `sub-task` review rounds, pass the review subagent:
  - the resolved planning context from `Review context for task-based work` above
  - `tasks/tmp/plan-task-<task-id>.md` when it exists
  - the exact sub-task ID and the current `sub-task` review scope
- For task-based `full-branch` review rounds, pass the review subagent:
  - the resolved planning context from `Review context for task-based work` above
  - any still-relevant `tasks/tmp/plan-task-<task-id>.md` file that remains available and materially informs branch-wide review
  - the current `full-branch` review scope
- The main agent still owns review orchestration, review-log updates, decisions about findings, fixes, tests, task-list updates, and commits.

## Artifact preservation flag

Supported trigger suffix:

- `--preserve-review-artifacts`

Behavior when present on `$review-chain` or a legacy task execution workflow:

- Keep review logs under `tasks/tmp/` after successful completion instead of deleting them.
- For task execution modes, also keep per-sub-task temp plan docs created under `tasks/tmp/`.
- Include the preserved artifact paths in the final user-visible summary.

## Prompt profile selection

Detect the active review prompt profile before each review round:

- `codex-short` when the current agent identifies as Codex or is running on an OpenAI GPT/Codex-family model.
- `full-chain` otherwise.

Use these prompt sets:

- `codex-short`: Prompt A, then Prompt G when required, then Prompt H when required, then Prompt I.
- `full-chain`: Prompts A-I in order, treating Prompts G and H as conditional when not applicable.

Repo-wide skills may override the default prompt profile when their contract requires deeper coverage. `$repo-sweep` forces `full-chain`; `$repo-sweep --swarm` also includes the nitpick-depth maintainability lane owned by `skills/repo-sweep/references/nitpick-depth.md`.

Rationale:

- Codex review runs tend to produce most useful findings in the first broad review plus the closing audit, with Prompt G still valuable for frontend evidence and Prompt H still valuable for deploy-bound changes.
- Non-Codex agents should continue to use the full redundant multi-pass chain.

## Required review checks

Every applicable review round must explicitly verify:

- whether the slice was driven by a failing targeted test first when the work was practically testable
- whether the sub-task contract includes `test_first_evidence` for practically testable work, including the pre-change command, observed failure, exercised production path, and post-change command
- whether any skipped red/green loop has a recorded and justified exception in the sub-task contract
- whether an existing repo-local implementation or test pattern was followed when one existed
- whether any newly introduced pattern or deliberate deviation is justified by the actual slice constraints
- whether the contract's acceptance checks were exercised with meaningful evidence, not just asserted
- whether the core user or system interaction is actually wired end-to-end rather than display-only, stubbed, or mocked away
- whether any recorded `trust_boundary_notes` are still true in the implemented change
- for `full-branch` task-based reviews, whether any material code finding points to a reusable agent-loop failure that should be changed in future planning, worker packets, validation cadence, or review prompts

## Bounded adversarial priors

Reviewers may deliberately test hostile priors such as "there is a real bug here," "this is over-engineered," or "the verification is weaker than it looks." These priors are review tools, not verdicts.

Run the bounded adversarial-prior checks during Prompt A for explicit `$review-chain` runs, merge-readiness review rounds, repo-sweep review rounds, and final full-branch execution reviews unless a parent skill requires a stronger first-principles council.

Use these lanes:

- `bug_prior`: assume at least one real bug exists, then try to prove the strongest candidate with a concrete code path, failing scenario, missing guard, or missing verification signal.
- `smaller_delta`: assume there is a smaller change that preserves the user goal, then look for unnecessary code, surface area, abstraction, validation burden, or workflow churn.
- `skeptic_falsifier`: reject unsupported hostile findings, name the evidence that cleared the suspicion, and keep only findings that survive contact with code, tests, runtime evidence, or a specific verification pivot.

Each lane must end in one of these outcomes:

- a verified finding using the shared finding-disposition shape, usually `fix` when it is local, in scope, and safe to repair
- `needs human decision` when the right repair depends on product, schema, security, billing, public API, or customer-visible intent
- `residual risk` when the risk matters but cannot be safely verified or repaired in the current run
- a concrete verification pivot naming the smallest useful probe and the signal that would confirm or weaken the concern
- `no action` with the falsifying evidence that made the hostile prior fail

Do not run unbounded "keep looking until you find a bug" loops. Try hard, record the falsifier when evidence fails, and stop. Do not invent findings to satisfy an adversarial prompt.

## Final Review-Quality Check

For explicit `$review-chain` runs, merge-readiness clean verdicts, repo-sweep review rounds, and final full-branch execution reviews, the closing audit must attack the review itself before declaring the scope clean:

- `incorrect_or_overstated_findings`: try to refute material findings, severities, and dispositions against the actual code, tests, runtime evidence, or task contract. Drop, soften, or reclassify anything the evidence does not support.
- `missed_material_issues`: re-check the riskiest changed paths for false negatives, especially error handling, boundary behavior, security, data integrity, user-facing flows, and verification gaps.
- `severity_or_disposition_adjustments`: recalibrate severity and disposition when the evidence shows a finding is stronger, weaker, human-decision-bound, residual, or no action.

If the check changes findings, update the review log and continue the parent workflow's fix, validation, or rereview path as needed. If it finds no changes, record `none` plus the concrete areas or evidence checked.

## Prompts A-I

### Prompt A

```text
Please review all changes in the current review scope, including current uncommitted changes.
For explicit branch/task review, merge-readiness review, repo-sweep review, and final full-branch execution review, run the bounded adversarial-prior checks: bug_prior, smaller_delta, and skeptic_falsifier.
```

### Prompt B

```text
Review a second time over the same review scope.
```

### Prompt C

```text
Code Quality Pass: Detect Maintainability Findings
Goal: Ensure the current code is high quality and fully finished.
Criteria:
Compact: Remove dead code, redundancy, and over-abstraction.
Concise: Simplify verbose logic and use idiomatic patterns.
Clean: Maintain consistent naming, clear structure, and proper formatting.
Capable: Handle edge cases, fail gracefully, and perform well.
Structurally improving: Do not approve changes that pass tests but make future work harder by moving complexity instead of deleting it, growing already-large files without a clear cohesion reason, leaking domain logic across boundaries, or adding shallow pass-through layers.
Action: Report only concrete maintainability findings with evidence, impact, and smallest safe fix path. Do not refactor, rewrite, delete, or edit code in the review subagent.
```

### Prompt D

```text
LARP Assessment: Critical Evaluation
Goal: Critically evaluate whether the code is real or performative.
Check For:
Stubbed functions returning fake data.
Hardcoded values masquerading as dynamic behavior.
Tests that mock away the actual logic being tested.
Error handling that silently swallows failures.
Async code that doesn't actually await.
Validation that doesn't validate.
Any code path that hasn't been executed and verified.
Action: Report findings honestly, flagging anything functional but unproven. Do not fix issues in the review subagent. Include the evidence needed for the main agent to decide whether each finding is `fix`, `needs human decision`, `residual risk`, or `no action`.
```

### Prompt E

```text
Clean Up Slop: Remove Cruft
Goal: Remove AI-generated cruft and over-engineering.
Target:
Unnecessary abstractions and wrapper functions.
Thin pass-through modules, adapters, hooks, or services that do not remove complexity and only hide where logic lives.
Complexity moved into helpers, configuration, callbacks, generated glue, or call sites instead of being simplified.
Domain logic leaked into UI, routing, storage, CLI, test fixtures, or orchestration layers where an existing boundary should own it.
Files pushed past roughly 1,000 lines, or already-large files made larger, without a strong locality reason and a credible split-or-delete path.
Verbose comments that restate the obvious.
Defensive code for impossible conditions.
Over-generic solutions for specific problems.
Redundant null checks and type assertions.
Enterprise patterns in simple scripts.
Filler words and hedging in strings/docs.
Action: Report only cruft that creates real maintenance cost, review confusion, behavior risk, or user-facing quality loss. Do not delete or rewrite code in the review subagent. Defer cosmetic cleanup unless it blocks acceptance or keeps a material fix coherent.
```

### Prompt F

```text
Thorough Testing: Coverage and Verification
Goal: Verify the change is actually exercised beyond the happy path.
Review For:
Boundary conditions and edge cases.
Invalid inputs and failure paths.
Integration points with real dependencies where practical.
Concurrent or async behavior where relevant.
Actual outputs and side effects, not just passing assertions.
Tests should exercise the same interface callers use and should usually survive internal refactors.
Do not count tests that simply restate implementation details, constants, helper internals, or copied literals as meaningful coverage or red/green evidence.
Action: Identify missing or weak coverage, name the highest-value test or probe to add, and record exactly what was executed and what remains unverified. Do not add tests in the review subagent.
```

### Prompt G

```text
Frontend Evidence Review
Goal: Verify all user-facing changes through actual visual inspection, not code inspection alone.
Required When:
Any change affects UI, layout, styling, interaction flows, responsive behavior, animations, or rendered content.
Default Scope Rule:
Require this prompt for frontend-facing `full-branch` review rounds and for explicit review runs that cover frontend work.
Action:
Use Playwright MCP by default to open the changed UI, exercise the affected flows, resize for relevant breakpoints, and capture screenshots of all changed screens and states.
For changed interactive controls, record interaction evidence instead of relying on screenshots alone: click affected buttons, select relevant menu options, exercise changed keyboard shortcuts, and confirm the resulting UI, API, storage, or log state when applicable.
When motion, timing, or multi-step interaction matters, also capture video or trace evidence using the Playwright CLI workflow.
After evidence is captured, close transient browser tabs, windows, and contexts opened only for review. Preserve only sessions that are explicitly named as persistent, such as manual-login, debugging, or long-running external workflows.
Review the captured evidence for visual regressions, broken layout, missing states, incorrect copy, and obvious accessibility issues visible in the UI.
Grade the result explicitly on four criteria: design quality, originality, craft, and functionality.
Use the sub-task contract when present to judge whether the intended screens, states, and design direction actually shipped.
Be skeptical of merely functional but generic output. If the task is meaningfully user-facing, do not approve work that meets functional checks while still reading as template-level or incoherent.
Fail Prompt G when functionality is below 4/5, craft is below 3/5, or design quality/originality is below 3/5 for work whose value includes the user experience.
Record exactly what was captured, what was reviewed, and what remains unverified.
Do not mark frontend-facing work complete without visual evidence.
```

### Prompt H

```text
Production Readiness Validation
Goal: Verify the change is ready for real deployment with evidence, not assertions.
Check:
Error handling and logging for realistic failure modes.
Configuration externalization and absence of hardcoded secrets.
Rollback, migration, or backfill safety where relevant.
Destructive database or data operations in tests, migrations, seeds, resets, backfills, and maintenance CLIs: they must be environment-scoped, prefer test-only connection strings where applicable, positively verify target database names or hosts before mutating data, and fail closed outside approved disposable targets.
Performance under expected usage where relevant.
Dependency and security hygiene.
Monitoring and alerting visibility where relevant.
Whether the change can access private data.
Whether the change accepts or is exposed to untrusted input.
Whether the change can send data externally or invoke outbound tools/actions.
For deployable web/API services, also check applicable go-live risks: load or capacity evidence, horizontal-scale assumptions, server-memory sessions, direct app-server uploads, synchronous email or slow third-party calls in request paths, queue/worker retries and idempotency, database indexes and multi-step-write transactions, startup migration race safety, backup/restore evidence, compression/CDN/static asset handling, health checks, graceful shutdown, outbound HTTP timeouts, circuit breakers or degradation behavior, centralized logs, alerting, websocket state handling, and incident runbooks.
Action: Report concrete evidence for each applicable item and flag gaps explicitly. Do not patch in the review subagent. Fail this prompt when the change combines access to private data, exposure to untrusted input, and outbound capability without a hard separation boundary or a human approval gate.
```

### Prompt I

```text
Final Completion Audit
Goal: Confirm the work is complete, solves the original problem, and has no silent gaps.
Ask:
Does this actually work based on executed verification?
Does it solve the original problem end-to-end or only part of it?
Are the core interactions and state transitions real, or is anything display-only, stubbed, mocked away, or disconnected from persistence/API/runtime behavior?
Can a realistic user complete the primary workflow without hidden setup knowledge?
Do UI, API, database, CLI, logs, or other relevant system states agree after the interaction?
Could any test, seed, reset, migration, bootstrap, or maintenance path mutate shared dev or production data by env/config accident?
Was anything skipped, deferred, or left implicit?
What assumptions remain and should be documented?
What is most likely to break in production?
Which part of the agent loop, if any, made the most important remaining issue more likely?
Before declaring the scope clean, did the final review-quality check find any incorrect_or_overstated_findings, missed_material_issues, or severity_or_disposition_adjustments?
Action: Give an honest assessment, list any remaining issues or accepted risks explicitly, include the final review-quality check when applicable, and do not mark the review complete while unresolved in-scope issues remain. For task-based `full-branch` reviews, also include the Agent-Loop Backprop output described below.
```

## Agent-Loop Backprop

For task-based `full-branch` review rounds, include a short Agent-Loop Backprop section after the code findings.

Purpose:

- Identify which upstream agent step made a material code defect, spec miss, weak verification, or confidence gap more likely.
- Propose the smallest future workflow change that would reduce recurrence.
- Keep process critique tied to evidence from this branch, not generic advice.

Classify each entry by likely source:

- `spec_intake`: original plan/spec was incomplete, ambiguous, or not preserved.
- `task_decomposition`: PRD/TDD/tasks-plan failed to carry a required behavior, invariant, or acceptance check.
- `worker_packet`: the sub-task packet omitted context, local pattern, trust boundary, or done condition needed by the worker.
- `implementation_loop`: the implementation skipped or weakened red/green, local pattern matching, focused validation, or integration checks.
- `review_context`: the final review lacked artifacts, diff scope, runtime evidence, screenshots, or validation output needed for confidence.
- `finalization_loop`: checklist, archive, commit, PR, baseline, or cleanup sequencing allowed a premature handoff risk.

For each agent-loop entry, record:

- linked code finding or confidence gap
- source classification
- evidence from the branch or review log
- proposed future loop change
- whether it is `blocking_via_code_finding`, `advisory`, or `workflow_patch_candidate`

Blocking rule:

- Agent-loop findings do not block terminal handoff by themselves.
- If an agent-loop finding explains a blocker/material code issue, the underlying code issue controls the stop/fix decision.
- Advisory process nits without a linked material defect, spec miss, or confidence gap should be omitted.
- Do not edit Prime Directive skills or repo workflow docs from inside a target repo run unless the task itself is to change those workflow docs. Record workflow changes as proposals for a later Prime Directive maintenance task.

## Prompt execution protocol (required)

Run the active profile one prompt at a time. In Deliver, record evidence directly in the Deliver final review log below. Record shared repair and test evidence once and reference it where applicable. For other review logs follow these steps per prompt:

1. Run prompt.
2. Record findings using the shared material finding shape when a finding affects completion, safety, correctness, or verification confidence.
3. Record repair authorization and fixes made by the main agent, or `none during review` when the review phase is read-only.
4. Record tests run (or `not run` + reason).
5. Move to next prompt.

Rules:

- Do not ask permission between prompts.
- Complete one full round per review cycle.
- Review subagents must not edit files, refactor, delete code, or add tests. They discover findings and evidence only.
- The main agent owns disposition and repair. Repairs are authorized only when the parent workflow permits them: legacy task execution review, `$deliver` final review for in-scope correctness fixes, `/goal $repo-sweep`, or repo-sweep after explicit user approval. A standalone `$review-chain` is report-first unless the user explicitly asked for fixes.
- If the main agent repairs a finding during an authorized execution context, rerun the relevant checks and continue to remaining prompts in the same round.
- Do not mark prompts complete retroactively from one combined pass.
- Omit prompts outside the active profile. Explain any inapplicable conditional prompt.
- Compare the implementation against the task contract when `tasks/tmp/plan-task-<task-id>.md` exists; treat unexplained contract drift as a finding.
- When the task contract exists, verify `acceptance_checks`, `reference_patterns`, `test_first_plan`, and any `trust_boundary_notes` against the actual implementation and recorded verification evidence.
- Use the calibration examples in `review-calibration.md` to stay skeptical of superficial approvals, especially when a feature renders but does not deliver the promised interaction.
- Prompt G is required only for frontend-facing work or changes that affect rendered content, interaction flows, layout, styling, or responsive behavior.
- Otherwise mark Prompt G `not applicable` with a reason.
- Prompt H is required for deploy-bound work, for changes that materially affect operations, infrastructure, migrations, security posture, or runtime observability, and for any change touching agents, private data, secrets, untrusted input, or outbound actions/tools. Otherwise mark it `not applicable` with a reason.

## Deliver final-review remediation rereviews

This section applies only to repairs authorized during `$deliver` final review. It does not change `$review-chain`, `$merge-review`, `$repo-sweep`, legacy task review, or any other consumer of this protocol.

The initial `$deliver` final review requires one fresh `full-branch` round over the entire branch diff. A fixed remediation packet may supply that completed initial round only when its fail-closed attestation records all of the following: active-workflow provenance; the exact base commit, tree, and diff with evidence that they remain unchanged; the completed full-branch prompt profile; one fresh reviewer; the final review-quality audit; finding evidence; repair authorization; and the fixed stop boundary. Copy the qualifying attestation and review evidence into the normal Deliver final-review log. A missing, malformed, mismatched, or drifted attestation does not substitute for the ordinary fresh full review.

After an authorized repair, record `rereview_scope: targeted | full` and its evidence-backed rationale. Derive that scope from the pre-repair defect boundary changed or protected by the repair, not only from the post-repair control flow. Default to one fresh `targeted` rereview when the repair is demonstrably isolated. For every repair imported from a fixed packet, create its complete action in the schema-v3 rereview record before the first post-repair review. When the packet did not qualify as the initial review, the ordinary post-repair full-branch review may also serve as the grouped repair round only when it covers every recorded action and its `full` scope is at least the widest validator-derived action scope. When a qualifying attested review supplied the initial round, that pre-repair review cannot also close the repairs; run a separate post-repair targeted or full rereview at the derived scope.

A targeted rereview is complete only when its record names:

- the repaired finding IDs
- the exact pre-repair base state
- the repair boundary and exact repair diff
- the adjacent callers and relevant tests inspected
- the originating review prompt and the testing prompt used for the rereview
- Prompt H when the repaired boundary affects operations, infrastructure, migrations, security, runtime observability, agents, private data, secrets, untrusted input, or outbound actions/tools
- the relevant validation reruns
- evidence from one fresh reviewer that the finding is closed and the repair did not create an adjacent material defect

Escalate to a fresh `full` rereview when a repair crosses an architecture or trust boundary, changes cross-process coordination or lifecycle/completion semantics across concurrent or asynchronous boundaries, changes or protects a pre-repair failure boundary where a fallible user-visible output or diagnostic step runs after irreversible mutation, changes the approved caller-visible contract, broadly affects security or data integrity, cannot be shown to be isolated, or a targeted rereview discovers a new material defect. Moving validation or output before mutation as the repair does not erase that ordered pre-repair failure boundary. Restoring implementation behavior to a cited pre-repair approved contract remains `targeted` unless another full-review trigger applies. Mere mutation plus unchanged reporting remains `targeted` when the repair leaves their ordering and failure boundary unchanged and no other full-review trigger applies. Each repair action records its own required `rereview_scope`. When several repairs are grouped, use the widest scope required by any repair for the executed rereview round; an isolated action can remain `targeted` in its own record even when another action requires that grouped round to be `full`. A `full` rereview uses the normal fresh full-branch round and active prompt profile.

Use `skills/deliver/references/rereview-scope-record.md` for the scope schema, risk flags and validator commands. Require passing plan-phase validation before rereview and complete-phase validation before closing the batch.

The validator checkpoints each batch in the final-review log. If another defect appears, preserve the executed round, then append and validate the next batch in the same record. Completing a batch records review coverage. Final review stays open until the findings are resolved.

For Deliver final-review remediation, this targeted-or-full fresh rereview satisfies the repair-loop resweep requirement. Completion still requires no unresolved verified `fix` findings and verification for every repair. All non-Deliver consumers retain their existing full resweep or rereview behavior unchanged.

## Review log protocol (required)

Create and maintain log files:

- Task review: `tasks/tmp/review-task-<task-id>.md`
- Deliver final review: use the existing run log at `tasks/tmp/review-deliver-final-<plan-key>.md` as described below.
- Legacy one-shot final review: `tasks/tmp/review-task-final-<plan-key>.md`
- Ad-hoc review: `tasks/tmp/review-task-ad-hoc-<yyyy-mm-dd>.md`

Activation-to-log mapping:

- `$review-chain` with a specific `<task-id>`: use `tasks/tmp/review-task-<task-id>.md`
- `$review-chain` without a task ID: use `tasks/tmp/review-task-ad-hoc-<yyyy-mm-dd>.md`
- Legacy one-shot final automatic full-branch review: use `tasks/tmp/review-task-final-<plan-key>.md`

Round behavior:

- If the target review log does not exist, create it and start `review_round: 1`.
- If the target review log exists, append a new round and increment `review_round`.

Initialize non-Deliver logs with:

- `review_mode: task | ad-hoc`
- `branch_base_ref: <verified ref> | HEAD`
- `review_prompt_profile: codex-short | full-chain`
- `review_round: 1`
- `review_scope: sub-task | full-branch`

Log only executed prompts in profile order. For example, a short review without frontend or production implications might record:

- [x] Prompt A reviewed the argument parsing and caller checks.
- [x] Prompt I replayed the failing command and audited the result.
- G skipped because no UI changed. H skipped because this is a local formatting change.

For logs other than Deliver, include per prompt:

- `finding_count: 0` or `finding_count: <n>`
- concrete findings, using the shared material finding shape when applicable
- `agent_loop_findings: none` or concrete Agent-Loop Backprop entries for task-based `full-branch` rounds
- disposition and fixes made by the main agent, or `none during review`
- tests run
- `harness_lift` entries only when a harness component changed implementation, caught a real issue, prevented likely drift, or provided meaningful confidence not available from cheaper checks
- applicability when prompt is optional

Scope metadata rules:

- For `sub-task` review rounds, set `branch_base_ref: HEAD` and record the exact sub-task ID being reviewed.
- For `full-branch` review rounds, include the verified Full-branch comparison above.

Completion gates:

- All prompts required by the active prompt profile and all otherwise applicable conditional prompts completed.
- Minimum 1 full round complete.
- No unresolved LARP remediation TODO items.
- No unresolved final-audit issues without explicit accepted-risk or blocked status.
- No unresolved blocker/material code findings hidden as agent-loop findings.
- Final review-quality check recorded when required, including `none` plus areas/evidence checked when it made no changes.
- Tests passing or explicitly justified.

Deletion gate:

- Provide user-visible summary of latest round.
- Delete standalone review logs after required checks and requested harness reports unless `--preserve-review-artifacts` is active. Execution workflows retain logs through finalization.

### Deliver final review log

Use one fenced JSON block in the existing run log in place of a second checklist. Begin with the approved plan fingerprint. Fill in the actual evidence as prompts run, using references to longer entries in the same log where useful. Reopen the block before further work. Keep prior rounds and all repair checkpoints intact and move the block to the end for final validation. A header or a prior round cannot close the current review.

```deliver-final
{
  "plan": "tasks/archive/2026-12-15-format/execution-plan-format.md",
  "sha256": "<approval fingerprint from the finalization gate>",
  "scope": "full-branch",
  "profile": "codex-short",
  "prompts": {"A": "Checked date parsing against CLI callers", "I": "Replayed valid and invalid dates"},
  "skipped": {"G": "No UI", "H": "Local formatting only"},
  "findings": {},
  "audit": {
    "incorrect_or_overstated_findings": "None after replaying the reported input",
    "missed_material_issues": "None after testing invalid days",
    "severity_or_disposition_adjustments": "None after checking the exit code"
  },
  "validation": {"passed": true, "evidence": "CLI date tests passed, including leap days"},
  "open": []
}
```

Set `plan` to the exact repo-relative final path. Use `prompts` in execution order and give reasons in `skipped` for each unused G or H. Key `findings` by every material finding ID across rounds, including fixed packets and follow-ups. Use the shared finding fields with lowercase `disposition` and `evidence`, for example `"F1": {"disposition": "fix", "evidence": "See F1 and passing CLI rerun above"}`. All `fix` IDs require matching completed repair history. Carry justified `residual risk` into handoff and explain `no action`. Put pending issues and decisions in `open` until resolved. Record actual checks and outcomes. Empty findings and open lists mean the reviewer explicitly found none or resolved them all.

## Branch stability for explicit review activation

For `$review-chain` task or ad-hoc runs:

- Do not create, rename, or switch branches.
- Start at Prompt A.
- Run the active prompt profile, treating Prompts G and H as conditional when not applicable.
- Use the verified `full-branch` scope for both modes.
- Keep the review log when `--preserve-review-artifacts` is present.

## Automatic review behavior during execution

For standard task execution:

- After each completed sub-task and before its commit, run one review round in `sub-task` scope.
- When subagents are available, execute that `sub-task` review round in one fresh review subagent spawned by the main agent after implementation completes.
- Review only the current sub-task delta against `HEAD`, not the entire branch history.
- Apply fixes and rerun relevant tests before creating the sub-task commit.
- Delete sub-task review logs and temp plan docs after successful completion unless `--preserve-review-artifacts` is active or `--check-harness-drift` still needs them for final reporting.

For one-shot execution only:

- Do not run automatic per-sub-task review chains.
- After all sub-tasks are complete and before finalization, run one review round in `full-branch` scope.
- When subagents are available, execute that final `full-branch` review round in one fresh review subagent spawned by the main agent.
- This final round must review the verified branch diff, including all committed sub-task work.
- Unlike one-shot worker handoffs, final review must receive the full resolved planning context and still-relevant temp contracts so it can check global intent, cross-task coherence, and accepted risks.
- Start final review scope discovery with concise commands such as `git diff --stat`, `git diff --name-only`, and targeted hunk reads. Do not re-dump every large diff or replay every historical focused test unless evidence is missing, stale, or contradicted.
- Review the focused verification evidence recorded during the implementation loop, then run the strongest practical broad validation needed for final confidence.
- Include Agent-Loop Backprop in the final review log. This is required only for task-based `full-branch` review rounds, and should stay tied to material code findings or confidence gaps rather than producing generic process commentary.
- If the branch includes frontend-facing work, Prompt G must be executed in this final round before completion.
- Keep the final full-branch review log through the hard finalization gate so the gate can verify that review actually happened. Keep it afterward only when `--preserve-review-artifacts` is active or when a requested harness drift report still needs it.
- Do not issue a terminal user handoff before this final full-branch review and Step 9 finalization are complete, unless a real blocker prevents continuation.
- After implementation validation passes, a user-facing recap of changed files, tests, generated artifacts, or sources is treated as a terminal handoff. Suppress it until the final review log exists, all required review prompts are checked off, material findings have disposition, and Step 9 finalization has completed.
- If an implementation summary has already been drafted before final review, discard it as stale and continue with final review; the final handoff must be written only from post-review and post-finalization evidence.

## Step 9: Finalization

The parent execution workflow owns local commits, archive or requested cleanup, and `skills/shared/references/execution/finalization-gate.md`. Legacy task execution archives the completed PRD, TDD and tasks-plan together in `tasks/archive/<yyyy-mm-dd>-<plan-key>/`. Keep review evidence until finalization passes. Explicit review alone never starts execution, publication or branch cleanup.

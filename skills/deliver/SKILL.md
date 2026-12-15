---
name: deliver
description: Plan and complete repo work from one readable Markdown execution plan. Supports normal review, `--deep-research`, `--pro-analysis`, `--neon-analysis`, `--carbon-analysis`, `--fast`, and `--no-artifacts`; fast skips only the first plan-review pause, and no-artifacts deletes generated workflow documents after successful completion.
---

# Deliver

Use one readable Markdown plan to guide work from planning through final handoff.

The normal order is: plan -> optional deep research -> optional Pro, Neon or Carbon analysis -> refine -> user review and approval -> implement -> validate -> final review -> archive -> commit -> finalize -> handoff. `--fast` skips only the first plan-review pause. It does not skip any other part of this order.

## Load The Right References

Always load:

- `skills/shared/references/plain-language.md`
- `skills/shared/references/reasoning-budget.md`
- `skills/deliver/references/agent-routing.md` before choosing settings for any subagent
- `skills/shared/references/analysis/verification-pivot.md`

Load these before the named decision or action:

- `skills/deliver/references/plan-format.md` before drafting or refining a plan
- `skills/deliver/references/no-artifacts.md` before any workflow writes when `--no-artifacts` is present
- `skills/review-plan/SKILL.md` when the user asks for adversarial plan review
- `skills/shared/references/planning/deep-research.md` when `--deep-research` is present
- `skills/shared/references/analysis/pro-browser-analysis.md` when `--pro-analysis` is present
- `skills/deliver/references/model-analysis.md` when `--neon-analysis` or `--carbon-analysis` is present
- `skills/shared/references/architecture/architecture-guidance.md` before planning or implementing boundary-affecting work, or when `docs/ARCHITECTURE.md` exists. Apply its rules for reading, creating, and updating the architecture doc directly.
- `skills/shared/references/review/finding-disposition.md` before implementation may add or change tests
- `skills/deliver/references/worker-packet.md` before assigning a worker
- `skills/shared/references/review/review-protocol.md` (Full-branch comparison at kickoff, full protocol before final review), `skills/shared/references/review/finding-disposition.md` and `skills/deliver/references/rereview-scope-record.md` before final review
- `skills/shared/references/execution/finalization-gate.md` before any terminal handoff

The shared references own their detailed rules. With `--no-artifacts`, apply the retention and cleanup rules in `skills/deliver/references/no-artifacts.md` throughout this skill and its delegated workflows; all other gates still apply. Apply their Deliver-only `test_disposition` and final-review `rereview_scope` rules only to Deliver. Do not copy their rubrics here or apply them to other review workflows.

For every subagent assignment, use `skills/deliver/references/agent-routing.md` to select an available model and supported reasoning effort by task difficulty and role. Its Deliver-specific rules take precedence over the generic role defaults in `reasoning-budget.md`; keep the parent model and the existing worker and review topology unchanged.

## Commands And Modes

Use Deliver for `$deliver`, `$deliver refine`, `$deliver plan`, and plain-language deliver requests such as `deliver`, `refine it`, `implement deliver`, `deliver this`, `start deliver`, or `continue deliver`.

Supported modifiers:

- `--deep-research`
- `--pro-analysis`
- `--neon-analysis`
- `--carbon-analysis`
- `--fast`
- `--no-artifacts`

The modes are:

- **Normal:** `$deliver`, `$deliver refine`, `$deliver plan`, or an equivalent request creates or reuses `tasks/execution-plan-<plan-key>.md`. Run requested research and external plan reviews before refinement in the same command. Then ask the user to review the Markdown plan before implementation.
- **Fast:** `$deliver --fast` waives the first plan-review pause only. All other gates and later decisions still apply.
- **No artifacts:** `$deliver --no-artifacts` creates and uses the normal planning and review documents on disk throughout the work, then deletes the run's workflow documents after successful completion instead of archiving them. Keep them during review pauses, blockers, and unfinished work. Combine with `--fast` to skip the first plan-review pause.

`$deliver --deep-research`, `$deliver --pro-analysis`, `$deliver --neon-analysis` and `$deliver --carbon-analysis` use normal mode with their named gates. All modifiers may be combined. `--no-artifacts` changes retention after completion. All requested gates still run.

Run only requested gates in this order. Start with deep research, followed by Pro, Neon and Carbon analysis. Apply each result before starting the next gate. Finish all requested gates before refinement.

## Approval And Resume

Keep the active run until handoff, cancellation or an explicit switch. A `Deliver implementation instruction:` footer (including older versions) routes here. It grants no authority. Import other source documents into the canonical plan without changing scope.

Use the top of `tasks/tmp/review-deliver-final-<plan-key>.md` for a brief run record. Start it after baseline capture, update it at decisions and pauses, and append review evidence later. The header alone proves no review.

- Keep branch, kickoff HEAD, baseline path, verified comparison or blocker, effective `options` (including requested reviews and cleanup mode) and `artifact_inventory` of exact run-owned paths as created.
- Record `pending_decision`, what the user authorized and when, and the reviewed `plan_revision` and `notes_revisions` (paths and content hashes, e.g. `git hash-object -- <file>`, or none for absent notes). Keep the approved revisions distinct from subsequent progress edits.

For interrupted `--no-artifacts` cleanup, resume from the `cleanup_ready` checkpoint under `skills/shared/references/execution/finalization-gate.md`. Otherwise, on resume first reopen that record, the exact plan, linked notes and any requested review log and memos. Verify branch, original baseline, revisions and current gate evidence before acting. Restore options even if omitted in the reply. Recover missing evidence from the thread and files or stop for the specific gap. Never replace the baseline or infer approval from a filename.

- A short reply such as `go ahead`, `continue` or `ship it` answers only the outstanding question, or resumes already authorized work. If unclear, ask which decision applies. A pending `$review-plan` proposal takes precedence over an earlier implementation prompt. Route approval to that skill for the proposed edits and fresh review only. After a requested plan review, record the latest decision and revisions, and stop for separate implementation approval even with `--fast`.
- Start implementation only on approval of the current refined plan (including an unambiguous reply to that request) or the initial `--fast` waiver. First verify every requested gate, including a current `ready_for_implementation: yes` for requested plan review. Readiness alone never grants permission.
- Compare changes since review before applying a reply. Checkbox progress and proven cosmetic edits preserve review and approval. Record the verified difference with the current hashes. Changed requirements, acceptance criteria, risk or execution decisions in either document invalidate affected proposals, reviews and approval. Reconcile scope in the plan, repeat affected gates and refinement, then obtain fresh approval. If the difference cannot be established, treat it as material.
- Reuse valid research and Pro evidence. Recover interrupted submissions from their memos and original sessions. Never automatically repeat paid work. If another submission is necessary, ask for it or an explicit gate waiver.

Commit locally by default on new and existing branches. Require explicit user authority for each rebase, push or PR creation/update. Verify destination, scope and included commits first. Recheck validation and review after history changes. Leave merging and branch deletion to separately requested `$ship-branch` or merged-branch cleanup.

### Fixed Scope After These Checks

For a fixed, approved execution plan or fixed remediation packet, resume at implementation without refining again. Packet approval authorizes only its fixed repairs.

Its review replaces Deliver's initial full review only when `skills/shared/references/review/review-protocol.md` accepts its fail-closed attestation. The evidence must prove the active workflow, unchanged base commit/tree/diff, complete full-branch profile, fresh reviewer, final quality audit, findings, repair authorization, and fixed stop boundary. Otherwise run the normal fresh full review.

Return to refinement only after a material plan change or when implementation evidence exposes a blocking contradiction.

## Files

Use these paths in every mode. With `--no-artifacts`, keep generated workflow documents uncommitted during the run and delete them only after successful completion, following its cleanup rules instead of archiving.

- Execution plan: `tasks/execution-plan-<plan-key>.md`
- Optional implementation notes: `tasks/implementation-notes-<plan-key>.md`, or an existing authoritative guide linked from the plan
- Optional frontend mockup: `tasks/ui-mockup-<plan-key>.html`
- Optional active-step note: `tasks/tmp/active-step-<plan-key>-<step>.md`
- Deep-research memo: `tasks/tmp/research-plan-<plan-key>.md`
- Pro-analysis memo: `tasks/tmp/pro-analysis-<plan-key>.md`
- Neon-analysis memo: `tasks/tmp/neon-analysis-<plan-key>.md`
- Carbon-analysis memo: `tasks/tmp/carbon-analysis-<plan-key>.md`
- Final-review log: `tasks/tmp/review-deliver-final-<plan-key>.md`
- Repair-scope record: `tasks/tmp/review-deliver-final-<plan-key>.rereview.json`
- Archive: `tasks/archive/<yyyy-mm-dd>-<plan-key>/execution-plan-<plan-key>.md`

## Workflow

### 1. Check The Repo And Branch

Use the current thread, pasted material, rough checklist, existing plan, review, research, or user-named path as source material. Inspect enough of the repo to honor obvious local constraints.

Run `git status --short` and `git branch --show-current` before edits. Preserve unrelated changes. Stop if unrelated or dangerous changes overlap this work.

- If already on a non-base branch, keep that exact branch for planning, implementation, and resumed work. Do not create, switch, or rename a branch or create another worktree unless the user explicitly asks. Its name need not match `deliver/<plan-key>` or the current task.
- Create a feature branch only when currently on `main`, `master`, or the repo's configured base/default branch, unless the user explicitly requests another branch. Do this before writing a plan or implementation file. Prefer `deliver/<plan-key>` when local conventions do not suggest a better name; this naming preference never justifies replacing an existing non-base branch.
- Resolve the base from repo instructions/configuration or the remote default branch, not from the current branch's upstream or a review comparison target. If the base is unknown, keep the current named branch.
- On detached `HEAD`, stop and ask.
- Do not carry overlapping unrelated or dangerous changes onto a new branch without asking.

For a new run, after the branch decision and before writing anything, capture the baseline required by `skills/shared/references/execution/finalization-gate.md`. Resolve the Full-branch comparison from `skills/shared/references/review/review-protocol.md` and start the run record. An unresolved comparison blocks full review.

### 2. Create Or Update The Plan

Follow `skills/deliver/references/plan-format.md`, including its Plain-Language Review, when drafting or updating the plan.

For normal planning, create or reuse the canonical execution plan and put `Deliver implementation instruction:` at the very bottom. Treat `tasks/tasks-plan-<plan-key>.md`, `tasks/*-spec.md`, pasted checklists, and review notes as source material only. Preserve their concrete in-scope items unless they are duplicates, contradictions, or user-approved removals. Never implement from a tasks-plan, spec, or notes file. A named existing plan such as `tasks/execution-plan-startup-fixes.md` follows the same rule.

Keep the main plan high-level and readable. Default to the shortest sufficient plan, with no review-request boilerplate or automatic technical appendix. Keep decisions and success criteria the user needs to approve visible, and place implementation detail as directed by the plan format.

When results guide the next change, put the measurable target, decisive check and stopping conditions in the same checklist. Record a baseline when comparison matters. Within the approved limits, change one thing, rerun the check and use the result to choose the next step. End the loop when the check confirms success, progress stalls, a limit is reached or a decision is needed. Leave unproven items open. For slow, paid or gated runs, prepare with cheap checks and obtain any required approval before the decisive run.

Reuse the repo's working validation commands and CI. If first-time validation is in scope or needed to verify planned work, put the smallest stack-appropriate local checks and CI wiring early in the plan. Verify them before the tasks that depend on them.

Preserve useful researched implementation details in linked notes as directed by the plan format, including findings from earlier conversation, attachments, repo investigation, and optional research or Pro passes. Create or update the notes before removing those details from the plan. On resume, reopen the plan and its linked implementation notes before repeating discovery; notes support the approved plan and do not authorize extra scope.

### 3. Run Optional Gates

With `--deep-research`, use `skills/shared/references/planning/deep-research.md`. Run local reconnaissance, write `tasks/tmp/research-plan-<plan-key>.md`, apply adopted findings to the execution plan and linked implementation notes as appropriate, and print a short `Deep Research Summary`.

Do not continue to Pro analysis, refinement, review, or implementation until the memo has its exact Deep Research Completion Stamp. All material findings must be applied or dispositioned, and the memo must end with `evidence_bar_met: yes`. Keep repairing an incomplete pass. Stop only for unavailable web access, unsafe context exposure, a required user decision, or when the user explicitly drops `--deep-research`.

With `--pro-analysis`, use `skills/shared/references/analysis/pro-browser-analysis.md`. Write `tasks/tmp/pro-analysis-<plan-key>.md`, verify and disposition the findings, apply adopted findings to the plan and linked implementation notes as appropriate, and print a short `Pro Findings Summary`. A degraded or incomplete pass is diagnostic only. Do not refine, review, or implement until the required browser evidence and synthesis fields are complete and the memo ends with `pro_synthesis_complete: yes`, unless the user explicitly drops `--pro-analysis`.

With `--neon-analysis` or `--carbon-analysis`, use `skills/deliver/references/model-analysis.md`. Send one plan packet per explicitly requested model after the plan exists and earlier requested gates are complete. Verify and apply adopted findings, then report the outcome before refinement or plan approval.

### 4. Refine And Get Approval

Run at least one refinement round. Use a fresh reviewer subagent by default when subagents are available. The reviewer checks missing scope, vague items, order, duplicates, oversized work, hidden dependencies, contradictions, unclear next steps, and meta-planning placeholders. Keep the plan in dependency order without turning it into a per-file script.

Every refinement round must apply the Plain-Language Review in `skills/deliver/references/plan-format.md` to the whole plan, including its cut pass and additions from research or other reviews. Difficulty understanding the plan is a material issue. Unnecessary length is also a material issue. Fix it and rereview before requesting approval or starting `--fast` implementation; a short chat summary does not substitute for a readable plan.

Give each refinement reviewer the plan and its linked implementation notes. When a round finds a material issue or changes either document, edit only those planning artifacts and run a full post-edit round. Do not create a separate refinement log. Stop when a round finds no material scope, execution, or readability issue or after 8 rounds. At the limit, show the exact unresolved blocker and do not implement.

If the user requests adversarial plan review, run `$review-plan` before implementation approval. Check its latest completion stamp against the current plan and notes under Approval And Resume.

For normal approval, link `tasks/execution-plan-<plan-key>.md` and ask the user to say `implement the doc` or describe needed changes. Do not launch a review app or external viewer.

In `--fast` mode, mention the skipped initial pause. In all modes stop for:

- destructive or data-loss actions
- missing credentials, environment, or service access
- material scope ambiguity
- billing, security, schema, API, or product decisions
- unresolved implementation-changing `Open question:` checkboxes
- incomplete optional gates or unresolved refinement issues
- anything that would make immediate implementation unsafe or dishonest

### 5. Implement The Whole Plan

Start only from the canonical approved execution plan. At approval or the initial waiver, capture its fingerprint per Deliver evidence in `skills/shared/references/execution/finalization-gate.md`. Choose the next unchecked item in file order unless evidence makes another order clearly better; update the plan before changing order.

Read the relevant linked implementation notes before implementing each item and include their path and section references in its worker packet. Update findings when implementation disproves them, keeping scope changes and unresolved decisions in the plan.

Before adding logic, find where the behavior is decided today and how callers use it. Reuse that implementation when its rules fit the request. If the behavior already exists, verify it. If sharing would force unrelated callers through new flags or exceptions, keep the distinct behavior local. Among correct solutions, prefer the one a maintainer can trace and safely change. Add an abstraction when it makes a rule, dependency, or variation that exists today easier to manage. Identify repo-local implementation and validation patterns as needed.

Use a private active-step note only when helpful. For each non-trivial item, create the packet from `skills/deliver/references/worker-packet.md` and assign one worker by default when workers are available. Never run implementation workers in parallel. Only read-only discovery or review lanes, such as `$repo-sweep --swarm`, may run in parallel. The orchestrator implements directly only when workers are unavailable. Do not mention whether reviewers or workers were used unless it creates a real blocker or residual risk.

Before keeping a new or changed test as permanent coverage, use `skills/shared/references/review/finding-disposition.md`. Record `test_disposition: permanent | table_case | probe_only | no_test` and a concise evidence-backed rationale. A disposable or historical fixture without a permanent-test path uses `probe_only`; do not invent a permanent test harness. Every implementation change still needs verification.

After each useful item:

1. Run the narrow check that proves it.
2. Inspect the index and commit only the useful item or tightly coupled group. Use path-specific commits for wholly owned files when unrelated changes are staged. Preserve unrelated staged and unstaged edits. Stop if ownership overlaps and cannot be separated safely. Never create an empty commit.
3. Check off the item and update later plan items only when evidence changes the right path. Keep the plan readable and omit routine transcripts and commit SHAs.
4. After every useful commit or plan update, reopen the whole plan and start the next unchecked item.

Execution scope is the entire unchecked remainder of `tasks/execution-plan-<plan-key>.md`, not one phase. Do not send a recap or handoff while in-scope items remain. A completed phase, passing check, or useful commit is not a stopping point. After the final checkbox, continue directly through final review, authorized repairs, archive, closeout commit, and finalization.

After implementation starts, stop only for a required user decision, a missing environment/service/credential, an unsafe or destructive action needing approval, an unresolved material plan contradiction, or a verification blocker. Missing closeout work is not a blocker.

### 6. Verify Each Change

- Run the narrowest existing check or real flow that exercises the changed behavior. When the expected result is unclear, state what the caller should observe. For a bug fix, confirm the check exposes the original failure and passes after the repair when practical.
- For a parser or validator repair, test accepted-looking inputs against the downstream consumer grammar. When relevant to shell numeric state, include empty, non-digit, leading-zero or base-sensitive, and bounded-length inputs.
- For an approved cross-process lifecycle repair, verify synchronous completion after any intermediate readiness signal, concurrent waiters, the active owner or lock, failed or stale owner recovery, and default-versus-foreground behavior. A synchronous caller must not return while protected work or its live owner or lock remains active. Do not expand the approved contract to satisfy the check.
- For UI, layout, styling, or rendered-content changes, inspect the real affected UI when practical and capture visual evidence.
- After a failed check, classify the failure layer before patching again. If another patch would be a guess, use `skills/shared/references/analysis/verification-pivot.md` and put the smallest useful log, deterministic test, replay, or temporary probe under `/agent-scratch/`.

### 7. Run Final Review

Follow `skills/shared/references/review/review-protocol.md` and `skills/shared/references/review/finding-disposition.md`. Pass the verified comparison commit and current execution plan to the reviewer. Complete the run log’s `deliver-final` block as you go. Keep the log through finalization.

Run one initial fresh full-branch review with a fresh final reviewer when available. Do not add a second full review as ceremony. Fix authorized, verified, in-scope findings, rerun the affected checks, and update the plan.

Before any repair rereview, follow `skills/deliver/references/rereview-scope-record.md`. For fixed-packet repairs, record every action before the first post-repair review. Run its plan-phase check before rereview and its complete-phase check after recording the rounds. Do not copy its validator into the target repo or target diff. The validator-derived action scope and grouped widest scope are authoritative. Do not complete review, archive, or finalize unless the required check passes.

Skip final review only when a real blocker prevents it. Stop with the blocker and do not claim completion.

### 8. Archive And Finalize

With `--no-artifacts`, follow the completion checks and deletion sequence in `skills/shared/references/execution/finalization-gate.md` instead of the archive steps below. Check the live plan and review documents before deleting them.

After final-review findings are dispositioned and required repairs are verified:

1. Record the exact destination in the run log. Move `tasks/execution-plan-<plan-key>.md` to `tasks/archive/<yyyy-mm-dd>-<plan-key>/execution-plan-<plan-key>.md`.
2. If `tasks/ui-mockup-<plan-key>.html` exists, move it into the same directory as `ui-mockup-<plan-key>.html` so its relative link still works.
3. Move `tasks/implementation-notes-<plan-key>.md`, when present, into the same archive directory. Keep existing authoritative guides in place. Repair relative links affected by the move, including backlinks, and verify that the archived plan's implementation references still resolve.
4. Leave the archived plan readable. Do not turn it into an audit log.
5. Run the bundled `validate_finalization.py` check in `skills/shared/references/execution/finalization-gate.md` on that exact archive. Only after it passes, remove disposable active-step files unless a blocker still needs them. Remove `tasks/tmp/review-plan-<plan-key>.md` after a completed `$review-plan` with no unresolved risk unless the user requested preserved artifacts. Preserve linked implementation notes when cleaning up temporary research, Pro, Neon or Carbon memos.
6. Commit the archive move and every final-review, checklist, cleanup, implementation, or validation edit before handoff.

Finish the finalization gate immediately before handoff. Continue any unchecked work unless a real blocker prevents it.

## Handoffs

At the normal plan-review gate, link the plan, say whether refinement finished, list unresolved implementation-changing `Open question:` items, and ask the user to correct anything wrong, missing, or out of order.

With `--fast`, report the skipped initial pause and honor remaining decisions under Approval And Resume.

Write the final handoff only from evidence that passed finalization. Include the archived plan (or cleanup result with `--no-artifacts`), completed work, relevant commits and validation, final-review result and material findings, skipped checks, blockers, residual risk, branch or PR state, and final working-tree status.

Do not claim completion until every in-scope checkbox is done or the user explicitly deferred it, focused validation ran, and final review completed.

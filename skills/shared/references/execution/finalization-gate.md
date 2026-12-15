# Finalization Gate

Run this gate before any completion recap for `$deliver` or legacy task execution. Keep working through missing checks. If blocked, name the failure and any required decision. See `skills/shared/references/contract-ownership.md` for ownership.

## Kickoff Baseline

Set `key` to the plan key and verify that the baseline and run log paths are available. Never overwrite earlier work. Capture the current dirty state before new artifacts or implementation changes.

- `$deliver`: capture after branch-state decisions and before writing the readable execution plan or implementation changes.
- Legacy task-artifact execution: capture after resolving `<plan-key>` and before the first execution edit.

```sh
mkdir -p tasks/tmp
baseline_tmp="$(mktemp)"
git status --porcelain=v1 --untracked-files=all > "$baseline_tmp"
mv "$baseline_tmp" "tasks/tmp/finalization-baseline-$key.status"
```

If `tasks/tmp/` is gitignored, leave the baseline uncommitted. If it is tracked or appears in `git status`, delete this baseline after the final comparison.

The baseline is a guardrail, not a clean-tree requirement. Dirty files that existed before this workflow began may remain dirty at completion. The run may not leave new uncommitted implementation, test, planning, archive, or cleanup changes that it created.

If a pre-existing dirty file overlaps the planned implementation surface, treat it as an explicit risk: inspect carefully, work with the existing changes, and make sure the final diff/commit accounts for your additions instead of silently hiding them behind the baseline.

## Deliver evidence

Run the bundled `validate_finalization.py` from the target repo root. Set `deliver` to the folder containing the loaded Deliver SKILL.md. Set `key` to the approved plan key. Keep scripts out of the target repo.

At approval or the initial waiver, save the output below as `sha256` in the run log's `deliver-final` block. The `--fingerprint` option only records plan identity, normalizing checklist marks for progress.

```sh
python3 -B "$deliver/scripts/validate_finalization.py" "$key" "tasks/execution-plan-$key.md" --fingerprint
```

Before closeout, check the original approval and linked notes per Deliver's Approval And Resume. Record exact user deferrals and close those checkboxes. If content changed, reconcile it with the approved revision first. For verified cosmetic or archive link edits, document the difference and retain the earlier digest when recording the updated one. Never regenerate a digest to clear an unexplained mismatch.

Finish the single `deliver-final` block in `tasks/tmp/review-deliver-final-<plan-key>.md` per `skills/shared/references/review/review-protocol.md`. Check the evidence against the actual comparison, review rounds, dispositions and executed validation. The script checks structure and consistency. The parent verifies their substance.

Set `profile` to the active profile and append `--require G H`, `--require G` or `--require H` for applicable conditional prompts. Use exactly one command below. In archive mode, record the exact destination before moving, set `archive` to that dated directory, then validate the moved plan and verify the live path is gone. Never search for a matching archive. With `--no-artifacts`, validate the live plan before deletion.

```sh
python3 -B "$deliver/scripts/validate_finalization.py" "$key" "$archive/execution-plan-$key.md" --profile "$profile"
# OR for --no-artifacts
python3 -B "$deliver/scripts/validate_finalization.py" "$key" "tasks/execution-plan-$key.md" --profile "$profile" --no-artifacts
```

Require exit zero. On failure retain evidence and finish missing work. For normal archives commit the move and all run-owned changes and repeat the check before handoff. Keep the review log through finalization.

## Deliver With `--no-artifacts`

1. Finish implementation commits and pass Deliver evidence above. Read the baseline. Verify the index and every run commit excluded generated documents. Compare status, allowing only the exact `artifact_inventory` paths beyond the baseline. Check ownership and protect pre-existing files and requested deliverables per `skills/deliver/references/no-artifacts.md`.
2. Before deleting anything, append a `cleanup_ready` checkpoint to the review log. Preserve the passing command and output, review and validation results, branch and HEAD, original baseline contents, status comparison and exact inventory including this log. Record how to recognize unchanged files (e.g. hashes). Verify the saved checkpoint is readable.
3. Remove only verified, unchanged inventory entries, including ignored and external scratch paths. Keep the log until last. Verify each other path is absent and run the status comparison below allowing just the log. Preserve the checkpoint and handoff facts in the thread before removing the log. Delete it last and verify all paths are absent. Repeat final status.
4. On interruption or failure retain the checkpoint and report any remaining paths. On resume verify branch, HEAD, saved evidence, ownership and status. With intact proof, check each path again and continue only the remaining cleanup. Do not require intentionally deleted inputs again. If evidence is missing or files changed, stop and reconcile before deleting anything else.

## Legacy task execution

Check the actual completed full-branch prompts, findings, closing audit and tests in `tasks/tmp/review-task-final-<plan-key>.md` against the shared review protocol. Reopen the run's exact `tasks-plan-<plan-key>.md`, confirm the checklist is complete and verify the PRD, TDD and task plan are together in the dated archive unless preservation was requested. Missing, empty or unresolved evidence blocks handoff.

## Before Terminal Handoff

Run `git status --porcelain=v1 --untracked-files=all`. Compare to `tasks/tmp/finalization-baseline-<plan-key>.status` or its saved contents. Preserve pre-existing edits and staged changes. Commit any remaining run-owned changes by path and rerun status. Resolve any new differences before reporting completion.

Report the final review, material findings and dispositions, material Agent-Loop Backprop proposals, validation, archive or cleanup outcome, local commits, any requested publication result and final working-tree status.

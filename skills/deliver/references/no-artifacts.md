# Deliver With Cleanup After Completion

Read this before any workflow writes when `$deliver --no-artifacts` is active. Create and use the normal planning and review documents on disk. This flag changes their retention after successful delivery; planning, approval, research, implementation, validation, and review still use their normal documents and gates. `--fast` independently controls the first approval pause.

## During The Work

- Create the execution plan, implementation notes, review logs, research and Pro memos, rereview records, and other workflow files at their normal paths. Link the plan for approval and pass real document paths to workers and reviewers. Update and reopen the plan normally.
- Record the exact workflow-owned paths created during this run, including ignored files and documents from earlier turns of the same run. Use the run log itself as the `artifact_inventory` and include its own path. Preserve pre-existing source documents, authoritative guides, unrelated user files, and requested deliverables.
- Keep the planning and review documents through approval pauses, plan-only handoffs, blockers, cancellation, and resumed work. Those states do not mean the whole delivery is complete. Retain `--no-artifacts` on resume even when the user does not repeat the flag.
- Keep generated workflow files out of implementation commits. Inspect staged paths before every commit; never commit an artifact with the intention of deleting it later. This exception applies only to workflow files, not requested code, tests, or product documentation. Do not unstage pre-existing user changes.
- Record any generated scratch files, screenshots, caches, or reports outside the normal task paths too. Do not delete still-needed planning or review evidence merely because one phase has finished.

## After Successful Completion

Follow Deliver With `--no-artifacts` in `skills/shared/references/execution/finalization-gate.md` for the pre-deletion checks, checkpoint, exact-path deletion and recovery. An interrupted cleanup resumes there with the surviving log. Keep all documents on earlier stops unless the user explicitly asks to discard them.

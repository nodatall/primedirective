# Deliver model analysis

Use [Delegate To](../../delegate-to/SKILL.md) after the readable plan exists and earlier requested gates are complete. Only run explicitly requested reviews.

| Flag | Target | Memo |
| --- | --- | --- |
| `--neon-analysis` | `neon` | `tasks/tmp/neon-analysis-<plan-key>.md` |
| `--carbon-analysis` | `carbon` | `tasks/tmp/carbon-analysis-<plan-key>.md` |

1. Follow [the same context selection rules as Pro Analysis](../../shared/references/analysis/external-review-context.md) and [the plan packet instructions](../../delegate-to/references/workspace-and-git.md#plan-review). Include the current plan and its linked notes, constraints, relevant source excerpts and verified failure evidence. Ask for an independent challenge to the design, order, assumptions, tradeoffs and validation.
2. Follow Delegate To's approval and completion steps. Use `mode: review` and `plan_review: true` for one high-reasoning request without tools. Record the job ID in the model's memo as soon as it is available. On resume check the memo and recover the existing job before doing anything else.
3. Check the receipt and any inline evidence against the current files. Verify material findings locally. Record input scope, receipt, findings with evidence and adoption decisions, changes made, unresolved coverage, request count and settled cost when available. Apply adopted findings to the plan or linked notes using [the plan format](plan-format.md). Summarize the result in the calling chat before refinement and normal approval.

If inputs changed materially, or a review is incomplete, empty, failed or unavailable, leave the requested gate open. Show partial findings and the blocker. Never retry or switch models automatically. Proceed only when the gate is complete or the user chooses to continue without it. With `--no-artifacts`, include each requested memo in Deliver's workflow-owned path inventory.

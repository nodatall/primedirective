---
name: delegate-to
description: Delegate a question, plan or skill review, PR or branch review, or implementation to Gemini Carbon or Neon when the user invokes $delegate-to or names an external target for delegation.
---

# Delegate to a named target

Use the installed `delegate_to` MCP tools in the calling Codex chat. `$delegate-to carbon` selects Gemini 4 Carbon and `$delegate-to neon` selects Gemini 4 Neon. Use only the requested target. Ask which target to use if none is named. If the bridge, target, or required arguments are unavailable, report the blocker and stop. Never substitute a different model or review mode.

Write a self-contained brief with the task, necessary context, scope, and the evidence the user needs back. Send only the material the user authorized for this assignment. Keep unrelated chat history, repository contents and credentials out of the brief.

- **Question.** Use `mode: question` with the brief alone when a checkout is unnecessary.
- **Skill, workflow or document review.** For requests such as `$delegate-to carbon review our Deliver skill and the skills it uses`, use `mode: review` with `plan_review: true`. This sends [one packet](references/workspace-and-git.md#plan-review) without a coding agent. Include the current text and relevant dependencies once. Run checks locally and verify findings against the reviewed files. Use the code review path when the user asks to review a diff or explicitly needs the reviewer to use tools.
- **Code review.** For `$delegate-to carbon review PR #123` or `$delegate-to neon review this branch diff`, use `mode: review` without `plan_review`. Resolve the exact Git diff and start with it, following [the review scope rules](references/workspace-and-git.md#review). Ask for independently verified findings with repo-relative file and line references and any unreviewed scope. OpenCode may make follow-up model calls to inspect evidence.
- **Plan review.** For `$delegate-to carbon review this plan` or its Neon equivalent, use `mode: review` and `plan_review: true`. Prepare [one context packet](references/workspace-and-git.md#plan-review) locally. The bridge sends one high-reasoning request without tools. Verify material findings locally, check for changed inputs and report the evidence and gaps in this chat. A standalone review does not authorize edits. During Deliver, follow its [model analysis gate](../deliver/references/model-analysis.md).
- **Implementation.** Use `implement` with a clean, assigned linked worktree. If the user requested edits and the source revision is clear, Codex can prepare one through its usual worktree workflow, preserving the original checkout. Specify the allowed changes, acceptance criteria and checks. Request a list of edited files, test commands, results and any remaining gaps.

For reviews, implementation and authorized Git handoffs, use [the workspace and Git arguments](references/workspace-and-git.md). Both models use high reasoning effort for reviews without a budget prompt. Start one job per requested review. On resume use the existing job ID. Never automatically repeat a paid review.

Call `start` with the target, mode and brief. Honor any approval Codex requests for starting the external job. Include `duration_seconds` only when the caller sets a deadline. Ordinary jobs may run for hours. Keep the returned job ID in the main chat and continue independent work. Check `status` while the chat is active. Between unchanged status checks, do independent work or use a host wait (for example, 30–60 seconds). For a cancellation, call `cancel` on the owning runner and keep checking until the state is terminal. If the app or runner exits, use the job ID to recover its last status when the chat resumes. Delivery depends on an active chat.

Once the job leaves `queued`, `running` or `stopping`, call `result` and report the outcome to this same chat. For a review, include the findings, request count, any incomplete coverage, and the `review_receipt` when present. For implementation, inspect the actual diff and untracked changes, compare them to the reported checks, and distinguish tests Codex reran from the worker’s results. For any other terminal outcome, give the recorded state, available evidence and any partial workspace changes.

Report review costs in USD by dividing microdollars by 1,000,000. Use `buyer_cost_micro` for the total. When it is absent, report any `known_cost_micro` as a subtotal and the number of unpriced requests. A missing receipt does not mean zero cost. If asked to reconcile charges, check the [Surplus request log](https://www.surplusintelligence.ai/faq) using the request ID or, if missing, the model, request start time (`started_at` in Unix seconds) and neighboring receipts. Report an unknown total when the match is ambiguous. Never replay a call to check its cost.

A model response with no answer or tool calls is a terminal failure. Report it in the calling chat and do not restart the job automatically. For an `incomplete` result, report the partial findings and why the review stopped. PR review findings go to the calling chat. Publishing a comment or review to GitHub requires a separate request.

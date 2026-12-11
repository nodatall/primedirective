---
name: delegate-to
description: Delegate a question, plan or code review, or implementation to a named external target when the user invokes $delegate-to or requests delegation to Neon.
---

# Delegate to a named target

Use the installed `delegate_to` MCP tools in the calling Codex chat. Start only when the user names a target offered by `start`. Both `$delegate-to neon` and “delegate to Neon” select `neon`. If the target is missing or unknown, ask which configured target the user wants. If the bridge is unavailable, report that blocker.

Write a self-contained brief with the task, necessary context, scope, and the evidence the user needs back. Send only the material the user authorized for this assignment. Keep unrelated chat history, repository contents and credentials out of the brief.

- **Question.** Use `mode: question` with the brief alone when a checkout is unnecessary.
- **Code review.** For `$delegate-to neon review PR #123` or `$delegate-to neon review this branch diff`, use `mode: review`. Resolve the exact Git diff and start with it, following [the review scope rules](references/workspace-and-git.md#review). Ask for independently verified findings with repo-relative file and line references and any unreviewed scope.
- **Plan review.** Use `mode: review` with the plan and relevant supporting files. Ask for concrete gaps, tradeoffs, or simpler approaches grounded in the selected evidence. With `$deliver --neon-analysis`, follow Deliver's plan review instructions.
- **Implementation.** Use `implement` with a clean, assigned linked worktree. If the user requested edits and the source revision is clear, Codex can prepare one through its usual worktree workflow, preserving the original checkout. Specify the allowed changes, acceptance criteria and checks. Request a list of edited files, test commands, results and any remaining gaps.

For reviews, implementation and authorized Git handoffs, use [the workspace and Git arguments](references/workspace-and-git.md). Neon reviews use high reasoning effort without a budget prompt. Start one job per review. It can make follow-up model calls to inspect evidence.

Call `start` with the target, mode and brief. Honor any approval Codex requests for starting the external job. Include `duration_seconds` only when the caller sets a deadline. Ordinary jobs may run for hours. Keep the returned job ID in the main chat and continue independent work. Check `status` while the chat is active. Between unchanged status checks, do independent work or use a host wait (for example, 30–60 seconds). For a cancellation, call `cancel` on the owning runner and keep checking until the state is terminal. If the app or runner exits, use the job ID to recover its last status when the chat resumes. Delivery depends on an active chat.

Once the job leaves `queued`, `running` or `stopping`, call `result` and report the outcome to this same chat. For a review, include the findings, any incomplete coverage, and the `review_receipt` when present. Report the settled total in `buyer_cost_micro` as USD when present. If any request has no settled cost in the result, report the total as unavailable and use its recorded request ID to identify it when checking billing. For implementation, inspect the actual diff and untracked changes, compare them to the reported checks, and distinguish tests Codex reran from the worker’s results. For any other terminal outcome, give the recorded state, available evidence and any partial workspace changes.

A model response with no answer or tool calls is a terminal failure. Report it in the calling chat and do not restart the job automatically. For an `incomplete` result, report the partial findings and why the review stopped. PR review findings go to the calling chat. Publishing a comment or review to GitHub requires a separate request.

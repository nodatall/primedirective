---
name: delegate-to
description: Delegate a question, plan or code review, or implementation to a named external target when the user invokes $delegate-to or requests delegation to Neon.
---

# Delegate to a named target

Use the installed `delegate_to` MCP tools in the calling Codex chat. Start only when the user names a target offered by `start`. Both `$delegate-to neon` and “delegate to Neon” select `neon`. If the target is missing or unknown, ask which configured target the user wants. If the bridge is unavailable, report that blocker.

Write a self-contained brief with the task, necessary context, scope, and the evidence the user needs back. Send only the material the user authorized for this assignment. Keep unrelated chat history, repository contents and credentials out of the brief.

- **Question.** Use `mode: question` with the brief alone when a checkout is unnecessary.
- **Plan or code review.** Use `review` with the selected inputs. Request an independent assessment with repo-relative file and line citations, supporting evidence and any checks run. If the user wants a second opinion from Codex, examine the cited source and verify material findings independently.
- **Implementation.** Use `implement` with a clean, assigned linked worktree. If the user requested edits and the source revision is clear, Codex can prepare one through its usual worktree workflow, preserving the original checkout. Specify the allowed changes, acceptance criteria and checks. Request a list of edited files, test commands, results and any remaining gaps.

For reviews, implementation and authorized Git handoffs, use [the workspace and Git arguments](references/workspace-and-git.md).

Call `start` with the target, mode and brief. Honor any approval Codex requests for starting the external job. Include `duration_seconds` only when the caller sets a deadline. Ordinary jobs may run for hours. Keep the returned job ID in the main chat and continue independent work. Check `status` while the chat is active. Between unchanged status checks, do independent work or use a host wait (for example, 30–60 seconds). For a cancellation, call `cancel` on the owning runner and keep checking until the state is terminal. If the app or runner exits, use the job ID to recover its last status when the chat resumes. Delivery depends on an active chat.

Once the job leaves `queued`, `running` or `stopping`, call `result` and report the outcome to this same chat. For a completed review, include the findings and the `review_receipt` identifying the snapshot inputs. For implementation, inspect the actual diff and untracked changes, compare them to the reported checks, and distinguish tests Codex reran from the worker’s results. For any other terminal outcome, give the recorded state, available evidence and any partial workspace changes.

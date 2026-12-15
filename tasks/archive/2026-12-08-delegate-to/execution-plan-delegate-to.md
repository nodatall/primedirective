# Delegate tasks to Neon

Goal: Run `$delegate-to neon` from Codex Desktop so Neon can answer a question, review a plan or code, or carry out an authorized change.

Implementation notes: [implementation-notes-delegate-to.md](implementation-notes-delegate-to.md)

Paid smoke tests use disposable inputs and have a five-minute deadline and a limit of 12 model requests, including retries.

## Steps

### 1. Prove Neon can work inside the assignment

- [x] Run OpenCode with a controlled configuration and separate state for each job. Use a sandbox for workspace tools and keep the Surplus credential in a local relay outside their reach. Give each job its own temporary directory and access to required runtime files. On this Mac, prove with a fixture that file reads, edits and tests work within the grant and that jobs cannot reach credentials, write to other workspaces, use unauthorized network access, or change shared Git state. Stop if the worker cannot honor those limits.
- [x] Run a live Neon job on a disposable repo. Use OpenRouter with Protected as the minimum, check that Surplus is enforcing the privacy setting before sending repo content, and verify the actual route from the response. Observe Neon read a file, make a small edit, and run its test. Stop the job if the route or privacy evidence fails.

### 2. Give Codex control of the job

- [x] Add a local MCP server that returns a job ID promptly and supports status, results and cancellation. Regular assignments can run for hours between check-ins and end when they complete, are cancelled, or reach a deadline set for that job.
- [x] Verify a regular job can run past the smoke-test limits and honor its own deadline using a scripted worker and simulated time. Verify concurrent jobs and cancellation during completion. If the local runner exits, stop the job and its child processes, mark it interrupted, and make its last status available after restart.
- [x] Bind each job to its authorized files, revisions and actions. Questions can run without a checkout. Reviews can read selected inputs and run checks while preserving source files. Implementation can edit and test in its assigned worktree. When authorized, let Neon propose a commit or push and have Codex perform it after Neon stops. Verify against a disposable remote that only the approved changes reach the approved branch and that repository hooks respect the workspace boundary.
- [x] Add `$delegate-to` to Prime Directive with `neon` as its first configured target. Require a named, configured target before starting a job. Give Neon a self-contained brief and return findings with evidence or changes with the checks it ran. Let Codex independently verify findings when asked for a second opinion.

### 3. Package and verify the installed workflow

- [x] Prove local MCP discovery in a fresh Codex chat. Wire the bridge into the existing Prime Directive install, document its ownership in the architecture guide, and verify install and reinstall behavior.
- [x] With OpenCode Desktop closed, use the installed skill for a question without a checkout, a plan review that preserves the fixture branch, and a fix in a write-enabled worktree. Verify Codex can keep working during a job and cancel it. Run the skill contract validator, installer check and `git diff --check`.

Deliver implementation instruction:
When asked to implement this doc, load the `$deliver` skill, use this file as the approved execution plan, scan every checkbox, and continue through final review, archive movement, commit, and finalization before the final handoff.

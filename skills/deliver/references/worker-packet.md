# Deliver Worker Packet

Send each worker a bounded assignment using [agent routing](agent-routing.md). Include only relevant details in the brief. The parent integrates, verifies each result, updates the plan and commits.

- Identify the repo, branch, applicable instructions, approved plan path and exact item. Give the worker its scope, constraints, relevant files, known callers and unrelated edits to protect.
- Name the files and mutable resources the worker alone may change, including shared test state. Have the worker stop and notify the parent of any conflict or need to expand scope before proceeding.
- Link applicable implementation-note sections. Have the worker read them first and flag stale evidence or contradictions without expanding scope.
- When using Deliver scratch, assign reserved paths for in-place writes. Have the worker request any additional paths before writing and report finished files to the parent for recording.
- Translate the applicable checks from [Verify Each Change](../SKILL.md#6-verify-each-change) into explicit commands or flows and expected results. Include the required parser or lifecycle cases and UI evidence when relevant, even for workers without chat history.
- For test changes, include the parent’s `test_disposition` and rationale. If still undecided, assign only reproduction or repair until the parent inspects the evidence.
- Require changed paths, verification results and blockers. Workers must not stage changes, commit or edit the plan.

# Architecture

This document records the Prime Directive plugin's skill, packaging, and validation boundaries. Read it before changing those boundaries and update the affected parts with the change. The board in `apps/board/` and the workflow evaluation harnesses in `evals/` are separate surfaces.

## Module map

| Path | Responsibility and entry point |
| --- | --- |
| `skills/<skill>/` | Owns a workflow's activation, behavior, and completion rules in `SKILL.md`. Skill-specific references and scripts live beside that entry point. |
| `skills/deliver/scripts/` | Checks the approved plan and review log from the target repo. The read-only finalization check replays the repair validator’s checkpoints. The parent owns evidence assessment and cleanup. |
| `skills/repo-hygiene/scripts/` | `repo_hygiene.py` owns the CLI and local history, permissions and run records. `measurement.py` reads Git and filesystem metadata. `disposable.py` registers new files and checks the same eligibility rules for preview and removal. |
| `skills/shared/references/` | Owns reusable rules that named workflows load as needed. `contract-ownership.md` records the owner of each shared contract and its consumers. |
| `.codex-plugin/plugin.json`, `.mcp.json`, and `hooks/` | The plugin manifest exposes `skills/` and the local `delegate_to` MCP server. `hooks/hooks.json` registers runtime events and dispatches them to the corresponding local hook script. |
| `skills/delegate-to/scripts/` | The local MCP bridge controls job lifecycle, snapshots and Git grants. `agy_cli.py` starts the signed-in CLI in a fresh project and checks its model before submitting input over stdin. `engine.py` checkpoints responses and reports usage. `review_files.py` serves paged evidence from the immutable snapshot. Only `workspace.py` runs requested shell commands in the assigned macOS sandbox. |
| `setup`, `scripts/install-codex-plugin.sh`, and `scripts/install-claude-skills.sh` | `setup` chooses the host. The Codex installer registers and refreshes the plugin. Both installers discover public skill directories through `SKILL.md` and link them for their host. |
| `scripts/validate-skill-contracts.py` and `.github/workflows/validate.yml` | The Python command checks source metadata, references, and workflow contracts. CI runs it and exercises installer and setup behavior in isolated configurations. |

## Dependency rules

- Skills load shared rules and explicitly named workflow entry points. Shared references supply policy without needing host installation or plugin hook state.
- The [review protocol](../skills/shared/references/review/review-protocol.md#local-review-rules) resolves optional project criteria for Deliver and Review Chain from the reviewed worktree or its main checkout. The criteria stay local and add no execution authority.
- The manifest and installers expose the source skill tree. Public skill changes belong in that tree, with corresponding updates to the workflows and documentation that reference them.
- Deliver uses the installed [Repo Hygiene](../skills/repo-hygiene/SKILL.md) CLI for disposable scratch under the configured root and marks runs complete only after finalization. The local scheduler invokes the CLI separately. Installation creates no schedule or cleanup permission. State stays outside the scanned root.
- Carbon, Neon and Pro Analysis share the context selection rules for external plan review. Deliver uses the same single-turn plan review as Delegate To for Carbon and Neon. Only code review and implementation can request workspace operations.
- Runtime hooks and local MCP discovery are wired at the plugin boundary. Source contract validation and install checks can run independently of live workflow sessions.
- [X Search](../skills/x-search/SKILL.md) uses the optional hosted X MCP server in read-only mode. Each user configures the connection and credentials on their host and the spending limit in X. Installing the plugin alone makes no X requests.
- Delegate jobs use [Antigravity CLI headless mode](https://antigravity.google/docs/cli/headless/) on macOS. The bridge disables native tools, sends one prompt for a question or packet critique, and accepts a single structured workspace request or answer per turn for code jobs. Reviews receive the first diff pages automatically. Read operations use only snapshot files. Shells run offline with a separate home, no CLI credentials or Git metadata, and read-only snapshots or an explicitly assigned writable worktree. The parent owns Git actions. Antigravity manages authentication, conversation storage and quota. CLI turns do not establish a provider request count or cost.
- Workspace jobs finish with `FINAL_REPORT` followed by Markdown. Legacy JSON answers remain valid. Only assistant response deltas are checkpointed, never thinking events. A final response is saved before parsing and the interpreted answer before shutdown. Partial and unparsed evidence can be retrieved by job ID without resubmission. A recovered answer never grants execution authority. Results page long answers and link to a separate local tool log.
- A released review can outlive its MCP connection. Its existing supervisor retains deadline enforcement, cancellation through the private job directory and process cleanup. Unreleased jobs, questions and writable jobs still stop on owner disconnect. Idle alerts do not impose a deadline.

## Checks

- Run `python3 scripts/validate-skill-contracts.py` for changes to skill metadata, shared rules, and their consumers.
- Run `python3 -B -m unittest discover -s skills/deliver/tests` for approval, repair and finalization checks.
- Run `python3 -B -m unittest discover -s skills/repo-hygiene/tests -v` for discovery, daily comparisons and cleanup in temporary Git checkouts.
- Run `python3 -B -m unittest discover -s skills/delegate-to/tests -v` for local delegate lifecycle, routing, and Git scope checks. These tests use a scripted provider and disposable data.
- Exercise fresh and repeated installs in isolated host configurations when changing skill discovery or link handling. Check workflow behavior through the public skill entry point when changing its contract.
- Review changes to public skill entry points, shared ownership, and host wiring against this document and the [shared architecture guidance](../skills/shared/references/architecture/architecture-guidance.md).

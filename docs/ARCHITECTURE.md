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
| `skills/delegate-to/scripts/` | The local MCP server starts, tracks, and cancels delegate jobs. The job runner owns assignment and progress state. The OpenCode sandbox owns workspace access for agent jobs. For plan reviews the host builds a packet from selected snapshot files and line ranges, then sends it directly without launching an agent or a loopback server. The host relay owns the saved Surplus credential, verifies the configured inference route, and sets review effort and records available charges. |
| `setup`, `scripts/install-codex-plugin.sh`, and `scripts/install-claude-skills.sh` | `setup` chooses the host. The Codex installer registers and refreshes the plugin. Both installers discover public skill directories through `SKILL.md` and link them for their host. |
| `scripts/validate-skill-contracts.py` and `.github/workflows/validate.yml` | The Python command checks source metadata, references, and workflow contracts. CI runs it and exercises installer and setup behavior in isolated configurations. |

## Dependency rules

- Skills load shared rules and explicitly named workflow entry points. Shared references supply policy without needing host installation or plugin hook state.
- The [review protocol](../skills/shared/references/review/review-protocol.md#local-review-rules) resolves optional project criteria for Deliver and Review Chain from the reviewed worktree or its main checkout. The criteria stay local and add no execution authority.
- The manifest and installers expose the source skill tree. Public skill changes belong in that tree, with corresponding updates to the workflows and documentation that reference them.
- Deliver uses the installed [Repo Hygiene](../skills/repo-hygiene/SKILL.md) CLI for disposable scratch under the configured root and marks runs complete only after finalization. The local scheduler invokes the CLI separately. Installation creates no schedule or cleanup permission. State stays outside the scanned root.
- Carbon, Neon and Pro Analysis share the context selection rules for external plan review. Deliver uses the same single-request plan review as Delegate To for Carbon and Neon. Code reviews retain the OpenCode tool loop.
- Runtime hooks and local MCP discovery are wired at the plugin boundary. Source contract validation and install checks can run independently of live workflow sessions.
- [X Search](../skills/x-search/SKILL.md) uses the optional hosted X MCP server in read-only mode. Each user configures the connection and credentials on their host and the spending limit in X. Installing the plugin alone makes no X requests.
- Delegate jobs run on macOS with the OpenCode 2.4.6 CLI bundled with OpenCode Desktop. The OpenCode app can stay closed. The sandbox gives the model its assigned files, private temporary storage, and access to the job relay. Codex handles authorized Git actions after the worker stops.

## Checks

- Run `python3 scripts/validate-skill-contracts.py` for changes to skill metadata, shared rules, and their consumers.
- Run `python3 -B -m unittest discover -s skills/deliver/tests` for approval, repair and finalization checks.
- Run `python3 -B -m unittest discover -s skills/repo-hygiene/tests -v` for discovery, daily comparisons and cleanup in temporary Git checkouts.
- Run `python3 -B -m unittest discover -s skills/delegate-to/tests -v` for local delegate lifecycle, routing, and Git scope checks. These tests use a scripted provider and disposable data.
- Exercise fresh and repeated installs in isolated host configurations when changing skill discovery or link handling. Check workflow behavior through the public skill entry point when changing its contract.
- Review changes to public skill entry points, shared ownership, and host wiring against this document and the [shared architecture guidance](../skills/shared/references/architecture/architecture-guidance.md).

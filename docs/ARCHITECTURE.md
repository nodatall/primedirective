# Architecture

This document records the Prime Directive plugin's skill, packaging, and validation boundaries. Read it before changing those boundaries and update the affected parts with the change. The board in `apps/board/` and the workflow evaluation harnesses in `evals/` are separate surfaces.

## Module map

| Path | Responsibility and entry point |
| --- | --- |
| `skills/<skill>/` | Owns a workflow's activation, behavior, and completion rules in `SKILL.md`. Skill-specific references and scripts live beside that entry point. |
| `skills/shared/references/` | Owns reusable rules that named workflows load as needed. `contract-ownership.md` records the owner of each shared contract and its consumers. |
| `.codex-plugin/plugin.json` and `hooks/` | The plugin manifest points Codex to `skills/`. `hooks/hooks.json` registers runtime events and dispatches them to the corresponding local hook script. |
| `setup`, `scripts/install-codex-plugin.sh`, and `scripts/install-claude-skills.sh` | `setup` chooses the host. The Codex installer registers and refreshes the plugin. Both installers discover public skill directories through `SKILL.md` and link them for their host. |
| `scripts/validate-skill-contracts.py` and `.github/workflows/validate.yml` | The Python command checks source metadata, references, and workflow contracts. CI runs it and exercises installer and setup behavior in isolated configurations. |

## Dependency rules

- Skills load shared rules and explicitly named workflow entry points. Shared references supply policy without needing host installation or plugin hook state.
- The manifest and installers expose the source skill tree. Public skill changes belong in that tree, with corresponding updates to the workflows and documentation that reference them.
- Runtime hooks are wired at the plugin boundary. Source contract validation and install checks can run independently of live workflow sessions.

## Checks

- Run `python3 scripts/validate-skill-contracts.py` for changes to skill metadata, shared rules, and their consumers.
- Exercise fresh and repeated installs in isolated host configurations when changing skill discovery or link handling. Check workflow behavior through the public skill entry point when changing its contract.
- Review changes to public skill entry points, shared ownership, and host wiring against this document and the [shared architecture guidance](../skills/shared/references/architecture/architecture-guidance.md).

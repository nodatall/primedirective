# Repo hygiene implementation notes

## Local findings on December 15, 2026

The read-only survey found 32 direct Git checkouts under `/Volumes/Code` sharing 29 Git directories. The eight [saved project paths](/Volumes/Code/primedirective/repos) miss active projects. Group checkouts by Git's common directory. The 75 entries from `git worktree list --porcelain -z` include 21 under `~/.codex/worktrees`. A registration alone does not prove a path still exists or is safe to traverse.

`du -sk` measured about 57.53 GiB in the two agent scratch conventions. [AutoProphet](/Volumes/Code/autoprophet/AGENTS.md#L13) accounted for 39.85 GiB in `agents-scratch/`. [Sortinghat](/Volumes/Code/sortinghat/AGENTS.md#L11) had 9.10 GiB in `agent-scratch/`. [Uttr](/Volumes/Code/uttr/AGENTS.md#L11) used both spellings for 7.68 GiB combined. Prime Directive had 0.90 GiB. These are historical allocated sizes, including nested checkouts. Compare like scopes when checking a fresh scan.

- Sortinghat and Prime Directive each had a registered worktree inside ignored scratch. [Skill Review](/Volumes/Code/primedirective/skills/skill-review/SKILL.md#L65) can put worktrees there and [retains evidence](/Volumes/Code/primedirective/skills/skill-review/SKILL.md#L126) on inconclusive runs. Prime Directive tracks five files in `.playwright-cli/`. TrueCut uses `.local/scratch/` for notes.
- [Deliver](/Volumes/Code/primedirective/skills/deliver/SKILL.md#L42) already inventories paths. Its [no-artifacts mode](/Volumes/Code/primedirective/skills/deliver/references/no-artifacts.md#L7) and [finalization rules](/Volumes/Code/primedirective/skills/shared/references/execution/finalization-gate.md#L49) own that mode's cleanup. A paused run can resume. Leave review, archive and recovery evidence under the existing rules.

## Integration checks

Use the existing [CI checks](/Volumes/Code/primedirective/.github/workflows/validate.yml) as the starting point. Test the script with temporary repos, a separate local state directory and controlled dates. Include a replacement checkout at an approved path, linked worktrees both inside scratch and directly under the root, and missing or unreadable permissions. Exercise early opt-in, revocation and a file changed after preview.

Use the newest modification anywhere in a dependency tree for its age. A missed or partial day breaks a daily growth streak. Repeated scans on the same day do not extend the trial count or streak. Keep the last complete baseline for size comparisons.

The [architecture](/Volumes/Code/primedirective/docs/ARCHITECTURE.md) places scripts beside their skill. The [validator](/Volumes/Code/primedirective/scripts/validate-skill-contracts.py#L155) compares public commands to the README. The [Codex installer](/Volumes/Code/primedirective/scripts/install-codex-plugin.sh#L143) refreshes the plugin cache and links skills to the checkout. Verify that the scheduled command still resolves if the checkout changes branch. Stop with a clear error if the installed command is unavailable.

The local Codex project list includes `/Volumes/Code/primedirective`. No matching daily cleanup was found in the local automation definitions. Confirm the project and check for duplicates again at setup. Scheduled access to the mounted volume and local history still needs a live check. A manual scan proves only the command ran.

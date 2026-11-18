# Reduce token use across Prime Directive skills

Goal: Retire Create Architecture and Bootstrap Repo Rules, then reduce full-run token use across the 19 remaining Prime Directive skills without weakening their workflows.

Implementation notes: [implementation-notes-skill-efficiency-rollout.md](implementation-notes-skill-efficiency-rollout.md)

Keep the remaining skills' commands, flags, model routing, approval boundaries, and completion rules stable. Broader installer migration and the proposed changes to implementation authorization are separate work.

## Steps

### 1. Freeze the baseline

- [x] Save the unchanged 21-skill package as the baseline. Record what the retained skills and their workers read and where they repeat work. Freeze normal, failure or stop, and neighboring routing cases before editing. Keep a case out of tuning for each changed shared workflow.
- [ ] Verify the pilot's measurement method on a run without workers, a run with nested workers, and an interrupted run with a retry. Check that it counts work before and after the interruption and returns an inconclusive result when required usage is missing. Match settings, tools, and starting state in both arms. Record parent and worker input and output tokens, cached input, time, retries, and timeouts.

### 2. Retire the two unused skills

- [ ] Route architecture and first-time validation work through normal planning. Keep the shared architecture guidance and existing architecture checks. Update live callers and the active writing-skills plan so none require either retired command.
- [ ] Remove both skill packages, their catalog and README entries, and any bootstrap-only references with no remaining callers. Update the validator to keep checking the surviving architecture rules.
- [ ] Verify fresh and repeat installs. Confirm Prime Directive exposes only the 19 retained skills in Codex and Claude. Remove only stale links owned by this repo, preserving user-owned paths. Check the replacement paths for boundary changes and first-time validation, then freeze the retirement-only package as the new token baseline.

Treat each group in steps 3 and 4 as a batch. Apply the acceptance checks in step 5 before starting the next group.

### 3. Trim the main workflows

- [ ] Finish the Review Plan trim with extra checks for legacy routing and Deliver's `--fast` and `--no-artifacts` modes.
- [ ] Reduce repeated reading in Deliver, Review Chain, Repo Sweep, and Merge Review. Give each phase and reviewer only the instructions and evidence it uses, while preserving required review and closeout checks.
- [ ] Trim templates and optional references in Plan to Goal, Plan Refine, First Principles Mode, and Deep Research Prompt. Verify that each workflow still routes to the right next step and produces its required output.

### 4. Finish the remaining skills

- [ ] Trim repeated workflow instructions in Backend Optimizer, Page Speed Optimizer, and Test Suite Optimizer. Keep each skill's own evidence requirements and check both report-only and repair paths.
- [ ] Trim repeated instructions and worker briefs in Clarifier, Plain Language, and Orchestrator. Check that the results preserve meaning, respect the requested scope, and handle worker failures where applicable.
- [ ] Reuse existing Git checks when they replace repeated work in Commit and Push, Ship Branch, and Cleanup Merged Branches. Verify real stop and cleanup behavior in disposable repos.
- [ ] Trim Skill Review's required reading and verify savings on ordinary review. When the requested review already asks about efficiency, use its existing A/B report to record verified token usage after the blind quality verdict.

### 5. Verify and release each batch

- [ ] Compare each candidate before accepting it. Include prior accepted changes in both arms when they affect the path under test. Preserve routing, approval boundaries, required reviewer roles and independence, safety checks, rereviews, and completion records. Require equivalent or better output and review quality and verified full-run token savings. Retain the prior version when a regression or uncertain savings remain. Record the outcome for all 19 retained skills in the Skill Review records.
- [ ] Rerun affected shared paths and the reserved cases with the batch changes combined. Compare with the retirement-only baseline. Hold the batch if behavior regresses, total token use rises, or the result stays inconclusive. Run the skill contract validator and `git diff --check` for each passing batch.
- [ ] Refresh the Codex plugin with the verified package and confirm the 19 retained skills and their references resolve with all accepted changes together. Confirm Prime Directive still exposes neither retired skill.

Deliver implementation instruction:
When asked to implement this doc, load the `$deliver` skill, use this file as the approved execution plan, scan every checkbox, and continue through final review, archive movement, commit, and finalization before the final handoff.

# Workspace and Git arguments

## Review

Supply the canonical repository root as `workspace` and the full commit ID under review as `base`. Set `paths` to literal repo-relative tracked filenames. Use `["."]` only for an explicitly whole-tracked-tree assignment. Add individual non-ignored untracked files through `untracked`. A review of only untracked files can omit `paths`.

For a PR, get the PR repository, number, and exact head and target commit IDs from GitHub. Use the matching local repository. Fetch missing objects or the named PR ref without checking out or merging it, and verify the objects match the resolved IDs. Set `base` to the PR head and `compare` to its merge base with the target commit. Include the PR number, URL, title, and any relevant intent in the brief. For a branch diff, use the branch tip as `base` and its merge base with the comparison branch as `compare`. Leave local edits out of committed reviews unless requested.

For both committed review types, derive changed paths with `git diff --name-only --no-renames -z <compare> <base>` so deleted paths and both sides of renames are included. Inspect the selected change locally. Give the reviewer the changed paths plus selected callers, contracts, and tests relevant to the review, within the authorized scope. The bridge includes the first committed diff page in the initial prompt. Ask the reviewer to follow all remaining diff pages and inspect related files as needed. Report any excluded changes and why.

To review local code edits, set `working_copy: true` and use the current HEAD as `base`. The worker sees a read-only snapshot with scoped committed, staged, and working diffs under `.delegate-review/`. The `review_receipt` points to the host’s per-path digest record after the temporary snapshot is removed.

The bridge rejects empty requested diffs before sending a prompt. For each nonempty diff, `coverage.diff_pages_sent` counts distinct pages and `next_required_page` identifies gaps. `excluded_changes` counts committed changes outside the selection. Check exclusions against the authorized scope. Never widen a grant automatically. For file-only reviews, verify the relevant files were read. A search or file listing alone is insufficient.

## Plan review

The same single-turn path applies to reviews of skills, workflows and other documents. Set `plan_review: true` and substitute the document under review for the plan below. Include the entry point, relevant linked rules and any necessary supporting excerpts. Select each input once and give the reviewer a short brief with the scope, checks already run, and requested findings. Report omitted scope. Do not send a diff or start a coding agent for a text critique.

Read the latest plan and linked implementation notes locally. Use [the external review context rules](../../shared/references/analysis/external-review-context.md). Select evidence yourself. The model cannot fetch missing files. Keep previous reviewers' conclusions out of an independent review.

1. Put the goal, non-goals, hard constraints, verified observations and relevant test results in `brief`. Ask for the most important changes, simpler alternatives, concrete failure cases and acceptance tests. Distinguish reported symptoms from facts you could verify.
2. Use `mode: review` with `plan_review: true`. For a current repository plan use `workspace`, full HEAD as `base` and `working_copy: true`. Include the full plan and linked notes once. Put tracked whole files in `paths` and eligible new files in `untracked`. For an authorized ignored document or pasted plan, include its text in `brief`. For an entirely inline review omit the workspace and all Git and file fields.
3. For supporting code use `excerpts`, e.g. `[{"path":"src/queue.js","start":42,"end":68}]`. Each range is inclusive, one-based and from a tracked file. Check the lines locally. Multiple non-overlapping ranges may share a file. Omit excerpted files from `paths`. Never use `["."]` or `compare` for a plan. Exclude unrelated material, secrets, account data and generated output. Never silently trim the plan or switch to a tool-driven review.
4. The bridge includes the brief and selected text only. It reports `packet_bytes` and `packet_sha256` for this input and records whole-file hashes with any selected ranges in `review_receipt`. Compare the receipt and inline material to the current inputs before relying on the findings. Identify changes and uncovered questions. Treat external output as advice and verify it against local evidence.

## Implementation

Supply the canonical root of the assigned clean linked worktree, its full HEAD commit as `base` and its full branch ref as `ref` (for example, `refs/heads/fix-checkout`). The grant covers the whole worktree. Its index and tracked contents must match the base, and it must contain zero untracked or ignored files. Writable assignments with submodules are unsupported. Keep other work out of the assigned checkout until the job stops.

## Authorized commit and push

Include `git` at start only if the user authorized Codex to commit exact files. Set `git.paths` to those literal repo-relative filenames. This limits the commit, while the worker can still edit other files in its assigned worktree. For a separately authorized push, also set `git.push` with the named `remote`, its exact HTTPS push `url` or canonical absolute local bare repository path, the full destination branch `ref`, and `expected` (the assigned base for an existing branch, or JSON `null` for a new one). Publishing a new branch can transfer the base history along with the change.

Only the parent runs the installed skill’s `scripts/handoff.py`, after a `completed` result. Use the same job state directory as the bridge. Replace the placeholders with actual values:

```sh
python3 -B "$skill_dir/scripts/handoff.py" inspect "$job_id"
python3 -B "$skill_dir/scripts/handoff.py" commit "$job_id" --tree "$reviewed_tree" --message "$message"
```

Read the diff from `inspect`, reconcile it with the worktree and checks, and use its exact `tree` value for `commit`. Only with the recorded push grant, use the returned `revision`:

```sh
python3 -B "$skill_dir/scripts/handoff.py" push "$job_id" --revision "$revision"
```

After an interrupted commit, repeat the same `commit` command with the original job ID, tree and message. Recovery rejects conflicting branch or index changes and preserves them.

Report the actual revision, push outcome and any changes left in the worktree. If the helper rejects the handoff, report its reason and preserve the worktree.

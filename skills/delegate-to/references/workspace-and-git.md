# Workspace and Git arguments

## Review

Supply the canonical repository root as `workspace` and the full commit ID under review as `base`. Set `paths` to literal repo-relative tracked filenames. Use `["."]` only for an explicitly whole-tracked-tree assignment. Add individual non-ignored untracked files through `untracked`. A review of only untracked files can omit `paths`.

To review a branch diff, pass its comparison commit as `compare` (for a feature branch this is often its merge base with the target branch). To review local edits, set `working_copy: true` and use the current HEAD as `base`. The worker sees a read-only snapshot with scoped committed, staged and working diffs under `.delegate-review/`. Give repo-relative citations in the handback. The returned `review_receipt` points to the host’s per-path digest record after the temporary snapshot is removed.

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

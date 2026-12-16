# Daily repo hygiene

Goal: Check disk use across `/Volumes/Code` daily and remove only verified disposable files from finished agent runs.

Implementation notes: [implementation-notes-repo-hygiene.md](implementation-notes-repo-hygiene.md)

**Start in report-only mode.** After seven complete daily scans on distinct Pacific dates, show a one-time cleanup preview by project and category. Real cleanup stays off until you opt in. This delivery tests removal only in disposable test repos.

## Steps

### 1. Measure disk use

- [x] Add `$repo-hygiene` with a Python script that discovers Git checkouts directly under the configured root. Count each checkout once. List linked worktrees separately and leave those outside the root untouched.
- [x] Show each project's size, change since the last complete scan and largest items. Measure scratch, browser and test output, build caches and dependencies using file metadata. Flag dependencies whose newest change is at least 30 days old. Highlight backups, databases, research data and unknown files of at least 1 GiB.
- [x] Keep 30 days of summaries in local application data. If a volume is missing or a scan is incomplete, report the failure, preserve the last good comparison and skip cleanup.

### 2. Limit what cleanup can remove

- [x] For checkouts under the configured root, have Deliver use one scratch folder per run. Record each new disposable file, its checkout and its run in local application data. Mark the run complete only after successful finalization. Honor existing cleanup and preservation instructions.
- [x] Use the same rules for preview and removal. From completion, keep screenshots, traces and test logs for 3 days, other disposable scratch for 7 days and reproducible build caches for 14 days.
- [x] Let users enable or revoke cleanup locally by checkout and category. The daily script must read those permissions each time. Require seven complete scan days for that checkout before accepting opt-in. Default to preview whenever permission or history is uncertain.
- [x] Recheck the original checkout, its worktree list and each file immediately before removal. Require an unchanged, ignored file in its original run folder. Skip active or preserved files, tracked files, links, nested repos and anything uncertain. Report removals and skips.
- [x] Leave unregistered files, abandoned runs, project data, dependencies, branches and all linked worktrees for review only, even inside scratch. Never enroll old files retroactively.

### 3. Verify and start the daily check

- [x] Test retention, permission changes, interrupted runs and protected paths in temporary Git repos. Prove preview changes no project files and repeated cleanup removes nothing extra.
- [x] Document the skill and its architecture. Run the contract checks, relevant tests, diff check and Codex installer.
- [x] Compare the installed preview against independent disk measurements across `/Volumes/Code`, starting with AutoProphet and the other largest projects.
- [x] Schedule one local Codex check at 7 a.m. Pacific daily. Surface the trial summary, failures, new review items and projects that grow by at least 1 GiB in one comparison or grow three days in a row. Suppress unchanged findings.
- [x] Verify the saved schedule and a report-only run in the automation's environment. Confirm it can load the installed script, read the volume and save history. If immediate execution is unavailable, mark that check pending for the first scheduled run.

Deliver implementation instruction:
Load `$deliver` and check pending decisions and required reviews. Once implementation is authorized for this revision, complete every checkbox, final review, local commits and finalization using the selected archive or cleanup mode.

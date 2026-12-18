"""Read-only Git discovery, allocated sizes and Pacific daily comparisons."""

from collections import Counter
from datetime import timedelta
import hashlib
import heapq
import os
from pathlib import Path
import stat
import subprocess


GIB = 1024**3
SCRATCH = ("agent-scratch", "agents-scratch")
VOLUME_METADATA = {".fseventsd", ".Spotlight-V100", ".DocumentRevisions-V100",
                   ".TemporaryItems", ".Trashes"}
DEPENDENCIES = {"node_modules", "vendor", ".venv", "venv", "site-packages", ".pnpm-store"}
DIRECTORIES = {
    **dict.fromkeys(SCRATCH, "scratch"),
    **dict.fromkeys(DEPENDENCIES, "dependencies"),
    **dict.fromkeys((".playwright-cli", ".playwright-mcp", ".playwright", "playwright-report", "test-results",
                     "coverage", "browser-output", ".pytest_cache"), "browser-test"),
    **dict.fromkeys((".next", ".turbo", "build", "dist", "target", ".cache",
                     ".gradle", "deriveddata", "__pycache__"), "build-cache"),
    "backup": "backup", "backups": "backup", "research": "research",
    "datasets": "research", "strategy-research": "research", ".git": "git",
}
REVIEW_TYPES = {
    ".bak": "backup", ".backup": "backup", ".dump": "backup", ".sql": "backup",
    ".db": "database", ".db-wal": "database", ".sqlite": "database",
    ".sqlite3": "database", ".duckdb": "database", ".parquet": "research",
    ".csv": "research", ".jsonl": "research", ".arrow": "research",
}
OPEN_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def git(path, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", path, *args],
        capture_output=True, env=env, timeout=30,
    )
    if result.returncode:
        raise ValueError(f"{path}: git {args[0]} failed")
    return os.fsdecode(result.stdout)


def directory_id(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"expected ordinary directory: {path}")
    return [info.st_dev, info.st_ino, getattr(info, "st_birthtime_ns", None)]


def checkout(path):
    mode = (path / ".git").lstat().st_mode
    if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
        raise ValueError(f"invalid Git marker: {path}")
    top, common, git_dir = git(
        path, "rev-parse", "--path-format=absolute", "--show-toplevel",
        "--git-common-dir", "--absolute-git-dir",
    ).splitlines()
    if top != str(path):
        raise ValueError(f"unexpected checkout root: {path}")
    identity = [top, directory_id(path), common, directory_id(Path(common)),
                git_dir, directory_id(Path(git_dir))]
    key = hashlib.sha256(repr(identity).encode("utf-8", "surrogateescape")).hexdigest()
    worktrees = [item[9:] for item in git(path, "worktree", "list", "--porcelain", "-z")
                 .split("\0") if item.startswith("worktree ")]
    if top not in worktrees:
        raise ValueError(f"checkout missing from worktree list: {path}")
    return dict(path=top, id=key, common=common, linked=git_dir != common, worktrees=worktrees)


def discover(root):
    projects = []
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.name in VOLUME_METADATA or not entry.is_dir(follow_symlinks=False):
                continue
            path = Path(entry.path)
            try:
                (path / ".git").lstat()
            except FileNotFoundError:
                continue
            projects.append(checkout(path))
    if not projects:
        raise ValueError(f"no checkouts found under {root}")
    return sorted(projects, key=lambda p: p["path"])


def measure(project, now):
    sizes = Counter()
    seen = set()
    largest = {"items": [], "scratch_items": [], "files": []}
    review = {}
    stale = []
    device = os.lstat(project["path"]).st_dev

    def add(group, path, size):
        heap = largest[group]
        if len(heap) < 10:
            heapq.heappush(heap, (size, path))
        elif size > heap[0][0]:
            heapq.heapreplace(heap, (size, path))

    def walk(parent, name, relative, category):
        fd = os.open(name, OPEN_DIR, dir_fd=parent)
        try:
            info = os.fstat(fd)
            if info.st_dev != device:
                raise ValueError(f"unexpected mount at {relative}")
            newest = info.st_mtime
            total = info.st_blocks * 512
            sizes[category] += total
            with os.scandir(fd) as entries:
                for entry in entries:
                    child = entry.name
                    path = f"{relative}/{child}" if relative else child
                    meta = entry.stat(follow_symlinks=False)
                    newest = max(newest, meta.st_mtime)
                    if stat.S_ISDIR(meta.st_mode):
                        kind = category
                        if kind not in ("dependencies", "git"):
                            kind = DIRECTORIES.get(child.lower(), category)
                            if path == ".local/scratch":
                                kind = "scratch"
                        size, modified = walk(fd, child, path, kind)
                        newest = max(newest, modified)
                        if kind == "dependencies" and category != kind and now - modified >= 30 * 86400:
                            stale.append((size, path))
                    else:
                        if meta.st_nlink > 1:
                            key = (meta.st_dev, meta.st_ino)
                            if key in seen:
                                continue
                            seen.add(key)
                        size = meta.st_blocks * 512
                        kind = category
                        if stat.S_ISREG(meta.st_mode):
                            add("files", path, size)
                            if category not in ("dependencies", "git"):
                                kind = REVIEW_TYPES.get(os.path.splitext(child)[1].lower(), category)
                                if meta.st_size >= GIB or size >= GIB:
                                    review[path] = kind if kind in ("backup", "database", "research") else "large-file"
                        sizes[kind] += size
                    if not relative:
                        add("items", path, size)
                    if relative in SCRATCH or relative == ".local/scratch":
                        add("scratch_items", path, size)
                    total += size
            return total, newest
        finally:
            os.close(fd)

    size, _ = walk(None, project["path"], "", "other")
    project.update(bytes=size, categories=dict(sizes), review=review,
                   stale_dependencies={path: size for size, path in sorted(stale, reverse=True)})
    for group, heap in largest.items():
        project[group] = {path: amount for amount, path in sorted(heap, reverse=True)}


def scan(root, now):
    inventory = discover(root)
    projects = [project.copy() for project in inventory]
    for project in projects:
        try:
            measure(project, now)
        except OSError as error:
            raise ValueError(f"{project['path']}: {error}") from error
    if discover(root) != inventory:
        raise ValueError("checkout or worktree list changed during scan")
    return sorted(projects, key=lambda p: -p["bytes"])


def compare(projects, history, today, daily):
    """Daily runs replace today's row. A failed attempt breaks the streak, not the baseline."""
    day = today.isoformat()
    rows = history["days"]
    previous = rows[max(rows)] if rows else {}
    yesterday = (today - timedelta(days=1)).isoformat()
    summary = {}
    alerts = []
    for project in projects:
        key = project["id"]
        before = previous.get(key, {})
        delta = project["bytes"] - before["bytes"] if before else None
        prior = rows.get(yesterday, {}).get(key)
        streak = 0
        if prior and project["bytes"] > prior["bytes"] and history.get("failed", "") < yesterday:
            streak = prior["streak"] + 1
            if day in rows:
                streak = min(streak, before.get("streak", 0))
        findings = dict(project["review"])
        findings.update(dict.fromkeys(project["stale_dependencies"], "stale-dependency"))
        new = [path for path, kind in findings.items() if before.get("review", {}).get(path) != kind]
        reasons = []
        if new:
            reasons.append("new-review")
        if delta is not None and delta >= GIB:
            reasons.append("growth")
        if streak >= 3 and (before.get("streak", 0) < 3 or day not in rows):
            reasons.append("growth-streak")
        days = sum(key in row for row in rows.values()) + int(daily and key not in rows.get(day, {}))
        project.update(delta_bytes=delta, growth_days=streak, scan_days=days)
        if reasons:
            alerts.append(dict(path=project["path"], reasons=reasons, delta_bytes=delta,
                               growth_days=streak, new_count=len(new), examples=sorted(new)[:5]))
        summary[key] = dict(bytes=project["bytes"], streak=streak, review=findings)
    if daily:
        rows[day] = summary
        history.pop("failed", None)
        if len(rows) >= 7 and not history.get("trial_shown"):
            alerts.insert(0, {"reasons": ["trial-preview"]})
            history["trial_shown"] = True
    return alerts

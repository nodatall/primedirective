"""Deliver owns fresh reservations. Cleanup only consumes completed, sealed reservations."""

from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat
import subprocess
import uuid

from measurement import OPEN_DIR, SCRATCH, checkout, directory_id, git


DAYS = {"screenshot": 3, "trace": 3, "test-log": 3, "scratch": 7, "build-cache": 14}
EXTENSIONS = {
    "screenshot": ("png", "jpg", "jpeg", "webp"),
    "trace": ("trace", "zip"),
    "test-log": ("log", "txt"),
    "scratch": ("tmp", "txt", "log"),
    "build-cache": ("cache", "o", "pyc", "tsbuildinfo"),
}
PROTECTED = re.compile(
    "backup|database|sqlite|research|dataset|password|secret|credential|token|"
    "archive|recovery|evidence|cookie|session|private|keychain|dependency|node_modules|"
    r"(^|[_-])(db|data|key|auth|credentials|env|config|bak|dump|ssh|cert)([_-]|\.)", re.I
)


def original(root, path):
    path = root / path
    if path.parent != root or path.name in ("", "..") or path.resolve(strict=True) != path:
        raise ValueError("expected a direct checkout")
    project = checkout(path)
    if project["linked"] or project["common"] != str(path / ".git"):
        raise ValueError("only an ordinary main checkout supports disposable files")
    return project


def ignored(path, relative):
    if not git(path, "check-ignore", "--", relative):
        raise ValueError("not ignored")


def ordinary_folder(path):
    identity = directory_id(path)
    for marker in (".git", "HEAD"):
        try:
            (path / marker).lstat()
        except FileNotFoundError:
            continue
        raise ValueError("possible nested Git repository")
    return identity


def begin(root, project_path, scratch):
    project = original(root, project_path)
    path = Path(project["path"])
    token = uuid.uuid4().hex
    directory = path / scratch / ("deliver-" + token)
    ignored(path, directory.relative_to(path).as_posix() + "/")
    directory.parent.mkdir(mode=0o700, exist_ok=True)
    parent_id = ordinary_folder(directory.parent)
    directory.mkdir(mode=0o700)
    run = dict(path=str(path), checkout=project["id"], scratch=scratch, parent_id=parent_id,
               folder_id=directory_id(directory), status="active", files={})
    return token, run, directory


def check_name(name, category):
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}\.[a-z0-9]+", name)
            or PROTECTED.search(name) or name.split(".")[-1] not in EXTENSIONS[category]):
        raise ValueError("expected a disposable basename and supported extension for the category")


@contextmanager
def folder(root, token, run, name):
    """Bind file operations to the verified run directory, never to an inventory path."""
    if not re.fullmatch("[a-f0-9]{32}", token) or run["scratch"] not in SCRATCH:
        raise ValueError("invalid run")
    project = original(root, Path(run["path"]))
    if project["id"] != run["checkout"]:
        raise ValueError("checkout replaced")
    path = Path(project["path"])
    directory = path / run["scratch"] / ("deliver-" + token)
    if any(directory.is_relative_to(other) for other in project["worktrees"] if other != str(path)):
        raise ValueError("inside a linked worktree")
    if ordinary_folder(directory.parent) != run["parent_id"] or ordinary_folder(directory) != run["folder_id"]:
        raise ValueError("scratch directory replaced")
    relative = (directory / name).relative_to(path).as_posix()
    if git(path, "ls-files", "--cached", "-z", "--", ":(icase,literal)" + relative):
        raise ValueError("tracked file")
    ignored(path, relative)
    fd = os.open(directory, OPEN_DIR)
    try:
        info = os.fstat(fd)
        if [info.st_dev, info.st_ino] != run["folder_id"][:2]:
            raise ValueError("directory changed")
        yield fd, directory / name
    finally:
        os.close(fd)


def fingerprint(fd, name):
    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("expected a single regular file")
    return [info.st_dev, info.st_ino, getattr(info, "st_birthtime_ns", None),
            info.st_ctime_ns, info.st_mtime_ns, info.st_size, info.st_blocks * 512]


def update(args, runs, now):
    if args.command == "begin":
        token, run, directory = begin(args.root, args.checkout, args.scratch)
        runs[token] = run
        return dict(run=token, directory=str(directory))
    run = runs[args.run]
    if args.command == "preserve":
        run["status"] = "preserved"
    elif run["status"] != "active":
        raise ValueError("run closed")
    elif args.command == "complete":
        run.update(status="complete", completed=now)
    else:
        name = args.name
        files = run["files"]
        if args.command == "reserve":
            if name in files:
                raise ValueError("already reserved")
            check_name(name, args.category)
            with folder(args.root, args.run, run, name) as (fd, path):
                os.close(os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=fd))
                files[name] = dict(category=args.category, reserved=fingerprint(fd, name)[:3])
        else:
            item = files[name]
            check_name(name, item["category"])
            with folder(args.root, args.run, run, name) as (fd, path):
                identity = fingerprint(fd, name)
                if "sealed" in item or identity[:3] != item["reserved"]:
                    raise ValueError("file already recorded or replaced")
                item["sealed"] = identity
        return dict(path=str(path))
    return dict(run=args.run, status=run["status"])


def decide(root, token, run, name, item, now, projects, permissions, apply):
    if run["status"] != "complete":
        return "preserved" if run["status"] == "preserved" else "unfinished"
    if "sealed" not in item:
        return "unrecorded"
    category = item["category"]
    check_name(name, category)
    if type(run["completed"]) not in (int, float) or not 0 < run["completed"] <= now:
        return "invalid completion time"
    if now - run["completed"] < DAYS[category] * 86400:
        return "retained"
    project = projects.get(run["checkout"])
    if project is None:
        return "checkout missing or replaced"
    with folder(root, token, run, name) as (fd, _):
        identity = fingerprint(fd, name)
        if identity != item["sealed"] or identity[:3] != item["reserved"]:
            return "changed"
        if not apply or project["scan_days"] < 7 or category not in permissions.get(run["checkout"], []):
            return "preview"
        os.unlink(name, dir_fd=fd)
        return "removed"


def cleanup(root, runs, projects, permissions, now, apply, previous_skips):
    by_id = {project["id"]: project for project in projects}
    groups = {}
    skips = {}
    alerts = {}
    for token, run in runs.items():
        for name, item in list(run["files"].items()):
            try:
                status = decide(root, token, run, name, item, now, by_id, permissions, apply)
            except (ValueError, OSError, subprocess.TimeoutExpired) as error:
                status = f"skipped: {error}"
            key = run["path"], item["category"], status
            group = groups.setdefault(key, dict(path=run["path"], category=item["category"],
                                                status=status, count=0, bytes=0, examples=[]))
            group["count"] += 1
            group["bytes"] += item["sealed"][-1] if "sealed" in item else 0
            relative = f"{run['scratch']}/deliver-{token}/{name}"
            if len(group["examples"]) < 5:
                group["examples"].append(relative)
            if status == "removed":
                del run["files"][name]
            elif status not in ("retained", "preview", "preserved", "unfinished", "unrecorded"):
                identity = f"{token}/{name}"
                skips[identity] = status
                if previous_skips.get(identity) != status:
                    alert = alerts.setdefault(key, dict(path=run["path"], category=item["category"],
                                                        reasons=["new-skip"], status=status, new_count=0, examples=[]))
                    alert["new_count"] += 1
                    if len(alert["examples"]) < 5:
                        alert["examples"].append(relative)
    return list(groups.values()), skips, list(alerts.values())

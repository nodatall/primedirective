#!/usr/bin/env python3
"""Local report and daily check for direct Git checkouts."""

import argparse
from datetime import date, datetime
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

from disposable import DAYS, cleanup, original, update
from measurement import OPEN_DIR, SCRATCH, compare, scan


DEFAULT_STATE = Path.home() / "Library/Application Support/Prime Directive/Repo Hygiene"
PACIFIC = ZoneInfo("America/Los_Angeles")


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("ambiguous state with duplicate keys")
    return data


def load(path, default):
    try:
        with open(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "r", encoding="utf-8") as source:
            info = os.fstat(source.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                    or info.st_mode & 0o022 or not info.st_mode & 0o400):
                raise ValueError(f"unsafe state file: {path}")
            return json.load(source, object_pairs_hook=unique_keys)
    except FileNotFoundError:
        return default


def save(path, data):
    target = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False)
    try:
        with target:
            json.dump(data, target)
            target.flush()
            os.fsync(target.fileno())
        os.replace(target.name, path)
    except Exception:
        Path(target.name).unlink(missing_ok=True)
        raise


def read_history(args, path, today):
    history = load(path, {"days": {}, "root": str(args.root)})
    if history["root"] != str(args.root):
        raise ValueError("use a separate state directory for each root")
    for day, row in list(history["days"].items()):
        age = (today - date.fromisoformat(day)).days
        if age < 0 or date.fromisoformat(day).isoformat() != day:
            raise ValueError("invalid daily history")
        if age >= 30:
            del history["days"][day]
            continue
        for key, item in row.items():
            if (not re.fullmatch("[a-f0-9]{64}", key) or type(item["bytes"]) is not int
                    or type(item["streak"]) is not int or not isinstance(item["review"], dict)):
                raise ValueError("invalid checkout history")
    return history


def read_permissions(path):
    permissions = load(path, {})
    if not isinstance(permissions, dict):
        raise ValueError("invalid permissions")
    for key, categories in permissions.items():
        if (not re.fullmatch("[a-f0-9]{64}", key) or not isinstance(categories, list)
                or any(not isinstance(c, str) or c not in DAYS for c in categories)):
            raise ValueError("invalid checkout permission")
    return permissions


def change_permission(args, today):
    if args.command == "revoke" and args.by_id:
        key = args.checkout
    else:
        key = original(args.root, args.checkout)["id"]
    path = args.state_dir / "permissions.json"
    permissions = read_permissions(path)
    enabled = set(permissions.get(key, []))
    if args.command == "opt-in":
        history = read_history(args, args.state_dir / "history.json", today)
        if sum(key in row for row in history["days"].values()) < 7:
            raise ValueError("requires seven complete Pacific scan dates for this checkout")
        enabled.add(args.category)
    else:
        if args.category not in enabled:
            raise ValueError(f"no matching grant for {key}, check preview unresolved_permissions")
        enabled.remove(args.category)
    if enabled:
        permissions[key] = sorted(enabled)
    else:
        del permissions[key]
    save(path, permissions)
    return dict(checkout=key, enabled=sorted(enabled))


def report(args, now):
    today = datetime.fromtimestamp(now, PACIFIC).date()
    daily = args.command == "daily"
    path = args.state_dir / "history.json"
    history = read_history(args, path, today)
    previous_skips = history.get("skips", {}) if history["days"] else {}
    if not isinstance(previous_skips, dict):
        raise ValueError("invalid cleanup skip history")
    inventory = args.state_dir / "runs.json"
    runs = load(inventory, {})
    try:
        projects = scan(args.root, now)
    except (OSError, ValueError, subprocess.TimeoutExpired, RecursionError):
        if daily:
            history["failed"] = today.isoformat()
            save(path, history)
        raise
    alerts = compare(projects, history, today, daily)
    try:
        permissions = read_permissions(args.state_dir / "permissions.json")
    except (OSError, ValueError) as error:
        alerts.insert(0, dict(reasons=["permissions-unreadable"], error=str(error)))
        permissions = {}
    current = {project["id"] for project in projects}
    unresolved = {key: cats for key, cats in permissions.items() if cats and key not in current}
    apply = daily and not args.report_only and any(permissions.values())
    if apply:
        # Exercise every inventory record before allowing the first unlink.
        # The live pass still rechecks each file immediately before removal.
        cleanup(args.root, runs, projects, permissions, now, False, previous_skips)
        save(path, history)
    groups, skips, new_skips = cleanup(args.root, runs, projects, permissions, now, apply, previous_skips)
    alerts.extend(new_skips)
    result = dict(date=today.isoformat(), complete=True, projects=projects, unresolved_permissions=unresolved,
                  alerts=alerts[:50], alert_count=len(alerts), cleanup=groups)
    try:
        if any(group["status"] == "removed" for group in groups):
            destination = inventory
            save(destination, runs)
        if daily and (not apply or history.get("skips", {}) != skips):
            history["skips"] = skips
            destination = path
            save(destination, history)
    except (OSError, TypeError, ValueError, RecursionError) as error:
        result.update(complete=False, error=f"could not save {destination.name}: {error}")
    return result


def run(argv=None, now=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("/Volumes/Code"))
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("preview")
    commands.add_parser("daily").add_argument("--report-only", action="store_true")
    for command in ("opt-in", "revoke"):
        permission = commands.add_parser(command)
        if command == "revoke":
            permission.add_argument("--id", dest="by_id", action="store_true",
                                    help="match an existing grant by full checkout ID instead of path")
        permission.add_argument("checkout")
        permission.add_argument("category", choices=DAYS)
    begin = commands.add_parser("begin")
    begin.add_argument("checkout", type=Path)
    begin.add_argument("--scratch", choices=SCRATCH, default=SCRATCH[0])
    for command in ("reserve", "record", "preserve", "complete"):
        producer = commands.add_parser(command)
        producer.add_argument("run")
        if command == "reserve":
            producer.add_argument("category", choices=DAYS)
        if command in ("record", "reserve"):
            producer.add_argument("name")
    args = parser.parse_args(argv)
    now = time.time() if now is None else now
    args.root = args.root.absolute()
    args.state_dir = args.state_dir.absolute()
    if args.root.is_symlink() or args.state_dir.resolve().is_relative_to(args.root.resolve()):
        raise ValueError("use an ordinary checkout root and store local state outside it")
    args.root = args.root.resolve()
    if args.command == "preview":
        return report(args, now)
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(args.state_dir, OPEN_DIR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.command == "daily":
            return report(args, now)
        if args.command in ("opt-in", "revoke"):
            return change_permission(args, datetime.fromtimestamp(now, PACIFIC).date())
        inventory = args.state_dir / "runs.json"
        runs = load(inventory, {})
        result = update(args, runs, now)
        save(inventory, runs)
        return result
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        result = run()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError,
            subprocess.TimeoutExpired) as error:
        result = dict(complete=False, error=str(error))
    print(json.dumps(result))
    if result.get("complete") is False:
        sys.exit(1)

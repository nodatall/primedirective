"""Exercise the CLI boundary against isolated Git checkouts with a controlled clock."""

from contextlib import redirect_stdout
from datetime import datetime
import errno
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from measurement import GIB, VOLUME_METADATA, compare
from repo_hygiene import PACIFIC, run


DAY = 86400
START = datetime(2026, 1, 5, 12, tzinfo=PACIFIC).timestamp()


def git(path, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.run(["git", "-C", path, "-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                   capture_output=True, check=True, env=env)


def init(path):
    path.mkdir(parents=True)
    git(path, "init", "-q")
    (path / ".gitignore").write_text("/agent-scratch/\n/agents-scratch/\n")
    git(path, "add", ".gitignore")
    git(path, "commit", "-qm", "fixture")
    return path


def snapshot(path):
    return {p.relative_to(path): (p.stat().st_size, p.stat().st_mtime_ns) for p in path.rglob("*")}


class Hygiene(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "Code"
        self.state = self.base / "local"
        self.project = init(self.root / "sample")
        self.day = 0

    def cli(self, *args):
        argv = ["--state-dir", self.state, "--root", self.root, *args]
        return run(list(map(str, argv)), now=START + self.day * DAY)

    def daily(self, day):
        self.day = day
        return self.cli("daily")

    def trial(self):
        for day in range(7):
            report = self.daily(day)
        return report

    def reserve(self, token, category="scratch", name="sample.tmp"):
        path = Path(self.cli("reserve", token, category, name)["path"])
        path.write_text("generated")
        self.cli("record", token, name)
        return path

    def finished(self):
        token = self.cli("begin", self.project)["run"]
        file = self.reserve(token)
        self.cli("complete", token)
        return file

    def fail_daily_save(self, filename, occurrence, *args):
        script = Path(__file__).resolve().parents[1] / "scripts/repo_hygiene.py"
        argv = [str(script), "--state-dir", str(self.state), "--root", str(self.root), "daily", *args]
        replace = os.replace
        output = io.StringIO()

        def full(source, target):
            nonlocal occurrence
            if target == self.state / filename:
                occurrence -= 1
                if not occurrence:
                    raise OSError(errno.ENOSPC, "disk full")
            replace(source, target)

        with patch.object(sys, "argv", argv), patch("time.time", return_value=START + self.day * DAY), \
                patch("os.replace", side_effect=full), redirect_stdout(output), self.assertRaises(SystemExit) as exit:
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(exit.exception.code, 1)
        result = json.loads(output.getvalue())
        self.assertFalse(result["complete"])
        self.assertIn("disk full", result["error"])
        return result

    def test_report_only_failed_save_keeps_trial_and_skips_for_retry(self):
        changed = self.finished()
        for day in range(6):
            self.daily(day)
        self.day = 7
        changed.write_text("edited")
        before = snapshot(self.state)
        self.fail_daily_save("history.json", 1, "--report-only")
        self.assertEqual(snapshot(self.state), before)
        with patch("os.replace", wraps=os.replace) as replace:
            retry = self.cli("daily", "--report-only")
        self.assertEqual(replace.call_count, 1)
        self.assertEqual([a["reasons"] for a in retry["alerts"]], [["trial-preview"], ["new-skip"]])

    def test_daily_save_failure_preserves_actual_results(self):
        for filename, occurrence in (("runs.json", 1), ("history.json", 2)):
            with self.subTest(filename=filename):
                self.root = self.base / filename / "Code"
                self.state = self.base / filename / "state"
                self.project = init(self.root / "sample")
                self.day = 0
                removed = self.finished()
                changed = self.finished()
                self.trial()
                self.cli("opt-in", self.project, "scratch")
                self.day = 8
                changed.write_text("edited")
                self.fail_daily_save("history.json", 1)
                self.assertTrue(removed.exists())
                failed = self.fail_daily_save(filename, occurrence)
                self.assertFalse(removed.exists())
                self.assertTrue(changed.exists())
                self.assertIn(filename, failed["error"])
                self.assertEqual([g["status"] for g in failed["cleanup"]], ["removed", "changed"])
                self.assertEqual(failed["alerts"][0]["reasons"], ["new-skip"])

    def test_malformed_later_record_blocks_earlier_removal(self):
        file = self.finished()
        self.trial()
        self.cli("opt-in", self.project, "scratch")
        path = self.state / "runs.json"
        runs = json.loads(path.read_text())
        runs["a" * 32] = {}
        path.write_text(json.dumps(runs))
        with self.assertRaises((ValueError, KeyError)):
            self.daily(8)
        self.assertTrue(file.exists())

    def test_fixture_ignores_git_environment_pointing_elsewhere(self):
        (self.project / ".gitignore").write_text("pending unrelated edit\n")
        before = snapshot(self.project)
        with patch.dict(os.environ, GIT_DIR=str(self.project / ".git"), GIT_WORK_TREE=str(self.project)):
            other = init(self.root / "other")
        self.assertEqual(snapshot(self.project), before)
        self.assertTrue((other / ".git/HEAD").exists())

    def test_revoke_absent_checkout_by_exact_grant_id(self):
        file = self.finished()
        self.trial()
        key = self.cli("opt-in", self.project, "scratch")["checkout"]
        self.cli("opt-in", self.project, "trace")
        self.project.rename(self.base / "away")
        init(self.project)
        with self.assertRaises(ValueError):
            self.cli("revoke", self.project, "scratch")
        self.assertEqual(self.cli("preview")["unresolved_permissions"], {key: ["scratch", "trace"]})
        with self.assertRaises(ValueError):
            self.cli("revoke", "--id", key[:12], "scratch")
        self.assertEqual(self.cli("revoke", "--id", key, "scratch")["enabled"], ["trace"])
        self.cli("revoke", "--id", key, "trace")
        self.assertEqual(json.loads((self.state / "permissions.json").read_text()), {})
        self.project.rename(self.base / "replacement")
        (self.base / "away").rename(self.project)
        self.daily(8)
        self.assertTrue(file.exists())

    def test_new_skips_compare_files_and_reasons_across_reports(self):
        first = self.finished()
        second = self.finished()
        self.finished()
        self.trial()
        self.day = 8
        first.write_text("changed")
        before = snapshot(self.state)
        preview = self.cli("preview")
        self.assertEqual(snapshot(self.state), before)
        alerts = self.cli("daily", "--report-only")["alerts"]
        self.assertEqual(alerts, preview["alerts"])
        self.assertEqual([a["reasons"] for a in alerts], [["new-skip"]])
        self.assertFalse(self.daily(9)["alerts"])
        second.write_text("changed too")
        self.assertEqual(self.daily(10)["alerts"][0]["examples"], [str(second.relative_to(self.project))])
        ignore = self.project / ".gitignore"
        original = ignore.read_text()
        ignore.write_text("")
        self.assertEqual(self.daily(11)["alerts"][0]["new_count"], 3)
        self.assertFalse(self.daily(12)["alerts"])
        ignore.write_text(original)
        self.assertEqual(self.daily(13)["alerts"][0]["status"], "changed")
        ignore.write_text("")
        self.assertEqual(self.daily(14)["alerts"][0]["new_count"], 3)

    def test_discovery_separates_worktrees_and_does_not_follow_links(self):
        hidden = init(self.root / ".hidden")
        for name in VOLUME_METADATA:
            (self.root / name / ".git").mkdir(parents=True)
        (self.root / "alias").symlink_to(self.project)
        nested = self.project / "agent-scratch/nested"
        direct = self.root / "direct"
        outside = self.base / "external"
        for checkout in (direct, nested, outside):
            git(self.project, "worktree", "add", "--detach", "-q", checkout)
        (self.project / "link").symlink_to(outside)
        (outside / "hidden.db").touch()
        os.truncate(outside / "hidden.db", GIB)
        result = self.cli("preview")
        self.assertFalse(self.state.exists())
        projects = {Path(p["path"]): p for p in result["projects"]}
        self.assertEqual(set(projects), {self.project, hidden, direct})
        main = projects[self.project]
        self.assertEqual(set(map(Path, main["worktrees"])), {self.project, nested, direct, outside})
        self.assertTrue(projects[direct]["linked"])
        self.assertEqual(main["common"], projects[direct]["common"])
        self.assertNotEqual(main["id"], projects[direct]["id"])
        self.assertEqual(main["review"], {})
        self.assertIn("agent-scratch/nested", main["scratch_items"])
        with self.assertRaises(ValueError):
            self.cli("begin", direct)

    def test_metadata_age_large_items_and_new_alerts(self):
        repo = self.project
        deps = repo / "node_modules"
        (deps / "lib").mkdir(parents=True)
        nested = deps / "lib/index.js"
        nested.write_text("changed")
        (repo / ".playwright-mcp").mkdir()
        (repo / ".playwright-mcp/example.log").write_text("test")
        for path in (deps, nested.parent, nested):
            os.utime(path, (START - 30 * DAY,) * 2)
        for suffix in ("db", "bak", "parquet", "unknown"):
            file = repo / f"data.{suffix}"
            file.touch()
            os.truncate(file, GIB)
        report = self.daily(0)
        project = report["projects"][0]
        self.assertEqual(sum(project["categories"].values()), project["bytes"])
        self.assertGreater(project["categories"]["browser-test"], 0)
        self.assertEqual(set(project["review"].values()), {"database", "backup", "research", "large-file"})
        self.assertIn("node_modules", project["stale_dependencies"])
        self.assertEqual(report["alerts"][0]["new_count"], 5)
        self.assertFalse(self.daily(0)["alerts"])
        os.utime(nested, (START,) * 2)
        self.assertFalse(self.daily(1)["projects"][0]["stale_dependencies"])

    def test_growth_distinct_dates_missed_days_and_rolling_history(self):
        file = self.project / "growing"
        for day, alert in ((0, False), (1, False), (1, False), (2, False),
                           (3, True), (3, False), (5, False)):
            file.write_bytes(os.urandom(16384 * (day + 1)))
            report = self.daily(day)
            self.assertEqual(report["projects"][0]["growth_days"], day if day < 5 else 0)
            self.assertEqual(bool(report["alerts"]), alert)
        self.daily(30)
        self.assertEqual(len(json.loads((self.state / "history.json").read_text())["days"]), 5)
        project = dict(id="id", path="repo", bytes=GIB + 8, review={}, stale_dependencies={})
        history = {"days": {"2026-01-04": {"id": dict(bytes=8, streak=0)}}}
        self.assertEqual(compare([project], history, datetime.fromtimestamp(START, PACIFIC).date(), True)
                         [0]["reasons"], ["growth"])

    def test_trial_is_per_checkout_and_permission_is_revocable(self):
        file = self.finished()
        for day in (0, 1, 2, 3, 4, 5, 5):
            self.daily(day)
        with self.assertRaises(ValueError):
            self.cli("opt-in", self.project, "scratch")
        late = init(self.root / "late")
        self.assertEqual(self.daily(6)["alerts"][0]["reasons"], ["trial-preview"])
        self.assertFalse(self.daily(6)["alerts"])
        with self.assertRaises(ValueError):
            self.cli("opt-in", late, "scratch")
        self.cli("opt-in", self.project, "scratch")
        self.cli("revoke", self.project, "scratch")
        self.daily(8)
        self.assertTrue(file.exists())
        self.cli("opt-in", self.project, "scratch")
        permissions = self.state / "permissions.json"
        saved = permissions.read_bytes()
        for mode in ("missing", "unreadable", "malformed", "duplicate", "wrong-type"):
            with self.subTest(mode=mode):
                permissions.write_bytes(saved)
                if mode == "missing":
                    permissions.unlink()
                elif mode == "unreadable":
                    permissions.chmod(0)
                elif mode == "malformed":
                    permissions.write_text("{")
                elif mode == "duplicate":
                    key = next(iter(json.loads(saved)))
                    permissions.write_text(f'{{"{key}": [], "{key}": ["scratch"]}}')
                else:
                    permissions.write_text(json.dumps(dict.fromkeys(json.loads(saved), "scratch")))
                result = self.daily(9)
                self.assertTrue(file.exists())
                self.assertEqual(result["cleanup"][0]["status"], "preview")
                if mode != "missing":
                    self.assertEqual(result["alerts"][0]["reasons"], ["permissions-unreadable"])
                    permissions.chmod(0o600)

    def test_reservations_and_completion_retention(self):
        self.trial()
        token = self.cli("begin", self.project, "--scratch", "agents-scratch")["run"]
        files = {}
        for category, suffix in (("screenshot", "png"), ("trace", "zip"), ("test-log", "log"),
                                 ("scratch", "tmp"), ("build-cache", "cache")):
            self.cli("opt-in", self.project, category)
            files[category] = self.reserve(token, category, "file." + suffix)
        self.day = 10
        self.cli("complete", token)
        for day, expected in ((12, set()), (13, {"screenshot", "trace", "test-log"}),
                              (17, {"scratch"}), (24, {"build-cache"}), (24, set())):
            self.day = day
            before = snapshot(self.project)
            preview = self.cli("preview")
            self.assertEqual(snapshot(self.project), before)
            self.assertEqual({g["category"] for g in preview["cleanup"] if g["status"] == "preview"}, expected)
            self.cli("daily", "--report-only")
            self.assertEqual(snapshot(self.project), before)
            results = self.daily(day)["cleanup"]
            self.assertEqual({g["category"] for g in results if g["status"] == "removed"}, expected)
            for category in expected:
                self.assertFalse(files[category].exists())

    def test_never_adopts_files_or_unfinished_and_preserved_runs(self):
        begin = self.cli("begin", self.project)
        token = begin["run"]
        file = Path(begin["directory"]) / "old.tmp"
        file.write_text("unrelated")
        with self.assertRaises(FileExistsError):
            self.cli("reserve", token, "scratch", file.name)
        with self.assertRaises(KeyError):
            self.cli("record", token, file.name)
        for name in ("../other.tmp", "data.db", "secrets.txt", "backup.tmp", ".env", "dir/file.tmp"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.cli("reserve", token, "scratch", name)
        active = self.reserve(token)
        incomplete = self.cli("begin", self.project)["run"]
        partial = Path(self.cli("reserve", incomplete, "scratch", "abandoned.tmp")["path"])
        self.cli("complete", incomplete)
        saved = self.cli("begin", self.project)["run"]
        preserved = self.reserve(saved)
        self.cli("complete", saved)
        self.cli("preserve", saved)
        self.trial()
        self.cli("opt-in", self.project, "scratch")
        report = self.daily(15)
        self.assertEqual({g["status"] for g in report["cleanup"]}, {"unfinished", "preserved", "unrecorded"})
        for path in (file, active, partial, preserved):
            self.assertTrue(path.exists())

    def test_after_preview_rechecks_every_file_and_git_boundary(self):
        names = ("edited", "tracked", "symlink", "hardlink", "nested", "moved", "unignored", "worktree")
        files = {name: self.finished() for name in names}
        self.trial()
        self.cli("opt-in", self.project, "scratch")
        self.day = 8
        self.assertEqual(self.cli("preview")["cleanup"][0]["count"], len(files))
        files["edited"].write_text("different")
        git(self.project, "add", "-f", files["tracked"])
        files["symlink"].unlink()
        files["symlink"].symlink_to(files["edited"])
        os.link(files["hardlink"], self.base / "other")
        git(files["nested"].parent, "init", "-q")
        moved = files["moved"].parent
        moved.rename(self.base / "moved")
        moved.symlink_to(self.base / "moved")
        worktree = files["worktree"].parent
        worktree.rename(self.base / "worktree")
        git(self.project, "worktree", "add", "-q", "--detach", worktree)
        (self.base / "worktree" / "sample.tmp").rename(files["worktree"])
        (self.project / ".gitignore").write_text("/agent-scratch/*\n!/agent-scratch/"
                                               + files["unignored"].parent.name + "/\n")
        self.assertNotIn("removed", {g["status"] for g in self.daily(8)["cleanup"]})
        for path in files.values():
            self.assertTrue(path.exists(), str(path))

    def test_replacement_checkout_does_not_inherit_approval_or_history(self):
        file = self.finished()
        self.trial()
        self.cli("opt-in", self.project, "scratch")
        self.project.rename(self.base / "old")
        init(self.project)
        (self.base / "old/agent-scratch").rename(self.project / "agent-scratch")
        report = self.daily(8)
        self.assertEqual(report["projects"][0]["scan_days"], 1)
        self.assertTrue(file.exists())
        with self.assertRaises(ValueError):
            self.cli("opt-in", self.project, "scratch")

    def test_missing_and_partial_scans_block_removal_and_preserve_baseline(self):
        file = self.finished()
        self.trial()
        self.cli("opt-in", self.project, "scratch")
        (self.project / "larger").write_bytes(os.urandom(65536))
        before = self.daily(6)["projects"][0]["bytes"]
        with patch("measurement.measure", side_effect=PermissionError("denied")), self.assertRaises(ValueError):
            self.daily(7)
        self.assertTrue(file.exists())
        self.root.rename(self.base / "unmounted")
        with self.assertRaises(FileNotFoundError):
            self.daily(7)
        (self.base / "unmounted").rename(self.root)
        (self.project / "another").write_bytes(os.urandom(65536))
        current = self.cli("daily", "--report-only")["projects"][0]
        self.assertEqual(current["delta_bytes"], current["bytes"] - before)
        self.assertEqual(current["growth_days"], 0)
        self.assertEqual(self.cli("daily", "--report-only")["projects"][0]["growth_days"], 0)
        self.assertTrue(file.exists())

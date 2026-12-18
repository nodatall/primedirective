"""Permanent regression checks for grant boundaries and parent-authorized Git actions."""

import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from test_jobs import Bridge, HERE
sys.path.insert(0, str(HERE.parent / "scripts"))
import handoff
import jobs
import scope


def git(repo, *args):
    return subprocess.check_output(["/usr/bin/git", "-C", str(repo), *args], text=True).strip()


class Scope(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "offset").write_text("0")
        self.repo = self.root / "source"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.name", "Fixture")
        git(self.repo, "config", "user.email", "fixture@example.invalid")
        for name, value in (("tracked", "original\n"), ("other", "unrelated\n"), (".gitignore", "secret\n")):
            (self.repo / name).write_text(value)
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "first")
        self.first = git(self.repo, "rev-parse", "HEAD")
        (self.repo / "tracked").write_text("committed\n")
        git(self.repo, "commit", "-qam", "second")
        self.base = git(self.repo, "rev-parse", "HEAD")
        self.work = self.root / "implementation"
        git(self.repo, "worktree", "add", "-q", "-b", "task", str(self.work))
        self.owner = Bridge(self.root)
        self.addCleanup(self.owner.close)
        self.storage = self.root / "jobs"

    def spec(self, **extra):
        return dict(target="neon", brief="fixture", mode="implement", workspace=str(self.work),
                    ref="refs/heads/task", base=self.base) | extra

    def until(self, predicate):
        end = time.monotonic() + 15
        while time.monotonic() < end:
            result = predicate()
            if result:
                return result
            time.sleep(.03)
        self.fail("job did not reach expected state")

    def terminal(self, job):
        def read():
            value = self.owner.tool("result", job_id=job)
            return value if value["state"] not in jobs.PENDING else None
        return self.until(read)

    def start_impl(self, **kwargs):
        job = self.owner.tool("start", **self.spec(**kwargs))["job_id"]
        self.until(lambda: (self.work / "ready").exists())
        return job

    def test_selected_review_and_stable_dirty_snapshot(self):
        (self.repo / "tracked").write_text("staged\n")
        git(self.repo, "add", "tracked")
        (self.repo / "tracked").write_text("dirty\n")
        (self.repo / "plan").write_text("selected untracked\n")
        (self.repo / "unspecified").write_text("excluded")
        (self.repo / "secret").write_text("ignored")
        outside = self.root / "outside"
        outside.write_text("external material")
        (self.repo / "link").symlink_to(outside)
        original_index = (self.repo / ".git/index").read_bytes()
        args = dict(target="neon", brief="review", mode="review", workspace=str(self.repo), base=self.base,
                    paths=["tracked"], untracked=["plan", "link"], working_copy=True, compare=self.first)
        hold = self.root / "hold-review"
        hold.touch()
        job = self.owner.tool("start", **args)["job_id"]
        self.until(lambda: (self.root / "review-ready").exists())
        snapshot = self.storage / job / "snapshot"
        self.assertEqual((snapshot / "tracked").read_text(), "dirty\n")
        (self.repo / "tracked").write_text("changed by owner\n")
        self.assertEqual((snapshot / "tracked").read_text(), "dirty\n")
        hold.unlink()
        result = self.terminal(job)
        self.assertEqual(result["state"], "completed", result)
        self.assertFalse(snapshot.exists())
        receipt = json.loads(Path(result["review_receipt"]).read_text())
        self.assertEqual(receipt["tracked"]["sha256"], hashlib.sha256(b"dirty\n").hexdigest())
        self.assertNotIn("dirty", str(receipt))
        files = json.loads(result["answer"])
        self.assertEqual(set(files), {"tracked", "plan", ".delegate-review/committed.diff",
                                     ".delegate-review/staged.diff", ".delegate-review/working.diff"})
        self.assertEqual(files["tracked"], "dirty\n")
        self.assertIn("+committed", files[".delegate-review/committed.diff"])
        self.assertIn("+staged", files[".delegate-review/staged.diff"])
        self.assertIn("+dirty", files[".delegate-review/working.diff"])
        self.assertNotIn("external material", str(files))
        self.assertEqual((self.repo / ".git/index").read_bytes(), original_index)
        self.assertEqual((self.repo / "tracked").read_text(), "changed by owner\n")
        with tempfile.TemporaryDirectory() as tmp:
            whole = jobs.assignment_spec(**(args | {"paths": ["."], "working_copy": False}))
            snap = Path(scope.snapshot(Path(tmp), whole))
            (self.repo / "plan").write_text("later")
            self.assertEqual((snap / "plan").read_text(), "selected untracked\n")
            self.assertEqual((snap / "tracked").read_text(), "committed\n")
            self.assertTrue((snap / "other").is_file())
            self.assertFalse((snap / ".git").exists())
        for extra in ({"paths": ["../outside"]}, {"paths": [".git/index"]}, {"paths": ["unspecified"]},
                      {"untracked": ["secret"]}, {"base": self.first}, {"git": {"paths": ["tracked"]}}):
            rejected = self.owner.tool("start", **(args | extra))
            if "job_id" in rejected:
                result = self.terminal(rejected["job_id"])
                self.assertEqual((result["state"], result["cli_turns"]), ("failed", 0), extra)
            else:
                self.assertIn("error", rejected)

    def test_carbon_plan_packet_uses_only_requested_current_text(self):
        (self.repo / "tracked").write_text("omit this\nfirst excerpt\nskip me\nlast excerpt\n")
        (self.repo / "plan").write_text("latest proposal\n")
        (self.repo / "notes").write_text("implementation notes")
        args = dict(target="carbon", brief="review the draft", mode="review", plan_review=True,
                    workspace=str(self.repo), base=self.base, working_copy=True, untracked=["plan", "notes"],
                    excerpts=[{"path": "tracked", "start": n, "end": n} for n in (4, 2)])
        job = self.owner.tool("start", **args)["job_id"]
        result = self.terminal(job)
        self.assertEqual(result["state"], "completed", result)
        self.assertEqual((result["cli_turns"], result["model_confirmed"], result["tool_count"]), (1, True, 0))
        self.assertEqual((result["answer"], result["usage"]["total_tokens"]), ("fixture", 100))
        body = json.loads((self.root / "plan-request.json").read_text())
        self.assertEqual(body["model"], "gemini-4-carbon-high")
        self.assertNotIn("tools", body)
        packet = body["prompt"]
        self.assertEqual(packet, "review the draft\n\n--- tracked:2-2 ---\nfirst excerpt\n\n"
                                 "--- tracked:4-4 ---\nlast excerpt\n\n--- plan ---\nlatest proposal\n\n\n"
                                 "--- notes ---\nimplementation notes")
        self.assertEqual(result["packet_sha256"], hashlib.sha256(packet.encode()).hexdigest())
        receipt = json.loads(Path(result["review_receipt"]).read_text())
        self.assertEqual(receipt["tracked"]["lines"], [[2, 2], [4, 4]])
        self.assertFalse((self.storage / job / "snapshot").exists())
        self.assertNotIn("review the draft", (self.storage / job / "assignment.json").read_text())

    def test_neon_inline_plan_returns_partial_review_without_retry(self):
        (self.root / "cut-off-review").touch()
        job = self.owner.tool("start", target="neon", mode="review", plan_review=True,
                              brief="Inline plan")["job_id"]
        result = self.terminal(job)
        self.assertEqual((result["state"], result["cli_turns"], result["answer"]), ("incomplete", 1, "fixture"))
        self.assertEqual(result["usage"]["total_tokens"], 100)
        self.assertEqual(result["packet_bytes"], len("Inline plan"))

    def test_bad_plan_scope_stops_before_cli_submission(self):
        (self.repo / "link").symlink_to(self.repo / "other")
        (self.repo / "blob").write_bytes(b"\0binary")
        args = dict(target="carbon", mode="review", plan_review=True, brief="draft",
                    workspace=str(self.repo), base=self.base, paths=["tracked"])
        span = {"path": "other", "start": 1, "end": 1}
        for extra in ({"paths": ["."]}, {"compare": self.first}, {"mode": "implement"},
                      {"plan_review": "false"}, {"excerpts": [span, span]},
                      {"excerpts": [span | {"start": True}]}, {"excerpts": [span | {"path": "../x"}]},
                      {"excerpts": [span | {"path": "tracked"}]}, {"plan_review": False, "excerpts": [span]},
                      {"excerpts": [span | {"end": 2}]}, {"untracked": ["link"]}, {"untracked": ["blob"]}):
            with self.subTest(extra=extra):
                reply = self.owner.tool("start", **(args | extra))
                if "job_id" in reply:
                    result = self.terminal(reply["job_id"])
                    self.assertEqual((result["state"], result["cli_turns"]), ("failed", 0))
                else:
                    self.assertIn("error", reply)
        self.assertFalse((self.root / "plan-request.json").exists())

    def test_paged_review_over_mcp_and_empty_diff_preflight(self):
        (self.repo / "tracked").write_text("second\n")
        (self.repo / "other").write_text("outside requested scope\n")
        git(self.repo, "commit", "-qam", "third")
        args = dict(target="carbon", mode="review", brief="read pages", workspace=str(self.repo),
                    base=git(self.repo, "rev-parse", "HEAD"), compare=self.base)
        final = self.terminal(self.owner.tool("start", **args, paths=["tracked"])["job_id"])
        self.assertEqual((final["state"], final["tool_count"]), ("completed", 1), final)
        self.assertEqual(final["coverage"]["files_read"], 1)
        self.assertEqual(final["coverage"]["excluded_changes"], 1)
        self.assertIn("warnings", final)
        self.assertNotIn("tools", final)
        self.assertEqual(json.loads(Path(final["tool_log"]).read_text())["tool"], "read_lines")
        empty = self.terminal(self.owner.tool("start", **args, paths=[".gitignore"])["job_id"])
        self.assertEqual((empty["state"], empty["cli_turns"]), ("failed", 0))
        self.assertIn("empty", empty["error"])

    def test_cut_off_pr_review_reports_partial_result_usage_and_scope(self):
        (self.root / "cut-off-review").touch()
        (self.repo / "tracked").write_text("unrelated dirty work\n")
        job = self.owner.tool("start", target="carbon", brief="cut off review", mode="review",
                              workspace=str(self.repo), base=self.base, compare=self.first,
                              paths=["tracked"])["job_id"]

        result = self.terminal(job)
        self.assertEqual(result["state"], "incomplete", result)
        self.assertEqual(result["incomplete_reason"], "Antigravity stopped before the review completed")
        self.assertEqual(result["cli_turns"], 2)
        self.assertEqual(result["usage"]["total_tokens"], 100)
        self.assertNotIn("buyer_cost_micro", result)
        self.assertNotIn("unpriced_requests", result)
        self.assertTrue(Path(result["review_receipt"]).is_file())
        self.assertIn("+committed", json.loads(result["answer"])[".delegate-review/committed.diff"])
        self.assertEqual((self.repo / "tracked").read_text(), "unrelated dirty work\n")

    def test_host_identity_and_nested_grants(self):
        git(self.repo, "config", "--unset", "user.name")
        git(self.repo, "config", "--unset", "user.email")
        home = self.root / "parent-home"
        home.mkdir()
        (home / ".gitconfig").write_text("[user]\nname = Parent\nemail = parent@example.invalid\n")
        with patch.dict(os.environ, {"HOME": str(home)}):
            self.assertEqual(handoff.commit_identity(self.work)["GIT_AUTHOR_EMAIL"], "parent@example.invalid")
        outer = jobs.assignment_spec(**self.spec())
        nested = self.work / "nested"
        git(self.repo, "worktree", "add", "-q", "-b", "nested", str(nested))
        inner = jobs.assignment_spec(**self.spec(workspace=str(nested), ref="refs/heads/nested"))
        for granted, denied in ((outer, inner), (inner, outer)):
            with scope.lease(granted), self.assertRaisesRegex(ValueError, "in use"), scope.lease(denied):
                self.fail("nested writable leases overlap")

    def test_denied_path_ancestors(self):
        (self.repo / "dir").symlink_to(self.root)
        (self.root / "file").write_text("external")
        with self.assertRaises(OSError):
            scope.local_file(self.repo, "dir/file")

    def test_exact_commit_and_push_to_local_bare_remote(self):
        bare = self.root / "remote.git"
        git(self.root, "init", "--bare", "-q", str(bare))
        git(self.repo, "remote", "add", "fixture", str(bare))
        git(self.repo, "push", "-q", "fixture", "HEAD:refs/heads/approved")
        marker = self.root / "hook-wrote-outside"
        hook_dir = self.root / "hooks"
        hook_dir.mkdir()
        for hook in ("pre-commit", "post-commit", "reference-transaction", "pre-push", "pre-receive"):
            path = hook_dir / hook
            path.write_text(f"#!/bin/sh\necho \"$0:$PWD\" >> '{marker}'\n")
            path.chmod(0o755)
        for root in (bare, self.repo):
            git(root, "config", "core.hooksPath", str(hook_dir))
        grant = {"paths": ["tracked", "new"], "push": {"remote": "fixture", "url": str(bare),
                 "ref": "refs/heads/approved", "expected": self.base}}
        job = self.start_impl(git=grant, brief="git fixture")
        with self.assertRaisesRegex(ValueError, "quiescent"):
            handoff.run(self.storage, job, "inspect")
        second = Bridge(self.root)
        self.addCleanup(second.close)
        self.assertIn("in use", second.tool("start", **self.spec())["error"])
        self.assertEqual((self.work / "tracked").read_text(), "approved edit\n")
        self.assertEqual((self.repo / "tracked").read_text(), "committed\n")
        self.assertEqual(git(self.repo, "rev-parse", "refs/heads/task"), self.base)
        self.assertFalse((self.repo / "unauthorized").exists())
        (self.work / "finish").touch()
        self.assertEqual(self.terminal(job)["state"], "completed")
        stream = io.BytesIO()
        expected = handoff.run(self.storage, job, "inspect", output=stream)["tree"]
        self.assertIn(b"approved edit", stream.getvalue())
        self.assertNotIn(b"leave local", stream.getvalue())
        (self.work / "new").write_text("substitution")
        with self.assertRaisesRegex(ValueError, "changed after"):
            handoff.run(self.storage, job, "commit", tree_id=expected, message="verified")
        (self.work / "new").write_text("approved new\n")
        git(self.work, "add", "other")
        with self.assertRaisesRegex(ValueError, "index differs"):
            handoff.run(self.storage, job, "commit", tree_id=expected, message="verified")
        git(self.work, "restore", "--staged", "other")
        with self.assertRaisesRegex(ValueError, "tree differs"):
            handoff.run(self.storage, job, "commit", tree_id=self.base, message="verified")
        (self.work / ".gitattributes").write_text("tracked filter=fixture\n")
        git(self.repo, "config", "filter.fixture.clean", f"echo filter >> '{marker}'; cat")
        revision = handoff.run(self.storage, job, "commit", tree_id=expected, message="verified")["revision"]
        git(self.repo, "remote", "set-url", "--push", "fixture", str(self.root))
        with self.assertRaisesRegex(ValueError, "destination differs"):
            handoff.run(self.storage, job, "push", revision=revision)
        git(self.repo, "remote", "set-url", "--push", "fixture", str(bare))
        git(bare, "-c", "core.hooksPath=/dev/null", "update-ref", "refs/heads/approved", self.first)
        with self.assertRaises(ValueError):
            handoff.run(self.storage, job, "push", revision=revision)
        git(bare, "-c", "core.hooksPath=/dev/null", "update-ref", "refs/heads/approved", self.base)
        self.assertEqual(handoff.run(self.storage, job, "push", revision=revision)["pushed"], revision)
        self.assertEqual(git(bare, "for-each-ref", "--format=%(refname)"), "refs/heads/approved")
        self.assertEqual(git(bare, "diff", "--name-only", self.base, revision).splitlines(), ["new", "tracked"])
        self.assertEqual(git(bare, "show", revision + ":other"), "unrelated")
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), self.base)
        self.assertEqual(git(self.work, "diff", "--cached", "--name-only"), "")
        self.assertFalse(marker.exists(), marker.read_text() if marker.exists() else "")

    def approved_commit(self):
        bare = self.root / "remote.git"
        git(self.root, "init", "--bare", "-q", str(bare))
        git(self.repo, "remote", "add", "fixture", str(bare))
        grant = {"paths": ["tracked", "new"], "push": {"remote": "fixture", "url": str(bare),
                 "ref": "refs/heads/approved", "expected": None}}
        job = self.start_impl(git=grant, brief="git fixture")
        (self.work / "finish").touch()
        self.assertEqual(self.terminal(job)["state"], "completed")
        tree_id = handoff.run(self.storage, job, "inspect")["tree"]
        return job, {"tree_id": tree_id, "message": "approved"}

    def test_restart_after_ref_advance_before_index_install(self):
        job, approved = self.approved_commit()
        # Exit at the real index installation, bypassing context manager cleanup.
        stopped = subprocess.run([sys.executable, "-B", "-c", """
import os, sys, handoff
from pathlib import Path
replace = os.replace
def interrupt(src, dst, *args, **kwargs):
    if Path(src).name == "index.lock" and Path(dst).name == "index":
        os._exit(77)
    return replace(src, dst, *args, **kwargs)
os.replace = interrupt
handoff.run(Path(sys.argv[1]), sys.argv[2], "commit", tree_id=sys.argv[3], message="approved")
""", str(self.storage), job, approved["tree_id"]], cwd=HERE.parent / "scripts")
        self.assertEqual(stopped.returncode, 77)
        revision = git(self.work, "rev-parse", "HEAD")
        self.assertNotEqual(revision, self.base)
        admin = Path(git(self.work, "rev-parse", "--absolute-git-dir"))
        self.assertTrue((admin / "index.lock").exists())
        with self.assertRaisesRegex(ValueError, "completed commit"):
            handoff.run(self.storage, job, "push", revision=revision)
        with self.assertRaisesRegex(ValueError, "retry must match"):
            handoff.run(self.storage, job, "commit", **(approved | {"tree_id": self.base}))
        (self.work / "tracked").write_text("later working edit\n")
        result = handoff.run(self.storage, job, "commit", **approved)
        self.assertEqual(result["revision"], revision)
        self.assertEqual(git(self.work, "diff", "--cached", "--name-only"), "")
        self.assertEqual((self.work / "tracked").read_text(), "later working edit\n")
        self.assertEqual((self.work / "other").read_text(), "leave local\n")
        self.assertFalse((admin / "index.lock").exists())
        self.assertEqual(handoff.run(self.storage, job, "commit", **approved), result)
        self.assertEqual(handoff.run(self.storage, job, "push", revision=revision)["pushed"], revision)

    def test_receipt_retry_preserves_intervening_index_and_locks(self):
        job, approved = self.approved_commit()
        write = handoff.write_json
        def fail_receipt(path, value):
            if path.name == "commit.json":
                raise OSError("receipt failure")
            write(path, value)

        with patch.object(handoff, "write_json", side_effect=fail_receipt), self.assertRaisesRegex(OSError, "receipt failure"):
            handoff.run(self.storage, job, "commit", **approved)
        revision = git(self.work, "rev-parse", "HEAD")
        self.assertNotEqual(revision, self.base)
        self.assertEqual(git(self.work, "diff", "--cached", "--name-only"), "")
        with self.assertRaisesRegex(ValueError, "completed commit"):
            handoff.run(self.storage, job, "push", revision=revision)
        lock = Path(git(self.work, "rev-parse", "--absolute-git-dir")) / "index.lock"
        lock.write_text("another Git operation")
        with self.assertRaises(FileExistsError):
            handoff.run(self.storage, job, "commit", **approved)
        self.assertEqual(lock.read_text(), "another Git operation")
        lock.unlink()
        git(self.work, "add", "other")
        with self.assertRaisesRegex(ValueError, "index differs"):
            handoff.run(self.storage, job, "commit", **approved)
        self.assertEqual(git(self.work, "show", ":other"), "leave local")
        git(self.work, "restore", "--staged", "other")
        with self.assertRaisesRegex(ValueError, "retry must match"):
            handoff.run(self.storage, job, "commit", **(approved | {"message": "different"}))
        repaired = handoff.run(self.storage, job, "commit", **approved)
        self.assertEqual(repaired["revision"], revision)
        self.assertEqual(git(self.work, "rev-parse", "HEAD^"), self.base)
        self.assertEqual(git(self.work, "rev-parse", "HEAD^{tree}"), approved["tree_id"])

    def test_scope_denials_and_edits_only_handoff(self):
        for extra in ({"workspace": str(self.repo)}, {"base": self.first}, {"ref": "refs/heads/main"},
                      {"paths": ["."]}, {"git": {"paths": ["."]}}, {"git": {"paths": [".git/config"]}}):
            self.assertIn("error", self.owner.tool("start", **self.spec(**extra)), extra)
        (self.work / "secret").write_text("ignored at start")
        job = self.owner.tool("start", **self.spec())["job_id"]
        result = self.terminal(job)
        self.assertEqual((result["state"], result["cli_turns"]), ("failed", 0))
        (self.work / "secret").unlink()
        job = self.start_impl()
        (self.work / "finish").touch()
        self.assertEqual(self.terminal(job)["state"], "completed")
        with self.assertRaisesRegex(ValueError, "no authorized"):
            handoff.run(self.storage, job, "inspect")


if __name__ == "__main__":
    unittest.main()

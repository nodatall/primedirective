"""Exercise the stdio job controls and simulated Antigravity CLI without a provider credential."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent


class Bridge:
    def __init__(self, root, *, smoke=False):
        self.process = subprocess.Popen(
            [sys.executable, "-B", str(HERE / "scripted_job.py"), "--mcp"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            env={**os.environ, "FIXTURE_CONTROL": str(root), "DELEGATE_TO_SMOKE": str(int(smoke))})

    def rpc(self, method, params):
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())["result"]

    def tool(self, name, **args):
        reply = self.rpc("tools/call", {"name": name, "arguments": args})
        return json.loads(reply["content"][0]["text"])

    def kill(self):
        self.process.kill()
        self.close()

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=15)
        self.process.stdout.close()


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.advance(0)
        self.owner = self.bridge()

    def bridge(self, **kw):
        bridge = Bridge(self.root, **kw)
        self.addCleanup(bridge.close)
        return bridge

    def advance(self, offset):
        temp = self.root / "next-offset"
        temp.write_text(str(offset))
        temp.replace(self.root / "offset")

    def start(self, name, *, owner=None, brief="fixture", **kwargs):
        workspace = self.root / name
        source = self.root / "fixture-source"
        if not source.exists():
            subprocess.run(["git", "init", "-q", str(source)], check=True)
            subprocess.run(["git", "-C", str(source), "-c", "user.name=test", "-c",
                            "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "base"], check=True)
        subprocess.run(["git", "-C", str(source), "worktree", "add", "-q", "-b", name, str(workspace)], check=True)
        base = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
        job = (owner or self.owner).tool("start", target="neon", mode="implement",
                                        workspace=str(workspace), brief=brief, base=base, ref="refs/heads/" + name, **kwargs)
        self.assertEqual(job["state"], "queued", job)
        return job["job_id"], workspace

    def until(self, fn):
        last = None
        expires = time.monotonic() + 12
        while time.monotonic() < expires:
            last = fn()
            if last:
                return last
            time.sleep(.05)
        self.fail(f"timed out waiting for {fn}: {last}")

    def terminal(self, job, owner=None):
        def sample():
            result = (owner or self.owner).tool("result", job_id=job)
            return result if result["state"] not in ("queued", "running", "stopping") else None
        return self.until(sample)

    def stopped(self, workspace):
        heartbeat = workspace / "heartbeat"
        before = heartbeat.stat().st_size
        time.sleep(.15)
        self.assertEqual(heartbeat.stat().st_size, before)
        with self.assertRaises(ProcessLookupError):
            os.kill(int((workspace / "pid").read_text()), 0)

    def test_independent_jobs_hours_and_owner_death(self):
        first, one = self.start("one", duration_seconds=10800)
        second, two = self.start("two")
        self.until(lambda: (one / "ready").exists() and (two / "ready").exists())
        self.advance(7200)
        self.until(lambda: self.owner.tool("status", job_id=first)["elapsed_seconds"] >= 7200)
        self.assertEqual(self.owner.tool("status", job_id=first)["cli_turns"], 14)
        self.assertEqual(self.owner.tool("status", job_id=second)["state"], "running")
        observing = self.bridge()
        self.assertIn("another live runner", observing.tool("cancel", job_id=second)["error"])
        self.advance(10801)
        self.assertEqual(self.terminal(first)["state"], "timed_out")
        self.stopped(one)
        third, three = self.start("third", owner=observing)
        self.until(lambda: (three / "ready").exists())
        self.owner.kill()
        restarted = self.bridge()
        self.assertEqual(self.terminal(second, restarted)["state"], "interrupted")
        self.stopped(two)
        self.assertEqual(restarted.tool("status", job_id=third)["state"], "running")
        (three / "finish").touch()
        result = self.terminal(third, observing)
        self.assertEqual(result["state"], "completed", result)
        self.assertEqual(result["answer"].strip(), "fixture answer")
        self.assertEqual(result["cli_turns"], 15)
        self.stopped(three)

    def test_review_survives_bridge_restart_and_can_be_cancelled(self):
        hold = self.root / "wait"
        self.addCleanup(hold.unlink, missing_ok=True)
        for cancel in (False, True):
            with self.subTest(cancel=cancel):
                hold.touch()
                owner = self.bridge()
                job = owner.tool("start", target="neon", mode="review", plan_review=True,
                                 brief="stream and wait")["job_id"]
                self.until(lambda: owner.tool("status", job_id=job).get("last_event") == "responding")
                owner.kill()
                self.until(lambda: self.owner.tool("status", job_id=job).get("detached"))
                if cancel:
                    self.owner.tool("cancel", job_id=job)
                else:
                    hold.unlink()
                final = self.terminal(job)
                self.assertEqual(final["cli_turns"], 1)
                self.assertEqual(final["state"], "cancelled" if cancel else "completed")
                self.assertEqual(final["answer"], "Partial evidence." if cancel else "fixture")
                self.assertEqual(final["report_state"], "partial" if cancel else "received")

    def test_unsent_review_stops_on_owner_disconnect(self):
        sys.path.insert(0, str(HERE.parent / "scripts"))
        import jobs
        owner = jobs.Jobs(self.root / "private")
        job = owner.start(target="carbon", mode="review", plan_review=True, brief="do not send")["job_id"]
        worker = owner.owned[job]
        owner.close()
        worker.wait(timeout=5)
        self.assertEqual(owner.status(job)["state"], "interrupted")
        self.assertFalse((owner.root / job / "progress.json").exists())

    def test_idle_warning_and_paged_result_without_repeating_tool_history(self):
        self.owner.rpc("ping", {})
        job = "c" * 32
        folder = self.root / "jobs" / job
        folder.mkdir()
        status = folder / "status.json"
        progress = folder / "progress.json"
        answer = "🐈" * 50017
        progress.write_text(json.dumps({"answer": answer, "tools": [{"command": "fixture"}]}))
        os.utime(progress, (1, 1))
        with (folder / "lock").open("x") as lock:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
            status.write_text(json.dumps({"state": "running", "started_at": 1, "mode": "review"}))
            current = self.owner.tool("status", job_id=job)
            self.assertTrue(current["stalled"])
            self.assertNotIn("answer", current)
            (folder / "response.partial").write_text("active")
            self.assertFalse(self.owner.tool("status", job_id=job)["stalled"])
            status.write_text(json.dumps({"state": "completed", "mode": "review"}))
        first = self.owner.tool("result", job_id=job)
        self.assertNotIn("tools", first)
        self.assertEqual(first["tool_log"], str(progress))
        self.assertEqual(first["tool_count"], 1)
        latest = first
        joined = first["answer"]
        while "next_offset" in latest:
            latest = self.owner.tool("result", job_id=job, offset=latest["next_offset"])
            joined += latest["answer"]
        self.assertEqual(joined, answer)
        self.assertIn("error", self.owner.tool("result", job_id=job, offset=-1))
        self.assertIn("error", self.owner.tool("status", job_id=job, offset=1))

    def test_cancel_and_completion_race(self):
        for name in ("cancel", "race"):
            job, workspace = self.start(name)
            self.until(lambda: (workspace / "ready").exists())
            if name == "race":
                (workspace / "finish").touch()
            self.owner.tool("cancel", job_id=job)
            final = self.terminal(job)
            if name == "race":
                self.assertIn(final["state"], ("completed", "cancelled"))
            else:
                self.assertEqual(final["state"], "cancelled")
            self.stopped(workspace)
            self.assertEqual(self.owner.tool("cancel", job_id=job)["state"], final["state"])
            self.assertEqual(self.owner.tool("result", job_id=job), final)

    def test_smoke_limits_discovery_and_validation(self):
        bridge = self.bridge(smoke=True)
        self.assertIn("tools", bridge.rpc("initialize", {"protocolVersion": "2025-03-26"})["capabilities"])
        tools = bridge.rpc("tools/list", {})["tools"]
        fields = tools[0]["inputSchema"]["properties"]
        self.assertIn("carbon", fields["target"]["enum"])
        self.assertIn("neon", fields["target"]["enum"])
        self.assertEqual(fields["plan_review"]["type"], "boolean")
        self.assertEqual(fields["excerpts"]["type"], "array")
        self.assertEqual([tool["name"] for tool in tools], ["start", "status", "result", "cancel"])
        self.assertEqual({tool["name"] for tool in tools if tool.get("annotations", {}).get("readOnlyHint")},
                         {"status", "result"})
        for fields in ({"target": "unknown"}, {"duration_seconds": -1}, {"workspace": 3}, {"mode": "other"}):
            self.assertIn("error", bridge.tool("start", **({"target": "neon", "mode": "question", "brief": "x"} | fields)))
        job, _ = self.start("smoke", owner=bridge, duration_seconds=3600)
        start = bridge.tool("status", job_id=job)
        self.assertEqual(start["duration_seconds"], 300)
        result = self.terminal(start["job_id"], bridge)
        self.assertEqual(result["state"], "failed", result)
        self.assertEqual(result["cli_turns"], 12)
        self.assertEqual(result["error"], "job CLI turn limit reached")
        timed, workspace = self.start("paid-deadline", owner=bridge, brief="one call")
        self.until(lambda: (workspace / "ready").exists())
        self.advance(301)
        self.assertEqual(self.terminal(timed, bridge)["state"], "timed_out")
        self.stopped(workspace)

    def test_start_waits_for_release(self):
        sys.path.insert(0, str(HERE.parent / "scripts"))
        import jobs
        j = jobs.Jobs(self.root / "private")
        status = j.start(target="neon", mode="question", brief="never deliver this")
        try:
            time.sleep(.2)
            self.assertEqual(j.status(status["job_id"])["state"], "queued")
            self.assertFalse((j.root / status["job_id"] / "execution-started").exists())
        finally:
            j.close()
        self.assertEqual(j.status(status["job_id"])["state"], "interrupted")

    def test_failed_review_reports_subtotal_separately_from_unknown_total(self):
        self.owner.rpc("ping", {})  # Wait for the bridge to create its private storage.
        job = "a" * 32
        path = self.root / "jobs" / job
        path.mkdir()
        (path / "lock").touch()
        (path / "status.json").write_text(json.dumps({"state": "failed", "mode": "review"}))
        charges = [{"buyer_cost_micro": n} for n in (13337, 28148, 19834, 48120, 42702, 50078, 18102)]
        (path / "progress.json").write_text(json.dumps({"requests": 8, "billing_receipts": charges + [{}]}))
        result = self.owner.tool("result", job_id=job)
        self.assertNotIn("buyer_cost_micro", result)
        self.assertEqual(result["known_cost_micro"], 220321)
        self.assertEqual(result["unpriced_requests"], 1)


if __name__ == "__main__":
    unittest.main()

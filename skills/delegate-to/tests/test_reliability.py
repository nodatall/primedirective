"""Offline regression probes at the CLI, evidence and persisted result boundaries."""

import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from test_engine import agy, engine, result, start
import jobs
from review_files import PAGE, ReviewFiles
from workspace import Workspace


def action(name, **args):
    return result(json.dumps({"action": name, **args}))


def delta(text):
    return {"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": text}}


REPORT = "FINAL_REPORT\nMedium: tracked:2 needs a concurrency check."


class Reliability(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.snapshot = self.root / "snapshot"
        evidence = self.snapshot / ".delegate-review"
        evidence.mkdir(parents=True)
        self.diff = evidence / "committed.diff"
        self.diff.write_text("+second\n")
        (self.snapshot / "tracked").write_text('first\nsecond\n"business" 🐈\n')
        self.directory = self.root / "job"
        self.shell = Mock()
        self.shell.run.return_value = dict(exit_code=0, output="example", truncated=False)

    def run_worker(self, events, *, wait=None, mode="review", compare=True):
        self.directory.mkdir()
        spec = dict(target="carbon", mode=mode, workspace=str(self.snapshot),
                    brief="review", compare="base" if compare else None)
        engine.write_json(self.directory / "assignment.json", spec)
        payload = [start("gemini-4-carbon-high"), *events]
        stream = b"\n".join(json.dumps(e).encode() for e in payload)
        self.proc = Mock(stdout=io.BytesIO(stream), stdin=Mock())
        self.proc.wait.return_value = 0
        if wait:
            self.proc.wait.side_effect = wait
        with patch.object(engine, "prepare", return_value=self.snapshot), \
                patch.object(engine, "Workspace", return_value=self.shell), \
                patch.object(agy, "launch", return_value=self.proc):
            code = engine.execute(self.directory)
        return code, engine.read_json(self.directory / "progress.json")

    def test_all_reads_are_literal_paged_and_scoped(self):
        files = ReviewFiles(self.snapshot, {})
        for op, args, expected in [
            ("list_files", {}, "tracked\n"),
            ("read_file", {"path": "tracked"}, (self.snapshot / "tracked").read_text()),
            ("read_lines", dict(path="tracked", start=2, end=2), "2: second\n"),
            ("search", dict(query='"business"'), 'tracked:3:"business" 🐈\n'),
            ("search", dict(query=".*"), ""),
            ("read_diff", dict(kind="committed"), "+second\n"),
        ]:
            kind, args = agy.action(action(op, **args)["result"], review=True)
            self.assertEqual(kind, op)
            self.assertEqual(files.run(args)["output"], expected)
        for name in ("../outside", "/etc/passwd", ".git/config", ".delegate-review/committed.diff"):
            self.assertEqual(files.run({"action": "read_file", "path": name})["exit_code"], 1)

    def test_invalid_or_ambiguous_actions_never_execute(self):
        for event in (action("read_lines", path="tracked", start=True, end=2),
                      action("read_diff", kind="unknown"), action("read_file", path="tracked", page=0),
                      action("search", query=""), action("list_files", text="pwd"),
                      result(r'{"action":"shell","text":"grep \bjob\b tracked"}')):
            with self.assertRaises(agy.CliError):
                agy.action(event["result"], review=True)
        with self.assertRaises(agy.CliError):
            agy.action(action("list_files")["result"])

    def test_empty_diff_rejected_before_cli(self):
        self.diff.write_text("")
        code, data = self.run_worker([])
        self.assertEqual((code, data["cli_turns"]), (1, 0))
        self.assertIn("empty", data["error"])
        self.proc.stdin.write.assert_not_called()

    def test_unread_scope_cannot_be_clean(self):
        self.diff.unlink()
        code, data = self.run_worker([result(REPORT)], compare=False)
        self.assertEqual(code, jobs.INCOMPLETE)
        self.assertIn("No selected file", data["incomplete_reason"])

    def test_missing_middle_page_and_errors_are_disclosed(self):
        self.diff.write_text("ü" * (PAGE * 2 + 1))
        code, data = self.run_worker([action("read_diff", kind="committed", page=3),
                                      action("read_file", path="absent"), result(REPORT)])
        self.assertEqual(code, jobs.INCOMPLETE)
        self.assertEqual(data["coverage"]["next_required_page"], {"committed": 2})
        self.assertEqual(data["tool_errors"], 1)
        self.assertIn("concurrency", data["answer"])
        self.shell.run.assert_not_called()

    def test_large_diff_and_report_round_trip(self):
        self.diff.write_text("α" * PAGE + "last page")
        report = REPORT + "\n" + "☃" * 70000
        code, data = self.run_worker([action("read_diff", kind="committed", page=2), result(report)])
        self.assertEqual(code, 0)
        self.assertEqual(data["coverage"]["next_required_page"], {})
        self.assertEqual(data["answer"], report.split("\n", 1)[1])
        messages = [json.loads(call.args[0])["message"]["content"] for call in self.proc.stdin.write.call_args_list]
        self.assertIn("α" * PAGE, messages[0])
        self.assertEqual(json.loads(messages[1])["output"], "last page")
        self.assertNotIn("tools", data)
        self.assertTrue((self.directory / "tools.jsonl").exists())

    def test_no_progress_loop_stops_without_replaying(self):
        code, data = self.run_worker([action("read_file", path="tracked")] * 8)
        self.assertEqual((code, data["cli_turns"], self.proc.stdin.write.call_count), (jobs.INCOMPLETE, 3, 3))
        self.assertIn("Repeated", data["incomplete_reason"])

    def test_short_cycles_stop_but_distinct_results_can_continue(self):
        code, data = self.run_worker([action("list_files"), action("read_file", path="tracked")] * 4)
        self.assertEqual((code, data["cli_turns"]), (jobs.INCOMPLETE, 6))

    def test_changed_results_do_not_count_as_a_loop(self):
        self.shell.run.side_effect = [dict(output=str(n), exit_code=0, truncated=False) for n in range(15)]
        code, data = self.run_worker([action("shell", text="inspect")] * 15 + [result(REPORT)])
        self.assertEqual((code, data["cli_turns"]), (0, 16))

    def test_checkpoints_before_parser_and_shutdown(self):
        def crash_on_wait(timeout=None):
            if timeout:
                checkpoint = jobs.read_json(self.directory / "progress.json")
                self.assertEqual(checkpoint["answer"], REPORT.split("\n", 1)[1])
                raise subprocess.TimeoutExpired("agy", timeout)
            return 0
        decode = agy.action
        def check_raw(value, **kw):
            checkpoint = jobs.read_json(self.directory / "progress.json")
            self.assertEqual(checkpoint["answer"], REPORT)
            return decode(value, **kw)
        with patch.object(agy, "action", side_effect=check_raw):
            code, data = self.run_worker([result(REPORT)], wait=crash_on_wait)
        self.assertEqual((code, data["report_state"]), (jobs.INCOMPLETE, "received"))
        self.assertIn("shut down", data["error"])
        self.assertEqual(self.proc.stdin.write.call_count, 1)

    def test_failed_shutdown_never_completes_implementation(self):
        code, data = self.run_worker([result(REPORT)], wait=lambda **kw: 1, mode="implement")
        self.assertEqual((code, data["report_state"]), (1, "received"))
        self.assertIn("concurrency", data["answer"])

    def test_malformed_implementation_preserved_without_git_success(self):
        broken = '{"action":"answer","text":"updated "job""}'
        code, data = self.run_worker([result(broken)], mode="implement")
        self.assertEqual((code, data["answer"], data["report_state"]), (1, broken, "unparsed"))
        self.shell.run.assert_not_called()

    def test_disconnect_keeps_only_response_deltas_from_latest_turn(self):
        code, data = self.run_worker([delta("earlier"), action("list_files"), delta("Medium: "),
                                     {"event": "step_update", "step_update": {"step_type": "thinking",
                                                                             "text_delta": "private"}},
                                     delta("missing test")])
        self.assertEqual((code, data["report_state"], data["answer"]),
                         (jobs.INCOMPLETE, "partial", "Medium: missing test"))
        self.assertEqual(self.proc.stdin.write.call_count, 2)

    def test_empty_terminal_frame_preserves_inert_deltas(self):
        text = '{"action":"shell","text":"pwd"}'
        code, data = self.run_worker([delta(text), result("")])
        self.assertEqual((code, data["answer"], data["cli_turns"]), (jobs.INCOMPLETE, text, 1))
        self.shell.run.assert_not_called()

    def test_unknown_frame_preserves_partial_review(self):
        code, data = self.run_worker([delta("First finding."), {"event": "unexpected"}, result(REPORT)])
        self.assertEqual((code, data["answer"], data["cli_turns"]), (jobs.INCOMPLETE, "First finding.", 1))

    def test_hidden_command_errors_and_truncation_are_reported(self):
        self.shell.run.return_value = dict(output="partial", stderr="missing file", exit_code=0, truncated=True)
        code, data = self.run_worker([action("shell", text="inspect"), result("FINAL_REPORT\nNo findings.")])
        self.assertEqual((code, data["tool_errors"], data["truncated_outputs"]), (jobs.INCOMPLETE, 1, 1))
        self.assertTrue(data["warnings"])

    @unittest.skipUnless(sys.platform == "darwin", "real macOS sandbox")
    def test_pipeline_error_reaches_reviewer(self):
        runtime = self.root / "runtime"
        runtime.mkdir()
        check = Workspace(runtime, self.snapshot, False).run("cat missing.txt | head -5")
        self.assertNotEqual(check["exit_code"], 0)
        self.assertIn("missing.txt", check["stderr"])

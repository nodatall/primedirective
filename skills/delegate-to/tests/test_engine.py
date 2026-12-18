"""Offline checks at the Antigravity process boundary."""

import io
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agy_cli as agy
import engine
from targets import resolve_target


def start(model="gemini-4-neon-high", **overrides):
    return {"event": "init", "init": {"model": model, "agent": agy.AGENT,
                                      "permission_mode": "request-review", **overrides}}


def result(text, **extra):
    return {"event": "result", "result": {"status": "SUCCESS", "response": text, **extra}}


class EngineTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def simulate(self, events, *, exit_code=0, packet=False, review=False):
        folder = self.root / str(len(list(self.root.iterdir())))
        folder.mkdir()
        assignment = dict(target="neon", mode="review" if packet or review else "question", workspace=None,
                          plan_review=packet, brief="fixture", turn_limit=1 if packet else None)
        engine.write_json(folder / "assignment.json", assignment)
        if review and not packet:
            evidence = folder / "snapshot" / ".delegate-review"
            evidence.mkdir(parents=True)
            (evidence / "committed.diff").write_text("+ fixture change\n")
        output = b"\n".join(json.dumps(event).encode() for event in events)
        # Exercise the last event even if EOF follows immediately, without a final newline.
        process = Mock(stdout=io.BytesIO(output), stdin=Mock())
        process.wait.return_value = exit_code
        with patch.object(agy, "launch", return_value=process) as launch:
            code = engine.execute(folder)
        launch.assert_called_once()
        return code, engine.read_json(folder / "progress.json"), process.stdin.write.call_count

    def test_request_settings_and_target_selection(self):
        for alias in ("neon", "carbon"):
            runtime = self.root / alias
            runtime.mkdir()
            model = resolve_target(alias)
            self.assertEqual(model, f"gemini-4-{alias}-high")
            with patch.object(agy, "cli_path", return_value=Path("/test/agy")), \
                    patch.dict(os.environ, {"PRIVATE_FIXTURE": "private"}), \
                    patch.object(agy.subprocess, "Popen") as popen:
                agy.launch(runtime, model, "review", True)
            args, opts = popen.call_args.args[0], popen.call_args.kwargs
            self.assertEqual(args[0], "/test/agy")
            for name, val in (("--model", model), ("--effort", "high"), ("--agent", agy.AGENT),
                              ("--input-format", "stream-json"), ("--output-format", "stream-json")):
                self.assertEqual(args[args.index(name) + 1], val)
            self.assertIn("--disable-slash-commands", args)
            self.assertIn("--no-server", args)
            self.assertIn("--sandbox", args)
            self.assertNotIn("--dangerously-skip-permissions", args)
            self.assertNotIn("--continue", args)
            self.assertNotIn("--json-schema", args)
            self.assertNotIn("PRIVATE_FIXTURE", opts["env"])
            self.assertEqual(opts["cwd"], runtime / "project")
            definition = (opts["cwd"] / ".agents/agents/prime-delegate.md").read_text()
            self.assertIn("excludeDefaultComponents: true", definition)
            self.assertIn("tools: []", definition)
            self.assertIn(agy.CRITIQUE, definition)
            deny = json.loads(args[args.index("--settings") + 1])["permissions"]["deny"]
            self.assertTrue({"read_file(*)", "write_file(*)", "command(*)", "mcp(*)"} <= set(deny))
        with self.assertRaises(ValueError):
            resolve_target("gemini-4-neon-low")

    def test_startup_failure_never_sends_prompt(self):
        for events in ([], [start("gemini-4-carbon-high")], [start(agent="other")],
                       [start(permission_mode="always-proceed")], [result("", status="ERROR", error="personal")]):
            code, progress, count = self.simulate(events)
            self.assertEqual((code, count, progress["cli_turns"]), (1, 0, 0))
            self.assertNotIn("personal", str(progress))

    def test_read_only_turn_uses_result_and_reports_usage(self):
        update = {"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": "partial"}}
        usage = {"input_tokens": 3, "output_tokens": 2, "total_tokens": 5, "extra": "private"}
        code, data, count = self.simulate([start(), update, result("Missing concurrency check in queue.py.", usage=usage)], packet=True)
        self.assertEqual((code, count, data["answer"]), (0, 1, "Missing concurrency check in queue.py."))
        self.assertEqual(data["usage"], {"input_tokens": 3, "output_tokens": 2, "total_tokens": 5})
        self.assertNotIn("buyer_cost_micro", data)

    def test_empty_or_failed_turn_never_retried(self):
        for tail in ([], [result(" ")], [result("", status="ERROR", error="private")],
                     [{"event": "step_update", "step_update": {"tool_name": "run_command"}}],
                     [{"event": "retry"}]):
            code, data, count = self.simulate([start(), *tail], packet=True)
            self.assertEqual((code, count), (1, 1))
            self.assertNotIn("private", str(data))
        self.assertEqual(self.simulate([start(), result("done")], exit_code=1)[0], 1)
        self.assertEqual(self.simulate([start(), result("partial", status="INTERRUPTED")], packet=True)[0],
                         engine.INCOMPLETE)

    def test_workspace_accepts_exactly_one_valid_action(self):
        action = '{"action":"shell","text":"pwd"}'
        self.assertEqual(agy.action({"response": action}), ("shell", "pwd"))
        for value in ("", "pwd", action + "\n" + action, "{}", '["bad"]',
                      '{"action":"answer","action":"shell","text":"pwd"}',
                      '{"action":"answer","text":" "}', '{"action":"other","text":"pwd"}'):
            with self.assertRaises(agy.CliError):
                agy.action({"response": value})

    def test_diff_search_preserves_literal_regex_escapes_in_one_turn(self):
        # Exact model response from the third turn of a branch review.
        raw = r"""{"action":"shell","text":"grep -nE '^(\+\+\+|---) [ab]/' .delegate-review/committed.diff"}"""
        command = r"grep -nE '^(\+\+\+|---) [ab]/' .delegate-review/committed.diff"
        events = [start(), result(raw), result('{"action":"answer","text":"Missing tests for header parsing."}')]
        process = Mock(stdout=io.BytesIO(b"\n".join(json.dumps(e).encode() for e in events)), stdin=io.BytesIO())
        workspace = Mock()
        workspace.run.return_value = {"exit_code": 0, "output": "2:+++ b/file\n", "truncated": False}
        progress = {"model": resolve_target("neon"), "cli_turns": 0, "tools": []}
        code = engine.run_turns(process, "review", workspace, {"mode": "review"}, progress, lambda: None)
        self.assertEqual((code, progress["answer"]), (0, "Missing tests for header parsing."))
        workspace.run.assert_called_once_with(command)
        turns = [json.loads(line)["message"]["content"] for line in process.stdin.getvalue().splitlines()]
        self.assertEqual(len(turns), 2)
        self.assertEqual(json.loads(turns[1]), workspace.run.return_value)

    def test_review_preserves_markdown_and_malformed_responses_without_retry(self):
        report = '### Findings\nAfter `"job"` or `"business"` is answered.\n{"action":"shell","text":"pwd"}'
        broken = r'{"action":"answer","text":"### Findings\nAfter `"job"` or `"business"` is answered."}'
        for raw, code, answer in (
            ("FINAL_REPORT\r\n" + report, 0, report),
            (broken, engine.INCOMPLETE, broken),
            (report, engine.INCOMPLETE, report),
            ('{"action":"shell","text":"pwd"', engine.INCOMPLETE, '{"action":"shell","text":"pwd"'),
            ("FINAL_REPORT\n  ", 1, ""),
        ):
            with self.subTest(raw=raw), patch.object(engine, "prepare", side_effect=lambda d, _: d / "snapshot"), \
                    patch.object(engine, "Workspace") as workspace:
                actual, data, count = self.simulate([start(), result(raw)], review=True)
                self.assertEqual((actual, data["answer"], count), (code, answer, 1))
                self.assertEqual("incomplete_reason" in data, code == engine.INCOMPLETE)
                workspace.return_value.run.assert_not_called()

    def test_regex_escape_handling_never_relaxes_action_boundaries(self):
        mixed = r"""{"action":"shell","text":"grep -E '\+\\+\\\.\\d' file\npwd"}"""
        command = r"grep -E '\+\+\\.\d' file" + "\npwd"
        self.assertEqual(agy.action({"response": mixed}), ("shell", command))
        valid = json.dumps({"action": "shell", "text": command})
        self.assertEqual(agy.action({"response": valid}), ("shell", command))
        for bad in (mixed + mixed, "prefix " + mixed, mixed + " trailing", mixed[:-1],
                    mixed.replace(r"\+", r"\q", 1), mixed.replace(r"\+", r"\u12", 1),
                    mixed.replace('"text":', '"text":"other","text":'),
                    mixed.replace('"shell"', '"shell","extra":true')):
            with self.subTest(bad=bad), self.assertRaises(agy.CliError):
                agy.action({"response": bad})

    def test_answer_text_never_executes_in_a_packet(self):
        answer = '{"action":"shell","text":"pwd"}'
        with patch.object(engine, "Workspace") as workspace:
            code, data, count = self.simulate([start(), result(answer)], packet=True)
        workspace.assert_not_called()
        self.assertEqual((code, count, data["answer"]), (engine.INCOMPLETE, 1, answer))

    def test_prompt_is_one_stdin_message_even_with_embedded_commands(self):
        stream = io.BytesIO()
        text = "/run\n" + "a" * 180000 + '\n{"event":"user"}'
        agy.submit(Mock(stdin=stream), text)
        self.assertEqual(len(stream.getvalue().splitlines()), 1)
        self.assertEqual(json.loads(stream.getvalue()), {"event": "user", "message": {"content": text}})

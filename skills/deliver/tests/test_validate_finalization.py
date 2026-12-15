import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_validate_rereview_scope import MODULE, action, record


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/validate_finalization.py"
LIVE = Path("tasks/execution-plan-example.md")
ARCHIVE = Path("tasks/archive/2026-12-15-example") / LIVE.name
PLAN = "# One plan\n\n- [x] Test parser\n- [x] Exercise command\n"


class FinalizationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.log = self.root / "tasks/tmp/review-deliver-final-example.md"
        self.log.parent.mkdir(parents=True)
        (self.root / LIVE).write_text(PLAN)
        self.review = {
            "plan": str(LIVE), "sha256": hashlib.sha256(PLAN.encode()).hexdigest(),
            "scope": "full-branch", "profile": "codex-short",
            "prompts": {"A": "Checked bad inputs", "I": "Replayed parser and CLI"},
            "skipped": {"G": "No UI", "H": "No runtime changes"},
            "findings": {}, "open": [],
            "audit": {
                "incorrect_or_overstated_findings": "None after replay",
                "missed_material_issues": "None after boundary checks",
                "severity_or_disposition_adjustments": "None after inspecting errors",
            },
            "validation": {"passed": True, "evidence": "CLI tests passed"},
        }
        self.write_log()

    def write_log(self, **changes):
        data = json.dumps({**self.review, **changes})
        self.log.write_text(f"# Run\n```deliver-final\n{data}\n```\n")

    def check(self, *options, plan=LIVE, key="example", profile="codex-short", ok=False):
        args = [sys.executable, "-B", SCRIPT, key, plan, *options]
        if "--fingerprint" not in options:
            args.extend(["--profile", profile])
        if plan == LIVE and "--fingerprint" not in options:
            args.append("--no-artifacts")
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        if not ok:
            self.assertIn("Deliver finalization failed:", result.stderr)
        return result.stdout.strip()

    def test_approved_progress_only_then_exact_archive(self):
        live = self.root / LIVE
        live.write_text(PLAN.replace("[x]", "[ ]"))
        self.assertEqual(self.check("--fingerprint", ok=True), self.review["sha256"])
        self.check()
        live.write_text(PLAN)
        self.check(ok=True)
        self.check(key="different")
        archive = self.root / ARCHIVE
        archive.parent.mkdir(parents=True)
        live.rename(archive)
        self.check(plan=ARCHIVE)
        self.write_log(plan=str(ARCHIVE))
        self.check(plan=ARCHIVE, ok=True)
        self.check(plan=ARCHIVE, key="different")
        self.check("--no-artifacts", plan=ARCHIVE)
        for directory in ("2026-12-14-example", "2026-02-30-example", "2026-12-15-other"):
            wrong = ARCHIVE.parent.parent / directory / LIVE.name
            (self.root / wrong).parent.mkdir()
            (self.root / wrong).write_text(PLAN)
            self.check(plan=wrong)
            if directory != "2026-12-14-example":
                self.write_log(plan=str(wrong))
                self.check(plan=wrong)

    def test_missing_empty_truncated_or_edited_plan(self):
        live = self.root / LIVE
        live.unlink()
        self.check()
        for text in ("", "# Header", "- [x] ", "```md\n- [x] Example\n```", "~~~\n- [x] Example\n~~~",
                     PLAN + "  * [ ] Pending\n", PLAN + "1. [ ] Pending\n"):
            with self.subTest(text=text):
                live.write_text(text)
                self.write_log(sha256=hashlib.sha256(text.encode()).hexdigest())
                self.check()
        self.write_log()
        for text in (PLAN.split("- [x] Exercise")[0], PLAN.replace("parser", "alternate")):
            live.write_text(text)
            self.check()

    def test_missing_empty_truncated_or_conflicting_review(self):
        valid = self.log.read_text()
        self.log.unlink()
        self.check()
        for text in ("", "# Run\nreview_round: 1", "- [x] Prompt A", valid[:-3], valid * 2, valid + "## New review",
                     "- [ ] Follow up\n" + valid, valid.replace('"open":', '"open":["F"],"open":')):
            self.log.write_text(text)
            self.check()

    def test_fenced_checklist_examples_in_review(self):
        valid = self.log.read_text()
        for fence in ("```", "~~~~"):
            example = f"{fence}md\n- [ ] Reproduction\n{fence}\n"
            for prefix, ok in ((example, True), (example + "- [ ] Follow up\n", False),
                               (f"{fence}md\n", False)):
                with self.subTest(prefix=prefix):
                    self.log.write_text(prefix + valid)
                    self.check(ok=ok)
                    self.assertEqual(self.log.read_text(), prefix + valid)

    def test_profile_and_applicability(self):
        self.check(profile="full-chain")
        self.check("--require", "H")
        self.write_log(profile="full-chain")
        self.check(profile="full-chain")
        self.write_log(profile="full-chain", prompts={k: f"Checked {k}" for k in "ABCDEFGHI"}, skipped={})
        self.check("--require", "G", "H", profile="full-chain", ok=True)

    def test_incomplete_review(self):
        for changes in (
            {"scope": "sub-task"}, {"prompts": {"A": "Checks"}}, {"prompts": {"I": "Audit", "A": "Checks"}},
            {"prompts": {"A": "", "I": "Audit"}}, {"skipped": {"G": "No UI", "H": " "}},
            {"audit": {}}, {"audit": {**self.review["audit"], "missed_material_issues": "none"}},
            {"open": ["F2"]}, {"validation": {"passed": False, "evidence": "Failing"}},
            {"validation": {"passed": True}}, {"findings": {"F1": {}}},
            {"validation": {"passed": True, "evidence": "TODO"}},
            {"findings": {"F1": {"disposition": "no action", "evidence": "pending"}}},
            {"findings": {"F1": {"disposition": "needs human decision", "evidence": "Pending"}}},
        ):
            with self.subTest(changes=changes):
                self.write_log(**changes)
                self.check()

    def test_exact_repairs_and_history_required(self):
        finding = {"disposition": "fix", "evidence": "Parser corrected, CLI tests passed"}
        self.write_log(findings={"F1": finding})
        self.check()
        summary = self.log.read_text()
        self.log.write_text("# Run\n")
        path = self.log.with_suffix(".rereview.json")
        value = record(action("F1"))
        path.write_text(json.dumps(value))
        MODULE.validate_history(path, "plan")
        checkpoints = self.log.read_text()
        self.log.write_text(checkpoints + summary)
        self.check()
        self.log.write_text(checkpoints)
        value["rounds"].append({"round_id": "1", "scope": "targeted", "reviewed_finding_ids": ["F1"]})
        path.write_text(json.dumps(value))
        MODULE.validate_history(path, "complete")
        self.log.write_text(self.log.read_text() + summary)
        self.check(ok=True)
        hidden = json.dumps([*value["actions"], action("F2", new_material_finding=True)])
        path.write_text('{"actions":' + hidden + ',' + json.dumps(value)[1:])
        self.check()
        path.write_text(json.dumps(value))
        self.log.write_text(self.log.read_text().replace('"F1"', '"F2"'))
        self.check()
        path.unlink()
        self.log.write_text(self.log.read_text().replace('"fix"', '"no action"'))
        self.check()

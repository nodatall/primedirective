import re
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = runpy.run_path(str(ROOT / "scripts/validate-skill-contracts.py"))


class DeliveryContractsTest(unittest.TestCase):
    def test_template_headings_and_fields_do_not_define_workflow_sections(self):
        text = """## Approval
```md
## Steps
pending_decision
```
plan_revision
## Review
pending_decision
"""
        errors = []
        CONTRACTS["check_section"](errors, "approval", text, "## Approval", ("plan_revision", "pending_decision"))
        self.assertEqual(errors, ["approval: ## Approval missing pending_decision"])

    def test_deliver_checks_owners_and_cleanup_independently_of_wording(self):
        read = Path.read_text
        for file, omitted, expected in (
            ("shared/references/review/finding-disposition.md", None, None),
            ("deliver/SKILL.md", "skills/deliver/references/no-artifacts.md", "PD-DELIVER-CLEANUP"),
            ("deliver/SKILL.md", "explicitly selects for this run", "PD-DELIVER-TERMINAL-GATE"),
            ("deliver/references/model-analysis.md", "explicitly authorizes", "PD-DELIVER-MODEL-ANALYSIS"),
            ("deliver/references/model-analysis.md", "Codex approval", "PD-DELIVER-MODEL-ANALYSIS"),
            ("deliver/references/no-artifacts.md", "skills/shared/references/execution/finalization-gate.md", "PD-DELIVER-CLEANUP"),
            ("deliver/references/worker-packet.md", "../SKILL.md#6-verify-each-change", "PD-DELIVER-VERIFICATION"),
            ("deliver/SKILL.md", "skills/deliver/references/worker-packet.md", "PD-DELIVER-VERIFICATION"),
            ("shared/references/review/review-protocol.md", ".local/review-rules.md", "PD-LOCAL-REVIEW-RULES"),
            ("shared/references/review/review-protocol.md", "git worktree list", "PD-LOCAL-REVIEW-RULES"),
            ("deliver/SKILL.md", "#local-review-rules", "PD-LOCAL-REVIEW-RULES"),
            ("review-chain/SKILL.md", "#local-review-rules", "PD-LOCAL-REVIEW-RULES"),
            ("deliver/SKILL.md", "Local review rules", "PD-LOCAL-REVIEW-RULES"),
            ("review-chain/SKILL.md", "Local review rules", "PD-LOCAL-REVIEW-RULES"),
        ):
            with self.subTest(file=file, omitted=omitted):
                path = ROOT / "skills" / file
                source = read(path)
                if omitted:
                    changed = source.replace(omitted, "")
                else:
                    # Reflow prose without depending on a particular sentence.
                    changed = re.sub(r"^([A-Z][a-z]+) ", r"\1  ", source, flags=re.M)
                self.assertNotEqual(source, changed)
                errors = []
                with patch.object(Path, "read_text", lambda p: changed if p == path else read(p)):
                    CONTRACTS["validate_deliver_terminal_gate"](errors)
                    CONTRACTS["validate_deliver_review_proportionality"](errors)
                self.assertEqual({error.split(":")[0] for error in errors}, {expected} if expected else set(), errors)

    def test_stamp_requires_exactly_one_revision_and_readiness_definition(self):
        path = ROOT / "skills/review-plan/SKILL.md"
        read = Path.read_text
        source = read(path)
        for field in ("plan_revision", "notes_revisions", "ready_for_implementation"):
            definition = next(line for line in source.splitlines() if line.startswith(f"- `{field}`:"))
            for copies in (0, 1, 2):
                with self.subTest(field=field, copies=copies):
                    changed = source.replace(definition, "\n".join([definition] * copies))
                    errors = []
                    with patch.object(Path, "read_text", lambda p: changed if p == path else read(p)):
                        CONTRACTS["validate_review_plan_contract"](errors)
                    self.assertEqual(bool(errors), copies != 1, errors)

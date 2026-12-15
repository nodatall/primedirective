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

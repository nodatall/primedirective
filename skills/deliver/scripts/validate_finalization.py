#!/usr/bin/env python3
"""Read-only Deliver gate for the approved plan and its final-review log."""

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

from validate_rereview_scope import (
    require_exact_keys, require_nonempty_string, unique_object, validate_completed_history,
)


AUDIT = {"incorrect_or_overstated_findings", "missed_material_issues", "severity_or_disposition_adjustments"}
TASK = re.compile(r"^[ \t]*(?:[-+*]|\d+[.)])[ \t]+\[([ xX])\](?:[ \t]+(\S.*))?[ \t]*$")


def unfenced_lines(lines: list[str], path: Path):
    fence = ""
    for index, line in enumerate(lines):
        text = line.rstrip("\r\n")
        if fence:
            if re.fullmatch(rf" {{0,3}}{fence[0]}{{{len(fence)},}}\s*", text):
                fence = ""
            continue
        opening = re.match(r" {0,3}(`{3,}|~{3,})", text)
        if opening:
            fence = opening[1]
            continue
        yield index, text
    if fence:
        raise ValueError(f"unclosed code fence in {path}")


def fingerprint(plan: Path, *, approving: bool) -> str:
    """Normalize only checkbox state so progress preserves the approved digest."""
    lines = plan.read_bytes().decode().splitlines(keepends=True)
    count = 0
    for index, text in unfenced_lines(lines, plan):
        task = TASK.match(text)
        if task:
            if not task[2] or (not approving and task[1] == " "):
                raise ValueError(f"empty or unchecked task at {plan}:{index + 1}")
            line = lines[index]
            if not line.startswith(("    ", "\t")):
                count += 1
            lines[index] = line[:task.start(1)] + "x" + line[task.end(1):]
    if not count:
        raise ValueError(f"expected a complete plan with checklist items in {plan}")
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def evidence(value, name):
    if require_nonempty_string(value, name).strip().lower() in {"none", "todo", "pending", "n/a"}:
        raise ValueError(f"include evidence or reason for {name}")


def validate_review(log: Path, plan: Path, digest: str, profile: str, required: list[str]) -> None:
    text = log.read_text(encoding="utf-8")
    block = re.search(r"^```deliver-final\n(.*?)\n```\s*\Z", text, re.M | re.S)
    if not block or text.count("```deliver-final") != 1:
        raise ValueError(f"expected one complete deliver-final block in {log}")
    for index, line in unfenced_lines(text[:block.start()].splitlines(), log):
        if re.match(r"\s*(?:[-+*]|\d+[.)])\s+\[ \]", line):
            raise ValueError(f"open checklist at {log}:{index + 1}")
    review = json.loads(block[1], object_pairs_hook=unique_object)
    if not isinstance(review, dict) or any(not isinstance(review.get(field), dict) for field in
                                           ("prompts", "skipped", "findings", "audit", "validation")):
        raise ValueError("missing or malformed review fields")
    require_exact_keys(review, {"plan", "sha256", "scope", "profile", "prompts", "skipped",
                                "findings", "open", "audit", "validation"}, "deliver-final")
    if review["plan"] != str(plan) or review["sha256"] != digest:
        raise ValueError("plan path or contents differ from the approved run")
    if review["scope"] != "full-branch" or review["profile"] != profile or review["open"] != []:
        raise ValueError("wrong review scope, profile or outstanding issues")

    prompts, skipped = review["prompts"], review["skipped"]
    sequence = "AGHI" if profile == "codex-short" else "ABCDEFGHI"
    if not set(skipped) <= set("GH") - set(required) or list(prompts) != [p for p in sequence if p not in skipped]:
        raise ValueError(f"missing, skipped or out-of-order prompts for {profile}")
    require_exact_keys(review["audit"], AUDIT, "closing audit")
    for field in ("prompts", "skipped", "audit"):
        for name, value in review[field].items():
            evidence(value, name)
    validation = review["validation"]
    require_exact_keys(validation, {"passed", "evidence"}, "validation")
    evidence(validation["evidence"], "validation evidence")
    if validation["passed"] is not True:
        raise ValueError("validation did not pass")

    repairs = set()
    for finding_id, finding in review["findings"].items():
        require_nonempty_string(finding_id, "finding ID")
        if not isinstance(finding, dict) or finding.get("disposition") not in ("fix", "residual risk", "no action"):
            raise ValueError(f"unresolved finding {finding_id}")
        evidence(finding.get("evidence"), finding_id)
        if finding["disposition"] == "fix":
            repairs.add(finding_id)
    record = log.with_suffix(".rereview.json")
    if repairs or record.exists() or "<!-- deliver-rereview" in text:
        if set(validate_completed_history(record)) != repairs:
            raise ValueError("reviewed repair IDs differ from final findings")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--fingerprint", action="store_true", help="print approval digest only")
    parser.add_argument("--no-artifacts", action="store_true")
    parser.add_argument("--profile", choices=("codex-short", "full-chain"))
    parser.add_argument("--require", nargs="+", choices=("G", "H"), default=[])
    args = parser.parse_args()
    if args.fingerprint and (args.profile or args.require or args.no_artifacts):
        parser.error("use --fingerprint alone at approval")
    if not args.fingerprint and not args.profile:
        parser.error("finalization requires --profile")

    try:
        key, plan = args.key, args.plan
        if not key or Path(key).name != key:
            raise ValueError("expected a single plan key")
        live = Path(f"tasks/execution-plan-{key}.md")
        expected = live
        if not args.no_artifacts and not (args.fingerprint and plan == live):
            day = date.fromisoformat(plan.parent.name[:10])
            expected = live.parent / "archive" / f"{day}-{key}" / live.name
        if plan != expected or plan.resolve() != plan.absolute():
            raise ValueError(f"expected the exact plan at {expected}")
        digest = fingerprint(plan, approving=args.fingerprint)
        if args.fingerprint:
            print(digest)
            return 0
        log = Path(f"tasks/tmp/review-deliver-final-{key}.md")
        validate_review(log, plan, digest, args.profile, args.require)
    except (OSError, ValueError) as exc:
        print(f"Deliver finalization failed: {exc}", file=sys.stderr)
        return 2
    print(f"Deliver evidence passed for {plan} ({digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

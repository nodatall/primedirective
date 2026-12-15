#!/usr/bin/env python3
"""Validate Deliver final-review repair scope records."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


RISK_FLAGS = {
    "architecture_or_trust_boundary",
    "cross_process_or_async_completion",
    "irreversible_mutation",
    "user_visible_output_or_diagnostics",
    "fallible_output_after_irreversible_mutation",
    "changes_approved_public_contract",
    "broad_security_or_data_integrity",
    "isolation_unproven",
    "new_material_finding",
}

APPROVED_CONTRACT_EFFECTS = {"none", "restore", "change", "uncertain"}

DIRECT_FULL_FLAGS = RISK_FLAGS - {
    "irreversible_mutation",
    "user_visible_output_or_diagnostics",
    "fallible_output_after_irreversible_mutation",
}


class RecordError(ValueError):
    pass


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise RecordError("duplicate review field")
    return result


def require_exact_keys(value: dict[str, Any], expected: set[str], label: str) -> None:
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise RecordError(f"{label} keys mismatch; missing={missing}, extra={extra}")


def require_nonempty_string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RecordError(f"{label} must be a non-empty string")
    return value


def derived_scope(flags: dict[str, bool]) -> str:
    ordered_failure = flags["fallible_output_after_irreversible_mutation"]
    mutation_output = (
        flags["irreversible_mutation"]
        and flags["user_visible_output_or_diagnostics"]
    )
    if ordered_failure and not mutation_output:
        raise RecordError(
            "fallible_output_after_irreversible_mutation requires both "
            "irreversible_mutation and user_visible_output_or_diagnostics"
        )
    direct_full = any(flags[name] for name in DIRECT_FULL_FLAGS)
    return "full" if direct_full or ordered_failure else "targeted"


def validate_approved_contract_basis(
    flags: dict[str, bool], basis: Any, label: str
) -> None:
    if not isinstance(basis, dict):
        raise RecordError(f"{label} must be an object")
    require_exact_keys(basis, {"effect", "source"}, label)
    effect = basis["effect"]
    if not isinstance(effect, str) or effect not in APPROVED_CONTRACT_EFFECTS:
        allowed = ", ".join(sorted(APPROVED_CONTRACT_EFFECTS))
        raise RecordError(f"{label}.effect must be one of: {allowed}")
    require_nonempty_string(basis["source"], f"{label}.source")

    changes_contract = flags["changes_approved_public_contract"]
    if changes_contract != (effect == "change"):
        raise RecordError(
            "changes_approved_public_contract must be true iff "
            "approved_contract_basis.effect is change"
        )
    if effect == "uncertain" and not flags["isolation_unproven"]:
        raise RecordError(
            "approved_contract_basis.effect uncertain requires isolation_unproven"
        )


def validate_record(
    record: Any,
    phase: str,
    ordinary_post_repair_full_round: str | None = None,
) -> dict[str, str]:
    if phase not in {"plan", "complete"}:
        raise RecordError("phase must be plan or complete")
    if not isinstance(record, dict):
        raise RecordError("record must be a JSON object")
    require_exact_keys(record, {"schema_version", "actions", "rounds"}, "record")
    if type(record["schema_version"]) is not int or record["schema_version"] != 3:
        raise RecordError("schema_version must be 3")

    actions = record["actions"]
    if not isinstance(actions, list) or not actions:
        raise RecordError("actions must be a non-empty array")

    required_by_id: dict[str, str] = {}
    for index, action in enumerate(actions):
        label = f"actions[{index}]"
        if not isinstance(action, dict):
            raise RecordError(f"{label} must be an object")
        require_exact_keys(
            action,
            {
                "finding_id",
                "repair_boundary",
                "approved_contract_basis",
                "risk_flags",
                "required_scope",
                "scope_rationale",
            },
            label,
        )
        finding_id = require_nonempty_string(action["finding_id"], f"{label}.finding_id")
        if finding_id in required_by_id:
            raise RecordError(f"duplicate finding_id: {finding_id}")
        require_nonempty_string(action["repair_boundary"], f"{label}.repair_boundary")
        require_nonempty_string(action["scope_rationale"], f"{label}.scope_rationale")

        flags = action["risk_flags"]
        if not isinstance(flags, dict):
            raise RecordError(f"{label}.risk_flags must be an object")
        require_exact_keys(flags, RISK_FLAGS, f"{label}.risk_flags")
        for name, value in flags.items():
            if not isinstance(value, bool):
                raise RecordError(f"{label}.risk_flags.{name} must be a boolean")

        validate_approved_contract_basis(
            flags,
            action["approved_contract_basis"],
            f"{label}.approved_contract_basis",
        )

        expected_scope = derived_scope(flags)
        if action["required_scope"] != expected_scope:
            raise RecordError(
                f"{finding_id} requires {expected_scope} rereview, "
                f"not {action['required_scope']!r}"
            )
        required_by_id[finding_id] = expected_scope

    rounds = record["rounds"]
    if not isinstance(rounds, list):
        raise RecordError("rounds must be an array")
    if phase == "plan":
        if ordinary_post_repair_full_round is not None:
            raise RecordError(
                "ordinary post-repair full round is valid only in complete phase"
            )
        if rounds:
            raise RecordError("plan-phase record must have an empty rounds array")
        return required_by_id
    if not rounds:
        raise RecordError("complete-phase record must include at least one executed round")

    reviewed_ids: set[str] = set()
    round_ids: set[str] = set()
    ordinary_round_found = False
    for index, review_round in enumerate(rounds):
        label = f"rounds[{index}]"
        if not isinstance(review_round, dict):
            raise RecordError(f"{label} must be an object")
        require_exact_keys(
            review_round,
            {"round_id", "reviewed_finding_ids", "scope"},
            label,
        )
        round_id = require_nonempty_string(review_round["round_id"], f"{label}.round_id")
        if round_id in round_ids:
            raise RecordError(f"duplicate round_id: {round_id}")
        round_ids.add(round_id)

        finding_ids = review_round["reviewed_finding_ids"]
        if (
            not isinstance(finding_ids, list)
            or not finding_ids
            or any(not isinstance(item, str) or not item for item in finding_ids)
        ):
            raise RecordError(f"{label}.reviewed_finding_ids must be non-empty strings")
        if len(set(finding_ids)) != len(finding_ids):
            raise RecordError(f"{label}.reviewed_finding_ids contains duplicates")
        unknown = sorted(set(finding_ids) - set(required_by_id))
        if unknown:
            raise RecordError(f"{label} references unknown finding IDs: {unknown}")

        expected_scope = (
            "full"
            if any(required_by_id[finding_id] == "full" for finding_id in finding_ids)
            else "targeted"
        )
        is_ordinary_full = round_id == ordinary_post_repair_full_round
        if is_ordinary_full:
            ordinary_round_found = True
            if review_round["scope"] != "full":
                raise RecordError(
                    f"{round_id} designated as ordinary post-repair full round "
                    "must have full scope"
                )
            if set(finding_ids) != set(required_by_id):
                raise RecordError(
                    f"{round_id} designated as ordinary post-repair full round "
                    "must cover every action"
                )
        elif review_round["scope"] != expected_scope:
            raise RecordError(
                f"{round_id} requires {expected_scope} rereview from its widest action, "
                f"not {review_round['scope']!r}"
            )
        reviewed_ids.update(finding_ids)

    if ordinary_post_repair_full_round is not None and not ordinary_round_found:
        raise RecordError(
            "designated ordinary post-repair full round was not found: "
            f"{ordinary_post_repair_full_round}"
        )

    missing = sorted(set(required_by_id) - reviewed_ids)
    if missing:
        raise RecordError(f"actions missing executed rereview evidence: {missing}")
    return required_by_id


MARKER = "<!-- deliver-rereview "


def checkpoint(phase: str, actions: list, rounds: list, ordinary: str | None) -> str:
    content = json.dumps([phase, actions, rounds, ordinary], sort_keys=True)
    digest = hashlib.sha256(content.encode()).hexdigest()
    metadata = [phase, len(actions), len(rounds), ordinary, digest]
    return MARKER + json.dumps(metadata) + " -->"


def validate_history(
    record_path: Path, phase: str | None = None, ordinary: str | None = None
) -> dict[str, str]:
    """Replay the log, appending a requested transition only after it validates."""
    if not record_path.name.endswith(".rereview.json"):
        raise RecordError("expected a .rereview.json record beside the final-review log")
    log = record_path.with_suffix("").with_suffix(".md")
    record = json.loads(record_path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(record, dict) or not isinstance(record.get("rounds"), list):
        raise RecordError("record must contain a rounds array")
    # Validate the envelope and unique finding IDs across batches.
    required = validate_record({**record, "rounds": []}, "plan")
    actions, rounds = record["actions"], record["rounds"]
    lines = [
        line.strip() for line in log.read_text(encoding="utf-8").splitlines()
        if "<!-- deliver-rereview" in line
    ]
    pending = None
    if phase is not None:
        current = checkpoint(phase, actions, rounds, ordinary)
        if not lines or lines[-1] != current:
            pending = current
            lines.append(current)

    completed = reviewed = planned = 0
    seen_rounds = set()
    for line in lines:
        fields = json.loads(line.removeprefix(MARKER).removesuffix(" -->"))
        if not isinstance(fields, list) or len(fields) != 5:
            raise RecordError("invalid rereview checkpoint")
        stage, end, count, exception, _ = fields
        if (
            type(end) is not int or type(count) is not int
            or (exception is not None and not isinstance(exception, str))
            or line != checkpoint(stage, actions[:end], rounds[:count], exception)
        ):
            raise RecordError("rereview checkpoint mismatch: restore prior actions and rounds")
        batch = {
            "schema_version": 3,
            "actions": actions[completed:end],
            "rounds": rounds[reviewed:count],
        }
        if stage == "plan":
            if planned != completed or count != reviewed:
                raise RecordError("complete the pending rereview before planning another")
            validate_record(batch, "plan", exception)
            planned = end
        elif stage == "complete" and end == planned:
            validate_record(batch, "complete", exception)
            for review in batch["rounds"]:
                if review["round_id"] in seen_rounds:
                    raise RecordError(f"duplicate round_id: {review['round_id']}")
                seen_rounds.add(review["round_id"])
            completed, reviewed = end, count
        else:
            raise RecordError("missing matching plan checkpoint for these repairs")

    if planned != len(actions) or reviewed != len(rounds) or (
        phase != "plan" and completed != planned
    ):
        raise RecordError("missing rereview checkpoints for actions or rounds")
    if pending:
        with log.open("a", encoding="utf-8") as stream:
            stream.write(f"\n{pending}\n")
    return required


def validate_completed_history(record_path: Path) -> dict[str, str]:
    """Verify all repair evidence without writing or accepting pending batches."""
    return validate_history(record_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("record", type=Path)
    parser.add_argument("--phase", required=True, choices=("plan", "complete"))
    parser.add_argument("--ordinary-post-repair-full-round")
    args = parser.parse_args(argv)

    try:
        required = validate_history(
            args.record, args.phase, args.ordinary_post_repair_full_round
        )
    except (OSError, ValueError) as exc:
        print(f"deliver rereview scope validation failed: {exc}", file=sys.stderr)
        return 2

    counts = {"targeted": 0, "full": 0}
    for scope in required.values():
        counts[scope] += 1
    print(
        "deliver rereview scope validation passed: "
        f"phase={args.phase} actions={len(required)} "
        f"targeted={counts['targeted']} full={counts['full']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

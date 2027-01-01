#!/usr/bin/env python3
"""Validate Prime Directive skill metadata and owned workflow contracts."""

from __future__ import annotations

import argparse
import glob
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_CONTRACTS = {
    "public-skill-metadata": "README.md; skills/*/SKILL.md",
    "architecture-guidance": "skills/shared/references/architecture/architecture-guidance.md",
    "plan-improvement": "skills/shared/references/planning/improve-plan.md",
    "deep-research": "skills/shared/references/planning/deep-research.md",
    "pro-analysis": "skills/shared/references/analysis/pro-browser-analysis.md",
    "task-file-contract": "skills/shared/references/execution/task-file-contract.md",
    "finalization-gate": "skills/shared/references/execution/finalization-gate.md",
    "review-protocol": "skills/shared/references/review/review-protocol.md",
    "review-calibration": "skills/shared/references/review/review-calibration.md",
    "finding-disposition": "skills/shared/references/review/finding-disposition.md",
    "dep-audit-checklist": "skills/shared/references/review/dep-audit-checklist.md",
    "swarm-lanes": "skills/shared/references/review/swarm-lanes.md",
    "plan-refine": "skills/plan-refine/SKILL.md",
    "review-plan": "skills/review-plan/SKILL.md",
    "skill-review": "skills/skill-review/SKILL.md",
    "reasoning-budget": "skills/shared/references/reasoning-budget.md",
}

MIRROR_CHECKS = [
    {
        "key": "plan-refine-challenge-schema",
        "error": "PD-CONTRACT-MIRROR-PLAN-REFINE",
        "owner": {"skills/plan-refine/SKILL.md"},
        "allowed": {"skills/shared/references/contract-ownership.md"},
        "single": ["previous_reviewer_round_had_blocker_or_material", "reviewer_dispositions"],
        "together": ["challenge_id", "pressure_type"],
    },
    {
        "key": "plan-refine-completion-stamp",
        "error": "PD-CONTRACT-MIRROR-PLAN-REFINE-STAMP",
        "owner": {"skills/plan-refine/SKILL.md"},
        "allowed": {
            "skills/shared/references/contract-ownership.md",
            "skills/shared/references/execution/task-file-contract.md",
        },
        "single": ["plan_refine_complete: yes", "ready_for_execution: yes"],
        "together": ["Refinement Completion Stamp", "fresh_reviewer_rounds"],
    },
    {
        "key": "deep-research-stamp-detail",
        "error": "PD-CONTRACT-MIRROR-DEEP-RESEARCH",
        "owner": {"skills/shared/references/planning/deep-research.md"},
        "allowed": {
            "skills/shared/references/analysis/pro-browser-analysis.md",
            "skills/shared/references/contract-ownership.md",
            "skills/first-principles-mode/SKILL.md",
            "skills/deliver/SKILL.md",
            "skills/shared/references/planning/generate-tasks.md",
            "skills/shared/references/planning/improve-plan.md",
            "skills/plan-refine/SKILL.md",
        },
        "single": ["evidence_bar_met: yes"],
        "together": ["Deep Research Completion Stamp", "evidence_bar_met"],
    },
    {
        "key": "pro-synthesis-stamp-detail",
        "error": "PD-CONTRACT-MIRROR-PRO",
        "owner": {"skills/shared/references/analysis/pro-browser-analysis.md"},
        "allowed": {
            "skills/shared/references/contract-ownership.md",
            "skills/deliver/SKILL.md",
            "skills/shared/references/planning/generate-tasks.md",
            "skills/shared/references/planning/improve-plan.md",
            "skills/plan-refine/SKILL.md",
        },
        "single": ["pro_synthesis_complete: yes"],
        "together": ["pro_result_read", "findings_reconciled"],
    },
    {
        "key": "finalization-baseline-detail",
        "error": "PD-CONTRACT-MIRROR-FINALIZATION",
        "owner": {"skills/shared/references/execution/finalization-gate.md"},
        "allowed": {
            "skills/shared/references/execution/task-file-contract.md",
            "skills/shared/references/contract-ownership.md",
            "skills/shared/references/review/review-protocol.md",
        },
        "single": [
            "finalization-baseline-<plan-key>",
            'git status --porcelain=v1 --untracked-files=all > "$baseline_tmp"',
        ],
        "together": [],
    },
]

INVOCATION_OVERRIDES = {
    "cleanup-merged-branches": "$cleanup-merged-branches",
}


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def fail(errors: list[str], code: str, message: str) -> None:
    errors.append(f"{code}: {message}")


def parse_front_matter_name(text: str) -> str | None:
    match = re.search(r"^---\n(.*?)\n---", text, re.S)
    if not match:
        return None
    name = re.search(r"^name:\s*(.+)$", match.group(1), re.M)
    return name.group(1).strip() if name else None


def public_tokens(text: str) -> set[str]:
    tokens: set[str] = set()
    for raw in re.findall(r"`([^`]+)`", text):
        for part in re.split(r"\s+", raw.strip()):
            cleaned = part.strip("[](),;:")
            if cleaned.startswith("--"):
                tokens.add(cleaned)
            elif re.fullmatch(r"[a-z][a-z-]*=<[^>]+>", cleaned):
                tokens.add(cleaned)
    return tokens


def declared_skill_tokens(text: str) -> set[str]:
    parts: list[str] = []
    found_supported = False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.fullmatch(r"Supported modifiers?:", line.strip()):
            found_supported = True
            for next_line in lines[i + 1 :]:
                stripped = next_line.strip()
                if not stripped:
                    continue
                if not stripped.startswith("- "):
                    break
                parts.append(stripped)
            break
    if not found_supported:
        front = re.search(r"^---\n(.*?)\n---", text, re.S)
        if front:
            description = re.search(r"^description:\s*(.+)$", front.group(1), re.M)
            if description:
                parts.append(description.group(1))
    tokens = public_tokens("\n".join(parts))
    # Non-flag request options such as plan-key=<plan-key> should be public only
    # when they appear in activation/request-context sections.
    scoped_parts: list[str] = []
    scoped = re.search(r"^(?:Required request context|Activation examples):\n(.*?)(?:\n## |\Z)", text, re.S | re.M)
    if scoped:
        scoped_parts.append(scoped.group(1))
    tokens.update(token for token in public_tokens("\n".join(scoped_parts)) if not token.startswith("--"))
    return tokens


def readme_rows() -> dict[str, str]:
    readme = (ROOT / "README.md").read_text()
    rows: dict[str, str] = {}
    in_table = False
    for line in readme.splitlines():
        if line.startswith("| Skill |"):
            in_table = True
            continue
        if not in_table:
            continue
        if line.startswith("| ---"):
            continue
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        match = re.fullmatch(r"`([^`]+)`", cells[0])
        if match:
            rows[match.group(1)] = " ".join(cells[1:])
    return rows


def validate_skill_metadata(errors: list[str]) -> None:
    if (ROOT / "skills/plan-to-goal/SKILL.md").exists():
        fail(errors, "PD-RETIRED-SKILL", "plan-to-goal must not be installed")
    for path in [ROOT / "README.md", *ROOT.glob("skills/**/*.md"), *ROOT.glob("skills/*/agents/*.yaml")]:
        if re.search(r"\b(?:plan-to-goal|goal-plan)\b", path.read_text(), re.I):
            fail(errors, "PD-RETIRED-SKILL", f"{rel(path)} references retired goal planning")

    skill_files = sorted((ROOT / "skills").glob("*/SKILL.md"))
    skills: dict[str, set[str]] = {}
    for skill_file in skill_files:
        text = skill_file.read_text()
        name = parse_front_matter_name(text)
        if not name:
            fail(errors, "PD-SKILL-FRONTMATTER", f"{rel(skill_file)} missing front matter name")
            continue
        if name != skill_file.parent.name:
            fail(errors, "PD-SKILL-NAME", f"{rel(skill_file)} name {name!r} does not match directory {skill_file.parent.name!r}")
        skills[name] = declared_skill_tokens(text)

    rows = readme_rows()
    if set(rows) != set(skills):
        missing = sorted(set(skills) - set(rows))
        extra = sorted(set(rows) - set(skills))
        if missing:
            fail(errors, "PD-README-SKILL-MISSING", f"README missing skill rows: {', '.join(missing)}")
        if extra:
            fail(errors, "PD-README-SKILL-EXTRA", f"README has unknown skill rows: {', '.join(extra)}")

    for name, expected in sorted(skills.items()):
        readme_cell = rows.get(name, "")
        actual = public_tokens(readme_cell)
        if actual != expected:
            fail(
                errors,
                "PD-README-MODIFIERS",
                f"{name}: README tokens {sorted(actual)} do not match skill tokens {sorted(expected)}",
            )


def parse_owner_table(errors: list[str]) -> dict[str, str]:
    path = ROOT / "skills/shared/references/contract-ownership.md"
    if not path.exists():
        fail(errors, "PD-CONTRACT-OWNERSHIP-MISSING", f"{rel(path)} missing")
        return {}
    rows: dict[str, str] = {}
    in_owner_inventory = False
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            in_owner_inventory = line.strip() == "## Owner Inventory"
            continue
        if not in_owner_inventory:
            continue
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 4:
            continue
        key = cells[0].strip("`")
        if key in rows:
            fail(errors, "PD-CONTRACT-DUPLICATE-KEY", f"contract_key {key!r} appears more than once in contract ownership table")
        owner = cells[1].replace("`", "")
        rows[key] = owner
    return rows


def validate_owner_paths(errors: list[str]) -> None:
    rows = parse_owner_table(errors)
    for key, expected_owner in REQUIRED_CONTRACTS.items():
        actual_owner = rows.get(key)
        if actual_owner is None:
            fail(errors, "PD-CONTRACT-KEY-MISSING", f"contract_key {key!r} missing from contract ownership table")
            continue
        if actual_owner != expected_owner:
            fail(errors, "PD-CONTRACT-OWNER-MISMATCH", f"{key}: owner_path {actual_owner!r} should be {expected_owner!r}")
        for part in [p.strip() for p in actual_owner.split(";")]:
            if not part:
                fail(errors, "PD-CONTRACT-OWNER-PARSE", f"{key}: empty owner_path segment")
                continue
            if any(ch in part for ch in "*?["):
                if not glob.glob(str(ROOT / part)):
                    fail(errors, "PD-CONTRACT-OWNER-GLOB", f"{key}: owner_path glob {part!r} matched no files")
            elif not (ROOT / part).exists():
                fail(errors, "PD-CONTRACT-OWNER-PATH", f"{key}: owner_path {part!r} does not exist")
    for key, owner in sorted(rows.items()):
        for part in [p.strip() for p in owner.split(";")]:
            if not part:
                fail(errors, "PD-CONTRACT-OWNER-PARSE", f"{key}: empty owner_path segment")
                continue
            if any(ch in part for ch in "*?["):
                if not glob.glob(str(ROOT / part)):
                    fail(errors, "PD-CONTRACT-OWNER-GLOB", f"{key}: owner_path glob {part!r} matched no files")
            elif not (ROOT / part).exists():
                fail(errors, "PD-CONTRACT-OWNER-PATH", f"{key}: owner_path {part!r} does not exist")


def scan_mirrors(include_allowed: bool = False) -> list[tuple[str, str, str, str, str]]:
    hits: list[tuple[str, str, str, str, str]] = []
    for file_path in sorted((ROOT / "skills").glob("**/*.md")):
        rel_path = rel(file_path)
        text = file_path.read_text()
        for check in MIRROR_CHECKS:
            if rel_path in check["owner"]:
                disposition = "owner"
            elif rel_path in check["allowed"]:
                disposition = "allowed_summary" if rel_path == "skills/shared/references/contract-ownership.md" else "allowed_gate/check"
            else:
                disposition = "refactor/remove"
            reasons: list[str] = []
            for token in check["single"]:
                if token in text:
                    reasons.append(token)
            together = check["together"]
            if together and all(token in text for token in together):
                reasons.append(" + ".join(together))
            for reason in reasons:
                if include_allowed or disposition == "refactor/remove":
                    hits.append((check["error"], check["key"], rel_path, reason, disposition))
    return hits


def print_inventory() -> None:
    print("# Stale Mirror Inventory")
    print()
    current_hits = scan_mirrors(include_allowed=True)
    if not current_hits:
        print("No stale-mirror hits found by the final scanner.")
        return
    print("| error_id | pattern_key | path | matched | disposition |")
    print("| --- | --- | --- | --- | --- |")
    for error_id, key, path, reason, disposition in current_hits:
        print(f"| `{error_id}` | `{key}` | `{path}` | `{reason}` | `{disposition}` |")


def validate_mirrors(errors: list[str]) -> None:
    for error_id, key, path, reason, _disposition in scan_mirrors(include_allowed=False):
        fail(errors, error_id, f"{path} matches {key} outside owner/allowlist: {reason}")


def validate_plan_refine_completion_gate(errors: list[str]) -> None:
    plan_refine = (ROOT / "skills/plan-refine/SKILL.md").read_text()
    task_file_contract = (ROOT / "skills/shared/references/execution/task-file-contract.md").read_text()

    owner_tokens = [
        "## Refinement Completion Stamp",
        "plan_refine_complete",
        "fresh_reviewer_rounds",
        "reviewer_stop_gate",
        "ready_for_execution",
        "Do not write a successful stamp until at least one fresh reviewer subagent round has completed.",
    ]
    for token in owner_tokens:
        if token not in plan_refine:
            fail(errors, "PD-PLAN-REFINE-STAMP-OWNER", f"skills/plan-refine/SKILL.md missing completion-stamp token: {token}")

    shared_gate_tokens = [
        "Refinement Completion Stamp",
        "plan_refine_complete: yes",
        "ready_for_execution: yes",
        "A short risk checklist or ad-hoc note is not a valid refinement handoff.",
    ]
    for token in shared_gate_tokens:
        if token not in task_file_contract:
            fail(errors, "PD-TASK-FILE-REFINE-GATE", f"skills/shared/references/execution/task-file-contract.md missing refine gate token: {token}")


def validate_deep_research_completion_stamp(errors: list[str]) -> None:
    deep_research = (ROOT / "skills/shared/references/planning/deep-research.md").read_text()

    code = "PD-DEEP-RESEARCH-STAMP-OWNER"
    check_section(errors, code, deep_research, "## Final Load-Bearing Falsification Pass", (
        "- `current_support_source_ids`", "- `strongest_counterevidence_or_gap`",
        "- `falsification_searches_or_sources`", "- `outcome`", "- `artifact_or_conclusion_change`",
    ))
    check_section(errors, code, deep_research, "## Finding-to-Artifact Delta", (
        "- `disposition`", "- `source_ids`", "- `disposition_reason`",
    ))
    check_section(errors, code, deep_research, "## Deep Research Completion Stamp", (
        "- `research_started_at`", "- `research_completed_at`", "- `elapsed_minutes`",
        "- `external_primary_sources_count`", "- `operator_practice_sources_count`", "- `follow_up_passes_completed`",
        "- `load_bearing_claims_checked`", "- `falsification_follow_up_passes_completed`",
        "- `conclusions_changed_by_falsification`", "- `evidence_bar_met`", "evidence_bar_met: yes",
    ))


def validate_deep_research_prompt_contract(errors: list[str]) -> None:
    skill = (ROOT / "skills/deep-research-prompt/SKILL.md").read_text()
    readme = (ROOT / "README.md").read_text()

    skill_tokens = [
        "load-bearing falsification pass",
        "identify which claims would change the recommendation if wrong",
        "search for counterevidence when needed",
        "revise the conclusion if the evidence breaks",
        "avoid over-researching non-load-bearing claims",
    ]
    for token in skill_tokens:
        if token not in skill:
            fail(errors, "PD-DEEP-RESEARCH-PROMPT-FALSIFICATION", f"skills/deep-research-prompt/SKILL.md missing token: {token}")

    readme_tokens = [
        "load-bearing falsification pass",
        "revise the conclusion when the evidence breaks",
    ]
    for token in readme_tokens:
        if token not in readme:
            fail(errors, "PD-DEEP-RESEARCH-PROMPT-README", f"README.md missing deep-research-prompt token: {token}")


def validate_clarifier_editorial_review(errors: list[str]) -> None:
    skill = (ROOT / "skills/clarifier/SKILL.md").read_text()
    readme = (ROOT / "README.md").read_text()

    skill_tokens = [
        "Return concise feedback and ideas by default.",
        "Do not produce a complete rewritten draft unless the user explicitly asks for one.",
        "When the user explicitly asks for a rewrite, return one best revision.",
        "Never produce two versions merely to satisfy a quota.",
        "## Source Material",
        "Relevant repository or filesystem material retrieved for this task.",
        "### Semantic scope lock",
        "Treat the immediate draft as the default semantic boundary for any visible rewrite.",
        "Relevance and truth are not sufficient permission.",
        "## Choose the Task Mode",
        "Use only when the user explicitly limits the request to a phrase, sentence, typo, repeated word, grammar point, or punctuation choice.",
        "Do not infer this mode merely because the source is short or appears easy.",
        "## Context Reconstruction",
        "Search only the most likely relevant files and passages.",
        "Do not claim to have searched the conversation or filesystem unless that context was actually available and inspected.",
        "## Full-Pass Dispatch Gate",
        "The parent launches two independent fresh direction workers, `faithful-thesis` and `buried-tension`",
        "Do not put the two workers behind a nested orchestrator",
        "For every Clarifier request outside Explicit local edit, including a one-line resume bullet or professional statement, dispatch the work",
        "returns concise ideas by default or one selected revision when explicitly requested",
        "The runtime gate for every explicit `$clarifier` request outside Explicit local edit requires the two parent-launched named workers and one complete visible response.",
        "It has no minimum draft length.",
        "## Bounded private direction search",
        "Require every direction to anchor itself in a source quote or source-specific fact.",
        "Wait no more than 25 seconds for the parallel wave",
        "The timebox limits waiting, not quality: never return the first synthesized draft merely because the worker wave timed out.",
        "Use only one delegated wave.",
        "Select two to four private finalists when useful, but expose only the winner unless another direction creates a material user decision.",
        "If subagents are unavailable, run the two role-separated passes privately and sequentially; do not claim that they ran in parallel.",
        "## Job-Search Context",
        "Distinguish what the project or team did from what the user personally did.",
        "## Editing Order",
        "**Fidelity:** Preserve supported facts, intended certainty, voice, and ownership.",
        "**Compression:** Remove words and clauses that add no information.",
        "## Private Refinement Gate",
        "Do not launch critic subagents.",
        "### Fidelity veto",
        "adds a proper name, metric, achievement, technology, credential, product feature, or resume keyword",
        "translates live language into networking, consulting, marketing, or resume language",
        "Do not turn language such as `my agent found this`, `kind of rabbit-holing`, or `this could be fun` into a resume pitch",
        "create a compressed challenger to the leading candidate",
        "Replace framing phrases such as `took ownership of`, `was responsible for`, `worked to`, and `made improvements to` with the main action verb",
        "reject the longer version unless it adds a distinct fact, necessary attribution, or important qualification.",
        "`Took ownership of turning` -> `Turned`",
        "Treat clauses as semantic duplicates when they describe the same work under different labels.",
        "Treat research, observations, discovery, evaluation, and product testing as one overlapping activity family",
        "Labels alone never establish that the work was distinct; the source's use of both labels is not evidence.",
        "do not preserve `user research and end-to-end product testing` as two contributions unless inspected context distinguishes them concretely.",
        "replace the pair with one umbrella activity such as product validation or keep the more informative concrete method.",
        "Require every remaining clause to add a distinct supported fact, action, method, scope detail, constraint, or result.",
        "`Faster` describes an improvement; `fast` describes the resulting quality.",
        "prefer parallel end-state adjectives such as `turned an early proof of concept into a fast, polished experience` over mixed comparative phrasing such as `faster, more polished`",
        "Preserve the comparative when the baseline or measured improvement matters.",
        "## Core Writing Rules",
        "private reverse outline",
        "Treat topic sentences, passive voice, adverbs, transitions, paragraph formulas, and thesis placement as contextual choices rather than universal rules.",
        "### Clarity and evidence checks",
        "Treat a sentence over 30 words as a prompt to check whether it should be tightened or split, not as an automatic error.",
        "`due to the fact that` -> `because`",
        "Prefer relevant, supported data to subjective adjectives, adverbs, buzzwords, or ungrounded comparisons",
        "Never invent a number to make a claim sound objective.",
        "Flag weasel words such as `nearly all`, `significantly`, `arguably`, `best`, `would help`, `might bring clarity`, or `should result in benefits`",
        "Do not remove modal language that accurately represents real uncertainty, risk, or a conditional prediction.",
        "Apply the `so what?` test",
        "Avoid unexplained jargon, acronyms, and abbreviations when they would exclude the intended reader.",
        "lead with the shortest truthful answer that fits: `yes`, `no`, a number, or `I don't know` plus what would resolve the uncertainty.",
        "## Final Quality Gate",
        "For an explicit rewrite, a direct compressed challenger cannot improve it without losing meaning.",
        "## Response Format",
        "### Default coaching or thought-development request",
        "**Ideas:** The two to five most useful decisions, directions, questions, cuts, or emphasis changes.",
        "### Explicit rewrite request",
        "**Revision:** The one best supported version within the immediate draft's semantic scope.",
        "Do not append a diagnosis of weaknesses the revision already fixed.",
        "### Explicit feedback or critique request",
        "**Feedback:** The requested material critique of the original writing.",
        "If the user asks for both revision and feedback, lead with the revision and discuss only unresolved choices, factual uncertainty, or reusable patterns.",
    ]
    for token in skill_tokens:
        if token not in skill:
            fail(errors, "PD-CLARIFIER-EDITORIAL-REVIEW", f"skills/clarifier/SKILL.md missing token: {token}")

    readme_tokens = [
        "returns concise feedback and useful directions rather than ghostwriting a finished version",
        "a complete revision requires an explicit rewrite request",
        "the parent launches `faithful-thesis` and `buried-tension` directly",
        "treats the immediate draft as a semantic boundary",
        "do not enter rewritten prose without explicit permission",
        "turn casual curiosity into a resume pitch",
        "Worker timeouts never permit returning an unchecked first synthesis",
        "compares an explicitly requested revision with a compressed challenger",
        "prefers direct action verbs over framing such as `took ownership of turning`",
        "treats long sentences as a diagnostic",
        "prefers supported data to subjective qualifiers",
        "flags evidence-masking weasel words",
        "applies a `so what?` test",
        "defines necessary jargon",
        "does not invent metrics, erase honest uncertainty",
        "or impose business-writing rules on creative prose",
    ]
    for token in readme_tokens:
        if token not in readme:
            fail(errors, "PD-CLARIFIER-README", f"README.md missing Clarifier editorial-review token: {token}")

    hook_path = ROOT / "hooks/clarifier_dispatch_gate.py"
    spec = importlib.util.spec_from_file_location("clarifier_dispatch_gate", hook_path)
    if spec is None or spec.loader is None:
        fail(errors, "PD-CLARIFIER-DISPATCH", "unable to load hooks/clarifier_dispatch_gate.py")
        return
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    short_resume_prompt = (
        "[$prime-directive:clarifier](/Volumes/Code/primedirective/skills/clarifier/SKILL.md) "
        "Drove user research and end-to-end product testing at an early-stage AI shopping startup."
    )
    if not module.explicit_request_needs_full_pass(short_resume_prompt):
        fail(errors, "PD-CLARIFIER-SHORT-DRAFT", "explicit one-line resume bullet did not enter the full pass")
    if module.explicit_request_needs_full_pass("$clarifier how does Clarifier choose directions?"):
        fail(errors, "PD-CLARIFIER-META", "meta question incorrectly entered the full pass")
    if module.LOCAL_ONLY.search("$clarifier rewrite just this phrase") is None:
        fail(errors, "PD-CLARIFIER-LOCAL", "explicit phrase-only request did not match Near-Done Mode")
    if module.requested_response_kind(short_resume_prompt) != "ideas":
        fail(errors, "PD-CLARIFIER-DEFAULT-IDEAS", "bare Clarifier draft did not select feedback-and-ideas output")
    if module.requested_response_kind("$clarifier feedback on this paragraph") != "feedback":
        fail(errors, "PD-CLARIFIER-FEEDBACK", "explicit critique did not select feedback output")
    if module.requested_response_kind("$clarifier rewrite this paragraph") != "rewrite":
        fail(errors, "PD-CLARIFIER-REWRITE", "rewrite request did not select revision output")
    if module.requested_response_kind("$clarifier feedback and rewrite this paragraph") != "rewrite":
        fail(errors, "PD-CLARIFIER-BOTH", "combined feedback and rewrite did not keep revision-first output")
    if not module.full_response_is_present("**Revision:** Turned the prototype into a fast, polished product."):
        fail(errors, "PD-CLARIFIER-ONE-REVISION", "one selected revision did not satisfy the dispatch gate")
    if not module.full_response_is_present(
        "**Ideas:** Keep the genuine curiosity and cut anything that turns it into a resume pitch.",
        "ideas",
    ):
        fail(errors, "PD-CLARIFIER-IDEAS-SHAPE", "default coaching output did not satisfy the dispatch gate")
    if module.full_response_is_present(
        "**Revision:** I built Prime Directive and reduced evaluation time from eight hours to one.",
        "ideas",
    ):
        fail(errors, "PD-CLARIFIER-SLOP-SHAPE", "unsolicited resume-style rewrite satisfied the default ideas gate")
    if module.full_response_is_present("**Plain version** A.\n\n**Alternative version** B."):
        fail(errors, "PD-CLARIFIER-OLD-SHAPE", "old two-version output incorrectly satisfied the new dispatch gate")
    if not module.full_response_is_present(
        "**Feedback:**\n\n**Reader effect:** Abstract.\n\n**Recommendation:** Use the direct verb.",
        "feedback",
    ):
        fail(errors, "PD-CLARIFIER-FEEDBACK-SHAPE", "explicit feedback output did not satisfy the dispatch gate")
    if module.agent_task_name("Agent", {"task_name": "faithful_thesis"}) != "faithful-thesis":
        fail(errors, "PD-CLARIFIER-DIRECT-WORKER", "direct faithful-thesis launch was not detected")
    exec_wrapped_worker = {
        "input": "await tools.multi_agent_v1__spawn_agent({task_name: 'buried-tension'})"
    }
    if module.agent_task_name("exec", exec_wrapped_worker) != "buried-tension":
        fail(errors, "PD-CLARIFIER-EXEC-WORKER", "exec-wrapped buried-tension launch was not detected")
    if not module.required_workers_present(
        {"faithful_thesis_launched": True, "buried_tension_launched": True}
    ):
        fail(errors, "PD-CLARIFIER-WORKER-GATE", "complete direct worker wave did not satisfy the gate")
    if module.required_workers_present({"faithful_thesis_launched": True}):
        fail(errors, "PD-CLARIFIER-MISSING-WORKER", "incomplete direct worker wave satisfied the gate")


def validate_first_principles_adversarial_council(errors: list[str]) -> None:
    first_principles = (ROOT / "skills/first-principles-mode/SKILL.md").read_text()
    rubric = (ROOT / "skills/first-principles-mode/references/analysis-rubric.md").read_text()
    readme = (ROOT / "README.md").read_text()

    skill_tokens = [
        "default adversarial council",
        "Start with independent lane memos",
        "Use 3-5 lanes",
        "claim, decisive evidence, strongest counterevidence",
        "Run two rebuttal rounds by default.",
        "Run a third rebuttal round only when",
        "leading explanation, confidence band, decisive evidence gap, or next verification step",
        "Preserve serious minority reports",
        "internal evidence matrix",
        "load-bearing claims",
        "compact Council Audit Summary only when",
        "Do not include a debate transcript.",
    ]
    for token in skill_tokens:
        if token not in first_principles:
            fail(errors, "PD-FIRST-PRINCIPLES-COUNCIL", f"skills/first-principles-mode/SKILL.md missing adversarial-council token: {token}")

    rubric_tokens = [
        "run the default adversarial council",
        "Start with independent lane memos",
        "Require rebuttal rounds.",
        "Use two rebuttal rounds by default",
        "Synthesize from an internal evidence matrix",
        "load-bearing claims",
        "Council Audit Summary only when",
        "parallel memos without rebuttal",
    ]
    for token in rubric_tokens:
        if token not in rubric:
            fail(errors, "PD-FIRST-PRINCIPLES-COUNCIL-RUBRIC", f"skills/first-principles-mode/references/analysis-rubric.md missing adversarial-council token: {token}")

    readme_tokens = [
        "default adversarial council",
        "independent lanes and rebuttal rounds",
        "load-bearing claims",
    ]
    for token in readme_tokens:
        if token not in readme:
            fail(errors, "PD-FIRST-PRINCIPLES-COUNCIL-README", f"README.md missing first-principles council token: {token}")


def check_section(errors: list[str], code: str, text: str, heading: str, required: tuple[str, ...]) -> str:
    """Check the named Markdown section, including its subheadings."""
    text = re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", "", text, flags=re.M | re.S)
    level = len(heading) - len(heading.lstrip("#"))
    match = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)", text, re.M | re.S)
    section = match.group(1) if match else ""
    if not section:
        fail(errors, code, f"missing section {heading}")
    else:
        for token in required:
            if token not in section:
                fail(errors, code, f"{heading} missing {token}")
    return section


def validate_deliver_terminal_gate(errors: list[str]) -> None:
    deliver = (ROOT / "skills/deliver/SKILL.md").read_text()
    finalization_gate = (ROOT / "skills/shared/references/execution/finalization-gate.md").read_text()
    readme = (ROOT / "README.md").read_text()
    deliver_agent = (ROOT / "skills/deliver/agents/openai.yaml").read_text()
    plan_format = (ROOT / "skills/deliver/references/plan-format.md").read_text()

    protocol = (ROOT / "skills/shared/references/review/review-protocol.md").read_text()
    check_section(errors, "PD-DELIVER-BRANCH", deliver, "### 1. Check The Repo And Branch", (
        "git branch --show-current", "non-base branch", "worktree", "detached", "baseline", "review-protocol.md",
    ))
    check_section(errors, "PD-DELIVER-BRANCH", protocol, "## Full-branch comparison", (
        "branch_base_ref", "branch_base_commit", "comparison_commit", "git rev-parse --verify",
        "git merge-base --all", "git diff", "--untracked-files=all",
    ))
    if "origin/main" in protocol or re.search(r"git (?:push|rebase) |gh pr create", protocol):
        fail(errors, "PD-DELIVER-BRANCH", "shared review must not assume main, publish or rebase")

    check_section(errors, "PD-DELIVER-APPROVAL", deliver, "## Approval And Resume", (
        "review-deliver-final-<plan-key>.md", "pending_decision", "plan_revision", "notes_revisions",
        "artifact_inventory", "options", "--fast", "$review-plan", "ready_for_implementation: yes",
        "rebase", "push", "$ship-branch",
    ))
    check_section(errors, "PD-DELIVER-REFINED-PLAN", deliver, "### 4. Refine And Get Approval", (
        "Plain-Language Review", "linked implementation notes", "Open question:", "--fast", "$review-plan",
    ))
    gates = check_section(errors, "PD-DELIVER-TERMINAL-GATE", deliver, "### 3. Run Optional Gates", (
        "--deep-research", "research-plan-<plan-key>.md", "evidence_bar_met: yes",
        "--pro-analysis", "pro-analysis-<plan-key>.md", "pro_synthesis_complete: yes",
        "--neon-analysis", "--carbon-analysis", "references/model-analysis.md", "explicitly selects for this run",
        "`pending`", "plan_revision", "notes_revisions", "job ID", "waiver",
    ))
    check_section(errors, "PD-DELIVER-MODEL-ANALYSIS", deliver, "## Files", (
        "tasks/tmp/neon-analysis-<plan-key>.md", "tasks/tmp/carbon-analysis-<plan-key>.md",
    ))
    model_analysis = (ROOT / "skills/deliver/references/model-analysis.md").read_text()
    check_section(errors, "PD-DELIVER-MODEL-ANALYSIS", model_analysis, "# Deliver model analysis", (
        "`--neon-analysis` | `neon`", "`--carbon-analysis` | `carbon`",
        "explicitly authorizes", "one read-only review", "Google Gemini", "Antigravity",
        "linked implementation notes", "relevant source excerpts", "private repository material",
        "secrets", "credentials", "unrelated", "plan_review: true", "without workspace tools",
        "without a separate confirmation", "Codex approval",
    ))
    if gates.find("evidence_bar_met: yes") > gates.find("pro_synthesis_complete: yes"):
        fail(errors, "PD-DELIVER-TERMINAL-GATE", "research must precede Pro analysis")
    check_section(errors, "PD-DELIVER-TERMINAL-GATE", deliver, "### 7. Run Final Review", (
        "review-protocol.md", "comparison commit", "full-branch", "rereview-scope-record.md",
    ))
    check_section(errors, "PD-DELIVER-TERMINAL-GATE", deliver, "### 8. Archive And Finalize", (
        "--no-artifacts", "tasks/archive/", "execution-plan-<plan-key>.md", "implementation-notes-<plan-key>.md",
        "ui-mockup-<plan-key>.html", "finalization-gate.md", "unchecked",
    ))
    check_section(errors, "PD-DELIVER-PLAN-FORMAT", plan_format, "## Refined Execution Plan", (
        "skills/shared/references/plain-language.md", "Open question:", "Deliver implementation instruction:",
    ))
    check_section(errors, "PD-DELIVER-PLAN-FORMAT", plan_format, "## Plain-Language Review", (
        "cut pass", "acceptance criteria", "stop conditions", "linked implementation notes",
    ))
    check_section(errors, "PD-DELIVER-PLAN-FORMAT", plan_format, "## Linked Implementation Notes", (
        "](implementation-notes-<plan-key>.md)", "authoritative guide", "source links",
    ))

    plan_template = re.search(r"```md\n(.*?)\n```", plan_format, re.DOTALL)
    if plan_template is None:
        fail(errors, "PD-DELIVER-PLAN-TEMPLATE", "Deliver plan format is missing its Markdown template")
    else:
        template = plan_template.group(1).strip()
        footer = template.split("Deliver implementation instruction:\n")
        if (len(footer) != 2 or "\n" in footer[1] or "`$deliver`" not in footer[1]
                or "authorized" not in footer[1] or "approved execution plan" in footer[1]):
            fail(errors, "PD-DELIVER-PLAN-TEMPLATE", "end the template with one conditional Deliver footer")
        for boilerplate in ("Please review this before I start", "Tell me what is wrong, missing, or out of order", "Fast mode note:"):
            if boilerplate in template:
                fail(errors, "PD-DELIVER-PLAN-TEMPLATE", "Keep review and mode boilerplate in chat, not the plan template")

    pro_reference = (ROOT / "skills/shared/references/analysis/pro-browser-analysis.md").read_text()
    task_file_contract = (ROOT / "skills/shared/references/execution/task-file-contract.md").read_text()
    check_section(errors, "PD-DELIVER-PRO-ANALYSIS", pro_reference, "## Browser Driver", (
        "Chrome", "Computer Use", "about:blank", "https://chatgpt.com/", "Playwright", "pro_synthesis_complete",
    ))
    check_section(errors, "PD-DELIVER-PRO-ANALYSIS", pro_reference, "## Pro Selection Gate", (
        "legacy-combined", "split-controls", "`Pro Extended`", "`Extended Pro`", "`Power`",
        "maximum", "`5 of 5`", "`Extra High`", "`4 of 5`", "Computer Use", "pro_model_selected: yes",
    ))
    check_section(errors, "PD-DELIVER-PRO-ANALYSIS-README", readme, "## Optional ChatGPT Pro Analysis", (
        "`Pro Extended`", "`Extended Pro`", "`Power`", "`5 of 5`", "`Extra High`", "`4 of 5`",
        "Computer Use", "pro_synthesis_complete: yes",
    ))
    if re.search(r"only when (?:a )?visible (?:ChatGPT )?model label", pro_reference, re.I):
        fail(errors, "PD-DELIVER-PRO-ANALYSIS", "do not restore a model-label-only Pro gate")
    check_section(errors, "PD-DELIVER-PRO-ANALYSIS", pro_reference, "## Deliver Gates", (
        "$deliver --deep-research --pro-analysis", "evidence_bar_met: yes", "tasks/execution-plan-<plan-key>.md",
        "linked implementation notes", "tasks/tmp/pro-analysis-<plan-key>.md", "pro_synthesis_complete: yes",
    ))
    deep_reference = (ROOT / "skills/shared/references/planning/deep-research.md").read_text()
    for token in ("skills/deliver/references/plan-format.md", "linked implementation notes", "Finding-to-Artifact Delta"):
        if token not in deep_reference:
            fail(errors, "PD-DELIVER-IMPLEMENTATION-NOTES", f"deep-research.md missing {token}")
    check_section(errors, "PD-DELIVER-PRO-ANALYSIS", task_file_contract, "## Modifier Ownership", (
        "--deep-research", "--pro-analysis", "$deliver", "$first-principles-mode", "$repo-sweep",
    ))
    check_section(errors, "PD-DELIVER-README", readme, "### `$deliver`", (
        "--fast", "--no-artifacts", "--deep-research --pro-analysis", "implementation approval", "local commits",
    ))
    for token in ("$deliver", "--deep-research", "--pro-analysis", "--neon-analysis", "--carbon-analysis",
                  "--fast", "--no-artifacts", "approval"):
        if token not in deliver_agent:
            fail(errors, "PD-DELIVER-AGENT-PROMPT", f"Deliver default prompt missing {token}")
    check_section(errors, "PD-DELIVER-FINALIZATION-GATE", finalization_gate, "## Deliver evidence", (
        "review-deliver-final-<plan-key>.md", "validate_finalization.py", "--fingerprint", "--no-artifacts",
        "commit", "repeat", "handoff",
    ))
    check_section(errors, "PD-DELIVER-CLEANUP", finalization_gate, "## Deliver With `--no-artifacts`", (
        "artifact_inventory", "cleanup_ready", "resume", "skills/deliver/references/no-artifacts.md",
    ))
    check_section(errors, "PD-DELIVER-CLEANUP", deliver, "## Load The Right References", (
        "skills/deliver/references/no-artifacts.md", "--no-artifacts",
    ))
    cleanup = (ROOT / "skills/deliver/references/no-artifacts.md").read_text()
    check_section(errors, "PD-DELIVER-CLEANUP", cleanup, "## After Successful Completion", (
        "skills/shared/references/execution/finalization-gate.md", "--no-artifacts",
    ))
    if not (ROOT / "skills/deliver/scripts/validate_finalization.py").is_file():
        fail(errors, "PD-DELIVER-FINALIZATION-GATE", "missing Deliver finalization validator")


def validate_review_plan_contract(errors: list[str]) -> None:
    review_plan_path = ROOT / "skills/review-plan/SKILL.md"
    if not review_plan_path.exists():
        fail(errors, "PD-REVIEW-PLAN", "skills/review-plan/SKILL.md missing")
        return

    review_plan = review_plan_path.read_text()
    readme = (ROOT / "README.md").read_text()
    deliver = (ROOT / "skills/deliver/SKILL.md").read_text()

    resolution = check_section(errors, "PD-REVIEW-PLAN-RESOLUTION", review_plan, "## Plan Resolution", (
        "tasks/execution-plan-<plan-key>.md", "plan-key=<plan-key>", "current-thread", "tasks/archive/**",
    ))
    order = ["explicit", "plan-key=<plan-key>", "current-thread", "exactly one", "more than one"]
    positions = [resolution.find(token) for token in order]
    if -1 in positions or positions != sorted(positions):
        fail(errors, "PD-REVIEW-PLAN-RESOLUTION", "resolve path, key, thread, then inference or ambiguity")

    check_section(errors, "PD-REVIEW-PLAN-NO-IMPLEMENTATION", review_plan, "## Scope Boundaries", (
        "tasks/execution-plan-<plan-key>.md", "tasks/implementation-notes-<plan-key>.md",
        "tasks/tmp/review-plan-<plan-key>.md", "--approval-gate", "implementation source code", "tests",
        "migrations", "README or shared contract references", "approve implementation separately",
    ))
    check_section(errors, "PD-REVIEW-PLAN-APPROVAL-GATE", review_plan, "## Workflow", (
        "pending_decision", "--approval-gate", "proposal revisions", "read-only", "fresh reviewer",
        "first-principles adversarial council", "rebuttal", "Plain-Language Review", "8 rounds",
        "safe_auto_fix", "needs_user_decision", "unsafe_to_auto_fix",
    ))
    check_section(errors, "PD-REVIEW-PLAN-RETENTION", review_plan, "## Retention And Cleanup", (
        "--approval-gate", "proposed fixes", "unresolved", "finalization", "preservation",
    ))
    stamp = check_section(errors, "PD-REVIEW-PLAN", review_plan, "## Review Plan Completion Stamp", (
        "approval_gate_proposed_fixes", "clean_reviewer_round", "no_unresolved_blocker_or_material",
        "review_plan_complete: no", "ready_for_implementation: no", "implementation_started: no",
    ))
    fields = re.findall(r"^- `([a-z_]+)`:", stamp, re.M)
    for field in (
        "plan_key", "plan_path", "plan_revision", "notes_revisions", "approval_gate", "rounds_run",
        "fresh_reviewer_rounds", "fresh_council_rounds", "all_objections_dispositioned", "stop_reason",
        "reviewer_stop_gate", "implementation_started", "review_plan_complete", "ready_for_implementation",
        "council_lanes_run", "rebuttal_rounds_run", "safe_auto_fixes_applied", "proposed_fixes_written",
        "execution_plan_edited",
    ):
        if fields.count(field) != 1:
            fail(errors, "PD-REVIEW-PLAN", f"expected one stamp definition for {field}")
    if "ready_for_deliver_implementation" in review_plan:
        fail(errors, "PD-REVIEW-PLAN", "use only ready_for_implementation for readiness")
    check_section(errors, "PD-REVIEW-PLAN-README", readme, "### `$review-plan`", (
        "--approval-gate", "tasks/tmp/review-plan-<plan-key>.md", "implementation",
    ))
    for token in ("skills/review-plan/SKILL.md", "tasks/tmp/review-plan-<plan-key>.md", "ready_for_implementation: yes"):
        if token not in deliver:
            fail(errors, "PD-REVIEW-PLAN-DELIVER", f"Deliver missing {token}")

    forbidden_skill_patterns = [
        "continue directly into implementation",
        "start implementation after review",
        "invoke `$deliver` implementation",
    ]
    for token in forbidden_skill_patterns:
        if token in review_plan:
            fail(errors, "PD-REVIEW-PLAN-NO-IMPLEMENTATION", f"skills/review-plan/SKILL.md contains implementation-start wording: {token}")


def validate_bounded_adversarial_priors(errors: list[str]) -> None:
    review_protocol = (ROOT / "skills/shared/references/review/review-protocol.md").read_text()
    review_chain = (ROOT / "skills/review-chain/SKILL.md").read_text()
    merge_review = (ROOT / "skills/merge-review/SKILL.md").read_text()
    merge_rubric = (ROOT / "skills/merge-review/references/merge-readiness-rubric.md").read_text()
    review_plan = (ROOT / "skills/review-plan/SKILL.md").read_text()
    contract_ownership = (ROOT / "skills/shared/references/contract-ownership.md").read_text()
    readme = (ROOT / "README.md").read_text()

    review_protocol_tokens = [
        "## Bounded adversarial priors",
        "bug_prior",
        "smaller_delta",
        "skeptic_falsifier",
        "must end in one of these outcomes",
        "a concrete verification pivot naming the smallest useful probe",
        "`no action` with the falsifying evidence",
        "Do not run unbounded \"keep looking until you find a bug\" loops.",
        "Do not invent findings to satisfy an adversarial prompt.",
        "run the bounded adversarial-prior checks: bug_prior, smaller_delta, and skeptic_falsifier",
        "## Final Review-Quality Check",
        "incorrect_or_overstated_findings",
        "missed_material_issues",
        "severity_or_disposition_adjustments",
        "the closing audit must attack the review itself",
        "Final review-quality check recorded when required",
    ]
    for token in review_protocol_tokens:
        if token not in review_protocol:
            fail(errors, "PD-BOUNDED-ADVERSARIAL-PRIORS", f"skills/shared/references/review/review-protocol.md missing token: {token}")

    consumer_tokens = [
        (
            "skills/review-chain/SKILL.md",
            review_chain,
            "Include the bounded adversarial-prior checks from `review-protocol.md` during Prompt A",
        ),
        (
            "skills/merge-review/SKILL.md",
            merge_review,
            "Include the rubric's bounded adversarial-prior checks before declaring a branch merge-ready.",
        ),
        (
            "skills/merge-review/references/merge-readiness-rubric.md",
            merge_rubric,
            "## Bounded Adversarial Priors",
        ),
        (
            "skills/merge-review/references/merge-readiness-rubric.md",
            merge_rubric,
            "Do not keep searching until a bug is found.",
        ),
        (
            "skills/review-plan/SKILL.md",
            review_plan,
            "Include a smaller-delta challenge and a skeptic/falsifier check",
        ),
        (
            "skills/shared/references/contract-ownership.md",
            contract_ownership,
            "bounded adversarial-prior checks",
        ),
        (
            "README.md",
            readme,
            "It includes bounded adversarial-prior checks, but remains report-first by default.",
        ),
        (
            "README.md",
            readme,
            "require evidence, a verification pivot, or `no action` with falsifying evidence instead of inventing a finding",
        ),
    ]
    for path, text, token in consumer_tokens:
        if token not in text:
            fail(errors, "PD-BOUNDED-ADVERSARIAL-PRIORS-CONSUMER", f"{path} missing token: {token}")


def validate_deliver_review_proportionality(errors: list[str]) -> None:
    deliver = (ROOT / "skills/deliver/SKILL.md").read_text()
    packet = (ROOT / "skills/deliver/references/worker-packet.md").read_text()
    disposition = (ROOT / REQUIRED_CONTRACTS["finding-disposition"]).read_text()
    protocol = (ROOT / REQUIRED_CONTRACTS["review-protocol"]).read_text()
    scope_path = "skills/deliver/references/rereview-scope-record.md"
    scope = (ROOT / scope_path).read_text()

    code = "PD-LOCAL-REVIEW-RULES"
    review_chain = (ROOT / "skills/review-chain/SKILL.md").read_text()
    check_section(errors, code, protocol, "## Local review rules", (
        ".local/review-rules.md", "git worktree list --porcelain -z", "rereview",
        "**Checked**", "**Failed**", "**Unverified**",
    ))
    for skill, dispatch, report in (
        (deliver, "### 7. Run Final Review", "## Handoffs"),
        (review_chain, "## Workflow", "## Output"),
    ):
        check_section(errors, code, skill, dispatch, ("review-protocol.md#local-review-rules",))
        check_section(errors, code, skill, report, ("Local review rules",))

    check_section(errors, "PD-DELIVER-VERIFICATION", deliver, "### 5. Implement The Whole Plan", (
        "mechanical", "worker-packet.md", "finding-disposition.md", "test_disposition", "Verify Each Change",
        "independent items in parallel", "one writer", "combined diff",
    ))
    check_section(errors, "PD-DELIVER-VERIFICATION", deliver, "### 6. Verify Each Change", (
        "parser", "downstream", "lifecycle", "waiters", "lock", "recovery", "verification-pivot.md",
    ))
    check_section(errors, "PD-DELIVER-VERIFICATION", packet, "# Deliver Worker Packet", (
        "agent-routing.md", "../SKILL.md#6-verify-each-change",
        "mutable resources", "parser", "lifecycle", "test_disposition",
    ))

    code = "PD-DELIVER-REVIEW-PROPORTIONALITY"
    check_section(errors, code, disposition, "## Deliver Test Value", (
        "test_disposition", "`permanent`", "`table_case`", "`probe_only`", "`no_test`",
    ))
    check_section(errors, code, deliver, "### Fixed Scope After These Checks", (
        "attestation", "review-protocol.md",
    ))
    check_section(errors, code, deliver, "### 7. Run Final Review", (
        "independent", "deliver-final", "plan-phase", "complete-phase",
    ))
    check_section(errors, code, protocol, "## Deliver final-review remediation rereviews", (
        "attestation", "base commit", "tree", "diff", "prompt profile", "fresh reviewer", "audit",
        "repair authorization", "stop boundary", "rereview_scope", "targeted", "full", "Prompt H",
        "widest", scope_path,
    ))
    check_section(errors, code, protocol, "### Deliver final review log", (
        "`prompts`", "`skipped`", "`findings`", "`open`",
    ))

    code = "PD-DELIVER-REREVIEW-SCOPE-GATE"
    check_section(errors, code, scope, "## Record Each Repair", (
        "schema_version: 3", "finding_id", "repair_boundary", "approved_contract_basis",
        "risk_flags", "required_scope", "scope_rationale",
    ))
    check_section(errors, code, scope, "## Validate Before Rereview", ("actions", "rounds", "checkpoint"))
    check_section(errors, code, scope, "## Validate After Rereview", (
        "round_id", "reviewed_finding_ids", "scope", "new_material_finding",
    ))
    # The Deliver CLI tests exercise the validator itself. Check the documented entry points here.
    script = "scripts/validate_rereview_scope.py"
    if not (ROOT / "skills/deliver" / script).is_file():
        fail(errors, code, f"missing {script}")
    for option in ("--phase plan", "--phase complete", "--ordinary-post-repair-full-round"):
        if not any(script in line and option in line for line in scope.splitlines()):
            fail(errors, code, f"missing repair command for {option}")


def validate_architecture_guidance(errors: list[str]) -> None:
    reference = (ROOT / "skills/shared/references/architecture/architecture-guidance.md").read_text()
    deliver = (ROOT / "skills/deliver/SKILL.md").read_text()
    review_chain = (ROOT / "skills/review-chain/SKILL.md").read_text()
    repo_sweep = (ROOT / "skills/repo-sweep/SKILL.md").read_text()
    contract_ownership = (ROOT / "skills/shared/references/contract-ownership.md").read_text()
    agents = (ROOT / "AGENTS.md").read_text()

    reference_tokens = [
        "## Boundary-Affecting Work",
        "Small local edits inside one existing boundary are not boundary-affecting.",
        "## Non-Trivial Repo Signal",
        "## Architecture Doctrine",
        "## Architecture Document Template",
        "docs/ARCHITECTURE.md",
        "Accepted Deviations",
        "Do not build or require a universal cross-stack architecture validator from this reference.",
    ]
    for token in reference_tokens:
        if token not in reference:
            fail(errors, "PD-ARCHITECTURE-REFERENCE", f"skills/shared/references/architecture/architecture-guidance.md missing token: {token}")

    consumer_checks = [
        ("skills/deliver/SKILL.md", deliver, "before planning or implementing boundary-affecting work"),
        ("skills/review-chain/SKILL.md", review_chain, "forbidden dependency edges"),
        ("skills/repo-sweep/SKILL.md", repo_sweep, "label those findings as inferred rather than contract drift"),
    ]
    for path, text, local_token in consumer_checks:
        for token in ["skills/shared/references/architecture/architecture-guidance.md", "docs/ARCHITECTURE.md", local_token]:
            if token not in text:
                fail(errors, "PD-ARCHITECTURE-CONSUMER", f"{path} missing architecture token: {token}")

    ownership_token = "`architecture-guidance` | `skills/shared/references/architecture/architecture-guidance.md`"
    if ownership_token not in contract_ownership:
        fail(errors, "PD-ARCHITECTURE-OWNERSHIP", f"skills/shared/references/contract-ownership.md missing token: {ownership_token}")

    agents_token = "Before boundary-affecting work, read `docs/ARCHITECTURE.md` when it exists."
    if agents_token not in agents:
        fail(errors, "PD-ARCHITECTURE-AGENTS", f"AGENTS.md missing architecture token: {agents_token}")


def validate_ship_branch(errors: list[str]) -> None:
    skill = (ROOT / "skills/ship-branch/SKILL.md").read_text()
    readme = (ROOT / "README.md").read_text()

    skill_tokens = [
        "name: ship-branch",
        "Invoke explicitly with `$ship-branch`",
        "Use `$cleanup-merged-branches` for broad cleanup scans.",
        "If there are unstaged, staged, or untracked changes, print a compact summary before doing anything",
        "Ask the user whether to commit the changes or stash them.",
        "Do not auto-commit, auto-stage, or auto-stash dirty work.",
        "Compare the branch to the resolved base with `git log --oneline <base>..HEAD`.",
        "Use `git push -u origin <current-branch>`.",
        "Use `gh pr view --head <current-branch>` to find an existing PR.",
        "Use a normal ready PR by default because this skill's purpose is to merge.",
        "If required checks are pending or queued, keep checking until all required checks pass or any check fails.",
        "If required checks fail, inspect the failed check output with `gh pr checks`, `gh run view --log-failed`, or the check URL.",
        "During the failed-check repair loop, commit only agent-made fixes for failed PR checks after verifying the branch was clean before the fix",
        "Merge with the repo's normal merge path.",
        "Delete the local shipped branch with `git branch -d <branch>`.",
        "Never use `git branch -D`.",
        "Never run `git reset --hard`.",
        "Never delete local or remote branches until the PR merge is confirmed.",
    ]
    for token in skill_tokens:
        if token not in skill:
            fail(errors, "PD-SHIP-BRANCH", f"skills/ship-branch/SKILL.md missing token: {token}")

    readme_tokens = [
        "`ship-branch` | Use `$ship-branch` when the current feature branch should be pushed",
        "Use `$ship-branch` when the current feature branch should be pushed, PR'd, merged, deleted locally/remotely, and the checkout returned to the base branch.",
        "Finishes the current feature branch.",
    ]
    for token in readme_tokens:
        if token not in readme:
            fail(errors, "PD-SHIP-BRANCH-README", f"README.md missing ship-branch token: {token}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory-only", action="store_true", help="print stale-mirror inventory and exit")
    args = parser.parse_args()

    if args.inventory_only:
        print_inventory()
        return 0

    errors: list[str] = []
    validate_skill_metadata(errors)
    validate_owner_paths(errors)
    validate_plan_refine_completion_gate(errors)
    validate_deep_research_completion_stamp(errors)
    validate_deep_research_prompt_contract(errors)
    validate_clarifier_editorial_review(errors)
    validate_first_principles_adversarial_council(errors)
    validate_deliver_terminal_gate(errors)
    validate_review_plan_contract(errors)
    validate_bounded_adversarial_priors(errors)
    validate_deliver_review_proportionality(errors)
    validate_architecture_guidance(errors)
    validate_ship_branch(errors)
    validate_mirrors(errors)

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("skill contract validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

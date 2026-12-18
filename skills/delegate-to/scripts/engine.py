"""Run one supervised Antigravity conversation and its authorized local checks."""

from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import agy_cli as agy
from jobs import INCOMPLETE, read_json, write_json
from plan_packet import build_packet
from review_files import ReviewFiles, assessment_problem
from scope import GrantError, prepare
from targets import resolve_target
from workspace import Workspace


def incomplete(progress, reason):
    progress["last_event"] = "incomplete review"
    progress["incomplete_reason"] = reason
    return INCOMPLETE


def warn(progress, message):
    warnings = progress.setdefault("warnings", [])
    if message not in warnings:
        warnings.append(message)


def record_tool(directory, progress, kind, request, outcome):
    progress["tool_count"] = progress.get("tool_count", 0) + 1
    if outcome["exit_code"] or outcome.get("stderr"):
        progress["tool_errors"] = progress.get("tool_errors", 0) + 1
        warn(progress, "Some checks failed or wrote diagnostics. Verify coverage against the tool log.")
    if outcome["truncated"]:
        progress["truncated_outputs"] = progress.get("truncated_outputs", 0) + 1
        warn(progress, "Some tool outputs were truncated. Check follow-up reads.")
    if directory:
        item = {"turn": progress["cli_turns"], "tool": kind, "request": request,
                "exit_code": outcome["exit_code"], "truncated": outcome["truncated"],
                "output_tail": outcome["output"][-2048:], "stderr": outcome.get("stderr", "")[-2048:]}
        with (directory / "tools.jsonl").open("a") as stream:
            stream.write(json.dumps(item) + "\n")


def receive(process, progress, save, directory):
    # A stream is only evidence. Never parse fragments as executable actions.
    partial = directory / "response.partial" if directory else None
    with (partial.open("wb", buffering=0) if partial else nullcontext()) as stream:
        def append(text):
            if stream:
                stream.write(text.encode("utf-8", errors="replace"))

        result = agy.read_result(process, progress, save, append)
    response = result.get("response")
    if isinstance(response, str) and response.strip():
        # Checkpoint the original before interpreting it, even if shutdown
        # or decoding fails. A confirmed tool request supersedes this below.
        progress.update(answer=response, report_state="unparsed")
        save()
        if partial:
            partial.unlink(missing_ok=True)
    return result


def run_turns(process, prompt, workspace, assignment, progress, save, directory=None, files=None):
    agy.verify_start(process, progress["model"])
    progress["model_confirmed"] = True
    review = assignment["mode"] == "review"
    # A bridge already running during plugin refresh can still write the old key.
    limit = assignment.get("turn_limit", assignment.get("request_limit"))
    recent = []
    while True:
        progress["cli_turns"] += 1
        progress["last_event"] = "submitting turn"
        save()
        agy.submit(process, prompt)
        if files:
            progress["coverage"] = files.coverage()
            save()
        result = receive(process, progress, save, directory)
        response = result.get("response")
        if result.get("status") != "SUCCESS" or result.get("error"):
            if progress.get("answer") and review:
                progress["report_state"] = "partial"
                return incomplete(progress, "Antigravity stopped before the review completed")
            raise agy.CliError("Antigravity did not complete the turn. Check agy usage and sign-in")
        if workspace is None:
            kind, text = "answer", response
        else:
            try:
                kind, text = agy.action(result, review=review)
            except agy.CliError:
                if not review or not progress.get("answer"):
                    raise
                return incomplete(progress, "Unrecognized review format. Inspect the raw response as text only.")
        if kind == "answer":
            if not isinstance(text, str) or not text.strip():
                progress.update(answer="", report_state="empty")
                raise agy.CliError("Antigravity returned no answer")
            progress.update(answer=text, report_state="received", last_event="answer received")
            if review:
                problem = assessment_problem(text)
                if files and progress["coverage"]["next_required_page"]:
                    problem = "One or more requested diff pages were never delivered"
                elif files and not files.diffs and not files.read_paths:
                    problem = "No selected file content was read"
                if problem:
                    return incomplete(progress, problem)
            return 0
        # Only a validated action can advance a conversation. Neither a
        # provider failure nor a checkpoint is a reason to resubmit.
        progress.update(answer="", report_state="pending")
        progress["last_event"] = "running workspace action"
        save()
        if limit is not None and progress["cli_turns"] >= limit:
            raise agy.CliError("job CLI turn limit reached")
        if kind == "shell":
            outcome = workspace.run(text)
        else:
            outcome = files.run(text)
        record_tool(directory, progress, kind, text, outcome)
        prompt = json.dumps(outcome, ensure_ascii=False)
        # Detect short cycles as well as consecutive duplicates. Matching
        # output alone cannot establish that writes made no progress.
        signature = json.dumps([kind, text, outcome], sort_keys=True)
        recent.append(hashlib.sha256(signature.encode()).digest())
        recent = recent[-12:]
        if any(len(recent) >= 3 * size and recent[-3 * size:] == recent[-size:] * 3
               for size in range(1, 5)):
            warn(progress, "Same actions and results repeated without visible progress")
            if review:
                return incomplete(progress, "Repeated identical review actions and results")


def execute(directory):
    assignment = read_json(directory / "assignment.json")
    model = resolve_target(assignment["target"])
    progress = {"answer": "", "last_event": "preparing assignment", "tool_count": 0,
                "provider": "antigravity-cli", "model": model, "cli_turns": 0}

    def save():
        write_json(directory / "progress.json", progress)

    save()
    process = None
    try:
        root = prepare(directory, assignment)
        runtime = directory / "runtime"
        runtime.mkdir(mode=0o700)
        packet = assignment.get("plan_review", False)
        prompt = assignment["brief"]
        workspace = files = None
        if packet:
            prompt = build_packet(assignment, root)
            encoded = prompt.encode()
            progress.update(packet_bytes=len(encoded), packet_sha256=hashlib.sha256(encoded).hexdigest())
        elif root:
            workspace = Workspace(runtime, root, assignment["mode"] == "implement")
            if assignment["mode"] == "review":
                files = ReviewFiles(root, assignment)
                prompt = files.initial_prompt(prompt)
                if files.scope.get("excluded_changes"):
                    warn(progress, "Some changed paths are outside the selected scope")
        progress["last_event"] = "starting Antigravity"
        save()
        process = agy.launch(runtime, model, assignment["mode"], packet)
        code = run_turns(process, prompt, workspace, assignment, progress, save, directory, files)
        save()
        process.stdin.close()
        # An answer survives shutdown problems, but must never authorize
        # a Git handoff if the worker did not finish cleanly.
        if process.wait(timeout=15):
            raise agy.CliError("Antigravity exited unsuccessfully after responding")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        error = str(exc) if type(exc) in (GrantError, agy.CliError) else "local delegate worker failed"
        if isinstance(exc, subprocess.TimeoutExpired):
            error = "Antigravity did not shut down after responding"
        progress.update(error=error, last_event="failed")
        code = 1
        partial = directory / "response.partial"
        if not progress["answer"] and partial.exists() and partial.stat().st_size:
            progress.update(answer=partial.read_bytes().decode(errors="replace"), report_state="partial")
        if progress["answer"] and assignment["mode"] == "review":
            code = incomplete(progress, progress.get("incomplete_reason", error))
    finally:
        save()
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
            process.stdout.close()
            process.stdin.close()
    return code


if __name__ == "__main__":
    sys.exit(execute(Path(sys.argv[1])))

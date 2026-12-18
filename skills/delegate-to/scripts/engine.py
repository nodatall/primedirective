"""Run one supervised Antigravity conversation and its authorized local checks."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

import agy_cli as agy
from jobs import INCOMPLETE, read_json, write_json
from plan_packet import build_packet
from scope import GrantError, prepare
from targets import resolve_target
from workspace import Workspace


def run_turns(process, prompt, workspace, assignment, progress, save):
    agy.verify_start(process, progress["model"])
    progress["model_confirmed"] = True
    # A bridge already running during plugin refresh can still write the old key.
    limit = assignment.get("turn_limit", assignment.get("request_limit"))
    while True:
        progress["cli_turns"] += 1
        progress["last_event"] = "submitting turn"
        save()
        agy.submit(process, prompt)
        result = agy.read_result(process, progress, save)
        response = result.get("response")
        if result.get("status") != "SUCCESS" or result.get("error"):
            if isinstance(response, str) and response.strip() and assignment["mode"] == "review":
                progress["answer"] = response
                progress["last_event"] = "incomplete review"
                progress["incomplete_reason"] = "Antigravity stopped before the review completed"
                return INCOMPLETE
            raise agy.CliError("Antigravity did not complete the turn. Check agy usage and sign-in")
        if workspace is None:
            kind, text = "answer", response
        else:
            kind, text = agy.action(result)
        if kind == "answer":
            if not isinstance(text, str) or not text.strip():
                raise agy.CliError("Antigravity returned no answer")
            progress["answer"] = text
            progress["last_event"] = "answer received"
            return 0
        # A successful, structured workspace request is the only reason to
        # continue a conversation. No native tools, retries or fallback model.
        if limit is not None and progress["cli_turns"] >= limit:
            raise agy.CliError("job CLI turn limit reached")
        progress["last_event"] = "running workspace command"
        save()
        outcome = workspace.run(text)
        item = {"tool": "shell", "command": text[:1024], "exit_code": outcome["exit_code"],
                "output_tail": outcome["output"][-2048:], "truncated": outcome["truncated"]}
        if len(progress["tools"]) == 100:
            progress["tools_omitted"] = progress.get("tools_omitted", 0) + 1
            progress["tools"].pop(0)
        progress["tools"].append(item)
        prompt = json.dumps(outcome, ensure_ascii=False)


def execute(directory):
    assignment = read_json(directory / "assignment.json")
    model = resolve_target(assignment["target"])
    progress = {"answer": "", "tools": [], "last_event": "preparing assignment",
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
        workspace = None
        if packet:
            prompt = build_packet(assignment, root)
            encoded = prompt.encode()
            progress.update(packet_bytes=len(encoded), packet_sha256=hashlib.sha256(encoded).hexdigest())
        elif root:
            workspace = Workspace(runtime, root, assignment["mode"] == "implement")
        progress["last_event"] = "starting Antigravity"
        save()
        process = agy.launch(runtime, model, assignment["mode"], packet)
        code = run_turns(process, prompt, workspace, assignment, progress, save)
        process.stdin.close()
        # EOF ends the stream. A failure after an answer is never a clean
        # completion and must not authorize a Git handoff.
        if process.wait(timeout=15) and not code:
            raise agy.CliError("Antigravity exited unsuccessfully after responding")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        progress["error"] = str(exc) if type(exc) in (GrantError, agy.CliError) else "local delegate worker failed"
        progress["last_event"] = "failed"
        code = 1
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

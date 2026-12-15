"""Supervise an OpenCode assignment or a direct plan review."""

import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time

from jobs import INCOMPLETE, command, read_json, write_json
from plan_packet import build_packet
from relay import RelayError, SurplusRelay
from scope import GrantError, prepare
from targets import resolve_target

SCRIPTS = Path(__file__).resolve().parent


def record_event(line, progress):
    event = json.loads(line)
    part = event.get("part", {})
    kind = event.get("type")
    if kind == "error":
        raise RuntimeError("OpenCode reported an assignment error")
    if kind == "text" and isinstance(part.get("text"), str):
        answer = progress["answer"] + part["text"] + "\n"
        if len(answer) > 131072:
            progress["answer_truncated"] = True
        progress["answer"] = answer[-131072:]
    if kind == "tool_use":
        tool = str(part.get("tool", "tool"))[:100]
        status = str(part.get("state", {}).get("status", "unknown"))[:40]
        item = {"tool": tool, "status": status}
        if tool == "shell":
            details = part.get("state", {})
            inputs = details.get("input", {})
            if isinstance(inputs, dict) and isinstance(inputs.get("command"), str):
                item["command"] = inputs["command"][:1024]
            if isinstance(details.get("output"), str):
                item["output_tail"] = details["output"][-2048:]
        if len(progress["tools"]) == 100:
            progress["tools_omitted"] = progress.get("tools_omitted", 0) + 1
        progress["tools"] = (progress["tools"] + [item])[-100:]
        progress["last_event"] = f"{tool} {status}"
    else:
        progress["last_event"] = str(kind)[:100]


def execute(directory, *, relay_type=SurplusRelay, worker_script=None):
    assignment = read_json(directory / "assignment.json")
    progress = {"answer": "", "tools": [], "last_event": "loading relay",
                "requests": 0, "verified_responses": 0}
    progress_file = directory / "progress.json"
    write_json(progress_file, progress)
    relay = None
    review = assignment["mode"] == "review"

    def record_progress():
        progress.update(requests=relay.requests, verified_responses=len(relay.receipts),
                        last_route=relay.receipts[-1] if relay.receipts else None)
        if review:
            charges = [item.copy() for item in relay.billing_receipts]
            progress["billing_receipts"] = charges
            if charges and len(charges) == relay.requests and all("buyer_cost_micro" in item for item in charges):
                progress["buyer_cost_micro"] = sum(item["buyer_cost_micro"] for item in charges)
            else:
                progress.pop("buyer_cost_micro", None)
            if relay.incomplete:
                progress["incomplete_reason"] = relay.incomplete
        write_json(progress_file, progress)

    try:
        target = resolve_target(assignment["target"])
        workspace = prepare(directory, assignment)
        plan_review = assignment.get("plan_review", False)
        if plan_review:
            packet = build_packet(assignment, workspace)
            encoded = packet.encode()
            progress.update(packet_bytes=len(encoded), packet_sha256=hashlib.sha256(encoded).hexdigest(),
                            last_event="plan packet ready")
            write_json(progress_file, progress)
        with relay_type(target, request_limit=assignment["request_limit"], deadline=assignment["deadline"],
                        review=review, plan_review=plan_review) as relay:
            if plan_review:
                progress["answer"] = relay.review_plan(packet)
                progress["last_event"] = "plan response received"
                record_progress()
                return INCOMPLETE if relay.incomplete else 0
            args = {"runtime": str(directory / "runtime"), "workspace": workspace,
                    "model": target.model, "brief": assignment["brief"], "writable": assignment["mode"] == "implement",
                    "relay_port": relay.port, "relay_token": relay.token, "review": review}
            worker = subprocess.Popen(command(worker_script or SCRIPTS / "workspace.py"),
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL)
            worker.stdin.write(json.dumps(args).encode())
            worker.stdin.close()
            pending = bytearray()
            drain_until = None
            with worker.stdout, selectors.DefaultSelector() as io:
                io.register(worker.stdout, selectors.EVENT_READ)
                while io.get_map():
                    if relay.failure:
                        raise RelayError(relay.failure)
                    changed = (progress["requests"] != relay.requests
                               or progress["verified_responses"] != len(relay.receipts))
                    events = io.select(.15)
                    if not events and worker.poll() is not None:
                        # The worker may have written after select timed out.
                        # A detached shell can retain the pipe, so drain only
                        # the bytes already readable once the worker exits.
                        events = io.select(0)
                        if not events:
                            if pending.strip():
                                record_event(pending, progress)
                            break
                    for key, _ in events:
                        chunk = os.read(key.fd, 65536)
                        if chunk:
                            pending.extend(chunk)
                        else:
                            io.unregister(key.fd)
                            if pending:
                                pending.extend(b"\n")
                        if len(pending) > 16 * 1024 * 1024:
                            raise RuntimeError("OpenCode event exceeded the size limit")
                        lines = pending.split(b"\n")
                        pending = lines.pop()
                        for line in lines:
                            if line.strip():
                                record_event(line, progress)
                                changed = True
                    if changed:
                        record_progress()
                    if review and relay.incomplete:
                        if drain_until is None:
                            # No new POSTs are allowed. Give the CLI time to
                            # emit the partial answer before the guardian stops it.
                            drain_until = time.monotonic() + 1
                        if progress["last_event"] == "retry" or time.monotonic() >= drain_until:
                            record_progress()
                            return INCOMPLETE
            if relay.failure:
                raise RelayError(relay.failure)
            returncode = worker.wait()
            if review and relay.review_end():
                record_progress()
                return INCOMPLETE
            if returncode or not progress["answer"].strip():
                raise RuntimeError("OpenCode exited without a completed answer")
            if not relay.requests or relay.requests != len(relay.receipts):
                raise RelayError("model response evidence incomplete")
            record_progress()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        # Only fixed diagnostics leave this process. JSON input and credentials
        # must never end up in protocol errors or persisted exception traces.
        progress["error"] = str(exc) if type(exc) in (GrantError, RelayError, RuntimeError) else "local worker failed"
        if relay is None:
            write_json(progress_file, progress)
        else:
            record_progress()
            if review and relay.incomplete and not relay.failure:
                return INCOMPLETE
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(execute(Path(sys.argv[1])))

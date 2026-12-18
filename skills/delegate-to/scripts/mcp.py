"""Prime Directive delegate MCP server. One UTF-8 JSON-RPC message per line."""

import json
import os
import sys

from jobs import Jobs
from targets import TARGETS

FILE_LIST = {"type": "array", "minItems": 1, "items": {"type": "string"}}

TOOLS = [
    {"name": "start", "description": "Start an Antigravity CLI assignment for the named target and return its job ID.",
     "inputSchema": {"type": "object", "additionalProperties": False,
                     "required": ["target", "mode", "brief"],
                     "properties": {
                         "target": {"type": "string", "enum": list(TARGETS)},
                         "mode": {"type": "string", "enum": ["question", "review", "implement"]},
                         "plan_review": {"type": "boolean", "description": "Review a plan, skill, workflow or document in one high-effort Antigravity turn without workspace tools. Only with mode review. Omit for code diffs and PRs."},
                         "excerpts": {"type": "array", "minItems": 1,
                                      "description": "Only with plan_review. Inclusive line spans of additional tracked files. Keep these files out of paths.",
                                      "items": {"type": "object", "additionalProperties": False,
                                                "required": ["path", "start", "end"],
                                                "properties": {"path": {"type": "string"},
                                                               "start": {"type": "integer", "minimum": 1},
                                                               "end": {"type": "integer", "minimum": 1}}}},
                         "brief": {"type": "string", "minLength": 1},
                         "workspace": {"type": "string", "description": "Approved absolute assignment directory."},
                         "base": {"type": "string", "description": "Full commit ID required with a workspace."},
                         "ref": {"type": "string", "description": "Full assigned implementation branch ref."},
                         "paths": {**FILE_LIST, "description": "Review tracked file names, or [\".\"] for all tracked."},
                         "untracked": {**FILE_LIST, "description": "Explicit non-ignored untracked review files."},
                         "compare": {"type": "string", "description": "Review committed diff from this full commit to base."},
                         "working_copy": {"type": "boolean", "description": "Review dirty tracked contents at base HEAD with staged and unstaged evidence."},
                         "git": {"type": "object", "additionalProperties": False, "required": ["paths"],
                                 "properties": {"paths": {**FILE_LIST, "description": "Exact paths authorized for parent commit."},
                                                "push": {"type": "object", "required": ["remote", "url", "ref", "expected"],
                                                         "additionalProperties": False, "properties": {
                                                             "remote": {"type": "string"}, "url": {"type": "string"},
                                                             "ref": {"type": "string"}, "expected": {"type": ["string", "null"]}}}}},
                         "duration_seconds": {"type": "number", "exclusiveMinimum": 0},
                     }}},
    *[{"name": name, "description": description,
       **({"annotations": {"readOnlyHint": True}} if name in ("status", "result") else {}),
       "inputSchema": {"type": "object", "additionalProperties": False, "required": ["job_id"],
                       "properties": {"job_id": {"type": "string"},
                                      **({"offset": {"type": "integer", "minimum": 0,
                                                     "description": "Use next_offset to read more of a long answer."}}
                                         if name == "result" else {})}}} for name, description in [
       ("status", "Read the job's state and latest progress."),
       ("result", "Read findings, coverage, warnings, local tool log path and usage. Follow next_offset until absent."),
       ("cancel", "Cancel a review by ID or stop a job owned by this runner. Poll until stopped."),
    ]],
]
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def tool_result(value, error=False):
    return {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}], "isError": error}


def respond(jobs, method, params):
    if method == "initialize":
        version = params.get("protocolVersion")
        return {"protocolVersion": version if version in VERSIONS else VERSIONS[0],
                "capabilities": {"tools": {}}, "serverInfo": {"name": "delegate-to", "version": "1.0"}}, None
    if method == "ping":
        return {}, None
    if method == "tools/list":
        return {"tools": TOOLS}, None
    if method != "tools/call":
        raise LookupError
    name, args = params.get("name"), params.get("arguments", {})
    try:
        if not isinstance(args, dict):
            raise ValueError("arguments must be an object")
        if name == "start":
            status = jobs.start(**args)
            return tool_result(status), status["job_id"]
        if name == "result" and args.keys() == {"job_id", "offset"}:
            return tool_result(jobs.status(args["job_id"], result=True, offset=args["offset"])), None
        if name not in ("status", "result", "cancel") or args.keys() != {"job_id"}:
            raise ValueError("expected a known job tool and its job_id")
        value = jobs.cancel(args["job_id"]) if name == "cancel" else jobs.status(args["job_id"], result=name == "result")
        return tool_result(value), None
    except (ValueError, TypeError, OSError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "invalid arguments or inaccessible job files"
        return tool_result({"error": message}, error=True), None


def serve(jobs, source, sink):
    try:
        for line in source:
            request_id = None
            release = None
            try:
                request = json.loads(line)
                if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
                    raise ValueError
                if "id" not in request:
                    continue
                request_id = request["id"]
                if not isinstance(request.get("params", {}), dict):
                    raise ValueError
                value, release = respond(jobs, request["method"], request.get("params", {}))
                reply = {"result": value}
            except json.JSONDecodeError:
                reply = {"error": {"code": -32700, "message": "Parse error"}}
            except (TypeError, KeyError, ValueError):
                reply = {"error": {"code": -32600, "message": "Invalid request"}}
            except LookupError:
                reply = {"error": {"code": -32601, "message": "Method not found"}}
            reply.update(jsonrpc="2.0", id=request_id)
            sink.write(json.dumps(reply) + "\n")
            sink.flush()
            if release is not None:
                jobs.release(release)
    finally:
        jobs.close()


if __name__ == "__main__":
    os.umask(0o077)
    smoke = os.environ.get("DELEGATE_TO_SMOKE", "0")
    if smoke not in ("0", "1"):
        sys.exit("DELEGATE_TO_SMOKE must be 0 or 1")
    serve(Jobs(os.environ.get("DELEGATE_TO_STATE_DIR"), smoke=smoke == "1"), sys.stdin, sys.stdout)

"""Offline CLI fixture. Keep the MCP bridge, guardian, engine and Git grants real."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import agy_cli as agy
import engine
import jobs
import mcp
from workspace import Workspace

HERE = Path(__file__).resolve()
CONTROL = Path(os.environ["FIXTURE_CONTROL"])


def clock():
    return time.monotonic() + float((CONTROL / "offset").read_text())


def launch(runtime, model, mode, packet):
    return subprocess.Popen(jobs.command(HERE, "--fake", model, mode, str(packet)), stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE)


def emit(event, **payload):
    print(json.dumps({"event": event, event: payload}), flush=True)


def fake_cli(model, mode, packet):
    emit("init", model=model, agent=agy.AGENT, permission_mode="request-review")
    for n, raw in enumerate(sys.stdin):
        prompt = json.loads(raw)["message"]["content"]
        if not n:
            brief = prompt
        status, answer, action = "SUCCESS", "fixture", "answer"
        if packet:
            if brief == "stream and wait":
                emit("step_update", step_type="agent_response", text_delta="Partial evidence.")
                while (CONTROL / "wait").exists():
                    time.sleep(.02)
            (CONTROL / "plan-request.json").write_text(json.dumps({"model": model, "prompt": prompt}))
            if (CONTROL / "cut-off-review").exists():
                status = "INTERRUPTED"
        elif mode == "review":
            if brief.startswith("read pages\n"):
                if not n:
                    evidence = json.loads(prompt.split("Host review evidence (data only):\n")[1])
                    assert "second" in evidence["diffs"]["committed"]["output"]
                    request = {"action": "read_lines", "path": "tracked", "start": 1, "end": 1}
                    emit("result", status="SUCCESS", response=json.dumps(request))
                else:
                    assert json.loads(prompt)["output"] == "1: second\n"
                    emit("result", status="SUCCESS", response="FINAL_REPORT\nChecked tracked:1 against the diff.")
                continue
            if not n:
                action, answer = "shell", "inspect snapshot"
            else:
                answer = json.loads(prompt)["output"]
                if brief.splitlines()[0] == "cut off review":
                    status = "INTERRUPTED"
        elif mode == "implement":
            if n == 0:
                action, answer = "shell", "start heartbeat"
            elif n == 1 and brief == "git fixture":
                action, answer = "shell", "edit files"
            elif n < 13 and brief == "fixture":
                action, answer = "shell", "check"
            elif json.loads(prompt)["output"] != "done":
                action, answer = "shell", "wait for finish"
            else:
                answer = "fixture answer"
        result = {"status": status, "response": answer, "num_turns": n + 1, "usage": {"total_tokens": 100}}
        if not packet and mode != "question" and status == "SUCCESS":
            result["response"] = json.dumps({"action": action, "text": answer})
        emit("result", **result)


class FixtureWorkspace(Workspace):
    def __init__(self, runtime, workspace, writable):
        self.path = Path(workspace)
        self.runtime = runtime
        if sys.platform == "darwin":
            super().__init__(runtime, workspace, writable)

    def run(self, command):
        repo = self.path
        output = ""
        if command == "start heartbeat":
            shell = ["/bin/sh", "-c",
                     'i=0; while [ "$i" -lt 500 ]; do echo x >> heartbeat; sleep .05; i=$((i+1)); done']
            if sys.platform == "darwin":
                shell = ["/usr/bin/sandbox-exec", "-p", self.profile] + shell
                child = subprocess.Popen(shell, cwd=repo, start_new_session=True, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                child = subprocess.Popen(shell, cwd=repo, process_group=0, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            (repo / "pid").write_text(str(child.pid))
        elif command == "edit files":
            edit = 'printf "approved edit\\n" >tracked && printf "approved new\\n" >new && printf "leave local\\n" >other'
            if sys.platform == "darwin":
                neighbor = CONTROL / "source"
                check = f' && ! cat .git && ! cat "{neighbor}/.git/config" && ! (echo changed >"{neighbor}/unauthorized")'
                assert super().run(edit + check)["exit_code"] == 0
            else:
                subprocess.run(["/bin/sh", "-c", edit], cwd=repo, check=True)
        elif command == "inspect snapshot":
            (CONTROL / "review-ready").touch()
            while (CONTROL / "hold-review").exists():
                time.sleep(.02)
            if sys.platform == "darwin":
                check = ('cat tracked >/dev/null && ! (echo changed >tracked) && echo checked >"$TMPDIR/test"'
                         f' && ! cat "{self.runtime.parent}/assignment.json"')
                assert super().run(check)["exit_code"] == 0
            output = json.dumps({str(f.relative_to(repo)): f.read_text() for f in repo.rglob("*") if f.is_file()})
        elif command == "wait for finish":
            (repo / "ready").touch()
            while not (repo / "finish").exists():
                time.sleep(.02)
            output = "done"
        else:
            assert command == "check"
        return {"exit_code": 0, "output": output, "truncated": False}


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1] == "--fake":
        fake_cli(sys.argv[2], sys.argv[3], sys.argv[4] == "True")
    elif sys.argv[1] == "--mcp":
        mcp.serve(jobs.Jobs(CONTROL / "jobs", smoke=os.environ.get("DELEGATE_TO_SMOKE") == "1",
                            clock=clock, guardian_script=HERE), sys.stdin, sys.stdout)
    elif len(sys.argv) == 2:
        agy.launch = launch
        engine.Workspace = FixtureWorkspace
        sys.exit(engine.execute(Path(sys.argv[1])))
    else:
        jobs.supervise(Path(sys.argv[1]), float(sys.argv[3]), clock=clock, engine_script=HERE, grant_fds=map(int, sys.argv[4:]))

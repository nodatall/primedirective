"""Unpaid lifecycle fixture. Start the normal bridge, guardian and engine with a local model."""

from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import engine
import jobs
import mcp
import relay
from processes import profile_markers
from workspace import _profile

HERE = Path(__file__).resolve()


def clock():
    return time.monotonic() + float((Path(os.environ["FIXTURE_CONTROL"]) / "offset").read_text())


class Model(relay.SurplusRelay):
    def __enter__(self):
        relay._load_key = lambda: "synthetic"
        return super().__enter__()

    def _timeout(self):
        if self.deadline is not None and self.deadline <= clock():
            raise relay.RelayError("job deadline reached")
        return 10

    def _check_policy(self):
        pass

    @contextmanager
    def _request(self, method, path, body=None):
        assert method == "POST" and path == relay.CHAT
        self.requests += 1
        payload = {"choices": [{"message": {"content": "fixture"}, "finish_reason": "stop"}]}
        if self.plan_review:
            (Path(os.environ["FIXTURE_CONTROL"]) / "plan-request.json").write_bytes(body)
        if self.review:
            self.billing_receipts.append({"request_id": f"fixture-{self.requests}"})
            payload["usage"] = {"buyer_cost_micro": 100}
            if (Path(os.environ["FIXTURE_CONTROL"]) / "cut-off-review").exists():
                payload["choices"][0]["finish_reason"] = "length"
        response = io.BytesIO(json.dumps(payload).encode())
        headers = {"x-si-served-by": "marketplace", "x-si-provider-family": "openrouter",
                   "x-si-privacy-level": "seller_private", "Content-Type": "application/json"}
        response.getheader = headers.get
        yield response


def workspace():
    spec = json.load(sys.stdin)
    root = Path(spec["runtime"])
    config = root / "config"
    config.mkdir(parents=True)
    for marker in profile_markers(config):
        marker.touch()
    repo = Path(spec["workspace"]) if spec["workspace"] else None
    if repo is not None and spec["writable"]:
        # Native shells may daemonize and get reparented before the first scan.
        shell = ["/bin/sh", "-c",
                 'i=0; while [ "$i" -lt 500 ]; do echo x >> "$1"; sleep .05; i=$((i+1)); done',
                 "heartbeat", str(repo / "heartbeat")]
        if sys.platform == "darwin":
            for path in (root / "state", root / "project"):
                path.mkdir()
            profile = _profile(root / "state", config, root / "project", repo, True, spec["relay_port"])
            shell = ["/usr/bin/sandbox-exec", "-p", profile] + shell
            # Inherit the stdout pipe deliberately. Normal completion must not
            # depend on a detached shell closing the worker's output descriptor.
            child = subprocess.Popen(shell, start_new_session=True, stdin=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        else:
            child = subprocess.Popen(shell, process_group=0, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (repo / "pid").write_text(str(child.pid))
        if spec["brief"] == "git fixture":
            edit = 'printf "approved edit\\n" >tracked && printf "approved new\\n" >new && printf "leave local\\n" >other'
            command = ["/bin/sh", "-c", edit]
            if sys.platform == "darwin":
                neighboring = Path(os.environ["FIXTURE_CONTROL"]) / "source"
                check = ' && ! cat .git && ! cat "$1/.git/config" && ! (echo changed >"$1/unauthorized")'
                command = ["/usr/bin/sandbox-exec", "-p", profile, "/bin/sh", "-c",
                           edit + check, "edit", str(neighboring)]
            subprocess.run(command, cwd=repo, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(1 if spec["brief"] in ("one call", "cut off review") else 14):
        body = json.dumps({"model": spec["model"], "messages": [{"role": "user", "content": "fixture"}]}).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{spec['relay_port']}{relay.CHAT}", data=body,
                                         headers={"Authorization": "Bearer " + spec["relay_token"],
                                                  "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=3) as response:
            response.read()
    print(json.dumps({"type": "tool_use", "part": {"tool": "shell", "state": {"status": "completed"}}}), flush=True)
    if repo is not None and not spec["writable"]:
        control = Path(os.environ["FIXTURE_CONTROL"])
        (control / "review-ready").touch()
        while (control / "hold-review").exists():
            time.sleep(.02)
        summary = {str(f.relative_to(repo)): f.read_text() for f in repo.rglob("*") if f.is_file()}
        if sys.platform == "darwin":
            state, project = root / "state", root / "project"
            state.mkdir()
            project.mkdir()
            profile = _profile(state, config, project, repo, False, spec["relay_port"])
            check = 'cat "$1" >/dev/null && ! (echo changed >"$1") && echo checked >"$2" && ! cat "$3"'
            subprocess.run(["/usr/bin/sandbox-exec", "-p", profile, "/bin/sh", "-c", check, "review",
                            str(repo / "tracked"), str(state / "test"), str(root.parent / "assignment.json")],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(json.dumps({"type": "text", "part": {"text": json.dumps(summary)}}), flush=True)
        if spec["brief"] == "cut off review":
            time.sleep(30)  # The runner must return partial results before the CLI exits.
        return
    if repo is not None:
        (repo / "ready").touch()
        while not (repo / "finish").exists():
            time.sleep(.02)
    print(json.dumps({"type": "text", "part": {"text": "fixture answer"}}), flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) == 1:
        workspace()
    elif sys.argv[1] == "--mcp":
        mcp.serve(jobs.Jobs(Path(os.environ["FIXTURE_CONTROL"]) / "jobs",
                            smoke=os.environ.get("DELEGATE_TO_SMOKE") == "1",
                            clock=clock, guardian_script=HERE), sys.stdin, sys.stdout)
    elif len(sys.argv) == 2:
        sys.exit(engine.execute(Path(sys.argv[1]), relay_type=Model, worker_script=HERE))
    else:
        jobs.supervise(Path(sys.argv[1]), float(sys.argv[3]), clock=clock, engine_script=HERE, grant_fds=map(int, sys.argv[4:]))

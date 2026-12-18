"""Local per-job state and lifecycle for the stdio delegate bridge."""

from contextlib import nullcontext
import fcntl
import json
import math
import os
from pathlib import Path
import re
import secrets
import select
import shutil
import stat
import subprocess
import sys
import time

from plan_packet import excerpt_ranges
from processes import JobProcesses
from scope import authorize, lease
from targets import resolve_target

SCRIPTS = Path(__file__).resolve().parent
PENDING = {"queued", "running", "stopping"}
JOB_ID = re.compile(r"[0-9a-f]{32}\Z")
INCOMPLETE = 2
IDLE_NOTICE_SECONDS = 300
ANSWER_PAGE = 24000


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, value):
    temp = path.with_name(path.name + ".tmp-" + secrets.token_hex(4))
    with temp.open("x") as stream:
        json.dump(value, stream, allow_nan=False)
    temp.replace(path)


def assignment_spec(target, mode, brief, workspace=None, duration_seconds=None, *, base=None, ref=None,
                    paths=None, untracked=None, working_copy=False, compare=None, git=None,
                    plan_review=False, excerpts=None):
    resolve_target(target)
    if mode not in ("question", "review", "implement"):
        raise ValueError("mode must be question, review, or implement")
    if not isinstance(brief, str) or not brief.strip() or len(brief.encode()) > 65536:
        raise ValueError("brief must contain 1 to 65536 bytes of assignment text")
    if mode == "question" and workspace is not None:
        raise ValueError("a question runs without a workspace")
    if type(plan_review) is not bool or (plan_review and mode != "review"):
        raise ValueError("plan_review requires review mode and a boolean")
    if excerpts is not None and not (plan_review and workspace is not None):
        raise ValueError("excerpts require a plan review with a workspace")
    if mode != "question" and (workspace is not None or not plan_review):
        if not isinstance(workspace, str) or not Path(workspace).is_absolute():
            raise ValueError("review and implementation require an absolute assigned workspace")
        path = Path(workspace).resolve(strict=True)
        if not path.is_dir():
            raise ValueError("workspace must be a directory")
        workspace = str(path)
    if duration_seconds is not None:
        if (type(duration_seconds) not in (int, float) or not 0 < duration_seconds <= sys.float_info.max
                or not math.isfinite(duration_seconds)):
            raise ValueError("duration_seconds must be positive and finite")
    spec = {"target": target, "mode": mode, "brief": brief, "workspace": workspace,
            "duration_seconds": duration_seconds}
    if plan_review:
        if compare is not None or paths == ["."]:
            raise ValueError("plan reviews require explicit files without a diff")
        spec["plan_review"] = True
        if excerpts is not None:
            spec["excerpts"] = excerpt_ranges(excerpts)
            if paths is not None and not isinstance(paths, list):
                raise ValueError("paths must be a list of files")
            paths = [*(paths or []), *spec["excerpts"]]
    return authorize(spec, base=base, ref=ref, paths_arg=paths, untracked=untracked,
                     working_copy=working_copy, compare=compare, git_grant=git)


def command(script, *args):
    return [sys.executable, "-B", "-E", "-s", str(script), *map(str, args)]


class Jobs:
    def __init__(self, root=None, *, smoke=False, guardian_script=None, clock=time.monotonic):
        self.root = Path(root or Path.home() / "Library/Application Support/PrimeDirective/delegate-to")
        if not self.root.is_absolute() or self.root.is_symlink():
            raise ValueError("job storage requires a private absolute directory")
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.root = self.root.resolve()
        info = self.root.stat()
        if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError("job storage must be owned by this user with permissions 0700")
        self.smoke = smoke
        self.clock = clock
        self.guardian_script = guardian_script or SCRIPTS / "jobs.py"
        self.owned = {}
        self.reviews = set()

    def start(self, **args):
        spec = assignment_spec(**args)
        if spec["workspace"]:
            workspace = Path(spec["workspace"])
            if workspace.is_relative_to(self.root) or self.root.is_relative_to(workspace):
                raise ValueError("workspace and private job storage must be separate")
        duration = spec["duration_seconds"]
        if self.smoke:
            duration = min(duration, 300) if duration is not None else 300
        started = self.clock()
        limit = 12 if self.smoke else None
        spec.update(turn_limit=1 if spec.get("plan_review") else limit,
                    deadline=None if duration is None else started + duration)
        job_id = secrets.token_hex(16)
        directory = self.root / job_id
        status = {"job_id": job_id, "state": "queued", "target": spec["target"], "mode": spec["mode"],
                  "started_at": time.time(), "duration_seconds": duration, "elapsed_seconds": 0}
        # flock is attached to the open file description inherited by the
        # guardian, independent of the MCP server's lifetime and PID reuse.
        with (lease(spec) if spec["mode"] == "implement" else nullcontext((None, []))) as (grant_lock, path_locks):
            directory.mkdir(mode=0o700)
            with (directory / "lock").open("x") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                try:
                    write_json(directory / "assignment.json", spec)
                    write_json(directory / "status.json", status)
                    inherited = [lock.fileno(), *path_locks]
                    if grant_lock:
                        grant_lock.seek(0)
                        grant_lock.truncate()
                        grant_lock.write(str(directory))
                        grant_lock.flush()
                        inherited.append(grant_lock.fileno())
                    worker = subprocess.Popen(command(self.guardian_script, directory, lock.fileno(), started, *inherited[1:]),
                                              stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                              stderr=subprocess.DEVNULL, pass_fds=inherited,
                                              start_new_session=True)
                except BaseException:
                    if grant_lock:
                        grant_lock.seek(0)
                        grant_lock.truncate()
                    shutil.rmtree(directory)
                    raise
        self.owned[job_id] = worker
        if spec["mode"] == "review":
            self.reviews.add(job_id)
        return status

    def release(self, job_id):
        # Called only after the MCP start response has been written and flushed.
        self._signal(job_id, b"G")

    def _signal(self, job_id, value):
        process = self.owned.get(job_id)
        if process is not None and not process.stdin.closed:
            try:
                os.write(process.stdin.fileno(), value)
            except BrokenPipeError:
                pass

    def status(self, job_id, *, result=False, offset=0):
        if type(offset) is not int or offset < 0 or (offset and not result):
            raise ValueError("invalid answer offset")
        if not isinstance(job_id, str) or not JOB_ID.fullmatch(job_id):
            raise ValueError("unknown job ID")
        directory = self.root / job_id
        if not directory.is_dir():
            raise ValueError("unknown job ID")
        state_file = directory / "status.json"
        # A different bridge can read progress, but must never interrupt the
        # live owner. Only an unlocked nonterminal record is abandoned.
        with (directory / "lock").open("r") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                state = read_json(state_file)
            else:
                state = read_json(state_file)
                if state["state"] in PENDING:
                    if (directory / "execution-started").exists():
                        state.update(state="cleanup_failed", error="guardian exited before confirming shutdown")
                    else:
                        state.update(state="interrupted")
                    write_json(state_file, state)
        progress_file = directory / "progress.json"
        partial = directory / "response.partial"
        progress = read_json(progress_file) if progress_file.exists() else {}
        # Older workers stored command history inline. Keep their results small too.
        tools = progress.pop("tools", [])
        if result and tools:
            progress.update(tool_log=str(progress_file),
                            tool_count=len(tools) + progress.get("tools_omitted", 0))
        if result and (directory / "tools.jsonl").exists():
            progress["tool_log"] = str(directory / "tools.jsonl")
        if state["state"] in PENDING:
            last = state.get("started_at", time.time())
            for path in (progress_file, partial):
                try:
                    last = max(last, path.stat().st_mtime)
                except FileNotFoundError:
                    pass
            idle = max(0, int(time.time() - last))
            progress.update(idle_seconds=idle, stalled=idle >= IDLE_NOTICE_SECONDS)
        else:
            worker = self.owned.get(job_id)
            if worker is not None and worker.poll() is not None:
                worker.stdin.close()
                del self.owned[job_id]
                self.reviews.discard(job_id)
            # A killed worker cannot run its finally block. Read only its
            # last response bytes, never execute or resubmit recovered text.
            if not progress.get("answer") and partial.exists() and partial.stat().st_size:
                progress["report_state"] = "partial"
                if result:
                    progress["answer"] = partial.read_bytes().decode(errors="replace")
        if not result or state["state"] in PENDING:
            progress.pop("answer", None)
        elif progress.get("answer"):
            answer = progress["answer"]
            if offset > len(answer):
                raise ValueError("offset exceeds answer length")
            progress["answer"] = answer[offset:offset + ANSWER_PAGE]
            if offset + ANSWER_PAGE < len(answer):
                progress["next_offset"] = offset + ANSWER_PAGE
        state = {**progress, **state}
        if result and state["state"] not in PENDING and state["mode"] == "review":
            # Preserve old metered results. CLI turns aren't provider requests.
            if "buyer_cost_micro" not in state and state.get("requests"):
                costs = [row["buyer_cost_micro"] for row in state.get("billing_receipts", [])
                         if "buyer_cost_micro" in row]
                state["unpriced_requests"] = state["requests"] - len(costs)
                if costs:
                    state["known_cost_micro"] = sum(costs)
            receipt = directory / "review-inputs.json"
            if receipt.is_file():
                state["review_receipt"] = str(receipt)
        return state

    def cancel(self, job_id):
        status = self.status(job_id)
        if status["state"] in PENDING:
            if job_id in self.owned:
                self._signal(job_id, b"C")
            elif status["mode"] == "review":
                (self.root / job_id / "cancel-requested").touch()
            else:
                raise ValueError("this job belongs to another live runner")
            # Cancellation is a request until shutdown is confirmed by guardian.
            status = self.status(job_id)
            if status["state"] in PENDING:
                status["cancel_requested"] = True
        return status

    def close(self):
        for worker in self.owned.values():
            worker.stdin.close()
        for job_id, worker in self.owned.items():
            if job_id not in self.reviews:
                worker.wait()
        self.owned.clear()
        self.reviews.clear()


def supervise(directory, started, *, clock=time.monotonic, engine_script=None, grant_fds=()):
    state_file = directory / "status.json"
    state = read_json(state_file)
    assignment = read_json(directory / "assignment.json")
    deadline = assignment["deadline"]
    control = sys.stdin.fileno()
    engine = None
    family = None

    def record(phase):
        state.update(state=phase, elapsed_seconds=round(max(0, clock() - started), 2))
        write_json(state_file, state)

    phase = "failed"
    try:
        while True:
            ready = select.select([control] if control is not None else [], [], [], .1)[0]
            action = os.read(control, 64) if ready else b""
            if b"C" in action or (directory / "cancel-requested").exists():
                phase = "cancelled"
                break
            if ready and not action:
                if engine is None or assignment["mode"] != "review":
                    phase = "interrupted"
                    break
                # A released read-only review owns no writable grant. Keep
                # its existing worker alive and cancellable across MCP restarts.
                control = None
                state["detached"] = True
                record("running")
            if deadline is not None and clock() >= deadline:
                phase = "timed_out"
                break
            if engine is None and ready and b"G" in action:
                # Fail before credential access if host process inspection is unavailable.
                family = JobProcesses(-1, directory / "runtime/config")
                family.members()
                (directory / "execution-started").touch()
                engine = subprocess.Popen(command(engine_script or SCRIPTS / "engine.py", directory),
                                          stdin=subprocess.DEVNULL, start_new_session=True)
                family.session = engine.pid
                record("running")
            if engine is not None and engine.poll() is not None:
                if engine.returncode == 0:
                    phase = "completed"
                elif engine.returncode == INCOMPLETE and assignment["mode"] == "review":
                    phase = "incomplete"
                break
            if clock() - started >= state["elapsed_seconds"] + 5:
                record(state["state"])
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        state["error"] = "local guardian failed"
    finally:
        try:
            record("stopping")
        except OSError:
            # A full disk must not leave the CLI or worker running.
            pass
        try:
            if engine is not None:
                (family or JobProcesses(engine.pid, directory / "runtime/config")).stop(engine)
            if (directory / "runtime").exists():
                shutil.rmtree(directory / "runtime")
            if phase == "completed" and assignment.get("git"):
                from handoff import seal
                seal(directory, assignment)
            if (directory / "snapshot").exists():
                shutil.rmtree(directory / "snapshot")
            if assignment["mode"] == "question":
                (directory / "assignment.json").unlink(missing_ok=True)
            else:
                fields = ("target", "mode", "workspace", "base", "ref", "identity", "git",
                          "paths", "untracked", "compare", "working_copy", "plan_review", "excerpts")
                write_json(directory / "assignment.json", {k: assignment[k] for k in fields if k in assignment})
            (directory / "execution-started").unlink(missing_ok=True)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            phase = "cleanup_failed"
            state["error"] = "could not confirm job shutdown and runtime cleanup"
        # The persistent lease still names this stopping record. Release the
        # OS locks before publishing completion, making a handoff immediately
        # available the moment completed is observed.
        for fd in grant_fds:
            os.close(fd)
        record(phase)


if __name__ == "__main__":
    os.umask(0o077)
    # Inherited lock fd remains open until the final status has been persisted.
    supervise(Path(sys.argv[1]), float(sys.argv[3]), grant_fds=map(int, sys.argv[4:]))

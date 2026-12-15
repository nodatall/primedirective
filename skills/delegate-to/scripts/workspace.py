"""Run one authorized delegate assignment under macOS Seatbelt (OpenCode 2.4.6)."""

import json
import os
import platform
import secrets
import select
import socket
import stat
import subprocess
import sys
from pathlib import Path

from processes import profile_markers

CLI = Path("/Applications/OpenCode.app/Contents/Resources/opencode-cli")
SANDBOX = "/usr/bin/sandbox-exec"
PROVIDER = "delegate-relay"


def _rule(path):
    return json.dumps(str(path), ensure_ascii=False)


def _profile(state, config, project, workspace, writable, outbound, listen=None):
    # System directories here are on the sealed OS volume. Never grant /System
    # wholesale: /System/Volumes/Data also exposes every user's home.
    rules = [
        "(version 1)", "(deny default)", '(import "dyld-support.sb")',
        "(allow process-exec process-fork)",
        '(allow sysctl-read (sysctl-name-prefix "hw.") (sysctl-name-prefix "machdep.cpu.")'
        ' (sysctl-name "kern.osrelease" "kern.osversion" "kern.ostype" "kern.maxfilesperproc"))',
        '(allow file-read* file-map-executable (subpath "/usr/lib") (subpath "/usr/bin")'
        ' (subpath "/usr/share") (subpath "/bin") (subpath "/System/Library/Frameworks")'
        ' (subpath "/System/Library/PrivateFrameworks"))',
        '(allow file-read* (literal "/dev/random") (literal "/dev/urandom")'
        ' (literal "/dev/null") (literal "/dev/zero") (literal "/private/var/select/sh"))',
        '(allow file-write-data (literal "/dev/null"))',
        f'(allow file-read* file-map-executable (literal {_rule(CLI)}))',
        f'(allow file-read-metadata (path-ancestors {_rule(CLI)}) (path-ancestors {_rule(state)}))',
        f'(allow file-read* (subpath {_rule(config)}) (subpath {_rule(project)}))',
        f'(allow file-read* file-write* file-map-executable (subpath {_rule(state)}))',
        f'(allow network-outbound (remote tcp "localhost:{outbound}"))',
    ]
    # The host can recognize this inherited sandbox even after a shell detaches
    # from the worker session. Both empty markers stay in read-only config.
    rules.append(f'(deny file-read-data (literal {_rule(profile_markers(config)[1])}))')
    if listen:
        rules.append(f'(allow network-bind network-inbound (local tcp "localhost:{listen}"))')
    if workspace:
        grants = "file-read* file-map-executable" + (" file-write*" if writable else "")
        rules.extend([
            f'(allow file-read-metadata (path-ancestors {_rule(workspace)}))',
            f'(allow {grants} (subpath {_rule(workspace)}))',
            # A linked checkout's .git pointer and a regular checkout's metadata
            # are host-owned. Ancestor project configuration must also stay inert.
            f'(deny file-read* file-write* (subpath {_rule(workspace / ".git")}))',
            '(deny file-read* file-write* (regex #"/[.][gG][iI][tT](/|$)"))',
        ])
    return "\n".join(rules)


def _check_workspace(path):
    # Seatbelt authorizes a pathname. Reject existing hard links / special files
    # so granting an isolated materialized checkout never grants shared inodes.
    def walk_error(error):
        raise error
    for directory, dirs, files in os.walk(path, onerror=walk_error):
        dirs[:] = [name for name in dirs if name.lower() != ".git"]
        for name in files:
            if name.lower() == ".git":
                continue
            item = (Path(directory) / name).lstat()
            if stat.S_ISLNK(item.st_mode):
                continue  # Seatbelt checks the resolved target.
            if not stat.S_ISREG(item.st_mode) or item.st_nlink != 1:
                raise ValueError("workspace must contain isolated regular files")


def run_workspace(*, runtime, workspace, writable, relay_port, relay_token, model, brief, review=False):
    """Stream CLI JSON to stdout. Caller owns the job process group and its deadline."""
    if platform.system() != "Darwin" or CLI.with_suffix(".version").read_text().strip() != "2.4.6":
        raise RuntimeError("verified runner requires macOS and bundled OpenCode 2.4.6")
    if type(relay_port) is not int or not 0 < relay_port < 65536 or not relay_token:
        raise ValueError("a job-specific loopback relay port and token are required")
    if type(writable) is not bool or (writable and not workspace):
        raise ValueError("write access requires an assigned workspace")
    runtime = Path(runtime).resolve()
    if workspace:
        workspace = Path(workspace).resolve(strict=True)
        if not workspace.is_dir() or runtime.is_relative_to(workspace) or workspace.is_relative_to(runtime):
            raise ValueError("runtime and workspace must be separate directories")
        _check_workspace(workspace)
    runtime.mkdir(mode=0o700)
    state, config, project = (runtime / name for name in ("state", "config", "project"))
    for name in ("data", "cache", "tmp", "state"):
        (state / name).mkdir(mode=0o700, parents=True)
    (config / "opencode").mkdir(mode=0o700, parents=True)
    (config / "home").mkdir()
    for marker in profile_markers(config):
        marker.touch(mode=0o600)
    project.mkdir()
    settings = {
        "model": f"{PROVIDER}/{model}", "shell": "/bin/sh", "update": "disable",
        "formatter": False, "snapshots": False,
        "providers": {PROVIDER: {
            "package": "@opencode/ai/providers/openai-compatible",
            "env": ["DELEGATE_RELAY_TOKEN"],
            "settings": {"baseURL": f"http://127.0.0.1:{relay_port}/v1"},
            "models": {model: {}},
        }},
        "policies": [
            {"action": action, "resource": "*", "effect": "deny"} for action in
            ("provider.use", "mcp.use", "skill.use", "plugin.use", "websearch.use", "tool.use")
        ] + [{"action": "provider.use", "resource": PROVIDER, "effect": "allow"}],
    }
    if workspace:
        for action in ["external_directory", "read", "glob", "grep", "shell"] + (["edit", "write"] if writable else []):
            settings["policies"].append({"action": "tool.use", "resource": f"{action}:*", "effect": "allow"})
    if review:
        settings["agents"] = {"title": {"disabled": True}}
    (config / "opencode/opencode.json").write_text(json.dumps(settings))
    env = {
        "PATH": "/usr/bin:/bin", "SHELL": "/bin/sh", "HOME": str(config / "home"),
        "TMPDIR": str(state / "tmp"), "XDG_CONFIG_HOME": str(config),
        "XDG_DATA_HOME": str(state / "data"), "XDG_STATE_HOME": str(state / "state"),
        "XDG_CACHE_HOME": str(state / "cache"), "DELEGATE_RELAY_TOKEN": relay_token,
        "OPENCODE_PASSWORD": secrets.token_urlsafe(32),
    }
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    worker = _profile(state, config, project, workspace, writable, relay_port, port)
    client = _profile(state, config, project, None, False, port)
    server = subprocess.Popen(
        [SANDBOX, "-p", worker, str(CLI), "serve", "--stdio", "--hostname", "127.0.0.1", "--port", str(port)],
        cwd=project, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    )
    try:
        if not select.select([server.stdout], [], [], 15)[0]:
            raise RuntimeError("private OpenCode server readiness timed out")
        ready = server.stdout.readline(2048)
        if not ready or json.loads(ready).get("url") != url:
            raise RuntimeError("private OpenCode server did not start at its assigned address")
        if workspace:
            brief = f"Use the assigned workspace at {workspace} for all source files and checks.\n\n{brief}"
        return subprocess.run(
            [SANDBOX, "-p", client, str(CLI), "run", "--server", url, "--auto",
             "--model", f"{PROVIDER}/{model}", "--format", "json", "--", brief],
            stdin=subprocess.DEVNULL, cwd=project, env=env,
        ).returncode
    finally:
        server.stdin.close()
        server.terminate()
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
        server.stdout.close()


if __name__ == "__main__":
    try:
        sys.exit(run_workspace(**json.load(sys.stdin)))
    except (OSError, RuntimeError, ValueError) as exc:
        sys.exit(str(exc))

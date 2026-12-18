"""Execute only the assigned workspace operations, outside the authenticated CLI."""

import json
import os
import platform
import stat
import subprocess
import tempfile
from pathlib import Path

from processes import profile_markers

SANDBOX = "/usr/bin/sandbox-exec"


def _rule(path):
    return json.dumps(str(path), ensure_ascii=False)


def _profile(state, config, workspace, writable):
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
        f'(allow file-read-metadata (path-ancestors {_rule(state)}))',
        f'(allow file-read* (subpath {_rule(config)}))',
        f'(allow file-read* file-write* file-map-executable (subpath {_rule(state)}))',
    ]
    # The host can recognize this inherited sandbox even after a shell detaches
    # from the worker session. Both empty markers stay in read-only config.
    rules.append(f'(deny file-read-data (literal {_rule(profile_markers(config)[1])}))')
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


class Workspace:
    """Only the isolated shell sees the snapshot or linked worktree."""

    def __init__(self, runtime, workspace, writable):
        if platform.system() != "Darwin" or not Path(SANDBOX).is_file():
            raise RuntimeError("workspace commands require the macOS sandbox")
        self.path = Path(workspace).resolve(strict=True)
        _check_workspace(self.path)
        self.state = runtime / "state"
        config = runtime / "config"
        config.mkdir()
        self.state.mkdir()
        for marker in profile_markers(config):
            marker.touch(mode=0o600)
        self.profile = _profile(self.state, config, self.path, writable)

    def run(self, command):
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.state), "TMPDIR": str(self.state),
               "LANG": "en_US.UTF-8", "SHELL": "/bin/sh"}
        # A detached child can hold stdout open. Read the completed shell's
        # output from a private file so its descendants cannot stall the turn.
        with tempfile.TemporaryFile(dir=self.state.parent) as out, tempfile.TemporaryFile(dir=self.state.parent) as err:
            process = subprocess.run([SANDBOX, "-p", self.profile, "/bin/sh", "-o", "pipefail", "-s"],
                                     cwd=self.path, env=env, input=command.encode(),
                                     stdout=out, stderr=err)
            out.seek(0)
            data = out.read(65537)
            err.seek(0)
            diagnostics = err.read(4097)
        return {"exit_code": process.returncode, "output": data[:65536].decode(errors="replace"),
                "stderr": diagnostics[:4096].decode(errors="replace"),
                "truncated": len(data) > 65536 or len(diagnostics) > 4096}

"""Identify the job session and any Seatbelt-confined processes that left it."""

import ctypes
import hashlib
import os
import signal
import subprocess
import sys
import time


def profile_markers(config):
    # Both paths share a directory and differ only by an opaque name. Only this
    # job's Seatbelt profiles allow the first file while denying the second.
    return tuple(config / hashlib.sha256(os.fsencode(config) + suffix).hexdigest()
                 for suffix in (b"read", b"deny"))


class JobProcesses:
    def __init__(self, session, config):
        self.session = session
        self.markers = profile_markers(config)
        self.sandbox_check = None
        if sys.platform == "darwin":
            library = ctypes.CDLL("/usr/lib/libsandbox.dylib")
            self.sandbox_check = library.sandbox_check
            self.sandbox_check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
            # The fourth (variadic) parameter is a path. Do not log policy probes.
            self.filter = 1 | ctypes.c_int.in_dll(library, "SANDBOX_CHECK_NO_REPORT").value

    def contains(self, pid):
        try:
            if os.getsid(pid) == self.session:
                return True
        except ProcessLookupError:
            return False
        if self.sandbox_check is None or not self.markers[0].exists():
            return False
        def access(path):
            return self.sandbox_check(pid, b"file-read-data", self.filter,
                                      ctypes.c_char_p(os.fsencode(path)))
        # Most host processes can read both, or neither. Check denial first.
        return access(self.markers[1]) == 1 and access(self.markers[0]) == 0

    def members(self):
        table = subprocess.check_output(
            ["/bin/ps", "-U", str(os.getuid()), "-o", "pid=,stat="], text=True, timeout=5)
        return [int(pid) for row in table.splitlines() if row.strip()
                for pid, state in [row.split()] if not state.startswith("Z") and self.contains(int(pid))]

    def stop(self, process):
        # An OpenCode shell may start a new group or session, fork and outlive
        # its parent. Rescan after delivery, including on normal CLI completion.
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        stop_at = time.monotonic() + 5
        while time.monotonic() < stop_at:
            process.poll()
            members = self.members()
            if not members and process.poll() is not None:
                return
            for pid in members:
                try:
                    if self.contains(pid):
                        os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            time.sleep(.03)
        raise RuntimeError("job processes still present after shutdown")

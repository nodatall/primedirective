"""Host-owned repository grants. No model text is interpreted as a path or Git command."""

from contextlib import contextmanager, ExitStack
import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
from urllib.parse import urlsplit

OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
EVIDENCE = ".delegate-review"


class GrantError(ValueError):
    """Safe, host-generated description of a grant validation failure."""


def git(repo, *args, data=None, env=None, ok=(0,)):
    # No caller-supplied GIT_* overrides, optional index refresh, interactive
    # prompts, replacement objects, lazy fetch, fsmonitor, signing or hooks.
    base_env = {"PATH": "/usr/bin:/bin", "HOME": str(Path.home()), "LC_ALL": "C",
                "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_REPLACE_OBJECTS": "1",
                "GIT_NO_LAZY_FETCH": "1", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_ALLOW_PROTOCOL": "", "GIT_LITERAL_PATHSPECS": "1"}
    command = ["/usr/bin/git", "-C", str(repo), "-c", "core.hooksPath=/dev/null",
               "-c", "core.fsmonitor=false", "-c", "commit.gpgSign=false",
               "-c", "core.untrackedCache=false", "-c", "gc.auto=0", *args]
    result = subprocess.run(command, input=data or b"", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            env={key: value for key, value in (base_env | (env or {})).items() if value is not None})
    if result.returncode not in ok:
        raise GrantError(f"Git {args[0]} failed")
    return result.stdout


def oid(value):
    if not isinstance(value, str) or not OID.fullmatch(value):
        raise GrantError("revision must be a full lowercase Git object ID")
    return value


def paths(values, *, all_tracked=False):
    if not isinstance(values, list) or not values or len(values) > 8192:
        raise GrantError("expected a nonempty list of relative file paths")
    if all_tracked and values == ["."]:
        return values
    for name in values:
        if (not isinstance(name, str) or any(ord(char) < 32 for char in name)
                or any(part.lower() in ("", ".", "..", ".git", EVIDENCE) for part in name.split("/"))):
            raise GrantError("expected literal relative file paths outside Git metadata")
    if len(values) != len(set(values)):
        raise GrantError("duplicate file path")
    return values


def branch(value, repo):
    if not isinstance(value, str) or not value.startswith("refs/heads/"):
        raise GrantError("expected a full branch ref")
    git(repo, "check-ref-format", value)
    return value


def repo_info(repo):
    def lookup(flag):
        return Path(os.fsdecode(git(repo, "rev-parse", "--path-format=absolute", flag).rstrip(b"\n"))).resolve()
    dot_git = repo / ".git"
    if dot_git.is_symlink() or not (dot_git.is_dir() or dot_git.is_file()) or lookup("--show-toplevel") != repo:
        raise GrantError("workspace must be the repository root")
    return lookup("--git-dir"), lookup("--git-common-dir")


def check_revision(repo, value):
    if git(repo, "cat-file", "-t", oid(value)).strip() != b"commit":
        raise GrantError("revision must identify a commit")


def check_worktree(repo, spec, *, head=None):
    admin, common = repo_info(repo)
    if (admin.parent != common / "worktrees" or common.is_relative_to(repo)
            or repo.is_relative_to(common) or not (repo / ".git").is_file()
            or Path((admin / "gitdir").read_text().rstrip("\n")).resolve() != repo / ".git"):
        raise GrantError("implementation requires an independently assigned linked Git worktree")
    records = git(repo, "worktree", "list", "--porcelain", "-z").split(b"\0")
    if records.count(b"branch " + spec["ref"].encode()) != 1:
        raise GrantError("assigned branch must belong to exactly one worktree")
    if git(repo, "symbolic-ref", "HEAD").decode().strip() != spec["ref"]:
        raise GrantError("worktree branch differs from assignment")
    if git(repo, "rev-parse", "--verify", "HEAD").decode().strip() != (head or spec["base"]):
        raise GrantError("worktree revision differs from assignment")
    identity = [str(admin), str(common), repo.stat().st_dev, repo.stat().st_ino]
    if identity != spec.get("identity", identity):
        raise GrantError("assigned worktree was replaced")
    return identity


def destination(repo, grant):
    if not isinstance(grant, dict) or set(grant) != {"remote", "url", "ref", "expected"}:
        raise GrantError("push requires remote, url, ref and expected")
    if not isinstance(grant["remote"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", grant["remote"]):
        raise GrantError("invalid named remote")
    url = grant["url"]
    if not isinstance(url, str) or any(ord(c) <= 32 for c in url):
        raise GrantError("invalid push URL")
    if Path(url).is_absolute():
        path = Path(url)
        if str(path.resolve(strict=True)) != url or not path.is_dir():
            raise GrantError("local remote must be an existing canonical directory")
    else:
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.query or parsed.fragment or not parsed.path or "\\" in url):
            raise GrantError("push requires an exact HTTPS URL or absolute local bare repository")
    if git(repo, "remote", "get-url", "--push", "--all", grant["remote"]).decode().splitlines() != [url]:
        raise GrantError("configured push destination differs from assignment")
    branch(grant["ref"], repo)
    return grant


def authorize(spec, *, base=None, ref=None, paths_arg=None, untracked=None, working_copy=False,
              compare=None, git_grant=None):
    mode = spec["mode"]
    if type(working_copy) is not bool:
        raise GrantError("working_copy must be boolean")
    if mode == "question" or (spec.get("plan_review") and not spec["workspace"]):
        if any(v is not None for v in (base, ref, paths_arg, untracked, compare, git_grant)) or working_copy:
            raise GrantError("assignments without a workspace take no Git or file grant")
        return spec
    repo = Path(spec["workspace"])
    if any(ord(char) < 32 for char in str(repo)):
        raise GrantError("workspace pathname cannot contain control characters")
    admin, common = repo_info(repo)
    check_revision(repo, base)
    spec["base"] = base
    if mode == "review":
        if ref is not None or git_grant is not None:
            raise GrantError("reviews do not accept a writable branch or Git actions")
        if compare is not None:
            check_revision(repo, compare)
        spec["identity"] = [str(admin), str(common), repo.stat().st_dev, repo.stat().st_ino]
        spec.update(paths=paths(paths_arg, all_tracked=True) if paths_arg is not None else [],
                    untracked=paths(untracked) if untracked is not None else [],
                    compare=compare, working_copy=working_copy)
        if not (spec["paths"] or spec["untracked"]):
            raise GrantError("review requires selected paths or explicit untracked inputs")
    else:
        if any(v is not None for v in (paths_arg, untracked, compare)) or working_copy:
            raise GrantError("implementation requires one whole isolated worktree")
        spec["ref"] = branch(ref, repo)
        spec["identity"] = check_worktree(repo, spec)
        if git_grant is not None:
            if not isinstance(git_grant, dict) or set(git_grant) not in ({"paths"}, {"paths", "push"}):
                raise GrantError("Git grant requires exact commit paths and optional push")
            paths(git_grant["paths"])
            if "push" in git_grant:
                push = destination(repo, git_grant["push"])
                if push["expected"] not in (None, base):
                    raise GrantError("expected remote revision must be the assigned base or null for a new branch")
            spec["git"] = git_grant
    return spec


@contextmanager
def lease(spec):
    """All bridges use the linked worktree's own admin directory as lock namespace."""
    admin = Path(spec["identity"][0])
    workspace = Path(spec["workspace"])
    with ExitStack() as handles:
        # A shared lock on every ancestor and an exclusive lock on the grant
        # root also exclude nested writable grants from other runner instances.
        path_locks = []
        for path in (*reversed(workspace.parents), workspace):
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            handles.callback(os.close, fd)
            flags = fcntl.LOCK_EX if path == workspace else fcntl.LOCK_SH
            try:
                fcntl.flock(fd, flags | fcntl.LOCK_NB)
            except BlockingIOError:
                raise GrantError("assigned worktree is in use") from None
            path_locks.append(fd)
        lock = handles.enter_context((admin / "delegate-to.lock").open("a+"))
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise GrantError("assigned worktree is in use") from None
        lock.seek(0)
        previous = lock.read()
        if previous:
            status = Path(previous) / "status.json"
            if not status.is_file() or json.loads(status.read_text())["state"] not in (
                "completed", "failed", "cancelled", "timed_out", "interrupted"):
                raise GrantError("previous assignment has unconfirmed shutdown")
        yield lock, path_locks


def tree(repo, revision):
    records = git(repo, "ls-tree", "-rz", revision)
    result = {}
    for record in records.split(b"\0")[:-1]:
        meta, name = record.split(b"\t", 1)
        mode, _, obj = meta.split()
        result[os.fsdecode(name)] = (mode, obj)
    return result


def index(repo):
    records = git(repo, "ls-files", "--stage", "-z")
    result = {}
    for record in records.split(b"\0")[:-1]:
        meta, name = record.split(b"\t", 1)
        mode, obj, stage = meta.split()
        if stage != b"0":
            raise GrantError("workspace has an unresolved index")
        result[os.fsdecode(name)] = (mode, obj)
    return result


def local_file(repo, name, *, identity_only=False):
    """Read through directory FDs, never a link, device, FIFO or shared hard link."""
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(repo, directory_flags)
    try:
        parts = name.split("/")
        for part in parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        info = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        if identity_only:
            return (info.st_dev, info.st_ino, info.st_ctime_ns, info.st_size, info.st_mode)
        if stat.S_ISLNK(info.st_mode):
            return b"120000", os.fsencode(os.readlink(parts[-1], dir_fd=fd))
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise GrantError("selected working file must be a private regular file")
        with os.fdopen(os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1 or not os.path.samestat(info, opened):
                raise GrantError("selected input changed while reading")
            data = stream.read()
            end = os.fstat(stream.fileno())
            if opened.st_ctime_ns != end.st_ctime_ns or len(data) != opened.st_size:
                raise GrantError("selected input changed while reading")
            return (b"100755" if opened.st_mode & stat.S_IXUSR else b"100644"), data
    except FileNotFoundError:
        return None
    finally:
        os.close(fd)


def diff(stream, name, before, after):
    if before == after:
        return
    for label, item in (("-", before), ("+", after)):
        if item:
            stream.write(f"{label} {name} {item[0].decode()} sha256:{hashlib.sha256(item[1]).hexdigest()}\n".encode())
    left, right = (item[1] if item else b"" for item in (before, after))
    if b"\0" not in left and b"\0" not in right:
        for line in difflib.diff_bytes(difflib.unified_diff, left.splitlines(True), right.splitlines(True),
                                       b"a/" + os.fsencode(name), b"b/" + os.fsencode(name)):
            stream.write(line if line.endswith(b"\n") else line + b"\n")


def blob(repo, entry):
    if entry is None:
        return None
    mode, obj = entry
    return mode, (obj if mode == b"160000" else git(repo, "cat-file", "blob", obj))


def snapshot(directory, spec):
    repo = Path(spec["workspace"])
    admin, common = repo_info(repo)
    if spec["identity"] != [str(admin), str(common), repo.stat().st_dev, repo.stat().st_ino]:
        raise GrantError("review workspace was replaced")
    current = spec["working_copy"]
    if current and git(repo, "rev-parse", "HEAD").decode().strip() != spec["base"]:
        raise GrantError("working copy no longer matches the assigned base")
    base = tree(repo, spec["base"])
    old = tree(repo, spec["compare"]) if spec["compare"] else {}
    staged = index(repo) if current else {}
    known = base.keys() | old.keys() | staged.keys()
    selected = known if spec["paths"] == ["."] else set(spec["paths"])
    if not selected <= known:
        raise GrantError("unknown tracked review path")
    if spec["compare"]:
        changes = {name for name in old.keys() | base.keys() if old.get(name) != base.get(name)}
        summary = {"selected_changes": len(changes & selected), "excluded_changes": len(changes - selected)}
        with (directory / "review-scope.json").open("x") as stream:
            json.dump(summary, stream)
    untracked = set(spec["untracked"])
    if untracked:
        # --others without --directory returns actual individual untracked files.
        allowed = git(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", *sorted(untracked))
        if untracked != {os.fsdecode(name) for name in allowed.split(b"\0") if name} or untracked & known:
            raise GrantError("explicit untracked input is tracked, ignored or missing")
    identities = {}
    receipt = {}
    root = directory / "snapshot"
    evidence = root / EVIDENCE
    evidence.mkdir(parents=True)
    with (evidence / "committed.diff").open("wb") as committed, (evidence / "staged.diff").open("wb") as staged_diff, (evidence / "working.diff").open("wb") as working:
        for name in sorted(selected | untracked):
            paths([name])
            cache = {}
            def version(entry):
                if entry not in cache:
                    cache[entry] = blob(repo, entry)
                return cache[entry]
            entry = base.get(name)
            if spec["compare"] and old.get(name) != entry:
                diff(committed, name, version(old.get(name)), version(entry))
            if current and staged.get(name) != entry:
                diff(staged_diff, name, version(entry), version(staged.get(name)))
            if name in untracked or current:
                # A removed/moved path can now be an unrelated untracked file.
                present = name in untracked or name in staged
                if present and staged.get(name, (None,))[0] == b"160000":
                    content = version(staged[name])
                else:
                    if present:
                        identities[name] = local_file(repo, name, identity_only=True)
                        content = local_file(repo, name)
                    else:
                        content = None
                diff(working, name, version(staged.get(name)), content)
            else:
                content = version(entry)
            receipt[name] = ({"mode": content[0].decode(), "sha256": hashlib.sha256(content[1]).hexdigest()}
                             if content else None)
            if content and name in spec.get("excerpts", {}):
                receipt[name]["lines"] = spec["excerpts"][name]
            # Symlink text can occur in a diff, but never install a live link.
            if content and content[0] in (b"100644", b"100755"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as out:
                    out.write(content[1])
                path.chmod(0o555 if content[0] == b"100755" else 0o444)
    if any(local_file(repo, name, identity_only=True) != identity for name, identity in identities.items()):
        raise GrantError("working input changed during snapshot")
    if current and (staged != index(repo) or git(repo, "rev-parse", "HEAD").decode().strip() != spec["base"]):
        raise GrantError("working copy revision or index changed during snapshot")
    # Only metadata survives terminal cleanup. Receipt creation precedes the
    # worker handoff so even read-only checks cannot alter the input record.
    with (directory / "review-inputs.json").open("x") as stream:
        json.dump(receipt, stream)
    return str(root)


@contextmanager
def isolated_git(repo):
    # A throwaway Git directory uses the source object store for reads, with
    # no checkout-controlled config, attributes filters, hooks or remotes.
    _, common = repo_info(repo)
    with tempfile.TemporaryDirectory() as tmp:
        private = Path(tmp)
        fmt = git(repo, "rev-parse", "--show-object-format").decode().strip()
        git(private, "init", "--bare", "--template=", f"--object-format={fmt}", ".")
        (private / "objects/info/alternates").write_bytes(os.fsencode(common / "objects") + b"\n")
        yield private


def prepare(directory, spec):
    if spec["mode"] == "question" or (spec.get("plan_review") and not spec["workspace"]):
        return None
    if spec["mode"] == "review":
        return snapshot(directory, spec)
    repo = Path(spec["workspace"])
    check_worktree(repo, spec)
    # No ignored secrets, pre-existing dirty files or staged content enter a
    # writable job. Use a pristine private index and no repository Git config.
    if index(repo) != tree(repo, spec["base"]) or git(repo, "ls-files", "-z", "--others"):
        raise GrantError("implementation worktree must start clean, including ignored files")
    with isolated_git(repo) as private:
        git(private, "read-tree", spec["base"])
        if git(private, "--work-tree", str(repo), "diff", "--no-ext-diff", "--no-textconv",
               "--ignore-submodules=all", "--name-only"):
            raise GrantError("implementation worktree contains changes")
    if any(mode == b"160000" for mode, _ in index(repo).values()):
        raise GrantError("writable assignments with submodules are unsupported")
    return str(repo)

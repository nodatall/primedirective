"""Parent-only Git handoff. Run with the same private state root as the MCP bridge."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
import shutil
import sys

from jobs import JOB_ID, Jobs, read_json, write_json
from scope import check_worktree, destination, diff, git, index, isolated_git, lease, local_file, oid, tree


def candidate(repo, name):
    item = local_file(repo, name)
    if item and item[0] not in (b"100644", b"100755"):
        raise ValueError("Git handoff accepts regular files or deletions only")
    return item


def fingerprint(item):
    return None if item is None else [item[0].decode(), hashlib.sha256(item[1]).hexdigest()]


def seal(directory, spec):
    repo = Path(spec["workspace"])
    try:
        result = {name: fingerprint(candidate(repo, name)) for name in spec["git"]["paths"]}
        write_json(directory / "sealed.json", result)
    except (OSError, ValueError):
        # Workspace tools could leave an invalid symlink/special file. Keep
        # the result available, without granting any subsequent Git action.
        pass


def build(repo, private, spec, sealed, output=None):
    git(private, "read-tree", spec["base"])
    changes = bytearray()
    base = tree(repo, spec["base"])
    for name in spec["git"]["paths"]:
        entry = base.get(name)
        if entry and entry[0] not in (b"100644", b"100755"):
            raise ValueError("unsupported Git entry in handoff")
        item = candidate(repo, name)
        if fingerprint(item) != sealed[name]:
            raise ValueError("approved file changed after job completion")
        obj = git(private, "hash-object", "-w", "--no-filters", "--stdin", data=item[1]).strip() if item else None
        if (not entry and not item) or (entry and item and (item[0], obj) == entry):
            continue
        if not entry:
            visible = git(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", name)
            if visible != os.fsencode(name) + b"\0":
                raise ValueError("new handoff file is ignored or outside scope")
        if output:
            before = (entry[0], git(private, "cat-file", "blob", entry[1])) if entry else None
            diff(output, name, before, item)
        if item:
            changes.extend(item[0] + b" " + obj)
        else:
            changes.extend(b"0 " + b"0" * len(spec["base"]))
        changes.extend(b"\t" + os.fsencode(name) + b"\0")
    if not changes:
        raise ValueError("no approved changes to commit")
    git(private, "update-index", "-z", "--index-info", data=changes)
    new_tree = git(private, "write-tree").decode().strip()
    # File/directory replacements can implicitly delete other tracked entries.
    changed = git(private, "diff-tree", "--no-renames", "--no-ext-diff", "--no-textconv", "-r",
                  "--name-only", "-z", spec["base"], new_tree).split(b"\0")
    if not {os.fsdecode(path) for path in changed if path} <= set(spec["git"]["paths"]):
        raise ValueError("tree update would affect paths outside the grant")
    return new_tree


@contextmanager
def index_lock(admin):
    lock = admin / "index.lock"
    with lock.open("xb") as stream:
        try:
            yield stream
        finally:
            if lock.exists() and os.path.samestat(lock.stat(), os.fstat(stream.fileno())):
                lock.unlink()


def commit_identity(repo):
    # Read precisely the identity settings, including the user's normal
    # global config. Only these two values reach commit-tree.
    identity = {}
    for key, suffix in (("user.name", "NAME"), ("user.email", "EMAIL")):
        value = git(repo, "config", "--get", key, env={"GIT_CONFIG_GLOBAL": None}, ok=(0, 1)).rstrip(b"\n")
        if not value or any(byte < 32 for byte in value):
            raise ValueError("parent Git user.name and user.email must be configured")
        for role in ("AUTHOR", "COMMITTER"):
            identity[f"GIT_{role}_{suffix}"] = value.decode()
    return identity


def commit(repo, private, spec, tree_id, message):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("a parent-approved commit message is required")
    admin = Path(spec["identity"][0])
    identity = commit_identity(repo)
    with index_lock(admin) as lock:
        check_worktree(repo, spec)
        if index(repo) != tree(repo, spec["base"]):
            raise ValueError("index differs from assignment base")
        # Feed only the verified tree and its objects to the shared store.
        # The commit, ref CAS and index installation never run add, checkout,
        # filters or repository hooks. Other working changes remain unstaged.
        pack = git(private, "pack-objects", "--stdout", "--revs",
                   data=f"{tree_id}\n^{spec['base']}\n".encode())
        git(repo, "index-pack", "--stdin", data=pack)
        revision = git(repo, "commit-tree", tree_id, "-p", spec["base"],
                       data=message.encode(), env=identity).decode().strip()
        with (private / "index").open("rb") as prepared:
            shutil.copyfileobj(prepared, lock)
        lock.flush()
        os.fsync(lock.fileno())
        git(repo, "update-ref", spec["ref"], revision, spec["base"])
        os.replace(lock.name, admin / "index")
    return revision


def push(repo, private, spec, revision):
    grant = destination(repo, spec["git"]["push"])
    url = grant["url"]
    local = Path(url).is_absolute()
    if local and git(url, "rev-parse", "--is-bare-repository").strip() != b"true":
        raise ValueError("local push destination must be a bare repository")
    # One explicit refspec, exact remote lease and no local configured remotes,
    # helper protocols, redirects, credentials from the checkout or follow-tags.
    env = {"GIT_ALLOW_PROTOCOL": "file" if local else "https"}
    receiver = (["--receive-pack=/usr/bin/git -c core.hooksPath=/dev/null -c receive.autogc=false receive-pack"]
                if local else [])
    credentials = []
    if not local:
        if urlsplit(url).netloc.lower() == "github.com":
            gh = next((p for p in (Path("/opt/homebrew/bin/gh"), Path("/usr/local/bin/gh"))
                       if p.is_file() and os.access(p, os.X_OK)), None)
            if gh:
                credentials.extend(["-c", f"credential.https://github.com.helper=!{gh} auth git-credential"])
        if sys.platform == "darwin":
            credentials.extend(["-c", "credential.helper=osxkeychain"])
    git(private, *credentials, "-c", "http.followRedirects=false", "-c", "receive.autogc=false",
        "push", "--porcelain", "--no-verify", "--no-follow-tags", "--recurse-submodules=no", *receiver,
        f"--force-with-lease={grant['ref']}:{grant['expected'] or ''}", "--",
        url, f"{revision}:{grant['ref']}", env=env)


def run(root, job_id, action, *, tree_id=None, message=None, revision=None, output=None):
    if not JOB_ID.fullmatch(job_id):
        raise ValueError("invalid job ID")
    directory = root / job_id
    status = read_json(directory / "status.json")
    if status["state"] != "completed":
        raise ValueError("Git handoff requires a completed and quiescent job")
    if status["mode"] != "implement":
        raise ValueError("job has no authorized Git handoff")
    spec = read_json(directory / "assignment.json")
    if not spec.get("git"):
        raise ValueError("job has no authorized Git handoff")
    if action == "push" and "push" not in spec["git"]:
        raise ValueError("push was not authorized")
    with lease(spec) as (grant_lock, _):
        grant_lock.seek(0)
        if grant_lock.read() != str(directory):
            raise ValueError("worktree has been reassigned")
        repo = Path(spec["workspace"])
        if action == "push":
            revision = oid(revision)
            record = read_json(directory / "commit.json")
            if record["revision"] != revision:
                raise ValueError("commit differs from approved handoff")
            check_worktree(repo, spec, head=revision)
            with isolated_git(repo) as private:
                push(repo, private, spec, revision)
            return {"pushed": revision, "ref": spec["git"]["push"]["ref"]}
        check_worktree(repo, spec)
        if not (directory / "sealed.json").exists():
            raise ValueError("no valid sealed changes for this job")
        with isolated_git(repo) as private:
            candidate_tree = build(repo, private, spec, read_json(directory / "sealed.json"), output)
            if action == "inspect":
                return {"tree": candidate_tree, "base": spec["base"], "ref": spec["ref"]}
            if action != "commit" or candidate_tree != oid(tree_id):
                raise ValueError("tree differs from parent-reviewed changes")
            revision = commit(repo, private, spec, candidate_tree, message)
            result = {"revision": revision, "tree": candidate_tree}
            write_json(directory / "commit.json", result)
            return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inspect", "commit", "push"))
    parser.add_argument("job_id")
    parser.add_argument("--tree")
    parser.add_argument("--message")
    parser.add_argument("--revision")
    args = parser.parse_args()
    try:
        result = run(Jobs(os.environ.get("DELEGATE_TO_STATE_DIR")).root, args.job_id, args.action,
                     tree_id=args.tree, message=args.message, revision=args.revision,
                     output=sys.stdout.buffer if args.action == "inspect" else None)
        print(json.dumps(result))
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))

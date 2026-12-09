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
def index_lock(admin, job_id):
    # The worktree lease excludes a live handoff. Only a lock hard-linked to
    # this job's private marker can be ours after an abrupt process exit.
    lock = admin / "index.lock"
    owner = admin / f"delegate-to-{job_id}.index-owner"
    if owner.exists():
        if lock.exists() and os.path.samestat(owner.lstat(), lock.lstat()):
            lock.unlink()
        # After a successful install this link may point at the real index.
        # Never reopen it for writing.
        owner.unlink()
    with owner.open("xb") as stream:
        try:
            os.link(owner, lock)
            yield lock, stream
        finally:
            if lock.exists() and os.path.samestat(lock.lstat(), os.fstat(stream.fileno())):
                lock.unlink()
            owner.unlink(missing_ok=True)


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


def prepare_commit(repo, private, spec, tree_id, message):
    # Feed only the reviewed tree and its objects to the shared store. These
    # plumbing commands never run add, checkout, filters or repository hooks.
    identity = commit_identity(repo)
    pack = git(private, "pack-objects", "--stdout", "--revs",
               data=f"{tree_id}\n^{spec['base']}\n".encode())
    git(repo, "index-pack", "--stdin", data=pack)
    return git(repo, "commit-tree", tree_id, "-p", spec["base"],
               data=message.encode(), env=identity).decode().strip()


def original_index(admin):
    # A staged revert after the install can look exactly like the base tree.
    # Never overwrite an index another Git operation installed in the meantime.
    info = (admin / "index").stat()
    return [info.st_dev, info.st_ino, info.st_ctime_ns]


def commit(directory, repo, spec, tree_id, message):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("a parent-approved commit message is required")
    tree_id = oid(tree_id)
    admin = Path(spec["identity"][0])
    pending = directory / "commit-pending.json"
    receipt = directory / "commit.json"
    saved = receipt if receipt.exists() else pending
    record = read_json(saved) if saved.exists() else None
    head = git(repo, "rev-parse", "--verify", "HEAD").decode().strip()
    revision = record["revision"] if record else None
    check_worktree(repo, spec, head=revision if head == revision else spec["base"])
    if record:
        body = git(repo, "cat-file", "commit", oid(revision)).partition(b"\n\n")[2]
        if record["tree"] != tree_id or body != message.encode():
            raise ValueError("retry must match the approved tree and commit message")
        if receipt.exists():
            if head != revision:
                raise ValueError("completed handoff revision differs from worktree")
            return record

    with index_lock(admin, directory.name) as (lock, stream), isolated_git(repo) as private:
        check_worktree(repo, spec, head=head)
        staged = index(repo)
        installed = head == revision and staged == tree(repo, tree_id)
        if not installed:
            if staged != tree(repo, spec["base"]) or (record and record["index"] != original_index(admin)):
                raise ValueError("index differs from assignment base")
            if head == spec["base"]:
                candidate_tree = build(repo, private, spec, read_json(directory / "sealed.json"))
                if candidate_tree != tree_id:
                    raise ValueError("tree differs from parent-reviewed changes")
                if not record:
                    revision = prepare_commit(repo, private, spec, tree_id, message)
                    # Persist the exact object before the ref may advance. Only
                    # commit.json, written after index reconciliation, permits push.
                    write_json(pending, {"tree": tree_id, "revision": revision, "index": original_index(admin)})
            else:
                # The ref already advanced. Recover the exact tree from the
                # shared object store, preserving all later working edits.
                git(private, "read-tree", tree_id)
            with (private / "index").open("rb") as prepared:
                shutil.copyfileobj(prepared, stream)
            stream.flush()
            os.fsync(stream.fileno())
            if head == spec["base"]:
                git(repo, "update-ref", spec["ref"], revision, spec["base"])
            check_worktree(repo, spec, head=revision)
            os.replace(lock, admin / "index")
    result = {"revision": revision, "tree": tree_id}
    write_json(receipt, result)
    pending.unlink(missing_ok=True)
    return result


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
            if not (directory / "commit.json").is_file():
                raise ValueError("push requires a completed commit handoff")
            record = read_json(directory / "commit.json")
            if record["revision"] != revision:
                raise ValueError("commit differs from approved handoff")
            check_worktree(repo, spec, head=revision)
            with isolated_git(repo) as private:
                push(repo, private, spec, revision)
            return {"pushed": revision, "ref": spec["git"]["push"]["ref"]}
        if not (directory / "sealed.json").exists():
            raise ValueError("no valid sealed changes for this job")
        if action == "commit":
            return commit(directory, repo, spec, tree_id, message)
        if action != "inspect":
            raise ValueError("unknown handoff action")
        check_worktree(repo, spec)
        with isolated_git(repo) as private:
            candidate_tree = build(repo, private, spec, read_json(directory / "sealed.json"), output)
            return {"tree": candidate_tree, "base": spec["base"], "ref": spec["ref"]}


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

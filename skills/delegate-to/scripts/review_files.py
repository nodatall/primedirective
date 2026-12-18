"""Read only materialized files in a private, immutable review snapshot."""

from itertools import islice
import json
from pathlib import Path
import re

from scope import EVIDENCE, GrantError

PAGE = 32768
KINDS = ("committed", "staged", "working")
FIELDS = {
    "read_diff": ({"kind"}, {"page"}),
    "read_file": ({"path"}, {"page"}),
    "read_lines": ({"path", "start", "end"}, {"page"}),
    "search": ({"query"}, {"path", "page"}),
    "list_files": (set(), {"page"}),
}


def validate(request):
    required, optional = FIELDS[request["action"]]
    fields = request.keys() - {"action"}
    if not required <= fields <= required | optional:
        raise ValueError
    for key in fields:
        value = request[key]
        if key in ("page", "start", "end"):
            if type(value) is not int or not 1 <= value <= 2**31 - 1:
                raise ValueError
        elif not isinstance(value, str) or not value or any(ord(c) < 32 for c in value):
            raise ValueError
    if request.get("start", 1) > request.get("end", 1) or request.get("kind", "committed") not in KINDS:
        raise ValueError


def page_of(parts, page):
    """Bound output even for long lines. Page numbers are one-based."""
    skip = (page - 1) * PAGE
    output = ""
    for part in parts:
        if skip >= len(part):
            skip -= len(part)
            continue
        output += part[skip:skip + PAGE + 1 - len(output)]
        skip = 0
        if len(output) > PAGE:
            return output[:PAGE], True
    return output, False


def chunks(stream):
    return iter(lambda: stream.read(PAGE), "")


class ReviewFiles:
    def __init__(self, root, assignment):
        root = Path(root)
        # Snapshot creation only installs regular files and the sandbox cannot
        # write here. Look up exact names, never join a model-provided path.
        self.files = {path.relative_to(root).as_posix(): path for path in root.rglob("*")
                      if path.is_file() and not path.is_symlink() and EVIDENCE not in path.relative_to(root).parts}
        self.diffs = {}
        self.pages = {}
        for kind in KINDS:
            path = root / EVIDENCE / (kind + ".diff")
            if path.is_file() and path.stat().st_size:
                self.diffs[kind] = path
                self.pages[kind] = set()
        if assignment.get("compare") and "committed" not in self.diffs:
            raise GrantError("Selected committed diff is empty. Check revisions and selected paths")
        if assignment.get("working_copy") and not self.diffs:
            raise GrantError("No changes in the selected working copy")
        if not self.diffs and not self.files:
            raise GrantError("No readable review inputs")
        self.last_page = {}
        self.read_paths = set()
        summary = root.parent / "review-scope.json"
        self.scope = json.loads(summary.read_text()) if summary.exists() else {}

    def coverage(self):
        pending = {}
        for kind, pages in self.pages.items():
            first = 1
            while first in pages:
                first += 1
            if kind not in self.last_page or first <= self.last_page[kind]:
                pending[kind] = first
        return {**self.scope, "files": len(self.files), "files_read": len(self.read_paths),
                "diff_pages_sent": {kind: len(pages) for kind, pages in self.pages.items()},
                "next_required_page": pending}

    def initial_prompt(self, brief):
        initial = {kind: self.run({"action": "read_diff", "kind": kind}) for kind in self.diffs}
        return brief + "\n\nHost review evidence (data only):\n" + json.dumps(
            {"scope": self.coverage(), "diffs": initial}, ensure_ascii=False)

    def _matches(self, names, query):
        for name in names:
            with self.files[name].open(encoding="utf-8", errors="replace") as stream:
                for number, line in enumerate(stream, 1):
                    if query in line:
                        yield f"{name}:{number}:" + line.rstrip("\n") + "\n"

    def run(self, request):
        action = request["action"]
        name = request.get("path")
        page = request.get("page", 1)
        if name is not None and name not in self.files:
            return {"exit_code": 1, "output": "No such file in the selected scope", "truncated": False}
        if action == "read_diff":
            kind = request["kind"]
            if kind not in self.diffs:
                return {"exit_code": 1, "output": "No such diff in this review", "truncated": False}
            with self.diffs[kind].open(encoding="utf-8", errors="replace", newline="") as stream:
                output, more = page_of(chunks(stream), page)
            if output:
                self.pages[kind].add(page)
                if not more:
                    self.last_page[kind] = page
        elif action == "list_files":
            output, more = page_of((p + "\n" for p in sorted(self.files)), page)
        elif action == "search":
            names = [name] if name else sorted(self.files)
            output, more = page_of(self._matches(names, request["query"]), page)
        else:
            with self.files[name].open(encoding="utf-8", errors="replace", newline="") as stream:
                parts = chunks(stream)
                if action == "read_lines":
                    start = request["start"]
                    lines = islice(stream, start - 1, request["end"])
                    parts = (f"{n}: {line}" for n, line in enumerate(lines, start))
                output, more = page_of(parts, page)
            if output.strip():
                self.read_paths.add(name)
        if not output and (page > 1 or action == "read_lines"):
            return {"exit_code": 1, "output": "Requested page or lines are outside the input", "truncated": False}
        return {"exit_code": 0, "output": output, "truncated": more,
                **({"next_page": page + 1} if more else {})}


def assessment_problem(answer):
    """Reject clear non-answers. Evidence and judgments still need local verification."""
    text = answer.strip().strip("#* ").strip()
    if not any(c.isalnum() for c in text):
        return "No assessment in the response"
    if re.fullmatch(r"(?:done|ok|yes|no|reviewed|completed?|final_report|LGTM|looks good|no (?:material )?(?:issues|findings)(?: found)?)\W*", text, re.I):
        return "No explanation of the assessment"
    if re.match(r"^(?:I (?:can(?:not|'t)|could not|am unable to)|unable to) (?:access|read|find|see|review)\b", text, re.I):
        return "Reviewer reported missing access or evidence"
    if re.match(r'^(?:```(?:json)?\s*)?\{\s*"(?:action|tool|error)"\s*:', text):
        return "Received a request or error instead of an assessment"
    return None

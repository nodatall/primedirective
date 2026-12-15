"""Assemble one review from the host's exact snapshot, never the live repository."""

from pathlib import Path

from scope import GrantError, paths


def excerpt_ranges(excerpts):
    if not isinstance(excerpts, list) or not excerpts:
        raise GrantError("expected a nonempty list of plan excerpts")
    ranges = {}
    for item in excerpts:
        if not isinstance(item, dict) or set(item) != {"path", "start", "end"}:
            raise GrantError("each excerpt requires path, start and end")
        name, start, end = item["path"], item["start"], item["end"]
        paths([name])
        if type(start) is not int or type(end) is not int or not 1 <= start <= end:
            raise GrantError("excerpt lines must be positive inclusive ranges")
        ranges.setdefault(name, []).append([start, end])
    for spans in ranges.values():
        spans.sort()
        if any(left[1] >= right[0] for left, right in zip(spans, spans[1:])):
            raise GrantError("plan excerpts must not overlap")
    return ranges


def build_packet(assignment, snapshot):
    parts = [assignment["brief"]]
    excerpts = assignment.get("excerpts", {})
    for name in assignment.get("paths", []) + assignment.get("untracked", []):
        # A snapshot only materializes regular files. Missing and non-text
        # inputs must stop the job before the first paid request.
        try:
            text = (Path(snapshot) / name).read_bytes().decode("utf-8")
        except (OSError, UnicodeError) as exc:
            raise GrantError("plan input missing or not a regular UTF-8 file") from exc
        if "\x00" in text or not text.strip():
            raise GrantError("plan input is binary or empty")
        if name not in excerpts:
            parts.append(f"--- {name} ---\n{text}")
            continue
        lines = text.split("\n")
        if lines[-1] == "":
            lines.pop()
        for start, end in excerpts[name]:
            if end > len(lines):
                raise GrantError("plan excerpt extends past the end of its file")
            selected = "\n".join(lines[start - 1:end])
            parts.append(f"--- {name}:{start}-{end} ---\n{selected}")
    return "\n\n".join(parts)

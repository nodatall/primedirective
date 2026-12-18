"""Exact high-effort slugs from agy models. Callers select only an alias."""

TARGETS = {
    "neon": "gemini-4-neon-high",
    "carbon": "gemini-4-carbon-high",
}


def resolve_target(alias):
    if not isinstance(alias, str) or alias not in TARGETS:
        raise ValueError("target must be one of: " + ", ".join(TARGETS))
    return TARGETS[alias]

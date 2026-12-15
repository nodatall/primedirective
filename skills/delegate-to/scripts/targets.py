"""Trusted model routes on the Surplus marketplace. Callers select only an alias."""

from typing import NamedTuple


class Target(NamedTuple):
    model: str
    provider_family: str
    review_effort: str


TARGETS = {
    "neon": Target(model="gemini-4-neon", provider_family="openrouter", review_effort="high"),
    "carbon": Target(model="gemini-4-carbon", provider_family="openrouter", review_effort="high"),
}


def resolve_target(alias):
    if not isinstance(alias, str) or alias not in TARGETS:
        raise ValueError("target must be one of: " + ", ".join(TARGETS))
    return TARGETS[alias]

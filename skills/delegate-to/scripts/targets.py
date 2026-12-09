"""Trusted model routes on the Surplus marketplace. Callers select only an alias."""

from typing import NamedTuple


class Target(NamedTuple):
    model: str
    provider_family: str


TARGETS = {"neon": Target(model="gemini-4-neon", provider_family="openrouter")}


def resolve_target(alias):
    if not isinstance(alias, str) or alias not in TARGETS:
        raise ValueError("target must be one of: " + ", ".join(TARGETS))
    return TARGETS[alias]

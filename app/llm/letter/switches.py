"""Experiment switches for the letter pipeline (docs/missed-req-optimise-plan.md, Switches).

Each switch is an environment variable whose FIRST allowed value is the default and is
today's behaviour. A variant is kept by changing the default here (the owner confirms
first: production letters change). Every switch is read at the point of use, so a run
picks up the environment it was started with, and an unknown value raises there: a typo
must never silently run the control.
"""

from __future__ import annotations

import os

# name -> allowed values, default first
SWITCHES: dict[str, tuple[str, ...]] = {
    "LETTER_MATCH_VARIANT": ("control", "explain", "second_look"),
    "LETTER_CHECK_VARIANT": ("control", "strict"),
    "LETTER_CHECK_TIER": ("small", "mid"),
    # supported: the tier narrowed to supported rows (E3 retry, missed-req plan step 6)
    "LETTER_SHOULD_ADDRESS": ("0", "1", "supported"),
}


class SwitchError(ValueError):
    """An environment switch holds a value it does not allow."""


def value(name: str) -> str:
    """The switch's value from the environment, or its default when unset or blank."""
    allowed = SWITCHES[name]
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return allowed[0]
    if raw not in allowed:
        raise SwitchError(f"{name}={raw!r}: expected one of {', '.join(allowed)}")
    return raw


def current() -> dict[str, str]:
    """Every switch's value, for run.json and checkpoints. Raises on an unknown value, so a run
    with a typo stops before it spends anything."""
    return {name: value(name) for name in SWITCHES}

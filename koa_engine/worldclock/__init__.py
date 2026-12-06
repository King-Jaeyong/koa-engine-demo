"""Prototype calendar progression using the engine's existing turn primitives.

The caller is responsible for authorizing and persisting an advance. This
module does not run daily events or other simulation systems.
"""

from koa_engine.time import GameDate, START_DATE
from koa_engine.turn import TurnState, advance_month


def initial_clock() -> TurnState:
    """Return the prototype's starting date and initial state version."""
    return TurnState(START_DATE, 0)


def advance_clock(state: TurnState, expected_version: int) -> TurnState:
    """Advance one month after the caller has authorized the operation.

    The expected version must match the supplied state. The returned state is
    new; a rejected advance leaves the supplied immutable state unchanged.
    """
    return advance_month(state, expected_version)


__all__ = ["GameDate", "START_DATE", "TurnState", "initial_clock", "advance_clock"]
